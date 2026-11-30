import os
import requests
from playwright.sync_api import sync_playwright

URL = "https://sabarimalaonline.org/"
KEYWORDS = ["february", "kumbham", "feb 2027", "february 2027"]

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]


def send_telegram_alert(message: str) -> None:
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(
        api_url,
        json={"chat_id": CHAT_ID, "text": message, "disable_web_page_preview": True},
        timeout=15,
    )


def check_portal() -> None:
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
        page.goto(URL, wait_until="networkidle", timeout=45000)
        page.wait_for_timeout(3000)  # Let any JS banners/marquees render

        page_text = page.inner_text("body").lower()
        browser.close()

    matched = [kw for kw in KEYWORDS if kw in page_text]
    if matched:
        send_telegram_alert(
            f"Sabarimala Update Detected!\n"
            f"Matched keywords: {', '.join(matched)}\n"
            f"Check portal immediately: {URL}"
        )
        print(f"Alert sent. Matched: {matched}")
    else:
        print("Page loaded successfully. No February/Kumbham booking update yet.")


if __name__ == "__main__":
    check_portal()