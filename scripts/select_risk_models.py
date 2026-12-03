
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.metrics import (
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score,
)


def scalar_value(array):
    return float(np.asarray(array).reshape(-1)[0])


def inverse_glucose(values, mean, std):
    return values * std + mean


def metrics(actual, predicted, risk, threshold):
    if risk == "hypoglycemia":
        true_events = actual < threshold
        predicted_events = predicted < threshold
    else:
        true_events = actual > threshold
        predicted_events = predicted > threshold

    tn, fp, fn, tp = confusion_matrix(
        true_events, predicted_events, labels=[False, True]
    ).ravel()

    return {
        "actual_events": int(true_events.sum()),
        "predicted_events": int(predicted_events.sum()),
        "TP": int(tp),
        "FP": int(fp),
        "FN": int(fn),
        "TN": int(tn),
        "precision": precision_score(
            true_events, predicted_events, zero_division=0
        ),
        "recall": recall_score(
            true_events, predicted_events, zero_division=0
        ),
        "specificity": tn / (tn + fp) if tn + fp else 0.0,
        "f1": f1_score(
            true_events, predicted_events, zero_division=0
        ),
    }


def evaluate_split(model, data, split, feature_index, feature_mean,
                   feature_std, target_mean, target_std, low, high):
    X = data[f"X_{split}"].astype(np.float32)
    y = data[f"y_{split}"].astype(np.float32)

    actual = inverse_glucose(y, target_mean, target_std)

    # Persistence baseline: repeat the latest observed glucose
    # for every forecast step.
    last_glucose_scaled = X[:, -1, feature_index]
    last_glucose = inverse_glucose(
        last_glucose_scaled, feature_mean, feature_std
    )
    baseline = np.repeat(last_glucose[:, None], y.shape[1], axis=1)

    lstm_scaled = model.predict(X, verbose=0)
    lstm_scaled = np.asarray(lstm_scaled).reshape(y.shape)
    lstm = inverse_glucose(lstm_scaled, target_mean, target_std)

    rows = []
    predictions = {}

    for step in range(y.shape[1]):
        horizon = (step + 1) * 5
        actual_step = actual[:, step]

        for risk, threshold in [
            ("hypoglycemia", low),
            ("hyperglycemia", high),
        ]:
            for model_name, pred_matrix in [
                ("Persistence baseline", baseline),
                ("LSTM", lstm),
            ]:
                pred_step = pred_matrix[:, step]
                result = metrics(
                    actual_step, pred_step, risk, threshold
                )
                rows.append({
                    "split": split,
                    "horizon_minutes": horizon,
                    "risk": risk,
                    "model": model_name,
                    **result,
                })
                predictions[(horizon, risk, model_name)] = (
                    actual_step, pred_step
                )

    return pd.DataFrame(rows), predictions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--data", default="data/processed/glucose_sequences.npz"
    )
    parser.add_argument(
        "--model", default="models/glucose_lstm.keras"
    )
    parser.add_argument(
        "--output-dir", default="reports/hybrid_risk_selection"
    )
    parser.add_argument("--low", type=float, default=70)
    parser.add_argument("--high", type=float, default=180)
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    with np.load(args.data, allow_pickle=True) as data:
        feature_names = [
            str(x) for x in data["feature_columns"].tolist()
        ]
        if "glucose" not in feature_names:
            raise ValueError(
                f"'glucose' not found in features: {feature_names}"
            )

        feature_index = feature_names.index("glucose")
        feature_mean = float(data["feature_mean"][feature_index])
        feature_std = float(data["feature_std"][feature_index])
        target_mean = scalar_value(data["target_mean"])
        target_std = scalar_value(data["target_std"])

        if feature_std == 0 or target_std == 0:
            raise ValueError("Invalid scaling standard deviation.")

        model = tf.keras.models.load_model(args.model)

        validation, _ = evaluate_split(
            model, data, "validation", feature_index,
            feature_mean, feature_std, target_mean, target_std,
            args.low, args.high,
        )

        # Choose a model independently for each risk and horizon,
        # using validation F1 only. Ties favor the baseline.
        choices = (
            validation.sort_values(
                ["horizon_minutes", "risk", "f1"],
                ascending=[True, True, False],
            )
            .drop_duplicates(["horizon_minutes", "risk"])
            [["horizon_minutes", "risk", "model", "f1"]]
            .rename(columns={
                "model": "selected_model",
                "f1": "validation_selected_f1",
            })
        )

        validation.to_csv(
            output_dir / "validation_model_comparison.csv",
            index=False,
        )
        choices.to_csv(
            output_dir / "selected_models.csv", index=False
        )

        # Evaluate the validation-selected choices on test data.
        test, _ = evaluate_split(
            model, data, "test", feature_index,
            feature_mean, feature_std, target_mean, target_std,
            args.low, args.high,
        )

    final = choices.merge(
        test,
        left_on=["horizon_minutes", "risk", "selected_model"],
        right_on=["horizon_minutes", "risk", "model"],
        how="left",
    )

    final.to_csv(
        output_dir / "selected_model_test_results.csv",
        index=False,
    )

    print("\nVALIDATION MODEL COMPARISON")
    print(validation[
        ["horizon_minutes", "risk", "model",
         "precision", "recall", "specificity", "f1"]
    ].to_string(index=False, float_format=lambda x: f"{x:.3f}"))

    print("\nMODEL CHOICES BASED ON VALIDATION F1")
    print(choices.to_string(index=False))

    print("\nTEST RESULTS FOR VALIDATION-SELECTED MODELS")
    print(final[
        ["horizon_minutes", "risk", "selected_model",
         "validation_selected_f1", "precision", "recall",
         "specificity", "f1", "TP", "FP", "FN"]
    ].to_string(index=False, float_format=lambda x: f"{x:.3f}"))

    print(f"\nReports saved to: {output_dir}")
    print(
        "\nThresholds are exploratory assumptions. "
        "Verify units and scaling against the preprocessing script. "
        "This experiment does not establish clinical safety."
    )


if __name__ == "__main__":
    main()
