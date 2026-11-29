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
    
    # If exited because another instance holds the lock, do NOT loop restart
    if [ $EXIT_STATUS -eq 42 ]; then
        echo "[$(date)] 🛑 Another bot instance is already active. Exiting watchdog supervisor."
        exit 0
    fi
    
    echo "[$(date)] ⚠️ Deals Bot stopped with exit code $EXIT_STATUS. Auto-restarting in 5s..."
    sleep 5
done
