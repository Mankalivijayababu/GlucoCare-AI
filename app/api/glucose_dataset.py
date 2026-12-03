
from pathlib import Path

import numpy as np

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.auth import get_current_user


router = APIRouter(
    prefix="/api/glucose/dataset",
    tags=["Glucose Research Dataset"],
)

DATASET_PATH = Path("data/processed/glucose_sequences.npz")

EXPECTED_FEATURES = [
    "glucose",
    "calories",
    "heart_rate",
    "steps",
    "basal_rate",
    "carb_input",
]

LOOKBACK_STEPS = 144


def load_dataset_sample(split: str, index: int):
    if not DATASET_PATH.exists():
        raise FileNotFoundError("Processed glucose dataset was not found.")

    array_key = {
        "train": "X_train",
        "validation": "X_validation",
        "test": "X_test",
    }[split]

    with np.load(DATASET_PATH, allow_pickle=False) as data:

        required_keys = [
            array_key,
            "feature_columns",
            "feature_mean",
            "feature_std",
        ]

        for key in required_keys:
            if key not in data:
                raise ValueError(f"Missing dataset array: {key}")

        features = [
            str(value)
            for value in data["feature_columns"].tolist()
        ]

        if features != EXPECTED_FEATURES:
            raise ValueError("Dataset feature order does not match the LSTM.")

        samples = data[array_key]

        if samples.ndim != 3 or samples.shape[1:] != (144, 6):
            raise ValueError("Unexpected dataset sample dimensions.")

        if index < 0 or index >= len(samples):
            raise IndexError("Requested dataset sample does not exist.")

        feature_mean = data["feature_mean"].astype(np.float64)
        feature_std = data["feature_std"].astype(np.float64)

        if (
            feature_mean.shape != (6,)
            or feature_std.shape != (6,)
            or not np.isfinite(feature_mean).all()
            or not np.isfinite(feature_std).all()
            or (feature_std <= 0).any()
        ):
            raise ValueError("Invalid dataset scaling information.")

        # Get one normalized historical sample.
        normalized_sample = samples[index].astype(np.float64)

        if not np.isfinite(normalized_sample).all():
            raise ValueError("Dataset sample contains invalid values.")

        # Reverse training-time feature normalization.
        original_sample = (
            normalized_sample * feature_std + feature_mean
        )

        if not np.isfinite(original_sample).all():
            raise ValueError("Recovered sample contains invalid values.")

        return original_sample.tolist()


@router.get("/sample")
def get_dataset_sample(
    split: str = Query(default="test", pattern="^(train|validation|test)$"),
    index: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_current_user),
):
    try:
        history = load_dataset_sample(split, index)

        return {
            "success": True,
            "message": "Research dataset sample loaded successfully.",
            "source": "HUPA-UCM Diabetes Dataset",
            "data_type": "research_dataset_sample_not_personal_patient_data",
            "split": split,
            "sample_index": index,
            "lookback_steps": LOOKBACK_STEPS,
            "sampling_interval_minutes": 5,
            "forecast_horizon_minutes": 60,
            "feature_columns": EXPECTED_FEATURES,
            "history": history,
            "requires_user_acknowledgement": True,
        }

    except IndexError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc
