# Скрипты: новости Metaratings

Скрипты для регулярного получения **эксклюзивных новостей спорта** с metaratings.ru (раздел [Эксклюзивы](https://metaratings.ru/news/eksklyuzivy/)).

## Источники

- **GraphQL** — запрос к `https://metaratings.ru/graphql` с параметром `exclusive: true`; отдаёт только новости из раздела эксклюзивов (заголовок + ссылка).
- **RSS** — `https://metaratings.ru/rss/news/` на момент настройки защищён антиботом, в скрипте используется GraphQL.

## Использование

### fetch_news.py

Получает последние N **эксклюзивных** новостей через GraphQL и выводит их в виде «заголовок» и «ссылка» по очереди (без JSON).

Требования: Python 3.9+ (только стандартная библиотека).

```bash
# из корня workspace
python3 shared-docs/scripts/metaratings-news/fetch_news.py

# последние 5 новостей
python3 shared-docs/scripts/metaratings-news/fetch_news.py --count 5
```

Вывод — простой текст, по две строки на новость: сначала заголовок, затем ссылка.

### send_to_telegram.py

Забирает последние N эксклюзивов и отправляет их одним (или несколькими) сообщением в Telegram через бота.

**Настройка бота:**

1. Токен бота: для [@Metaratings_editor_bot](https://t.me/Metaratings_editor_bot) возьмите токен у владельца бота или в [@BotFather](https://t.me/BotFather) (команда `/mybots` → выберите бота → API Token). Вид токена: `123456789:ABCdefGHI...`.
2. Узнайте **chat_id** получателя:
   - Для личных сообщений: напишите боту любое сообщение, затем откройте в браузере `https://api.telegram.org/bot<ВАШ_ТОКЕН>/getUpdates` — в ответе будет `"chat":{"id": 123456789}`.
   - Для канала: добавьте бота в канал как администратора; chat_id у каналов обычно вида `-1001234567890`.
3. Задайте переменные окружения одним из способов:
   - **Файл `.env`** в папке `shared-docs/scripts/metaratings-news/` (файл в `.gitignore`, в репозиторий не попадёт):
     ```
     TELEGRAM_BOT_TOKEN=123456789:ABCdef...
     TELEGRAM_CHAT_ID=123456789
     ```
   - Или экспорт в терминале перед запуском:
     ```bash
     export TELEGRAM_BOT_TOKEN="123456789:ABC..."
     export TELEGRAM_CHAT_ID="123456789"
     ```

**Запуск:**

```bash
# отправить 10 последних эксклюзивов в Telegram
python3 shared-docs/scripts/metaratings-news/send_to_telegram.py

# отправить 5 новостей
python3 shared-docs/scripts/metaratings-news/send_to_telegram.py --count 5

# только посмотреть текст, не отправлять
python3 shared-docs/scripts/metaratings-news/send_to_telegram.py --dry-run
```

### bot_telegram.py — бот по запросу

Используется бот **[@Metaratings_editor_bot](https://t.me/Metaratings_editor_bot)**. Текущий функционал бота переопределён: бот отвечает только на команды ниже и отправляет эксклюзивы Metaratings.

**Команды (предустановленные в меню бота):**
- `/start` — приветствие и описание возможностей.
- `/exclusives5` — последние 5 эксклюзивов.
- `/exclusives10` — последние 10 эксклюзивов.
- `/day` — все эксклюзивы за сегодня (по Москве).
- `/subscribe` — присылать сюда каждый новый эксклюзив (проверка раз в 5 мин).
- `/unsubscribe` — отписаться от рассылки новых эксклюзивов.

Дополнительно: `/exclusives` и `/exclusives N` (любое число от 1 до 100) по-прежнему работают.

**Онбординг (описание и меню в BotFather):** текст для /setdescription и список для /setcommands — в файле **bot-onboarding.md**.

**Запуск:** в `.env` или окружении задаётся токен именно этого бота — `TELEGRAM_BOT_TOKEN`. Бот работает в режиме long polling (процесс должен быть запущен постоянно).

```bash
# запустить бота (держать процесс запущенным)
python3 shared-docs/scripts/metaratings-news/bot_telegram.py
```

Пользователи пишут [@Metaratings_editor_bot](https://t.me/Metaratings_editor_bot) в личку или в чат, где бот добавлен; ответ приходит в тот же чат.

### send_daily_digest.py — ежедневная подборка в 21:30

Отправляет **один раз в день** сообщение с текстом:

«Добрый вечер, коллеги! Подборка наших эксклюзивов по итогам дня:» и списком всех эксклюзивов за этот календарный день (заголовок + ссылка). День считается по московскому времени.

**Нужны:** `TELEGRAM_BOT_TOKEN` и `TELEGRAM_CHAT_ID` (чат или канал, куда слать подборку).

```bash
# разовая отправка (например, для проверки)
python3 shared-docs/scripts/metaratings-news/send_daily_digest.py

# только посмотреть, что ушло бы (не отправлять)
python3 shared-docs/scripts/metaratings-news/send_daily_digest.py --dry-run
```

**Автоматически в 21:30 по Москве** — добавьте в cron (сервер должен быть с московским временем или подставьте свой путь):

```cron
30 21 * * * cd /path/to/workspace && python3 shared-docs/scripts/metaratings-news/send_daily_digest.py
```

Если эксклюзивов за день не было, бот отправит сообщение с текстом «За сегодня эксклюзивов не было.»

---

## Деплой бота (24/7)

Чтобы бот не отключался при выключении вашего компьютера, его нужно запускать на **сервере**, который работает постоянно (VPS, облачный сервер, корпоративный сервер).

### Вариант 1: VPS + systemd (рекомендуется)

1. **Арендуйте VPS** (Linux) — подойдёт любой с Python 3.9+ (например, Timeweb, Selectel, DigitalOcean, любой другой).
2. **Скопируйте на сервер** папку со скриптами и `.env`:
   - либо клонируйте весь репозиторий: `git clone ...`,
   - либо скопируйте только `shared-docs/scripts/metaratings-news/` и положите туда `.env` с `TELEGRAM_BOT_TOKEN` (и при необходимости `TELEGRAM_CHAT_ID`).
3. **Установите systemd-сервис** (подставьте свой путь и пользователя). В файле `metaratings-editor-bot.service` замените:
   - `REPLACE_USER` — пользователь Linux, под которым запускать бота (например, `deploy` или ваш логин);
   - `REPLACE_PATH_TO_METARATINGS_NEWS` — полный путь к папке с `bot_telegram.py` и `.env` (например, `/home/deploy/metaratings-news`).

   ```bash
   sudo cp metaratings-editor-bot.service /etc/systemd/system/
   sudo nano /etc/systemd/system/metaratings-editor-bot.service
   sudo systemctl daemon-reload
   sudo systemctl enable metaratings-editor-bot
   sudo systemctl start metaratings-editor-bot
   sudo systemctl status metaratings-editor-bot
   ```

   Дальше бот будет стартовать при перезагрузке сервера и перезапускаться при падении. Логи: `journalctl -u metaratings-editor-bot -f`.

4. **Ежедневная рассылка в 21:30** на том же сервере — добавьте в crontab пользователя, под которым крутится бот:
   ```bash
   crontab -e
   # строка (подставьте путь):
   30 21 * * * cd /home/USER/metaratings-news && python3 send_daily_digest.py
   ```
   Убедитесь, что на сервере установлена таймзона Europe/Moscow или задайте в cron время в UTC (21:30 МСК = 18:30 UTC): `30 18 * * * ...` при TZ=UTC.

### Вариант 2: PaaS (Railway, Render, Fly.io и т.п.)

Залейте проект в сервис, укажите команду запуска: `python3 bot_telegram.py`. Убедитесь, что сервис не «засыпает» и процесс работает постоянно (long polling). Добавьте переменные окружения `TELEGRAM_BOT_TOKEN` и при необходимости `TELEGRAM_CHAT_ID` в настройках приложения. Ежедневную рассылку можно повесить на встроенный cron/scheduler, если он есть, или на отдельный one-off job в 21:30.

---

**Итого:** для «по запросу» запускаете `bot_telegram.py` на сервере (через systemd или PaaS); для ежедневной рассылки в 21:30 настраиваете cron на `send_daily_digest.py`.

Последнее обновление: 2026-02-26.
