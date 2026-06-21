from typing import Any

from pydantic import ValidationError

from app.security.permissions import RiskLevel, enforce_risk
from app.tools.base import ToolDefinition
from app.utils.errors import PolicyViolation


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, definition: ToolDefinition) -> None:
        if definition.name in self._tools:
            raise ValueError(f"Duplicate tool: {definition.name}")
        if definition.requires_approval != (definition.risk_level == RiskLevel.APPROVAL_REQUIRED):
            raise ValueError("Tool approval metadata does not match risk level")
        self._tools[definition.name] = definition

    def get(self, name: str) -> ToolDefinition:
        try:
            return self._tools[name]
        except KeyError as exc:
            raise PolicyViolation("Unknown tool") from exc

    def validate_params(self, name: str, params: dict[str, Any]) -> dict[str, Any]:
        try:
            return self.get(name).params_model.model_validate(params).model_dump(mode="json")
        except ValidationError as exc:
            raise PolicyViolation("Invalid tool parameters") from exc

    def execute(self, name: str, params: dict[str, Any], *, has_approval: bool = False) -> Any:
        definition = self.get(name)
        enforce_risk(definition.risk_level, has_approval=has_approval)
        validated = definition.params_model.model_validate(params)
        return definition.handler(**validated.model_dump())

    def public_metadata(self) -> list[dict[str, Any]]:
        return [
            {
                "name": item.name,
                "description": item.description,
                "risk_level": item.risk_level,
                "requires_approval": item.requires_approval,
                "params_schema": item.params_model.model_json_schema(),
            }
            for item in self._tools.values()
        ]


registry = ToolRegistry()

