from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = Field(default=None, max_length=100)
    approved_confirmation_id: str | None = None
    approved_high_value: bool = False


class ToolTraceItem(BaseModel):
    tool: str
    arguments: dict = Field(default_factory=dict)
    success: bool
    error: str | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    assistant_message: str
    pending_confirmation_id: str | None = None
    requires_additional_confirmation: bool = False
    tool_trace: list[ToolTraceItem] = Field(default_factory=list)

    # Evaluation metrics
    latency_ms: float = 0.0
    prompt_tokens: int = 0
    response_tokens: int = 0
    total_tokens: int = 0

class DeclineApprovalRequest(BaseModel):
    conversation_id: str = Field(min_length=1, max_length=100)
    confirmation_id: str = Field(min_length=1)