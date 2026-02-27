#!/usr/bin/env python3
"""
Ежедневная рассылка эксклюзивов за календарный день (только RU-сайт).
Текст: «Добрый вечер, коллеги! Подборка наших эксклюзивов по итогам дня:» + список (заголовок + ссылка).
Запуск по cron в 21:30 (Москва): 30 21 * * * .../send_daily_digest.py
Нужны TELEGRAM_BOT_TOKEN и TELEGRAM_CHAT_ID в .env или окружении.
"""

import os
import sys
from zoneinfo import ZoneInfo

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

import fetch_news

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"
MAX_MESSAGE_LENGTH = 4096
ENV_FILE = os.path.join(SCRIPT_DIR, ".env")
MOSCOW = ZoneInfo("Europe/Moscow")
GREETING = (
    "Добрый вечер, коллеги! Подборка наших эксклюзивов по итогам дня:\n\n"
)


def load_env():
    if not os.path.isfile(ENV_FILE):
        return
    with open(ENV_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, _, v = line.partition("=")
                k, v = k.strip(), v.strip().strip("'\"").strip()
                if k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
                    os.environ.setdefault(k, v)


def today_moscow() -> str:
    from datetime import datetime
    return datetime.now(MOSCOW).strftime("%Y-%m-%d")


def _escape_html(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_message(items: list[dict]) -> list[str]:
    src = fetch_news.get_source("ru")
    base = (src or {}).get("base_url") or fetch_news.BASE_URL
    chunks = []
    current = GREETING
    for it in items:
        title = _escape_html((it.get("name") or "").strip())
        path = (it.get("url") or "").strip()
        link = base + path if path.startswith("/") else path
        line = f"• {title}\n{link}\n\n"
        if len(current) + len(line) > MAX_MESSAGE_LENGTH and current.strip():
            chunks.append(current.strip())
            current = line
        else:
            current += line
    if current.strip():
        chunks.append(current.strip())
    return chunks


def send_telegram(token: str, chat_id: str, text: str) -> None:
    import urllib.parse
    import urllib.request
    url = TELEGRAM_API.format(token=token)
    data = urllib.parse.urlencode(
        {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    ).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    with urllib.request.urlopen(req, timeout=15) as resp:
        if resp.status != 200:
            raise RuntimeError(f"Telegram API {resp.status}: {resp.read()}")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Daily exclusives digest (21:30).")
    parser.add_argument("--dry-run", action="store_true", help="Only fetch and print, do not send.")
    args = parser.parse_args()

    load_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not args.dry_run and (not token or not chat_id):
        print(
            "Error: set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env or environment.",
            file=sys.stderr,
        )
        sys.exit(1)
    date_str = today_moscow()
    try:
        items = fetch_news.fetch_news_by_date(date_str, source_id="ru")
    except Exception as e:
        print(f"Error fetching exclusives: {e}", file=sys.stderr)
        sys.exit(1)
    if not items:
        if args.dry_run:
            print("No exclusives for today.")
            return
        send_telegram(
            token,
            chat_id,
            GREETING + "За сегодня эксклюзивов не было.",
        )
        print("No exclusives for today, sent empty digest.")
        return
    if args.dry_run:
        print(f"Would send {len(items)} exclusives for {date_str}.")
        for part in build_message(items):
            print("---")
            print(part[:500] + "..." if len(part) > 500 else part)
        return
    for text in build_message(items):
        try:
            send_telegram(token, chat_id, text)
        except Exception as e:
            print(f"Error sending: {e}", file=sys.stderr)
            sys.exit(1)
    print(f"Sent daily digest: {len(items)} exclusives for {date_str}.")


if __name__ == "__main__":
    main()
