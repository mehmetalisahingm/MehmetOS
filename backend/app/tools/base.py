from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel

from app.security.permissions import RiskLevel


ToolHandler = Callable[..., Any]


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    risk_level: RiskLevel
    requires_approval: bool
    params_model: type[BaseModel]
    handler: ToolHandler
    audit_enabled: bool = True

