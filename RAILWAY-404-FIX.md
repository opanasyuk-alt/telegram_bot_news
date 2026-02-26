# Если railway up даёт 404 Not Found

## 1. Обновить Railway CLI

В терминале:

```bash
brew upgrade railway
railway --version
```

Нужна версия не ниже 3.8.1.

---

## 2. Очистить конфиг и заново привязать проект

```bash
rm ~/.railway/config.json
cd /Users/user/Desktop/Shared_workaspace/shared-docs/scripts/metaratings-news
railway link -p 7d5467c8-3d00-484c-89cd-acd95c1e73da -s d874c93d-f4d6-42e9-88a1-11af1b7e498f
railway up
```

При запросе выбери workspace, project, environment и сервис (mellow-gratitude).

---

## 3. В браузере: «применить» сервис

Иногда 404 бывает у только что созданного Empty Service, который ещё не был ни разу задеплоен.

1. Открой сервис в Railway:  
   https://railway.com/project/7d5467c8-3d00-484c-89cd-acd95c1e73da/service/d874c93d-f4d6-42e9-88a1-11af1b7e498f
2. Зайди в **Settings**.
3. Если есть кнопка **Deploy** / **Apply** / **Redeploy** — нажми её (один раз запустить деплой из дашборда).
4. Либо в **Source** проверь: для деплоя с CLI не должен быть подключён GitHub Repo. Если репо подключён — отключи (Disconnect), чтобы источник был «локальный»/CLI.

После этого снова выполни `railway up` из папки `metaratings-news`.

---

## 4. Подключить репо (если CLI так и не загружает)

Если 404 не исчезает, можно задеплоить через GitHub:

1. Создай **отдельный репозиторий** (например, `metaratings-bot`).
2. Скопируй туда только содержимое папки `metaratings-news` (без лишних файлов).
3. В Railway: **Settings** → **Source** → **Connect Repo** → выбери этот репо.
4. **Root Directory** оставь пустым или `/`.
5. В **Variables** добавь `TELEGRAM_BOT_TOKEN`.
6. Деплой пойдёт автоматически при push в репо (или нажми **Deploy** в Railway).

Токен в репо не клади — только в Variables в Railway.
