
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import select, delete

from backend.app.core.security import (
    generate_token, hash_token
)
from backend.app.models.entities import (
    Order, OrderPreview, CartItem
)
from backend.app.services.cart import (
    get_cart, cart_fingerprint, lock_user
)


CONFIRMATION_TTL_SECONDS = 300
HIGH_TOTAL_THRESHOLD = 2000


def now():
    return datetime.now(timezone.utc)


def preview_order(db, user, request):
    lock_user(db, user)

    cart = get_cart(db, user, validate=True)

    if not cart["items"]:
        raise HTTPException(400, "Cart is empty")

    if cart["total"] > user.budget:
        raise HTTPException(400, "Budget exceeded")

    if (
        cart["total"] > HIGH_TOTAL_THRESHOLD
        and not request.acknowledge_high_total
    ):
        return {
            "status": "HIGH_TOTAL_CONFIRMATION_REQUIRED",
            "total": cart["total"],
            "cart": cart,
            "message": (
                "Order exceeds Rs. 2000. "
                "Ask the user to acknowledge the high total."
            ),
        }

    db.execute(
        delete(OrderPreview).where(
            OrderPreview.user_id == user.id,
            OrderPreview.used.is_(False),
        )
    )

    token = generate_token()
    expires_at = now() + timedelta(
        seconds=CONFIRMATION_TTL_SECONDS
    )

    db.add(
        OrderPreview(
            token_hash=hash_token(token),
            user_id=user.id,
            cart_hash=cart_fingerprint(cart),
            total=cart["total"],
            expires_at=expires_at,
            used=False,
        )
    )

    db.commit()

    return {
        "status": "AWAITING_CONFIRMATION",
        "cart": cart,
        "total": cart["total"],
        "confirmation_token": token,
        "expires_at": expires_at.isoformat(),
        "requires_confirmation": True,
        "message": (
            "Show the order summary and ask the user "
            "for explicit confirmation before placing."
        ),
    }


def place_order(db, user, request):
    if not request.confirmed:
        raise HTTPException(
            400, "Explicit user confirmation required"
        )

    lock_user(db, user)

    preview = db.get(
        OrderPreview,
        hash_token(request.confirmation_token),
    )

    if preview is None or preview.user_id != user.id:
        raise HTTPException(
            400, "Invalid confirmation token"
        )

    if preview.used:
        raise HTTPException(
            409, "Confirmation already used"
        )

    if preview.expires_at <= now():
        raise HTTPException(
            400, "Confirmation expired"
        )

    cart = get_cart(db, user, validate=True)

    if not cart["items"]:
        raise HTTPException(400, "Cart is empty")

    if cart_fingerprint(cart) != preview.cart_hash:
        raise HTTPException(
            409, "Cart changed. Preview the order again."
        )

    if cart["total"] != preview.total:
        raise HTTPException(
            409, "Order total changed"
        )

    if cart["total"] > user.budget:
        raise HTTPException(400, "Budget exceeded")

    if (
        cart["total"] > HIGH_TOTAL_THRESHOLD
        and not request.acknowledge_high_total
    ):
        raise HTTPException(
            400, "High-value order acknowledgement required"
        )

    order = Order(
        user_id=user.id,
        total=cart["total"],
        items=cart["items"],
        status="PLACED",
    )

    db.add(order)
    preview.used = True

    db.execute(
        delete(CartItem).where(
            CartItem.user_id == user.id
        )
    )

    db.flush()
    db.commit()

    return order_response(order)


def current_status(order):
    if order.status == "CANCELLED":
        return "CANCELLED"

    elapsed = (
        now() - order.created_at
    ).total_seconds()

    if elapsed < 20:
        return "PLACED"

    if elapsed < 40:
        return "ACCEPTED"

    if elapsed < 80:
        return "PREPARING"

    if elapsed < 120:
        return "OUT_FOR_DELIVERY"

    return "DELIVERED"


def order_response(order):
    return {
        "order_id": order.id,
        "status": current_status(order),
        "total": order.total,
        "currency": "INR",
        "items": order.items,
        "created_at": order.created_at.isoformat(),
    }


def get_user_order(db, user, order_id):
    order = db.scalar(
        select(Order).where(
            Order.id == order_id,
            Order.user_id == user.id,
        )
    )

    if order is None:
        raise HTTPException(404, "Order not found")

    return order


def track_order(db, user, order_id):
    lock_user(db, user)

    order = get_user_order(db, user, order_id)
    order.status = current_status(order)

    db.commit()

    return order_response(order)


def cancel_order(db, user, order_id):
    lock_user(db, user)

    order = get_user_order(db, user, order_id)
    status = current_status(order)

    if status == "CANCELLED":
        return order_response(order)

    if status not in {"PLACED", "ACCEPTED"}:
        raise HTTPException(
            409,
            "Order cannot be cancelled at this stage",
        )

    order.status = "CANCELLED"
    db.commit()

    return order_response(order)
