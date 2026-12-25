from uuid import uuid4
from decimal import Decimal

from app.database import SessionLocal
from app.models.models import User, Cart, CartItem
from app.services.cart_service import (
    get_or_create_active_cart,
    add_item_to_cart,
    update_cart_item_quantity,
    remove_item_from_cart,
    view_cart,
)

db = SessionLocal()
test_user_id = str(uuid4())

try:
    # Create an isolated test user
    user = User(
        id=test_user_id,
        name="Cart Test User",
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

    print("\n1. CREATE ACTIVE CART")
    cart = get_or_create_active_cart(db, user)
    print("Cart created:", cart.id)

    print("\n2. ADD PANEER BIRYANI")
    result = add_item_to_cart(db, user, "D0076", 1)
    print("Cart after adding:")
    print(result)

    print("\n3. VIEW CART")
    result = view_cart(db, user)
    print(result)

    print("\n4. UPDATE QUANTITY TO 2")
    result = update_cart_item_quantity(db, user, "D0076", 2)
    print(result)

    print("\n5. REMOVE PANEER BIRYANI")
    result = remove_item_from_cart(db, user, "D0076")
    print(result)

    print("\nALL FIVE CART OPERATIONS EXECUTED SUCCESSFULLY")

except Exception:
    db.rollback()
    raise

finally:
    # Remove temporary test records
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
    print("\nTemporary test data cleaned up.")