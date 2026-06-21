import fnmatch
from pydantic import BaseModel, ConfigDict, Field
from send2trash import send2trash

from app.config import settings
from app.security.path_policy import PathPolicy
from app.security.permissions import RiskLevel
from app.security.sanitizer import mask_text
from app.tools.base import ToolDefinition
from app.tools.registry import ToolRegistry
from app.utils.errors import PolicyViolation


SAFE_TEXT_EXTENSIONS = {
    ".txt", ".md", ".py", ".js", ".jsx", ".ts", ".tsx", ".json", ".toml",
    ".yaml", ".yml", ".ini", ".cfg", ".css", ".html", ".java", ".cs", ".go",
    ".rs", ".sql", ".xml", ".gradle", ".properties",
}


class PathParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    path: str = Field(min_length=1, max_length=2048)


class ListParams(PathParams):
    limit: int = Field(default=500, ge=1, le=2000)


class SearchParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1, max_length=200)
    root: str | None = Field(default=None, max_length=2048)
    limit: int = Field(default=200, ge=1, le=1000)


class MoveParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: str
    destination: str


def _policy() -> PathPolicy:
    return PathPolicy()


def list_directory(path: str, limit: int = 500) -> list[dict[str, object]]:
    directory = _policy().validate(path)
    if not directory.is_dir():
        raise PolicyViolation("Path is not a directory")
    items: list[dict[str, object]] = []
    for item in sorted(directory.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))[:limit]:
        try:
            resolved = _policy().validate(item)
            stat = resolved.stat()
        except (PolicyViolation, OSError):
            continue
        items.append({
            "name": item.name,
            "path": str(resolved),
            "is_directory": item.is_dir(),
            "size_bytes": stat.st_size if item.is_file() else None,
            "modified_at": stat.st_mtime,
        })
    return items


def search_files(query: str, root: str | None = None, limit: int = 200) -> list[dict[str, object]]:
    policy = _policy()
    roots = [policy.validate(root)] if root else policy.allowed_roots
    pattern = query if any(char in query for char in "*?[]") else f"*{query}*"
    results: list[dict[str, object]] = []
    for base in roots:
        if not base.exists() or not base.is_dir():
            continue
        for item in base.rglob("*"):
            if len(results) >= limit:
                return results
            try:
                resolved = policy.validate(item)
            except PolicyViolation:
                continue
            if fnmatch.fnmatch(item.name.lower(), pattern.lower()):
                results.append({"name": item.name, "path": str(resolved), "is_directory": item.is_dir()})
    return results


def read_text(path: str) -> dict[str, object]:
    file_path = _policy().ensure_readable_file(path)
    if file_path.suffix.lower() not in SAFE_TEXT_EXTENSIONS:
        raise PolicyViolation("File extension is not allowlisted for text reading")
    size = file_path.stat().st_size
    if size > settings.max_file_read_bytes:
        raise PolicyViolation("File exceeds MAX_FILE_READ_BYTES")
    data = file_path.read_bytes()
    if b"\x00" in data[:8192]:
        raise PolicyViolation("Binary files cannot be read")
    try:
        content = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise PolicyViolation("File is not valid UTF-8 text") from exc
    return {"path": str(file_path), "size_bytes": size, "content": mask_text(content)}


def move_file(source: str, destination: str) -> dict[str, str]:
    policy = _policy()
    source_path = policy.validate(source)
    destination_path = policy.validate(destination, must_exist=False)
    if destination_path.exists():
        raise PolicyViolation("Destination already exists")
    if not destination_path.parent.exists():
        raise PolicyViolation("Destination parent does not exist")
    source_path.replace(destination_path)
    return {"source": str(source_path), "destination": str(destination_path)}


def recycle_file(path: str) -> dict[str, object]:
    target = _policy().validate(path)
    if target.is_dir() and any(target == root for root in _policy().allowed_roots):
        raise PolicyViolation("Allowed root directories cannot be recycled")
    send2trash(str(target))
    return {"path": str(target), "recycled": True, "permanent_delete": False}


def register(registry: ToolRegistry) -> None:
    registry.register(ToolDefinition("files.list", "List an allowed directory", RiskLevel.READ_ONLY, False, ListParams, list_directory))
    registry.register(ToolDefinition("files.search", "Search file names within allowed roots", RiskLevel.READ_ONLY, False, SearchParams, search_files))
    registry.register(ToolDefinition("files.read_text", "Read an allowlisted non-secret text file", RiskLevel.LOW_RISK, False, PathParams, read_text))
    registry.register(ToolDefinition("files.move", "Move or rename a file inside allowed roots", RiskLevel.APPROVAL_REQUIRED, True, MoveParams, move_file))
    registry.register(ToolDefinition("files.recycle", "Move a file to the operating-system recycle bin", RiskLevel.APPROVAL_REQUIRED, True, PathParams, recycle_file))
