from pathlib import Path

import pytest

from app.config import settings
from app.security.sanitizer import mask_secrets, mask_text
from app.tools.file_tools import read_text, search_files
from app.utils.errors import PolicyViolation


def test_search_stays_in_configured_allowed_root() -> None:
    results = search_files("requirements.txt", root=str(Path(__file__).parents[1]), limit=10)
    assert any(item["name"] == "requirements.txt" for item in results)


def test_read_text_rejects_binary(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "allowed_roots", str(tmp_path))
    binary = tmp_path / "sample.txt"
    binary.write_bytes(b"hello\x00world")
    with pytest.raises(PolicyViolation, match="Binary"):
        read_text(str(binary))


def test_secret_masking_handles_nested_and_inline_values() -> None:
    masked = mask_secrets({"password": "bad", "nested": {"api_key": "bad2"}, "safe": "ok"})
    assert masked == {"password": "[REDACTED]", "nested": {"api_key": "[REDACTED]"}, "safe": "ok"}
    text = mask_text("token=abc123 Authorization: Bearer secret-value")
    assert "abc123" not in text and "secret-value" not in text
