"""SQLite schema creation, transactional loading, and query evidence."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


def connect(database_path: Path) -> sqlite3.Connection:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def load_data(database_path: Path, sales: pd.DataFrame, feedback: pd.DataFrame) -> dict[str, int]:
    """Replace pipeline-owned tables atomically so reruns cannot append duplicates."""
    with connect(database_path) as conn:
        conn.executescript("""
            DROP TABLE IF EXISTS sales;
            DROP TABLE IF EXISTS feedback;
            CREATE TABLE sales (
                transaction_id TEXT PRIMARY KEY, order_date TEXT NOT NULL, order_time TEXT NOT NULL,
                item TEXT NOT NULL, category TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity >= 0),
                unit_price REAL NOT NULL CHECK(unit_price >= 0), sold_quantity INTEGER NOT NULL CHECK(sold_quantity >= 0),
                prepared_quantity INTEGER NOT NULL CHECK(prepared_quantity >= sold_quantity),
                unsold_quantity INTEGER NOT NULL CHECK(unsold_quantity >= 0), time_slot TEXT NOT NULL,
                revenue REAL NOT NULL CHECK(revenue >= 0)
            );
            CREATE TABLE feedback (
                feedback_id TEXT PRIMARY KEY, order_date TEXT NOT NULL, item TEXT NOT NULL,
                rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                wait_minutes INTEGER NOT NULL CHECK(wait_minutes >= 0), comment TEXT NOT NULL
            );
        """)
        sales_cols = ["transaction_id", "order_date", "order_time", "item", "category", "quantity", "unit_price", "sold_quantity", "prepared_quantity", "unsold_quantity", "time_slot", "revenue"]
        feedback_cols = ["feedback_id", "order_date", "item", "rating", "wait_minutes", "comment"]
        conn.executemany(
            f"INSERT INTO sales ({','.join(sales_cols)}) VALUES ({','.join('?' for _ in sales_cols)})",
            [tuple(row) for row in sales[sales_cols].itertuples(index=False, name=None)],
        )
        conn.executemany(
            f"INSERT INTO feedback ({','.join(feedback_cols)}) VALUES ({','.join('?' for _ in feedback_cols)})",
            [tuple(row) for row in feedback[feedback_cols].itertuples(index=False, name=None)],
        )
        counts = {
            "sales_rows": conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0],
            "feedback_rows": conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0],
            "distinct_menu_items_sold": conn.execute("SELECT COUNT(DISTINCT item) FROM sales").fetchone()[0],
            "units_sold": conn.execute("SELECT COALESCE(SUM(sold_quantity), 0) FROM sales").fetchone()[0],
        }
        if counts["sales_rows"] != len(sales) or counts["feedback_rows"] != len(feedback):
            raise RuntimeError("SQLite row counts do not match accepted input counts")
        return {key: int(value) for key, value in counts.items()}
