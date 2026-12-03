import os
import re
from typing import Any

import httpx
from dotenv import load_dotenv


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)

load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

USDA_API_KEY = os.getenv("USDA_API_KEY")

BASE_URL = "https://api.nal.usda.gov/fdc/v1"

NUTRIENT_IDS = {
    "calories": {"1008", "2048"},
    "protein_g": {"1003"},
    "fat_g": {"1004"},
    "carbohydrates_g": {"1005"},
    "fiber_g": {"1079"},
}


# ==================================================
# 2. NUTRITION SERVICE
# ==================================================

class NutritionService:
    """Retrieve and rank nutrition data from USDA FoodData Central."""

    def __init__(self):
        if not USDA_API_KEY:
            raise RuntimeError(
                "USDA_API_KEY is missing. Check the project-root .env file."
            )

        self.client = httpx.Client(
            base_url=BASE_URL,
            timeout=20.0,
        )

    def close(self):
        self.client.close()

    # ==================================================
    # 3. USDA API REQUEST
    # ==================================================

    def _request(self, endpoint: str, params: dict) -> Any:
        request_params = {
            **params,
            "api_key": USDA_API_KEY,
        }

        try:
            response = self.client.get(
                endpoint,
                params=request_params,
            )
            response.raise_for_status()
            return response.json()

        except httpx.TimeoutException as exc:
            raise RuntimeError(
                "USDA nutrition service timed out."
            ) from exc

        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            error_detail = exc.response.text[:1000]

            # Never expose the USDA API key in logs or exceptions.
            if USDA_API_KEY:
                error_detail = error_detail.replace(
                    USDA_API_KEY,
                    "[REDACTED]",
                )

            print("\n========== USDA API DEBUG ==========")
            print("HTTP Status:", status_code)
            print("Endpoint:", endpoint)
            print("Error Response:", error_detail)
            print("====================================\n")

            if status_code == 429:
                message = "USDA API rate limit reached."
            elif status_code in (401, 403):
                message = "USDA API authentication failed."
            elif status_code == 400:
                message = f"USDA Bad Request: {error_detail}"
            else:
                message = (
                    f"USDA nutrition service returned HTTP {status_code}."
                )

            raise RuntimeError(message) from exc

        except httpx.RequestError as exc:
            raise RuntimeError(
                "Could not connect to USDA FoodData Central."
            ) from exc

    # ==================================================
    # 4. NUTRIENT EXTRACTION
    # ==================================================

    @staticmethod
    def _extract_nutrients(food_nutrients: list) -> dict:
        result = {
            "calories": None,
            "carbohydrates_g": None,
            "protein_g": None,
            "fat_g": None,
            "fiber_g": None,
        }

        for item in food_nutrients:
            nutrient = item.get("nutrient") or {}

            candidate_ids = {
                str(value)
                for value in (
                    nutrient.get("id"),
                    nutrient.get("number"),
                    item.get("nutrientId"),
                )
                if value is not None
            }

            value = item.get("amount")
            if value is None:
                value = item.get("value")

            if value is None:
                continue

            try:
                value = float(value)
            except (TypeError, ValueError):
                continue

            for field, accepted_ids in NUTRIENT_IDS.items():
                if candidate_ids.intersection(accepted_ids):
                    result[field] = value
                    break

        return result

    # ==================================================
    # 5. TEXT NORMALIZATION
    # ==================================================

    @staticmethod
    def _normalize(text: str) -> str:
        text = text.lower()
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        return " ".join(text.split())

    # ==================================================
    # 6. FOOD TOKEN NORMALIZATION
    # ==================================================

    @staticmethod
    def _food_tokens(text: str) -> set:
        tokens = re.findall(
            r"[a-z]+(?:-[a-z]+)*",
            text.lower().replace(",", " "),
        )

        normalized = set()

        for token in tokens:
            if token.endswith("ies") and len(token) > 4:
                token = token[:-3] + "y"
            elif token.endswith(
                ("ches", "shes", "xes", "zes", "oes")
            ):
                token = token[:-2]
            elif (
                token.endswith("s")
                and len(token) > 3
                and not token.endswith(("ss", "us", "is"))
            ):
                token = token[:-1]

            normalized.add(token)

        return normalized

    # ==================================================
    # 7. FOOD MATCHING AND RANKING
    # ==================================================

    @classmethod
    def _rank_food(cls, query: str, description: str) -> float:
        """
        Score a USDA description against a food query.

        Higher scores mean a closer name match. Product forms such as
        mixes, powders and seasonings are excluded from ordinary prepared
        food searches.
        """

        query_tokens = cls._food_tokens(query)
        description_tokens = cls._food_tokens(description)

        if not query_tokens or not description_tokens:
            return 0.0

        # Ignore words that do not identify the food itself.
        generic_words = {
            "food", "fresh", "whole", "medium", "large", "small",
            "indian", "style",
        }

        # Preparation terms are checked separately so a request for
        # "fried dosa" does not silently match a raw or dried product.
        preparation_groups = {
            "raw": {"raw", "uncooked"},
            "cooked": {"cooked"},
            "boiled": {"boiled"},
            "steamed": {"steamed"},
            "fried": {"fried"},
            "roasted": {"roasted"},
            "baked": {"baked"},
            "grilled": {"grilled"},
            "dried": {"dried", "dehydrated"},
        }

        preparation_words = set().union(*preparation_groups.values())

        query_states = {
            group
            for group, words in preparation_groups.items()
            if query_tokens.intersection(words)
        }
        description_states = {
            group
            for group, words in preparation_groups.items()
            if description_tokens.intersection(words)
        }

        if query_states and description_states:
            if not query_states.intersection(description_states):
                return 0.0

        if "dried" in description_states and "dried" not in query_states:
            return 0.0

        query_food = query_tokens - preparation_words - generic_words
        if not query_food:
            return 0.0

        # Do not mistake ingredients, packaged mixes or seasonings for
        # the prepared food. These are only allowed when the user asks
        # for that form explicitly.
        product_form_words = {
            "mix", "batter", "powder", "seasoning", "seasoned",
            "flour", "paste", "sauce", "oil", "extract",
            "supplement", "flavoring", "premix",
        }

        if (
            description_tokens.intersection(product_form_words)
            and not query_tokens.intersection(product_form_words)
        ):
            return 0.0

        # Exclude clearly different food/product categories.
        unrelated_forms = {
            "nougat", "cookie", "cake", "cracker", "chip",
            "pastry", "croissant", "juice", "spread", "noodle",
            "seed",
        }

        if (
            description_tokens.intersection(unrelated_forms)
            and not query_tokens.intersection(unrelated_forms)
        ):
            return 0.0

        # Common, intentionally conservative food-name equivalents.
        # These are token aliases, not broad category substitutions.
        aliases = {
            "chapati": {"chapati", "roti"},
            "roti": {"roti", "chapati"},
            "idli": {"idli", "idly"},
            "idly": {"idly", "idli"},
            "egg": {"egg"},
            "rice": {"rice"},
            "banana": {"banana"},
            "apple": {"apple"},
            "almond": {"almond"},
        }

        expanded_query = set()
        for token in query_food:
            expanded_query.update(aliases.get(token, {token}))

        # USDA descriptions often put the main food name before a comma,
        # e.g. "Dosa, with filling". Use that part for the strongest match.
        primary_part = description.lower().split(",")[0]
        primary_tokens = (
            cls._food_tokens(primary_part) - generic_words
        )

        expanded_primary = set()
        for token in primary_tokens:
            expanded_primary.update(aliases.get(token, {token}))

        overlap = expanded_query.intersection(expanded_primary)

        if not overlap:
            return 0.0

        # Require every meaningful query token to match. This prevents
        # a multiword query from matching on only one incidental word.
        coverage = len(overlap) / max(len(expanded_query), 1)
        if coverage < 1.0:
            return 0.0

        # Base ranking: exact primary-name matches score highest.
        if expanded_query == expanded_primary:
            score = 10.0
        else:
            # Extra descriptors such as "Oats" or "Punjabi" lower the
            # score while keeping the matching food visible.
            extra_tokens = expanded_primary - expanded_query
            score = max(6.0, 9.0 - (0.5 * len(extra_tokens)))

        # If the user explicitly requested a preparation method,
        # reward a matching preparation label.
        if query_states:
            if query_states.intersection(description_states):
                score += 1.0
            elif description_states:
                score -= 1.0

        return round(max(0.0, score), 3)

    # ==================================================
    # 8. SEARCH FOODS IN USDA
    # ==================================================

    def search_foods(
        self,
        query: str,
        page_size: int = 10,
    ) -> list:

        query = self._normalize(query)

        if not query:
            raise ValueError("Food search query cannot be empty.")

        if len(query) > 150:
            raise ValueError("Food search query is too long.")

        page_size = max(1, min(int(page_size), 10))

        # Variants broaden retrieval. Ranking is still performed against
        # the user's original query and each variant, and the best score
        # is retained for each USDA food.
        search_variants = {
            "dosa": [
                "dosa",
                "plain dosa",
                "masala dosa",
            ],
            "biryani": [
                "biryani",
                "chicken biryani",
                "vegetable biryani",
                "mutton biryani",
            ],
            "idli": [
                "idli",
                "steamed idli",
            ],
            "chapati": [
                "chapati",
                "roti",
            ],
        }

        queries = search_variants.get(query, [query])
        all_foods = {}

        for search_query in queries:
            data = self._request(
                "/foods/search",
                {
                    "query": search_query,
                    "pageSize": page_size,
                },
            )

            for food in data.get("foods", []):
                fdc_id = food.get("fdcId")
                if fdc_id:
                    all_foods[fdc_id] = food

        results = []

        required = [
            "calories",
            "carbohydrates_g",
            "protein_g",
            "fat_g",
        ]

        for food in all_foods.values():
            nutrients = self._extract_nutrients(
                food.get("foodNutrients", [])
            )

            if any(nutrients[field] is None for field in required):
                continue

            description = food.get("description") or ""

            scores = [
                self._rank_food(query, description)
            ]

            for search_query in queries:
                if search_query != query:
                    scores.append(
                        self._rank_food(search_query, description)
                    )

            match_score = max(scores, default=0.0)

            if match_score <= 0:
                continue

            results.append({
                "fdc_id": food.get("fdcId"),
                "description": description,
                "data_type": food.get("dataType"),
                "match_score": match_score,
                "nutrition_per_100g": nutrients,
                "source": "USDA FoodData Central",
            })

        # Stable sorting: score first, then shorter/more concise names.
        results.sort(
            key=lambda item: (
                -item["match_score"],
                len(item["description"]),
            )
        )

        return results[:page_size]

    # ==================================================
    # 9. GET NUTRITION FOR A SELECTED FOOD
    # ==================================================

    def get_food_nutrition(
        self,
        fdc_id: int,
        serving_grams: float,
    ) -> dict:

        if (
            isinstance(serving_grams, bool)
            or not isinstance(serving_grams, (int, float))
        ):
            raise ValueError("Serving size must be a number.")

        if serving_grams <= 0 or serving_grams > 5000:
            raise ValueError(
                "Serving size must be between 0 and 5000 grams."
            )

        if (
            isinstance(fdc_id, bool)
            or not isinstance(fdc_id, int)
            or fdc_id <= 0
        ):
            raise ValueError("Invalid USDA food ID.")

        food = self._request(
            f"/food/{fdc_id}",
            {},
        )

        nutrients = self._extract_nutrients(
            food.get("foodNutrients", [])
        )

        required = [
            "calories",
            "carbohydrates_g",
            "protein_g",
            "fat_g",
        ]

        missing = [
            name for name in required
            if nutrients[name] is None
        ]

        if missing:
            raise ValueError(
                "Nutrition information is incomplete: "
                + ", ".join(missing)
            )

        multiplier = serving_grams / 100.0

        serving_nutrition = {
            name: (
                round(value * multiplier, 2)
                if value is not None
                else None
            )
            for name, value in nutrients.items()
        }

        return {
            "fdc_id": food.get("fdcId"),
            "food_name": food.get("description"),
            "data_type": food.get("dataType"),
            "serving_grams": serving_grams,
            "nutrition_per_100g": nutrients,
            "nutrition_for_serving": serving_nutrition,
            "source": "USDA FoodData Central",
            "requires_user_confirmation": True,
            "automatically_saved": False,
        }
