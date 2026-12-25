
import asyncio
import json
import time

from google.genai import types

from app.agent.llm import client, MODEL_NAME
from app.agent.prompts import SYSTEM_INSTRUCTION
from app.agent.tool_declarations import TWIGGY_TOOLS
from app.agent.tool_executor import TwiggyToolExecutor


MAX_TOOL_ROUNDS = 8


def get_gemini_error_message(exc: Exception) -> str:
    """Convert Gemini API failures into understandable application errors."""

    error_message = str(exc)
    error_lower = error_message.lower()

    if (
        "503" in error_message
        or "unavailable" in error_lower
        or "overloaded" in error_lower
    ):
        return (
            "The AI service is temporarily unavailable. "
            "Please try again in a little while."
        )

    if (
        "429" in error_message
        or "resource_exhausted" in error_lower
    ):
        return (
            "The AI service free-tier request limit may have been "
            "reached. Please wait before trying again."
        )

    return (
        "The AI service could not complete your request. "
        "Please try again later."
    )


def format_amount(value) -> str:
    """Format an amount returned by the commerce API."""
    try:
        return f"{float(value):,.2f}"
    except (TypeError, ValueError):
        return str(value)


def format_order_preview(
    preview: dict,
    delivery_address: str | None = None,
) -> str:
    """Build the financial and delivery summary from the MCP preview."""

    lines = [
        "Your order preview is ready.",
        "",
        f"Restaurant: {preview.get('restaurant_name', 'Not provided')}",
    ]

    if delivery_address:
        lines.append(f"Delivery Address: {delivery_address}")

    lines.extend(["", "Items:"])

    for item in preview.get("items", []):
        name = item.get("dish_name", "Unknown dish")
        quantity = item.get("quantity", 0)
        unit_price = format_amount(item.get("unit_price", "Not provided"))
        line_total = format_amount(item.get("line_total", "Not provided"))

        lines.append(
            f"- {name} x {quantity} - INR {unit_price} each "
            f"(INR {line_total} total)"
        )

    lines.extend([
        "",
        f"Subtotal: INR {format_amount(preview.get('subtotal', 'Not provided'))}",
        f"Delivery Fee: INR {format_amount(preview.get('delivery_fee', 'Not provided'))}",
        f"Final Total: INR {format_amount(preview.get('total_amount', 'Not provided'))}",
        "",
        "Delivery Estimate:",
        f"- Preparation time: {preview.get('prep_minutes', 'Not available')} minutes",
    ])

    distance_km = preview.get("distance_km")
    travel_minutes = preview.get("travel_minutes")
    eta_minutes = preview.get("eta_minutes")

    if distance_km is not None:
        lines.append(f"- Estimated distance: {distance_km} km")

    if travel_minutes is not None:
        lines.append(
            f"- Estimated travel time: {travel_minutes} minutes"
        )

    if eta_minutes is not None:
        lines.append(
            f"- Estimated total delivery time: {eta_minutes} minutes"
        )

        if preview.get("eta_method") == "distance_based_estimate":
            lines.append(
                "- This is a distance-based estimate, not a live traffic prediction."
            )
    else:
        lines.append(
            "- Total delivery ETA is unavailable because delivery coordinates "
            "are missing."
        )

    if preview.get("requires_additional_confirmation"):
        lines.extend([
            "",
            "This order exceeds INR 2,000 and requires additional confirmation.",
        ])

    lines.extend([
        "",
        "Would you like to confirm this order?",
        "I will wait for your explicit confirmation before placing it.",
    ])

    return "\n".join(lines)


