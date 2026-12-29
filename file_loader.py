"""Input loading and lightweight profiling."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd

from utils import MenuItem

LOGGER = logging.getLogger(__name__)
SALES_COLUMNS = [
    "transaction_id", "order_date", "order_time", "item", "category",
    "quantity", "unit_price", "sold_quantity", "prepared_quantity", "time_slot",
]
FEEDBACK_COLUMNS = ["feedback_id", "order_date", "item", "rating", "wait_minutes", "comment"]


def _require_columns(frame: pd.DataFrame, required: list[str], path: Path) -> None:
    missing = sorted(set(required) - set(frame.columns))
    if missing:
        raise ValueError(f"{path} is missing required columns: {', '.join(missing)}")


def load_inputs(data_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, list[MenuItem]]:
    """Read all three source files, preserving raw cell values for validation."""
    sales_path = data_dir / "sales.csv"
    feedback_path = data_dir / "feedback.csv"
    menu_path = data_dir / "menu.json"
    for path in (sales_path, feedback_path, menu_path):
        if not path.is_file():
            raise FileNotFoundError(f"Required input file not found: {path}")

    sales = pd.read_csv(sales_path, dtype=str, keep_default_na=False)
    feedback = pd.read_csv(feedback_path, dtype=str, keep_default_na=False)
    _require_columns(sales, SALES_COLUMNS, sales_path)
    _require_columns(feedback, FEEDBACK_COLUMNS, feedback_path)
    with menu_path.open(encoding="utf-8") as handle:
        raw_menu = json.load(handle)
    if not isinstance(raw_menu, list):
        raise ValueError(f"{menu_path} must contain a JSON list")
    menu = [MenuItem(**row) for row in raw_menu]
    LOGGER.info("Loaded sales=%d feedback=%d menu_items=%d", len(sales), len(feedback), len(menu))
    return sales, feedback, menu


def profile_inputs(sales: pd.DataFrame, feedback: pd.DataFrame, menu: list[MenuItem]) -> dict:
    """Return a JSON-serializable inspection summary before cleaning."""
    return {
        "sales": {"rows": int(len(sales)), "columns": list(sales.columns), "raw_types": {c: str(t) for c, t in sales.dtypes.items()}},
        "feedback": {"rows": int(len(feedback)), "columns": list(feedback.columns), "raw_types": {c: str(t) for c, t in feedback.dtypes.items()}},
        "menu": {"items": len(menu), "categories": sorted({item.category for item in menu})},
    }
