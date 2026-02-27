#!/bin/bash
# Деплой бота на Railway с текущей папки (без GitHub).
# Запускай из папки metaratings-news-bot. Перед первым запуском: railway login (в терминале).

set -e
cd "$(dirname "$0")"

echo "=== Railway: проверка входа ==="
railway whoami || { echo "Сначала выполни в терминале: railway login"; exit 1; }

echo ""
echo "=== Привязка к проекту (если ещё не сделана: выбери Empty Project и сервис) ==="
railway link 2>/dev/null || true

echo ""
echo "=== Переменная TELEGRAM_BOT_TOKEN (пропусти, если уже задана в дашборде) ==="
if [ -f .env ]; then
  source .env 2>/dev/null || true
  if [ -n "$TELEGRAM_BOT_TOKEN" ]; then
    railway variables set "TELEGRAM_BOT_TOKEN=$TELEGRAM_BOT_TOKEN"
    echo "Токен задан из .env"
  fi
fi

echo ""
echo "=== Деплой ==="
railway up

echo ""
echo "Готово. Логи и статус: railway open или в браузере railway.app"
