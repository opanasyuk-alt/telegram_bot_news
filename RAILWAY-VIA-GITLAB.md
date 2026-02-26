# Деплой на Railway при коде в GitLab

Railway **не умеет** подключать репо GitLab (только GitHub). Варианты ниже.

---

## Вариант 1: Зеркало GitLab → GitHub (проще всего)

Код хранится в GitLab, в GitHub — зеркало; Railway подключаешь к GitHub.

### 1. Репозиторий в GitLab

1. GitLab → **New project** → **Create blank project** (например, `metaratings-bot`).
2. Не добавляй README. Скопируй URL репо (HTTPS или SSH).

### 2. Залить код в GitLab

В терминале из папки с ботом:

```bash
cd /Users/user/Desktop/Shared_workaspace/shared-docs/scripts/metaratings-news
git init
git remote add origin https://gitlab.com/ТВОЙ_ЛОГИН_ИЛИ_ГРУППА/metaratings-bot.git
git add .
git commit -m "Initial: Telegram bot exclusives"
git branch -M main
git push -u origin main
```

Подставь свой URL репо GitLab.

### 3. Зеркало в GitHub (push mirror)

1. В GitLab: проект **metaratings-bot** → **Settings** → **Repository** → **Mirroring repositories**.
2. **Git repository URL**: укажи URL пустого репо на GitHub (создай его заранее на github.com, без README).
   - Формат: `https://github.com/ТВОЙ_ЛОГИН/metaratings-bot.git`
3. **Mirror direction**: **Push**.
4. По желанию отметь **Only mirror protected branches** (если используешь защищённые ветки).
5. **Authenticate** — введи логин/пароль GitHub или Personal Access Token (с правами `repo`).
6. Сохрани. GitLab будет пушить каждый push в GitHub.

### 4. Railway: подключить GitHub-репо

1. Railway → сервис **mellow-gratitude** → **Settings** → **Source** → **Connect Repo**.
2. Выбери **GitHub** и репозиторий **metaratings-bot** (тот, в который зеркалится GitLab).
3. **Root Directory** оставь пустым.
4. В **Variables** добавь **TELEGRAM_BOT_TOKEN**.

Дальше при каждом `git push` в GitLab зеркало обновится в GitHub, и Railway задеплоит новый коммит.

---

## Вариант 2: Только GitHub для этого бота

Создать отдельный репо **только для бота** на GitHub (приватный можно) и пушить код туда. Railway подключаешь к этому репо. Инструкция — в **RAILWAY-VIA-GITHUB.md**. GitLab при этом не используется для деплоя.

---

## Вариант 3: Docker-образ из GitLab Container Registry

Railway умеет деплоить образ из **GitLab Container Registry** (`registry.gitlab.com/...`). Нужно:

- Собрать Docker-образ с ботом и пушить его в GitLab CR.
- В Railway: **Settings** → **Source** → **Connect Image** → указать образ из GitLab (логин/токен для registry понадобятся).

Это сложнее (нужен Dockerfile и настройка CI в GitLab для сборки образа). Имеет смысл, если у тебя уже есть пайплайны в GitLab.

---

**Итого:** если хочешь хранить код в GitLab — используй **вариант 1** (зеркало в GitHub + подключение GitHub в Railway). Если репо может быть только на GitHub — **вариант 2**.
