import os
import time
from datetime import timedelta

import psutil
from pydantic import BaseModel, Field

from app.security.permissions import RiskLevel
from app.tools.base import ToolDefinition
from app.tools.registry import ToolRegistry
from app.utils.errors import PolicyViolation


PROTECTED_PROCESSES = {
    "system",
    "registry",
    "smss.exe",
    "csrss.exe",
    "wininit.exe",
    "services.exe",
    "lsass.exe",
    "svchost.exe",
    "winlogon.exe",
    "dwm.exe",
}


class EmptyParams(BaseModel):
    pass


class ProcessListParams(BaseModel):
    limit: int = Field(default=200, ge=1, le=1000)


class KillProcessParams(BaseModel):
    pid: int = Field(gt=4)
    expected_name: str = Field(min_length=1, max_length=260)
    expected_create_time: float = Field(gt=0)


def get_status() -> dict[str, object]:
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(str(os.environ.get("SystemDrive", "C:")) + "\\")
    uptime_seconds = max(0, int(time.time() - psutil.boot_time()))
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.1),
        "memory": {
            "percent": memory.percent,
            "used_bytes": memory.used,
            "total_bytes": memory.total,
        },
        "disk": {
            "percent": disk.percent,
            "used_bytes": disk.used,
            "total_bytes": disk.total,
        },
        "uptime_seconds": uptime_seconds,
        "uptime_human": str(timedelta(seconds=uptime_seconds)).split(".")[0],
        "process_count": len(psutil.pids()),
    }


def list_processes(limit: int = 200) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for process in psutil.process_iter(["pid", "name", "username", "memory_percent"]):
        try:
            rows.append(
                {
                    "pid": process.info["pid"],
                    "name": process.info["name"] or "unknown",
                    "username": process.info["username"],
                    "cpu_percent": process.cpu_percent(interval=None),
                    "memory_percent": round(float(process.info["memory_percent"] or 0), 2),
                    "protected": (process.info["name"] or "").lower() in PROTECTED_PROCESSES,
                    "create_time": process.create_time(),
                }
            )
        except (psutil.AccessDenied, psutil.NoSuchProcess):
            continue
    return sorted(rows, key=lambda row: float(row["memory_percent"]), reverse=True)[:limit]


def get_kill_target(pid: int) -> dict[str, object]:
    if pid in {0, 4, os.getpid()}:
        raise PolicyViolation("System and MehmetOS processes cannot be terminated")
    try:
        process = psutil.Process(pid)
        name = process.name().lower()
        username = (process.username() or "").lower()
        create_time = process.create_time()
    except (psutil.NoSuchProcess, psutil.AccessDenied) as exc:
        raise PolicyViolation("Process cannot be inspected safely") from exc
    if name in PROTECTED_PROCESSES or username.endswith("\\system"):
        raise PolicyViolation("Protected system processes cannot be terminated")
    return {"pid": pid, "name": name, "create_time": create_time}


def kill_process(
    pid: int,
    expected_name: str | None = None,
    expected_create_time: float | None = None,
) -> dict[str, object]:
    target = get_kill_target(pid)
    if expected_name is not None and target["name"] != expected_name.lower():
        raise PolicyViolation("Process identity changed after approval")
    if expected_create_time is not None and abs(float(target["create_time"]) - expected_create_time) > 0.001:
        raise PolicyViolation("Process instance changed after approval")
    process = psutil.Process(pid)
    process.terminate()
    try:
        process.wait(timeout=5)
    except psutil.TimeoutExpired as exc:
        raise PolicyViolation("Process did not stop gracefully; forced termination is forbidden") from exc
    return {"pid": pid, "name": target["name"], "terminated": True}


def register(registry: ToolRegistry) -> None:
    registry.register(ToolDefinition("system.get_status", "Read CPU, memory, disk and uptime", RiskLevel.READ_ONLY, False, EmptyParams, get_status))
    registry.register(ToolDefinition("system.list_processes", "List running processes", RiskLevel.READ_ONLY, False, ProcessListParams, list_processes))
    registry.register(ToolDefinition("system.kill_process", "Gracefully stop a non-system process", RiskLevel.APPROVAL_REQUIRED, True, KillProcessParams, kill_process))