class TwiggyAgent:
    def __init__(
        self,
        executor: TwiggyToolExecutor,
        user_city: str,
    ):
        self.client = client
        self.executor = executor
        self.user_city = user_city.strip()
        self.history: list[types.Content] = []

        self.last_turn_tool_trace: list[dict] = []
        self.last_turn_preview: dict | None = None
        self.last_turn_pending_confirmation_id: str | None = None
        self.last_turn_requires_additional_confirmation = False

        # Evaluation metrics.
        self.last_turn_prompt_tokens = 0
        self.last_turn_response_tokens = 0
        self.last_turn_total_tokens = 0
        self.last_turn_latency_ms = 0.0

    async def chat(
        self,
        message: str,
        *,
        approved_confirmation_id: str | None = None,
        approved_high_value: bool = False,
    ) -> str:

        turn_start = time.perf_counter()

        # Reset per-turn information.
        self.last_turn_tool_trace = []
        self.last_turn_preview = None
        self.last_turn_pending_confirmation_id = None
        self.last_turn_requires_additional_confirmation = False

        self.last_turn_prompt_tokens = 0
        self.last_turn_response_tokens = 0
        self.last_turn_total_tokens = 0
        self.last_turn_latency_ms = 0.0

        self.history.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=message)],
            )
        )

        pending_approval_id = approved_confirmation_id
        pending_high_value_approval = approved_high_value

        current_chat_preview = None
        current_preview_address = None
        order_placement_attempted = False

        # Prevent Gemini from repeatedly making an identical failed call.
        failed_call_signatures: set[str] = set()

        authenticated_instruction = (
            f"\n\nAUTHENTICATED USER CONTEXT:\n"
            f"- Registered city: {self.user_city}\n"
            f"- This city comes from the authenticated backend user profile.\n"
            f"- For search_restaurants, always pass this exact registered city.\n"
            f"- Never guess, substitute, or use a city from restaurant data.\n"
            f"- If the user requests another city, explain that searches are "
            f"restricted to {self.user_city}. Do not call the search tool "
            f"for another city.\n"
        )

        system_instruction = SYSTEM_INSTRUCTION + authenticated_instruction

        def finish_turn():
            """Record final latency and total token usage."""
            self.last_turn_latency_ms = (
                time.perf_counter() - turn_start
            ) * 1000

            self.last_turn_total_tokens = (
                self.last_turn_prompt_tokens
                + self.last_turn_response_tokens
            )

        for _ in range(MAX_TOOL_ROUNDS):

            config = types.GenerateContentConfig(
                system_instruction=system_instruction,
                tools=TWIGGY_TOOLS,
                temperature=0.2,
                max_output_tokens=2048,
            )

            # Handle Gemini API failures in the actual agent execution path.
            try:
                response = await asyncio.to_thread(
                    self.client.models.generate_content,
                    model=MODEL_NAME,
                    contents=self.history,
                    config=config,
                )

            except Exception as exc:
                finish_turn()
                raise RuntimeError(
                    get_gemini_error_message(exc)
                ) from exc

            # Collect actual Gemini usage metadata.
            usage = getattr(response, "usage_metadata", None)

            if usage:
                self.last_turn_prompt_tokens += (
                    getattr(usage, "prompt_token_count", 0) or 0
                )

                self.last_turn_response_tokens += (
                    getattr(usage, "candidates_token_count", 0) or 0
                )

            if not response.candidates:
                finish_turn()
                raise RuntimeError("Gemini returned no candidates.")

            candidate = response.candidates[0]
            model_content = candidate.content

            if model_content is None:
                finish_turn()
                raise RuntimeError("Gemini returned an empty candidate.")

            self.history.append(model_content)

            function_calls = [
                part.function_call
                for part in model_content.parts
                if part.function_call is not None
            ]

            if not function_calls:

                if (
                    current_chat_preview is not None
                    and not order_placement_attempted
                ):
                    finish_turn()

                    return format_order_preview(
                        current_chat_preview,
                        current_preview_address,
                    )

                finish_turn()

                return response.text or "I couldn't generate a response."

            function_responses = []

            for function_call in function_calls:

                tool_name = function_call.name
                arguments = dict(function_call.args or {})

                # The authenticated profile is the source of truth for city.
                if tool_name == "search_restaurants":

                    requested_city = arguments.get("city")

                    if not requested_city:
                        arguments["city"] = self.user_city

                    elif requested_city.strip().lower() != self.user_city.lower():

                        result = {
                            "success": False,
                            "error": (
                                f"CITY_RESTRICTION: Restaurant searches are "
                                f"limited to the authenticated user's registered "
                                f"city ({self.user_city}). Do not retry this "
                                f"request with another city. Explain the "
                                f"restriction to the user."
                            ),
                        }

                        trace_item = {
                            "tool": tool_name,
                            "arguments": arguments,
                            "success": False,
                            "error": result["error"],
                        }

                        self.last_turn_tool_trace.append(trace_item)

                        signature = json.dumps(
                            {
                                "tool": tool_name,
                                "arguments": arguments,
                            },
                            sort_keys=True,
                            default=str,
                        )

                        failed_call_signatures.add(signature)

                        function_responses.append(
                            types.Part.from_function_response(
                                name=tool_name,
                                response=result,
                            )
                        )

                        continue

                if tool_name == "preview_order":
                    current_preview_address = arguments.get(
                        "delivery_address"
                    )

                if tool_name == "place_order":

                    order_placement_attempted = True

                    requested_id = arguments.get("confirmation_id")

                    matching_approval = (
                        pending_approval_id is not None
                        and requested_id == pending_approval_id
                    )

                    executor_approval_id = (
                        pending_approval_id
                        if matching_approval
                        else None
                    )

                    executor_high_value = (
                        pending_high_value_approval
                        if matching_approval
                        else False
                    )

                    if matching_approval:
                        pending_approval_id = None
                        pending_high_value_approval = False

                else:
                    executor_approval_id = None
                    executor_high_value = False

                signature = json.dumps(
                    {
                        "tool": tool_name,
                        "arguments": arguments,
                    },
                    sort_keys=True,
                    default=str,
                )

                if signature in failed_call_signatures:

                    result = {
                        "success": False,
                        "error": (
                            "This exact tool call has already failed during "
                            "the current turn. Do not repeat it. Explain the "
                            "problem or ask the user for the missing information."
                        ),
                    }

                else:

                    result = await self.executor.execute(
                        tool_name,
                        arguments,
                        approved_confirmation_id=executor_approval_id,
                        approved_high_value=executor_high_value,
                    )

                    if result.get("success") is not True:
                        failed_call_signatures.add(signature)

                success = result.get("success") is True

                trace_item = {
                    "tool": tool_name,
                    "arguments": arguments,
                    "success": success,
                    "error": result.get("error"),
                }

                self.last_turn_tool_trace.append(trace_item)

                if (
                    tool_name == "preview_order"
                    and success
                    and isinstance(result.get("data"), dict)
                ):

                    current_chat_preview = result["data"]

                    self.last_turn_preview = current_chat_preview

                    self.last_turn_pending_confirmation_id = (
                        current_chat_preview.get("confirmation_id")
                    )

                    self.last_turn_requires_additional_confirmation = (
                        current_chat_preview.get(
                            "requires_additional_confirmation",
                            False,
                        )
                    )

                if tool_name == "place_order" and success:

                    self.last_turn_pending_confirmation_id = None
                    self.last_turn_preview = None

                function_responses.append(
                    types.Part.from_function_response(
                        name=tool_name,
                        response=result,
                    )
                )

            self.history.append(
                types.Content(
                    role="user",
                    parts=function_responses,
                )
            )

        finish_turn()

        raise RuntimeError("Maximum Gemini tool-call rounds exceeded.")

    def reset_conversation(self):

        self.history.clear()

        self.last_turn_tool_trace = []
        self.last_turn_preview = None
        self.last_turn_pending_confirmation_id = None
        self.last_turn_requires_additional_confirmation = False

        self.last_turn_prompt_tokens = 0
        self.last_turn_response_tokens = 0
        self.last_turn_total_tokens = 0
        self.last_turn_latency_ms = 0.0
