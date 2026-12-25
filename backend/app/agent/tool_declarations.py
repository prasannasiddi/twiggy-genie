from google.genai import types


TWIGGY_TOOLS = [
    types.Tool(
        function_declarations=[
            types.FunctionDeclaration(
                name="search_restaurants",
                description=(
                    "Search for restaurants in the authenticated user's "
                    "registered city. Cuisine means an actual food category "
                    "such as South Indian, North Indian, Chinese, Biryani, "
                    "or Italian, never a dietary preference. For vegetarian, "
                    "Jain, eggetarian, or non-vegetarian requests, use "
                    "requested_diet instead. This parameter can only narrow "
                    "the authenticated user's registered dietary restrictions. "
                    "Never use it to weaken profile restrictions. The backend "
                    "always enforces profile allergens. Do not repeat an "
                    "identical search."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "city": types.Schema(
                            type=types.Type.STRING,
                            description=(
                                "Required: the authenticated user's "
                                "registered city."
                            ),
                        ),
                        "cuisine": types.Schema(
                            type=types.Type.STRING,
                            description=(
                                "Optional actual cuisine category only, "
                                "for example South Indian, Chinese, "
                                "Biryani, or Italian. Never use "
                                "vegetarian, vegan, Jain, or non-veg here."
                            ),
                        ),
                        "min_rating": types.Schema(
                            type=types.Type.NUMBER,
                            description="Optional minimum restaurant rating.",
                        ),
                        "open_only": types.Schema(
                            type=types.Type.BOOLEAN,
                            description=(
                                "True to return only currently open "
                                "restaurants. Defaults to true."
                            ),
                        ),
                        "requested_diet": types.Schema(
                            type=types.Type.STRING,
                            description=(
                                "Optional requested dietary filter: veg, "
                                "jain, eggetarian, or nonveg. Use jain when "
                                "the user specifically requests Jain food. "
                                "This can only make profile restrictions stricter."
                            ),
                        ),
                    },
                    required=["city"],
                ),
            ),
            types.FunctionDeclaration(
                name="get_menu",
                description=(
                    "Retrieve actual available dishes from a restaurant. "
                    "The backend always enforces the authenticated user's "
                    "registered diet and allergens. Use requested_diet when "
                    "the user asks for a stricter dietary preference such "
                    "as Jain. Never weaken profile restrictions. Recommend "
                    "only dishes actually returned by this tool."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "restaurant_id": types.Schema(
                            type=types.Type.STRING,
                            description="Restaurant ID from search results.",
                        ),
                        "max_price": types.Schema(
                            type=types.Type.NUMBER,
                            description="Optional maximum dish price in INR.",
                        ),
                        "requested_diet": types.Schema(
                            type=types.Type.STRING,
                            description=(
                                "Optional requested dietary filter: veg, "
                                "jain, eggetarian, or nonveg. Use jain for "
                                "a Jain food request. The backend combines "
                                "this with the registered profile safely."
                            ),
                        ),
                    },
                    required=["restaurant_id"],
                ),
            ),
            types.FunctionDeclaration(
                name="add_to_cart",
                description=(
                    "Add a specific dish to the authenticated user's cart. "
                    "Only call after the user clearly requests the item. "
                    "Dietary, allergen, restaurant, and quantity restrictions "
                    "are enforced by the backend."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "dish_id": types.Schema(
                            type=types.Type.STRING,
                            description="Exact dish ID from get_menu.",
                        ),
                        "quantity": types.Schema(
                            type=types.Type.INTEGER,
                            description="Requested quantity. Defaults to 1.",
                        ),
                    },
                    required=["dish_id"],
                ),
            ),
            types.FunctionDeclaration(
                name="view_cart",
                description=(
                    "View the authenticated user's current cart, including "
                    "items, quantities, and subtotal."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={},
                ),
            ),
            types.FunctionDeclaration(
                name="preview_order",
                description=(
                    "Preview the current cart and generate a five-minute, "
                    "single-use confirmation ID. This must happen before "
                    "every order placement. Use only a delivery address "
                    "explicitly provided or confirmed by the user, or "
                    "the address already saved in the authenticated profile."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "delivery_address": types.Schema(
                            type=types.Type.STRING,
                            description=(
                                "Optional delivery address explicitly "
                                "provided or confirmed by the user."
                            ),
                        ),
                    },
                ),
            ),
            types.FunctionDeclaration(
                name="place_order",
                description=(
                    "Place an order using the exact valid confirmation ID "
                    "returned by preview_order. Only call after the user "
                    "explicitly confirms the displayed order preview. "
                    "Never call merely because the model or restaurant "
                    "suggests placing an order. Orders above INR 2,000 "
                    "require additional explicit user confirmation."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "confirmation_id": types.Schema(
                            type=types.Type.STRING,
                            description=(
                                "Exact confirmation ID from the latest "
                                "successful preview_order call."
                            ),
                        ),
                        "high_value_confirmed": types.Schema(
                            type=types.Type.BOOLEAN,
                            description=(
                                "True only after the user explicitly "
                                "confirms an order total above INR 2,000."
                            ),
                        ),
                    },
                    required=["confirmation_id"],
                ),
            ),
            types.FunctionDeclaration(
                name="track_order",
                description=(
                    "Track an existing order belonging to the authenticated "
                    "user. The simulator advances one status stage per call. "
                    "Call only when the user requests tracking."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "order_id": types.Schema(
                            type=types.Type.STRING,
                            description="Order ID to track.",
                        ),
                    },
                    required=["order_id"],
                ),
            ),
            types.FunctionDeclaration(
                name="cancel_order",
                description=(
                    "Cancel an eligible order belonging to the authenticated "
                    "user. Only call when the user explicitly requests "
                    "cancellation. Cancellation is allowed only before "
                    "preparation starts."
                ),
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "order_id": types.Schema(
                            type=types.Type.STRING,
                            description="Order ID to cancel.",
                        ),
                    },
                    required=["order_id"],
                ),
            ),
        ]
    )
]
