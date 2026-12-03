
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.auth import get_current_user
from app.schemas.blood_pressure import (
    BloodPressureCreate,
    BloodPressureResponse,
)
from app.services.mongodb import get_database


router = APIRouter(
    prefix="/api/blood-pressure",
    tags=["Blood Pressure"],
)


@router.post(
    "",
    response_model=BloodPressureResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_blood_pressure(
    payload: BloodPressureCreate,
    current_user: dict = Depends(get_current_user),
):
    if payload.systolic <= payload.diastolic:
        raise HTTPException(
            status_code=422,
            detail="Systolic pressure must be greater than diastolic pressure.",
        )

    db = get_database()
    measured_at = payload.measured_at or datetime.now(timezone.utc)

    record = {
        "user_id": current_user["_id"],
        "systolic": payload.systolic,
        "diastolic": payload.diastolic,
        "pulse": payload.pulse,
        "measured_at": measured_at,
        "created_at": datetime.now(timezone.utc),
    }

    result = db.blood_pressure.insert_one(record)

    return BloodPressureResponse(
        id=str(result.inserted_id),
        systolic=record["systolic"],
        diastolic=record["diastolic"],
        pulse=record["pulse"],
        measured_at=record["measured_at"],
    )


@router.get("", response_model=list[BloodPressureResponse])
def list_blood_pressure(
    current_user: dict = Depends(get_current_user),
):
    db = get_database()

    records = (
        db.blood_pressure
        .find({"user_id": current_user["_id"]})
        .sort("measured_at", -1)
        .limit(100)
    )

    return [
        BloodPressureResponse(
            id=str(record["_id"]),
            systolic=record["systolic"],
            diastolic=record["diastolic"],
            pulse=record.get("pulse"),
            measured_at=record["measured_at"],
        )
        for record in records
    ]


@router.delete("/{reading_id}")
def delete_blood_pressure(
    reading_id: str,
    current_user: dict = Depends(get_current_user),
):
    if not ObjectId.is_valid(reading_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid blood pressure reading ID.",
        )

    db = get_database()

    result = db.blood_pressure.delete_one({
        "_id": ObjectId(reading_id),
        "user_id": current_user["_id"],
    })

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Blood pressure reading not found.",
        )

    return {
        "message": "Blood pressure reading deleted successfully."
    }
