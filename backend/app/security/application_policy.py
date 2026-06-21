import os
import string
from dataclasses import dataclass
from pathlib import Path

from app.utils.errors import PolicyViolation


@dataclass(frozen=True)
class ApplicationLaunchSpec:
    app_id: str
    display_name: str
    argv: tuple[str, ...]
    cwd: Path


def _fixed_drive_roots() -> list[Path]:
    roots: list[Path] = []
    preferred = Path(os.environ.get("SystemDrive", "C:") + "\\")
    if preferred.exists():
        roots.append(preferred)
    for letter in string.ascii_uppercase:
        root = Path(f"{letter}:\\")
        if root not in roots and root.exists():
            roots.append(root)
    return roots


def _resolve_valorant() -> ApplicationLaunchSpec:
    relative = Path("Riot Games") / "Riot Client" / "RiotClientServices.exe"
    for root in _fixed_drive_roots():
        candidate = (root / relative).resolve(strict=False)
        if candidate.is_file() and candidate.name.lower() == "riotclientservices.exe":
            return ApplicationLaunchSpec(
                app_id="valorant",
                display_name="VALORANT",
                argv=(
                    str(candidate),
                    "--launch-product=valorant",
                    "--launch-patchline=live",
                ),
                cwd=candidate.parent,
            )
    raise PolicyViolation("VALORANT/Riot Client was not found in an allowlisted install location")


def build_application_launch_spec(app_id: str) -> ApplicationLaunchSpec:
    normalized = app_id.strip().lower()
    if normalized == "valorant":
        return _resolve_valorant()
    raise PolicyViolation("Application is not in the launch allowlist")

