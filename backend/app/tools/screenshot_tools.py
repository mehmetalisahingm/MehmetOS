from pathlib import Path

import mss
import mss.tools
from pydantic import BaseModel

from app.config import settings
from app.security.permissions import RiskLevel
from app.tools.base import ToolDefinition
from app.tools.registry import ToolRegistry
from app.utils.errors import PolicyViolation
from app.utils.ids import new_id


class ScreenshotParams(BaseModel):
    acknowledge_sensitive_screen: bool


def capture_screenshot(acknowledge_sensitive_screen: bool) -> dict[str, object]:
    if not settings.enable_screenshot:
        raise PolicyViolation("Screenshots are disabled by configuration")
    if not acknowledge_sensitive_screen:
        raise PolicyViolation("Sensitive-screen warning must be acknowledged")
    output_dir = Path("screenshots").resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / f"capture-{new_id()}.png"
    with mss.mss() as capture:
        image = capture.grab(capture.monitors[0])
        mss.tools.to_png(image.rgb, image.size, output=str(target))
    return {"path": str(target), "temporary": True, "retention_note": "Delete manually after analysis"}


def register(registry: ToolRegistry) -> None:
    registry.register(ToolDefinition("screenshot.capture", "Capture all displays after explicit warning", RiskLevel.APPROVAL_REQUIRED, True, ScreenshotParams, capture_screenshot))

