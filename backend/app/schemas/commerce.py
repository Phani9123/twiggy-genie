
from pydantic import BaseModel, Field
from typing import Literal


class CartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=0, le=50)
    operation: Literal["add", "set", "remove"] = "add"


class PreviewRequest(BaseModel):
    acknowledge_high_total: bool = False


class PlaceOrderRequest(BaseModel):
    confirmation_token: str = Field(min_length=1)
    confirmed: bool = False
    acknowledge_high_total: bool = False
