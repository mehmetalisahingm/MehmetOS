from dataclasses import dataclass
from typing import Literal
from urllib.parse import quote_plus
from urllib.parse import urlparse
import ipaddress

from app.config import settings
from app.security.sanitizer import SECRET_KEY_PATTERN, mask_text
from app.utils.errors import PolicyViolation


BrowserSite = Literal["google", "youtube", "chatgpt"]
SITE_URLS: dict[str, str] = {
    "google": "https://www.google.com/",
    "youtube": "https://www.youtube.com/",
    "chatgpt": "https://chatgpt.com/",
}


@dataclass(frozen=True)
class BrowserActionSpec:
    action: str
    destination: str
    transmitted_text: str | None = None


def validate_external_text(value: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise PolicyViolation("Browser text cannot be empty")
    if len(normalized) > 2000:
        raise PolicyViolation("Browser text exceeds the 2000 character limit")
    if SECRET_KEY_PATTERN.search(normalized) or mask_text(normalized) != normalized:
        raise PolicyViolation("Potential secrets cannot be sent to an external website")
    return normalized


def build_browser_action_spec(
    action: str,
    *,
    site: str | None = None,
    text: str | None = None,
    url: str | None = None,
) -> BrowserActionSpec:
    if action == "open_site":
        if site not in SITE_URLS:
            raise PolicyViolation("Website is not in the browser allowlist")
        return BrowserActionSpec(action=action, destination=SITE_URLS[site])
    if action == "open_url":
        raw_url = (url or "").strip()
        if len(raw_url) > 2048:
            raise PolicyViolation("URL exceeds the 2048 character limit")
        parsed = urlparse(raw_url)
        hostname = (parsed.hostname or "").lower().rstrip(".")
        if parsed.scheme != "https" or not hostname or parsed.username or parsed.password:
            raise PolicyViolation("Only credential-free HTTPS URLs are allowed")
        try:
            ipaddress.ip_address(hostname)
        except ValueError:
            pass
        else:
            raise PolicyViolation("Direct IP addresses are not allowed in browser URLs")
        if hostname not in settings.effective_browser_allowed_domains():
            raise PolicyViolation(
                f"Domain '{hostname}' is not in BROWSER_ALLOWED_DOMAINS"
            )
        return BrowserActionSpec(action=action, destination=raw_url)
    safe_text = validate_external_text(text or "")
    if action == "google_search":
        return BrowserActionSpec(
            action=action,
            destination=f"https://www.google.com/search?q={quote_plus(safe_text)}",
            transmitted_text=safe_text,
        )
    if action == "youtube_search":
        return BrowserActionSpec(
            action=action,
            destination=f"https://www.youtube.com/results?search_query={quote_plus(safe_text)}",
            transmitted_text=safe_text,
        )
    if action == "youtube_open_first":
        return BrowserActionSpec(
            action=action,
            destination=f"https://www.youtube.com/results?search_query={quote_plus(safe_text)}",
            transmitted_text=safe_text,
        )
    if action == "ask_chatgpt":
        return BrowserActionSpec(
            action=action,
            destination=SITE_URLS["chatgpt"],
            transmitted_text=safe_text,
        )
    raise PolicyViolation("Unknown browser action")
