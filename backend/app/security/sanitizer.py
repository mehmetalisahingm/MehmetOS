import re
from collections.abc import Mapping
from typing import Any


SECRET_KEY_PATTERN = re.compile(
    r"(?i)(api[_-]?key|token|password|passwd|secret|bearer|authorization|private[_-]?key)"
)
INLINE_SECRET_PATTERN = re.compile(
    r"(?i)\b(api[_-]?key|token|password|passwd|secret|authorization)\b\s*[:=]\s*([^\s,;]+)"
)
BEARER_PATTERN = re.compile(r"(?i)bearer\s+[A-Za-z0-9._~+/-]+=*")
PRIVATE_KEY_PATTERN = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
    re.DOTALL,
)
TOKEN_VALUE_PATTERN = re.compile(
    r"\b(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9_]{20,}|AKIA[A-Z0-9]{16}|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,})\b"
)


def mask_text(value: str) -> str:
    value = PRIVATE_KEY_PATTERN.sub("[REDACTED PRIVATE KEY]", value)
    value = BEARER_PATTERN.sub("Bearer [REDACTED]", value)
    value = TOKEN_VALUE_PATTERN.sub("[REDACTED TOKEN]", value)
    return INLINE_SECRET_PATTERN.sub(lambda m: f"{m.group(1)}=[REDACTED]", value)


def mask_secrets(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {
            str(key): "[REDACTED]" if SECRET_KEY_PATTERN.search(str(key)) else mask_secrets(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [mask_secrets(item) for item in value]
    if isinstance(value, tuple):
        return tuple(mask_secrets(item) for item in value)
    if isinstance(value, str):
        return mask_text(value)
    return value
