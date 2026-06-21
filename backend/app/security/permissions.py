from enum import StrEnum

from app.utils.errors import PolicyViolation


class RiskLevel(StrEnum):
    READ_ONLY = "READ_ONLY"
    LOW_RISK = "LOW_RISK"
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
    FORBIDDEN = "FORBIDDEN"


def enforce_risk(level: RiskLevel, *, has_approval: bool = False) -> None:
    if level == RiskLevel.FORBIDDEN:
        raise PolicyViolation("This action is permanently forbidden")
    if level == RiskLevel.APPROVAL_REQUIRED and not has_approval:
        raise PolicyViolation("This action requires a valid one-time approval")

