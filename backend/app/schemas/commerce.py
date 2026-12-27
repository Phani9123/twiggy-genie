
from pydantic import AliasChoices, BaseModel, Field
from typing import Literal


class CartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=0, le=50)
    operation: Literal["add", "set", "remove"] = "add"


class PreviewRequest(BaseModel):
    acknowledge_high_total: bool = False


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=1, validation_alias=AliasChoices("confirmation_id", "confirmation_token"))
    confirmed: bool = False
    acknowledge_high_total: bool = False
