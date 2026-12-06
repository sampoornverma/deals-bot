#!/usr/bin/env python3
"""
Pan-India Amazon & Flipkart Pincode Availability + Checkout-Risk Bot.
Checks live delivery availability across major Indian cities (including 110042 & 262001)
for any Amazon or Flipkart product link, and flags self-ship / clearance-sale / phantom-stock risks.

Usage:
  CLI:      ./venv/bin/python pincode_bot.py <amazon_or_flipkart_url> [--all] [--pins 110042,262001]
  Telegram: ./venv/bin/python pincode_bot.py --listen   (responds to /check <url> or /loc <url>)
"""

import argparse
import html as html_lib
import json
import os
import re
import sys
import time
import urllib.parse
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, "config.env"))

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-IN,en;q=0.9",
}

DEFAULT_PINCODES = [
    ("110042", "Delhi (DTU/Badli)"),
    ("262001", "Pilibhit (UP)"),
    ("110001", "New Delhi"),
    ("201301", "Noida"),
    ("122001", "Gurgaon"),
    ("281406", "Mathura"),
    ("226001", "Lucknow"),
    ("302001", "Jaipur"),
    ("400001", "Mumbai"),
    ("560001", "Bengaluru"),
    ("500001", "Hyderabad"),
    ("700001", "Kolkata"),
]

EXTRA_PINCODES = [
    ("411001", "Pune"),
    ("600001", "Chennai"),
    ("380001", "Ahmedabad"),
    ("160001", "Chandigarh"),
    ("800001", "Patna"),
    ("452001", "Indore"),
]


def resolve_product_url(raw_url):
    """Unshortens amzn.to / fkrt.to / dl.flipkart.com links and returns (final_url, store, asin)."""
    url = raw_url.strip()
    if re.fullmatch(r"[A-Z0-9]{10}", url, re.IGNORECASE):
        return f"https://www.amazon.in/dp/{url.upper()}", "amazon", url.upper()

    try:
        r = requests.get(url, allow_redirects=True, headers=HEADERS, timeout=10)
        url = r.url
    except Exception:
        pass

    low = url.lower()
    if any(k in low for k in ("amazon.", "amzn.")):
        m = re.search(r"/(?:dp|gp/product|d)/([A-Z0-9]{10})", url, re.IGNORECASE)
        if not m:
            m = re.search(r"[?&]asin=([A-Z0-9]{10})", url, re.IGNORECASE)
        asin = m.group(1).upper() if m else None
        clean = f"https://www.amazon.in/dp/{asin}" if asin else url
        return clean, "amazon", asin

    if "flipkart.com" in low or "fkrt" in low:
        return url, "flipkart", None

    return url, "unknown", None


def _extract_amz_glow_csrf(session, dp_url, page_html):
    m_modal = re.search(r"data-a-modal='([^']*address-selections[^']*)'", page_html)
    if not m_modal:
        return None
    try:
        modal_json = json.loads(html_lib.unescape(m_modal.group(1)))
        glow_csrf = modal_json["ajaxHeaders"]["anti-csrftoken-a2z"]
        modal_url = urllib.parse.urljoin("https://www.amazon.in", modal_json["url"])
        rm = session.get(
            modal_url,
            headers={"anti-csrftoken-a2z": glow_csrf, "x-requested-with": "XMLHttpRequest"},
            timeout=8,
        )
        mc = re.findall(r'CSRF_TOKEN["\'\s:=]+([A-Za-z0-9+/=_-]{20,})', rm.text)
        return mc[0] if mc else glow_csrf
    except Exception:
        return None


def _switch_amz_pincode(session, csrf, dp_url, pincode):
    try:
        session.post(
            "https://www.amazon.in/portal-migration/hz/glow/address-change?actionSource=glow",
            headers={
                "anti-csrftoken-a2z": csrf,
                "x-requested-with": "XMLHttpRequest",
                "content-type": "application/json",
                "origin": "https://www.amazon.in",
                "referer": dp_url,
            },
            json={
                "locationType": "LOCATION_INPUT",
                "zipCode": pincode,
                "storeContext": "generic",
                "deviceType": "web",
                "pageType": "Detail",
                "actionSource": "glow",
            },
            timeout=8,
        )
    except Exception:
        pass


def _parse_amz_state(html_txt):
    soup = BeautifulSoup(html_txt, "html.parser")
    t_el = soup.find(id="productTitle")
    title = " ".join(t_el.get_text(" ", strip=True).split()) if t_el else "Amazon Product"

    loc_el = soup.select_one("#glow-ingress-block")
    loc_text = " ".join(loc_el.get_text(" ", strip=True).split()) if loc_el else ""

    av_el = soup.select_one("#availability")
    av_text = " ".join(av_el.get_text(" ", strip=True).split()) if av_el else ""

    cp = None
    for sel in (
        "#corePriceDisplay_desktop_feature_div .priceToPay .a-offscreen",
        "#corePriceDisplay_desktop_feature_div .apexPriceToPay .a-offscreen",
        "#corePriceDisplay_desktop_feature_div .a-price:not([data-a-strike]) .a-offscreen",
        "#corePrice_feature_div .a-price:not([data-a-strike]) .a-offscreen",
    ):
        el = soup.select_one(sel)
        if el and re.search(r"\d", el.get_text(strip=True)):
            cp = el.get_text(strip=True)
            break
    if not cp:
        whole = soup.select_one("#corePriceDisplay_desktop_feature_div .a-price-whole")
        frac = soup.select_one("#corePriceDisplay_desktop_feature_div .a-price-fraction")
        if whole and re.search(r"\d", whole.get_text(strip=True)):
            w_txt = whole.get_text(strip=True).rstrip(".")
            f_txt = frac.get_text(strip=True) if frac else ""
            cp = f"₹{w_txt}.{f_txt}" if f_txt else f"₹{w_txt}"

    mrp_el = soup.select_one('#corePriceDisplay_desktop_feature_div [data-a-strike="true"] .a-offscreen')
    mrp = mrp_el.get_text(strip=True) if mrp_el else None

    deliv_el = soup.select_one("#mir-layout-DELIVERY_BLOCK, #deliveryBlockMessage")
    deliv_text = " ".join(deliv_el.get_text(" ", strip=True).split())[:100] if deliv_el else ""

    seller_el = soup.select_one("#sellerProfileTriggerId")
    seller_name = " ".join(seller_el.get_text(" ", strip=True).split()) if seller_el else ""
    fulfill_el = soup.select_one("#fulfillerInfoFeature_feature_div")
    fulfiller = " ".join(fulfill_el.get_text(" ", strip=True).split()) if fulfill_el else ""

    low_av = av_text.lower()
    deliverable = bool(av_text) and ("unavailable" not in low_av) and ("out of stock" not in low_av)
    if "cannot be shipped" in deliv_text.lower() or soup.select_one("#fod-cx-message-with-popover"):
        deliverable = False

    risk_flags = []
    if "clearance sale" in html_txt.lower() or "no return" in html_txt.lower():
        risk_flags.append("Clearance / No Return")
    if seller_name and ("amazon" not in fulfiller.lower()):
        risk_flags.append(f"Self-shipped by {seller_name} (checkout may hit Qty:0 if seller stock is exhausted)")
    if re.search(r"only\s+[1-3]\s+left", low_av):
        risk_flags.append(av_text)

    return {
        "title": title,
        "price": cp,
        "mrp": mrp,
        "seller": seller_name or "Unknown",
        "fulfiller": fulfiller or "Third-party",
        "location": loc_text,
        "availability": av_text or "Unavailable",
        "delivery": deliv_text,
        "deliverable": deliverable,
        "risk_flags": risk_flags,
    }


def check_amazon_pincodes(dp_url, pincodes):
    """Checks an Amazon product across multiple Indian pincodes using glow session CSRF."""
    session = requests.Session()
    session.headers.update(HEADERS)

    r0 = session.get(dp_url, timeout=10)
    base_state = _parse_amz_state(r0.text)
    csrf = _extract_amz_glow_csrf(session, dp_url, r0.text)

    results = []
    for pin, city in pincodes:
        if csrf:
            _switch_amz_pincode(session, csrf, dp_url, pin)
        rp = session.get(dp_url, timeout=8)
        st = _parse_amz_state(rp.text)
        # Refresh CSRF if needed
        if not csrf:
            csrf = _extract_amz_glow_csrf(session, dp_url, rp.text)
        results.append({
            "pincode": pin,
            "city": city,
            "deliverable": st["deliverable"],
            "price": st["price"] or "N/A",
            "mrp": st["mrp"],
            "status": st["availability"],
            "delivery": st["delivery"],
        })
        # Capture richest metadata when available
        if st["deliverable"] and not base_state["deliverable"]:
            base_state = st

    return {
        "store": "Amazon.in",
        "url": dp_url,
        "title": base_state["title"],
        "seller": base_state["seller"],
        "risk_flags": base_state["risk_flags"],
        "results": results,
    }


