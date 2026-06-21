from datetime import timedelta
from pathlib import Path

import pytest
from pydantic import BaseModel
from sqlalchemy import select

from app.approvals.service import ApprovalService
from app.audit.models import AuditLog
from app.database import SessionLocal
from app.security.permissions import RiskLevel
from app.tools.base import ToolDefinition
from app.tools.registry import ToolRegistry
from app.utils.errors import ApprovalError
from app.utils.time import utcnow


class Params(BaseModel):
    value: int


def service() -> ApprovalService:
    registry = ToolRegistry()
    registry.register(ToolDefinition("test.change", "test", RiskLevel.APPROVAL_REQUIRED, True, Params, lambda value: {"value": value}))
    return ApprovalService(registry)


def test_approval_params_change_invalidates_execution() -> None:
    with SessionLocal() as db:
        approval = service().create(db, tool_name="test.change", params={"value": 1}, summary="Change value", requested_by="user-1")
        with pytest.raises(ApprovalError, match="differ"):
            service().approve_and_execute(db, approval.id, "user-1", expected_params={"value": 2})


def test_expired_approval_cannot_execute() -> None:
    approval_service = service()
    with SessionLocal() as db:
        approval = approval_service.create(db, tool_name="test.change", params={"value": 1}, summary="Change value", requested_by="user-1")
        approval.expires_at = utcnow() - timedelta(seconds=1)
        db.commit()
        with pytest.raises(ApprovalError, match="expired"):
            approval_service.approve_and_execute(db, approval.id, "user-1")


def test_approval_is_one_time_and_audited() -> None:
    approval_service = service()
    with SessionLocal() as db:
        approval = approval_service.create(db, tool_name="test.change", params={"value": 7}, summary="Change value", requested_by="user-1")
        updated, result = approval_service.approve_and_execute(db, approval.id, "user-1")
        assert updated.status == "executed" and result == {"value": 7}
        assert len(db.scalars(select(AuditLog)).all()) >= 2
        with pytest.raises(ApprovalError, match="cannot be reused"):
            approval_service.approve_and_execute(db, approval.id, "user-1")


def test_jwt_is_required_for_protected_endpoint(raw_client) -> None:
    assert raw_client.get("/system/status").status_code == 401


def test_terminal_request_only_creates_approval(client) -> None:
    response = client.post("/terminal/request", json={"action": "python_version", "project_path": str(Path(__file__).parents[1])})
    assert response.status_code == 200
    assert response.json()["type"] == "approval_required"


def test_approved_terminal_template_executes_exactly_once(client) -> None:
    request = client.post(
        "/terminal/request",
        json={"action": "python_version", "project_path": str(Path(__file__).parents[1])},
    )
    approval_id = request.json()["approval"]["id"]
    execution = client.post(f"/approvals/{approval_id}/approve")
    assert execution.status_code == 200
    assert execution.json()["approval"]["status"] == "executed"
    assert execution.json()["result"]["return_code"] == 0
    assert execution.json()["result"]["argv"][-1] == "--version"
    assert client.post(f"/approvals/{approval_id}/approve").status_code == 409


def test_cors_only_allows_configured_localhost(raw_client) -> None:
    allowed = raw_client.options("/system/status", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    loopback = raw_client.options("/system/status", headers={"Origin": "http://127.0.0.1:5173", "Access-Control-Request-Method": "GET"})
    assert loopback.headers.get("access-control-allow-origin") == "http://127.0.0.1:5173"
    denied = raw_client.options("/system/status", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in denied.headers


def test_rate_limiter_blocks_after_limit() -> None:
    from app.security.rate_limit import SlidingWindowLimiter
    limiter = SlidingWindowLimiter(limit=2, window_seconds=60)
    assert limiter.check("client") is True
    assert limiter.check("client") is True
    assert limiter.check("client") is False
