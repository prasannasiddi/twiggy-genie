
import asyncio

from app.agent.tool_executor import TwiggyToolExecutor


class FakeMCPClient:
    def __init__(self):
        self.calls = []
        self.fail_next_call = False

    async def call_tool(self, tool_name, arguments):
        self.calls.append((tool_name, arguments.copy()))

        if self.fail_next_call:
            self.fail_next_call = False
            return {
                "success": False,
                "error": "Simulated temporary MCP failure.",
            }

        return {
            "success": True,
            "data": {"status": "MOCK_ORDER_PLACED"},
        }


async def main():
    fake_client = FakeMCPClient()
    executor = TwiggyToolExecutor(fake_client)

    requested_id = "preview-123"
    wrong_id = "preview-999"
    arguments = {"confirmation_id": requested_id}

    # Test 1: No approval.
    result1 = await executor.execute("place_order", arguments.copy())
    print("TEST 1 - No approval:", result1)
    assert result1.get("approval_required") is True
    assert len(fake_client.calls) == 0

    # Test 2: Wrong preview ID.
    result2 = await executor.execute(
        "place_order",
        arguments.copy(),
        approved_confirmation_id=wrong_id,
    )
    print("\nTEST 2 - Wrong preview ID:", result2)
    assert result2.get("approval_required") is True
    assert len(fake_client.calls) == 0

    # Test 3: Simulate a temporary MCP failure.
    fake_client.fail_next_call = True

    result3 = await executor.execute(
        "place_order",
        arguments.copy(),
        approved_confirmation_id=requested_id,
    )
    print("\nTEST 3 - Temporary MCP failure:", result3)
    assert result3.get("success") is False
    assert requested_id not in executor.consumed_confirmation_ids
    assert len(fake_client.calls) == 1

    # Test 4: Retry using the same approval after the failure.
    result4 = await executor.execute(
        "place_order",
        arguments.copy(),
        approved_confirmation_id=requested_id,
    )
    print("\nTEST 4 - Retry after failure:", result4)
    assert result4.get("success") is True
    assert requested_id in executor.consumed_confirmation_ids
    assert len(fake_client.calls) == 2

    # Test 5: Reusing a successful approval must be blocked.
    result5 = await executor.execute(
        "place_order",
        arguments.copy(),
        approved_confirmation_id=requested_id,
    )
    print("\nTEST 5 - Reused approval:", result5)
    assert result5.get("approval_required") is True
    assert len(fake_client.calls) == 2

    # Test 6: Fresh high-value approval.
    high_value_id = "preview-high-value-456"
    high_value_args = {
        "confirmation_id": high_value_id,
        "high_value_confirmed": False,
    }

    result6 = await executor.execute(
        "place_order",
        high_value_args,
        approved_confirmation_id=high_value_id,
        approved_high_value=True,
    )
    print("\nTEST 6 - High-value approval:", result6)
    assert result6.get("success") is True
    assert fake_client.calls[-1][1]["high_value_confirmed"] is True

    print("\nALL 6 APPROVAL GATE TESTS PASSED.")


if __name__ == "__main__":
    asyncio.run(main())
