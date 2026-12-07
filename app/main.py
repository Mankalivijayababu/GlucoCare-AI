
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi.middleware.cors import CORSMiddleware
from bson import ObjectId
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
from app.api.blood_pressure import router as blood_pressure_router
from app.api.food_logs import router as food_logs_router
from app.api.dashboard import router as dashboard_router
from app.api.glucose_dataset import router as glucose_dataset_router
import os

from app.api.auth import router as auth_router, get_current_user
from app.services.mongodb import (
    connect_to_mongodb,
    close_mongodb,
    get_database,
)
from app.services.glucose_predictor import GlucosePredictor


predictor = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global predictor

    try:
        connect_to_mongodb()
        predictor = GlucosePredictor()
        yield
    finally:
        predictor = None
        close_mongodb()


app = FastAPI(
    title="Type 1 Diabetes Monitoring API",
    description=(
        "Research prototype for glucose forecasting "
        "and health-data monitoring. Not for clinical decisions."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ADD CORS HERE
frontend_origins = os.getenv(
    "FRONTEND_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in frontend_origins.split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Your existing request models, endpoints and router registrations
# remain unchanged.


class GlucosePredictionRequest(BaseModel):
    history: list[list[float]] = Field(
        ...,
        min_length=144,
        max_length=144,
        description=(
            "144 chronological samples at 5-minute intervals. "
            "Feature order: glucose, calories, heart_rate, "
            "steps, basal_rate, carb_input."
        ),
    )


@app.get("/")
def root():
    return {
        "message": "Type 1 Diabetes Monitoring API",
        "docs": "/docs",
        "status": "running",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy" if predictor is not None else "not_ready",
        "model_loaded": predictor is not None,
    }


@app.post("/api/glucose/predict")
def predict_glucose(
    request: GlucosePredictionRequest,
    current_user: dict = Depends(get_current_user),
):
    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Glucose prediction model is not ready.",
        )

    try:
        # Generate the forecast using the existing LSTM predictor.
        prediction = predictor.predict(request.history)

        if not isinstance(prediction, dict):
            raise ValueError("Unexpected prediction response format.")

        predicted_values = prediction.get("predicted_glucose")
        forecast_minutes = prediction.get("forecast_minutes")

        if not isinstance(predicted_values, list) or not isinstance(
            forecast_minutes, list
        ):
            raise ValueError(
                "Prediction response must contain predicted_glucose "
                "and forecast_minutes lists."
            )

        if len(predicted_values) != 12 or len(forecast_minutes) != 12:
            raise ValueError(
                "Expected 12 glucose predictions and 12 forecast time points."
            )

        # Save the forecast against the authenticated user's MongoDB ID.
        db = get_database()

        record = {
            "user_id": current_user["_id"],
            "predicted_glucose": predicted_values,
            "forecast_minutes": forecast_minutes,
            "units": prediction.get(
                "units", "dataset_original_units"
            ),
            "model_status": prediction.get(
                "model_status",
                "research_prototype_not_clinically_validated",
            ),
            "created_at": datetime.now(timezone.utc),
        }

        result = db.glucose_predictions.insert_one(record)

        # Preserve the existing prediction response and add its database ID.
        response = dict(prediction)
        response["prediction_id"] = str(result.inserted_id)

        return response

    except (ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        # Details remain in the backend logs, not in the client response.
        print(f"Glucose prediction or history save failed: {exc}")
        raise HTTPException(
            status_code=500,
            detail="Prediction or history saving failed. Check backend logs.",
        ) from exc



   
@app.get("/api/glucose/history")
def get_glucose_history(
    current_user: dict = Depends(get_current_user),
):
    db = get_database()

    records = (
        db.glucose_predictions
        .find({"user_id": current_user["_id"]})
        .sort("created_at", -1)
        .limit(50)
    )

    history = []

    for record in records:
        created_at = record.get("created_at")

        if created_at and created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        elif created_at:
            created_at = created_at.astimezone(timezone.utc)

        history.append({
            "prediction_id": str(record["_id"]),
            "predicted_glucose": record.get("predicted_glucose", []),
            "forecast_minutes": record.get("forecast_minutes", []),
            "units": record.get("units", "dataset_original_units"),
            "model_status": record.get("model_status"),
            "created_at": created_at.isoformat() if created_at else None,
        })

    return {"history": history}


# Register API routers
app.include_router(auth_router)
app.include_router(blood_pressure_router)
app.include_router(food_logs_router)
app.include_router(dashboard_router)
app.include_router(glucose_dataset_router)
