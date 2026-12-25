
import math

from app.database import SessionLocal
from app.models.models import User, Restaurant, Dish
from app.services.order_service import calculate_delivery_eta


def main():
    db = SessionLocal()

    try:
        # Find an existing Hyderabad restaurant and one of its dishes.
        restaurant = (
            db.query(Restaurant)
            .filter(
                Restaurant.city == "Hyderabad",
                Restaurant.is_open.is_(True),
            )
            .first()
        )

        if restaurant is None:
            raise RuntimeError("No open Hyderabad restaurant found.")

        dish = (
            db.query(Dish)
            .filter(Dish.restaurant_id == restaurant.id)
            .first()
        )

        if dish is None:
            raise RuntimeError("No dish found for the selected restaurant.")

        print("Restaurant:", restaurant.name)
        print("Restaurant coordinates:",
              restaurant.latitude, restaurant.longitude)
        print("Dish:", dish.name)
        print("Preparation time:", dish.prep_minutes, "minutes")

        # Test 1: Coordinates available.
        user_with_coordinates = User(
            id="eta-test-user",
            name="ETA Test",
            diet="veg",
            allergens=[],
            city=restaurant.city,
            latitude=restaurant.latitude,
            longitude=restaurant.longitude,
        )

        eta = calculate_delivery_eta(
            db=db,
            user=user_with_coordinates,
            restaurant=restaurant,
            items=[{"dish_id": dish.id}],
        )

        print("\nTEST 1: Coordinates available")
        print(eta)

        assert eta["prep_minutes"] == dish.prep_minutes
        assert eta["distance_km"] == 0.0
        assert eta["travel_minutes"] == 1
        assert eta["eta_minutes"] == dish.prep_minutes + 1
        assert eta["eta_method"] == "distance_based_estimate"

        print("PASSED: Coordinate-based ETA calculation.")

        # Test 2: Customer coordinates unavailable.
        user_without_coordinates = User(
            id="eta-test-user-no-coordinates",
            name="ETA Test",
            diet="veg",
            allergens=[],
            city=restaurant.city,
            latitude=None,
            longitude=None,
        )

        eta_without_coordinates = calculate_delivery_eta(
            db=db,
            user=user_without_coordinates,
            restaurant=restaurant,
            items=[{"dish_id": dish.id}],
        )

        print("\nTEST 2: Coordinates unavailable")
        print(eta_without_coordinates)

        assert eta_without_coordinates["prep_minutes"] == dish.prep_minutes
        assert eta_without_coordinates["distance_km"] is None
        assert eta_without_coordinates["travel_minutes"] is None
        assert eta_without_coordinates["eta_minutes"] is None
        assert (
            eta_without_coordinates["eta_method"]
            == "coordinates_unavailable"
        )

        print("PASSED: Missing coordinates handled correctly.")

        # Test 3: Verify a known Haversine calculation independently.
        # Hyderabad-area coordinates approximately 1 km apart.
        lat1, lon1 = 17.3850, 78.4867
        lat2, lon2 = 17.3850, 78.4974

        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)

        haversine = (
            math.sin(delta_lat / 2) ** 2
            + math.cos(math.radians(lat1))
            * math.cos(math.radians(lat2))
            * math.sin(delta_lon / 2) ** 2
        )

        known_distance = (
            2 * 6371.0 * math.asin(math.sqrt(haversine))
        )

        print("\nTEST 3: Independent distance sanity check")
        print("Approximate distance:", round(known_distance, 2), "km")

        assert 1.1 <= known_distance <= 1.2

        print("PASSED: Haversine distance sanity check.")

        print("\nALL 3 ETA TESTS PASSED.")

    finally:
        db.close()


if __name__ == "__main__":
    main()
