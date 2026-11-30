import json
import os
from pathlib import Path
import requests
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

URL = "https://sabarimalaonline.org/"
KEYWORDS = ["January", "february", "kumbham", "feb 2027", "february 2027"]
EXPECTED_PORTAL_MARKERS = ["sabarimala", "virtual-q"]
CHALLENGE_INDICATORS = [
    "access denied",
    "request unsuccessful",
    "attention required",
    "cf-browser-verification",
    "just a moment...",
    "enable javascript and cookies",
    "captcha",
    "bot detection",
    "incident id",
    "waf",
    "forbidden",
    "403 forbidden",
    "405 not allowed",
]

STATE_FILE = Path("block_state.json")

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]


def send_telegram_alert(message: str) -> None:
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        resp = requests.post(
            api_url,
            json={"chat_id": CHAT_ID, "text": message, "disable_web_page_preview": True},
            timeout=15,
        )
        resp.raise_for_status()
    except Exception as exc:
        print(f"Failed to send Telegram alert: {exc}")


def load_previous_block_reason() -> str | None:
    if not STATE_FILE.exists():
        return None
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return data.get("block_reason")
    except Exception:
        return None


def save_block_reason(reason: str | None) -> None:
    STATE_FILE.write_text(
        json.dumps({"block_reason": reason}, indent=2),
        encoding="utf-8",
    )


def inspect_portal() -> tuple[str | None, str]:
    """
    Returns (block_reason, page_text).
    If block_reason is None, the page loaded as expected.
    """
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
                ),
                ignore_https_errors=True,
            )
            page = context.new_page()
            response = page.goto(URL, wait_until="domcontentloaded", timeout=45000)

            try:
                page.wait_for_load_state("networkidle", timeout=15000)
            except PlaywrightTimeoutError:
                pass

            page.wait_for_timeout(3000)

            status = response.status if response else None
            page_text = page.inner_text("body")
            html_lower = page.content().lower()
            browser.close()

    except PlaywrightTimeoutError:
        return "Navigation timed out while loading the portal.", ""
    except Exception as exc:
        return f"Browser/network error while loading portal: {exc}", ""

    text_lower = page_text.lower()

    if status is not None and status >= 400:
        return f"HTTP status {status} returned by server/WAF.", page_text

    matched_challenges = [
        phrase for phrase in CHALLENGE_INDICATORS if phrase in text_lower or phrase in html_lower
    ]
    if matched_challenges:
        return (
            f"Challenge/block indicators detected: {', '.join(matched_challenges[:4])}.",
            page_text,
        )

    if len(text_lower.strip()) < 100:
        return "Page rendered unusually short text (possible blank/challenge screen).", page_text

    has_expected_marker = any(marker in text_lower for marker in EXPECTED_PORTAL_MARKERS)
    if not has_expected_marker:
        return (
            "Expected portal text ('Sabarimala' / 'Virtual-Q') missing from rendered page.",
            page_text,
        )

    return None, page_text


def check_portal() -> None:
    prev_reason = load_previous_block_reason()
    block_reason, page_text = inspect_portal()

    if block_reason:
        save_block_reason(block_reason)
        if block_reason != prev_reason:
            send_telegram_alert(
                f"Sabarimala Monitor Block/Issue Alert!\n"
                f"Reason: {block_reason}\n"
                f"Portal: {URL}"
            )
        print(f"Blocked or unexpected page: {block_reason}")
        return

    # Page looks healthy; if it was previously blocked, notify recovery
    if prev_reason is not None:
        save_block_reason(None)
        send_telegram_alert(
            f"Sabarimala Monitor Recovered!\n"
            f"Previous issue ({prev_reason}) appears resolved.\n"
            f"Portal: {URL}"
        )
        print("Recovered from previous block.")

    normalized_text = " ".join(page_text.lower().split())
    matched = [kw for kw in KEYWORDS if kw in normalized_text]
    if matched:
        send_telegram_alert(
            f"Sabarimala Update Detected!\n"
            f"Matched keywords: {', '.join(matched)}\n"
            f"Check portal immediately: {URL}"
        )
        print(f"Alert sent. Matched: {matched}")
    else:
        print("Page loaded normally. No February/Kumbham booking update yet.")


if __name__ == "__main__":
    check_portal()