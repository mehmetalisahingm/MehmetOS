import pytest
from pydantic import BaseModel

from app.security.permissions import RiskLevel, enforce_risk
from app.tools.base import ToolDefinition
from app.tools.registry import ToolRegistry
from app.utils.errors import PolicyViolation


class Params(BaseModel):
    value: int


def test_approval_tool_cannot_execute_without_approval() -> None:
    registry = ToolRegistry()
    registry.register(ToolDefinition("test.change", "test", RiskLevel.APPROVAL_REQUIRED, True, Params, lambda value: value))
    with pytest.raises(PolicyViolation, match="requires"):
        registry.execute("test.change", {"value": 1})
    assert registry.execute("test.change", {"value": 1}, has_approval=True) == 1


def test_forbidden_action_is_never_allowed() -> None:
    with pytest.raises(PolicyViolation, match="permanently forbidden"):
        enforce_risk(RiskLevel.FORBIDDEN, has_approval=True)

