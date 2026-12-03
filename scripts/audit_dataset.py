import argparse
from pathlib import Path
import json
import pandas as pd

EXPECTED_COLUMNS = [
    "time", "glucose", "calories", "heart_rate", "steps",
    "basal_rate", "bolus_volume_delivered", "carb_input"
]

def main():
    parser = argparse.ArgumentParser(description="Audit HUPA-UCM preprocessed CSV files.")
    parser.add_argument("--data-dir", required=True, help="Folder containing participant CSV files")
    parser.add_argument("--output-dir", default="reports", help="Folder for audit reports")
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    csv_files = sorted(data_dir.glob("*.csv"))
    if not csv_files:
        raise SystemExit(f"No CSV files found in: {data_dir}")

    summaries = []
    total_rows = 0

    for path in csv_files:
        try:
            # HUPA-UCM preprocessed CSV files are semicolon-separated.
            df = pd.read_csv(path, sep=";")
            missing_cols = [c for c in EXPECTED_COLUMNS if c not in df.columns]
            if missing_cols:
                summaries.append({
                    "participant_file": path.name,
                    "rows": len(df),
                    "columns": len(df.columns),
                    "missing_expected_columns": ", ".join(missing_cols),
                    "error": "Expected columns missing; check delimiter/schema",
                })
                continue

            df["time_parsed"] = pd.to_datetime(df["time"], errors="coerce")
            times = df["time_parsed"].dropna().sort_values()
            intervals = times.diff().dt.total_seconds().div(60).dropna()
            glucose = pd.to_numeric(df["glucose"], errors="coerce")

            row = {
                "participant_file": path.name,
                "rows": int(len(df)),
                "columns": int(len(df.columns)),
                "start_time": times.min().isoformat() if len(times) else None,
                "end_time": times.max().isoformat() if len(times) else None,
                "invalid_timestamps": int(df["time_parsed"].isna().sum()),
                "duplicate_timestamps": int(df["time_parsed"].duplicated().sum()),
                "median_interval_minutes": float(intervals.median()) if len(intervals) else None,
                "glucose_missing": int(glucose.isna().sum()),
                "glucose_min": float(glucose.min()) if glucose.notna().any() else None,
                "glucose_median": float(glucose.median()) if glucose.notna().any() else None,
                "glucose_max": float(glucose.max()) if glucose.notna().any() else None,
                "missing_values_total": int(df[EXPECTED_COLUMNS].isna().sum().sum()),
                "missing_expected_columns": "",
                "error": "",
            }
            for col in EXPECTED_COLUMNS:
                row[f"missing_{col}"] = int(df[col].isna().sum())
            summaries.append(row)
            total_rows += len(df)
        except Exception as exc:
            summaries.append({
                "participant_file": path.name,
                "rows": None,
                "error": str(exc),
            })

    report = pd.DataFrame(summaries)
    report.to_csv(output_dir / "participant_audit.csv", index=False)

    valid = report[report["rows"].notna()] if "rows" in report.columns else pd.DataFrame()
    overview = {
        "data_directory": str(data_dir.resolve()),
        "csv_files_found": len(csv_files),
        "files_audited": int(len(valid)),
        "total_rows_in_successfully_parsed_files": int(valid["rows"].sum()) if not valid.empty else 0,
        "note": "Counts are raw rows, not independent training examples. Validate data quality and split by time/participant before model training."
    }
    with open(output_dir / "dataset_overview.json", "w", encoding="utf-8") as f:
        json.dump(overview, f, indent=2)

    print("Dataset audit complete.")
    print(json.dumps(overview, indent=2))
    print(f"Participant report: {output_dir / 'participant_audit.csv'}")
    print(f"Overview: {output_dir / 'dataset_overview.json'}")

if __name__ == "__main__":
    main()
