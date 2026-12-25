
from uuid import uuid4
from decimal import Decimal

from fastapi import HTTPException

from app.database import SessionLocal
from app.models.models import (
    User,
    Cart,
    CartItem,
    Order,
    OrderItem,
    OrderConfirmation,
)
from app.services.cart_service import (
    add_item_to_cart,
    update_cart_item_quantity,
)
from app.services.order_service import preview_order, place_order


db = SessionLocal()
test_user_id = str(uuid4())


def expect_rejection(label, operation):
    try:
        operation()
        raise AssertionError(f"FAILED: {label} was not rejected.")
    except HTTPException as exc:
        print(f"PASSED: {label} rejected. HTTP {exc.status_code}")
        db.rollback()


try:
    user = User(
        id=test_user_id,
        name="Order Workflow Test User",
        email=None,
        password_hash=None,
        diet="veg",
        allergens=["peanut"],
        city="Hyderabad",
        address="Test Address, Hyderabad",
        default_budget=Decimal("500"),
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    print("\n1. ADD DISH TO CART")
    cart_result = add_item_to_cart(db, user, "D0076", 1)
    assert cart_result["subtotal"] == "343.00"
    print("PASSED: Paneer Biryani added.")

    print("\n2. PREVIEW ORDER")
    preview = preview_order(db, user)
    confirmation_id = preview["confirmation_id"]

    assert preview["total_amount"] == "373.00"
    assert preview["requires_additional_confirmation"] is False

    print("PASSED: Preview generated.")
    print("Restaurant:", preview["restaurant_name"])
    print("Subtotal:", preview["subtotal"])
    print("Delivery fee:", preview["delivery_fee"])
    print("Total:", preview["total_amount"])
    print("Five-minute expiry:", preview["expires_at"])

    print("\n3. CHANGE CART AFTER PREVIEW")
    update_cart_item_quantity(db, user, "D0076", 2)
    print("PASSED: Cart quantity changed.")

    print("\n4. REJECT OLD CONFIRMATION")
    expect_rejection(
        "Old confirmation after cart modification",
        lambda: place_order(
            db, user, confirmation_id
        ),
    )

    print("\n5. GENERATE A FRESH PREVIEW")
    preview = preview_order(db, user)
    confirmation_id = preview["confirmation_id"]
    assert preview["total_amount"] == "716.00"
    print("PASSED: New preview generated.")
    print("Updated total:", preview["total_amount"])

    print("\n6. PLACE ORDER WITH VALID CONFIRMATION")
    order_result = place_order(
        db,
        user,
        confirmation_id,
        high_value_confirmed=False,
    )

    assert order_result["status"] == "PLACED"
    assert order_result["total_amount"] == "716.00"
    print("PASSED: Order placed.")
    print("Status:", order_result["status"])
    print("Total:", order_result["total_amount"])

    print("\n7. REJECT REUSE OF CONFIRMATION")
    expect_rejection(
        "Reusing an already consumed confirmation",
        lambda: place_order(
            db, user, confirmation_id
        ),
    )

    print("\nALL ORDER WORKFLOW TESTS PASSED.")

finally:
    db.rollback()

    order_ids = [
        row[0]
        for row in db.query(Order.id)
        .filter(Order.user_id == test_user_id)
        .all()
    ]

    if order_ids:
        db.query(OrderItem).filter(
            OrderItem.order_id.in_(order_ids)
        ).delete(synchronize_session=False)

        db.query(Order).filter(
            Order.id.in_(order_ids)
        ).delete(synchronize_session=False)

    db.query(OrderConfirmation).filter(
        OrderConfirmation.user_id == test_user_id
    ).delete(synchronize_session=False)

    cart_ids = [
        row[0]
        for row in db.query(Cart.id)
        .filter(Cart.user_id == test_user_id)
        .all()
    ]

    if cart_ids:
        db.query(CartItem).filter(
            CartItem.cart_id.in_(cart_ids)
        ).delete(synchronize_session=False)

        db.query(Cart).filter(
            Cart.id.in_(cart_ids)
        ).delete(synchronize_session=False)

    db.query(User).filter(
        User.id == test_user_id
    ).delete(synchronize_session=False)

    db.commit()
    db.close()

    print("\nTemporary test data cleaned up.")
