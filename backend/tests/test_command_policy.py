import inspect
from pathlib import Path

import pytest

from app.config import Settings
from app.security.command_policy import CommandPolicy
from app.security.path_policy import PathPolicy
from app.tools import terminal_tools
from app.utils.errors import PolicyViolation


def policy_for(root: Path) -> CommandPolicy:
    return CommandPolicy(PathPolicy(Settings(allowed_roots=str(root), jwt_secret="test-secret")))


@pytest.mark.parametrize("action", ["remove-item", "diskpart", "encoded_powershell", "arbitrary_command"])
def test_dangerous_or_unknown_commands_are_rejected(tmp_path: Path, action: str) -> None:
    with pytest.raises(PolicyViolation, match="Unknown or forbidden"):
        policy_for(tmp_path).build(action, {"project_path": str(tmp_path)}, 10)


def test_allowlisted_command_is_exact_argv(tmp_path: Path) -> None:
    argv = policy_for(tmp_path).build("git_log", {"project_path": str(tmp_path)}, 10).argv
    assert Path(argv[0]).name.lower() in {"git", "git.exe"}
    assert argv[1:] == ("log", "--oneline", "-n", "10")


def test_python_script_rejects_path_injection(tmp_path: Path) -> None:
    with pytest.raises(PolicyViolation, match="local .py filename"):
        policy_for(tmp_path).build("run_python_script", {"project_path": str(tmp_path), "script_name": "../outside.py"}, 10)


def test_terminal_executor_explicitly_uses_shell_false() -> None:
    source = inspect.getsource(terminal_tools.run_template)
    assert "shell=False" in source
    assert "shell=True" not in source
