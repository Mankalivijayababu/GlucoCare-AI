
from app.services.food_text_parser import parse_food_description
from app.services.serving_size_service import ServingSizeService
from app.services.nutrition_service import NutritionService


# Common Indian food plural forms and spelling variations.
FOOD_NAME_ALIASES = {
    "idlis": "idli",
    "idly": "idli",
    "idlys": "idli",
    "dosas": "dosa",
    "samosas": "samosa",
    "chapatis": "chapati",
    "rotis": "roti",
    "biryanis": "biryani",
    "parathas": "paratha",
    "vadas": "vada",
    "puris": "puri",
    "pakoras": "pakora",
    "kachoris": "kachori",
    "uttapams": "uttapam",
}


def normalize_food_name(food_name: str) -> str:
    """
    Normalize common food plurals and spelling variations.

    Only the final word is normalized, preserving multi-word
    food names such as 'chicken biryanis'.
    """

    words = food_name.strip().split()

    if not words:
        return food_name

    last_word = words[-1].lower()
    normalized_word = FOOD_NAME_ALIASES.get(last_word, last_word)

    words[-1] = normalized_word

    return " ".join(words)


class FoodIntakeService:
    """
    Processes food descriptions and calculates nutrition.

    This service never writes to MongoDB.
    Saving is handled separately by an explicit API confirmation.
    """

    def __init__(self):
        self.nutrition_service = NutritionService()

    def close(self):
        self.nutrition_service.close()

    def process_food_text(self, description: str) -> dict:
        """
        Parse food descriptions, normalize food names, estimate
        serving weights, and retrieve USDA nutrition options.
        """

        if not isinstance(description, str) or not description.strip():
            raise ValueError("Food description cannot be empty.")

        parsed = parse_food_description(description)

        if not parsed.get("items"):
            raise ValueError(
                "No food items could be identified in the description."
            )

        processed_items = []

        for item in parsed["items"]:

            original_food_name = item["food_name"]

            # Normalize plural forms before serving estimation and USDA search.
            food_name = normalize_food_name(original_food_name)

            quantity = item["quantity"]
            unit = item["unit"]

            serving = ServingSizeService.estimate(
                food_name=food_name,
                quantity=quantity,
                unit=unit,
            )

            result = {
                **item,
                "food_name": food_name,
                "original_food_name": original_food_name,
                "quantity_in_grams": serving["quantity_in_grams"],
                "serving_status": serving["status"],
                "conversion_method": serving["conversion_method"],
                "conversion_source": serving["conversion_source"],
                "requires_weight_confirmation":
                    serving["requires_weight_confirmation"],
                "nutrition_options": [],
                "selected_nutrition": None,
                "requires_food_selection": False,
            }

            # Search USDA even when serving weight is unknown.
            try:
                matches = self.nutrition_service.search_foods(
                    query=food_name,
                    page_size=10,
                )

                result["nutrition_options"] = matches
                result["requires_food_selection"] = bool(matches)

                if matches:
                    result["nutrition_status"] = "selection_required"
                else:
                    result["nutrition_status"] = "no_nutrition_match"

            except (RuntimeError, ValueError) as exc:
                result["nutrition_status"] = "search_error"
                result["nutrition_error"] = str(exc)

            # A food match does not establish the consumed serving weight.
            if serving["quantity_in_grams"] is None:
                if result["nutrition_options"]:
                    result["nutrition_status"] = "serving_weight_required"

            processed_items.append(result)

        return {
            "original_text": description,
            "items": processed_items,
            "requires_user_review": True,
            "requires_user_confirmation": True,
            "automatically_saved": False,
        }

    def calculate_selected_food(
        self,
        fdc_id: int,
        serving_grams: float,
    ) -> dict:
        """
        Retrieve nutrition for a selected USDA food record.

        No database operation takes place here.
        """

        result = self.nutrition_service.get_food_nutrition(
            fdc_id=fdc_id,
            serving_grams=serving_grams,
        )

        result["requires_user_confirmation"] = True
        result["automatically_saved"] = False

        return result
