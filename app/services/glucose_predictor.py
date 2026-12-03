
from pathlib import Path

import numpy as np
import tensorflow as tf


EXPECTED_FEATURES = (
    "glucose",
    "calories",
    "heart_rate",
    "steps",
    "basal_rate",
    "carb_input",
)

LOOKBACK_STEPS = 144
FORECAST_STEPS = 12


class GlucosePredictor:
    """Research-only LSTM inference service."""

    def __init__(
        self,
        model_path="models/glucose_lstm.keras",
        data_path="data/processed/glucose_sequences.npz",
    ):
        model_path = Path(model_path)
        data_path = Path(data_path)

        if not model_path.exists():
            raise FileNotFoundError(f"Model not found: {model_path}")
        if not data_path.exists():
            raise FileNotFoundError(f"Preprocessing data not found: {data_path}")

        with np.load(data_path, allow_pickle=False) as data:
            self.feature_names = tuple(
                str(x) for x in data["feature_columns"].tolist()
            )
            self.feature_mean = data["feature_mean"].astype(np.float64)
            self.feature_std = data["feature_std"].astype(np.float64)
            self.target_mean = float(data["target_mean"])
            self.target_std = float(data["target_std"])

        if self.feature_names != EXPECTED_FEATURES:
            raise ValueError(
                "Feature order mismatch. "
                f"Expected {EXPECTED_FEATURES}, got {self.feature_names}"
            )

        if len(self.feature_mean) != len(EXPECTED_FEATURES):
            raise ValueError("Unexpected feature_mean length.")
        if len(self.feature_std) != len(EXPECTED_FEATURES):
            raise ValueError("Unexpected feature_std length.")
        if not np.isfinite(self.feature_mean).all():
            raise ValueError("feature_mean contains invalid values.")
        if not np.isfinite(self.feature_std).all():
            raise ValueError("feature_std contains invalid values.")
        if (self.feature_std <= 0).any() or self.target_std <= 0:
            raise ValueError("Scaling standard deviations must be positive.")
        if not np.isfinite([self.target_mean, self.target_std]).all():
            raise ValueError("Invalid target scaling values.")

        self.model = tf.keras.models.load_model(model_path)

        expected_input = (None, LOOKBACK_STEPS, len(EXPECTED_FEATURES))
        if tuple(self.model.input_shape) != expected_input:
            raise ValueError(
                f"Unexpected model input shape: {self.model.input_shape}"
            )

        output_shape = self.model.output_shape
        if tuple(output_shape) != (None, FORECAST_STEPS):
            raise ValueError(
                f"Unexpected model output shape: {output_shape}"
            )

    def predict(self, history):
        """
        Predict 12 future glucose values.

        history must contain 144 chronological rows and six columns
        in EXPECTED_FEATURES order. Values must be in the original
        dataset feature units, before normalization.
        """
        x = np.asarray(history, dtype=np.float64)

        expected_shape = (LOOKBACK_STEPS, len(EXPECTED_FEATURES))
        if x.shape != expected_shape:
            raise ValueError(
                f"Expected history shape {expected_shape}; received {x.shape}"
            )

        if not np.isfinite(x).all():
            raise ValueError(
                "History contains missing or non-finite values. "
                "Resolve these using a documented preprocessing policy."
            )

        # Use exactly the feature scaling saved during training.
        x_scaled = (x - self.feature_mean) / self.feature_std
        x_scaled = x_scaled.astype(np.float32)[None, :, :]

        prediction_scaled = self.model.predict(x_scaled, verbose=0)
        prediction_scaled = np.asarray(prediction_scaled).reshape(-1)

        if prediction_scaled.shape != (FORECAST_STEPS,):
            raise ValueError("Model returned an unexpected forecast shape.")
        if not np.isfinite(prediction_scaled).all():
            raise ValueError("Model returned non-finite predictions.")

        prediction = (
            prediction_scaled * self.target_std + self.target_mean
        )

        return {
            "forecast_minutes": list(range(5, 61, 5)),
            "predicted_glucose": prediction.astype(float).tolist(),
            "units": "dataset_original_units",
            "model_status": "research_prototype_not_clinically_validated",
        }
