from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.agent.executor import executor
from app.agent.planner import provider
from app.agent.schemas import ChatRequest, ChatResponse
from app.auth.dependencies import CurrentUser
from app.database import get_db
from app.security.rate_limit import client_key
from app.config import settings
from app.tools.system_tools import get_kill_target, list_processes


router = APIRouter()


class ProjectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_path: str


class TerminalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: str
    project_path: str
    script_name: str | None = None


def run_tool(
    db: Session,
    request: Request,
    user: Any,
    tool_name: str,
    params: dict[str, Any],
    summary: str,
) -> dict[str, Any]:
    return executor.request_or_execute(
        db,
        tool_name=tool_name,
        params=params,
        user_id=user.id,
        summary=summary,
        ip_address=client_key(request),
    )


@router.get("/settings")
def public_settings(_: CurrentUser) -> dict[str, Any]:
    return {
        "security_mode": settings.security_mode,
        "remote_mode": settings.enable_remote_mode,
        "screenshot_enabled": settings.enable_screenshot,
        "terminal_actions_enabled": settings.enable_terminal_actions,
        "allowed_roots": [str(path.resolve(strict=False)) for path in settings.effective_allowed_roots()],
        "max_file_read_bytes": settings.max_file_read_bytes,
        "host": settings.host,
        "llm_provider": "MockLLMProvider",
        "browser_allowed_domains": sorted(settings.effective_browser_allowed_domains()),
    }


@router.get("/system/status")
def system_status(request: Request, user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> dict[str, Any]:
    return run_tool(db, request, user, "system.get_status", {}, "System status read")


@router.get("/system/processes")
def processes(request: Request, user: CurrentUser, db: Annotated[Session, Depends(get_db)], limit: int = Query(default=200, ge=1, le=1000)) -> dict[str, Any]:
    return run_tool(db, request, user, "system.list_processes", {"limit": limit}, "Running processes listed")


@router.post("/system/processes/{pid}/kill-request")
def kill_request(pid: int, request: Request, user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> dict[str, Any]:
    target = get_kill_target(pid)
    return run_tool(db, request, user, "system.kill_process", {
        "pid": target["pid"],
        "expected_name": target["name"],
        "expected_create_time": target["create_time"],
    }, f"Gracefully terminate {target['name']} process PID {pid}")


@router.get("/files/list")
def files_list(path: str, request: Request, user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> dict[str, Any]:
    return run_tool(db, request, user, "files.list", {"path": path, "limit": 500}, f"List directory {path}")


@router.get("/files/search")
def files_search(query: str, request: Request, user: CurrentUser, db: Annotated[Session, Depends(get_db)], root: str | None = None, limit: int = Query(default=200, ge=1, le=1000)) -> dict[str, Any]:
    return run_tool(db, request, user, "files.search", {"query": query, "root": root, "limit": limit}, f"Search allowed roots for {query}")


@router.get("/files/read")
def files_read(path: str, request: Request, user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> dict[str, Any]:
    return run_tool(db, request, user, "files.read_text", {"path": path}, f"Read safe text file {path}")


@router.post("/projects/analyze")
def project_analyze(payload: ProjectRequest, request: Request, user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> dict[str, Any]:
    return run_tool(db, request, user, "project.analyze", payload.model_dump(), f"Analyze project metadata at {payload.project_path}")


@router.post("/projects/run-tests-request")
def project_tests(payload: ProjectRequest, request: Request, user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> dict[str, Any]:
    params = {"action": "run_pytest", "project_path": payload.project_path, "script_name": None}
    return run_tool(db, request, user, "terminal.run_template", params, f"Run pytest in {payload.project_path}; exact command: pytest")


@router.post("/terminal/request")
def terminal_request(payload: TerminalRequest, request: Request, user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> dict[str, Any]:
    return run_tool(db, request, user, "terminal.run_template", payload.model_dump(), f"Run allowlisted template {payload.action} in {payload.project_path}")


@router.post("/chat/message", response_model=ChatResponse)
def chat(payload: ChatRequest, request: Request, user: CurrentUser, db: Annotated[Session, Depends(get_db)]) -> dict[str, Any]:
    plan = provider.plan_action(
        payload.message,
        {"user_id": user.id, "processes": list_processes(limit=1000)},
    )
    if plan.tool_name is None:
        return {"type": "answer", "message": plan.explanation, "tool_results": []}
    return run_tool(db, request, user, plan.tool_name, plan.params, plan.explanation)
