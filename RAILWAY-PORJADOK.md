# Деплой бота на Railway — по порядку

Делай шаги строго по очереди.

---

## Шаг 1. Установить Railway CLI (если ещё не стоит)

В терминале:

```bash
brew install railway
```

---

## Шаг 2. Войти в аккаунт Railway

В терминале (из папки с ботом):

```bash
cd /Users/user/Desktop/Shared_workaspace/internal/media/ai-first/projects/metaratings-news-bot
railway login
```

Если появится ошибка «Error logging in to CLI», выполни:

```bash
railway login --browserless
```

Скопируй ссылку из вывода, открой её в браузере, войди через Google (или GitHub) и заверши вход. После этого CLI будет авторизован.

---

## Шаг 3. Создать пустой проект в браузере

1. Открой [railway.app](https://railway.app).
2. **New Project**.
3. **Empty Project** (не подключай GitHub).
4. В проекте нажми **Add Service** → **Empty Service**.

Название сервиса можно не менять. Оставь вкладку открытой.

---

## Шаг 4. Перейти в папку с ботом и привязать проект

В терминале:

```bash
cd /Users/user/Desktop/Shared_workaspace/internal/media/ai-first/projects/metaratings-news-bot
railway link
```

В списке выбери **стрелками** созданный проект и сервис, нажми **Enter**.

---

## Шаг 5. Задать токен бота

В терминале (в той же папке):

```bash
railway variables set TELEGRAM_BOT_TOKEN="<YOUR_TELEGRAM_BOT_TOKEN>"
```

(Или свой токен, если другой.)

---

## Шаг 6. Задеплоить

В терминале:

```bash
railway up
```

Дождись сообщения об успешном деплое.

---

## Шаг 7. Проверить

1. В браузере: Railway → твой сервис → **Deployments** → последний деплой → **View Logs**. Должна быть строка вроде: `Bot running (long polling + notify every 5 min)...`
2. В Telegram напиши [@Metaratings_editor_bot](https://t.me/Metaratings_editor_bot): `/start` или `/exclusives5`. Бот должен ответить.

---

## Если что-то меняешь в коде

Снова из папки с ботом выполни:

```bash
cd /Users/user/Desktop/Shared_workaspace/internal/media/ai-first/projects/metaratings-news-bot
railway up
```

Всё. По этому порядку и деплой, и проверка.
