#!/bin/bash
# Railway deploy helper.
#
# One-time in terminal:
#   railway login   (or railway login --browserless if browser login fails)
#   railway link    (select project + service)
#
# Then:
#   export TELEGRAM_BOT_TOKEN="123456789:ABC..."
#   ./railway-up.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [[ -z "${TELEGRAM_BOT_TOKEN:-}" ]]; then
  echo "Error: set TELEGRAM_BOT_TOKEN env var first." >&2
  exit 1
fi

echo "Setting Railway variables..."
railway variables set TELEGRAM_BOT_TOKEN="$TELEGRAM_BOT_TOKEN"

echo "Деплой..."
railway up

echo "Готово. Проверь логи в railway.app и напиши боту /start в Telegram."
