
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.models import Restaurant, Dish


def search_restaurants(
    session: Session,
    city: str,
    cuisine: str | None = None,
    min_rating: float | None = None,
    open_only: bool = True,
    diet: str | None = None,
    allergens: list[str] | None = None,
):
    statement = select(Restaurant).where(
        Restaurant.city.ilike(city.strip())
    )

    if cuisine:
        statement = statement.where(
            Restaurant.cuisine.ilike(f"%{cuisine.strip()}%")
        )

    if min_rating is not None:
        statement = statement.where(
            Restaurant.rating >= min_rating
        )

    if open_only:
        statement = statement.where(Restaurant.is_open.is_(True))

    statement = statement.order_by(
        Restaurant.rating.desc(),
        Restaurant.name
    )

    restaurants = session.scalars(statement).all()

    if diet is not None:
        if diet not in ("veg", "jain", "eggetarian", "nonveg"):
            raise ValueError("Unsupported diet.")

        restaurant_ids = [r.id for r in restaurants]
        compatible_restaurant_ids = set()

        if restaurant_ids:
            dish_statement = select(
                Dish.restaurant_id,
                Dish.veg_type,
                Dish.jain_friendly,
                Dish.allergens,
            ).where(Dish.restaurant_id.in_(restaurant_ids))

            blocked_allergens = {
                a.strip().lower() for a in (allergens or [])
            }

            for dish in session.execute(dish_statement):
                if diet == "veg" and dish.veg_type != "veg":
                    continue

                if diet == "jain" and not (
                    dish.veg_type == "veg" and dish.jain_friendly
                ):
                    continue

                if diet == "eggetarian" and dish.veg_type not in (
                    "veg", "egg"
                ):
                    continue

                dish_allergens = {
                    a.strip().lower() for a in (dish.allergens or [])
                }

                if blocked_allergens.intersection(dish_allergens):
                    continue

                compatible_restaurant_ids.add(dish.restaurant_id)

        restaurants = [
            r for r in restaurants
            if r.id in compatible_restaurant_ids
        ]

    return [
        {
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "description": restaurant.description,
            "rating": restaurant.rating,
            "is_open": restaurant.is_open,
            "price_band": restaurant.price_band,
        }
        for restaurant in restaurants
    ]


def get_restaurant_menu(
    session: Session,
    restaurant_id: str,
    diet: str | None = None,
    allergens: list[str] | None = None,
    max_price: float | None = None,
):
    restaurant = session.get(Restaurant, restaurant_id)

    if not restaurant:
        return None

    statement = select(Dish).where(
        Dish.restaurant_id == restaurant_id
    )

    if max_price is not None:
        statement = statement.where(Dish.price <= max_price)

    if diet == "veg":
        statement = statement.where(Dish.veg_type == "veg")
    elif diet == "jain":
        statement = statement.where(
            Dish.veg_type == "veg",
            Dish.jain_friendly.is_(True),
        )
    elif diet == "eggetarian":
        statement = statement.where(
            Dish.veg_type.in_(["veg", "egg"])
        )
    elif diet == "nonveg":
        pass
    elif diet is not None:
        raise ValueError(
            "Unsupported diet. Use veg, jain, eggetarian or nonveg."
        )

    statement = statement.order_by(Dish.rating.desc(), Dish.name)
    dishes = session.scalars(statement).all()

    blocked_allergens = {
        allergen.strip().lower()
        for allergen in (allergens or [])
    }

    safe_dishes = [
        dish for dish in dishes
        if not blocked_allergens.intersection(
            allergen.lower() for allergen in (dish.allergens or [])
        )
    ]

    return {
        "restaurant": {
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "is_open": restaurant.is_open,
            "rating": restaurant.rating,
        },
        "dishes": [
            {
                "id": dish.id,
                "name": dish.name,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "spice_level": dish.spice_level,
                "allergens": dish.allergens or [],
                "price": float(dish.price),
                "prep_minutes": dish.prep_minutes,
                "rating": dish.rating,
            }
            for dish in safe_dishes
        ],
        "total_dishes": len(safe_dishes),
    }
