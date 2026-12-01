#!/usr/bin/env python3
"""
=============================================================================
🌐 24/7 CLOUD HOSTING WEB SERVER WRAPPER
=============================================================================
Starts the deals bot engine in a background thread and serves a lightweight
HTTP health-check endpoint on port $PORT (default 8080).
Compatible with:
- Render.com (Free Web Service)
- Koyeb.com (Free Nano Service)
- Hugging Face Spaces (Free Docker Space)
- Railway.app
- Fly.io
=============================================================================
"""

import os
import threading
import json
import time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from bot import run_deal_engine

PORT = int(os.environ.get("PORT", 8080))

class HealthCheckHandler(BaseHTTPRequestHandler):
    def _send_ok_headers(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()

    def do_HEAD(self):
        self._send_ok_headers()

    def do_GET(self):
        self._send_ok_headers()
        response = {
            "status": "online",
            "service": "Automated Telegram Loot Deals Bot",
            "mode": "24/7 Deep Search & Brand Focus",
            "time": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
        }
        self.wfile.write(json.dumps(response).encode("utf-8"))

    def log_message(self, format, *args):
        # Silence standard HTTP access logs
        return

def start_bot_thread():
    # Let HTTP server accept Render healthchecks immediately before scraping starts
    time.sleep(2)
    while True:
        try:
            print("[*] Starting Deals Bot engine in background thread...")
            run_deal_engine(once=False, deep=True)
        except Exception as e:
            print(f"[!] Bot engine encountered error: {e}. Auto-restarting in 5s...")
            time.sleep(5)

if __name__ == "__main__":
    # 1. Bind HTTP Health Check server first so cold starts reply 200 OK immediately
    server_address = ("0.0.0.0", PORT)
    httpd = ThreadingHTTPServer(server_address, HealthCheckHandler)
    print(f"🚀 24/7 Cloud Web Server running on http://0.0.0.0:{PORT}")

    # 2. Start Deals Bot in background daemon thread
    bot_thread = threading.Thread(target=start_bot_thread, daemon=True)
    bot_thread.start()

    httpd.serve_forever()
