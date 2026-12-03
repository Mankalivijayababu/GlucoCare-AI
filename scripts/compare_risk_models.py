
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, precision_score, recall_score, f1_score


def evaluate_predictions(actual, predicted, threshold, risk_type):
    """Calculate threshold-detection metrics."""
    if risk_type == "hypoglycemia":
        y_true = actual < threshold
        y_pred = predicted < threshold
    else:
        y_true = actual > threshold
        y_pred = predicted > threshold

    tn, fp, fn, tp = confusion_matrix(
        y_true, y_pred, labels=[False, True]
    ).ravel()

    return {
        "actual_events": int(y_true.sum()),
        "predicted_events": int(y_pred.sum()),
        "TP": int(tp),
        "FP": int(fp),
        "FN": int(fn),
        "TN": int(tn),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "specificity": tn / (tn + fp) if tn + fp else 0.0,
        "f1": f1_score(y_true, y_pred, zero_division=0),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input", default="reports/test_predictions.csv"
    )
    parser.add_argument(
        "--output-dir", default="reports/risk_comparison"
    )
    parser.add_argument("--low", type=float, default=70)
    parser.add_argument("--high", type=float, default=180)
    args = parser.parse_args()

    df = pd.read_csv(args.input)

    required = {
        "horizon_minutes",
        "actual_glucose",
        "baseline_prediction",
        "lstm_prediction",
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    numeric = [
        "horizon_minutes",
        "actual_glucose",
        "baseline_prediction",
        "lstm_prediction",
    ]
    for col in numeric:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=numeric)
    df = df[np.isfinite(df[numeric]).all(axis=1)]

    if df.empty:
        raise ValueError("No valid prediction rows found.")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    results = []

    for horizon, group in df.groupby("horizon_minutes", sort=True):
        actual = group["actual_glucose"].to_numpy(dtype=float)

        for risk_type, threshold in [
            ("hypoglycemia", args.low),
            ("hyperglycemia", args.high),
        ]:
            for model, column in [
                ("Persistence baseline", "baseline_prediction"),
                ("LSTM", "lstm_prediction"),
            ]:
                predicted = group[column].to_numpy(dtype=float)

                metrics = evaluate_predictions(
                    actual, predicted, threshold, risk_type
                )

                results.append({
                    "horizon_minutes": int(horizon),
                    "risk": risk_type,
                    "model": model,
                    "threshold": threshold,
                    "samples": len(group),
                    **metrics,
                })

    result_df = pd.DataFrame(results)

    output_file = output_dir / "risk_model_comparison.csv"
    result_df.to_csv(output_file, index=False)

    display_columns = [
        "horizon_minutes", "risk", "model",
        "precision", "recall", "specificity", "f1",
        "TP", "FP", "FN",
    ]

    print("\nRISK DETECTION: BASELINE VS LSTM")
    print(f"Low threshold: < {args.low}")
    print(f"High threshold: > {args.high}")
    print("\nMetrics are proportions from 0 to 1.")
    print(result_df[display_columns].to_string(
        index=False, float_format=lambda x: f"{x:.3f}"
    ))
    print(f"\nSaved comparison to: {output_file}")
    print(
        "\nResearch evaluation only. Verify units and thresholds; "
        "these metrics do not establish clinical safety."
    )


if __name__ == "__main__":
    main()
                        