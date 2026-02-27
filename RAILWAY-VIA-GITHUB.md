# Деплой на Railway через GitHub (обход 404 при railway up)

Если `railway up` даёт 404, задеплой через подключённый репозиторий — так Railway точно подхватит код.

---

## Шаг 1. Новый репозиторий на GitHub

1. Зайди на [github.com](https://github.com) → **New repository**.
2. Название, например: `metaratings-bot` (приватный репо — можно).
3. **Не** добавляй README, .gitignore — создай пустой репо.
4. Скопируй URL репо (например `https://github.com/ТВОЙ_ЛОГИН/metaratings-bot.git`).

---

## Шаг 2. Залить только нужные файлы в репо

В терминале (один раз). Важно: код бота сейчас лежит внутри большого репозитория `internal/media/ai-first`, поэтому самый простой путь — сделать отдельный GitHub-репозиторий только под папку бота через `git subtree`.

```bash
cd /Users/user/Desktop/Shared_workaspace/internal/media/ai-first

# 1) Убедись, что в папке бота всё закоммичено в текущий репозиторий.
git status

# 2) Запушь только подпапку бота в отдельный GitHub-репозиторий.
#    Root Directory в Railway тогда можно оставить пустым.
git subtree push --prefix projects/metaratings-news-bot https://github.com/ТВОЙ_ЛОГИН/metaratings-bot.git main
```

Подставь свой URL репо вместо `https://github.com/ТВОЙ_ЛОГИН/metaratings-bot.git`.

---

## Шаг 3. В Railway: подключить репо

1. Открой сервис **mellow-gratitude** → **Settings**.
2. В блоке **Source** нажми **Connect Repo** (или **Connect GitHub**).
3. Выбери репозиторий **metaratings-bot** и разреши доступ, если попросит.
4. **Root Directory** оставь пустым (в репо уже только содержимое папки бота).
5. Сохрани.

Railway сам сделает первый деплой.

---

## Шаг 4. Переменная с токеном

1. Вкладка **Variables** в том же сервисе.
2. Добавь: **TELEGRAM_BOT_TOKEN** = `<YOUR_TELEGRAM_BOT_TOKEN>`.
3. Токен в репо не клади — только в Variables.

---

## Шаг 5. Проверить

- **Deployments** — должен появиться успешный деплой.
- В Telegram напиши боту `/start` или `/exclusives5`.

---

## Дальше: обновления кода

Когда меняешь код в папке `projects/metaratings-news-bot`:

```bash
cd /Users/user/Desktop/Shared_workaspace/internal/media/ai-first
git add projects/metaratings-news-bot/
git commit -m "Updated bot"

# Если ветка main защищена, пушь в свою ветку и делай Merge Request.
git push -u origin HEAD

# Затем, чтобы обновить отдельный GitHub-репозиторий:
git subtree push --prefix projects/metaratings-news-bot https://github.com/ТВОЙ_ЛОГИН/metaratings-bot.git main
```

Railway сам задеплоит новый коммит. Если репо изначально создан из этой папки и `remote` уже настроен — достаточно `git push` из неё.
