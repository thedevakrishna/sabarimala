import os
import requests
import urllib3
from bs4 import BeautifulSoup

# Suppress SSL warnings common with Indian government/board portals
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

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
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
        )
    }
    response = requests.get(URL, headers=headers, timeout=20, verify=False)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    page_text = " ".join(soup.stripped_strings).lower()

    matched = [kw for kw in KEYWORDS if kw in page_text]
    if matched:
        send_telegram_alert(
            f"Sabarimala Update Detected!\n"
            f"Matched keywords: {', '.join(matched)}\n"
            f"Check portal immediately: {URL}"
        )
        print(f"Alert sent. Matched: {matched}")
    else:
        print("No February/Kumbham booking update yet.")


if __name__ == "__main__":
    check_portal()