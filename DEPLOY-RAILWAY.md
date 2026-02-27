# Деплой бота на Railway (просто и быстро)

Без своего сервера, без SSH.

**Папка бота в репозитории:** `internal/media/ai-first/projects/metaratings-news-bot` (репо — `internal/media/ai-first`).

---

## Коммит изменений и выкат

1. **Закоммитить и отправить в удалённый репозиторий** (из корня репо с ботом):
   ```bash
   cd internal/media/ai-first
   git status
   git add projects/metaratings-news-bot/
   git commit -m "Updated bot: RU/MMA/Cyber menu, sources config, per-source subscriptions"
   git push -u origin HEAD
   ```
   Если `main` защищена (protected branch), GitLab отклонит `git push origin main`. В таком случае пушь в свою ветку (команда выше) и создай Merge Request в `main`.

2. **Если Railway подключён к GitHub/GitLab:**
   - Обычно деплой запускается автоматически после `git push`.
   - В настройках сервиса Railway проверь **Root Directory**: должен указывать на папку с ботом, например `projects/metaratings-news-bot` (относительно корня репо).
   - Логи: дашборд Railway → Deployments → View Logs.

3. **Если деплой через Railway CLI** (без привязки репо) — см. вариант А ниже: после изменений снова выполни `railway up` из папки бота.

---

## Вариант А: без GitHub (деплой с компьютера через CLI)

Если подключать репозиторий к Railway нельзя (корпоративные ограничения, нет прав на репо и т.п.), можно выложить бота **напрямую с твоего компьютера** — Railway не получит доступ к GitHub.

1. **Создай проект в Railway вручную**
   - [railway.app](https://railway.app) → **New Project** → **Empty Project**.
   - В проекте: **Add Service** → **Empty Service** (или **Deploy from GitHub** не используй).

2. **Установи Railway CLI** (на Mac):
   ```bash
   brew install railway
   ```
   Или с [railway.app/help/cli](https://docs.railway.app/develop/cli).

3. **Залогинься и привяжи проект**
   ```bash
   cd internal/media/ai-first/projects/metaratings-news-bot
   railway login
   railway link
   ```
   По подсказкам выбери свой проект и сервис (или создай новый сервис при `link`).

4. **Добавь переменную с токеном** (один раз):
   ```bash
   railway variables set TELEGRAM_BOT_TOKEN=твой_токен_бота
   ```
   Или в браузере: проект → сервис → **Variables** → Add Variable.

5. **Задеплой с текущей папки**
   ```bash
   railway up
   ```
   Railway соберёт проект из файлов в папке бота и запустит `python3 bot_telegram.py`. Репозиторий не нужен.

Дальше логи и перезапуск — в дашборде Railway. При изменениях в коде снова запускай `railway up` из папки `projects/metaratings-news-bot`.

---

## Вариант Б: деплой из GitHub

## Шаг 1. Регистрация

1. Зайди на [railway.app](https://railway.app).
2. Нажми **Login** → войди через GitHub (удобнее всего) или Google.

## Шаг 2. Новый проект

1. **New Project**.
2. Выбери **Deploy from GitHub repo** (если можешь дать Railway доступ к репо).

**Если из GitHub:**  
- Подключи репозиторий, выбери репо с этим кодом.  
- В настройках деплоя укажи **Root Directory**: `projects/metaratings-news-bot` (относительно корня репо `internal/media/ai-first`).  
- Или подключи отдельный репо, в котором корень — папка бота — тогда Root Directory не нужен.

**Если Empty Project:**  
- В проекте нажми **Add Service** → **Empty Service**.  
- Вкладка **Settings** → **Source** → подключи GitHub или залей код (через Railway CLI или через репо).

## Шаг 3. Переменная окружения

1. Открой свой сервис (сервис с ботом).
2. Вкладка **Variables** → **Add Variable**.
3. Имя: `TELEGRAM_BOT_TOKEN`, значение: `<YOUR_TELEGRAM_BOT_TOKEN>`.
4. Сохрани.

## Шаг 4. Запуск

1. Вкладка **Settings** → проверь, что **Start Command** = `python3 bot_telegram.py` (уже прописано в `railway.json`).
2. Railway сам соберёт проект и запустит бота. Статус станет **Active**.
3. Логи смотри во вкладке **Deployments** → выбери деплой → **View Logs**.

## Шаг 5. Проверка

Напиши в Telegram [@Metaratings_editor_bot](https://t.me/Metaratings_editor_bot): `/start` или `/exclusives`. Должен ответить.

---

**Важно:** на бесплатном плане Railway даёт ограниченное количество часов в месяц. Если лимит кончится, сервис остановится до следующего месяца или можно привязать карту (есть бесплатный ежемесячный кредит). Для одного бота обычно хватает.

Если папка с ботом в большом репозитории, в **Settings** сервиса укажи **Root Directory**: `projects/metaratings-news-bot`, чтобы Railway собирал и запускал только эту папку.
