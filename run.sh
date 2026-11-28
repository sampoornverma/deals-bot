#!/bin/bash
# ========================================================
# 🚀 Watchdog Supervisor for Deals & Affiliate Telegram Bot
# ========================================================
cd "$(dirname "$0")"

export PYTHONUNBUFFERED=1

while true; do
    echo "[$(date)] 🚀 Starting Deals Bot engine..."
    ./venv/bin/python -u bot.py
    EXIT_STATUS=$?
    echo "[$(date)] ⚠️ Deals Bot stopped with exit code $EXIT_STATUS. Auto-restarting in 3s..."
    sleep 3
done
