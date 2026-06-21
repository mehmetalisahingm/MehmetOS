from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import sys
from typing import Any, Callable

from app.security.path_policy import PathPolicy
from app.utils.errors import PolicyViolation


@dataclass(frozen=True)
class CommandSpec:
    action: str
    argv: tuple[str, ...]
    cwd: Path
    timeout_seconds: int


Builder = Callable[[Path, dict[str, Any]], tuple[str, ...]]


def _no_args(executable: str, *args: str) -> Builder:
    def build(_: Path, params: dict[str, Any]) -> tuple[str, ...]:
        if set(params) - {"project_path"}:
            raise PolicyViolation("Unexpected command parameters")
        return (executable, *args)

    return build


def _python_script(_: Path, params: dict[str, Any]) -> tuple[str, ...]:
    script = str(params.get("script_name", ""))
    if not script or Path(script).name != script or not script.endswith(".py"):
        raise PolicyViolation("script_name must be a local .py filename")
    return (sys.executable, script)


NPM_EXECUTABLE = shutil.which("npm.cmd" if os.name == "nt" else "npm") or "npm"
GIT_EXECUTABLE = shutil.which("git.exe" if os.name == "nt" else "git") or "git"


TEMPLATES: dict[str, Builder] = {
    "python_version": _no_args(sys.executable, "--version"),
    "pip_version": _no_args(sys.executable, "-m", "pip", "--version"),
    "run_pytest": _no_args(sys.executable, "-m", "pytest"),
    "npm_version": _no_args(NPM_EXECUTABLE, "--version"),
    "run_npm_dev": _no_args(NPM_EXECUTABLE, "run", "dev"),
    "run_npm_test": _no_args(NPM_EXECUTABLE, "test"),
    "git_status": _no_args(GIT_EXECUTABLE, "status", "--short", "--branch"),
    "git_diff": _no_args(GIT_EXECUTABLE, "diff", "--no-ext-diff"),
    "git_log": _no_args(GIT_EXECUTABLE, "log", "--oneline", "-n", "10"),
    "pip_freeze": _no_args(sys.executable, "-m", "pip", "freeze"),
    "uvicorn_dev": _no_args(sys.executable, "-m", "uvicorn", "app.main:app", "--reload"),
    "run_python_script": _python_script,
}


FORBIDDEN_TOKENS = {
    "del", "erase", "format", "diskpart", "remove-item", "rm", "shutdown",
    "reg", "net", "cipher", "-encodedcommand", "invoke-expression", "iex",
    "set-executionpolicy", "sc", "schtasks", "bcdedit", "wevtutil", "taskkill",
    "attrib", "certutil",
}


class CommandPolicy:
    def __init__(self, path_policy: PathPolicy | None = None) -> None:
        self.path_policy = path_policy or PathPolicy()

    def build(self, action: str, params: dict[str, Any], timeout_seconds: int) -> CommandSpec:
        builder = TEMPLATES.get(action)
        if builder is None:
            raise PolicyViolation("Unknown or forbidden command template")
        cwd = self.path_policy.validate(str(params.get("project_path", "")))
        if not cwd.is_dir():
            raise PolicyViolation("Command cwd must be an allowed directory")
        argv = builder(cwd, params)
        lowered = {part.lower() for part in argv}
        if lowered & FORBIDDEN_TOKENS:
            raise PolicyViolation("Command contains a forbidden token")
        return CommandSpec(action=action, argv=argv, cwd=cwd, timeout_seconds=timeout_seconds)