def check_flipkart_pincodes(fk_url, pincodes):
    """Checks a Flipkart product across multiple Indian pincodes via Playwright + Chrome."""
    from playwright.sync_api import sync_playwright

    launch_kwargs = {"headless": True}
    if os.path.exists(CHROME_PATH):
        launch_kwargs["executable_path"] = CHROME_PATH

    title = "Flipkart Product"
    results = []
    risk_flags = []

    with sync_playwright() as p:
        browser = p.chromium.launch(**launch_kwargs)
        ctx = browser.new_context(user_agent=HEADERS["User-Agent"])
        page = ctx.new_page()
        page.set_default_timeout(7000)

        page.goto(fk_url, wait_until="domcontentloaded", timeout=20000)
        page.wait_for_timeout(1500)
        try:
            h1 = page.locator("h1").first
            if h1.count():
                title = " ".join(h1.inner_text().split())
            else:
                title = page.title().split("Price in India")[0].strip()
        except Exception:
            pass

        for idx, (pin, city) in enumerate(pincodes):
            try:
                if idx > 0:
                    ctx.clear_cookies()
                    page.goto(fk_url, wait_until="domcontentloaded", timeout=20000)
                    page.wait_for_timeout(1200)

                trigger = page.locator("text=/Select delivery location|Location not set|Enter pincode/i").first
                if trigger.count() and trigger.is_visible():
                    trigger.click()
                    page.wait_for_timeout(700)

                inp = page.locator('input[placeholder*="pin code" i], input#pincodeInputId').last
                if inp.count() and inp.is_visible():
                    inp.fill(pin)
                    page.wait_for_timeout(1100)
                    sug = page.locator(f"text=/{pin} India|{pin}/").first
                    if sug.count():
                        sug.click()
                        page.wait_for_timeout(2000)
                    confirm = page.get_by_text("Confirm", exact=True)
                    if confirm.count() and confirm.first.is_visible():
                        confirm.first.click()
                        page.wait_for_timeout(1800)

                body_lines = [l.strip() for l in page.inner_text("body").splitlines() if l.strip()]
                body_joined = "\n".join(body_lines)
                not_deliv = bool(re.search(r"Not deliverable|Currently out of stock|Sold Out", body_joined, re.I))
                deliv_line = ""
                for i_ln, ln in enumerate(body_lines):
                    if re.search(r"Delivery by|Get it by|Tomorrow", ln, re.I):
                        nxt = body_lines[i_ln + 1] if i_ln + 1 < len(body_lines) else ""
                        deliv_line = f"{ln} {nxt}".strip() if len(nxt) < 35 else ln
                        break
                price_m = re.search(r"Buy at ₹([\d,]+)", body_joined) or re.search(r"₹([\d,]+)", body_joined)
                price_str = f"₹{price_m.group(1)}" if price_m else "N/A"
                results.append({
                    "pincode": pin,
                    "city": city,
                    "deliverable": not not_deliv,
                    "price": price_str,
                    "mrp": None,
                    "status": "Not deliverable / OOS" if not_deliv else "In stock",
                    "delivery": deliv_line[:80],
                })
            except Exception as e:
                results.append({
                    "pincode": pin,
                    "city": city,
                    "deliverable": False,
                    "price": "N/A",
                    "mrp": None,
                    "status": f"Check error: {str(e)[:40]}",
                    "delivery": "",
                })

        browser.close()

    return {
        "store": "Flipkart.com",
        "url": fk_url,
        "title": title,
        "seller": "Flipkart Seller",
        "risk_flags": risk_flags,
        "results": results,
    }


def check_product_across_india(raw_url, all_cities=False, custom_pins=None):
    url, store, _ = resolve_product_url(raw_url)
    if custom_pins:
        pincodes = [(p.strip(), p.strip()) for p in custom_pins.split(",") if re.fullmatch(r"\d{6}", p.strip())]
    else:
        pincodes = DEFAULT_PINCODES + (EXTRA_PINCODES if all_cities else [])

    if store == "amazon":
        return check_amazon_pincodes(url, pincodes)
    if store == "flipkart":
        return check_flipkart_pincodes(url, pincodes)
    raise ValueError(f"Unsupported store URL: {url}")


