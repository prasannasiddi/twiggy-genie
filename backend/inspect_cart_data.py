from app.database import SessionLocal
from app.models.models import Dish, Restaurant

db = SessionLocal()

try:
    dish = db.query(Dish).filter(Dish.id == "D0001").first()

    if dish:
        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()

        print("MANDATORY DATASET CHECK — D0001")
        print("Dish:", dish.name)
        print("Veg type:", dish.veg_type)
        print("Allergens:", dish.allergens)
        print("Restaurant:", restaurant.name if restaurant else "Not found")
        print("Restaurant open:", restaurant.is_open if restaurant else "Unknown")

    print("\nSAFE HYDERABAD VEG DISH CANDIDATES")

    candidates = (
        db.query(Dish, Restaurant)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .filter(
            Restaurant.city == "Hyderabad",
            Restaurant.is_open.is_(True),
            Dish.veg_type == "veg",
        )
        .limit(100)
        .all()
    )

    count = 0
    for dish, restaurant in candidates:
        allergens = {a.lower() for a in (dish.allergens or [])}
        if "peanut" not in allergens:
            print(
                dish.id,
                "|", dish.name,
                "| ₹", dish.price,
                "|", restaurant.name,
                "|", restaurant.id,
            )
            count += 1
            if count == 5:
                break

finally:
    db.close()