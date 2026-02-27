#!/usr/bin/env python3
"""
Fetch latest Metaratings exclusives and send them to a Telegram chat via a bot.
Requires: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in environment (or .env file).
Usage: python3 send_to_telegram.py [--count N] [--dry-run]
"""

import argparse
import os
import subprocess
import sys
import urllib.parse
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FETCH_SCRIPT = os.path.join(SCRIPT_DIR, "fetch_news.py")
TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"
MAX_MESSAGE_LENGTH = 4096
ENV_FILE = os.path.join(SCRIPT_DIR, ".env")


def load_env():
    """Load TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID from .env if present."""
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


def get_items(count: int) -> list[tuple[str, str]]:
    """Return list of (title, url) from fetch_news.py output."""
    result = subprocess.run(
        [sys.executable, FETCH_SCRIPT, "--count", str(count)],
        capture_output=True,
        text=True,
        timeout=30,
        cwd=SCRIPT_DIR,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr or "fetch_news.py failed")
    lines = (result.stdout or "").strip().split("\n")
    items = []
    i = 0
    while i + 1 < len(lines):
        title, url = lines[i].strip(), lines[i + 1].strip()
        if title and url:
            items.append((title, url))
        i += 2
    return items


def build_message(items: list[tuple[str, str]], header: str = "Эксклюзивы Metaratings") -> list[str]:
    """Build one or more Telegram messages (each under 4096 chars)."""
    def _escape_html(s: str) -> str:
        if not s:
            return ""
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    chunks = []
    current = f"<b>{header}</b>\n\n"
    for title, url in items:
        safe_title = _escape_html(title)
        line = f"• {safe_title}\n{url}\n\n"
        if len(current) + len(line) > MAX_MESSAGE_LENGTH and current.strip():
            chunks.append(current.strip())
            current = line
        else:
            current += line
    if current.strip():
        chunks.append(current.strip())
    return chunks


def send_telegram(token: str, chat_id: str, text: str, parse_mode: str = "HTML") -> None:
    url = TELEGRAM_API.format(token=token)
    data = urllib.parse.urlencode(
        {"chat_id": chat_id, "text": text, "parse_mode": parse_mode}
    ).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    with urllib.request.urlopen(req, timeout=15) as resp:
        if resp.status != 200:
            raise RuntimeError(f"Telegram API returned {resp.status}: {resp.read()}")


def main():
    parser = argparse.ArgumentParser(
        description="Send latest Metaratings exclusives to Telegram."
    )
    parser.add_argument(
        "-n",
        "--count",
        type=int,
        default=10,
        metavar="N",
        help="Number of news items (default: 10)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only fetch and print message, do not send",
    )
    args = parser.parse_args()

    load_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

    if not args.dry_run and (not token or not chat_id):
        print(
            "Error: set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in environment.",
            file=sys.stderr,
        )
        print(
            "Example: export TELEGRAM_BOT_TOKEN=123:ABC... TELEGRAM_CHAT_ID=-100...",
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        items = get_items(args.count)
    except Exception as e:
        print(f"Error fetching news: {e}", file=sys.stderr)
        sys.exit(1)

    if not items:
        print("No news to send.", file=sys.stderr)
        sys.exit(0)

    messages = build_message(items)
    if args.dry_run:
        for i, msg in enumerate(messages):
            print(f"--- Message {i + 1} ---")
            print(msg)
        print("\n(Dry run: not sent to Telegram)")
        return

    for text in messages:
        try:
            send_telegram(token, chat_id, text)
        except Exception as e:
            print(f"Error sending to Telegram: {e}", file=sys.stderr)
            sys.exit(1)
    print(f"Sent {len(items)} exclusives to Telegram.")


if __name__ == "__main__":
    main()
