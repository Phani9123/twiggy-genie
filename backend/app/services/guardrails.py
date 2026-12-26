
from backend.app.models.entities import User, Dish


ALLERGEN_ALIASES = {
    "peanuts": "peanut",
    "groundnut": "peanut",
    "groundnuts": "peanut",
    "eggs": "egg",
    "milk": "dairy",
    "tree nuts": "tree_nut",
    "tree_nuts": "tree_nut",
}


def normalize_allergen(value: str):
    value = value.strip().lower()
    return ALLERGEN_ALIASES.get(value, value)


def dietary_allowed(user: User, dish: Dish):
    if user.diet == "jain":
        return dish.veg_type == "veg" and dish.jain_friendly

    if user.diet == "veg":
        return dish.veg_type == "veg"

    if user.diet == "eggetarian":
        return dish.veg_type in {"veg", "egg"}

    return user.diet == "nonveg"


def allergen_conflicts(user: User, dish: Dish):
    user_allergens = {
        normalize_allergen(value)
        for value in user.allergens
    }

    dish_allergens = {
        normalize_allergen(value)
        for value in dish.allergens
    }

    return sorted(user_allergens & dish_allergens)


def check_dish(user: User, dish: Dish):
    if not dietary_allowed(user, dish):
        return False, "Dish violates dietary preferences"

    conflicts = allergen_conflicts(user, dish)

    if conflicts:
        return False, "Allergen conflict: " + ", ".join(conflicts)

    return True, None
