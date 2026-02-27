#!/usr/bin/env python3
from __future__ import annotations

"""
Telegram bot @Metaratings_editor_bot: эксклюзивы Metaratings (RU, MMA, Киберспорт).
При /start пользователь выбирает поток (RU / MMA / Киберспорт), затем — последние N, за день или подписку на новые.
Подписка и last_seen_id хранятся по каждому источнику. Рассылка 21:30 (send_daily_digest) — только RU.
Запуск: python3 bot_telegram.py (long polling). TELEGRAM_BOT_TOKEN в .env.
"""

import json
import os
import sys
import threading
import time
import urllib.parse
import urllib.request
import urllib.error
from datetime import datetime
from typing import Optional, Union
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
POLL_STATE_FILE = os.path.join(SCRIPT_DIR, "poll_state.json")
NOTIFY_CHECK_INTERVAL_SEC = 300  # 5 минут
NOTIFY_FETCH_COUNT = 15  # сколько последних смотреть при проверке новых
MOSCOW = ZoneInfo("Europe/Moscow")

# Источники для меню (ru, mma, cyber). Региональные боты могут иметь один источник в .env.
BOT_SOURCE_IDS = ["ru", "mma", "cyber"]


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


class TelegramApiError(RuntimeError):
    def __init__(self, message: str, response: Optional[dict] = None, http_status: Optional[int] = None):
        super().__init__(message)
        self.response = response
        self.http_status = http_status


def _read_json_response(resp) -> dict:
    raw = resp.read().decode("utf-8", errors="replace")
    try:
        return json.loads(raw)
    except Exception as e:
        raise TelegramApiError(f"Invalid JSON response: {e}. Body: {raw[:500]}") from e


def api(token: str, method: str, data: dict, *, timeout: int = 30, retries: int = 3) -> dict:
    url = TELEGRAM_API.format(token=token, method=method)
    body = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    last_err: Optional[Exception] = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                payload = _read_json_response(resp)
        except urllib.error.HTTPError as e:
            http_status = getattr(e, "code", None)
            try:
                payload = _read_json_response(e)
            except Exception as e2:
                last_err = TelegramApiError(f"HTTP error {http_status}: {e2}", http_status=http_status)
                time.sleep(1 + attempt)
                continue
        except Exception as e:
            last_err = e
            time.sleep(1 + attempt)
            continue

        if payload.get("ok"):
            return payload

        err_code = payload.get("error_code")
        desc = payload.get("description") or "Telegram API error"

        if err_code == 429:
            retry_after = None
            params = payload.get("parameters") or {}
            if isinstance(params, dict):
                retry_after = params.get("retry_after")
            try:
                retry_after = int(retry_after) if retry_after is not None else None
            except Exception:
                retry_after = None
            time.sleep((retry_after or 1) + attempt)
            last_err = TelegramApiError(desc, response=payload)
            continue

        if err_code in (500, 502, 503, 504):
            time.sleep(1 + attempt)
            last_err = TelegramApiError(desc, response=payload)
            continue

        raise TelegramApiError(desc, response=payload)

    raise TelegramApiError(f"Telegram API failed after {retries} retries: {last_err}") from last_err


def send_message(
    token: str,
    chat_id: Union[int, str],
    text: str,
    parse_mode: str = "HTML",
    reply_markup: Optional[dict] = None,
) -> None:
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
    for i, part in enumerate(parts):
        payload = {
            "chat_id": chat_id,
            "text": part,
            "parse_mode": parse_mode,
            "disable_web_page_preview": True,
        }
        if reply_markup is not None and i == 0:
            payload["reply_markup"] = json.dumps(reply_markup)
        api(token, "sendMessage", payload)


def _escape_html(s: str) -> str:
    if not s:
        return ""
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_exclusives_message(
    items: list[dict],
    base_url: Optional[str] = None,
    source_label: Optional[str] = None,
) -> str:
    base = base_url or fetch_news.BASE_URL
    header = "<b>Эксклюзивы Metaratings</b>"
    if source_label:
        header += f" — {_escape_html(source_label)}"
    lines = [header + "\n"]
    for it in items:
        title = _escape_html((it.get("name") or "").strip())
        path = (it.get("url") or "").strip()
        link = base + path if path.startswith("/") else path
        lines.append(f"• {title}\n{link}\n")
    return "\n".join(lines)


