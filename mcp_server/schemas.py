"""MCP output schemas: documented successes and structured failures.

Optional fields are nullable because an error response has no catalogue/cart
payload. FastMCP publishes these schemas in tools/list.
"""
from typing import Literal
from typing_extensions import TypedDict, Required


class DishData(TypedDict):
    id: str
    restaurant_id: str
    name: str
    veg_type: Literal["veg", "egg", "nonveg"]
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    rating: float
    delivery_eta_minutes: int


class RestaurantData(TypedDict):
    id: str
    name: str
    city: str
    cuisine: str
    rating: float
    price_band: int
    is_open: bool
    matching_dishes: int
    best_eta_minutes: int
    recommended_dishes: list[DishData]


class CartItemData(TypedDict):
    dish_id: str
    restaurant_id: str
    restaurant_name: str
    name: str
    quantity: int
    unit_price: int
    subtotal: int
    veg_type: str
    allergens: list[str]
    delivery_eta_minutes: int


class CartData(TypedDict):
    items: list[CartItemData]
    item_count: int
    total: int
    currency: Literal["INR"]
    budget: int
    remaining_budget: int
    delivery_eta_minutes: int


class ToolStatus(TypedDict, total=False):
    success: Required[bool]
    status_code: int | None
    error: str | dict | list | None


class SearchResult(ToolStatus, total=False):
    count: int | None
    restaurants: list[RestaurantData] | None


class MenuResult(ToolStatus, total=False):
    restaurant_id: str | None
    restaurant_name: str | None
    is_open: bool | None
    count: int | None
    dishes: list[DishData] | None


class CartResult(ToolStatus, total=False):
    items: list[CartItemData] | None
    item_count: int | None
    total: int | None
    currency: Literal["INR"] | None
    budget: int | None
    remaining_budget: int | None
    delivery_eta_minutes: int | None


class PreviewResult(ToolStatus, total=False):
    status: Literal["AWAITING_CONFIRMATION", "HIGH_TOTAL_CONFIRMATION_REQUIRED"] | None
    cart: CartData | None
    total: int | None
    confirmation_id: str | None
    expires_at: str | None
    requires_confirmation: bool | None
    message: str | None


class OrderResult(ToolStatus, total=False):
    order_id: str | None
    status: Literal["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"] | None
    total: int | None
    currency: Literal["INR"] | None
    items: list[CartItemData] | None
    created_at: str | None
