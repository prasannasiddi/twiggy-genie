
from pydantic import BaseModel


class RestaurantSummary(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    description: str
    rating: float
    is_open: bool
    price_band: int


class SearchRestaurantsOutput(BaseModel):
    city: str
    count: int
    restaurants: list[RestaurantSummary]


class RestaurantInfo(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    is_open: bool
    rating: float


class DishInfo(BaseModel):
    id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: float
    prep_minutes: int
    rating: float


class AppliedMenuFilters(BaseModel):
    diet: str
    allergens_excluded: list[str]
    max_price: float | None = None


class GetMenuOutput(BaseModel):
    restaurant: RestaurantInfo
    dishes: list[DishInfo]
    total_dishes: int
    applied_filters: AppliedMenuFilters


class CartItemOutput(BaseModel):
    dish_id: str
    dish_name: str
    restaurant_id: str
    quantity: int
    unit_price: str
    line_total: str


class CartOutput(BaseModel):
    cart_id: str
    user_id: str
    items: list[CartItemOutput]
    item_count: int
    subtotal: str
    currency: str


class PreviewOrderItem(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: str
    line_total: str


class PreviewOrderOutput(BaseModel):
    confirmation_id: str
    expires_at: str
    restaurant_id: str
    restaurant_name: str
    items: list[PreviewOrderItem]
    subtotal: str
    delivery_fee: str
    total_amount: str
    currency: str
    requires_additional_confirmation: bool
    prep_minutes: int
    distance_km: float | None
    travel_minutes: int | None
    eta_minutes: int | None
    eta_method: str


class PlaceOrderOutput(BaseModel):
    order_id: str
    status: str
    restaurant_id: str
    total_amount: str
    delivery_address: str
    created_at: str
    prep_minutes: int
    distance_km: float | None
    travel_minutes: int | None
    eta_minutes: int | None
    eta_method: str


class TrackOrderOutput(BaseModel):
    order_id: str
    status: str
    total_amount: str
    delivery_address: str
    updated_at: str


class CancelOrderOutput(BaseModel):
    order_id: str
    status: str
    message: str
