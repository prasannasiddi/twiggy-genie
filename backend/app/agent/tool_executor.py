
from typing import Any

from app.agent.mcp_client import TwiggyMCPClient


ALLOWED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}


class TwiggyToolExecutor:
    def __init__(self, mcp_client: TwiggyMCPClient):
        self.mcp_client = mcp_client
        self.consumed_confirmation_ids: set[str] = set()

    async def execute(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        *,
        approved_confirmation_id: str | None = None,
        approved_high_value: bool = False,
    ) -> dict[str, Any]:

        if tool_name not in ALLOWED_TOOLS:
            return {
                "success": False,
                "error": f"Tool is not allowed: {tool_name}",
            }

        call_arguments = arguments.copy()

        if tool_name == "place_order":
            requested_id = call_arguments.get("confirmation_id")

            if not requested_id:
                return {
                    "success": False,
                    "error": "A confirmation ID is required.",
                }

            if requested_id != approved_confirmation_id:
                return {
                    "success": False,
                    "approval_required": True,
                    "error": (
                        "Order placement is blocked. "
                        "The application has not approved this exact preview."
                    ),
                }

            if requested_id in self.consumed_confirmation_ids:
                return {
                    "success": False,
                    "approval_required": True,
                    "error": (
                        "This application approval has already been used. "
                        "Please create and approve a fresh order preview."
                    ),
                }

            # Never trust Gemini's high_value_confirmed argument.
            call_arguments["high_value_confirmed"] = approved_high_value

        try:
            result = await self.mcp_client.call_tool(
                tool_name,
                call_arguments,
            )

            # Consume the application-level approval only after
            # MCP confirms successful execution.
            if (
                tool_name == "place_order"
                and result.get("success") is True
            ):
                self.consumed_confirmation_ids.add(
                    call_arguments["confirmation_id"]
                )

            return result

        except Exception as exc:
            return {
                "success": False,
                "error": str(exc),
            }
