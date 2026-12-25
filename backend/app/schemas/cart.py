
from decimal import Decimal

from pydantic import BaseModel, Field


class AddCartItemRequest(BaseModel):
    dish_id: str = Field(min_length=1, max_length=20)
    quantity: int = Field(default=1, ge=1, le=50)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=1, le=50)


class CartItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    restaurant_id: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class CartResponse(BaseModel):
    cart_id: str
    user_id: str
    items: list[CartItemResponse]
    item_count: int
    subtotal: Decimal
    currency: str = "INR"
