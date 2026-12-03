#!/usr/bin/env python3
"""
Shared non-blocking WhatsApp notifier for high-priority 🚨 deals (CallMeBot API).
Reads WHATSAPP_PHONE and CALLMEBOT_APIKEY from environment or config.env.
"""

import os
import threading
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.env")


def _load_whatsapp_creds():
    phone = os.getenv("WHATSAPP_PHONE", "").strip()
    apikey = os.getenv("CALLMEBOT_APIKEY", "").strip()

    if (not phone or not apikey) and os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip("\"'")
                    if k == "WHATSAPP_PHONE" and not phone:
                        phone = v
                    elif k == "CALLMEBOT_APIKEY" and not apikey:
                        apikey = v

    return phone, apikey


def send_whatsapp_message(text):
    """Sends a WhatsApp message via CallMeBot API. Returns True if sent."""
    phone, apikey = _load_whatsapp_creds()
    if not phone or not apikey:
        return False

    clean_phone = phone.replace(" ", "")
    encoded_text = urllib.parse.quote(text)
    url = f"https://api.callmebot.com/whatsapp.php?phone={urllib.parse.quote(clean_phone)}&text={encoded_text}&apikey={urllib.parse.quote(apikey)}"

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "DealsBot/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            ok = resp.status == 200
            if ok:
                print("   📲 Sent 🚨 alert to WhatsApp!")
            else:
                print(f"   ⚠️ WhatsApp alert HTTP {resp.status}")
            return ok
    except Exception as e:
        print(f"   ⚠️ WhatsApp alert error: {e}")
        return False


def send_whatsapp_async(text):
    """Fires a WhatsApp alert in a background thread so the scraper loop never stalls."""
    phone, apikey = _load_whatsapp_creds()
    if not phone or not apikey:
        return False
    t = threading.Thread(target=send_whatsapp_message, args=(text,), daemon=True)
    t.start()
    return True


def format_deal_whatsapp_text(product_name, current_price, original_price, status, link, brand=None, flipkart_price=None):
    """Formats a plain-text WhatsApp card for 🚨 deals."""
    curr = current_price or "Special Price"
    orig = original_price or "Higher MRP"
    lines = [
        f"🚨 *CRAZY DEAL ALERT* 🚨",
        f"📦 *{product_name}*",
    ]
    if brand:
        lines.append(f"🏷️ Brand: {brand}")
    lines.extend([
        f"💰 Current Price: *{curr}*",
        f"❌ Original Price: {orig}",
    ])
    if flipkart_price:
        lines.append(f"📊 Flipkart Price: {flipkart_price}")
    lines.extend([
        f"⚡ Status: {status}",
        f"",
        f"🛒 Buy Now: {link}",
    ])
    return "\n".join(lines)
