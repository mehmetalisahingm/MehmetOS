import os
from pathlib import Path

import pytest

from app.config import Settings
from app.security.path_policy import PathPolicy
from app.utils.errors import PolicyViolation


def settings_for(root: Path) -> Settings:
    return Settings(allowed_roots=str(root), jwt_secret="test-secret")


def test_path_traversal_is_rejected(tmp_path: Path) -> None:
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    escaped = allowed / ".." / ".." / "Windows" / "System32"
    with pytest.raises(PolicyViolation, match="outside ALLOWED_ROOTS"):
        PathPolicy(settings_for(allowed)).validate(escaped, must_exist=False)


def test_symlink_escape_is_rejected(tmp_path: Path) -> None:
    allowed, outside = tmp_path / "allowed", tmp_path / "outside"
    allowed.mkdir()
    outside.mkdir()
    link = allowed / "escape"
    try:
        os.symlink(outside, link, target_is_directory=True)
    except OSError:
        pytest.skip("Symlink creation requires Windows Developer Mode or elevation")
    with pytest.raises(PolicyViolation, match="outside ALLOWED_ROOTS"):
        PathPolicy(settings_for(allowed)).validate(link)


def test_env_content_is_never_read(tmp_path: Path) -> None:
    root = tmp_path / "allowed"
    root.mkdir()
    env_file = root / ".env"
    env_file.write_text("API_KEY=must-not-leak", encoding="utf-8")
    policy = PathPolicy(settings_for(root))
    with pytest.raises(PolicyViolation, match="Secret files"):
        policy.ensure_readable_file(env_file)
    report = policy.env_presence(env_file)
    assert report == {"path": str(env_file.resolve()), "exists": True, "content": "[REDACTED]"}
    assert "must-not-leak" not in str(report)


@pytest.mark.skipif(os.name != "nt", reason="Windows protected-path policy")
def test_windows_folder_is_forbidden() -> None:
    policy = PathPolicy(Settings(allowed_roots="C:\\", jwt_secret="test-secret"))
    with pytest.raises(PolicyViolation, match="protected path"):
        policy.validate("C:\\Windows")
