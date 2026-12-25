
import math

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.models import (
    User,
    Restaurant,
    Dish,
    Cart,
    CartItem,
    Order,
    OrderItem,
    OrderConfirmation,
)
from app.services.cart_service import validate_dish_for_user


DELIVERY_FEE = Decimal("30.00")
HIGH_VALUE_THRESHOLD = Decimal("2000.00")
CONFIRMATION_VALIDITY_MINUTES = 5
AVERAGE_DELIVERY_SPEED_KMH = 20.0


def get_utc_now():
    return datetime.now(timezone.utc)


def calculate_delivery_eta(
    db: Session,
    user: User,
    restaurant: Restaurant,
    items: list[dict],
) -> dict:
    """
    Estimate preparation and travel time.

    Preparation assumes dishes are prepared in parallel.
    Travel time uses straight-line distance and an assumed
    average speed, not live traffic or actual road distance.
    """

    dish_ids = [item["dish_id"] for item in items]

    prep_times = (
        db.query(Dish.prep_minutes)
        .filter(Dish.id.in_(dish_ids))
        .all()
    )

    prep_minutes = max(
        (row[0] for row in prep_times),
        default=0,
    )

    # Do not invent a delivery distance when customer coordinates
    # are unavailable.
    if (
        user.latitude is None
        or user.longitude is None
        or restaurant.latitude is None
        or restaurant.longitude is None
    ):
        return {
            "prep_minutes": prep_minutes,
            "distance_km": None,
            "travel_minutes": None,
            "eta_minutes": None,
            "eta_method": "coordinates_unavailable",
        }

    # Haversine distance between customer and restaurant.
    earth_radius_km = 6371.0

    lat1 = math.radians(user.latitude)
    lon1 = math.radians(user.longitude)
    lat2 = math.radians(restaurant.latitude)
    lon2 = math.radians(restaurant.longitude)

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    haversine = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    distance_km = (
        2
        * earth_radius_km
        * math.asin(math.sqrt(min(1.0, haversine)))
    )

    travel_minutes = max(
        1,
        math.ceil(
            distance_km / AVERAGE_DELIVERY_SPEED_KMH * 60
        ),
    )

    return {
        "prep_minutes": prep_minutes,
        "distance_km": round(distance_km, 2),
        "travel_minutes": travel_minutes,
        "eta_minutes": prep_minutes + travel_minutes,
        "eta_method": "distance_based_estimate",
    }


def validate_delivery_address(
    delivery_address: str | None,
    user: User,
) -> str:
    """
    Require a meaningful delivery address.
    A city name alone is not a valid delivery address.
    """

    address = (delivery_address or user.address or "").strip()

    if not address:
        raise HTTPException(
            status_code=400,
            detail=(
                "Please provide your complete delivery address "
                "before previewing your order."
            ),
        )

    if len(address) < 15:
        raise HTTPException(
            status_code=400,
            detail=(
                "Your delivery address appears incomplete. "
                "Please provide your house or flat number, "
                "street or locality, and city."
            ),
        )

    if address.casefold() == (user.city or "").strip().casefold():
        raise HTTPException(
            status_code=400,
            detail=(
                "A city name alone is not a valid delivery address. "
                "Please provide your house or flat number, "
                "street or locality, and city."
            ),
        )

    return address


def get_validated_cart(db: Session, user: User):
    cart = (
        db.query(Cart)
        .filter(
            Cart.user_id == user.id,
            Cart.status == "ACTIVE",
        )
        .first()
    )

    if cart is None:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty.",
        )

    rows = (
        db.query(CartItem, Dish)
        .join(Dish, CartItem.dish_id == Dish.id)
        .filter(CartItem.cart_id == cart.id)
        .all()
    )

    if not rows:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty.",
        )

    restaurant_ids = set()
    subtotal = Decimal("0.00")
    items = []

    for cart_item, dish in rows:
        validate_dish_for_user(dish, user)

        restaurant = (
            db.query(Restaurant)
            .filter(Restaurant.id == dish.restaurant_id)
            .first()
        )

        if restaurant is None or not restaurant.is_open:
            raise HTTPException(
                status_code=400,
                detail="A restaurant in your cart is unavailable.",
            )

        if restaurant.city.lower() != user.city.lower():
            raise HTTPException(
                status_code=400,
                detail="The restaurant is not in your delivery city.",
            )

        restaurant_ids.add(restaurant.id)

        unit_price = Decimal(str(dish.price))
        line_total = unit_price * cart_item.quantity
        subtotal += line_total

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "restaurant_id": restaurant.id,
            "quantity": cart_item.quantity,
            "unit_price": str(unit_price),
            "line_total": str(line_total),
        })

    if len(restaurant_ids) != 1:
        raise HTTPException(
            status_code=400,
            detail="Your cart must contain items from one restaurant.",
        )

    restaurant = (
        db.query(Restaurant)
        .filter(Restaurant.id == next(iter(restaurant_ids)))
        .first()
    )

    return cart, restaurant, items, subtotal


