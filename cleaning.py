"""Record-level validation with a retained rejection audit trail."""

from __future__ import annotations

import logging
import re
from typing import Any

import pandas as pd

from utils import ID_PATTERN, MenuItem, parse_date

LOGGER = logging.getLogger(__name__)
VALID_CATEGORIES = {"Meals", "Snacks", "Beverages"}
VALID_SLOTS = {"Breakfast", "Lunch", "Evening"}


def _number(row: dict[str, Any], field: str, *, integer: bool = False) -> int | float:
    value = float(str(row[field]).strip())
    if integer:
        if not value.is_integer():
            raise ValueError(f"{field} must be a whole number")
        return int(value)
    return value


def _reject(row: dict[str, Any], reasons: list[str], kind: str) -> dict[str, Any]:
    key = "transaction_id" if kind == "sales" else "feedback_id"
    return {"record_type": kind, "source_id": row.get(key, ""),
            "reason": "; ".join(dict.fromkeys(reasons)), "raw_record": repr(row)}


def clean_sales(raw: pd.DataFrame, menu: list[MenuItem]) -> tuple[pd.DataFrame, pd.DataFrame]:
    menu_by_name = {item.item.casefold(): item for item in menu}
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for original in raw.to_dict(orient="records"):
        row = {key: (value.strip() if isinstance(value, str) else value) for key, value in original.items()}
        reasons: list[str] = []
        tid = row["transaction_id"].upper()
        if not ID_PATTERN.fullmatch(tid) or not tid.startswith("TX"):
            reasons.append("invalid transaction_id format")
        elif tid in seen_ids:
            reasons.append("duplicate transaction_id; first source row retained")
        item_name = re.sub(r"\s+", " ", row["item"]).strip()
        if not item_name:
            reasons.append("missing item name")
        elif item_name.casefold() not in menu_by_name:
            reasons.append("item not present in menu.json")
        try:
            parsed_date = parse_date(row["order_date"])
        except ValueError as exc:
            parsed_date = None
            reasons.append(str(exc))
        try:
            parsed_time = pd.to_datetime(row["order_time"], format="%H:%M", errors="raise").time().isoformat(timespec="minutes")
        except (ValueError, TypeError):
            parsed_time = ""
            reasons.append("invalid order_time; expected HH:MM")
        try:
            quantity = _number(row, "quantity", integer=True)
            if quantity < 0:
                reasons.append("quantity must be non-negative")
        except (ValueError, TypeError):
            quantity = 0
            reasons.append("quantity must be a whole number")
        try:
            sold = _number(row, "sold_quantity", integer=True)
            if sold < 0:
                reasons.append("sold_quantity must be non-negative")
        except (ValueError, TypeError):
            sold = 0
            reasons.append("sold_quantity must be a whole number")
        try:
            prepared = _number(row, "prepared_quantity", integer=True)
            if prepared < 0:
                reasons.append("prepared_quantity must be non-negative")
        except (ValueError, TypeError):
            prepared = 0
            reasons.append("prepared_quantity must be a whole number")
        try:
            price = _number(row, "unit_price")
            if price < 0:
                reasons.append("unit_price must be non-negative")
        except (ValueError, TypeError):
            price = 0.0
            reasons.append("unit_price must be numeric")
        if quantity != sold:
            reasons.append("quantity and sold_quantity disagree")
        if prepared < sold:
            reasons.append("prepared_quantity is less than sold_quantity")
        category = row["category"].strip().title()
        if category not in VALID_CATEGORIES:
            reasons.append("missing or invalid category")
        slot = row["time_slot"].strip().title()
        if slot not in VALID_SLOTS:
            reasons.append("missing or invalid time_slot")
        if reasons:
            rejected.append(_reject(row, reasons, "sales"))
            seen_ids.add(tid)
            continue
        seen_ids.add(tid)
        menu_item = menu_by_name[item_name.casefold()]
        if category != menu_item.category:
            rejected.append(_reject(row, ["category conflicts with menu.json"], "sales"))
            continue
        accepted.append({"transaction_id": tid, "order_date": parsed_date.isoformat(), "order_time": parsed_time,
                         "item": menu_item.item, "category": category, "quantity": quantity,
                         "unit_price": price, "sold_quantity": sold, "prepared_quantity": prepared,
                         "unsold_quantity": prepared - sold, "time_slot": slot})
    frame = pd.DataFrame(accepted)
    if not frame.empty:
        frame["revenue"] = frame["sold_quantity"] * frame["unit_price"]
    return frame, pd.DataFrame(rejected, columns=["record_type", "source_id", "reason", "raw_record"])


def clean_feedback(raw: pd.DataFrame, menu: list[MenuItem]) -> tuple[pd.DataFrame, pd.DataFrame]:
    known_items = {item.item.casefold(): item.item for item in menu}
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for original in raw.to_dict(orient="records"):
        row = {key: (value.strip() if isinstance(value, str) else value) for key, value in original.items()}
        reasons: list[str] = []
        fid = row["feedback_id"].upper()
        if not ID_PATTERN.fullmatch(fid) or not fid.startswith("FB"):
            reasons.append("invalid feedback_id format")
        elif fid in seen_ids:
            reasons.append("duplicate feedback_id; first source row retained")
        item_name = re.sub(r"\s+", " ", row["item"]).strip()
        if item_name.casefold() not in known_items:
            reasons.append("missing or unknown item")
        try:
            parsed_date = parse_date(row["order_date"])
        except ValueError as exc:
            parsed_date = None
            reasons.append(str(exc))
        try:
            rating = _number(row, "rating", integer=True)
            if not 1 <= rating <= 5:
                reasons.append("rating must be in the inclusive range 1-5")
        except (ValueError, TypeError):
            rating = 0
            reasons.append("rating must be a whole number")
        try:
            wait = _number(row, "wait_minutes", integer=True)
            if wait < 0:
                reasons.append("wait_minutes must be non-negative")
        except (ValueError, TypeError):
            wait = 0
            reasons.append("wait_minutes must be a whole number")
        if reasons:
            rejected.append(_reject(row, reasons, "feedback"))
            seen_ids.add(fid)
            continue
        seen_ids.add(fid)
        accepted.append({"feedback_id": fid, "order_date": parsed_date.isoformat(),
                         "item": known_items[item_name.casefold()], "rating": rating,
                         "wait_minutes": wait, "comment": row["comment"]})
    return pd.DataFrame(accepted), pd.DataFrame(rejected, columns=["record_type", "source_id", "reason", "raw_record"])


def clean_all(sales: pd.DataFrame, feedback: pd.DataFrame, menu: list[MenuItem]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    clean_sales_frame, rejected_sales = clean_sales(sales, menu)
    clean_feedback_frame, rejected_feedback = clean_feedback(feedback, menu)
    rejects = pd.concat([rejected_sales, rejected_feedback], ignore_index=True)
    LOGGER.info("Validation accepted sales=%d feedback=%d; rejected=%d", len(clean_sales_frame), len(clean_feedback_frame), len(rejects))
    return clean_sales_frame, clean_feedback_frame, rejects
