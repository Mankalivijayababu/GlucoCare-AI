
import re
from typing import Optional


UNIT_ALIASES = {
    "g": "g",
    "gram": "g",
    "grams": "g",
    "kg": "kg",
    "kilogram": "kg",
    "kilograms": "kg",
    "ml": "ml",
    "milliliter": "ml",
    "milliliters": "ml",
    "l": "l",
    "liter": "l",
    "liters": "l",
    "cup": "cup",
    "cups": "cup",
    "tbsp": "tablespoon",
    "tablespoon": "tablespoon",
    "tablespoons": "tablespoon",
    "tsp": "teaspoon",
    "teaspoon": "teaspoon",
    "teaspoons": "teaspoon",
    "piece": "piece",
    "pieces": "piece",
    "pc": "piece",
    "pcs": "piece",
    "serving": "serving",
    "servings": "serving",
    "plate": "plate",
    "plates": "plate",
    "bowl": "bowl",
    "bowls": "bowl",
}


NUMBER_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


def parse_number(value: str) -> Optional[float]:
    value = value.strip().lower()

    if value in NUMBER_WORDS:
        return float(NUMBER_WORDS[value])

    try:
        return float(value)
    except ValueError:
        return None


def parse_food_description(description: str) -> dict:
    if not description or not description.strip():
        raise ValueError("Food description cannot be empty.")

    text = description.strip().lower()

    number_pattern = (
        r"(?:"
        + "|".join(NUMBER_WORDS.keys())
        + r"|\d+(?:\.\d+)?(?:/\d+)?"
        + r")"
    )

    unit_pattern = "|".join(
        re.escape(unit)
        for unit in sorted(UNIT_ALIASES, key=len, reverse=True)
    )

    items = []

    pattern = re.compile(
        rf"\b({number_pattern})\s+"
        rf"(?:(?P<unit>{unit_pattern})\s+)?"
        rf"(?P<food>.+?)"
        rf"(?=\s*(?:,|;|\band\b|$))",
        re.IGNORECASE,
    )

    for match in pattern.finditer(text):
        quantity_text = match.group(1)

        if "/" in quantity_text:
            numerator, denominator = quantity_text.split("/")
            quantity = float(numerator) / float(denominator)
        else:
            quantity = parse_number(quantity_text)

        if quantity is None:
            continue

        unit_text = match.group("unit")
        food_name = match.group("food").strip(" ,.-")

        # Remove connecting words after serving units.
        food_name = re.sub(r"^(?:of|of the)\s+", "", food_name)

        if not food_name:
            continue

        if unit_text:
            unit = UNIT_ALIASES[unit_text.lower()]
        else:
            unit = "piece"

        items.append({
            "food_name": food_name,
            "quantity": quantity,
            "unit": unit,
            "quantity_in_grams": None,
            "needs_serving_confirmation": unit not in {"g", "kg"},
        })

    return {
        "original_text": description,
        "items": items,
        "requires_user_review": True,
    }
