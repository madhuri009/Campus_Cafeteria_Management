"""Small business-rule tests for the Campus Pulse pipeline."""

import unittest

import pandas as pd

from cleaning import clean_feedback, clean_sales
from utils import MenuItem, parse_date, validate_non_negative


class CleaningRulesTests(unittest.TestCase):
    def setUp(self):
        self.menu = [MenuItem("ITM001", "Tea", "Beverages", 15, True)]

    def test_valid_rating_is_accepted_and_invalid_rating_is_rejected(self):
        rows = pd.DataFrame([
            {"feedback_id": "FB001", "order_date": "2026-10-05", "item": "Tea", "rating": "5", "wait_minutes": "4", "comment": "Fine"},
            {"feedback_id": "FB002", "order_date": "2026-10-05", "item": "Tea", "rating": "7", "wait_minutes": "4", "comment": "Fine"},
        ])
        accepted, rejected = clean_feedback(rows, self.menu)
        self.assertEqual(len(accepted), 1)
        self.assertEqual(len(rejected), 1)
        self.assertIn("rating", rejected.iloc[0]["reason"])

    def test_negative_quantity_is_rejected_with_reason(self):
        row = pd.DataFrame([{"transaction_id": "TX0001", "order_date": "2026-10-05", "order_time": "08:00",
                             "item": "Tea", "category": "Beverages", "quantity": "-1", "unit_price": "15",
                             "sold_quantity": "-1", "prepared_quantity": "2", "time_slot": "Breakfast"}])
        accepted, rejected = clean_sales(row, self.menu)
        self.assertTrue(accepted.empty)
        self.assertIn("non-negative", rejected.iloc[0]["reason"])

    def test_supported_date_formats_normalize_to_iso(self):
        self.assertEqual(parse_date("10/11/2026").isoformat(), "2026-10-11")

    def test_non_negative_helper(self):
        self.assertTrue(validate_non_negative([0, 1, 2]))
        self.assertFalse(validate_non_negative([1, -1]))


if __name__ == "__main__":
    unittest.main()
