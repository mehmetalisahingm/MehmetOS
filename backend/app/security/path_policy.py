from pathlib import Path

from app.config import Settings, settings
from app.utils.errors import PolicyViolation


SENSITIVE_NAMES = {
    ".env",
    ".env.local",
    ".npmrc",
    ".pypirc",
    "credentials",
    "credentials.json",
    "id_rsa",
    "id_ed25519",
    "wallet.dat",
    "login data",
    "cookies",
}
SENSITIVE_PARTS = {
    ".ssh",
    ".aws",
    ".azure",
    ".gnupg",
    "appdata",
    r"microsoft\credentials",
    r"google\chrome\user data",
    r"mozilla\firefox\profiles",
}


class PathPolicy:
    def __init__(self, config: Settings = settings) -> None:
        self.config = config
        self.allowed_roots = [root.resolve(strict=False) for root in config.effective_allowed_roots()]
        home = Path.home().resolve(strict=False)
        self.blocked_roots = [
            Path("C:/Windows").resolve(strict=False),
            Path("C:/Program Files").resolve(strict=False),
            Path("C:/Program Files (x86)").resolve(strict=False),
            home / "AppData",
            home / ".ssh",
            home / ".aws",
            home / ".azure",
            home / ".gnupg",
        ]

    @staticmethod
    def _within(path: Path, root: Path) -> bool:
        try:
            path.relative_to(root)
            return True
        except ValueError:
            return False

    def validate(self, raw_path: str | Path, *, must_exist: bool = True) -> Path:
        path = Path(raw_path).expanduser()
        try:
            resolved = path.resolve(strict=must_exist)
        except (FileNotFoundError, OSError) as exc:
            raise PolicyViolation("Path does not exist or cannot be resolved") from exc

        lowered = str(resolved).lower()
        if any(self._within(resolved, blocked) for blocked in self.blocked_roots):
            raise PolicyViolation("Access to this protected path is forbidden")
        if any(part in lowered for part in SENSITIVE_PARTS):
            raise PolicyViolation("Access to credential-bearing paths is forbidden")
        if not any(self._within(resolved, root) for root in self.allowed_roots):
            raise PolicyViolation("Path is outside ALLOWED_ROOTS")
        return resolved

    def ensure_readable_file(self, raw_path: str | Path) -> Path:
        resolved = self.validate(raw_path)
        if not resolved.is_file():
            raise PolicyViolation("Expected a regular file")
        if resolved.name.lower() in SENSITIVE_NAMES or resolved.suffix.lower() in {".key", ".pem", ".pfx"}:
            raise PolicyViolation("Secret files may be detected but their contents cannot be read")
        return resolved

    def env_presence(self, raw_path: str | Path) -> dict[str, object]:
        resolved = self.validate(raw_path)
        if resolved.name.lower() not in {".env", ".env.local"}:
            raise PolicyViolation("This endpoint only reports environment-file presence")
        return {"path": str(resolved), "exists": resolved.exists(), "content": "[REDACTED]"}