def build_single_exclusive_message(
    item: dict,
    base_url: Optional[str] = None,
    source_label: Optional[str] = None,
) -> str:
    base = base_url or fetch_news.BASE_URL
    title = _escape_html((item.get("name") or "").strip())
    path = (item.get("url") or "").strip()
    link = base + path if path.startswith("/") else path
    prefix = f"[{_escape_html(source_label)}] " if source_label else ""
    return f"<b>{prefix}Новый эксклюзив</b>\n\n• {title}\n{link}"


def _default_sources_state() -> dict:
    """Состояние подписок по источникам (ru, mma, cyber)."""
    return {
        sid: {"last_seen_id": None, "subscribers": []}
        for sid in BOT_SOURCE_IDS
    }


def load_notify_state() -> dict:
    if not os.path.isfile(NOTIFY_STATE_FILE):
        return {"sources": _default_sources_state()}
    try:
        with open(NOTIFY_STATE_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return {"sources": _default_sources_state()}
    if "sources" in data and isinstance(data["sources"], dict):
        return data
    # Миграция старого формата: один список подписчиков и last_seen_id = RU.
    sources = _default_sources_state()
    old_subs = data.get("subscribers") or []
    old_last = data.get("last_seen_id")
    if old_subs or old_last is not None:
        sources["ru"] = {"last_seen_id": old_last, "subscribers": list(old_subs)}
    return {"sources": sources}


def save_notify_state(state: dict) -> None:
    with open(NOTIFY_STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def add_subscriber(chat_id: int, source_id: str) -> bool:
    state = load_notify_state()
    sources = state.get("sources") or _default_sources_state()
    if source_id not in sources:
        sources[source_id] = {"last_seen_id": None, "subscribers": []}
    subs = sources[source_id].get("subscribers") or []
    if chat_id in subs:
        return False
    subs.append(chat_id)
    sources[source_id]["subscribers"] = subs
    state["sources"] = sources
    save_notify_state(state)
    return True


def remove_subscriber(chat_id: int, source_id: str) -> bool:
    state = load_notify_state()
    sources = state.get("sources") or _default_sources_state()
    if source_id not in sources:
        return False
    subs = sources[source_id].get("subscribers") or []
    if chat_id not in subs:
        return False
    sources[source_id]["subscribers"] = [c for c in subs if c != chat_id]
    state["sources"] = sources
    save_notify_state(state)
    return True


def get_source_ids_for_bot() -> list[str]:
    """Источники RU-сегмента: RU, MMA, Киберспорт. Региональные боты — отдельно позже."""
    return BOT_SOURCE_IDS


def keyboard_choose_source() -> dict:
    """Inline-клавиатура: выбор потока RU / MMA / Киберспорт."""
    source_ids = get_source_ids_for_bot()
    sources = fetch_news.load_sources()
    row = []
    for sid in source_ids:
        src = sources.get(sid)
        if not src:
            continue
        label = src.get("label") or sid.upper()
        row.append({"text": label, "callback_data": f"src:{sid}"})
    return {"inline_keyboard": [row] if row else []}


def keyboard_actions(source_id: str) -> dict:
    """Inline-клавиатура после выбора источника: 5, 10, за день, подписка, другой поток."""
    row1 = [
        {"text": "Последние 5", "callback_data": f"excl:{source_id}:5"},
        {"text": "Последние 10", "callback_data": f"excl:{source_id}:10"},
    ]
    row2 = [
        {"text": "За сегодня", "callback_data": f"day:{source_id}"},
    ]
    row3 = [
        {"text": "Подписаться на новые", "callback_data": f"sub:{source_id}"},
        {"text": "Отписаться", "callback_data": f"unsub:{source_id}"},
    ]
    row4 = [{"text": "Другой поток", "callback_data": "back"}]
    return {"inline_keyboard": [row1, row2, row3, row4]}


def check_and_send_new_exclusives(token: str) -> None:
    state = load_notify_state()
    sources_state = state.get("sources") or _default_sources_state()
    sources_config = fetch_news.load_sources()
    for source_id in get_source_ids_for_bot():
        src_config = sources_config.get(source_id)
        if not src_config:
            continue
        src_state = sources_state.get(source_id) or {"last_seen_id": None, "subscribers": []}
        subscribers = src_state.get("subscribers") or []
        if not subscribers:
            continue
        try:
            items = fetch_news.fetch_news(NOTIFY_FETCH_COUNT, source_id)
        except Exception:
            continue
        if not items:
            continue
        last_seen = src_state.get("last_seen_id")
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
        base_url = src_config.get("base_url") or fetch_news.BASE_URL
        label = src_config.get("label") or source_id.upper()
        if last_seen is None:
            sources_state[source_id] = {**src_state, "last_seen_id": str(items[0].get("id") or "")}
            state["sources"] = sources_state
            save_notify_state(state)
            continue
        for it in reversed(new_items):
            text = build_single_exclusive_message(it, base_url=base_url, source_label=label)
            for chat_id in subscribers:
                try:
                    send_message(token, chat_id, text)
                except Exception:
                    pass
        if new_items:
            eid = new_items[0].get("id")
            if eid is not None:
                sources_state[source_id] = {**src_state, "last_seen_id": str(eid)}
                state["sources"] = sources_state
                save_notify_state(state)


def answer_cb(token: str, callback_query_id: str) -> None:
    try:
        api(token, "answerCallbackQuery", {"callback_query_id": callback_query_id})
    except Exception:
        pass


def handle_callback(token: str, update: dict) -> bool:
    cb = update.get("callback_query") or {}
    callback_query_id = cb.get("callback_query_id")
    data = (cb.get("data") or "").strip()
    msg = cb.get("message") or {}
    chat = msg.get("chat") or {}
    chat_id = chat.get("id")
    if not data or not chat_id:
        return False
    source_ids = get_source_ids_for_bot()
    sources_config = fetch_news.load_sources()

    if data == "back":
        answer_cb(token, callback_query_id)
        send_message(
            token,
            chat_id,
            "Выберите поток новостей:",
            reply_markup=keyboard_choose_source(),
        )
        return True

    if data.startswith("src:"):
        sid = data[4:].strip()
        if sid not in source_ids:
            answer_cb(token, callback_query_id)
            return True
        src = sources_config.get(sid)
        label = (src or {}).get("label") or sid.upper()
        answer_cb(token, callback_query_id)
        send_message(
            token,
            chat_id,
            f"Выбран поток: <b>{_escape_html(label)}</b>. Что сделать?",
            reply_markup=keyboard_actions(sid),
        )
        return True

    if data.startswith("excl:") and data.count(":") >= 2:
        parts = data.split(":")
        sid, count_str = parts[1], parts[2]
        if sid not in source_ids:
            answer_cb(token, callback_query_id)
            return True
        try:
            n = int(count_str)
        except ValueError:
            n = 5
        n = max(1, min(n, MAX_EXCLUSIVES_PER_REQUEST))
        answer_cb(token, callback_query_id)
        try:
            items = fetch_news.fetch_news(n, sid)
        except Exception as e:
            send_message(token, chat_id, f"Ошибка при загрузке: {e}")
            return True
        src = sources_config.get(sid) or {}
        base_url = src.get("base_url")
        label = src.get("label")
        if not items:
            send_message(token, chat_id, "Пока нет эксклюзивов.")
        else:
            send_message(
                token,
                chat_id,
                build_exclusives_message(items, base_url=base_url, source_label=label),
            )
        return True

    if data.startswith("day:"):
        sid = data[4:].strip()
        if sid not in source_ids:
            answer_cb(token, callback_query_id)
            return True
        today = datetime.now(MOSCOW).strftime("%Y-%m-%d")
        answer_cb(token, callback_query_id)
        try:
            items = fetch_news.fetch_news_by_date(today, sid)
        except Exception as e:
            send_message(token, chat_id, f"Ошибка при загрузке: {e}")
            return True
        src = sources_config.get(sid) or {}
        base_url = src.get("base_url") or fetch_news.BASE_URL
        label = src.get("label") or sid.upper()
        if not items:
            send_message(token, chat_id, f"За сегодня ({today}) эксклюзивов пока нет.")
        else:
            header = f"<b>Эксклюзивы за сегодня ({today})</b> — {_escape_html(label)}\n\n"
            lines = [header]
            for it in items:
                title = _escape_html((it.get("name") or "").strip())
                path = (it.get("url") or "").strip()
                link = base_url + path if path.startswith("/") else path
                lines.append(f"• {title}\n{link}\n")
            send_message(token, chat_id, "\n".join(lines))
        return True

    if data.startswith("sub:"):
        sid = data[4:].strip()
        if sid not in source_ids:
            answer_cb(token, callback_query_id)
            return True
        answer_cb(token, callback_query_id)
        label = (sources_config.get(sid) or {}).get("label") or sid.upper()
        if add_subscriber(chat_id, sid):
            send_message(
                token,
                chat_id,
                f"Готово. Буду присылать сюда каждый новый эксклюзив ({_escape_html(label)}).",
            )
        else:
            send_message(
                token,
                chat_id,
                f"Вы уже подписаны на новые эксклюзивы ({_escape_html(label)}).",
            )
        return True

    if data.startswith("unsub:"):
        sid = data[6:].strip()
        if sid not in source_ids:
            answer_cb(token, callback_query_id)
            return True
        answer_cb(token, callback_query_id)
        label = (sources_config.get(sid) or {}).get("label") or sid.upper()
        if remove_subscriber(chat_id, sid):
            send_message(
                token,
                chat_id,
                f"Вы отписаны от рассылки новых эксклюзивов ({_escape_html(label)}).",
            )
        else:
            send_message(
                token,
                chat_id,
                f"Вы и так не подписаны на рассылку ({_escape_html(label)}).",
            )
        return True

    answer_cb(token, callback_query_id)
    return False


def handle_update(token: str, update: dict) -> None:
    if update.get("callback_query"):
        if handle_callback(token, update):
            return
    msg = update.get("message") or {}
    chat = msg.get("chat") or {}
    chat_id = chat.get("id")
    text = (msg.get("text") or "").strip()
    if not chat_id:
        return
    if not text:
        return

    if text == "/start":
        send_message(
            token,
            chat_id,
            "Добрый день! Я присылаю эксклюзивные новости спорта с Metaratings (RU, MMA, Киберспорт).\n\n"
            "Сначала выберите поток новостей, затем — получить последние эксклюзивы или подписаться на новые.",
            reply_markup=keyboard_choose_source(),
        )
        return

    if text in ("/exclusives5", "/exclusives10", "/day", "/subscribe", "/unsubscribe") or text.startswith("/exclusives"):
        send_message(
            token,
            chat_id,
            "Сначала выберите поток новостей:",
            reply_markup=keyboard_choose_source(),
        )
        return


def load_poll_state() -> dict:
    if not os.path.isfile(POLL_STATE_FILE):
        return {"last_update_id": None}
    try:
        with open(POLL_STATE_FILE, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return {"last_update_id": None}
        return {"last_update_id": data.get("last_update_id")}
    except Exception:
        return {"last_update_id": None}


def save_poll_state(state: dict) -> None:
    with open(POLL_STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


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
    poll_state = load_poll_state()
    last_update_id = poll_state.get("last_update_id")
    try:
        last_update_id = int(last_update_id) if last_update_id is not None else None
    except Exception:
        last_update_id = None
    offset = (last_update_id + 1) if last_update_id is not None else 0
    print("Bot running (long polling + notify every %s min). Ctrl+C to stop." % (NOTIFY_CHECK_INTERVAL_SEC // 60))
    while True:
        try:
            data = api(token, "getUpdates", {"offset": offset, "timeout": 30}, timeout=35)
            result = data.get("result") or []
            for upd in result:
                upd_id = upd.get("update_id", 0)
                offset = max(offset, upd_id + 1)
                if upd_id:
                    save_poll_state({"last_update_id": upd_id})
                try:
                    handle_update(token, upd)
                except Exception as e:
                    print("Handle update error:", e, file=sys.stderr)
        except KeyboardInterrupt:
            break
        except TelegramApiError as e:
            print("Telegram API error:", e, file=sys.stderr)
            time.sleep(2)
        except Exception as e:
            print("Poll error:", e, file=sys.stderr)
            time.sleep(2)


if __name__ == "__main__":
    main()
