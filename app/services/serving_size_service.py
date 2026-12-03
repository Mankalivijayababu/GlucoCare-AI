
import math
from typing import Optional


class ServingSizeService:
    """
    Convert food quantities into grams.

    Direct mass conversions are supported.
    Household measures require a verified food-specific
    conversion or an explicitly supplied weight.
    """

    UNIT_CONVERSIONS = {
        "g": 1.0,
        "gram": 1.0,
        "grams": 1.0,
        "kg": 1000.0,
        "kilogram": 1000.0,
        "kilograms": 1000.0,
        "mg": 0.001,
        "milligram": 0.001,
        "milligrams": 0.001,
    }

    HOUSEHOLD_UNITS = {
        "piece", "pieces",
        "cup", "cups",
        "bowl", "bowls",
        "plate", "plates",
        "tablespoon", "tablespoons", "tbsp",
        "teaspoon", "teaspoons", "tsp",
        "slice", "slices",
        "serving", "servings",
    }

    @staticmethod
    def _normalize_unit(unit: str) -> str:
        if not isinstance(unit, str):
            return ""

        unit = unit.strip().lower()

        aliases = {
            "kgs": "kg",
            "kilogram": "kg",
            "kilograms": "kg",
            "gram": "g",
            "grams": "g",
            "milligram": "mg",
            "milligrams": "mg",
            "pcs": "pieces",
            "pc": "piece",
            "tablespoon": "tablespoons",
            "teaspoon": "teaspoons",
        }

        return aliases.get(unit, unit)

    @classmethod
    def estimate(
        cls,
        food_name: str,
        quantity: float,
        unit: str,
        verified_grams_per_unit: Optional[float] = None,
        conversion_source: Optional[str] = None,
    ) -> dict:

        if not isinstance(food_name, str) or not food_name.strip():
            raise ValueError("Food name cannot be empty.")

        try:
            quantity = float(quantity)
        except (TypeError, ValueError):
            raise ValueError("Quantity must be a valid number.")

        if not math.isfinite(quantity) or quantity <= 0:
            raise ValueError("Quantity must be a finite positive number.")

        if quantity > 10000:
            raise ValueError("Quantity is too large.")

        food_name = food_name.strip()
        unit = cls._normalize_unit(unit)

        if not unit:
            raise ValueError("Serving unit cannot be empty.")

        # Direct mass conversion.
        if unit in cls.UNIT_CONVERSIONS:

            grams = quantity * cls.UNIT_CONVERSIONS[unit]

            if not math.isfinite(grams) or not 0 < grams <= 50000:
                raise ValueError("Calculated serving weight is invalid.")

            return {
                "food_name": food_name,
                "quantity": quantity,
                "unit": unit,
                "quantity_in_grams": round(grams, 2),
                "conversion_method": "direct_weight_conversion",
                "conversion_source": "User-provided mass measurement",
                "requires_weight_confirmation": False,
                "status": "weight_available",
            }

        # Verified household conversion.
        if verified_grams_per_unit is not None:

            try:
                verified_grams_per_unit = float(verified_grams_per_unit)
            except (TypeError, ValueError):
                raise ValueError("Invalid verified serving weight.")

            if (
                not math.isfinite(verified_grams_per_unit)
                or verified_grams_per_unit <= 0
                or verified_grams_per_unit > 50000
            ):
                raise ValueError("Verified grams per unit is invalid.")

            if not isinstance(conversion_source, str) or not conversion_source.strip():
                raise ValueError("A conversion source is required.")

            grams = quantity * verified_grams_per_unit

            if not math.isfinite(grams) or not 0 < grams <= 50000:
                raise ValueError("Calculated serving weight is invalid.")

            return {
                "food_name": food_name,
                "quantity": quantity,
                "unit": unit,
                "quantity_in_grams": round(grams, 2),
                "grams_per_unit": verified_grams_per_unit,
                "conversion_method": "verified_household_conversion",
                "conversion_source": conversion_source.strip(),
                "requires_weight_confirmation": True,
                "status": "weight_estimated",
            }

        # Household measurement without verified conversion.
        if unit in cls.HOUSEHOLD_UNITS:

            return {
                "food_name": food_name,
                "quantity": quantity,
                "unit": unit,
                "quantity_in_grams": None,
                "conversion_method": None,
                "conversion_source": None,
                "requires_weight_confirmation": True,
                "status": "weight_required",
                "message": (
                    "A verified serving weight or user-confirmed "
                    "weight is required for this measurement."
                ),
            }

        raise ValueError(f"Unsupported serving unit: {unit}")
