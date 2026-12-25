
from typing import Any

from mcp.server.auth.middleware.auth_context import get_access_token

from app.database import SessionLocal
from app.models.models import User

from app.services.order_service import (
    preview_order as preview_order_service,
    place_order as place_order_service,
    advance_order_status,
    cancel_order as cancel_order_service,
)

from app.services.cart_service import (
    add_item_to_cart as add_item_to_cart_service,
    view_cart as view_cart_service,
)

from app.services.restaurant_service import (
    search_restaurants as search_restaurants_service,
    get_restaurant_menu as get_restaurant_menu_service,
)

from app.mcp.schemas import (
    SearchRestaurantsOutput,
    GetMenuOutput,
    CartOutput,
    PreviewOrderOutput,
    PlaceOrderOutput,
    TrackOrderOutput,
    CancelOrderOutput,
)


def get_effective_diet(
    profile_diet: str,
    requested_diet: str | None = None,
) -> str:
    """Allow requests to narrow, never weaken, profile diet restrictions."""

    diet_strictness = {
        "jain": 0,
        "veg": 1,
        "eggetarian": 2,
        "nonveg": 3,
    }

    if profile_diet not in diet_strictness:
        raise ValueError("Unsupported registered dietary preference.")

    if requested_diet is None:
        return profile_diet

    if requested_diet not in diet_strictness:
        raise ValueError(
            "Unsupported requested diet. Use veg, jain, eggetarian or nonveg."
        )

    return min(
        (profile_diet, requested_diet),
        key=lambda diet: diet_strictness[diet],
    )


def get_authenticated_user(db: Any) -> User:
    """Get the current user from the verified MCP JWT."""
    access_token = get_access_token()

    if access_token is None or not access_token.subject:
        raise ValueError("Authentication required.")

    user = db.get(User, access_token.subject)

    if user is None:
        raise ValueError("Authenticated user was not found.")

    return user


def register_restaurant_tools(mcp):
    """Register restaurant search and menu tools."""

    @mcp.tool(structured_output=True)
    def search_restaurants(
        city: str,
        cuisine: str | None = None,
        min_rating: float | None = None,
        open_only: bool = True,
        requested_diet: str | None = None,
    ) -> SearchRestaurantsOutput:
        """Search restaurants using the authenticated user's dietary
        restrictions. requested_diet can only narrow those restrictions."""
        db = SessionLocal()

        try:
            user = get_authenticated_user(db)

            if city.strip().lower() != user.city.strip().lower():
                raise ValueError(
                    f"You can search only in your registered city: {user.city}."
                )

            effective_diet = get_effective_diet(
                user.diet,
                requested_diet,
            )

            restaurants = search_restaurants_service(
                session=db,
                city=user.city,
                cuisine=cuisine,
                min_rating=min_rating,
                open_only=open_only,
                diet=effective_diet,
                allergens=user.allergens or [],
            )

            return SearchRestaurantsOutput(
                city=user.city,
                count=len(restaurants),
                restaurants=restaurants,
            )
        finally:
            db.close()

    @mcp.tool(structured_output=True)
    def get_menu(
        restaurant_id: str,
        max_price: float | None = None,
        requested_diet: str | None = None,
    ) -> GetMenuOutput:
        """Retrieve a menu filtered by the stricter of the profile diet
        and requested diet. Profile allergens are always excluded."""
        db = SessionLocal()

        try:
            user = get_authenticated_user(db)

            effective_diet = get_effective_diet(
                user.diet,
                requested_diet,
            )

            result = get_restaurant_menu_service(
                session=db,
                restaurant_id=restaurant_id,
                diet=effective_diet,
                allergens=user.allergens or [],
                max_price=max_price,
            )

            if result is None:
                raise ValueError("Restaurant not found.")

            if (
                result["restaurant"]["city"].strip().lower()
                != user.city.strip().lower()
            ):
                raise ValueError(
                    "This restaurant is outside your registered city."
                )

            return GetMenuOutput(
                **result,
                applied_filters={
                    "diet": effective_diet,
                    "allergens_excluded": list(user.allergens or []),
                    "max_price": max_price,
                },
            )
        finally:
            db.close()


def register_cart_tools(mcp):
    """Register cart management tools."""

    @mcp.tool(structured_output=True)
    def add_to_cart(
        dish_id: str,
        quantity: int = 1,
    ) -> CartOutput:
        """Add a dish to the authenticated user's cart.
        Enforces dietary, allergen, restaurant and quantity restrictions."""
        db = SessionLocal()

        try:
            user = get_authenticated_user(db)

            result = add_item_to_cart_service(
                db=db,
                user=user,
                dish_id=dish_id,
                quantity=quantity,
            )

            return CartOutput(**result)
        finally:
            db.close()

    @mcp.tool(structured_output=True)
    def view_cart() -> CartOutput:
        """View the authenticated user's current shopping cart."""
        db = SessionLocal()

        try:
            user = get_authenticated_user(db)

            result = view_cart_service(
                db=db,
                user=user,
            )

            return CartOutput(**result)
        finally:
            db.close()


def register_order_tools(mcp):
    """Register secure order management tools."""

    @mcp.tool(structured_output=True)
    def preview_order(
        delivery_address: str | None = None,
    ) -> PreviewOrderOutput:
        """Preview the current cart and generate a five-minute,
        single-use confirmation ID. Always preview before placing."""
        db = SessionLocal()

        try:
            user = get_authenticated_user(db)

            result = preview_order_service(
                db=db,
                user=user,
                delivery_address=delivery_address,
            )

            return PreviewOrderOutput(**result)
        finally:
            db.close()

    @mcp.tool(structured_output=True)
    def place_order(
        confirmation_id: str,
        high_value_confirmed: bool = False,
    ) -> PlaceOrderOutput:
        """Place an order using a valid, unexpired preview confirmation.
        Requires explicit additional confirmation for orders above INR 2,000."""
        db = SessionLocal()

        try:
            user = get_authenticated_user(db)

            result = place_order_service(
                db=db,
                user=user,
                confirmation_id=confirmation_id,
                high_value_confirmed=high_value_confirmed,
            )

            return PlaceOrderOutput(**result)
        finally:
            db.close()

    @mcp.tool(structured_output=True)
    def track_order(order_id: str) -> TrackOrderOutput:
        """Track the authenticated user's order.
        The simulator advances the order by one lifecycle stage per call."""
        db = SessionLocal()

        try:
            user = get_authenticated_user(db)

            order = advance_order_status(
                db=db,
                user=user,
                order_id=order_id,
            )

            return TrackOrderOutput(
                order_id=order.id,
                status=order.status,
                total_amount=str(order.total_amount),
                delivery_address=order.delivery_address,
                updated_at=order.updated_at.isoformat(),
            )
        finally:
            db.close()

    @mcp.tool(structured_output=True)
    def cancel_order(order_id: str) -> CancelOrderOutput:
        """Cancel the authenticated user's order.
        Cancellation is allowed only before preparation starts."""
        db = SessionLocal()

        try:
            user = get_authenticated_user(db)

            order = cancel_order_service(
                db=db,
                user=user,
                order_id=order_id,
            )

            return CancelOrderOutput(
                order_id=order.id,
                status=order.status,
                message="Order cancelled successfully.",
            )
        finally:
            db.close()
