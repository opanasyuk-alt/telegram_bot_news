#!/usr/bin/env python3
"""
Telegram bot @Metaratings_editor_bot: по запросу отправляет эксклюзивы Metaratings.
Команды: /exclusives [N], /subscribe, /unsubscribe (присылать каждый новый эксклюзив).
Запуск: python3 bot_telegram.py (long polling). TELEGRAM_BOT_TOKEN = токен @Metaratings_editor_bot в .env.
"""

import json
import os
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import fetch_news

TELEGRAM_API = "https://api.telegram.org/bot{token}/{method}"
MAX_MESSAGE_LENGTH = 4096
MAX_EXCLUSIVES_PER_REQUEST = 100
DEFAULT_COUNT = 10
ENV_FILE = os.path.join(SCRIPT_DIR, ".env")
NOTIFY_STATE_FILE = os.path.join(SCRIPT_DIR, "notify_state.json")
NOTIFY_CHECK_INTERVAL_SEC = 300  # 5 минут
NOTIFY_FETCH_COUNT = 15  # сколько последних смотреть при проверке новых
MOSCOW = ZoneInfo("Europe/Moscow")


def load_env():
    if not os.path.isfile(ENV_FILE):
        return
    with open(ENV_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, _, v = line.partition("=")
                k, v = k.strip(), v.strip().strip("'\"").strip()
                if k == "TELEGRAM_BOT_TOKEN":
                    os.environ.setdefault(k, v)


def api(token: str, method: str, data: dict) -> dict:
    url = TELEGRAM_API.format(token=token, method=method)
    body = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode()


def send_message(token: str, chat_id: str, text: str, parse_mode: str = "HTML") -> None:
    parts = []
    current = ""
    for line in (text + "\n").split("\n"):
        if len(current) + len(line) + 1 > MAX_MESSAGE_LENGTH and current:
            parts.append(current.strip())
            current = line + "\n"
        else:
            current += line + "\n"
    if current.strip():
        parts.append(current.strip())
    for part in parts:
        api(
            token,
            "sendMessage",
            {"chat_id": chat_id, "text": part, "parse_mode": parse_mode},
        )


def _escape_html(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_exclusives_message(items: list[dict]) -> str:
    base = fetch_news.BASE_URL
    lines = ["<b>Эксклюзивы Metaratings</b>\n"]
    for it in items:
        title = _escape_html((it.get("name") or "").strip())
        path = (it.get("url") or "").strip()
        link = base + path if path.startswith("/") else path
        lines.append(f"• {title}\n{link}\n")
    return "\n".join(lines)


def build_single_exclusive_message(item: dict) -> str:
    base = fetch_news.BASE_URL
    title = _escape_html((item.get("name") or "").strip())
    path = (item.get("url") or "").strip()
    link = base + path if path.startswith("/") else path
    return f"<b>Новый эксклюзив</b>\n\n• {title}\n{link}"


def load_notify_state() -> dict:
    if not os.path.isfile(NOTIFY_STATE_FILE):
        return {"last_seen_id": None, "subscribers": []}
    try:
        with open(NOTIFY_STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"last_seen_id": None, "subscribers": []}


def save_notify_state(state: dict) -> None:
    with open(NOTIFY_STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def add_subscriber(chat_id: int) -> bool:
    state = load_notify_state()
    subs = state.get("subscribers") or []
    if chat_id in subs:
        return False
    subs.append(chat_id)
    state["subscribers"] = subs
    save_notify_state(state)
    return True


def remove_subscriber(chat_id: int) -> bool:
    state = load_notify_state()
    subs = state.get("subscribers") or []
    if chat_id not in subs:
        return False
    state["subscribers"] = [c for c in subs if c != chat_id]
    save_notify_state(state)
    return True


def check_and_send_new_exclusives(token: str) -> None:
    state = load_notify_state()
    subscribers = state.get("subscribers") or []
    if not subscribers:
        return
    try:
        items = fetch_news.fetch_news(NOTIFY_FETCH_COUNT)
    except Exception:
        return
    if not items:
        return
    last_seen = state.get("last_seen_id")
    new_items = []
    for it in items:
        eid = it.get("id")
        if eid is None:
            continue
        eid_str = str(eid)
        if last_seen is None:
            break
        if eid_str == last_seen:
            break
        new_items.append(it)
    if last_seen is None:
        save_notify_state({**state, "last_seen_id": str(items[0].get("id") or "")})
        return
    for it in reversed(new_items):
        text = build_single_exclusive_message(it)
        for chat_id in subscribers:
            try:
                send_message(token, chat_id, text)
            except Exception:
                pass
    if new_items:
        eid = new_items[0].get("id")
        if eid is not None:
            save_notify_state({**state, "last_seen_id": str(eid)})


def handle_update(token: str, update: dict) -> None:
    msg = update.get("message") or {}
    chat = msg.get("chat") or {}
    chat_id = chat.get("id")
    text = (msg.get("text") or "").strip()
    if not text or not chat_id:
        return
    if text == "/start":
        send_message(
            token,
            chat_id,
            "Добрый день! Я присылаю эксклюзивные новости спорта с Metaratings.ru.\n\n"
            "<b>Быстрые команды (есть в меню):</b>\n"
            "• /exclusives5 — последние 5 эксклюзивов\n"
            "• /exclusives10 — последние 10 эксклюзивов\n"
            "• /day — все эксклюзивы за сегодня\n\n"
            "<b>Рассылка:</b>\n"
            "• /subscribe — присылать сюда каждый новый эксклюзив (проверка раз в 5 мин)\n"
            "• /unsubscribe — отписаться от рассылки\n\n"
            "Можно также написать /exclusives N (например, /exclusives 20) для любого количества.",
        )
        return
    if text == "/subscribe":
        if add_subscriber(chat_id):
            send_message(token, chat_id, "Готово. Буду присылать сюда каждый новый эксклюзив.")
        else:
            send_message(token, chat_id, "Вы уже подписаны на новые эксклюзивы.")
        return
    if text == "/unsubscribe":
        if remove_subscriber(chat_id):
            send_message(token, chat_id, "Вы отписаны от рассылки новых эксклюзивов.")
        else:
            send_message(token, chat_id, "Вы и так не подписаны.")
        return
    if text == "/exclusives5":
        try:
            items = fetch_news.fetch_news(5)
        except Exception as e:
            send_message(token, chat_id, f"Ошибка при загрузке: {e}")
            return
        if not items:
            send_message(token, chat_id, "Пока нет эксклюзивов.")
            return
        send_message(token, chat_id, build_exclusives_message(items))
        return
    if text == "/exclusives10":
        try:
            items = fetch_news.fetch_news(10)
        except Exception as e:
            send_message(token, chat_id, f"Ошибка при загрузке: {e}")
            return
        if not items:
            send_message(token, chat_id, "Пока нет эксклюзивов.")
            return
        send_message(token, chat_id, build_exclusives_message(items))
        return
    if text == "/day":
        today = datetime.now(MOSCOW).strftime("%Y-%m-%d")
        try:
            items = fetch_news.fetch_news_by_date(today)
        except Exception as e:
            send_message(token, chat_id, f"Ошибка при загрузке: {e}")
            return
        if not items:
            send_message(token, chat_id, f"За сегодня ({today}) эксклюзивов пока нет.")
            return
        header = f"<b>Эксклюзивы за сегодня ({today})</b>\n\n"
        base = fetch_news.BASE_URL
        lines = [header]
        for it in items:
            title = _escape_html((it.get("name") or "").strip())
            path = (it.get("url") or "").strip()
            link = base + path if path.startswith("/") else path
            lines.append(f"• {title}\n{link}\n")
        send_message(token, chat_id, "\n".join(lines))
        return
    if text == "/exclusives" or text.startswith("/exclusives "):
        parts = text.split()
        if len(parts) == 1:
            n = DEFAULT_COUNT
        else:
            try:
                n = int(parts[1])
            except ValueError:
                send_message(token, chat_id, "Укажите число: /exclusives 10")
                return
        if n < 1:
            n = 1
        if n > MAX_EXCLUSIVES_PER_REQUEST:
            n = MAX_EXCLUSIVES_PER_REQUEST
        try:
            items = fetch_news.fetch_news(n)
        except Exception as e:
            send_message(token, chat_id, f"Ошибка при загрузке новостей: {e}")
            return
        if not items:
            send_message(token, chat_id, "Пока нет эксклюзивов.")
            return
        send_message(token, chat_id, build_exclusives_message(items))
        return


def notify_loop(token: str) -> None:
    while True:
        time.sleep(NOTIFY_CHECK_INTERVAL_SEC)
        try:
            check_and_send_new_exclusives(token)
        except Exception as e:
            print("Notify check error:", e, file=sys.stderr)


def main():
    load_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        print("Error: set TELEGRAM_BOT_TOKEN in .env or environment.", file=sys.stderr)
        sys.exit(1)
    th = threading.Thread(target=notify_loop, args=(token,), daemon=True)
    th.start()
    offset = 0
    print("Bot running (long polling + notify every %s min). Ctrl+C to stop." % (NOTIFY_CHECK_INTERVAL_SEC // 60))
    while True:
        try:
            raw = api(token, "getUpdates", {"offset": offset, "timeout": 30})
            data = json.loads(raw)
            if not data.get("ok"):
                print("getUpdates error:", data, file=sys.stderr)
                continue
            for upd in data.get("result") or []:
                offset = max(offset, upd.get("update_id", 0) + 1)
                try:
                    handle_update(token, upd)
                except Exception as e:
                    print("Handle update error:", e, file=sys.stderr)
        except KeyboardInterrupt:
            break
        except Exception as e:
            print("Poll error:", e, file=sys.stderr)


if __name__ == "__main__":
    main()
