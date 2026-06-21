import json
from time import perf_counter
from typing import Any

from sqlalchemy.orm import Session

from app.approvals.service import approval_service
from app.audit.logger import write_audit
from app.security.sanitizer import mask_secrets
from app.tools.registry import ToolRegistry, registry


class AgentExecutor:
    def __init__(self, tool_registry: ToolRegistry = registry) -> None:
        self.registry = tool_registry

    def request_or_execute(
        self,
        db: Session,
        *,
        tool_name: str,
        params: dict[str, Any],
        user_id: str,
        summary: str,
        ip_address: str | None = None,
    ) -> dict[str, Any]:
        definition = self.registry.get(tool_name)
        validated = self.registry.validate_params(tool_name, params)
        if definition.requires_approval:
            approval = approval_service.create(
                db,
                tool_name=tool_name,
                params=validated,
                summary=summary,
                requested_by=user_id,
                ip_address=ip_address,
            )
            return {
                "type": "approval_required",
                "message": "Bu işlem açık kullanıcı onayı gerektiriyor.",
                "approval": {
                    "id": approval.id,
                    "summary": approval.human_readable_summary,
                    "risk_level": approval.risk_level,
                    "expires_at": approval.expires_at,
                    "tool_name": approval.tool_name,
                    "params": mask_secrets({
                        **json.loads(approval.params_json),
                        **json.loads(approval.execution_spec_json or "{}"),
                    }),
                    "status": approval.status,
                    "reversible": approval.tool_name in {"files.move", "files.recycle"},
                },
            }

        started = perf_counter()
        try:
            result = self.registry.execute(tool_name, validated)
        except Exception as exc:
            write_audit(
                db,
                action_type="tool.execution",
                summary=summary,
                status="failed",
                risk_level=definition.risk_level,
                user_id=user_id,
                ip_address=ip_address,
                tool_name=tool_name,
                params=validated,
                error_message=str(exc),
                duration_ms=int((perf_counter() - started) * 1000),
            )
            raise
        write_audit(
            db,
            action_type="tool.execution",
            summary=summary,
            status="success",
            risk_level=definition.risk_level,
            user_id=user_id,
            ip_address=ip_address,
            tool_name=tool_name,
            params=validated,
            result_summary=json.dumps(mask_secrets(result), ensure_ascii=False, default=str)[:2000],
            duration_ms=int((perf_counter() - started) * 1000),
        )
        return {"type": "answer", "message": summary, "tool_results": [result]}


executor = AgentExecutor()
