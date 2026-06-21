import os
import logging
from concurrent.futures import Future, TimeoutError as FutureTimeoutError
from dataclasses import dataclass
from pathlib import Path
from queue import Queue
from threading import Lock, Thread
from typing import Any, Literal

from playwright.sync_api import BrowserContext, Page, Playwright, sync_playwright
from pydantic import BaseModel, ConfigDict, Field

from app.security.browser_policy import build_browser_action_spec
from app.security.permissions import RiskLevel
from app.tools.base import ToolDefinition
from app.tools.registry import ToolRegistry
from app.utils.errors import PolicyViolation


logger = logging.getLogger("mehmets_os.browser")


@dataclass
class BrowserTask:
    action: str
    params: dict[str, Any]
    future: Future[dict[str, Any]]


class OpenSiteParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    site: Literal["google", "youtube", "chatgpt"]


class BrowserTextParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=2000)


class OpenUrlParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str = Field(min_length=1, max_length=2048)


class BrowserAutomationService:
    def __init__(self) -> None:
        self._queue: Queue[BrowserTask | None] = Queue()
        self._thread: Thread | None = None
        self._thread_lock = Lock()
        self._profile = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "MehmetOS" / "BrowserProfile"

    def _ensure_worker(self) -> None:
        with self._thread_lock:
            if self._thread is None or not self._thread.is_alive():
                self._thread = Thread(target=self._worker, name="mehmets-browser", daemon=True)
                self._thread.start()

    def _submit(self, action: str, params: dict[str, Any]) -> dict[str, Any]:
        self._ensure_worker()
        future: Future[dict[str, Any]] = Future()
        self._queue.put(BrowserTask(action=action, params=params, future=future))
        try:
            return future.result(timeout=45)
        except FutureTimeoutError as exc:
            raise PolicyViolation("Browser action timed out") from exc

    def open_site(self, site: str) -> dict[str, Any]:
        spec = build_browser_action_spec("open_site", site=site)
        return self._submit("navigate", {"url": spec.destination, "site": site})

    def open_url(self, url: str) -> dict[str, Any]:
        spec = build_browser_action_spec("open_url", url=url)
        return self._submit("navigate", {"url": spec.destination, "site": "custom"})

    def google_search(self, text: str) -> dict[str, Any]:
        spec = build_browser_action_spec("google_search", text=text)
        return self._submit("navigate", {"url": spec.destination, "site": "google"})

    def youtube_search(self, text: str) -> dict[str, Any]:
        spec = build_browser_action_spec("youtube_search", text=text)
        return self._submit("navigate", {"url": spec.destination, "site": "youtube"})

    def youtube_open_first(self, text: str) -> dict[str, Any]:
        spec = build_browser_action_spec("youtube_open_first", text=text)
        return self._submit(
            "youtube_open_first",
            {"url": spec.destination, "text": spec.transmitted_text},
        )

    def ask_chatgpt(self, text: str) -> dict[str, Any]:
        spec = build_browser_action_spec("ask_chatgpt", text=text)
        return self._submit(
            "ask_chatgpt",
            {"url": spec.destination, "text": spec.transmitted_text},
        )

    @staticmethod
    def _active_page(context: BrowserContext) -> Page:
        pages = [page for page in context.pages if not page.is_closed()]
        return pages[-1] if pages else context.new_page()

    @staticmethod
    def _launch_context(playwright: Playwright, profile: Path) -> BrowserContext:
        profile.mkdir(parents=True, exist_ok=True)
        return playwright.chromium.launch_persistent_context(
            user_data_dir=str(profile),
            channel="chrome",
            headless=False,
            no_viewport=True,
            accept_downloads=False,
            ignore_https_errors=False,
            args=["--start-maximized", "--disable-features=Translate"],
        )

    @staticmethod
    def _closed_context_error(exc: Exception) -> bool:
        message = str(exc).casefold()
        return "target page, context or browser has been closed" in message or "browser has been closed" in message

    @staticmethod
    def _close_context(context: BrowserContext | None) -> None:
        if context is None:
            return
        try:
            context.close()
        except Exception:
            pass

    def _dispatch(self, context: BrowserContext, task: BrowserTask) -> dict[str, Any]:
        page = self._active_page(context)
        page.bring_to_front()
        if task.action == "navigate":
            page.goto(task.params["url"], wait_until="domcontentloaded", timeout=30_000)
            return {"opened": True, "site": task.params["site"], "url": task.params["url"]}
        if task.action == "ask_chatgpt":
            page.goto(task.params["url"], wait_until="domcontentloaded", timeout=30_000)
            selectors = (
                "#prompt-textarea",
                '[data-testid="composer-input"]',
                'textarea[placeholder*="Message"]',
                'div[contenteditable="true"]',
            )
            composer = None
            for selector in selectors:
                locator = page.locator(selector).first
                try:
                    locator.wait_for(state="visible", timeout=4_000)
                    composer = locator
                    break
                except Exception:
                    continue
            if composer is None:
                raise PolicyViolation(
                    "ChatGPT composer is unavailable. Sign in once in the MehmetOS browser window and retry"
                )
            composer.fill(task.params["text"])
            composer.press("Enter")
            return {
                "submitted": True,
                "site": "chatgpt",
                "text": task.params["text"],
            }
        if task.action == "youtube_open_first":
            page.goto(task.params["url"], wait_until="domcontentloaded", timeout=30_000)
            video = page.locator("ytd-video-renderer a#video-title").first
            try:
                video.wait_for(state="visible", timeout=15_000)
            except Exception as exc:
                raise PolicyViolation("YouTube video result could not be found") from exc
            title = (video.get_attribute("title") or video.inner_text()).strip()
            video.click()
            page.wait_for_load_state("domcontentloaded", timeout=30_000)
            return {
                "opened": True,
                "site": "youtube",
                "query": task.params["text"],
                "video_title": title,
                "url": page.url,
            }
        raise PolicyViolation("Unknown managed-browser operation")

    def _worker(self) -> None:
        context: BrowserContext | None = None
        with sync_playwright() as playwright:
            while True:
                task = self._queue.get()
                if task is None:
                    break
                failure: Exception | None = None
                for attempt in range(2):
                    try:
                        if context is None:
                            context = self._launch_context(playwright, self._profile)
                        task.future.set_result(self._dispatch(context, task))
                        failure = None
                        break
                    except Exception as exc:
                        failure = exc
                        if attempt == 0 and self._closed_context_error(exc):
                            self._close_context(context)
                            context = None
                            continue
                        break
                if failure is not None:
                    exc = failure
                    if isinstance(exc, PolicyViolation):
                        message = str(exc)
                    else:
                        logger.exception("Managed browser action %s failed", task.action)
                        detail = str(exc).replace("\n", " ").strip()[:300]
                        message = f"Managed browser action failed: {detail or type(exc).__name__}"
                    task.future.set_exception(PolicyViolation(message))
            self._close_context(context)

    def shutdown(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            self._queue.put(None)
            self._thread.join(timeout=5)


browser_automation = BrowserAutomationService()


def open_site(site: str) -> dict[str, Any]:
    return browser_automation.open_site(site)


def open_url(url: str) -> dict[str, Any]:
    return browser_automation.open_url(url)


def google_search(text: str) -> dict[str, Any]:
    return browser_automation.google_search(text)


def youtube_search(text: str) -> dict[str, Any]:
    return browser_automation.youtube_search(text)


def youtube_open_first(text: str) -> dict[str, Any]:
    return browser_automation.youtube_open_first(text)


def ask_chatgpt(text: str) -> dict[str, Any]:
    return browser_automation.ask_chatgpt(text)


def register(registry: ToolRegistry) -> None:
    registry.register(ToolDefinition("browser.open_site", "Open an allowlisted website in the isolated MehmetOS Chrome profile", RiskLevel.LOW_RISK, False, OpenSiteParams, open_site))
    registry.register(ToolDefinition("browser.open_url", "Open an approved HTTPS URL whose domain is explicitly allowlisted", RiskLevel.APPROVAL_REQUIRED, True, OpenUrlParams, open_url))
    registry.register(ToolDefinition("browser.google_search", "Send an approved search query to Google", RiskLevel.APPROVAL_REQUIRED, True, BrowserTextParams, google_search))
    registry.register(ToolDefinition("browser.youtube_search", "Send an approved search query to YouTube", RiskLevel.APPROVAL_REQUIRED, True, BrowserTextParams, youtube_search))
    registry.register(ToolDefinition("browser.youtube_open_first", "Open the first standard YouTube video for an approved query", RiskLevel.APPROVAL_REQUIRED, True, BrowserTextParams, youtube_open_first))
    registry.register(ToolDefinition("browser.ask_chatgpt", "Send an approved prompt to ChatGPT", RiskLevel.APPROVAL_REQUIRED, True, BrowserTextParams, ask_chatgpt))
