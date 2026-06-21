from functools import lru_cache
from pathlib import Path
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "MehmetOS"
    app_env: str = "development"
    host: str = "127.0.0.1"
    port: int = 8000
    database_url: str = "sqlite:///./mehmets_os.db"
    jwt_secret: str = "change-me"
    access_token_expire_minutes: int = 30
    allowed_origins: str = (
        "http://127.0.0.1:5173,http://127.0.0.1:3000,"
        "http://localhost:5173,http://localhost:3000"
    )
    allowed_roots: str = ""
    browser_allowed_domains: str = (
        "google.com,www.google.com,youtube.com,www.youtube.com,chatgpt.com,www.chatgpt.com"
    )
    max_file_read_bytes: int = 200_000
    max_command_output_bytes: int = 200_000
    command_timeout_seconds: int = 120
    approval_expire_minutes: int = 10
    enable_screenshot: bool = False
    enable_terminal_actions: bool = True
    enable_remote_mode: bool = False
    security_mode: str = "strict"

    @field_validator("host")
    @classmethod
    def localhost_by_default(cls, value: str) -> str:
        if value == "0.0.0.0":
            raise ValueError("0.0.0.0 binding is forbidden; use a trusted tunnel or VPN")
        return value

    @field_validator("jwt_secret")
    @classmethod
    def production_secret(cls, value: str, info: object) -> str:
        return value

    def effective_allowed_roots(self) -> list[Path]:
        if self.allowed_roots:
            return [Path(root.strip()).expanduser() for root in self.allowed_roots.split(",") if root.strip()]
        home = Path.home()
        return [home / "Desktop", home / "Documents", home / "Downloads"]

    def effective_allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    def effective_browser_allowed_domains(self) -> set[str]:
        return {
            domain.strip().lower().rstrip(".")
            for domain in self.browser_allowed_domains.split(",")
            if domain.strip()
        }

    def validate_runtime(self) -> None:
        if self.app_env.lower() == "production" and self.jwt_secret == "change-me":
            raise RuntimeError("JWT_SECRET must be changed in production")
        if self.enable_remote_mode and self.jwt_secret == "change-me":
            raise RuntimeError("Remote mode requires a strong JWT_SECRET")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
