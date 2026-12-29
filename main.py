"""Command-line entry point for the Campus Pulse data engineering pipeline."""

from __future__ import annotations

import argparse
import json
import logging
from datetime import datetime
from pathlib import Path

from analysis import analyze
from cleaning import clean_all
from database import load_data
from file_loader import load_inputs, profile_inputs
from utils import DATA_DIR, LOG_DIR, OUTPUT_DIR, PipelineRun
from visuals import create_charts


def configure_logging(log_dir: Path) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[logging.FileHandler(log_dir / "pipeline.log", encoding="utf-8"), logging.StreamHandler()], force=True)


def run_pipeline(data_dir: Path = DATA_DIR, output_dir: Path = OUTPUT_DIR, database_path: Path | None = None, log_dir: Path = LOG_DIR) -> dict:
    configure_logging(log_dir)
    logger = logging.getLogger("campus_pulse")
    run = PipelineRun(started_at=datetime.now().astimezone())
    database_path = database_path or output_dir / "campus_pulse.db"
    output_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Pipeline started; inputs=%s output=%s", data_dir, output_dir)
    try:
        raw_sales, raw_feedback, menu = load_inputs(data_dir)
        profile = profile_inputs(raw_sales, raw_feedback, menu)
        sales, feedback, rejected = clean_all(raw_sales, raw_feedback, menu)
        rejected.to_csv(output_dir / "rejected_records.csv", index=False)
        counts = {"input_sales": len(raw_sales), "accepted_sales": len(sales), "input_feedback": len(raw_feedback),
                  "accepted_feedback": len(feedback), "rejected_total": len(rejected),
                  "rejected_sales": int((rejected.record_type == "sales").sum()) if not rejected.empty else 0,
                  "rejected_feedback": int((rejected.record_type == "feedback").sum()) if not rejected.empty else 0}
        db_counts = load_data(database_path, sales, feedback)
        metrics = analyze(sales, feedback)
        chart_paths = create_charts(sales, output_dir / "charts", feedback)
        report = {"run_status": "success", "started_at": run.started_at.isoformat(), "input_profile": profile,
                  "data_quality": counts, "database": {"path": str(database_path), **db_counts},
                  "metrics": metrics, "charts": chart_paths}
        with (output_dir / "summary.json").open("w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2, ensure_ascii=False, allow_nan=False)
            handle.write("\n")
        report_lines = ["Campus Pulse findings", "=====================", "", "Observations:"]
        report_lines.extend(f"- {line}" for line in metrics["observations"])
        report_lines.extend(["", "Recommendations:"])
        report_lines.extend(f"- {line}" for line in metrics["recommendations"])
        report_lines.extend(["", f"Data quality: {counts['accepted_sales']} of {counts['input_sales']} sales rows accepted; "
                             f"{counts['accepted_feedback']} of {counts['input_feedback']} feedback rows accepted. See rejected_records.csv for reasons.",
                             "Limitation: this is a small synthetic sample; the rating/wait association is descriptive and is not evidence of causation."])
        (output_dir / "recommendations.txt").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
        run.finish("success", "Pipeline completed")
        logger.info("Database loaded: %s", db_counts)
        logger.info("Pipeline completed successfully")
        print(json.dumps({"status": run.status, "data_quality": counts, "database": db_counts,
                          "total_revenue_inr": metrics["summary"]["total_revenue_inr"],
                          "total_units_sold": metrics["summary"]["total_units_sold"], "output_dir": str(output_dir)}, indent=2))
        return report
    except Exception as exc:
        run.finish("failed", str(exc))
        logger.exception("Pipeline failed: %s", exc)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean, store, analyse and report synthetic Campus Pulse data.")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR, help="folder containing sales.csv, feedback.csv and menu.json")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR, help="folder for database, audit, report and charts")
    parser.add_argument("--database", type=Path, default=None, help="optional SQLite path (default: OUTPUT_DIR/campus_pulse.db)")
    parser.add_argument("--log-dir", type=Path, default=LOG_DIR, help="folder for pipeline.log")
    args = parser.parse_args()
    run_pipeline(args.data_dir, args.output_dir, args.database, args.log_dir)


if __name__ == "__main__":
    main()
