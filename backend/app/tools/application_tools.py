import os
import subprocess
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.security.application_policy import build_application_launch_spec
from app.security.permissions import RiskLevel
from app.tools.base import ToolDefinition
from app.tools.registry import ToolRegistry


class LaunchApplicationParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    app_id: str = Field(min_length=1, max_length=80)


def launch_application(app_id: str) -> dict[str, Any]:
    spec = build_application_launch_spec(app_id)
    creationflags = 0
    if os.name == "nt":
        creationflags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    process = subprocess.Popen(
        list(spec.argv),
        cwd=str(spec.cwd),
        shell=False,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
        creationflags=creationflags,
    )
    return {
        "app_id": spec.app_id,
        "display_name": spec.display_name,
        "pid": process.pid,
        "started": True,
    }


def register(registry: ToolRegistry) -> None:
    registry.register(
        ToolDefinition(
            "apps.launch",
            "Launch an application from the explicit application allowlist",
            RiskLevel.APPROVAL_REQUIRED,
            True,
            LaunchApplicationParams,
            launch_application,
        )
    )

