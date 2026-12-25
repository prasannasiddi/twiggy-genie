
import asyncio
import pprint

import httpx

from app.agent.agent import TwiggyAgent
from app.agent.mcp_client import TwiggyMCPClient
from app.agent.tool_executor import TwiggyToolExecutor


API_URL = "http://127.0.0.1:8000"
USER_CITY = "Hyderabad"


async def main():
    # 1. Create a fresh evaluation user.
    async with httpx.AsyncClient() as http:
        response = await http.post(
            f"{API_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": USER_CITY,
                "budget": 500,
            },
        )
        response.raise_for_status()
        token = response.json()["token"]

    print("1. Evaluation user created.")

    mcp_client = TwiggyMCPClient(token=token)

    try:
        # 2. Connect to authenticated MCP.
        await mcp_client.connect()
        print("2. Authenticated MCP connection successful.")

        executor = TwiggyToolExecutor(mcp_client)

        # Pass the authenticated user's registered city.
        agent = TwiggyAgent(
            executor,
            user_city=USER_CITY,
        )

        # 3. Request a preview without placing the order.
        print("\n3. Requesting order preview...")

        answer = await agent.chat(
            "I want one Idli Sambar (Large) from Dosa Darbar 58. "
            "Add it to my cart. My delivery address is "
            "Test Address, Hyderabad. Show the complete order "
            "preview. Do not place the order yet."
        )

        print("\n4. ORDER PREVIEW:")
        print(answer)

        # 4. Extract the exact confirmation ID returned by MCP.
        confirmation_id = None

        for item in agent.history:
            for part in item.parts or []:
                if part.function_response:
                    if part.function_response.name == "preview_order":
                        result = part.function_response.response

                        if (
                            isinstance(result, dict)
                            and result.get("success") is True
                        ):
                            confirmation_id = (
                                result.get("data", {}).get(
                                    "confirmation_id"
                                )
                            )

        if not confirmation_id:
            raise RuntimeError(
                "No successful preview confirmation ID was found."
            )

        print("\n5. Exact preview confirmation retrieved.")

        # 5. Simulate explicit application approval.
        print("\n6. Submitting explicitly approved order...")

        approval_answer = await agent.chat(
            "I explicitly confirm the exact order preview. "
            "Please place this order now.",
            approved_confirmation_id=confirmation_id,
            approved_high_value=False,
        )

        print("\n7. AGENT RESPONSE:")
        print(approval_answer)

        # 6. Inspect the actual MCP place_order response.
        place_order_called = False
        order_placed = False
        order_response = None

        for item in agent.history:
            for part in item.parts or []:

                if part.function_call:
                    if part.function_call.name == "place_order":
                        place_order_called = True
                        print("\nGemini requested place_order:")
                        pprint.pprint(
                            dict(part.function_call.args or {})
                        )

                if part.function_response:
                    if part.function_response.name == "place_order":
                        order_response = part.function_response.response

                        print("\nACTUAL PLACE ORDER RESPONSE:")
                        pprint.pprint(
                            order_response,
                            sort_dicts=False,
                        )

                        if (
                            isinstance(order_response, dict)
                            and order_response.get("success") is True
                        ):
                            order_placed = True

        print("\n" + "=" * 55)
        print("APPROVED ORDER TEST SUMMARY")
        print("Gemini requested placement:", place_order_called)
        print("MCP confirmed placement:", order_placed)

        if place_order_called and order_placed:
            print(
                "PASSED: Explicitly approved order was successfully placed."
            )
        else:
            print(
                "FAILED: Successful approved order placement "
                "was not verified."
            )

    finally:
        await mcp_client.close()


if __name__ == "__main__":
    asyncio.run(main())
