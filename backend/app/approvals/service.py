import hashlib
import json
from datetime import UTC, datetime, timedelta
from time import perf_counter
from typing import Any

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.approvals.models import Approval
from app.audit.logger import write_audit
from app.config import settings
from app.security.command_policy import CommandPolicy
from app.security.application_policy import build_application_launch_spec
from app.security.browser_policy import build_browser_action_spec
from app.security.permissions import RiskLevel
from app.security.sanitizer import mask_secrets
from app.tools.registry import ToolRegistry, registry
from app.utils.errors import ApprovalError, NotFoundError, PolicyViolation
from app.utils.time import utcnow


def canonical_params(
    tool_name: str, params: dict[str, Any], execution_spec: dict[str, Any] | None = None
) -> str:
    return json.dumps(
        {"tool_name": tool_name, "params": params, "execution_spec": execution_spec or {}},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def action_hash(
    tool_name: str, params: dict[str, Any], execution_spec: dict[str, Any] | None = None
) -> str:
    return hashlib.sha256(
        canonical_params(tool_name, params, execution_spec).encode("utf-8")
    ).hexdigest()


def execution_spec(tool_name: str, params: dict[str, Any]) -> dict[str, Any]:
    if tool_name == "apps.launch":
        spec = build_application_launch_spec(params["app_id"])
        return {"argv": list(spec.argv), "cwd": str(spec.cwd)}
    browser_actions = {
        "browser.google_search": "google_search",
        "browser.youtube_search": "youtube_search",
        "browser.youtube_open_first": "youtube_open_first",
        "browser.ask_chatgpt": "ask_chatgpt",
    }
    if tool_name == "browser.open_url":
        spec = build_browser_action_spec("open_url", url=params["url"])
        return {"destination": spec.destination}
    if tool_name in browser_actions:
        spec = build_browser_action_spec(browser_actions[tool_name], text=params["text"])
        return {
            "destination": spec.destination,
            "transmitted_text": spec.transmitted_text,
        }
    if tool_name != "terminal.run_template":
        return {}
    command_params: dict[str, Any] = {"project_path": params["project_path"]}
    if params.get("script_name"):
        command_params["script_name"] = params["script_name"]
    spec = CommandPolicy().build(
        params["action"], command_params, settings.command_timeout_seconds
    )
    return {"argv": list(spec.argv), "cwd": str(spec.cwd)}


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


class ApprovalService:
    def __init__(self, tool_registry: ToolRegistry = registry) -> None:
        self.registry = tool_registry

    def create(
        self,
        db: Session,
        *,
        tool_name: str,
        params: dict[str, Any],
        summary: str,
        requested_by: str,
        ip_address: str | None = None,
    ) -> Approval:
        definition = self.registry.get(tool_name)
        if not definition.requires_approval:
            raise PolicyViolation("This tool does not use the approval queue")
        validated = self.registry.validate_params(tool_name, params)
        bound_spec = execution_spec(tool_name, validated)
        approval = Approval(
            action_type=tool_name,
            risk_level=RiskLevel.APPROVAL_REQUIRED,
            human_readable_summary=summary,
            tool_name=tool_name,
            params_json=json.dumps(validated, ensure_ascii=False, sort_keys=True),
            execution_spec_json=json.dumps(bound_spec, ensure_ascii=False, sort_keys=True),
            params_hash=action_hash(tool_name, validated, bound_spec),
            status="pending",
            expires_at=utcnow() + timedelta(minutes=settings.approval_expire_minutes),
            requested_by=requested_by,
        )
        db.add(approval)
        db.commit()
        db.refresh(approval)
        audit = write_audit(
            db,
            action_type="approval.created",
            summary=summary,
            status="pending",
            risk_level=RiskLevel.APPROVAL_REQUIRED,
            user_id=requested_by,
            ip_address=ip_address,
            tool_name=tool_name,
            params=validated,
            approval_id=approval.id,
        )
        approval.audit_id = audit.id
        db.commit()
        return approval

    def approve_and_execute(
        self,
        db: Session,
        approval_id: str,
        approved_by: str,
        *,
        expected_params: dict[str, Any] | None = None,
        ip_address: str | None = None,
    ) -> tuple[Approval, Any]:
        approval = db.get(Approval, approval_id)
        if approval is None:
            raise NotFoundError("Approval not found")
        if approval.status != "pending":
            raise ApprovalError("Approval is not pending and cannot be reused")
        if _aware(approval.expires_at) <= utcnow():
            approval.status = "expired"
            db.commit()
            raise ApprovalError("Approval has expired")
        params = json.loads(approval.params_json)
        stored_spec = json.loads(approval.execution_spec_json or "{}")
        current_spec = execution_spec(approval.tool_name, params)
        if current_spec != stored_spec or action_hash(
            approval.tool_name, params, stored_spec
        ) != approval.params_hash:
            approval.status = "rejected"
            db.commit()
            raise ApprovalError("Approval parameters failed integrity validation")
        if expected_params is not None:
            validated_expected = self.registry.validate_params(approval.tool_name, expected_params)
            expected_spec = execution_spec(approval.tool_name, validated_expected)
            if action_hash(
                approval.tool_name, validated_expected, expected_spec
            ) != approval.params_hash:
                raise ApprovalError("Requested parameters differ from the approved action")

        claim = db.execute(
            update(Approval)
            .where(Approval.id == approval.id, Approval.status == "pending")
            .values(status="approved", approved_by=approved_by)
        )
        if claim.rowcount != 1:
            db.rollback()
            raise ApprovalError("Approval was already claimed by another request")
        db.commit()
        db.refresh(approval)
        started = perf_counter()
        try:
            result = self.registry.execute(approval.tool_name, params, has_approval=True)
        except Exception as exc:
            approval.status = "failed"
            db.commit()
            write_audit(
                db,
                action_type="approval.execution",
                summary=approval.human_readable_summary,
                status="failed",
                risk_level=RiskLevel.APPROVAL_REQUIRED,
                user_id=approved_by,
                ip_address=ip_address,
                tool_name=approval.tool_name,
                params=params,
                error_message=str(exc),
                approval_id=approval.id,
                duration_ms=int((perf_counter() - started) * 1000),
            )
            raise
        approval.status = "executed"
        approval.executed_at = utcnow()
        db.commit()
        write_audit(
            db,
            action_type="approval.execution",
            summary=approval.human_readable_summary,
            status="success",
            risk_level=RiskLevel.APPROVAL_REQUIRED,
            user_id=approved_by,
            ip_address=ip_address,
            tool_name=approval.tool_name,
            params=params,
            result_summary=json.dumps(mask_secrets(result), ensure_ascii=False, default=str)[:2000],
            approval_id=approval.id,
            duration_ms=int((perf_counter() - started) * 1000),
        )
        db.refresh(approval)
        return approval, result

    def reject(self, db: Session, approval_id: str, user_id: str, ip_address: str | None = None) -> Approval:
        approval = db.get(Approval, approval_id)
        if approval is None:
            raise NotFoundError("Approval not found")
        if approval.status != "pending":
            raise ApprovalError("Only pending approvals can be rejected")
        approval.status = "rejected"
        approval.approved_by = user_id
        db.commit()
        write_audit(
            db,
            action_type="approval.rejected",
            summary=approval.human_readable_summary,
            status="rejected",
            risk_level=RiskLevel.APPROVAL_REQUIRED,
            user_id=user_id,
            ip_address=ip_address,
            tool_name=approval.tool_name,
            approval_id=approval.id,
        )
        db.refresh(approval)
        return approval


approval_service = ApprovalService()
