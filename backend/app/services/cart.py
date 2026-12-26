
import hashlib
import json

from fastapi import HTTPException
from sqlalchemy import select, delete

from backend.app.models.entities import (
    User, Dish, Restaurant, CartItem, OrderPreview
)
from backend.app.services.guardrails import check_dish
from backend.app.services.delivery import delivery_eta


def lock_user(db, user):
    db.execute(
        select(User.id)
        .where(User.id == user.id)
        .with_for_update()
    ).scalar_one()


def validate_dish(db, user, dish):
    restaurant = db.get(Restaurant, dish.restaurant_id)

    if restaurant is None:
        raise HTTPException(404, "Restaurant not found")

    if restaurant.city != user.city:
        raise HTTPException(
            400, "Restaurant outside delivery city"
        )

    if not restaurant.is_open:
        raise HTTPException(400, "Restaurant is closed")

    allowed, reason = check_dish(user, dish)

    if not allowed:
        raise HTTPException(400, reason)

    return restaurant


def get_cart(db, user, validate=False):
    rows = db.scalars(
        select(CartItem)
        .where(CartItem.user_id == user.id)
        .order_by(CartItem.dish_id)
    ).all()

    items = []

    for row in rows:
        dish = db.get(Dish, row.dish_id)
        restaurant = db.get(Restaurant, dish.restaurant_id)

        if validate:
            validate_dish(db, user, dish)

        items.append({
            "dish_id": dish.id,
            "restaurant_id": restaurant.id,
            "restaurant_name": restaurant.name,
            "name": dish.name,
            "quantity": row.quantity,
            "unit_price": dish.price,
            "subtotal": dish.price * row.quantity,
            "veg_type": dish.veg_type,
            "allergens": dish.allergens,
            "delivery_eta_minutes": delivery_eta(
                user, restaurant, dish
            ),
        })

    total = sum(item["subtotal"] for item in items)

    return {
        "items": items,
        "item_count": sum(
            item["quantity"] for item in items
        ),
        "total": total,
        "currency": "INR",
        "budget": user.budget,
        "remaining_budget": user.budget - total,
        "delivery_eta_minutes": max(
            (item["delivery_eta_minutes"] for item in items),
            default=0,
        ),
    }


def cart_fingerprint(cart):
    payload = [
        {
            "dish_id": item["dish_id"],
            "quantity": item["quantity"],
            "unit_price": item["unit_price"],
        }
        for item in cart["items"]
    ]

    encoded = json.dumps(
        payload, sort_keys=True
    ).encode("utf-8")

    return hashlib.sha256(encoded).hexdigest()


def update_cart(db, user, request):
    lock_user(db, user)

    dish = db.get(Dish, request.dish_id)

    if dish is None:
        raise HTTPException(404, "Dish not found")

    existing = db.scalar(
        select(CartItem).where(
            CartItem.user_id == user.id,
            CartItem.dish_id == dish.id,
        )
    )

    old_quantity = existing.quantity if existing else 0

    if request.operation == "remove":
        new_quantity = 0
    elif request.operation == "set":
        new_quantity = request.quantity
    else:
        new_quantity = old_quantity + request.quantity

    if new_quantity > 50:
        raise HTTPException(
            400, "Maximum quantity is 50 per dish"
        )

    if new_quantity > old_quantity:
        validate_dish(db, user, dish)

    current = get_cart(db, user)

    proposed_total = (
        current["total"]
        - old_quantity * dish.price
        + new_quantity * dish.price
    )

    if (
        proposed_total > user.budget
        and new_quantity > old_quantity
    ):
        raise HTTPException(
            400,
            detail={
                "message": "Budget exceeded",
                "budget": user.budget,
                "proposed_total": proposed_total,
            },
        )

    if new_quantity == 0:
        if existing:
            db.delete(existing)

    elif existing:
        existing.quantity = new_quantity

    else:
        db.add(
            CartItem(
                user_id=user.id,
                dish_id=dish.id,
                quantity=new_quantity,
            )
        )

    db.execute(
        delete(OrderPreview).where(
            OrderPreview.user_id == user.id,
            OrderPreview.used.is_(False),
        )
    )

    db.flush()

    result = get_cart(db, user)
    db.commit()

    return result