def preview_order(
    db: Session,
    user: User,
    delivery_address: str | None = None,
):
    cart, restaurant, items, subtotal = get_validated_cart(db, user)

    address = validate_delivery_address(
        delivery_address,
        user,
    )

    # Calculate ETA before creating the confirmation.
    eta = calculate_delivery_eta(
        db=db,
        user=user,
        restaurant=restaurant,
        items=items,
    )

    # Invalidate any older, unused preview for this cart.
    db.query(OrderConfirmation).filter(
        OrderConfirmation.user_id == user.id,
        OrderConfirmation.cart_id == cart.id,
        OrderConfirmation.used.is_(False),
    ).update(
        {"used": True},
        synchronize_session=False,
    )

    confirmation_id = str(uuid4())

    expires_at = get_utc_now() + timedelta(
        minutes=CONFIRMATION_VALIDITY_MINUTES
    )

    snapshot = {
        "restaurant_id": restaurant.id,
        "items": items,
        "subtotal": str(subtotal),
        "delivery_fee": str(DELIVERY_FEE),
        "total_amount": str(subtotal + DELIVERY_FEE),
        "delivery_address": address,
        **eta,
    }

    confirmation = OrderConfirmation(
        id=confirmation_id,
        user_id=user.id,
        cart_id=cart.id,
        cart_snapshot=snapshot,
        expires_at=expires_at,
        used=False,
    )

    db.add(confirmation)
    db.commit()

    return {
        "confirmation_id": confirmation_id,
        "expires_at": expires_at.isoformat(),
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "delivery_address": address,
        "items": [
            {
                "dish_id": item["dish_id"],
                "dish_name": item["dish_name"],
                "quantity": item["quantity"],
                "unit_price": item["unit_price"],
                "line_total": item["line_total"],
            }
            for item in items
        ],
        "subtotal": str(subtotal),
        "delivery_fee": str(DELIVERY_FEE),
        "total_amount": str(subtotal + DELIVERY_FEE),
        "currency": "INR",
        "requires_additional_confirmation": (
            subtotal + DELIVERY_FEE > HIGH_VALUE_THRESHOLD
        ),
        **eta,
    }


def place_order(
    db: Session,
    user: User,
    confirmation_id: str,
    high_value_confirmed: bool = False,
):
    # Lock the confirmation row to prevent simultaneous reuse.
    confirmation = (
        db.query(OrderConfirmation)
        .filter(
            OrderConfirmation.id == confirmation_id,
            OrderConfirmation.user_id == user.id,
        )
        .with_for_update()
        .first()
    )

    if confirmation is None:
        raise HTTPException(
            status_code=404,
            detail="Order confirmation not found.",
        )

    now = get_utc_now()
    expires_at = confirmation.expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if confirmation.used or expires_at <= now:
        raise HTTPException(
            status_code=400,
            detail="This order confirmation is expired or already used.",
        )

    cart, restaurant, items, subtotal = get_validated_cart(db, user)

    if cart.id != confirmation.cart_id:
        raise HTTPException(
            status_code=400,
            detail="Your cart has changed. Please preview your order again.",
        )

    current_address = (
        confirmation.cart_snapshot.get("delivery_address", "")
    )

    validated_address = validate_delivery_address(
        current_address,
        user,
    )

    # Recalculate ETA to ensure the confirmation still matches.
    current_eta = calculate_delivery_eta(
        db=db,
        user=user,
        restaurant=restaurant,
        items=items,
    )

    current_snapshot = {
        "restaurant_id": restaurant.id,
        "items": items,
        "subtotal": str(subtotal),
        "delivery_fee": str(DELIVERY_FEE),
        "total_amount": str(subtotal + DELIVERY_FEE),
        "delivery_address": validated_address,
        **current_eta,
    }

    if current_snapshot != confirmation.cart_snapshot:
        raise HTTPException(
            status_code=400,
            detail="Your cart or delivery estimate has changed. Preview again.",
        )

    total_amount = subtotal + DELIVERY_FEE

    if (
        total_amount > HIGH_VALUE_THRESHOLD
        and not high_value_confirmed
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                "This order exceeds INR 2,000. "
                "Please explicitly confirm the high-value order."
            ),
        )

    order_id = str(uuid4())

    order = Order(
        id=order_id,
        user_id=user.id,
        restaurant_id=restaurant.id,
        status="PLACED",
        total_amount=total_amount,
        delivery_address=validated_address,
    )

    db.add(order)

    for item in items:
        db.add(
            OrderItem(
                id=str(uuid4()),
                order_id=order_id,
                dish_id=item["dish_id"],
                dish_name=item["dish_name"],
                unit_price=Decimal(item["unit_price"]),
                quantity=item["quantity"],
            )
        )

    # Consume the confirmation exactly once.
    confirmation.used = True

    # Complete this cart so the next order gets a fresh cart.
    cart.status = "ORDERED"

    db.commit()
    db.refresh(order)

    return {
        "order_id": order.id,
        "status": order.status,
        "restaurant_id": order.restaurant_id,
        "total_amount": str(order.total_amount),
        "delivery_address": order.delivery_address,
        "created_at": order.created_at.isoformat(),
        **current_eta,
    }


ORDER_STATUS_FLOW = [
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
]


def advance_order_status(db: Session, user: User, order_id: str):
    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == user.id,
        )
        .first()
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found.",
        )

    if order.status in ("CANCELLED", "DELIVERED"):
        return order

    current_index = ORDER_STATUS_FLOW.index(order.status)

    if current_index < len(ORDER_STATUS_FLOW) - 1:
        order.status = ORDER_STATUS_FLOW[current_index + 1]
        order.updated_at = get_utc_now()
        db.commit()
        db.refresh(order)

    return order


def cancel_order(db: Session, user: User, order_id: str):
    order = (
        db.query(Order)
        .filter(
            Order.id == order_id,
            Order.user_id == user.id,
        )
        .first()
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found.",
        )

    if order.status not in ("PLACED", "ACCEPTED"):
        raise HTTPException(
            status_code=400,
            detail=(
                "This order can no longer be cancelled. "
                "Preparation has started or the order is complete."
            ),
        )

    order.status = "CANCELLED"
    order.updated_at = get_utc_now()

    db.commit()
    db.refresh(order)

    return order
