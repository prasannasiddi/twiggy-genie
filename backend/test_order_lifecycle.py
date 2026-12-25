
from uuid import uuid4
from decimal import Decimal

from fastapi import HTTPException

from app.database import SessionLocal
from app.models.models import User, Order
from app.services.order_service import (
    advance_order_status,
    cancel_order,
)

db = SessionLocal()
user_id = str(uuid4())
other_user_id = str(uuid4())
order_id = str(uuid4())

try:
    user = User(
        id=user_id,
        name="Lifecycle Test User",
        diet="veg",
        allergens=[],
        city="Hyderabad",
        address="Test Address",
        default_budget=Decimal("500"),
    )

    other_user = User(
        id=other_user_id,
        name="Other Test User",
        diet="veg",
        allergens=[],
        city="Hyderabad",
        address="Test Address",
        default_budget=Decimal("500"),
    )

    db.add_all([user, other_user])
    db.commit()

    order = Order(
        id=order_id,
        user_id=user_id,
        restaurant_id="R004",
        status="PLACED",
        total_amount=Decimal("373"),
        delivery_address="Test Address",
    )

    db.add(order)
    db.commit()

    print("\n1. TEST STATUS PROGRESSION")

    expected = [
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED",
    ]

    for status in expected:
        result = advance_order_status(db, user, order_id)
        assert result.status == status
        print(f"PASSED: Order reached {status}")

    print("\n2. TEST DELIVERED ORDER STAYS DELIVERED")

    result = advance_order_status(db, user, order_id)
    assert result.status == "DELIVERED"
    print("PASSED: Delivered order remains unchanged.")

    print("\n3. TEST CANNOT CANCEL DELIVERED ORDER")

    try:
        cancel_order(db, user, order_id)
        raise AssertionError("Delivered order was cancelled.")
    except HTTPException as exc:
        assert exc.status_code == 400
        print("PASSED: Delivered order cancellation rejected.")

    print("\n4. TEST USER OWNERSHIP")

    try:
        advance_order_status(db, other_user, order_id)
        raise AssertionError("Another user accessed this order.")
    except HTTPException as exc:
        assert exc.status_code == 404
        print("PASSED: Other user cannot access the order.")

    print("\n5. TEST EARLY CANCELLATION")

    cancellable_order_id = str(uuid4())

    cancellable_order = Order(
        id=cancellable_order_id,
        user_id=user_id,
        restaurant_id="R004",
        status="PLACED",
        total_amount=Decimal("373"),
        delivery_address="Test Address",
    )

    db.add(cancellable_order)
    db.commit()

    result = cancel_order(db, user, cancellable_order_id)

    assert result.status == "CANCELLED"
    print("PASSED: PLACED order can be cancelled.")

    print("\nALL LIFECYCLE TESTS PASSED.")

finally:
    db.rollback()

    db.query(Order).filter(
        Order.user_id.in_([user_id, other_user_id])
    ).delete(synchronize_session=False)

    db.query(User).filter(
        User.id.in_([user_id, other_user_id])
    ).delete(synchronize_session=False)

    db.commit()
    db.close()

    print("\nTemporary test records cleaned up.")
