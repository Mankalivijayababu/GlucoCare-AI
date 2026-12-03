"""Prepare leakage-aware one-hour glucose forecasting sequences.

Expected CSV format: semicolon-delimited HUPA-UCM preprocessed participant files.
Each sample uses the previous 12 hours (144 five-minute rows) to predict the
next hour (12 five-minute glucose values). Original files are never modified.

This is a research prototype, not a medical device.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "glucose",
    "calories",
    "heart_rate",
    "steps",
    "basal_rate",
    "carb_input",
]
TIME_COLUMN = "time"
TARGET_COLUMN = "glucose"
EXPECTED_INTERVAL_MINUTES = 5


def read_participant(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, sep=";")
    required = {TIME_COLUMN, *FEATURE_COLUMNS}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"{path.name} is missing required columns: {sorted(missing)}")

    df[TIME_COLUMN] = pd.to_datetime(df[TIME_COLUMN], errors="coerce")
    for col in FEATURE_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=[TIME_COLUMN, TARGET_COLUMN]).sort_values(TIME_COLUMN)
    # Duplicate timestamps should not occur according to the audit; guard anyway.
    df = df.drop_duplicates(subset=[TIME_COLUMN], keep="first").reset_index(drop=True)
    return df


def split_by_time(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Chronological 70/15/15 row split; windows never cross split boundaries."""
    n = len(df)
    a, b = int(n * 0.70), int(n * 0.85)
    return {"train": df.iloc[:a].copy(), "validation": df.iloc[a:b].copy(), "test": df.iloc[b:].copy()}


