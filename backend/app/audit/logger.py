import json
from typing import Any

from sqlalchemy.orm import Session

from app.audit.models import AuditLog
from app.security.permissions import RiskLevel
from app.security.sanitizer import mask_secrets, mask_text


def write_audit(
    db: Session,
    *,
    action_type: str,
    summary: str,
    status: str,
    risk_level: RiskLevel | str,
    user_id: str | None = None,
    session_id: str | None = None,
    ip_address: str | None = None,
    tool_name: str | None = None,
    params: dict[str, Any] | None = None,
    result_summary: str | None = None,
    error_message: str | None = None,
    approval_id: str | None = None,
    duration_ms: int | None = None,
) -> AuditLog:
    entry = AuditLog(
        user_id=user_id,
        session_id=session_id,
        ip_address=ip_address,
        action_type=action_type,
        tool_name=tool_name,
        risk_level=str(risk_level),
        status=status,
        summary=mask_text(summary),
        params_masked=json.dumps(mask_secrets(params or {}), ensure_ascii=False, default=str),
        result_summary=mask_text(result_summary) if result_summary else None,
        error_message=mask_text(error_message) if error_message else None,
        approval_id=approval_id,
        duration_ms=duration_ms,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry

