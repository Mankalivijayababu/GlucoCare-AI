
from datetime import datetime, timezone, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends

from app.api.auth import get_current_user
from app.services.mongodb import get_database


router = APIRouter(
    prefix="/api/dashboard",
    tags=["Daily Health Dashboard"],
)

INDIA_TZ = ZoneInfo("Asia/Kolkata")


def to_iso(value):
    """Convert a datetime to an ISO-8601 UTC string."""
    if value is None:
        return None

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc).isoformat()


def serialize_blood_pressure(record):
    if record is None:
        return None

    return {
        "id": str(record["_id"]),
        "systolic": record.get("systolic"),
        "diastolic": record.get("diastolic"),
        "pulse": record.get("pulse"),
        "measured_at": to_iso(record.get("measured_at")),
    }


def serialize_food_log(record):
    return {
        "id": str(record["_id"]),
        "food_name": record.get("food_name"),
        "serving_size": record.get("serving_size"),
        "calories": record.get("calories", 0),
        "carbohydrates_g": record.get("carbohydrates_g", 0),
        "protein_g": record.get("protein_g") or 0,
        "fat_g": record.get("fat_g") or 0,
        "input_method": record.get("input_method"),
        "logged_at": to_iso(record.get("logged_at")),
    }


def serialize_glucose_prediction(record):
    if record is None:
        return None

    return {
        "prediction_id": str(record["_id"]),
        "predicted_glucose": record.get("predicted_glucose", []),
        "forecast_minutes": record.get("forecast_minutes", []),
        "units": record.get("units", "dataset_original_units"),
        "model_status": record.get("model_status"),
        "created_at": to_iso(record.get("created_at")),
    }


@router.get("")
def get_dashboard(
    current_user: dict = Depends(get_current_user),
):
    db = get_database()

    # Calculate today's date boundaries in India Standard Time.
    now_local = datetime.now(INDIA_TZ)
    today = now_local.date()

    start_local = datetime.combine(
        today,
        time.min,
        tzinfo=INDIA_TZ,
    )
    end_local = start_local + timedelta(days=1)

    # Convert the local-day boundaries to UTC for MongoDB queries.
    start_utc = start_local.astimezone(timezone.utc)
    end_utc = end_local.astimezone(timezone.utc)

    user_id = current_user["_id"]

    # --------------------------------------------------
    # 1. GLUCOSE PREDICTIONS
    # --------------------------------------------------
    glucose_records = list(
        db.glucose_predictions
        .find({"user_id": user_id})
        .sort("created_at", -1)
        .limit(5)
    )

    latest_glucose = (
        serialize_glucose_prediction(glucose_records[0])
        if glucose_records
        else None
    )

    recent_glucose = [
        serialize_glucose_prediction(record)
        for record in glucose_records
    ]

    # --------------------------------------------------
    # 2. BLOOD PRESSURE
    # --------------------------------------------------
    latest_bp_record = db.blood_pressure.find_one(
        {"user_id": user_id},
        sort=[("measured_at", -1)],
    )

    today_bp_count = db.blood_pressure.count_documents({
        "user_id": user_id,
        "measured_at": {
            "$gte": start_utc,
            "$lt": end_utc,
        },
    })

    latest_today_bp_record = db.blood_pressure.find_one(
        {
            "user_id": user_id,
            "measured_at": {
                "$gte": start_utc,
                "$lt": end_utc,
            },
        },
        sort=[("measured_at", -1)],
    )

    # --------------------------------------------------
    # 3. TODAY'S FOOD LOGS AND NUTRITION TOTALS
    # --------------------------------------------------
    food_records = list(
        db.food_logs
        .find({
            "user_id": user_id,
            "logged_at": {
                "$gte": start_utc,
                "$lt": end_utc,
            },
        })
        .sort("logged_at", -1)
        .limit(100)
    )

    total_calories = sum(
        float(record.get("calories") or 0)
        for record in food_records
    )

    total_carbohydrates = sum(
        float(record.get("carbohydrates_g") or 0)
        for record in food_records
    )

    total_protein = sum(
        float(record.get("protein_g") or 0)
        for record in food_records
    )

    total_fat = sum(
        float(record.get("fat_g") or 0)
        for record in food_records
    )

    recent_food_logs = [
        serialize_food_log(record)
        for record in food_records[:10]
    ]

    # --------------------------------------------------
    # 4. COMPLETE DASHBOARD RESPONSE
    # --------------------------------------------------
    return {
        "date": today.isoformat(),
        "timezone": "Asia/Kolkata",

        "glucose": {
            "latest_prediction": latest_glucose,
            "recent_predictions": recent_glucose,
            "total_predictions_available": len(glucose_records),
        },

        "blood_pressure": {
            "latest_reading": serialize_blood_pressure(
                latest_bp_record
            ),
            "latest_today_reading": serialize_blood_pressure(
                latest_today_bp_record
            ),
            "today_count": today_bp_count,
        },

        "nutrition": {
            "food_logs_today": len(food_records),
            "total_calories": round(total_calories, 2),
            "total_carbohydrates_g": round(
                total_carbohydrates, 2
            ),
            "total_protein_g": round(total_protein, 2),
            "total_fat_g": round(total_fat, 2),
            "recent_food_logs": recent_food_logs,
        },

        "disclaimer": (
            "Research prototype only. Glucose forecasts are "
            "not clinically validated and must not be used "
            "for insulin dosing or treatment decisions."
        ),
    }