def format_report_text(report, html_mode=False):
    esc = (lambda x: html_lib.escape(str(x))) if html_mode else (lambda x: str(x))
    ok_rows = [r for r in report["results"] if r["deliverable"]]
    no_rows = [r for r in report["results"] if not r["deliverable"]]

    lines = []
    if html_mode:
        lines.append(f"📍 <b>PAN-INDIA AVAILABILITY ({esc(report['store'])})</b>")
        lines.append(f"📦 <b>{esc(report['title'][:90])}</b>")
        lines.append(f"🏪 <b>Seller:</b> {esc(report['seller'])}")
    else:
        lines.append(f"=== PAN-INDIA AVAILABILITY ({report['store']}) ===")
        lines.append(f"Product: {report['title'][:90]}")
        lines.append(f"Seller:  {report['seller']}")

    if report["risk_flags"]:
        for rf in report["risk_flags"]:
            lines.append(f"⚠️ {esc(rf)}")

    lines.append("")
    lines.append(f"✅ Deliverable in {len(ok_rows)}/{len(report['results'])} cities:")
    for r in ok_rows:
        deliv = f" | {r['delivery'][:45]}" if r["delivery"] else ""
        lines.append(f"  • {r['pincode']} ({esc(r['city'])}): {esc(r['price'])}{esc(deliv)}")

    if no_rows:
        lines.append("")
        lines.append(f"❌ Unavailable in {len(no_rows)} cities:")
        for r in no_rows:
            lines.append(f"  • {r['pincode']} ({esc(r['city'])}): {esc(r['status'])}")

    if html_mode:
        lines.append(f"\n🔗 <a href='{html_lib.escape(report['url'], quote=True)}'>Open Product</a>")
    else:
        lines.append(f"\nLink: {report['url']}")

    return "\n".join(lines)


def listen_telegram():
    """Long-polls Telegram Bot API for /check <url> or /loc <url> commands."""
    if not TELEGRAM_BOT_TOKEN:
        print("[!] TELEGRAM_BOT_TOKEN missing in config.env")
        sys.exit(1)

    print("📍 Pan-India Availability Telegram listener online (/check <url> or /loc <url>)...")
    offset = 0
    while True:
        try:
            r = requests.get(
                f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates",
                params={"offset": offset, "timeout": 25},
                timeout=35,
            )
            data = r.json()
            for upd in data.get("result", []):
                offset = upd["update_id"] + 1
                msg = upd.get("message") or upd.get("channel_post") or {}
                text = (msg.get("text") or "").strip()
                chat_id = msg.get("chat", {}).get("id")
                if not text or not chat_id:
                    continue

                m_cmd = re.match(r"^/(?:check|loc)(?:@\w+)?\s+(\S+)", text, re.IGNORECASE)
                if not m_cmd:
                    continue

                target_url = m_cmd.group(1)
                requests.post(
                    f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
                    json={"chat_id": chat_id, "text": f"🔍 Checking pan-India availability for {target_url}..."},
                    timeout=10,
                )
                try:
                    rep = check_product_across_india(target_url, all_cities=False)
                    reply = format_report_text(rep, html_mode=True)
                except Exception as exc:
                    reply = f"❌ Could not check URL: {html_lib.escape(str(exc))}"

                requests.post(
                    f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
                    json={"chat_id": chat_id, "text": reply, "parse_mode": "HTML", "disable_web_page_preview": True},
                    timeout=10,
                )
        except Exception as e:
            print(f"[!] Listener warning: {e}")
            time.sleep(3)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pan-India Amazon & Flipkart Pincode Availability Bot")
    parser.add_argument("url", nargs="?", help="Amazon or Flipkart product URL (or ASIN)")
    parser.add_argument("--all", action="store_true", help="Check all 18 Indian cities instead of 12")
    parser.add_argument("--pins", help="Comma-separated custom 6-digit pincodes")
    parser.add_argument("--listen", action="store_true", help="Run as Telegram /check <url> listener")
    args = parser.parse_args()

    if args.listen:
        listen_telegram()
    elif args.url:
        report = check_product_across_india(args.url, all_cities=args.all, custom_pins=args.pins)
        print(format_report_text(report, html_mode=False))
    else:
        parser.print_help()
