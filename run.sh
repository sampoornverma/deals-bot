#!/bin/bash
# ========================================================
# 🚀 Run the Automated Deals & Affiliate Telegram Bot
# ========================================================
cd "$(dirname "$0")"

export PYTHONUNBUFFERED=1
exec ./venv/bin/python -u bot.py
