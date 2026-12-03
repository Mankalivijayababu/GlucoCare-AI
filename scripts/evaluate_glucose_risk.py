
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score,
)


def evaluate_threshold(group, threshold, kind):
    """Evaluate threshold classification for one glucose-risk category."""
    actual = group["actual_glucose"].to_numpy(dtype=float)
    predicted = group["lstm_prediction"].to_numpy(dtype=float)

    if kind == "hypo":
        actual_positive = actual < threshold
        predicted_positive = predicted < threshold
    else:
        actual_positive = actual > threshold
        predicted_positive = predicted > threshold

    tn, fp, fn, tp = confusion_matrix(
        actual_positive,
        predicted_positive,
        labels=[False, True],
    ).ravel()

    return {
        "samples": len(group),
        "actual_events": int(actual_positive.sum()),
        "predicted_events": int(predicted_positive.sum()),
        "TP": int(tp),
        "FP": int(fp),
        "FN": int(fn),
        "TN": int(tn),
        "precision": precision_score(
            actual_positive, predicted_positive, zero_division=0
        ),
        "recall_sensitivity": recall_score(
            actual_positive, predicted_positive, zero_division=0
        ),
        "specificity": tn / (tn + fp) if (tn + fp) else 0.0,
        "f1": f1_score(
            actual_positive, predicted_positive, zero_division=0
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        default="reports/test_predictions.csv",
    )
    parser.add_argument(
        "--output-dir",
        default="reports/risk_evaluation",
    )
    parser.add_argument("--low", type=float, default=70)
    parser.add_argument("--high", type=float, default=180)
    args = parser.parse_args()

    data = pd.read_csv(args.input)

    required = {
        "participant",
        "target_time_unix",
        "horizon_minutes",
        "actual_glucose",
        "lstm_prediction",
    }
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    numeric_cols = [
        "target_time_unix",
        "horizon_minutes",
        "actual_glucose",
        "lstm_prediction",
    ]
    for col in numeric_cols:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    data = data.dropna(
        subset=["participant", *numeric_cols]
    ).copy()

    data = data[
        np.isfinite(data["actual_glucose"])
        & np.isfinite(data["lstm_prediction"])
    ]

    if data.empty:
        raise ValueError("No valid prediction rows found.")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    results = []

    # Evaluate every forecast horizon separately, then overall.
    groups = [
        (f"{int(h)}_min", group)
        for h, group in data.groupby("horizon_minutes")
    ]
    groups.append(("all_horizons", data))

    for horizon, group in groups:
        for risk, threshold, kind in [
            ("hypoglycemia", args.low, "hypo"),
            ("hyperglycemia", args.high, "hyper"),
        ]:
            result = evaluate_threshold(group, threshold, kind)
            results.append({
                "horizon": horizon,
                "risk": risk,
                "threshold": threshold,
                **result,
            })

    report = pd.DataFrame(results)
    report.to_csv(
        output_dir / "risk_metrics_by_horizon.csv",
        index=False,
    )

    print("\nGLUCOSE RISK CLASSIFICATION RESULTS")
    print(f"Threshold assumptions: low < {args.low}; high > {args.high}")
    print("Verify glucose units and thresholds against the dataset documentation.")
    print("\n", report.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    print(f"\nSaved: {output_dir / 'risk_metrics_by_horizon.csv'}")
    print("Research evaluation only; not a clinically validated alert system.")


if __name__ == "__main__":
    main()
