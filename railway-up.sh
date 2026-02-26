#!/bin/bash
# Деплой на Railway. Путь к проекту:
#   /Users/user/Desktop/Shared_workaspace/shared-docs/scripts/metaratings-news
#
# Один раз выполни в терминале:
#   railway login   (или railway login --browserless, если ошибка входа)
#   railway link   (выбери проект и сервис в Railway)
# Потом запускай: ./railway-up.sh

set -e
# Важно: railway up должен запускаться из этой папки, иначе загрузится весь домашний каталог и будет ошибка на Music и т.д.
cd /Users/user/Desktop/Shared_workaspace/shared-docs/scripts/metaratings-news

echo "Токен в Railway..."
railway variables set TELEGRAM_BOT_TOKEN=8458130012:AAG04gHGMdryFfIZs2i9Gx2jfHiGISwQ0GY

echo "Деплой..."
railway up

echo "Готово. Проверь логи в railway.app и напиши боту /start в Telegram."
