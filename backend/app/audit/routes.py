from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit.models import AuditLog
from app.auth.dependencies import CurrentUser
from app.database import get_db


router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/logs")
def list_audit_logs(
    _: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    risk_level: str | None = None,
    action_type: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[dict[str, object]]:
    statement = select(AuditLog)
    if risk_level:
        statement = statement.where(AuditLog.risk_level == risk_level)
    if action_type:
        statement = statement.where(AuditLog.action_type == action_type)
    entries = db.scalars(statement.order_by(AuditLog.timestamp.desc()).limit(limit)).all()
    return [
        {
            "id": item.id,
            "timestamp": item.timestamp,
            "user_id": item.user_id,
            "action_type": item.action_type,
            "tool_name": item.tool_name,
            "risk_level": item.risk_level,
            "status": item.status,
            "summary": item.summary,
            "params_masked": item.params_masked,
            "result_summary": item.result_summary,
            "error_message": item.error_message,
            "approval_id": item.approval_id,
            "duration_ms": item.duration_ms,
        }
        for item in entries
    ]

