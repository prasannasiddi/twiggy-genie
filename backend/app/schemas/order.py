
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class PreviewOrderRequest(BaseModel):
    delivery_address: str | None = Field(
        default=None,
        min_length=5,
        max_length=500,
    )


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=1, max_length=36)
    high_value_confirmed: bool = False


class OrderItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class PreviewOrderResponse(BaseModel):
    confirmation_id: str
    expires_at: str
    restaurant_id: str
    restaurant_name: str
    items: list[OrderItemResponse]
    subtotal: Decimal
    delivery_fee: Decimal
    total_amount: Decimal
    currency: str = "INR"
    requires_additional_confirmation: bool


class OrderResponse(BaseModel):
    order_id: str
    status: Literal[
        "PLACED",
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED",
        "CANCELLED",
    ]
    restaurant_id: str
    total_amount: Decimal
    delivery_address: str
    created_at: str
