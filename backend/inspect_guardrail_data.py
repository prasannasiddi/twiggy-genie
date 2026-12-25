from app.database import SessionLocal
from app.models.models import Dish, Restaurant

db = SessionLocal()

try:
    print("NON-VEG DISH CANDIDATES")
    rows = (
        db.query(Dish, Restaurant)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .filter(
            Restaurant.city == "Hyderabad",
            Restaurant.is_open.is_(True),
            Dish.veg_type == "nonveg",
        )
        .limit(3)
        .all()
    )

    for dish, restaurant in rows:
        print(dish.id, "|", dish.name, "|", restaurant.name, "|", restaurant.id)

    print("\nPEANUT-CONTAINING DISH CANDIDATES")
    rows = (
        db.query(Dish, Restaurant)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .filter(
            Restaurant.city == "Hyderabad",
            Restaurant.is_open.is_(True),
        )
        .all()
    )

    count = 0
    for dish, restaurant in rows:
        if "peanut" in {a.lower() for a in (dish.allergens or [])}:
            print(dish.id, "|", dish.name, "|", restaurant.name, "|", restaurant.id)
            count += 1
            if count == 3:
                break

    print("\nDISH FROM A DIFFERENT RESTAURANT")
    dish = (
        db.query(Dish)
        .filter(Dish.restaurant_id == "R005")
        .first()
    )

    if dish:
        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()
        print(dish.id, "|", dish.name, "|", restaurant.name, "|", restaurant.id)

finally:
    db.close()