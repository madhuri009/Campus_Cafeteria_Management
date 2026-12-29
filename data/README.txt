Campus Pulse sample data (synthetic)
====================================

All records in these files are fictional and were generated for practice. They contain no real student names, phone numbers, or personal IDs. Transaction and feedback IDs are synthetic labels. The files are deliberately small (100 sales rows, 40 feedback rows, 12 menu items) for quick processing on a student laptop.

Files and columns
-----------------
sales.csv: transaction_id (synthetic row label); order_date; order_time (24-hour local time); item; category; quantity (units on the transaction); unit_price (INR per unit); sold_quantity (units sold for this transaction); prepared_quantity (units prepared and allocated to this transaction); time_slot.
feedback.csv: feedback_id (synthetic label); order_date; item; rating (intended range 1-5); wait_minutes; comment (short fictional feedback text).
menu.json: item_id (synthetic menu key); item; category; standard_price (INR); is_vegetarian (Boolean).

Conventions and assumptions
---------------------------
Currency is Indian rupees (INR); prices are whole rupees. Dates are intended as YYYY-MM-DD and times use 24-hour HH:MM. Categories are Meals, Snacks, and Beverages. Time slots are Breakfast, Lunch, and Evening. The menu has 12 items. Sales quantity and sold_quantity normally match. prepared_quantity is an allocated amount on the same transaction row, so it can be compared directly with sold_quantity on that row. When both are available and comparable, unsold quantity = prepared_quantity - sold_quantity. Do not sum a repeated batch-preparation total as if it were a per-transaction allocation.

Data preparation exercise
-------------------------
The sample intentionally includes: a duplicate transaction_id, a blank item and category, a negative quantity/sold_quantity, an invalid feedback rating (7), and dates in inconsistent formats. The pipeline retains the first row for the duplicate transaction ID and rejects the later duplicate, blank item, negative quantity, and invalid rating. It parses YYYY-MM-DD plus the one MM/DD/YYYY variant as month/day/year, then normalizes accepted dates to YYYY-MM-DD. It records every rejected row with an explanation in output/rejected_records.csv and never edits the raw inputs. Missing or malformed values are rejected explicitly.
