# 🚀 24/7 FREE CLOUD DEPLOYMENT GUIDE

Your deals bot is pre-configured with a web server (`server.py`), `Dockerfile`, and dependency files so you can deploy it to free cloud hosting in **under 3 minutes**. Once deployed, **it will run 24 hours a day, 7 days a week even when your Mac is shut down or closed.**

---

## 🌟 BEST FREE HOSTING OPTIONS

### Option 1: Render.com (Easiest & Most Popular)
1. **Push your code to GitHub:**
   * Create a free private GitHub repository (e.g., `deals-bot`).
   * Push the contents of `/Users/sampoornverma/Desktop/deals_bot/` to your repo.
2. **Deploy on Render:**
   * Go to [render.com](https://render.com) and create a free account.
   * Click **New +** -> **Web Service**.
   * Connect your GitHub repository.
   * Build Command: `pip install -r requirements.txt`
   * Start Command: `python server.py`
   * Instance Type: **Free**
3. **Add Environment Variables (in Render Settings -> Environment):**
   * `TELEGRAM_BOT_TOKEN`: `9265988919:AAH6l0J4bAGb_2pW0BCdYGrkOQH_m2V1z8I`
   * `TELEGRAM_CHAT_ID`: `-1005945480563`
   * `AMAZON_AFFILIATE_TAG`: `ultimatede0f0-21`
   * `CHECK_INTERVAL_SECONDS`: `5`
4. **Keep it awake 24/7 (Never Sleep):**
   * Copy the free URL given by Render (e.g. `https://my-deals-bot.onrender.com`).
   * Go to [cron-job.org](https://cron-job.org) or [uptimerobot.com](https://uptimerobot.com) (both 100% free).
   * Create a monitor that pings your URL every 10 minutes.
   * ✅ Done! Your bot now runs 24/7 forever for free.

---

### Option 2: Koyeb.com (Always-On Free Nano Tier)
1. Go to [koyeb.com](https://www.koyeb.com) and sign in with GitHub.
2. Click **Create App** -> **GitHub**.
3. Select your `deals-bot` repository.
4. Koyeb automatically reads the `Dockerfile` and runs `python server.py`.
5. Under **Environment variables**, add:
   * `TELEGRAM_BOT_TOKEN`: `9265988919:AAH6l0J4bAGb_2pW0BCdYGrkOQH_m2V1z8I`
   * `TELEGRAM_CHAT_ID`: `-1005945480563`
   * `AMAZON_AFFILIATE_TAG`: `ultimatede0f0-21`
6. Click **Deploy**.
7. ✅ Done! Koyeb keeps it running 24/7 with zero spin-down.

---

### Option 3: Hugging Face Spaces (100% Free Docker Container)
1. Go to [huggingface.co](https://huggingface.co) and create a free account.
2. Click **New Space** -> Space Name: `deals-bot` -> Space SDK: **Docker** -> Space Hardware: **CPU Basic (Free 16 GB RAM)**.
3. Upload all files from `/Users/sampoornverma/Desktop/deals_bot/` into the Space (or git push).
4. In Space **Settings -> Variables and Secrets**, add your Telegram token, Chat ID, and Amazon tag.
5. ✅ Hugging Face runs it 24/7 non-stop in the background for free.
