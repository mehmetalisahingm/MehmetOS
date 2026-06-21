import inspect
from pathlib import Path

from app.agent.planner import MockLLMProvider
from app.security import application_policy
from app.security.browser_policy import build_browser_action_spec, validate_external_text
from app.utils.errors import PolicyViolation
import pytest
from app.tools import application_tools, media_tools


def test_valorant_natural_language_creates_launch_plan() -> None:
    plan = MockLLMProvider().plan_action("Valorant'ı çalıştır", {"processes": []})
    assert plan.tool_name == "apps.launch"
    assert plan.params == {"app_id": "valorant"}


def test_task_manager_close_plan_binds_process_identity() -> None:
    process = {
        "pid": 123,
        "name": "taskmgr.exe",
        "create_time": 456.5,
        "protected": False,
    }
    plan = MockLLMProvider().plan_action("Görev yöneticisini kapat", {"processes": [process]})
    assert plan.tool_name == "system.kill_process"
    assert plan.params["pid"] == 123
    assert plan.params["expected_create_time"] == 456.5


def test_music_stop_uses_low_risk_media_tool() -> None:
    plan = MockLLMProvider().plan_action("müziği kapat", {"processes": []})
    assert plan.tool_name == "media.stop"


def test_valorant_policy_resolves_only_fixed_location(tmp_path: Path, monkeypatch) -> None:
    executable = tmp_path / "Riot Games" / "Riot Client" / "RiotClientServices.exe"
    executable.parent.mkdir(parents=True)
    executable.write_bytes(b"test")
    monkeypatch.setattr(application_policy, "_fixed_drive_roots", lambda: [tmp_path])
    spec = application_policy.build_application_launch_spec("valorant")
    assert spec.argv[0] == str(executable.resolve())
    assert spec.argv[1:] == ("--launch-product=valorant", "--launch-patchline=live")


def test_application_launcher_explicitly_uses_shell_false() -> None:
    source = inspect.getsource(application_tools.launch_application)
    assert "shell=False" in source
    assert "shell=True" not in source


def test_media_stop_dispatches_stop_key(monkeypatch) -> None:
    calls: list[tuple[int, str]] = []
    monkeypatch.setattr(media_tools, "_press_media_key", lambda key, action: calls.append((key, action)) or {"sent": True})
    assert media_tools.stop_media() == {"sent": True}
    assert calls == [(media_tools.VK_MEDIA_STOP, "stop")]


def test_youtube_open_natural_language_plan() -> None:
    plan = MockLLMProvider().plan_action("Youtubu aç", {"processes": []})
    assert plan.tool_name == "browser.open_site"
    assert plan.params == {"site": "youtube"}


def test_chatgpt_prompt_is_extracted_exactly() -> None:
    plan = MockLLMProvider().plan_action(
        "ChatGPT aç ve ona bugün Kırıkkale'de hava nasıl sor",
        {"processes": []},
    )
    assert plan.tool_name == "browser.ask_chatgpt"
    assert plan.params == {"text": "bugün Kırıkkale'de hava nasıl"}


def test_chatgpt_open_and_ask_does_not_include_open_words() -> None:
    plan = MockLLMProvider().plan_action("chatgpt aç ve hava durumunu sor", {"processes": []})
    assert plan.tool_name == "browser.ask_chatgpt"
    assert plan.params == {"text": "hava durumunu"}


def test_chatgpt_ask_prefix_extracts_following_prompt() -> None:
    plan = MockLLMProvider().plan_action("chatgpt ye sor hava nasıl", {"processes": []})
    assert plan.tool_name == "browser.ask_chatgpt"
    assert plan.params == {"text": "hava nasıl"}


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("yt den mamiemen in bir videosunu aç", "mamiemen"),
        ("youtube den mami emeni aç", "mami emeni"),
        ("youtube aç ve mami emenden bir video aç", "mami emen"),
    ],
)
def test_youtube_creator_video_opens_first_result(message: str, expected: str) -> None:
    plan = MockLLMProvider().plan_action(message, {"processes": []})
    assert plan.tool_name == "browser.youtube_open_first"
    assert plan.params == {"text": expected}


def test_youtube_open_with_trailing_query_opens_first_result() -> None:
    plan = MockLLMProvider().plan_action("youtube aç mamiemen", {"processes": []})
    assert plan.tool_name == "browser.youtube_open_first"
    assert plan.params == {"text": "mamiemen"}


def test_google_search_requires_structured_browser_tool() -> None:
    plan = MockLLMProvider().plan_action("Google'da Kırıkkale hava durumu ara", {"processes": []})
    assert plan.tool_name == "browser.google_search"
    assert plan.params == {"text": "Kırıkkale hava durumu"}


def test_browser_policy_encodes_query_and_rejects_secrets() -> None:
    spec = build_browser_action_spec("google_search", text="Kırıkkale hava")
    assert spec.destination == "https://www.google.com/search?q=K%C4%B1r%C4%B1kkale+hava"
    with pytest.raises(PolicyViolation, match="secrets"):
        validate_external_text("token=super-secret-value")


def test_url_intent_uses_domain_allowlist() -> None:
    allowed = MockLLMProvider().plan_action("https://www.youtube.com/ aç", {"processes": []})
    assert allowed.tool_name == "browser.open_url"
    blocked = MockLLMProvider().plan_action("https://unknown.example/ aç", {"processes": []})
    assert blocked.tool_name is None
    assert "BROWSER_ALLOWED_DOMAINS" in blocked.explanation
