import json
from pydantic import BaseModel, ConfigDict, Field

from app.security.path_policy import PathPolicy
from app.security.permissions import RiskLevel
from app.tools.base import ToolDefinition
from app.tools.registry import ToolRegistry
from app.utils.errors import PolicyViolation


class ProjectParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_path: str = Field(min_length=1, max_length=2048)


SIGNALS = {
    "package.json": "Node.js",
    "vite.config.ts": "Vite",
    "vite.config.js": "Vite",
    "requirements.txt": "Python",
    "pyproject.toml": "Python",
    "manage.py": "Django",
    "pom.xml": "Maven/Java",
    "build.gradle": "Gradle/Java",
    "Cargo.toml": "Rust",
    "go.mod": "Go",
}


def analyze_project(project_path: str) -> dict[str, object]:
    root = PathPolicy().validate(project_path)
    if not root.is_dir():
        raise PolicyViolation("Project path must be a directory")
    detected: set[str] = set()
    found_signals: list[str] = []
    for filename, project_type in SIGNALS.items():
        if (root / filename).is_file():
            detected.add(project_type)
            found_signals.append(filename)
    package_metadata: dict[str, object] = {}
    package_json = root / "package.json"
    if package_json.is_file() and package_json.stat().st_size < 500_000:
        try:
            parsed = json.loads(package_json.read_text(encoding="utf-8"))
            package_metadata = {
                "name": parsed.get("name"),
                "version": parsed.get("version"),
                "scripts": sorted((parsed.get("scripts") or {}).keys()),
            }
        except (json.JSONDecodeError, UnicodeDecodeError):
            package_metadata = {"warning": "package.json could not be parsed"}
    top_level = [item.name for item in sorted(root.iterdir(), key=lambda p: p.name.lower())[:100]]
    return {
        "project_path": str(root),
        "types": sorted(detected) or ["Unknown"],
        "signals": found_signals,
        "package_metadata": package_metadata,
        "top_level_entries": top_level,
        "recommendations": [
            "Review dependency lock files before installing packages",
            "Run tests through an approval-gated command template",
        ],
    }


def register(registry: ToolRegistry) -> None:
    registry.register(ToolDefinition("project.analyze", "Detect project type and safe metadata", RiskLevel.LOW_RISK, False, ProjectParams, analyze_project))
