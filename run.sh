#!/usr/bin/env bash
# ========================================================
# 🚀 Watchdog Supervisor for Deals & Affiliate Telegram Bot
# ========================================================
cd "$(dirname "$0")"

PID_FILE="./bot.pid"
SUPERVISOR_PID="./supervisor.pid"

# Kill existing instance recorded in PID_FILE
if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE" 2>/dev/null)
    if [ -n "$OLD_PID" ] && kill -0 "$OLD_PID" 2>/dev/null; then
        echo "Stopping existing bot instance (PID $OLD_PID)..."
        kill "$OLD_PID" 2>/dev/null
        sleep 1
        kill -9 "$OLD_PID" 2>/dev/null
    fi
    rm -f "$PID_FILE"
fi

# Kill any existing supervisor
if [ -f "$SUPERVISOR_PID" ]; then
    OLD_SUP=$(cat "$SUPERVISOR_PID" 2>/dev/null)
    if [ -n "$OLD_SUP" ] && [ "$OLD_SUP" != "$$" ] && kill -0 "$OLD_SUP" 2>/dev/null; then
        echo "Stopping existing supervisor (PID $OLD_SUP)..."
        kill -9 "$OLD_SUP" 2>/dev/null
    fi
    rm -f "$SUPERVISOR_PID"
fi

# Kill any other process running bot.py in this exact directory
CURRENT_DIR=$(pwd)
for p in $(pgrep -f "python.*bot.py"); do
    P_CWD=$(lsof -p "$p" 2>/dev/null | grep cwd | awk '{print $NF}')
    if [ "$P_CWD" = "$CURRENT_DIR" ] && [ "$p" != "$$" ]; then
        echo "Killing stale bot process $p in $CURRENT_DIR..."
        kill -9 "$p" 2>/dev/null
    fi
done

echo $$ > "$SUPERVISOR_PID"
echo "=== Starting 24/7 Automated Deals Bot ==="

export PYTHONUNBUFFERED=1

while true; do
    echo "[$(date)] 🚀 Starting Deals Bot engine..." >> bot.log
    ./venv/bin/python -u bot.py >> bot.log 2>&1 &
    BOT_PID=$!
    echo $BOT_PID > "$PID_FILE"
    wait $BOT_PID
    EXIT_STATUS=$?
    
    if [ $EXIT_STATUS -eq 42 ]; then
        echo "[$(date)] 🛑 Another bot instance is already active. Exiting watchdog supervisor." >> bot.log
        exit 0
    fi
    
    echo "[$(date)] ⚠️ Deals Bot stopped with exit code $EXIT_STATUS. Auto-restarting in 5s..." >> bot.log
    sleep 5
done
