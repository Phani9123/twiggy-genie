
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.entities import Restaurant, Dish, User
from backend.app.services.guardrails import check_dish
from backend.app.services.delivery import delivery_eta


router = APIRouter(prefix="/api", tags=["Restaurants"])


def dish_response(user, restaurant, dish):
    return {
        "id": dish.id,
        "restaurant_id": dish.restaurant_id,
        "name": dish.name,
        "veg_type": dish.veg_type,
        "jain_friendly": dish.jain_friendly,
        "spice_level": dish.spice_level,
        "allergens": dish.allergens,
        "price": dish.price,
        "prep_minutes": dish.prep_minutes,
        "rating": dish.rating,
        "delivery_eta_minutes": delivery_eta(
            user, restaurant, dish
        ),
    }


@router.get("/restaurants")
def search_restaurants(
    cuisine: str | None = None,
    query: str | None = None,
    max_price: int | None = Query(default=None, gt=0),
    min_rating: float = Query(default=0, ge=0, le=5),
    max_eta: int | None = Query(default=None, gt=0),
    min_spice: int = Query(default=0, ge=0, le=5),
    veg_only: bool = False,
    limit: int = Query(default=10, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    budget = min(
        max_price if max_price is not None else user.budget,
        user.budget,
    )

    statement = select(Restaurant).where(
        Restaurant.city == user.city,
        Restaurant.is_open.is_(True),
        Restaurant.rating >= min_rating,
    )

    if cuisine:
        statement = statement.where(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    restaurants = db.scalars(statement.order_by(Restaurant.rating.desc())).all()
    ids = [restaurant.id for restaurant in restaurants]
    dishes_by_restaurant = {rid: [] for rid in ids}
    if ids:
        dishes = db.scalars(select(Dish).where(
            Dish.restaurant_id.in_(ids),
            Dish.price <= budget,
            Dish.spice_level >= min_spice,
        )).all()
        for dish in dishes:
            dishes_by_restaurant[dish.restaurant_id].append(dish)

    results = []

    for restaurant in restaurants:
        dishes = dishes_by_restaurant[restaurant.id]

        matching = []

        for dish in dishes:
            allowed, _ = check_dish(user, dish)

            if not allowed:
                continue

            if veg_only and dish.veg_type != "veg":
                continue

            if query:
                searchable = (
                    dish.name + " " + restaurant.name
                    + " " + restaurant.cuisine
                ).lower()

                if query.lower() not in searchable:
                    continue

            item = dish_response(user, restaurant, dish)

            if (
                max_eta is not None
                and item["delivery_eta_minutes"] > max_eta
            ):
                continue

            matching.append(item)

        if not matching:
            continue

        matching.sort(
            key=lambda item: (
                item["delivery_eta_minutes"],
                -item["rating"],
                item["price"],
            )
        )

        results.append({
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "rating": restaurant.rating,
            "price_band": restaurant.price_band,
            "is_open": restaurant.is_open,
            "matching_dishes": len(matching),
            "best_eta_minutes": min(
                item["delivery_eta_minutes"]
                for item in matching
            ),
            "recommended_dishes": matching[:5],
        })

    return {
        "count": len(results),
        "restaurants": results[:limit],
    }


@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None:
        raise HTTPException(404, "Restaurant not found")

    if restaurant.city != user.city:
        raise HTTPException(
            400, "Restaurant outside delivery city"
        )

    dishes = db.scalars(
        select(Dish)
        .where(Dish.restaurant_id == restaurant_id)
        .order_by(Dish.rating.desc())
    ).all()

    safe_dishes = [
        dish_response(user, restaurant, dish)
        for dish in dishes
        if check_dish(user, dish)[0]
    ]

    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "is_open": restaurant.is_open,
        "count": len(safe_dishes),
        "dishes": safe_dishes,
    }
