"""Extract and audit hourly observations from the pinned release or a local database."""
import argparse
import json
from pathlib import Path

from kelmarsh.db import connect
from kelmarsh.forecast_data import TARGETS, hourly, inspect


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, help="Local DuckDB; otherwise use the existing release downloader")
    parser.add_argument("--output", type=Path, default=Path("data/forecasting"))
    parser.add_argument("--min-samples", type=int, default=6)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with connect(args.db) as con:
        audit = inspect(con)
        frame = hourly(con, args.min_samples)
    audit.update({
        "utc_hour_start": True,
        "min_samples": args.min_samples,
        "hourly_rows": len(frame),
        "valid_hours": frame.groupby("item_id")[list(TARGETS)].count().to_dict(),
        "first_hour": str(frame.timestamp.min()),
        "last_hour": str(frame.timestamp.max()),
    })
    frame.to_parquet(args.output / "hourly.parquet", index=False)
    report = json.dumps(audit, indent=2, default=str)
    (args.output / "coverage.json").write_text(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
