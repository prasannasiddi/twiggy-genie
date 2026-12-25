
import csv
from pathlib import Path
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import engine
from app.models.models import Restaurant, Dish


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = PROJECT_ROOT / "dataset" / "twiggy_genie_v1"
BATCH_SIZE = 500


def chunks(items, size):
    for start in range(0, len(items), size):
        yield items[start:start + size]


def parse_bool(value):
    return str(value).strip().lower() in {"true", "1", "yes"}


def parse_allergens(value):
    if not value:
        return []

    return [
        item.strip()
        for item in value.split(";")
        if item.strip()
    ]


def read_csv(filename):
    path = DATASET_DIR / filename

    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def load_restaurants(session):
    rows = read_csv("restaurants.csv")
    records = []

    for row in rows:
        records.append({
            "id": row["id"],
            "name": row["name"],
            "city": row["city"],
            "cuisine": row["cuisine"],
            "description": row.get("description", ""),
            "latitude": float(row["lat"]),
            "longitude": float(row["lng"]),
            "rating": float(row["rating"]) if row.get("rating") else None,
            "open_hours": row.get("open_hours"),
            "is_open": parse_bool(row["is_open"]),
            "price_band": int(row["price_band"]) if row.get("price_band") else None,
        })

    for batch in chunks(records, BATCH_SIZE):
        statement = insert(Restaurant).values(batch)

        statement = statement.on_conflict_do_update(
            index_elements=["id"],
            set_={
                "name": statement.excluded.name,
                "city": statement.excluded.city,
                "cuisine": statement.excluded.cuisine,
                "description": statement.excluded.description,
                "latitude": statement.excluded.latitude,
                "longitude": statement.excluded.longitude,
                "rating": statement.excluded.rating,
                "open_hours": statement.excluded.open_hours,
                "is_open": statement.excluded.is_open,
                "price_band": statement.excluded.price_band,
            },
        )

        session.execute(statement, execution_options={"compiled_cache": None})

    session.commit()
    print(f"Restaurants imported: {len(records)}")


def load_dishes(session):
    rows = read_csv("dishes.csv")
    records = []

    for row in rows:
        records.append({
            "id": row["id"],
            "restaurant_id": row["restaurant_id"],
            "name": row["name"],
            "veg_type": row["veg_type"].strip().lower(),
            "jain_friendly": parse_bool(row["jain_friendly"]),
            "spice_level": int(row["spice_level"]) if row.get("spice_level") else None,
            "allergens": parse_allergens(row.get("allergens", "")),
            "price": Decimal(row["price"]),
            "prep_minutes": int(row["prep_minutes"]),
            "rating": float(row["rating"]) if row.get("rating") else None,
        })

    total = len(records)
    completed = 0

    for batch in chunks(records, BATCH_SIZE):
        statement = insert(Dish).values(batch)

        statement = statement.on_conflict_do_update(
            index_elements=["id"],
            set_={
                "restaurant_id": statement.excluded.restaurant_id,
                "name": statement.excluded.name,
                "veg_type": statement.excluded.veg_type,
                "jain_friendly": statement.excluded.jain_friendly,
                "spice_level": statement.excluded.spice_level,
                "allergens": statement.excluded.allergens,
                "price": statement.excluded.price,
                "prep_minutes": statement.excluded.prep_minutes,
                "rating": statement.excluded.rating,
            },
        )

        session.execute(statement)
        session.commit()

        completed += len(batch)
        print(f"Dishes imported: {completed}/{total}")


def verify_database(session):
    restaurant_count = session.query(func.count(Restaurant.id)).scalar()
    dish_count = session.query(func.count(Dish.id)).scalar()

    print("\nDATABASE VERIFICATION")
    print("---------------------")
    print(f"Restaurants: {restaurant_count}")
    print(f"Dishes: {dish_count}")

    cities = [
        row[0]
        for row in session.query(Restaurant.city)
        .distinct()
        .order_by(Restaurant.city)
        .all()
    ]

    print(f"Cities: {', '.join(cities)}")

    if restaurant_count != 120 or dish_count != 3000:
        raise RuntimeError(
            f"Count mismatch: expected 120 restaurants and 3000 dishes; "
            f"found {restaurant_count} and {dish_count}."
        )

    print("\nSUCCESS: All 120 restaurants and 3000 dishes verified!")


def seed_database():
    if not DATASET_DIR.exists():
        raise FileNotFoundError(f"Dataset directory missing: {DATASET_DIR}")

    print("Starting batch dataset import...")

    with Session(engine) as session:
        load_restaurants(session)
        load_dishes(session)
        verify_database(session)


if __name__ == "__main__":
    seed_database()
