import ctypes
import os

from pydantic import BaseModel

from app.security.permissions import RiskLevel
from app.tools.base import ToolDefinition
from app.tools.registry import ToolRegistry
from app.utils.errors import PolicyViolation


VK_MEDIA_STOP = 0xB2
VK_MEDIA_PLAY_PAUSE = 0xB3
VK_VOLUME_MUTE = 0xAD
KEYEVENTF_KEYUP = 0x0002


class EmptyParams(BaseModel):
    pass


def _press_media_key(virtual_key: int, action: str) -> dict[str, object]:
    if os.name != "nt":
        raise PolicyViolation("Global media controls are only available on Windows")
    user32 = ctypes.windll.user32
    user32.keybd_event(virtual_key, 0, 0, 0)
    user32.keybd_event(virtual_key, 0, KEYEVENTF_KEYUP, 0)
    return {"action": action, "sent": True}


def stop_media() -> dict[str, object]:
    return _press_media_key(VK_MEDIA_STOP, "stop")


def toggle_media_playback() -> dict[str, object]:
    return _press_media_key(VK_MEDIA_PLAY_PAUSE, "play_pause")


def toggle_mute() -> dict[str, object]:
    return _press_media_key(VK_VOLUME_MUTE, "mute_toggle")


def register(registry: ToolRegistry) -> None:
    registry.register(ToolDefinition("media.stop", "Stop the active Windows media session", RiskLevel.LOW_RISK, False, EmptyParams, stop_media))
    registry.register(ToolDefinition("media.play_pause", "Toggle play/pause for the active Windows media session", RiskLevel.LOW_RISK, False, EmptyParams, toggle_media_playback))
    registry.register(ToolDefinition("media.mute_toggle", "Toggle system audio mute", RiskLevel.LOW_RISK, False, EmptyParams, toggle_mute))

