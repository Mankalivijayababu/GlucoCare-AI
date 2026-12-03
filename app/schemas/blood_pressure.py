
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class BloodPressureCreate(BaseModel):
    systolic: int = Field(..., ge=50, le=300)
    diastolic: int = Field(..., ge=30, le=200)
    pulse: int | None = Field(default=None, ge=20, le=250)
    measured_at: datetime | None = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "systolic": 120,
                "diastolic": 80,
                "pulse": 72,
                "measured_at": "2026-10-22T09:00:00+05:30"
            }
        }
    )


class BloodPressureResponse(BaseModel):
    id: str
    systolic: int
    diastolic: int
    pulse: int | None = None
    measured_at: datetime