def make_windows(
    split_frames: list[tuple[str, pd.DataFrame]],
    lookback: int,
    horizon: int,
    stride: int,
    max_windows_per_participant: int,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    xs, ys, owners, timestamps = [], [], [], []
    for participant, frame in split_frames:
        # Split each sequence again at timestamp gaps; do not bridge missing time.
        frame = frame.sort_values(TIME_COLUMN).reset_index(drop=True)
        minutes = frame[TIME_COLUMN].diff().dt.total_seconds().div(60)
        segment_ids = minutes.ne(EXPECTED_INTERVAL_MINUTES).cumsum().to_numpy()

        x_values = frame[FEATURE_COLUMNS].to_numpy(dtype=np.float32)
        y_values = frame[TARGET_COLUMN].to_numpy(dtype=np.float32)
        time_values = frame[TIME_COLUMN].astype("int64").to_numpy()

        participant_x, participant_y, participant_t = [], [], []
        for segment_id in np.unique(segment_ids):
            indices = np.flatnonzero(segment_ids == segment_id)
            if len(indices) < lookback + horizon:
                continue
            # Segment IDs are contiguous in sorted order; select its row range.
            start, end = int(indices[0]), int(indices[-1]) + 1
            for target_start in range(start + lookback, end - horizon + 1, stride):
                participant_x.append(x_values[target_start - lookback:target_start])
                participant_y.append(y_values[target_start:target_start + horizon])
                participant_t.append(time_values[target_start:target_start + horizon])

        if not participant_x:
            continue
        if len(participant_x) > max_windows_per_participant:
            chosen = np.sort(rng.choice(len(participant_x), max_windows_per_participant, replace=False))
            participant_x = [participant_x[i] for i in chosen]
            participant_y = [participant_y[i] for i in chosen]
            participant_t = [participant_t[i] for i in chosen]

        xs.extend(participant_x)
        ys.extend(participant_y)
        owners.extend([participant] * len(participant_x))
        timestamps.extend(participant_t)

    if not xs:
        return (
            np.empty((0, lookback, len(FEATURE_COLUMNS)), dtype=np.float32),
            np.empty((0, horizon), dtype=np.float32),
            np.empty((0,), dtype="U32"),
            np.empty((0, horizon), dtype=np.int64),
        )
    return (
        np.asarray(xs, dtype=np.float32),
        np.asarray(ys, dtype=np.float32),
        np.asarray(owners, dtype="U32"),
        np.asarray(timestamps, dtype=np.int64),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", required=True, help="Folder containing participant CSV files")
    parser.add_argument("--output-dir", default="data/processed", help="Output folder")
    parser.add_argument("--lookback-hours", type=int, default=12)
    parser.add_argument("--horizon-hours", type=int, default=1)
    parser.add_argument("--stride", type=int, default=3, help="Window stride in rows; 3 = every 15 minutes")
    parser.add_argument("--max-train-windows-per-participant", type=int, default=3000)
    parser.add_argument("--max-eval-windows-per-participant", type=int, default=1500)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(data_dir.glob("*.csv"))
    if not files:
        raise SystemExit(f"No CSV files found in: {data_dir}")

    lookback = args.lookback_hours * 60 // EXPECTED_INTERVAL_MINUTES
    horizon = args.horizon_hours * 60 // EXPECTED_INTERVAL_MINUTES
    if lookback < 1 or horizon < 1 or args.stride < 1:
        raise SystemExit("Lookback, horizon, and stride must be positive.")

    parsed: dict[str, pd.DataFrame] = {}
    quality_rows = []
    for path in files:
        df = read_participant(path)
        if df.empty:
            quality_rows.append({"participant": path.name, "rows_used": 0, "status": "empty_after_parse"})
            continue
        parsed[path.stem] = df
        quality_rows.append({
            "participant": path.name,
            "rows_used": len(df),
            "start_time": str(df[TIME_COLUMN].min()),
            "end_time": str(df[TIME_COLUMN].max()),
            "negative_bolus_rows_excluded_from_features": int((pd.to_numeric(df.get("bolus_volume_delivered", pd.Series(dtype=float)), errors="coerce") < 0).sum()),
            "status": "parsed",
        })

    # The four anomalous negative bolus readings were reported in the audit.
    # bolus_volume_delivered is deliberately not a feature until its meaning is verified.
    participant_splits = {name: split_by_time(df) for name, df in parsed.items()}
    train_frames = [(name, splits["train"]) for name, splits in participant_splits.items()]
    val_frames = [(name, splits["validation"]) for name, splits in participant_splits.items()]
    test_frames = [(name, splits["test"]) for name, splits in participant_splits.items()]

    rng = np.random.default_rng(args.seed)
    X_train_raw, y_train_raw, p_train, t_train = make_windows(
        train_frames, lookback, horizon, args.stride, args.max_train_windows_per_participant, rng
    )
    X_val_raw, y_val_raw, p_val, t_val = make_windows(
        val_frames, lookback, horizon, args.stride, args.max_eval_windows_per_participant, rng
    )
    X_test_raw, y_test_raw, p_test, t_test = make_windows(
        test_frames, lookback, horizon, args.stride, args.max_eval_windows_per_participant, rng
    )

    if len(X_train_raw) == 0 or len(X_val_raw) == 0 or len(X_test_raw) == 0:
        raise SystemExit("One split has no windows. Check dataset length and lookback/horizon settings.")

    # Fit feature scaling on training windows only. Flatten time and sample axes.
    flat_train = X_train_raw.reshape(-1, len(FEATURE_COLUMNS))
    feature_mean = flat_train.mean(axis=0)
    feature_std = flat_train.std(axis=0)
    feature_std[feature_std == 0] = 1.0
    glucose_index = FEATURE_COLUMNS.index(TARGET_COLUMN)
    target_mean = float(feature_mean[glucose_index])
    target_std = float(feature_std[glucose_index])

    def scale_x(x: np.ndarray) -> np.ndarray:
        return ((x - feature_mean) / feature_std).astype(np.float32)

    def scale_y(y: np.ndarray) -> np.ndarray:
        return ((y - target_mean) / target_std).astype(np.float32)

    np.savez_compressed(
        out_dir / "glucose_sequences.npz",
        X_train=scale_x(X_train_raw), y_train=scale_y(y_train_raw),
        X_validation=scale_x(X_val_raw), y_validation=scale_y(y_val_raw),
        X_test=scale_x(X_test_raw), y_test=scale_y(y_test_raw),
        participants_train=p_train, participants_validation=p_val, participants_test=p_test,
        target_times_test=t_test,
        feature_columns=np.asarray(FEATURE_COLUMNS),
        feature_mean=feature_mean, feature_std=feature_std,
        target_mean=np.asarray(target_mean), target_std=np.asarray(target_std),
    )

    pd.DataFrame(quality_rows).to_csv(out_dir / "preprocessing_participant_report.csv", index=False)
    summary = {
        "source_directory": str(data_dir.resolve()),
        "participant_files_found": len(files),
        "participants_parsed": len(parsed),
        "input_features": FEATURE_COLUMNS,
        "excluded_feature_pending_data_dictionary_review": "bolus_volume_delivered",
        "lookback_hours": args.lookback_hours,
        "lookback_steps": lookback,
        "forecast_horizon_hours": args.horizon_hours,
        "forecast_steps": horizon,
        "sampling_interval_minutes": EXPECTED_INTERVAL_MINUTES,
        "window_stride_rows": args.stride,
        "train_windows": len(X_train_raw),
        "validation_windows": len(X_val_raw),
        "test_windows": len(X_test_raw),
        "split_method": "chronological per participant, then windows formed within each split",
        "scaling": "feature means/stds fitted on training windows only; target uses training glucose mean/std",
        "warning": "Research prototype only. Confirm dataset feature units/definitions and evaluate clinically relevant risk thresholds before use.",
    }
    (out_dir / "preprocessing_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("Preprocessing complete.")
    print(json.dumps(summary, indent=2))
    print(f"Sequences: {out_dir / 'glucose_sequences.npz'}")
    print(f"Participant report: {out_dir / 'preprocessing_participant_report.csv'}")


if __name__ == "__main__":
    main()
