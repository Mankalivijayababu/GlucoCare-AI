
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class FoodLogCreate(BaseModel):
    food_name: str = Field(..., min_length=1, max_length=120)
    serving_size: str = Field(..., min_length=1, max_length=100)
    calories: float = Field(..., ge=0, le=20000)
    carbohydrates_g: float = Field(..., ge=0, le=2000)
    protein_g: float | None = Field(default=None, ge=0, le=1000)
    fat_g: float | None = Field(default=None, ge=0, le=1000)

    input_method: Literal["manual", "image", "voice"] = "manual"
    logged_at: datetime | None = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "food_name": "Idli",
                "serving_size": "2 medium pieces",
                "calories": 150,
                "carbohydrates_g": 30,
                "protein_g": 4,
                "fat_g": 1,
                "input_method": "manual"
            }
        }
    )


class FoodLogResponse(BaseModel):
    id: str
    food_name: str
    serving_size: str
    calories: float
    carbohydrates_g: float
    protein_g: float | None = None
    fat_g: float | None = None
    input_method: str
    logged_at: datetime
