# Campus Pulse

**A lightweight canteen analytics pipeline built with Python.** Campus Pulse processes sample sales and feedback data, checks data quality, stores clean records in SQLite, and produces useful summaries and charts for canteen operations.

> The included dataset is small and fictional. It is intended for learning and demonstration, not operational forecasting.

## What it does

- Loads sales and feedback CSV files plus a menu JSON file.
- Profiles the input and validates records against the menu and expected formats.
- Keeps accepted rows and records rejected rows with reasons for review.
- Loads clean sales and feedback into SQLite.
- Calculates revenue, units sold, unsold quantities, demand by item/category/time slot, and feedback summaries.
- Writes manager-facing observations and recommendations, along with charts.

## Quick start

Requires Python 3.10 or newer.

```bash
git clone <your-repository-url>
cd campus-pulse
python -m venv .venv
```

Activate the environment, then install dependencies and run the pipeline:

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

**macOS / Linux**

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

The default input files are in `data/`; generated files go to `output/` and logs go to `logs/`.

## Configure paths

Use command-line options to point the pipeline at other input or output locations:

```bash
python main.py --data-dir data --output-dir output --database output/campus_pulse.db --log-dir logs
```

| Option | Default | Description |
| --- | --- | --- |
| `--data-dir` | `data/` | Folder containing `sales.csv`, `feedback.csv`, and `menu.json` |
| `--output-dir` | `output/` | Folder for reports, audit CSV, database (unless overridden), and charts |
| `--database` | `output/campus_pulse.db` | SQLite database file path |
| `--log-dir` | `logs/` | Folder for `pipeline.log` |

## Output files

After a successful run, the pipeline creates:

| Path | Contents |
| --- | --- |
| `output/campus_pulse.db` | Validated `sales` and `feedback` tables |
| `output/summary.json` | Input profile, data-quality counts, database counts, metrics, and chart paths |
| `output/recommendations.txt` | Readable observations, recommendations, and data limitations |
| `output/rejected_records.csv` | Rejected source rows with their rejection reasons |
| `output/charts/` | `top_five_items.png`, `daily_revenue.png`, `category_revenue.png`, and `wait_time_vs_rating.png` |
| `logs/pipeline.log` | Pipeline activity and failure details |

Runs replace the SQLite `sales` and `feedback` tables, so rerunning the pipeline does not append duplicate table contents. Raw input files are left unchanged.

## Sample data and metric notes

The supplied data has 100 sales rows, 40 feedback rows, and 12 menu items. See [`data/README.txt`](data/README.txt) for field definitions and source assumptions. Values are fictional, and prices are in Indian rupees (INR).

The pipeline normalizes the supported `YYYY-MM-DD` and `MM/DD/YYYY` date forms to ISO dates. Times must use 24-hour `HH:MM`. It rejects invalid values such as unknown or blank items, invalid ratings, negative quantities or waits, malformed dates, and conflicting `quantity` / `sold_quantity` values. For duplicate transaction IDs, the first row is retained and later duplicates are rejected. Each rejected row is included in the audit CSV with a reason.

Revenue is calculated as `sold_quantity * unit_price` per accepted row. Unsold quantity is `prepared_quantity - sold_quantity` per row because the sample's preparation quantity is allocated to that transaction. The rating/wait correlation is descriptive and does not show that wait time causes a particular rating.

## Project layout

```text
campus-pulse/
|-- data/                 # Sample sales, feedback, menu, and data notes
|-- tests/                # Unit tests
|-- analysis.py           # Metrics and recommendations
|-- cleaning.py           # Validation and rejection handling
|-- database.py           # SQLite setup and loading
|-- file_loader.py        # CSV/JSON loading and profiling
|-- main.py               # CLI and pipeline orchestration
|-- utils.py              # Shared constants and helpers
|-- visuals.py            # Chart generation
`-- requirements.txt
```

## Run tests

```bash
python -m unittest discover -s tests -v
```

The project uses `unittest`; runtime dependencies are listed in [`requirements.txt`](requirements.txt).
