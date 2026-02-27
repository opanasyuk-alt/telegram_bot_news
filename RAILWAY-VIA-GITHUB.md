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

В терминале (один раз):

```bash
cd /path/to/telegram_bot_news
git add .
git commit -m "Updated bot"
git push origin main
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
cd /path/to/telegram_bot_news
git add .
git commit -m "Updated bot"
git push
```

Railway сам задеплоит новый коммит. Если репо изначально создан из этой папки и `remote` уже настроен — достаточно `git push` из неё.
