
from uuid import uuid4
from decimal import Decimal

from fastapi import HTTPException

from app.database import SessionLocal
from app.models.models import User, Cart, CartItem, Restaurant, Dish
from app.services.cart_service import add_item_to_cart, view_cart


db = SessionLocal()
test_user_id = str(uuid4())


def expect_rejection(label, operation, expected_text):
    try:
        operation()
        raise AssertionError(f"FAILED: {label} was not rejected.")
    except HTTPException as exc:
        detail = str(exc.detail).lower()
        if expected_text.lower() not in detail:
            raise AssertionError(
                f"{label}: unexpected rejection: {exc.detail}"
            )
        print(f"PASSED: {label} rejected correctly.")


try:
    user = User(
        id=test_user_id,
        name="Guardrail Test User",
        email=None,
        password_hash=None,
        diet="veg",
        allergens=["peanut"],
        city="Hyderabad",
        default_budget=Decimal("500"),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Find a safe vegetarian dish at R005 for the mixed-restaurant test.
    other_restaurant_dish = (
        db.query(Dish)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .filter(
            Dish.restaurant_id == "R005",
            Dish.veg_type == "veg",
            Restaurant.is_open.is_(True),
        )
        .all()
    )

    other_dish = next(
        (
            dish for dish in other_restaurant_dish
            if "peanut" not in {
                a.lower() for a in (dish.allergens or [])
            }
        ),
        None,
    )

    if other_dish is None:
        raise RuntimeError(
            "No safe vegetarian test dish found at R005."
        )

    print("\n1. ADD A VALID VEGETARIAN DISH")
    result = add_item_to_cart(db, user, "D0076", 1)
    assert result["item_count"] == 1
    print("PASSED: Paneer Biryani added.")

    print("\n2. BLOCK A NON-VEGETARIAN DISH")
    expect_rejection(
        "Vegetarian diet protection",
        lambda: add_item_to_cart(db, user, "D0082", 1),
        "vegetarian preference",
    )

    print("\n3. BLOCK A PEANUT-CONTAINING DISH")
    expect_rejection(
        "Peanut allergy protection",
        lambda: add_item_to_cart(db, user, "D0229", 1),
        "allergen",
    )

    print("\n4. BLOCK A DIFFERENT RESTAURANT")
    expect_rejection(
        "Single-restaurant cart protection",
        lambda: add_item_to_cart(db, user, other_dish.id, 1),
        "another restaurant",
    )

    print("\n5. VERIFY THE ORIGINAL CART IS UNCHANGED")
    result = view_cart(db, user)
    assert len(result["items"]) == 1
    assert result["items"][0]["dish_id"] == "D0076"
    assert result["subtotal"] == "343.00"
    print("PASSED: Only Paneer Biryani remains in the cart.")

    print("\nALL CART GUARDRAIL TESTS PASSED.")

finally:
    db.rollback()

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
    print("Temporary test data cleaned up.")
