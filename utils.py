"""Shared paths, date parsing, and small domain helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Iterable

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
OUTPUT_DIR = ROOT_DIR / "output"
LOG_DIR = ROOT_DIR / "logs"
DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y")
ID_PATTERN = re.compile(r"^(?:TX\d{4}|FB\d{3})$")


def parse_date(value: object) -> date:
    """Parse documented ISO dates and the intentional MM/DD/YYYY variant."""
    text = str(value).strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"unsupported or invalid date: {text!r}")


@dataclass(frozen=True)
class MenuItem:
    item_id: str
    item: str
    category: str
    standard_price: float
    is_vegetarian: bool

    def is_valid_price(self) -> bool:
        return self.standard_price >= 0


@dataclass
class PipelineRun:
    """Simple state record used to report pipeline completion."""
    started_at: datetime
    status: str = "running"
    message: str = ""

    def finish(self, status: str, message: str = "") -> None:
        self.status = status
        self.message = message


def validate_non_negative(values: Iterable[float]) -> bool:
    return all(value >= 0 for value in values)
