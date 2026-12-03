
import numpy as np
import pandas as pd

npz_path = "data/processed/glucose_sequences.npz"
csv_path = "reports/test_predictions.csv"

df = pd.read_csv(csv_path)
df = df[df["horizon_minutes"] == 5].reset_index(drop=True)

with np.load(npz_path, allow_pickle=True) as data:
    X = data["X_test"]
    y = data["y_test"]

    features = [str(v) for v in data["feature_columns"].tolist()]
    glucose_idx = features.index("glucose")

    feature_mean = float(data["feature_mean"][glucose_idx])
    feature_std = float(data["feature_std"][glucose_idx])
    target_mean = float(np.asarray(data["target_mean"]).reshape(-1)[0])
    target_std = float(np.asarray(data["target_std"]).reshape(-1)[0])

    # Expected first-step targets and persistence predictions.
    actual_npz = y[:, 0] * target_std + target_mean
    baseline_npz = (
        X[:, -1, glucose_idx] * feature_std + feature_mean
    )

    print("NPZ test windows:", len(X))
    print("CSV 5-minute rows:", len(df))

    if len(X) != len(df):
        print("ERROR: Row counts differ; do not compare row-by-row.")
    else:
        print(
            "Maximum actual-glucose difference:",
            np.max(np.abs(actual_npz - df["actual_glucose"].to_numpy()))
        )
        print(
            "Maximum baseline difference:",
            np.max(np.abs(
                baseline_npz - df["baseline_prediction"].to_numpy()
            ))
        )
        print("\nFirst five values:")
        print(pd.DataFrame({
            "actual_npz": actual_npz[:5],
            "actual_csv": df["actual_glucose"].to_numpy()[:5],
            "baseline_npz": baseline_npz[:5],
            "baseline_csv": df["baseline_prediction"].to_numpy()[:5],
        }).to_string(index=False))
