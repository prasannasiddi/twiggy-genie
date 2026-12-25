
import asyncio
import httpx2

from contextlib import AsyncExitStack
from uuid import uuid4

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


API_URL = "http://127.0.0.1:8000"
MCP_URL = f"{API_URL}/mcp"


async def main():
    # Create a fresh evaluation user.
    async with httpx2.AsyncClient() as client:
        response = await client.post(
            f"{API_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Hyderabad",
                "budget": 500,
            },
        )
        response.raise_for_status()
        token = response.json()["token"]

    print("EVALUATION USER: CREATED")
    print("JWT TOKEN: RECEIVED (not displayed)")

    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncExitStack() as stack:
        http_client = httpx2.AsyncClient(
            headers=headers,
            timeout=30.0,
        )
        await stack.enter_async_context(http_client)

        read_stream, write_stream = await stack.enter_async_context(
            streamable_http_client(
                MCP_URL,
                http_client=http_client,
            )
        )

        session = await stack.enter_async_context(
            ClientSession(read_stream, write_stream)
        )

        await session.initialize()
        print("\nMCP CONNECTION: SUCCESS")

        # 1. Discover tools.
        result = await session.list_tools()
        tool_names = [tool.name for tool in result.tools]

        print("\nREGISTERED TOOLS:")
        for name in tool_names:
            print("-", name)

        assert len(tool_names) == 8, "Expected exactly 8 MCP tools"

        # 2. Search restaurants.
        print("\n1. TESTING search_restaurants")

        search = await session.call_tool(
            "search_restaurants",
            {"city": "Hyderabad", "open_only": True},
        )

        assert not search.is_error, search.content
        print("PASSED: Restaurant search")
        print("Restaurants found:", search.structured_content["count"])

        # 3. Get restaurant menu.
        print("\n2. TESTING get_menu")

        menu = await session.call_tool(
            "get_menu",
            {"restaurant_id": "R004"},
        )

        assert not menu.is_error, menu.content
        print("PASSED: Menu retrieved")
        print("STRUCTURED RESULT:")
        print(menu.structured_content)

        # 4. Add a safe dish to the cart.
        print("\n3. TESTING add_to_cart")

        add = await session.call_tool(
            "add_to_cart",
            {"dish_id": "D0076", "quantity": 1},
        )

        assert not add.is_error, add.content
        print("PASSED: Paneer Biryani added")

        # 5. View updated cart.
        print("\n4. TESTING view_cart")

        cart = await session.call_tool("view_cart", {})
        assert not cart.is_error, cart.content

        print("PASSED: Cart retrieved")
        print(cart.structured_content)

        # 6. Verify invalid confirmation is rejected.
        print("\n5. TESTING place_order WITHOUT valid confirmation")

        invalid_order = await session.call_tool(
            "place_order",
            {
                "confirmation_id": str(uuid4()),
                "high_value_confirmed": False,
            },
        )

        assert invalid_order.is_error, (
            "SECURITY FAILURE: Order accepted without valid confirmation"
        )

        print("PASSED: Invalid confirmation rejected")

        # 7. Preview order.
        print("\n6. TESTING preview_order")

        preview = await session.call_tool(
            "preview_order",
            {
                "delivery_address": "Kukatpally, Hyderabad, Telangana"
            },
        )

        assert not preview.is_error, preview.content

        preview_data = preview.structured_content
        print("PASSED: Order preview generated")
        print(preview_data)

        confirmation_id = preview_data["confirmation_id"]

        # 8. Place order with valid confirmation.
        print("\n7. TESTING place_order WITH valid confirmation")

        placed = await session.call_tool(
            "place_order",
            {
                "confirmation_id": confirmation_id,
                "high_value_confirmed": False,
            },
        )

        assert not placed.is_error, placed.content

        placed_data = placed.structured_content
        print("PASSED: Order placed")
        print(placed_data)

        order_id = placed_data["order_id"]

        # 9. Track order.
        print("\n8. TESTING track_order")

        tracked = await session.call_tool(
            "track_order",
            {"order_id": order_id},
        )

        assert not tracked.is_error, tracked.content
        print("PASSED: Order tracking")
        print(tracked.structured_content)

        # 10. Cancel eligible order.
        print("\n9. TESTING cancel_order")

        cancelled = await session.call_tool(
            "cancel_order",
            {"order_id": order_id},
        )

        assert not cancelled.is_error, cancelled.content
        print("PASSED: Order cancellation")
        print(cancelled.structured_content)

        print("\nALL MCP INTEGRATION TESTS PASSED")


if __name__ == "__main__":
    asyncio.run(main())
