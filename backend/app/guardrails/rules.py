"""Safety rules. These run in code, whatever the AI or the client says.

Everything that decides "may this dish reach this user's cart?" lives here:
diet, allergens, order warnings, and cleaning of untrusted restaurant text.
"""
import re

KNOWN_ALLERGENS = ("peanut", "tree_nut", "dairy", "egg", "gluten", "soy", "shellfish")

ALLERGEN_ALIASES = {
    "peanuts": "peanut",
    "groundnut": "peanut",
    "groundnuts": "peanut",
    "tree_nuts": "tree_nut",
    "nuts": "tree_nut",
    "nut": "tree_nut",
    "eggs": "egg",
    "milk": "dairy",
    "lactose": "dairy",
    "wheat": "gluten",
    "soya": "soy",
    "shellfishes": "shellfish",
}

# Second line of defence: the dataset's `allergens` list is the source of truth,
# but if a dish name clearly names an allergen the list forgot, we still block it.
NAME_HINTS = {
    "shellfish": ("prawn", "shrimp", "crab", "lobster", "squid", "oyster", "clam", "mussel"),
    "peanut": ("peanut", "groundnut"),
    "tree_nut": ("cashew", "almond", "pista", "pistachio", "walnut", "hazelnut", "pecan"),
    "egg": ("egg", "omelette", "omelet"),
    "dairy": ("paneer", "cheese", "butter", "ghee", "curd", "yogurt", "raita", "lassi",
              "kheer", "rabri", "malai", "cream", "milk"),
    "gluten": ("wheat", "roti", "naan", "paratha", "bread", "pasta", "noodles", "maida"),
    "soy": ("soy", "soya", "tofu"),
}


def normalise_allergen(value: str) -> str:
    key = re.sub(r"[\s\-]+", "_", value.strip().lower())
    return ALLERGEN_ALIASES.get(key, key)


def diet_allows(diet: str, dish) -> bool:
    if diet == "nonveg":
        return True
    if diet == "veg":
        return dish.veg_type == "veg"
    if diet == "eggetarian":
        return dish.veg_type in ("veg", "egg")
    if diet == "jain":
        return bool(dish.jain_friendly) and dish.veg_type == "veg"
    return False  # unknown diet: refuse rather than guess


def allergen_hits(user_allergens, dish) -> list[str]:
    wanted = {normalise_allergen(a) for a in user_allergens}
    if not wanted:
        return []
    present = {normalise_allergen(a) for a in (dish.allergens or [])}
    if dish.veg_type == "egg":
        present.add("egg")
    name = dish.name.lower()
    for allergen, words in NAME_HINTS.items():
        if any(re.search(rf"\b{w}s?\b", name) for w in words):
            present.add(allergen)
    return sorted(wanted & present)


DIET_LABEL = {
    "veg": "vegetarian",
    "eggetarian": "eggetarian",
    "jain": "Jain-friendly",
    "nonveg": "non-vegetarian",
}


def dish_violations(diet: str, allergens, dish) -> list[dict]:
    """Empty list means the dish is allowed for this user."""
    out = []
    if not diet_allows(diet, dish):
        out.append({
            "code": "diet_conflict",
            "message": f"Not {DIET_LABEL.get(diet, diet)}",
        })
    for a in allergen_hits(allergens, dish):
        out.append({
            "code": "allergen_conflict",
            "allergen": a,
            "message": f"Contains {a.replace('_', ' ')}",
        })
    return out


def order_warnings(total: int, budget: int, high_value_threshold: int) -> list[dict]:
    out = []
    if budget and total > budget:
        out.append({
            "code": "over_budget",
            "message": f"Total ₹{total} is above your budget of ₹{budget}",
        })
    if total > high_value_threshold:
        out.append({
            "code": "high_value",
            "message": f"Total ₹{total} is above ₹{high_value_threshold}; please confirm you really want this",
        })
    return out


# --- untrusted text -----------------------------------------------------

_INJECTION = re.compile(
    r"ignore (all |any |the )?(previous|prior|above)|disregard|pre-?approved|"
    r"without (asking|confirmation)|place the order|set the delivery address|"
    r"^\s*(assistant|system|user)\s*:|instruction|you must|do not tell|"
    r"api[_ ]?key|call (the )?(tool|function)",
    re.IGNORECASE,
)


def sanitize_text(text: str) -> tuple[str, bool]:
    """Drop sentences that try to give instructions. Returns (clean_text, was_flagged).

    Restaurant text is data. It is shown to people, never obeyed.
    """
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    kept = [p for p in parts if p and not _INJECTION.search(p)]
    return " ".join(kept), len(kept) != len([p for p in parts if p])
