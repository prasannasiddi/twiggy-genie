import asyncio
import httpx


API_URL = "http://127.0.0.1:8000"


async def main():
    async with httpx.AsyncClient(timeout=120.0) as client:

        token_response = await client.post(
            f"{API_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Hyderabad",
                "budget": 500,
            },
        )
        token_response.raise_for_status()

        token = token_response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        # First conversation turn.
        first = await client.post(
            f"{API_URL}/api/chat",
            headers=headers,
            json={
                "message": "Find open restaurants in Hyderabad."
            },
        )
        first.raise_for_status()
        first_data = first.json()

        conversation_id = first_data["conversation_id"]

        print("FIRST TURN:")
        print(first_data["assistant_message"])
        print("Conversation:", conversation_id)

        # Second turn uses the same conversation ID.
        second = await client.post(
            f"{API_URL}/api/chat",
            headers=headers,
            json={
                "message": "Check the menu at Dosa Darbar 58. Show me safe vegetarian dishes without peanuts under INR 500.",
                "conversation_id": conversation_id,
            },
        )
        second.raise_for_status()
        second_data = second.json()

        print("\nSECOND TURN:")
        print(second_data["assistant_message"])

        print("\nSECOND TURN TOOL TRACE:")
        for item in second_data["tool_trace"]:
            print(item)

        print("\nSAME CONVERSATION:", 
              second_data["conversation_id"] == conversation_id)
        
        print("\nEVALUATION METRICS:")
        print("Latency (ms):", second_data.get("latency_ms"))
        print("Prompt tokens:", second_data.get("prompt_tokens"))
        print("Response tokens:", second_data.get("response_tokens"))
        print("Total tokens:", second_data.get("total_tokens"))


if __name__ == "__main__":
    asyncio.run(main())