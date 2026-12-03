
from pathlib import Path

import numpy as np
import tensorflow as tf
from huggingface_hub import hf_hub_download


# ==========================================
# MODEL CONFIGURATION
# ==========================================

HF_REPO_ID = "mvb999/glucocare-ai-models"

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


# ==========================================
# GLUCOSE PREDICTION SERVICE
# ==========================================

class GlucosePredictor:
    """Research-only LSTM inference service."""

    def __init__(self):

        # Download trained model from Hugging Face
        model_path = Path(
            hf_hub_download(
                repo_id=HF_REPO_ID,
                filename="glucose_lstm.keras",
                repo_type="model",
            )
        )

        # Download preprocessing metadata
        data_path = Path(
            hf_hub_download(
                repo_id=HF_REPO_ID,
                filename="glucose_metadata.npz",
                repo_type="model",
            )
        )

        # ======================================
        # LOAD PREPROCESSING METADATA
        # ======================================

        if not model_path.exists():
            raise FileNotFoundError(
                f"Glucose model not found: {model_path}"
            )

        if not data_path.exists():
            raise FileNotFoundError(
                f"Glucose metadata not found: {data_path}"
            )

        with np.load(data_path, allow_pickle=False) as data:

            self.feature_names = tuple(
                str(x) for x in data["feature_columns"].tolist()
            )

            self.feature_mean = data["feature_mean"].astype(
                np.float64
            )

            self.feature_std = data["feature_std"].astype(
                np.float64
            )

            self.target_mean = float(data["target_mean"])
            self.target_std = float(data["target_std"])

        # ======================================
        # VALIDATE FEATURE CONFIGURATION
        # ======================================

        if self.feature_names != EXPECTED_FEATURES:
            raise ValueError(
                "Feature order mismatch. "
                f"Expected {EXPECTED_FEATURES}, "
                f"got {self.feature_names}"
            )

        if len(self.feature_mean) != len(EXPECTED_FEATURES):
            raise ValueError("Unexpected feature_mean length.")

        if len(self.feature_std) != len(EXPECTED_FEATURES):
            raise ValueError("Unexpected feature_std length.")

        if not np.isfinite(self.feature_mean).all():
            raise ValueError(
                "feature_mean contains invalid values."
            )

        if not np.isfinite(self.feature_std).all():
            raise ValueError(
                "feature_std contains invalid values."
            )

        if (
            (self.feature_std <= 0).any()
            or self.target_std <= 0
        ):
            raise ValueError(
                "Scaling standard deviations must be positive."
            )

        if not np.isfinite(
            [self.target_mean, self.target_std]
        ).all():
            raise ValueError(
                "Invalid target scaling values."
            )

        # ======================================
        # LOAD TRAINED LSTM MODEL
        # ======================================

        self.model = tf.keras.models.load_model(
            str(model_path)
        )

        expected_input = (
            None,
            LOOKBACK_STEPS,
            len(EXPECTED_FEATURES),
        )

        if tuple(self.model.input_shape) != expected_input:
            raise ValueError(
                "Unexpected model input shape: "
                f"{self.model.input_shape}"
            )

        output_shape = self.model.output_shape

        if tuple(output_shape) != (
            None,
            FORECAST_STEPS,
        ):
            raise ValueError(
                "Unexpected model output shape: "
                f"{output_shape}"
            )

        print("Glucose LSTM loaded successfully!")
        print("Input shape:", self.model.input_shape)
        print("Output shape:", self.model.output_shape)

    # ======================================
    # GLUCOSE PREDICTION
    # ======================================

    def predict(self, history):
        """
        Predict 12 future glucose values.

        history must contain 144 chronological rows
        and six columns in EXPECTED_FEATURES order.

        Values must be in original dataset feature units,
        before normalization.
        """

        x = np.asarray(
            history,
            dtype=np.float64
        )

        expected_shape = (
            LOOKBACK_STEPS,
            len(EXPECTED_FEATURES),
        )

        if x.shape != expected_shape:
            raise ValueError(
                f"Expected history shape {expected_shape}; "
                f"received {x.shape}"
            )

        if not np.isfinite(x).all():
            raise ValueError(
                "History contains missing or non-finite values. "
                "Resolve these using a documented preprocessing policy."
            )

        # Apply the exact feature scaling used during training
        x_scaled = (
            x - self.feature_mean
        ) / self.feature_std

        x_scaled = x_scaled.astype(
            np.float32
        )[None, :, :]

        # Generate forecast
        prediction_scaled = self.model.predict(
            x_scaled,
            verbose=0
        )

        prediction_scaled = np.asarray(
            prediction_scaled
        ).reshape(-1)

        if prediction_scaled.shape != (
            FORECAST_STEPS,
        ):
            raise ValueError(
                "Model returned an unexpected forecast shape."
            )

        if not np.isfinite(prediction_scaled).all():
            raise ValueError(
                "Model returned non-finite predictions."
            )

        # Convert predictions back to original target scale
        prediction = (
            prediction_scaled * self.target_std
            + self.target_mean
        )

        return {
            "forecast_minutes": list(
                range(5, 61, 5)
            ),

            "predicted_glucose": (
                prediction.astype(float).tolist()
            ),

            "units": "dataset_original_units",

            "model_status": (
                "research_prototype_not_clinically_validated"
            ),
        }
