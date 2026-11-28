# 🛍️ Automated Telegram Loot Deals & Affiliate Bot

A completely automated deals bot that tracks **Amazon & Flipkart price drops, loot deals, and listing glitches**, strips competitor tags, injects **YOUR affiliate tag**, and broadcasts beautiful deal cards to your Telegram channel.

---

## 📁 Directory Structure
```
deals_bot/
├── config.env          <-- Put your Telegram Bot Token & Affiliate Tags here
├── bot.py              <-- Main engine (scraper + link rewriter + telegram dispatcher)
├── run.sh              <-- Quick start script
├── deals_history.db    <-- SQLite database ensuring zero duplicate posts
└── venv/               <-- Pre-installed virtual environment with all dependencies
```

---

## 🚀 Quick Setup (Only 2 Minutes!)

### 1. Configure Credentials
Open `config.env` and enter:
1. **`TELEGRAM_BOT_TOKEN`**: Get it from [@BotFather](https://t.me/BotFather) on Telegram.
2. **`TELEGRAM_CHAT_ID`**: Your channel username (e.g. `@my_loot_deals`) or group ID.
   *(Make sure your bot is added as an **Administrator** to the channel!)*
3. **`AMAZON_AFFILIATE_TAG`**: Your Amazon Associates tag (e.g. `pratyush-21`).
4. **`FLIPKART_AFFILIATE_ID`**: Your Flipkart tag or EarnKaro link.

---

## ⚡ How to Run

### Test Run (Single check to verify):
```bash
cd /Users/sampoornverma/Desktop/deals_bot
./venv/bin/python bot.py --test
```

### Full Run (Continuous 24/7 Monitoring):
```bash
cd /Users/sampoornverma/Desktop/deals_bot
./run.sh
```

---

## 🛡️ Anti-Scam & Safety
- Automatically unshortens `amzn.to`, `bit.ly`, etc. to find the real product ASIN.
- Removes competitor `tag=...` and replaces with your tag.
- SQLite database logs every posted deal so your members never see spam duplicates.
