
from datetime import datetime, timezone
from typing import Literal

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.auth import get_current_user
from app.schemas.food_log import FoodLogCreate, FoodLogResponse
from app.services.food_intake_service import FoodIntakeService
from app.services.mongodb import get_database

from io import BytesIO

from fastapi import UploadFile, File, HTTPException
from PIL import Image, UnidentifiedImageError

from app.services.food_image_service import food_image_service



router = APIRouter(
    prefix="/api/food-logs",
    tags=["Food Logs"]
)


# ==================================================
# 1. REQUEST MODELS
# ==================================================

class FoodTextEstimateRequest(BaseModel):
    description: str = Field(
        min_length=1,
        max_length=1000,
    )


class FoodNutritionSelectionRequest(BaseModel):
    fdc_id: int = Field(gt=0)
    serving_grams: float = Field(gt=0, le=5000)


class FoodNutritionConfirmationRequest(BaseModel):
    fdc_id: int = Field(gt=0)
    serving_grams: float = Field(gt=0, le=5000)

    input_method: Literal["manual", "image", "voice"] = "manual"

    logged_at: datetime | None = None


# ==================================================
# 2. ESTIMATE FOOD FROM TEXT
# ==================================================

@router.post("/estimate-text")
def estimate_food_from_text(
    payload: FoodTextEstimateRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Parse food text and retrieve possible USDA food matches.

    Nothing is saved to MongoDB.
    """

    service = FoodIntakeService()

    try:
        result = service.process_food_text(
            payload.description
        )

        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc

    finally:
        service.close()


# ==================================================
# 3. CALCULATE SELECTED FOOD NUTRITION
# ==================================================

@router.post("/calculate-selection")
def calculate_selected_food(
    payload: FoodNutritionSelectionRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Calculate nutrition for a selected USDA food record.

    This endpoint does not save anything.
    """

    service = FoodIntakeService()

    try:
        result = service.calculate_selected_food(
            fdc_id=payload.fdc_id,
            serving_grams=payload.serving_grams,
        )

        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc

    finally:
        service.close()


# ==================================================
# 4. CONFIRM FOOD AND SAVE TO MONGODB
# ==================================================

@router.post(
    "/confirm",
    response_model=FoodLogResponse,
    status_code=201,
)
def confirm_and_save_food(
    payload: FoodNutritionConfirmationRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Explicit user confirmation.

    Recalculates nutrition using the USDA food ID and serving weight,
    then saves the result for the authenticated user.
    """

    service = FoodIntakeService()

    try:
        # Never trust nutrition values supplied by the frontend.
        # Retrieve them again from USDA.
        nutrition = service.calculate_selected_food(
            fdc_id=payload.fdc_id,
            serving_grams=payload.serving_grams,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc

    finally:
        service.close()

    db = get_database()

    now = datetime.now(timezone.utc)

    logged_at = payload.logged_at or now

    food_name = nutrition["food_name"]
    serving_size = f"{payload.serving_grams:g} g"

    record = {
        "user_id": current_user["_id"],
        "food_name": food_name,
        "serving_size": serving_size,
        "calories": nutrition["nutrition_for_serving"]["calories"],
        "carbohydrates_g":
            nutrition["nutrition_for_serving"]["carbohydrates_g"],
        "protein_g": nutrition["nutrition_for_serving"]["protein_g"],
        "fat_g": nutrition["nutrition_for_serving"]["fat_g"],
        "input_method": payload.input_method,
        "logged_at": logged_at,
        "created_at": now,

        # Keep the original nutrition source traceable.
        "fdc_id": nutrition["fdc_id"],
        "nutrition_source": nutrition["source"],
        "serving_grams": payload.serving_grams,
    }

    result = db.food_logs.insert_one(record)

    return FoodLogResponse(
        id=str(result.inserted_id),
        food_name=record["food_name"],
        serving_size=record["serving_size"],
        calories=record["calories"],
        carbohydrates_g=record["carbohydrates_g"],
        protein_g=record["protein_g"],
        fat_g=record["fat_g"],
        input_method=record["input_method"],
        logged_at=record["logged_at"],
    )


# ==================================================
# 5. EXISTING MANUAL FOOD LOG CREATION
# ==================================================

@router.post(
    "",
    response_model=FoodLogResponse,
    status_code=201,
)
def create_food_log(
    payload: FoodLogCreate,
    current_user: dict = Depends(get_current_user),
):
    """
    Existing manual food-log creation route.
    """

    db = get_database()

    food_name = payload.food_name.strip()
    serving_size = payload.serving_size.strip()

    if not food_name or not serving_size:
        raise HTTPException(
            status_code=422,
            detail="Food name and serving size cannot be empty.",
        )

    now = datetime.now(timezone.utc)

    record = {
        "user_id": current_user["_id"],
        "food_name": food_name,
        "serving_size": serving_size,
        "calories": payload.calories,
        "carbohydrates_g": payload.carbohydrates_g,
        "protein_g": payload.protein_g,
        "fat_g": payload.fat_g,
        "input_method": payload.input_method,
        "logged_at": payload.logged_at or now,
        "created_at": now,
    }

    result = db.food_logs.insert_one(record)

    return FoodLogResponse(
        id=str(result.inserted_id),
        food_name=record["food_name"],
        serving_size=record["serving_size"],
        calories=record["calories"],
        carbohydrates_g=record["carbohydrates_g"],
        protein_g=record["protein_g"],
        fat_g=record["fat_g"],
        input_method=record["input_method"],
        logged_at=record["logged_at"],
    )


# ==================================================
# 6. GET FOOD LOGS
# ==================================================

@router.get(
    "",
    response_model=list[FoodLogResponse],
)
def get_food_logs(
    current_user: dict = Depends(get_current_user),
):
    db = get_database()

    records = (
        db.food_logs
        .find({"user_id": current_user["_id"]})
        .sort("logged_at", -1)
        .limit(100)
    )

    return [
        FoodLogResponse(
            id=str(record["_id"]),
            food_name=record["food_name"],
            serving_size=record["serving_size"],
            calories=record["calories"],
            carbohydrates_g=record["carbohydrates_g"],
            protein_g=record.get("protein_g"),
            fat_g=record.get("fat_g"),
            input_method=record["input_method"],
            logged_at=record["logged_at"],
        )
        for record in records
    ]


# ==================================================
# 7. DELETE FOOD LOG
# ==================================================

@router.delete("/{log_id}")
def delete_food_log(
    log_id: str,
    current_user: dict = Depends(get_current_user),
):
    if not ObjectId.is_valid(log_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid food log ID.",
        )

    db = get_database()

    result = db.food_logs.delete_one({
        "_id": ObjectId(log_id),
        "user_id": current_user["_id"],
    })

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Food log not found.",
        )

    return {
        "message": "Food log deleted successfully."
    }


@router.post("/recognize-image")
async def recognize_food_image(
    file: UploadFile = File(...),
    current_user=Depends(get_current_user)
):
    """
    Recognize Indian food from an uploaded image.

    This endpoint only predicts food.
    It does not calculate nutrition or save food logs.
    """

    allowed_types = {
        "image/jpeg",
        "image/png",
        "image/webp"
    }

    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, JPEG, PNG and WEBP images are supported."
        )

    try:
        contents = await file.read(10 * 1024 * 1024 + 1)

        if not contents:
            raise HTTPException(
                status_code=400,
                detail="Uploaded image is empty."
            )

        if len(contents) > 10 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="Image size must not exceed 10 MB."
            )

        # Verify that the uploaded content is a valid image
        try:
            with Image.open(BytesIO(contents)) as img:
                img.verify()

            with Image.open(BytesIO(contents)) as img:
                image = img.convert("RGB")

        except (UnidentifiedImageError, OSError):
            raise HTTPException(
                status_code=400,
                detail="Invalid or corrupted image."
            )

        # Run CNN prediction
        result = food_image_service.predict(
            image=image,
            top_k=3
        )

        return {
            "success": True,
            "message": "Food image recognized successfully.",
            "input_method": "image",
            "prediction": result,
            "requires_user_confirmation": True,
            "automatically_saved": False
        }

    finally:
        await file.close()

