
from datetime import datetime, timezone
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
    OrderConfirmation,
)


def get_or_create_active_cart(db: Session, user: User) -> Cart:
    cart = (
        db.query(Cart)
        .filter(Cart.user_id == user.id, Cart.status == "ACTIVE")
        .first()
    )

    if cart is None:
        cart = Cart(
            id=str(uuid4()),
            user_id=user.id,
            status="ACTIVE",
        )
        db.add(cart)
        db.commit()
        db.refresh(cart)

    return cart


def validate_dish_for_user(dish: Dish, user: User):
    diet = user.diet.lower()
    veg_type = dish.veg_type.lower()

    if diet == "veg" and veg_type != "veg":
        raise HTTPException(
            status_code=400,
            detail="This dish does not meet your vegetarian preference.",
        )

    if diet == "jain" and (
        veg_type != "veg" or not dish.jain_friendly
    ):
        raise HTTPException(
            status_code=400,
            detail="This dish does not meet your Jain dietary preference.",
        )

    if diet == "eggetarian" and veg_type == "nonveg":
        raise HTTPException(
            status_code=400,
            detail="This dish does not meet your eggetarian preference.",
        )

    user_allergens = {
        item.lower() for item in (user.allergens or [])
    }
    dish_allergens = {
        item.lower() for item in (dish.allergens or [])
    }

    conflicts = user_allergens.intersection(dish_allergens)

    if conflicts:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "This dish contains an allergen from your profile.",
                "conflicting_allergens": sorted(conflicts),
            },
        )

    return True


def invalidate_pending_confirmations(
    db: Session,
    user: User,
    cart: Cart,
):
    db.query(OrderConfirmation).filter(
        OrderConfirmation.user_id == user.id,
        OrderConfirmation.cart_id == cart.id,
        OrderConfirmation.used.is_(False),
    ).update(
        {"used": True},
        synchronize_session=False,
    )


def add_item_to_cart(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int = 1,
):
    if not isinstance(quantity, int) or not 1 <= quantity <= 50:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be between 1 and 50.",
        )

    dish = db.query(Dish).filter(Dish.id == dish_id).first()

    if dish is None:
        raise HTTPException(status_code=404, detail="Dish not found.")

    validate_dish_for_user(dish, user)

    restaurant = (
        db.query(Restaurant)
        .filter(Restaurant.id == dish.restaurant_id)
        .first()
    )

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found.",
        )

    if not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="This restaurant is currently closed.",
        )

    cart = get_or_create_active_cart(db, user)

    existing_items = (
        db.query(CartItem, Dish)
        .join(Dish, CartItem.dish_id == Dish.id)
        .filter(CartItem.cart_id == cart.id)
        .all()
    )

    # A cart can contain dishes from only one restaurant.
    for cart_item, existing_dish in existing_items:
        if existing_dish.restaurant_id != dish.restaurant_id:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Your cart already contains items from another "
                    "restaurant. Remove those items before switching."
                ),
            )

    cart_item = (
        db.query(CartItem)
        .filter(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id,
        )
        .first()
    )

    if cart_item:
        new_quantity = cart_item.quantity + quantity

        if new_quantity > 50:
            raise HTTPException(
                status_code=400,
                detail="Maximum quantity per dish is 50.",
            )

        cart_item.quantity = new_quantity
    else:
        cart_item = CartItem(
            id=str(uuid4()),
            cart_id=cart.id,
            dish_id=dish_id,
            quantity=quantity,
        )
        db.add(cart_item)

    cart.updated_at = datetime.now(timezone.utc)
    invalidate_pending_confirmations(db, user, cart)

    db.commit()

    return view_cart(db, user)


def update_cart_item_quantity(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int,
):
    if not isinstance(quantity, int) or not 1 <= quantity <= 50:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be between 1 and 50.",
        )

    cart = get_or_create_active_cart(db, user)

    cart_item = (
        db.query(CartItem)
        .filter(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id,
        )
        .first()
    )

    if cart_item is None:
        raise HTTPException(
            status_code=404,
            detail="This dish is not in your cart.",
        )

    dish = db.query(Dish).filter(Dish.id == dish_id).first()

    if dish is None:
        raise HTTPException(status_code=404, detail="Dish not found.")

    validate_dish_for_user(dish, user)

    restaurant = (
        db.query(Restaurant)
        .filter(Restaurant.id == dish.restaurant_id)
        .first()
    )

    if restaurant is None or not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="The restaurant is unavailable.",
        )

    cart_item.quantity = quantity
    cart.updated_at = datetime.now(timezone.utc)

    invalidate_pending_confirmations(db, user, cart)
    db.commit()

    return view_cart(db, user)


def remove_item_from_cart(
    db: Session,
    user: User,
    dish_id: str,
):
    cart = get_or_create_active_cart(db, user)

    cart_item = (
        db.query(CartItem)
        .filter(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id,
        )
        .first()
    )

    if cart_item is None:
        raise HTTPException(
            status_code=404,
            detail="This dish is not in your cart.",
        )

    db.delete(cart_item)
    cart.updated_at = datetime.now(timezone.utc)

    invalidate_pending_confirmations(db, user, cart)
    db.commit()

    return view_cart(db, user)


def view_cart(db: Session, user: User):
    cart = get_or_create_active_cart(db, user)

    rows = (
        db.query(CartItem, Dish)
        .join(Dish, CartItem.dish_id == Dish.id)
        .filter(CartItem.cart_id == cart.id)
        .all()
    )

    items = []
    subtotal = Decimal("0.00")
    item_count = 0

    for cart_item, dish in rows:
        unit_price = Decimal(str(dish.price))
        line_total = unit_price * cart_item.quantity

        items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "restaurant_id": dish.restaurant_id,
            "quantity": cart_item.quantity,
            "unit_price": str(unit_price),
            "line_total": str(line_total),
        })

        subtotal += line_total
        item_count += cart_item.quantity

    return {
        "cart_id": cart.id,
        "user_id": user.id,
        "items": items,
        "item_count": item_count,
        "subtotal": str(subtotal),
        "currency": "INR",
    }
