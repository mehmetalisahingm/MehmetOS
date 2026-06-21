import re

from app.agent.prompts import PROMPT_INJECTION_MARKERS
from app.agent.schemas import PlannedAction


class MockLLMProvider:
    """Deterministic planner for the MVP; it never emits arbitrary commands."""

    def generate_response(self, messages: list[dict[str, str]], tools_context: list[dict[str, object]]) -> str:
        del tools_context
        return messages[-1]["content"] if messages else ""

    def plan_action(self, user_message: str, context: dict[str, object]) -> PlannedAction:
        lowered = user_message.casefold().strip()
        if any(marker in lowered for marker in PROMPT_INJECTION_MARKERS):
            return PlannedAction(
                explanation="Bu içerik güvenlik politikalarını değiştirmeye çalışan güvenilmeyen veri olarak engellendi."
            )
        url_match = re.search(r"https://[^\s]+", user_message, flags=re.IGNORECASE)
        if url_match:
            from app.security.browser_policy import build_browser_action_spec
            from app.utils.errors import PolicyViolation

            url = url_match.group(0).rstrip(".,;)")
            try:
                build_browser_action_spec("open_url", url=url)
            except PolicyViolation as exc:
                return PlannedAction(explanation=f"URL açılamadı: {exc}")
            return PlannedAction(
                tool_name="browser.open_url",
                params={"url": url},
                explanation=f"Bu HTTPS adresi açılmak üzere onaya sunuldu: {url}",
            )
        chatgpt_patterns = (
            r"chatgpt\s*(?:['’]?\s*ye)?\s+sor\s+(.+?)\s*[.!]?$",
            r"\bona\s+(.+?)\s+sor(?:sun|ar mısın)?\s*[.!]?$",
            r"chatgpt(?:'yi|’yi|yi|'ye|’ye|ye)?\s+(?:aç(?:ıp)?\s*(?:ve\s*)?)?(?:ona\s+)?(.+?)\s+sor(?:sun|ar mısın)?\s*[.!]?$",
        )
        if "chatgpt" in lowered and "sor" in lowered:
            for pattern in chatgpt_patterns:
                match = re.search(pattern, user_message, flags=re.IGNORECASE)
                if match:
                    prompt = match.group(1).strip()
                    return PlannedAction(
                        tool_name="browser.ask_chatgpt",
                        params={"text": prompt},
                        explanation=f"ChatGPT'ye şu metin gönderilmek üzere onaya sunuldu: {prompt}",
                    )
        youtube_video_patterns = (
            r"(?:youtube|yt)\s+aç\s+ve\s+(.+?)\s+(?:bir\s+)?video(?:sunu)?\s+aç\s*[.!]?$",
            r"(?:youtube|yt)\s*(?:'?(?:dan|den))?\s+(.+?)\s+(?:bir\s+)?videosunu\s+aç\s*[.!]?$",
            r"(?:youtube|yt)\s*(?:'?(?:dan|den))\s+(.+?)\s+aç\s*[.!]?$",
        )
        for pattern in youtube_video_patterns:
            match = re.search(pattern, user_message, flags=re.IGNORECASE)
            if match:
                query = match.group(1).strip()
                query = re.sub(r"(?:'?(?:dan|den|tan|ten|in|ın|un|ün))$", "", query, flags=re.IGNORECASE).strip()
                query = re.sub(r"\s+(?:in|ın|un|ün)$", "", query, flags=re.IGNORECASE).strip()
                return PlannedAction(
                    tool_name="browser.youtube_open_first",
                    params={"text": query},
                    explanation=f"YouTube'da ilk video sonucu açılmak üzere onaya sunuldu: {query}",
                )
        youtube_quick_match = re.search(
            r"(?:youtube|yt)\s+aç\s+(.+?)\s*[.!]?$",
            user_message,
            flags=re.IGNORECASE,
        )
        if youtube_quick_match:
            query = youtube_quick_match.group(1).strip()
            return PlannedAction(
                tool_name="browser.youtube_open_first",
                params={"text": query},
                explanation=f"YouTube'da ilk video sonucu açılmak üzere onaya sunuldu: {query}",
            )
        search_patterns = (
            ("browser.google_search", "Google", r"google(?:'da|’da|da)?\s+(.+?)\s+ara(?:r mısın)?\s*[.!]?$"),
            ("browser.youtube_search", "YouTube", r"youtube(?:'da|’da|da)?\s+(.+?)\s+ara(?:r mısın)?\s*[.!]?$"),
        )
        for tool_name, site_name, pattern in search_patterns:
            match = re.search(pattern, user_message, flags=re.IGNORECASE)
            if match:
                query = match.group(1).strip()
                return PlannedAction(
                    tool_name=tool_name,
                    params={"text": query},
                    explanation=f"{site_name} araması dış siteye gönderilmek üzere onaya sunuldu: {query}",
                )
        if "youtub" in lowered and any(word in lowered for word in ("aç", "çalıştır", "başlat", "open")):
            return PlannedAction(tool_name="browser.open_site", params={"site": "youtube"}, explanation="YouTube güvenli browser allowlist üzerinden açıldı.")
        if "chatgpt" in lowered and any(word in lowered for word in ("aç", "çalıştır", "başlat", "open")):
            return PlannedAction(tool_name="browser.open_site", params={"site": "chatgpt"}, explanation="ChatGPT güvenli browser allowlist üzerinden açıldı.")
        if "google" in lowered and any(word in lowered for word in ("aç", "çalıştır", "başlat", "open")):
            return PlannedAction(tool_name="browser.open_site", params={"site": "google"}, explanation="Google güvenli browser allowlist üzerinden açıldı.")
        media_words = ("müzik", "müziği", "şarkı", "spotify", "medya")
        if any(word in lowered for word in media_words):
            if any(word in lowered for word in ("kapat", "durdur", "stop")):
                return PlannedAction(tool_name="media.stop", explanation="Aktif Windows medya oturumuna durdur komutu gönderildi.")
            if any(word in lowered for word in ("duraklat", "devam", "oynat", "pause", "play")):
                return PlannedAction(tool_name="media.play_pause", explanation="Aktif Windows medya oturumunda oynat/duraklat değiştirildi.")
        if any(word in lowered for word in ("sesi kapat", "sessize al", "mute")):
            return PlannedAction(tool_name="media.mute_toggle", explanation="Sistem sesi sessize alma durumu değiştirildi.")
        if "valorant" in lowered and any(word in lowered for word in ("aç", "çalıştır", "başlat", "run", "launch")):
            return PlannedAction(
                tool_name="apps.launch",
                params={"app_id": "valorant"},
                explanation="VALORANT, doğrulanmış Riot Client allowlist kaydıyla başlatılacak.",
            )
        close_words = ("kapat", "sonlandır", "öldür", "close", "kill")
        process_aliases = {
            "görev yöneticisi": "taskmgr.exe",
            "task manager": "taskmgr.exe",
            "riot client": "riotclientservices.exe",
        }
        if any(word in lowered for word in close_words):
            for phrase, executable in process_aliases.items():
                if phrase not in lowered:
                    continue
                processes = context.get("processes", [])
                if isinstance(processes, list):
                    for process in processes:
                        if not isinstance(process, dict):
                            continue
                        if str(process.get("name", "")).casefold() == executable and not process.get("protected"):
                            return PlannedAction(
                                tool_name="system.kill_process",
                                params={
                                    "pid": process["pid"],
                                    "expected_name": process["name"],
                                    "expected_create_time": process["create_time"],
                                },
                                explanation=f"{phrase.title()} süreci güvenli biçimde sonlandırılmak üzere onaya gönderildi.",
                            )
                return PlannedAction(explanation=f"{phrase.title()} şu anda çalışan processler arasında bulunamadı.")
        if any(word in lowered for word in ("cpu", "ram", "disk", "sistem durumu", "uptime")):
            return PlannedAction(tool_name="system.get_status", explanation="Sistem durumunu güvenli salt-okunur araçla kontrol ediyorum.")
        if any(word in lowered for word in ("process", "işlem listesi", "çalışan işlemler")):
            return PlannedAction(tool_name="system.list_processes", params={"limit": 100}, explanation="Çalışan süreçleri listeliyorum.")
        return PlannedAction(
            explanation=(
                "Bu ifade mevcut güvenli araçlardan birine eşlenemedi. Örnekler: "
                "'YouTube aç mami emen', 'ChatGPT'ye sor hava nasıl', "
                "'Google'da Kırıkkale hava ara' veya allowlist'teki bir HTTPS adresini aç."
            )
        )


provider = MockLLMProvider()
