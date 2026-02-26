# Один простой путь: чтобы всё работало

Сделай **строго по шагам**. После каждого шага — проверка.

---

## Часть 1. Бот работает у тебя на компе (проверка, что код в порядке)

**Шаг 1.** Открой терминал и выполни:

```bash
cd /path/to/metaratings-news
python3 bot_telegram.py
```

Должна появиться строка: `Bot running (long polling + notify every 5 min)...`

**Шаг 2.** Не закрывая терминал, открой Telegram и напиши боту @Metaratings_editor_bot: **/start**

Если бот ответил — код и токен в порядке. Останови бота в терминале: **Ctrl+C**.

**Итог части 1:** бот работает локально. Дальше — только чтобы он крутился на Railway без твоего компа.

---

## Часть 2. Код на GitHub

**Шаг 3.** Создай токен GitHub (один раз):

1. Открой в браузере: **https://github.com/settings/tokens**
2. **Generate new token (classic)**
3. Note: `bot`
4. Поставь галочку **repo**
5. **Generate token** — скопируй токен (длинная строка). Больше его не покажут.

**Шаг 4.** В терминале (подставь свой токен вместо `ВСТАВЬ_ТОКЕН_СЮДА`):

```bash
cd /path/to/metaratings-news
git status
```

Должно быть что-то вроде «On branch main» и список файлов. Если пишет «not a git repository» — напиши мне.

**Шаг 5.** Проверь, куда смотрит remote:

```bash
git remote -v
```

Должно быть: `origin  https://github.com/opanasyuk-alt/telegram_bot_news.git`

Если нет — выполни:

```bash
git remote set-url origin https://github.com/opanasyuk-alt/telegram_bot_news.git
```

**Шаг 6.** Отправь код на GitHub (вместо `ВСТАВЬ_ТОКЕН_СЮДА` вставь токен из шага 3):

```bash
git push -u origin main
```

Когда спросит **Username:** введи `opanasyuk-alt` и Enter.  
Когда спросит **Password:** вставь **токен** (не пароль) и Enter.

**Проверка:** открой https://github.com/opanasyuk-alt/telegram_bot_news — в репо должны быть файлы (bot_telegram.py, fetch_news.py и др.). Если репо пустой — push не прошёл; пришли текст ошибки из терминала.

---

## Часть 3. Railway подхватывает код и запускает бота

**Шаг 7.** В браузере открой Railway и свой сервис (mellow-gratitude):

https://railway.com/project/7d5467c8-3d00-484c-89cd-acd95c1e73da/service/d874c93d-f4d6-42e9-88a1-11af1b7e498f

**Шаг 8.** Вкладка **Settings** → блок **Source**:

- Если уже подключён какой-то репо — нажми **Disconnect** или **Change**.
- Нажми **Connect Repo** (или **Deploy from GitHub**).
- Выбери **GitHub** → репозиторий **opanasyuk-alt/telegram_bot_news**.
- **Root Directory** оставь пустым. Сохрани.

**Шаг 9.** Вкладка **Variables**:

- Должна быть переменная **TELEGRAM_BOT_TOKEN** со значением токена бота.
- Если нет — **Add Variable**: имя `TELEGRAM_BOT_TOKEN`, значение твой токен бота. Сохрани.

**Шаг 10.** Вкладка **Deployments**:

- Должен появиться новый деплой (или нажми **Redeploy** / **Deploy**).
- Дождись статуса **Success** (зелёная галочка).
- Нажми **View Logs** — в логах должна быть строка `Bot running (long polling...`.

**Шаг 11.** В Telegram напиши боту @Metaratings_editor_bot: **/exclusives5**

Если бот ответил — он уже крутится на Railway, можно закрыть локальный терминал.

---

## Если что-то не так

- **Репо на GitHub пустой** — не прошёл шаг 6 (push). Нужен токен и команда `git push -u origin main`.
- **Railway не видит репо** — в шаге 8 подключи именно **telegram_bot_news**, дай доступ Railway к GitHub, если попросит.
- **Деплой Failed** — открой логи деплоя в Railway и пришли последние строки (красные ошибки).
- **Бот не отвечает в Telegram** — проверь, что в Variables задан **TELEGRAM_BOT_TOKEN** и деплой в статусе Success.

Можешь прислать скрин или текст того места, где застрял (какой шаг, что на экране), — подскажу точнее.
