
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.entities import User

from backend.app.schemas.commerce import (
    CartRequest,
    PreviewRequest,
    PlaceOrderRequest,
)

from backend.app.services.cart import (
    get_cart,
    update_cart,
)

from backend.app.services.orders import (
    preview_order,
    place_order,
    track_order,
    cancel_order,
)


router = APIRouter(
    prefix="/api",
    tags=["Cart and Orders"],
)


@router.post("/cart/add")
def add_to_cart_endpoint(
    request: CartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return update_cart(db, user, request)


@router.get("/cart")
def view_cart_endpoint(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_cart(db, user)


@router.post("/orders/preview")
def preview_order_endpoint(
    request: PreviewRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return preview_order(db, user, request)


@router.post("/orders/place")
def place_order_endpoint(
    request: PlaceOrderRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return place_order(db, user, request)


@router.get("/orders/{order_id}")
def track_order_endpoint(
    order_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return track_order(db, user, order_id)


@router.post("/orders/{order_id}/cancel")
def cancel_order_endpoint(
    order_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return cancel_order(db, user, order_id)
