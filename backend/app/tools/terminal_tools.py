import subprocess
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.config import settings
from app.security.command_policy import CommandPolicy
from app.security.permissions import RiskLevel
from app.security.sanitizer import mask_text
from app.tools.base import ToolDefinition
from app.tools.registry import ToolRegistry
from app.utils.errors import PolicyViolation


class TerminalTemplateParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: str = Field(min_length=1, max_length=80)
    project_path: str = Field(min_length=1, max_length=2048)
    script_name: str | None = Field(default=None, max_length=255)


def run_template(action: str, project_path: str, script_name: str | None = None) -> dict[str, Any]:
    if not settings.enable_terminal_actions:
        raise PolicyViolation("Terminal actions are disabled by configuration")
    raw_params: dict[str, Any] = {"project_path": project_path}
    if script_name is not None:
        raw_params["script_name"] = script_name
    spec = CommandPolicy().build(action, raw_params, settings.command_timeout_seconds)
    try:
        completed = subprocess.run(
            list(spec.argv),
            cwd=str(spec.cwd),
            shell=False,
            capture_output=True,
            text=True,
            timeout=spec.timeout_seconds,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise PolicyViolation("Approved command exceeded its timeout") from exc
    stdout = mask_text(completed.stdout[: settings.max_command_output_bytes])
    stderr = mask_text(completed.stderr[: settings.max_command_output_bytes])
    return {
        "action": spec.action,
        "argv": list(spec.argv),
        "cwd": str(spec.cwd),
        "return_code": completed.returncode,
        "stdout": stdout,
        "stderr": stderr,
        "output_truncated": (
            len(completed.stdout) > settings.max_command_output_bytes
            or len(completed.stderr) > settings.max_command_output_bytes
        ),
    }


def register(registry: ToolRegistry) -> None:
    registry.register(ToolDefinition("terminal.run_template", "Run an exact allowlisted argv template", RiskLevel.APPROVAL_REQUIRED, True, TerminalTemplateParams, run_template))

