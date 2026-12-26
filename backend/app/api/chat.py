import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials

from app.agent.agent import TwiggyAgent
from app.agent.mcp_client import TwiggyMCPClient
from app.agent.tool_executor import TwiggyToolExecutor
from app.api.dependencies import get_current_user, bearer_scheme
from app.models.models import User
from app.config import MCP_SERVER_URL
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    DeclineApprovalRequest,
    ToolTraceItem,
)


router = APIRouter(prefix="/api/chat", tags=["Chat"])

SESSION_TIMEOUT_MINUTES = 30


@dataclass
class ChatSession:
    agent: TwiggyAgent
    mcp_client: TwiggyMCPClient
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    pending_confirmation_id: str | None = None
    requires_additional_confirmation: bool = False
    last_activity: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


# Sessions are isolated by authenticated user and conversation ID.
chat_sessions: dict[tuple[str, str], ChatSession] = {}


async def create_chat_session(
    token: str,
    user_city: str,
) -> ChatSession:
    mcp_client = TwiggyMCPClient(
        token=token,
        base_url=MCP_SERVER_URL,
    )

    try:
        await mcp_client.connect()

        executor = TwiggyToolExecutor(mcp_client)

        agent = TwiggyAgent(
            executor,
            user_city=user_city,
        )

        return ChatSession(
            agent=agent,
            mcp_client=mcp_client,
        )

    except Exception:
        await mcp_client.close()
        raise


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
):
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is required.",
        )

    conversation_id = request.conversation_id or str(uuid4())

    session_key = (
        str(current_user.id),
        conversation_id,
    )

    chat_session = chat_sessions.get(session_key)

    if chat_session is None:

        if request.conversation_id is not None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    "Conversation not found or expired. "
                    "Start a new conversation."
                ),
            )

        try:
            chat_session = await create_chat_session(
                credentials.credentials,
                user_city=current_user.city,
            )

        except Exception:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Could not connect to the Twiggy MCP server.",
            )

        chat_sessions[session_key] = chat_session

    async with chat_session.lock:

        now = datetime.now(timezone.utc)

        if now - chat_session.last_activity > timedelta(
            minutes=SESSION_TIMEOUT_MINUTES
        ):
            await chat_session.mcp_client.close()
            chat_sessions.pop(session_key, None)

            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    "Conversation expired. "
                    "Start a new conversation."
                ),
            )

        # Validate application-level order approval.
        if request.approved_confirmation_id:

            if (
                request.approved_confirmation_id
                != chat_session.pending_confirmation_id
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid or outdated order confirmation.",
                )

            if (
                chat_session.requires_additional_confirmation
                and not request.approved_high_value
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        "Additional confirmation is required "
                        "for this order."
                    ),
                )

            if (
                not chat_session.requires_additional_confirmation
                and request.approved_high_value
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        "Additional high-value approval "
                        "is not required."
                    ),
                )

        elif request.approved_high_value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A valid order confirmation ID is required.",
            )

        # Run the agent.
        try:
            assistant_message = await chat_session.agent.chat(
                request.message,
                approved_confirmation_id=request.approved_confirmation_id,
                approved_high_value=request.approved_high_value,
            )

        except Exception as exc:
            error_message = str(exc).lower()
            failed_trace = chat_session.agent.last_turn_tool_trace

            cart_changed = any(
                item["tool"] == "add_to_cart" and item["success"]
                for item in failed_trace
            )

            order_placed = any(
                item["tool"] == "place_order" and item["success"]
                for item in failed_trace
            )

            if cart_changed or order_placed:
                chat_session.pending_confirmation_id = None
                chat_session.requires_additional_confirmation = False

            if "temporarily unavailable" in error_message:
                assistant_message = (
                    "The AI service is temporarily unavailable. "
                    "Please try again in a little while. "
                    "Check your cart or order status before retrying."
                )

            elif "free-tier request limit" in error_message:
                assistant_message = (
                    "The AI service free-tier request limit may have "
                    "been reached. Please wait before trying again. "
                    "Check your cart or order status before retrying."
                )

            else:
                assistant_message = (
                    "I couldn't complete the response because of a "
                    "temporary technical issue. Please check your "
                    "cart or order status before trying again."
                )

            chat_session.last_activity = datetime.now(timezone.utc)

            return ChatResponse(
                conversation_id=conversation_id,
                assistant_message=assistant_message,
                pending_confirmation_id=chat_session.pending_confirmation_id,
                requires_additional_confirmation=(
                    chat_session.requires_additional_confirmation
                ),
                tool_trace=[
                    ToolTraceItem(**item)
                    for item in failed_trace
                ],
                latency_ms=chat_session.agent.last_turn_latency_ms,
                prompt_tokens=chat_session.agent.last_turn_prompt_tokens,
                response_tokens=chat_session.agent.last_turn_response_tokens,
                total_tokens=chat_session.agent.last_turn_total_tokens,
            )

        trace = chat_session.agent.last_turn_tool_trace

        # Save a newly generated successful preview.
        if chat_session.agent.last_turn_preview is not None:
            chat_session.pending_confirmation_id = (
                chat_session.agent.last_turn_pending_confirmation_id
            )

            chat_session.requires_additional_confirmation = (
                chat_session.agent.last_turn_requires_additional_confirmation
            )

        # Invalidate approval after successful cart changes.
        cart_changed = any(
            item["tool"] == "add_to_cart" and item["success"]
            for item in trace
        )

        if cart_changed:
            chat_session.pending_confirmation_id = None
            chat_session.requires_additional_confirmation = False

        # Clear approval after successful order placement.
        order_placed = any(
            item["tool"] == "place_order" and item["success"]
            for item in trace
        )

        if order_placed:
            chat_session.pending_confirmation_id = None
            chat_session.requires_additional_confirmation = False

        chat_session.last_activity = datetime.now(timezone.utc)

        return ChatResponse(
            conversation_id=conversation_id,
            assistant_message=assistant_message,
            pending_confirmation_id=chat_session.pending_confirmation_id,
            requires_additional_confirmation=(
                chat_session.requires_additional_confirmation
            ),
            tool_trace=[
                ToolTraceItem(**item)
                for item in trace
            ],
            latency_ms=chat_session.agent.last_turn_latency_ms,
            prompt_tokens=chat_session.agent.last_turn_prompt_tokens,
            response_tokens=chat_session.agent.last_turn_response_tokens,
            total_tokens=chat_session.agent.last_turn_total_tokens,
        )

@router.post("/decline", response_model=ChatResponse)
async def decline_order_approval(
    request: DeclineApprovalRequest,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
):
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is required.",
        )

    session_key = (
        str(current_user.id),
        request.conversation_id,
    )

    chat_session = chat_sessions.get(session_key)

    if chat_session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found or expired. Start a new conversation.",
        )

    async with chat_session.lock:
        now = datetime.now(timezone.utc)

        if now - chat_session.last_activity > timedelta(
            minutes=SESSION_TIMEOUT_MINUTES
        ):
            await chat_session.mcp_client.close()
            chat_sessions.pop(session_key, None)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation expired. Start a new conversation.",
            )

        if (
            not chat_session.pending_confirmation_id
            or request.confirmation_id
            != chat_session.pending_confirmation_id
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or outdated order confirmation.",
            )

        chat_session.pending_confirmation_id = None
        chat_session.requires_additional_confirmation = False
        chat_session.last_activity = now

        return ChatResponse(
            conversation_id=request.conversation_id,
            assistant_message=(
                "Order preview declined. Your cart has not been changed, "
                "and no order was placed."
            ),
            pending_confirmation_id=None,
            requires_additional_confirmation=False,
            tool_trace=[],
        )
