import json
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.approvals.models import Approval
from app.approvals.service import approval_service
from app.auth.dependencies import CurrentUser
from app.database import get_db
from app.security.rate_limit import client_key
from app.security.sanitizer import mask_secrets


router = APIRouter(prefix="/approvals", tags=["approvals"])


def _serialize(item: Approval) -> dict[str, object]:
    params = json.loads(item.params_json)
    display_params = dict(params)
    display_params.update(json.loads(item.execution_spec_json or "{}"))
    return {
        "id": item.id,
        "action_type": item.action_type,
        "risk_level": item.risk_level,
        "summary": item.human_readable_summary,
        "tool_name": item.tool_name,
        "params": mask_secrets(display_params),
        "status": item.status,
        "created_at": item.created_at,
        "expires_at": item.expires_at,
        "executed_at": item.executed_at,
        "reversible": item.tool_name in {"files.move", "files.recycle"},
    }


@router.get("")
def list_approvals(
    _: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    status: str | None = Query(default=None),
) -> list[dict[str, object]]:
    statement = select(Approval)
    if status:
        statement = statement.where(Approval.status == status)
    approvals = db.scalars(statement.order_by(Approval.created_at.desc()).limit(500)).all()
    return [_serialize(item) for item in approvals]


@router.post("/{approval_id}/approve")
def approve(approval_id: str, request: Request, user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> dict[str, object]:
    approval, result = approval_service.approve_and_execute(db, approval_id, user.id, ip_address=client_key(request))
    return {"approval": _serialize(approval), "result": mask_secrets(result)}


@router.post("/{approval_id}/reject")
def reject(approval_id: str, request: Request, user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> dict[str, object]:
    approval = approval_service.reject(db, approval_id, user.id, client_key(request))
    return _serialize(approval)
