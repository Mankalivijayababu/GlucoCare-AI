import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.services.glucose_predictor import GlucosePredictor

def main():
    predictor = GlucosePredictor()

    with np.load(
        "data/processed/glucose_sequences.npz",
        allow_pickle=False,
    ) as data:
        x_test = data["X_test"]
        feature_mean = data["feature_mean"]
        feature_std = data["feature_std"]

    # Restore the first test window to the original feature units.
    raw_history = (
        x_test[0].astype(np.float64) * feature_std + feature_mean
    )

    result = predictor.predict(raw_history)

    saved = pd.read_csv("reports/test_predictions.csv")
    saved = saved[saved["horizon_minutes"].isin(range(5, 61, 5))]

    # Rows in the saved report are grouped by test window, then horizon.
    first_window = saved.iloc[:12]["lstm_prediction"].to_numpy(float)
    new_predictions = np.asarray(result["predicted_glucose"])

    if len(first_window) != 12:
        raise AssertionError(
            "Could not locate the 12 saved predictions for the first window."
        )

    difference = np.abs(first_window - new_predictions)
    print("Forecast horizons:", result["forecast_minutes"])
    print("Saved predictions:", np.round(first_window, 5))
    print("New predictions:  ", np.round(new_predictions, 5))
    print("Maximum absolute difference:", float(difference.max()))

    if not np.allclose(first_window, new_predictions, rtol=1e-5, atol=1e-3):
        raise AssertionError(
            "Inference predictions differ from the saved model output."
        )

    print("\nPASS: inference matches the saved test predictions.")
    print("Note: this validates inference parity, not clinical accuracy.")


if __name__ == "__main__":
    main()
