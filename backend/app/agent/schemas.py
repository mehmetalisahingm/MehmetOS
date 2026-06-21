from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field


class PlannedAction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tool_name: str | None = None
    params: dict[str, Any] = Field(default_factory=dict)
    explanation: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    type: Literal["answer", "approval_required"]
    message: str
    tool_results: list[Any] = Field(default_factory=list)
    approval: dict[str, Any] | None = None


class LLMProvider(Protocol):
    def generate_response(self, messages: list[dict[str, str]], tools_context: list[dict[str, Any]]) -> str: ...

    def plan_action(self, user_message: str, context: dict[str, Any]) -> PlannedAction: ...

