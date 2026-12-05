#!/usr/bin/env python3
"""
=============================================================================
🛍️ DEEP-SEARCH AUTOMATED TELEGRAM LOOT & AFFILIATE DEALS BOT
=============================================================================
Features:
- DEEP SEARCH: Paginates through telegram channel history (?before=) for hidden loot deals.
- BRAND FILTER: Strictly filters clothing & footwear to only verified reputable brands.
- BRAND BADGE: Highlights the verified brand name in the Telegram card.
- ANTI-DUPLICATION: Locks single process & checks ASIN, PID, and 12-hour title history.
- AFFILIATE CONVERTER: Converts all links to your Amazon tag 'ultimatede0f0-21'.
=============================================================================
"""

import os
import re
import sys
import html as html_lib
import time
import fcntl
import sqlite3
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from whatsapp_notifier import format_deal_whatsapp_text, send_whatsapp_async

# Base Directory & Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, "config.env"))

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
AMAZON_AFFILIATE_TAG = os.getenv("AMAZON_AFFILIATE_TAG", "ultimatede0f0-21").strip()
FLIPKART_AFFILIATE_ID = os.getenv("FLIPKART_AFFILIATE_ID", "").strip()
USE_EARNKARO = os.getenv("USE_EARNKARO", "false").lower() == "true"
EARNKARO_PREFIX = os.getenv("EARNKARO_PREFIX", "https://topdeal.app.link/?url=").strip()
CHECK_INTERVAL_SECONDS = int(os.getenv("CHECK_INTERVAL_SECONDS", "5"))

# Monitored channels (verified active 2026 sources only)
MONITORED_SOURCES = [
    "TodayPriceDrop",
    "idoffers",
    "deals_junction",
    "lootdealsapp",
    "AtoZMartDeals",
    "GrabOnIndiaOfficial",
    "OfferLootApp",
    "apnaoffers",
    "LootAlerts",
    "shoes_loot_deals",
    "clothing_loot_deals",
    "loot_alerts",
    "desidime",
    "dealsmagnet",
]

DB_PATH = os.path.join(BASE_DIR, "deals_history.db")
LOCK_FILE = "/tmp/deals_bot_instance.lock"
lock_fd = None

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
}

STOP_WORDS = {
    'upto', 'up', 'to', 'on', 'apply', 'coupon', 'code', 'discount', 'flat', 'off',
    'amazon', 'flipkart', 'buy', 'loot', 'deal', 'deals', 'grab', 'steal', 'new',
    'free', 'price', 'glitch', 'error', 'at', 'for', 'all', 'sizes', 'size', 'pack',
    'set', 'of', 'in', 'with', 'and', 'the', 'rs', 'mrp', 'delivery', 'extra', 'get',
    'black', 'friday', 'sale', 'special', 'product', 'ending', 'soon', 'todaypricedrop',
    'today', 'drop', 'alert', 'hot', 'this', 'incredible', 'just', 'from', 'now'
}

CLOTHING_FOOTWEAR_KEYWORDS = {
    'tshirt', 't-shirt', 'shirt', 'shirts', 'jeans', 'trouser', 'trousers', 'pants', 'pant',
    'shorts', 'boxer', 'boxers', 'brief', 'briefs', 'panty', 'panties', 'bra', 'bras', 'lingerie',
    'innerwear', 'undergarment', 'undergarments', 'trackpant', 'trackpants', 'track pant',
    'hoodie', 'hoodies', 'sweatshirt', 'sweatshirts', 'jacket', 'jackets', 'sweater', 'sweaters',
    'kurta', 'kurtas', 'kurti', 'kurtis', 'saree', 'sarees', 'lehenga', 'dress', 'dresses',
    'top', 'tops', 'tunic', 'pyjama', 'pyjamas', 'nightwear', 'socks', 'sock', 'leggings',
    'legging', 'jegging', 'jeggings', 'polo', 'swimwear', 'activewear', 'gym wear',
    'shoe', 'shoes', 'sneaker', 'sneakers', 'sandal', 'sandals', 'slipper', 'slippers',
    'flip flop', 'flipflops', 'flip-flop', 'loafer', 'loafers', 'boot', 'boots', 'clog',
    'clogs', 'footwear', 'slides', 'slide', 'heels', 'flats', 'chappal', 'chappals'
}

REPUTABLE_BRANDS_MAP = {
    'nike': 'Nike',
    'puma': 'Puma',
    'adidas': 'Adidas',
    'reebok': 'Reebok',
    'under armour': 'Under Armour',
    'asics': 'Asics',
    'skechers': 'Skechers',
    'fila': 'Fila',
    'new balance': 'New Balance',
    'lotto': 'Lotto',
    'hummel': 'Hummel',
    'converse': 'Converse',
    'vans': 'Vans',
    'columbia': 'Columbia',
    'crocs': 'Crocs',
    'bata': 'Bata',
    'woodland': 'Woodland',
    'red chief': 'Red Chief',
    'sparx': 'Sparx',
    'campus': 'Campus',
    'asian': 'Asian',
    'clarks': 'Clarks',
    'hush puppies': 'Hush Puppies',
    'lee cooper': 'Lee Cooper',
    'liberty': 'Liberty',
    'action': 'Action',
    'metro': 'Metro',
    'mochi': 'Mochi',
    'levis': "Levi's",
    "levi's": "Levi's",
    'pepe jeans': 'Pepe Jeans',
    'pepe': 'Pepe Jeans',
    'wrangler': 'Wrangler',
    'lee': 'Lee',
    'flying machine': 'Flying Machine',
    'spykar': 'Spykar',
    'mufti': 'Mufti',
    'killer': 'Killer',
    'jack & jones': 'Jack & Jones',
    'jack jones': 'Jack & Jones',
    'us polo': 'U.S. Polo Assn.',
    'u s polo': 'U.S. Polo Assn.',
    'uspa': 'U.S. Polo Assn.',
    'tommy hilfiger': 'Tommy Hilfiger',
    'calvin klein': 'Calvin Klein',
    'superdry': 'Superdry',
    'gap': 'GAP',
    'benetton': 'United Colors of Benetton',
    'ucb': 'United Colors of Benetton',
    'allen solly': 'Allen Solly',
    'peter england': 'Peter England',
    'van heusen': 'Van Heusen',
    'louis philippe': 'Louis Philippe',
    'arrow': 'Arrow',
    'blackberrys': 'Blackberrys',
    'park avenue': 'Park Avenue',
    'raymond': 'Raymond',
    'colorplus': 'ColorPlus',
    'rare rabbit': 'Rare Rabbit',
    'snitch': 'Snitch',
    'monte carlo': 'Monte Carlo',
    'john players': 'John Players',
    'zara': 'Zara',
    'h&m': 'H&M',
    'marks & spencer': 'Marks & Spencer',
    'm&s': 'Marks & Spencer',
    'forever 21': 'Forever 21',
    'mango': 'Mango',
    'biba': 'Biba',
    'aurelia': 'Aurelia',
    'fabindia': 'Fabindia',
    'global desi': 'Global Desi',
    'soch': 'Soch',
    'libas': 'Libas',
    'manyavar': 'Manyavar',
    'mohey': 'Mohey',
    'w for woman': 'W for Woman',
    'rangriti': 'Rangriti',
    'jockey': 'Jockey',
    'enamor': 'Enamor',
    'zivame': 'Zivame',
    'clovia': 'Clovia',
    'amante': 'Amante',
    'dollar': 'Dollar',
    'rupa': 'Rupa',
    'lux': 'Lux',
    'bodycare': 'Bodycare',
    'xyxx': 'XYXX',
    'macroman': 'Macroman'
}


# ================= SINGLE-INSTANCE PROCESS LOCK =================
def acquire_single_instance_lock():
    """Ensures only ONE instance of the bot runs on the system."""
    global lock_fd
    try:
        lock_fd = open(LOCK_FILE, "a+")
        fcntl.flock(lock_fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        lock_fd.seek(0)
        lock_fd.truncate()
        lock_fd.write(f"{os.getpid()}\n")
        lock_fd.flush()
    except (IOError, BlockingIOError):
        print("[!] Another instance of deals_bot is already running. Exiting.")
        sys.exit(42)


# ================= DATABASE SETUP & ANTI-DUPLICATION =================
def init_db():
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")
    cursor.execute("PRAGMA busy_timeout=30000;")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS posted_deals (
            id TEXT PRIMARY KEY,
            title TEXT,
            original_url TEXT,
            affiliate_url TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_title ON posted_deals(title)")
    conn.commit()
    conn.close()


def is_already_posted(deal_id, title=None):
    try:
        conn = sqlite3.connect(DB_PATH, timeout=30.0)
        cursor = conn.cursor()

        # 1. Exact ID check
        cursor.execute("SELECT 1 FROM posted_deals WHERE id = ?", (deal_id,))
        if cursor.fetchone() is not None:
            conn.close()
            return True

        # 2. Duplicate Title & Keyword Overlap check (last 12 hours)
        if title and len(title.strip()) >= 3:
            clean = title.strip().lower()
            cursor.execute("""
                SELECT title FROM posted_deals 
                WHERE created_at >= datetime('now', '-12 hours')
                AND id NOT LIKE 'POST_%'
            """)
            recent_titles = cursor.fetchall()
            clean_words = set(re.findall(r'\b\w{3,}\b', clean))
            for (rt,) in recent_titles:
                if not rt or rt.startswith("Ignored_"):
                    continue
                rt_clean = rt.strip().lower()
                if rt_clean == clean:
                    conn.close()
                    return True
                rt_words = set(re.findall(r'\b\w{3,}\b', rt_clean))
                # If 70%+ of words match, block as duplicate
                if clean_words and rt_words:
                    intersection = clean_words.intersection(rt_words)
                    overlap = len(intersection) / max(len(clean_words), len(rt_words))
                    if overlap >= 0.70:
                        conn.close()
                        return True

        conn.close()
    except Exception as e:
        print(f"[!] DB read warning: {e}")
    return False


def mark_as_posted(deal_id, title, orig_url, aff_url):
    try:
        conn = sqlite3.connect(DB_PATH, timeout=30.0)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT OR IGNORE INTO posted_deals (id, title, original_url, affiliate_url) VALUES (?, ?, ?, ?)",
            (deal_id, title, orig_url, aff_url)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[!] DB write warning: {e}")


# ================= BRAND & APPAREL LOGIC =================
def detect_reputable_brand(raw_text, product_name):
    """Detects if a product belongs to a verified reputable brand."""
    normalized = re.sub(r'[^a-z0-9\s]', ' ', f"{raw_text} {product_name}".lower())
    for b_key, b_display in sorted(REPUTABLE_BRANDS_MAP.items(), key=lambda x: -len(x[0])):
        pattern = r'\b' + re.escape(b_key) + r'\b'
        if re.search(pattern, normalized):
            return b_display
    return None


BLOCKED_BRANDS = ("red tape", "redtape")


def is_small_brand_apparel(raw_text, product_name):
    """
    Blocks blocked brands and clothing/footwear from unknown/small sellers.
    Returns True to block, False to allow.
    """
    normalized = re.sub(r'[^a-z0-9\s]', ' ', f"{raw_text} {product_name}".lower())

    if any(b in normalized for b in BLOCKED_BRANDS):
        return True

    is_apparel = False
    for kw in CLOTHING_FOOTWEAR_KEYWORDS:
        if re.search(r'\b' + re.escape(kw) + r'\b', normalized):
            is_apparel = True
            break

    if not is_apparel:
        return False  # Non-clothing/shoes items (tech, beauty, home) -> Always allow!

    # For clothing & shoes: allow ONLY if from a reputable brand
    brand = detect_reputable_brand(raw_text, product_name)
    if brand:
        return False  # Reputable brand -> Allow!

    # Unknown/small brand clothing or shoes -> Block!
    return True


# ================= CLEAN PRODUCT NAME (STRICTLY 2-3 WORDS) =================
def clean_product_name(raw_text):
    """Formats product title down to 2-3 essential words."""
    if not raw_text:
        return ""

    text = raw_text.split("\n")[0].strip()
    text = re.sub(r'[^\w\s\-\.\'\(\)]', ' ', text)
    text = re.split(r'[@\(\[\{\|]|(?:at|for)\s*(?:rs\.?|₹|\d)|https?', text, flags=re.IGNORECASE)[0]
    text = re.sub(r'[\:\-\_\.\,\/]', ' ', text)

    words = []
    for w in text.split():
        clean_w = w.strip()
        if len(clean_w) > 1 and not clean_w.isdigit() and clean_w.lower() not in STOP_WORDS:
            words.append(clean_w)

    if words:
        return " ".join(words[:3]).title()
    return ""


# ================= PRICE & MRP EXTRACTION =================
def extract_prices(text):
    current_price = None
    original_price = None

    # Case 1: Arrow discount format: ₹895 → ₹595 or 895 -> 595
    arrow_m = re.search(r'(?:₹|rs\.?)\s*([\d,]+)\s*(?:→|->|to)\s*(?:₹|rs\.?)\s*([\d,]+)', text, re.IGNORECASE)
    if arrow_m:
        original_price = f"₹{arrow_m.group(1)}"
        current_price = f"₹{arrow_m.group(2)}"
        return current_price, original_price

    # Case 2: Explicit MRP
    mrp_m = re.search(r'(?:mrp|m\.r\.p|actual|was)[:\s]*(?:₹|rs\.?)?\s*([\d,]+)', text, re.IGNORECASE)
    if mrp_m:
        original_price = f"₹{mrp_m.group(1)}"

    # Case 3: Price marked with @ or at or for
    at_m = re.search(r'(?:@|at\s+|for\s+)(?:₹|rs\.?)?\s*([\d,]+)', text, re.IGNORECASE)
    if at_m:
        current_price = f"₹{at_m.group(1)}"

    # Case 4: GRAB 88 : or LOOT 199 :
    if not current_price:
        grab_m = re.search(r'(?:grab|loot|deal)\s+(\d{2,5})\s*:', text, re.IGNORECASE)
        if grab_m:
            current_price = f"₹{grab_m.group(1)}"

    # Case 5: Standard ₹ or Rs price
    if not current_price:
        p_m = re.search(r'(?:₹|rs\.?)\s*([\d,]+)', text, re.IGNORECASE)
        if p_m:
            current_price = f"₹{p_m.group(1)}"

    return current_price, original_price


# ================= DEAL STATUS CLASSIFICATION =================
def get_deal_status(text, current_price_str, mrp_str):
    lower = text.lower()

    if any(k in lower for k in ["glitch", "error", "bug", "mistake", "mismatch", "90%", "95%"]):
        return "Price Mismatch / Mistake 🚨"

    try:
        if current_price_str and mrp_str:
            cp = float(re.sub(r'[^\d.]', '', current_price_str))
            mp = float(re.sub(r'[^\d.]', '', mrp_str))
            if mp > 0:
                discount = ((mp - cp) / mp) * 100
                if discount >= 85:
                    return "Price Mismatch / Mistake 🚨"
                elif discount >= 65:
                    return "Ultimate One-Time Deal 🔥"
    except Exception:
        pass

    if any(k in lower for k in ["loot", "steal", "lowest", "flash", "80%", "75%"]):
        return "Ultimate One-Time Deal 🔥"

    return "Special Limited Deal ⚡"


# ================= IDENTIFIER EXTRACTION & AFFILIATE CONVERTER =================
def unshorten_url(url):
    try:
        r = requests.get(url, allow_redirects=True, headers=HEADERS, timeout=6)
        return r.url
    except Exception:
        return url


def extract_amazon_asin(url):
    patterns = [
        r'/(?:dp|gp/product|d)/([A-Z0-9]{10})',
        r'[?&]asin=([A-Z0-9]{10})',
        r'/([A-Z0-9]{10})(?:/|\?|$)'
    ]
    for p in patterns:
        m = re.search(p, url, re.IGNORECASE)
        if m:
            candidate = m.group(1).upper()
            if len(candidate) == 10:
                return candidate
    return None


def extract_flipkart_pid(url):
    m = re.search(r'[?&]pid=([A-Z0-9]{16})', url, re.IGNORECASE)
    if m:
        return m.group(1).upper()
    m2 = re.search(r'/p/itm([a-z0-9]+)', url, re.IGNORECASE)
    if m2:
        return f"ITM{m2.group(1).upper()}"
    return None


GENERIC_PREFIXES = (
    "lowest", "best", "grab", "loot", "fast", "exclusive", "steal", "deal",
    "then", "check", "buy", "more", "here", "now", "or", "men", "women"
)


def _clean_if_generic(title, candidate_title):
    clean = clean_product_name(candidate_title)
    if not clean:
        return title
    if not title or len(title) < 4 or title.lower().split()[0] in GENERIC_PREFIXES:
        return clean
    return title


def enrich_amazon_deal(asin, title=None, current_price=None, mrp=None, img_url=None):
    url = f"https://www.amazon.in/dp/{asin}"
    is_available = True
    try:
        r = requests.get(url, headers=HEADERS, timeout=5)
        if r.status_code == 200:
            soup = BeautifulSoup(r.text, "html.parser")
            avail_el = soup.find("div", id="availability")
            if avail_el:
                avail_txt = avail_el.get_text(" ", strip=True).lower()
                if "unavailable" in avail_txt or "out of stock" in avail_txt:
                    is_available = False

            t_el = soup.find("span", id="productTitle")
            if t_el:
                title = _clean_if_generic(title, t_el.text.strip())
            if not title or len(title) < 4:
                t_tag = soup.find("title")
                if t_tag:
                    title = _clean_if_generic(title, t_tag.text.strip())

            mrp_el = soup.select_one('#corePriceDisplay_desktop_feature_div [data-a-strike="true"] .a-offscreen')
            if mrp_el and re.search(r'\d', mrp_el.get_text(strip=True)):
                mrp = mrp_el.get_text(strip=True).replace(".00", "")
            elif not mrp:
                mrp_m = re.search(r'M\.R\.P\.?[:\s]*₹?\s*([\d,]+)', r.text, re.IGNORECASE)
                if mrp_m:
                    mrp = f"₹{mrp_m.group(1)}"

            # Only overwrite current_price when a non-empty numeric price is actually extracted
            live_price_selectors = [
                '#corePriceDisplay_desktop_feature_div .priceToPay .a-offscreen',
                '#corePriceDisplay_desktop_feature_div .apexPriceToPay .a-offscreen',
                '#corePriceDisplay_desktop_feature_div .a-price:not([data-a-strike]) .a-offscreen',
            ]
            extracted_cp = None
            for sel in live_price_selectors:
                el = soup.select_one(sel)
                if el:
                    txt = el.get_text(strip=True)
                    if re.search(r'\d', txt):
                        extracted_cp = txt.replace(".00", "")
                        break
            if not extracted_cp:
                cp_m = re.search(r'priceToPay.*?class="a-price-whole">([\d,]+)', r.text)
                if cp_m:
                    extracted_cp = f"₹{cp_m.group(1)}"
            if extracted_cp:
                current_price = extracted_cp

            if not img_url:
                img_el = soup.find("img", id="landingImage")
                if img_el:
                    img_url = img_el.get("src") or img_el.get("data-old-hires")
    except Exception:
        pass

    return title, current_price, mrp, img_url, is_available


def enrich_flipkart_deal(url, title=None, current_price=None, mrp=None, img_url=None):
    """Fetches real MRP, live selling price, clean title, image, and stock from Flipkart."""
    is_available = True
    try:
        r = requests.get(url, headers=HEADERS, timeout=6)
        if r.status_code == 200:
            html_txt = r.text
            soup = BeautifulSoup(html_txt, "html.parser")

            if '"BUY_NOW"' not in html_txt and ("NOTIFY ME" in html_txt or "Sold Out" in html_txt or "Currently out of stock" in html_txt):
                is_available = False

            h1_el = soup.find("h1")
            if h1_el:
                title = _clean_if_generic(title, h1_el.get_text(" ", strip=True))
            elif soup.title:
                title = _clean_if_generic(title, soup.title.get_text(strip=True).split("Price in India")[0])

            cp_m = re.search(r'"productActionButtonType":"BUY_NOW","text":"Buy at ₹([\d,]+)"', html_txt)
            if not cp_m:
                cp_m = re.search(r'"price":([\d]+),"productActionButtonType":"BUY_NOW"', html_txt)
            if cp_m:
                val = int(cp_m.group(1).replace(",", ""))
                current_price = f"₹{val:,}"

            mrp_m = re.search(r'"label_2":\{"value":\{"text":"₹([\d,]+)"\}\},"label_1":\{"value":\{"text":"MRP', html_txt)
            if not mrp_m:
                mrp_m = re.search(r'for Rs\.([\d,]+)', html_txt)
            if mrp_m:
                m_val = int(float(mrp_m.group(1).replace(",", "")))
                mrp = f"₹{m_val:,}"

            if not img_url:
                og_img = soup.find("meta", property="og:image")
                if og_img and og_img.get("content"):
                    img_url = og_img["content"]
    except Exception:
        pass

    return title, current_price, mrp, img_url, is_available


def convert_to_affiliate(raw_url):
    full_url = unshorten_url(raw_url)

    # 1. Amazon Link
    if any(k in full_url.lower() for k in ["amazon.in", "amzn.", "amazon.com"]):
        asin = extract_amazon_asin(full_url)
        if asin:
            return f"https://www.amazon.in/dp/{asin}?tag={AMAZON_AFFILIATE_TAG}", asin, "amazon"
        else:
            parsed = urllib.parse.urlparse(full_url)
            query = urllib.parse.parse_qs(parsed.query)
            query["tag"] = [AMAZON_AFFILIATE_TAG]
            query.pop("ascsubtag", None)
            new_query = urllib.parse.urlencode(query, doseq=True)
            return urllib.parse.urlunparse(parsed._replace(query=new_query)), None, "amazon"

    # 2. Flipkart Link
    elif "flipkart.com" in full_url or "fkrt.it" in full_url:
        pid = extract_flipkart_pid(full_url)
        if USE_EARNKARO:
            return f"{EARNKARO_PREFIX}{urllib.parse.quote(full_url)}", pid, "flipkart"
        elif FLIPKART_AFFILIATE_ID:
            parsed = urllib.parse.urlparse(full_url)
            query = urllib.parse.parse_qs(parsed.query)
            query["affid"] = [FLIPKART_AFFILIATE_ID]
            new_query = urllib.parse.urlencode(query, doseq=True)
            return urllib.parse.urlunparse(parsed._replace(query=new_query)), pid, "flipkart"
        return full_url, pid, "flipkart"

    elif "myntra.com" in full_url.lower():
        return full_url, None, "myntra"

    elif "ajio.com" in full_url.lower():
        return full_url, None, "ajio"

    return full_url, None, "other"


# ================= FLIPKART EXACT PRICE LOOKUP =================
def extract_specs(text):
    """Extracts volume (ml/l), weight (g/kg), count, wattage, or pack size."""
    specs = []
    v_m = re.findall(r'\b(\d+(?:\.\d+)?\s*(?:ml|ltr|l|kg|g|gm|watt|w|count))\b', text, re.IGNORECASE)
    for s in v_m:
        specs.append(re.sub(r'\s+', '', s.lower()))
    p_m = re.search(r'\b(?:pack|set)\s*of\s*(\d+)\b', text, re.IGNORECASE)
    if p_m:
        specs.append(f'packof{p_m.group(1)}')
    return list(set(specs))


def find_exact_flipkart_price(brand, product_title, full_text):
    """
    Searches Flipkart for the exact product.
    Strictly verifies that Brand, Product Title, and Size/Quantity/Pack match
    before returning the Flipkart price.
    """
    specs = extract_specs(f"{product_title} {full_text}")

    clean_title = re.sub(r'[^\w\s]', ' ', product_title)
    words = [w for w in clean_title.split() if len(w) > 2][:4]

    query_parts = []
    if brand and brand.lower() not in ' '.join(words).lower():
        query_parts.append(brand)
    query_parts.extend(words)
    if specs:
        query_parts.append(specs[0])

    query = ' '.join(query_parts)
    url = f"https://www.flipkart.com/search?q={requests.utils.quote(query)}"

    try:
        r = requests.get(url, headers=HEADERS, timeout=4)
        if r.status_code != 200:
            return None

        soup = BeautifulSoup(r.text, "html.parser")
        cards = soup.find_all("div", attrs={"data-id": True})

        for c in cards[:4]:
            card_text = c.get_text(separator=' ').lower()
            norm_card = re.sub(r'\s+', '', card_text)

            # 1. Brand match if known
            if brand and brand.lower() not in card_text:
                continue

            # 2. Key model words match (at least 2 words)
            matched_words = sum(1 for w in words if w.lower() in card_text)
            if matched_words < min(2, len(words)):
                continue

            # 3. Exact Spec / Quantity match (Crucial: same quantity & same size)
            if specs:
                has_spec_match = False
                for sp in specs:
                    if sp in norm_card or re.search(r'\b' + re.escape(sp) + r'\b', card_text):
                        has_spec_match = True
                        break
                if not has_spec_match:
                    continue

            p_m = re.search(r'₹([\d,]+)', c.get_text())
            if p_m:
                return f"₹{p_m.group(1)}"
    except Exception:
        pass

    return None


# ================= CLEAN TELEGRAM SENDER =================
def send_deal_to_telegram(product_name, current_price, original_price, status, link, brand=None, flipkart_price=None, image_url=None):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return False

    safe_name = html_lib.escape(str(product_name))
    safe_curr = html_lib.escape(str(current_price or "Special Price"))
    safe_status = html_lib.escape(str(status))
    safe_link = html_lib.escape(str(link), quote=True)

    lines = [
        f"📦 <b>{safe_name}</b>"
    ]
    if brand:
        lines.append(f"🏷️ <b>Brand:</b> {html_lib.escape(str(brand))}")

    lines.extend([
        f"",
        f"💰 <b>Current Price:</b> {safe_curr}",
    ])

    # Only display Original Price when a real numeric MRP is known (never fake 'Higher MRP')
    if original_price and re.search(r'\d', str(original_price)):
        safe_orig = html_lib.escape(str(original_price))
        if safe_orig != safe_curr:
            lines.append(f"❌ <b>Original Price:</b> <s>{safe_orig}</s>")

    if flipkart_price:
        lines.append(f"📊 <b>Flipkart Price:</b> {html_lib.escape(str(flipkart_price))}")

    lines.extend([
        f"⚡ <b>Status:</b> {safe_status}",
        f"",
        f"🛒 <a href='{safe_link}'>👉 Click Here to Buy</a>"
    ])
    caption = "\n".join(lines)

    if image_url:
        url_photo = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
        payload = {
            "chat_id": TELEGRAM_CHAT_ID,
            "photo": image_url,
            "caption": caption,
            "parse_mode": "HTML"
        }
        try:
            res = requests.post(url_photo, data=payload, timeout=15)
            if res.status_code == 200 and res.json().get("ok"):
                return True
            if res.status_code == 429:
                return False
            # Fall back cleanly to text if Telegram cannot fetch/render image_url
        except requests.exceptions.Timeout:
            # Telegram received the photo request and is processing; do not double-send text!
            return True
        except Exception:
            pass

    url_text = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": caption,
        "parse_mode": "HTML",
        "disable_web_page_preview": False
    }
    try:
        res = requests.post(url_text, data=payload, timeout=10)
        return res.status_code == 200 and res.json().get("ok")
    except Exception as e:
        print(f"[!] Text send error: {e}")
        return False


# ================= DEEP CHANNEL SCRAPER WITH PAGINATION =================
def scan_channel_deals(channel_username, deep=False):
    """
    Scrapes channel deals. If deep=True, paginates backwards to fetch
    older/hidden price drops from previous pages as well.
    """
    deals = []
    urls = [f"https://t.me/s/{channel_username}"]

    try:
        resp = requests.get(urls[0], headers=HEADERS, timeout=6)
        if resp.status_code != 200:
            return deals

        soup = BeautifulSoup(resp.text, "html.parser")
        wraps = soup.find_all("div", class_="tgme_widget_message_wrap")

        # If deep search enabled and channel has posts, paginate 1 page earlier
        if deep and wraps:
            first_msg = wraps[0].find("div", class_="tgme_widget_message")
            if first_msg and "data-post" in first_msg.attrs:
                first_post_id = first_msg["data-post"].split("/")[-1]
                p2_url = f"https://t.me/s/{channel_username}?before={first_post_id}"
                try:
                    resp2 = requests.get(p2_url, headers=HEADERS, timeout=5)
                    if resp2.status_code == 200:
                        soup2 = BeautifulSoup(resp2.text, "html.parser")
                        wraps = soup2.find_all("div", class_="tgme_widget_message_wrap") + wraps
                except Exception:
                    pass

        now_utc = datetime.now(timezone.utc)
        for wrap in wraps:
            msg_div = wrap.find("div", class_="tgme_widget_message")
            if not msg_div or "data-post" not in msg_div.attrs:
                continue
            post_id = msg_div["data-post"]

            # Enforce strict freshness: skip any post older than 12 hours
            time_el = wrap.find("time")
            if not time_el or not time_el.get("datetime"):
                continue
            try:
                post_dt = datetime.fromisoformat(time_el["datetime"].replace("Z", "+00:00"))
                if (now_utc - post_dt).total_seconds() > 12 * 3600:
                    continue
            except Exception:
                continue

            text_div = wrap.find("div", class_="tgme_widget_message_text")
            if not text_div:
                continue

            raw_text = text_div.get_text("\n").strip()

            product_links = []
            seen_links = set()
            for a in text_div.find_all("a", href=True):
                href = a["href"].strip()
                if not href or href.startswith("?") or "t.me/" in href.lower():
                    continue
                if href in seen_links:
                    continue
                if any(domain in href.lower() for domain in [
                    "amazon", "amzn", "flipkart", "fkrt", "bit.ly", "cutt.ly", "cutlly", "link.", "tinyurl", "ajiio", "ajio", "myntr"
                ]):
                    seen_links.add(href)
                    product_links.append(href)

            if not product_links:
                continue

            img_url = None
            photo_wrap = wrap.find("a", class_="tgme_widget_message_photo_wrap")
            if photo_wrap and "style" in photo_wrap.attrs:
                m = re.search(r"background-image:url\('([^']+)'\)", photo_wrap["style"])
                if m:
                    img_url = m.group(1)

            text_lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
            fallback_cp, fallback_op = extract_prices(raw_text)
            fallback_name = clean_product_name(raw_text)
            fallback_pct_m = re.search(r'(?:upto|up\s*to|flat|min(?:imum)?)?\s*\d{2}\s*%\s*off', raw_text, re.IGNORECASE)
            fallback_pct = fallback_pct_m.group(0).strip().title() if fallback_pct_m else None

            for idx, link_href in enumerate(product_links[:6]):
                # Use the local line context around this link when a post lists multiple products
                local_snippet = raw_text
                for i, ln in enumerate(text_lines):
                    if link_href in ln:
                        prev_ln = text_lines[i - 1] if i > 0 and "http" not in text_lines[i - 1].lower() else ""
                        local_snippet = f"{prev_ln} {ln}".strip()
                        break

                current_price, original_price = extract_prices(local_snippet)
                if not current_price:
                    if fallback_pct:
                        current_price = fallback_pct
                    else:
                        current_price, original_price = fallback_cp, fallback_op
                elif not original_price:
                    original_price = fallback_op

                short_name = clean_product_name(local_snippet) or fallback_name
                sub_post_id = post_id if idx == 0 else f"{post_id}#{idx}"
                combined_text = local_snippet if (len(local_snippet) > 15 and ("%" in local_snippet or current_price)) else raw_text

                deals.append({
                    "post_id": sub_post_id,
                    "raw_text": combined_text,
                    "product_name": short_name,
                    "current_price": current_price,
                    "original_price": original_price,
                    "raw_link": link_href,
                    "image_url": img_url
                })

    except Exception:
        pass

    return deals


# ================= DIRECT MARKETPLACE STEAL SCRAPER (AMAZON & FLIPKART) =================
DIRECT_JUNK_TERMS = (
    "test asin", "exchange partner", "sizing kit", "back cover", "back case",
    "case cover", "tempered glass", "screen protector", "lens protector",
    "vinyl skin", "decal", "sticker", "screen guard"
)

DIRECT_AMAZON_CATEGORIES = [
    ("Electronics", "https://www.amazon.in/s?i=electronics&rh=p_36%3A1000-15000%2Cp_n_pct-off-with-tax%3A2665402031&s=exact-aware-popularity-rank"),
    ("Home & Kitchen", "https://www.amazon.in/s?i=kitchen&rh=p_36%3A1000-15000%2Cp_n_pct-off-with-tax%3A2665402031&s=exact-aware-popularity-rank"),
    ("Office & Stationery", "https://www.amazon.in/s?i=office-products&rh=p_36%3A1000-15000%2Cp_n_pct-off-with-tax%3A2665402031&s=exact-aware-popularity-rank"),
    ("Branded Electrical & Home", "https://www.amazon.in/s?k=milton+cello+havells+philips+panasonic+wipro+bajaj&rh=p_36%3A1000-50000%2Cp_n_pct-off-with-tax%3A2665402031&s=exact-aware-popularity-rank"),
    ("Branded Tech & Audio", "https://www.amazon.in/s?k=samsung+boat+portronics+zebronics+fastrack+sandisk&rh=p_36%3A1000-70000%2Cp_n_pct-off-with-tax%3A2665402031&s=exact-aware-popularity-rank"),
]

DIRECT_FLIPKART_QUERIES = [
    "https://www.flipkart.com/search?q=adidas+originals+sneakers+men&p%5B%5D=facets.brand%255B%255D%3DADIDAS&p%5B%5D=facets.brand%255B%255D%3DADIDAS%2BORIGINALS&p%5B%5D=facets.discount_range_v1%255B%255D%3D60%2525%2Bor%2Bmore&p%5B%5D=facets.availability%255B%255D%3DExclude%2BOut%2Bof%2BStock&sort=popularity",
    "https://www.flipkart.com/search?q=puma+sneakers+men&p%5B%5D=facets.brand%255B%255D%3DPUMA&p%5B%5D=facets.discount_range_v1%255B%255D%3D70%2525%2Bor%2Bmore&p%5B%5D=facets.availability%255B%255D%3DExclude%2BOut%2Bof%2BStock&sort=price_asc",
]


DIRECT_TRUSTED_TERMS = (
    "milton", "cello", "borosil", "havells", "philips", "panasonic", "wipro",
    "crompton", "bajaj", "fastrack", "boat", "portronics", "zebronics",
    "taparia", "nivia", "solimo", "amazon basics", "odonil", "dettol",
    "axe", "nivea", "striff", "sounce", "lapster", "desidiya", "cerlink",
    "safari", "skybags", "wildcraft", "american tourister", "gillette",
    "oral-b", "boroplus", "himalaya", "eveready", "duracell", "sandisk",
    "logitech", "hp ", "lenovo", "samsung", "lg ", "sony", "prestige", "pigeon"
)


def _has_quality_signal(title_lower, rating_val):
    if any(b in title_lower for b in BLOCKED_BRANDS):
        return False
    has_brand = (
        any(b in title_lower for b in DIRECT_TRUSTED_TERMS)
        or bool(detect_reputable_brand(title_lower, title_lower))
    )
    if not has_brand:
        return False
    return rating_val == 0.0 or rating_val >= 3.5


def _scan_amazon_category_steals(category_tuple):
    label, url = category_tuple
    found = []
    try:
        r = requests.get(url, headers=HEADERS, timeout=7)
        if r.status_code != 200:
            return found
        soup = BeautifulSoup(r.text, "html.parser")
        for card in soup.select("[data-asin]"):
            asin = card.get("data-asin", "").strip()
            if len(asin) != 10:
                continue
            h2 = card.select_one("h2")
            full_title = " ".join(h2.get_text(" ", strip=True).split()) if h2 else ""
            if not full_title or any(bad in full_title.lower() for bad in DIRECT_JUNK_TERMS):
                continue

            rating_val = 0.0
            rat_el = card.select_one(".a-icon-alt")
            if rat_el:
                rm = re.search(r"([\d.]+)\s+out of\s+5", rat_el.get_text(strip=True))
                if rm:
                    rating_val = float(rm.group(1))
            if not _has_quality_signal(full_title.lower(), rating_val):
                continue

            p_el = card.select_one(".a-price:not([data-a-strike]) .a-offscreen")
            m_el = card.select_one('[data-a-strike="true"] .a-offscreen')
            if not p_el or not m_el:
                continue

            try:
                cp = float(re.sub(r"[^\d.]", "", p_el.get_text(strip=True)))
                mp = float(re.sub(r"[^\d.]", "", m_el.get_text(strip=True)))
            except Exception:
                continue

            if not (15 <= cp <= 700 and mp >= 250 and mp > cp):
                continue

            pct = int(round(((mp - cp) / mp) * 100))
            if pct < 75:
                continue

            img_el = card.select_one("img.s-image")
            img_url = img_el.get("src") if img_el else None
            short_name = clean_product_name(full_title) or full_title[:40]
            curr_str = f"₹{int(cp)}" if cp == int(cp) else f"₹{cp:.2f}"
            mrp_str = f"₹{int(mp):,}"
            found.append({
                "post_id": f"DIRECT_AMZ_{asin}",
                "raw_text": f"{full_title} {pct}% off @ {curr_str} MRP {mrp_str} [{label}]",
                "product_name": short_name,
                "current_price": curr_str,
                "original_price": mrp_str,
                "raw_link": f"https://www.amazon.in/dp/{asin}",
                "image_url": img_url,
                "dedup_id": f"AMAZON_{asin}",
                "pct": pct,
            })
    except Exception:
        pass
    return found


def _scan_flipkart_steals(search_url):
    found = []
    try:
        r = requests.get(search_url, headers=HEADERS, timeout=7)
        if r.status_code != 200:
            return found
        soup = BeautifulSoup(r.text, "html.parser")
        for card in soup.select("div[data-id]")[:10]:
            pid = card.get("data-id", "").strip()
            a_el = card.find("a", href=True)
            if not pid or not a_el:
                continue
            card_text = " ".join(card.get_text(" ", strip=True).split())
            if any(bad in card_text.lower() for bad in DIRECT_JUNK_TERMS):
                continue

            prices = re.findall(r"₹\s*([\d,]+)", card_text)
            pct_m = re.search(r"(\d{2})%\s*off", card_text, re.IGNORECASE)
            if len(prices) < 2 or not pct_m:
                continue

            cp = float(prices[0].replace(",", ""))
            mp = float(prices[1].replace(",", ""))
            pct = int(pct_m.group(1))
            if not (20 <= cp <= 1500 and mp >= 299 and pct >= 70):
                continue

            clean_href = a_el["href"].split("?")[0]
            slug_title = clean_href.strip("/").split("/")[0].replace("-", " ").title()
            rat_m = re.search(r"\b([0-5](?:\.\d+)?)\s*\(\d", card_text)
            rating_val = float(rat_m.group(1)) if rat_m else 0.0
            if not _has_quality_signal(slug_title.lower(), rating_val):
                continue
            img_el = card.find("img")
            img_url = img_el.get("src") if img_el else None
            found.append({
                "post_id": f"DIRECT_FK_{pid}",
                "raw_text": f"{slug_title} {pct}% off @ ₹{int(cp)} MRP ₹{int(mp):,}",
                "product_name": clean_product_name(slug_title) or slug_title[:40],
                "current_price": f"₹{int(cp)}",
                "original_price": f"₹{int(mp):,}",
                "raw_link": f"https://www.flipkart.com{clean_href}?pid={pid}",
                "image_url": img_url,
                "dedup_id": f"FLIPKART_{pid}",
                "pct": pct,
            })
    except Exception:
        pass
    return found


_direct_amazon_idx = 0


def scan_direct_marketplace_steals(max_items=5):
    """Scans Amazon (1 rotating category) & Flipkart for diverse trusted-brand steals."""
    global _direct_amazon_idx
    cat = DIRECT_AMAZON_CATEGORIES[_direct_amazon_idx % len(DIRECT_AMAZON_CATEGORIES)]
    _direct_amazon_idx += 1
    amz_candidates = _scan_amazon_category_steals(cat)

    fk_candidates = []
    with ThreadPoolExecutor(max_workers=2) as executor:
        for res in executor.map(_scan_flipkart_steals, DIRECT_FLIPKART_QUERIES):
            fk_candidates.extend(res)

    def _pick_unseen(items, cap):
        picked = []
        seen_ids = set()
        for item in sorted(items, key=lambda x: -x.get("pct", 0)):
            did = item["dedup_id"]
            if did in seen_ids or is_already_posted(did) or is_already_posted(f"POST_{item['post_id']}"):
                continue
            seen_ids.add(did)
            picked.append(item)
            if len(picked) >= cap:
                break
        return picked

    selected = _pick_unseen(amz_candidates, 3) + _pick_unseen(fk_candidates, 2)
    return selected[:max_items]


# ================= MAIN BOT ENGINE =================
def run_deal_engine(once=False, limit=None, deep=True):
    acquire_single_instance_lock()
    init_db()

    print("=" * 70)
    print("⚡ DEEP-SEARCH & BRAND-FOCUSED 24/7 LOOT BOT ACTIVE")
    print(f"📌 Amazon Tag:    {AMAZON_AFFILIATE_TAG}")
    print(f"📌 Target Chat:   {TELEGRAM_CHAT_ID}")
    print(f"📌 Channels:      {len(MONITORED_SOURCES)} sources (including Top Fashion & Shoes)")
    print(f"📌 Direct Hunt:   ENABLED (Amazon & Flipkart 78%+ Off Steals)")
    print(f"📌 Deep Search:   {'ENABLED (Multi-page history scan)' if deep else 'Disabled'}")
    print(f"📌 Brand Filter:  Strict Reputable Brands for Clothing & Shoes")
    print("=" * 70)

    posted_count = 0
    seen_in_batch = set()
    round_index = 0
    last_direct_scan = 0
    DIRECT_SCAN_INTERVAL = 600  # Direct Amazon/Flipkart steal sweep every 10 minutes

    while True:
        try:
            round_index += 1
            if len(seen_in_batch) > 5000:
                seen_in_batch.clear()

            # Deep paginate on round 1 and every 10th round
            is_deep_round = deep and (round_index == 1 or round_index % 10 == 0)

            print(f"\n🔍 [{time.strftime('%X')}] Scanning all {len(MONITORED_SOURCES)} channels (Deep: {is_deep_round})...")

            # 1. Parallel channel fetch
            with ThreadPoolExecutor(max_workers=8) as executor:
                channel_results = list(executor.map(lambda ch: scan_channel_deals(ch, deep=is_deep_round), MONITORED_SOURCES))

            all_deals = [d for sublist in channel_results for d in sublist]

            # 1b. Periodic direct Amazon & Flipkart high-discount steal hunt
            if time.time() - last_direct_scan >= DIRECT_SCAN_INTERVAL:
                last_direct_scan = time.time()
                print(f"🕵️ [{time.strftime('%X')}] Hunting direct Amazon & Flipkart 78%+ off steals...")
                direct_steals = scan_direct_marketplace_steals(max_items=6)
                if direct_steals:
                    print(f"   🎯 Found {len(direct_steals)} fresh direct steals!")
                    all_deals.extend(direct_steals)

            deals_in_round = 0

            # 2. Process Deals
            for d in all_deals:
                post_dedup = f"POST_{d['post_id']}"

                if post_dedup in seen_in_batch or is_already_posted(post_dedup):
                    continue
                seen_in_batch.add(post_dedup)

                if d["product_name"] and d["product_name"].lower() in seen_in_batch:
                    continue

                raw_link = d["raw_link"]
                aff_link, item_id, store_type = convert_to_affiliate(raw_link)

                if store_type == "other":
                    mark_as_posted(post_dedup, "Ignored_NonStore", raw_link, aff_link)
                    continue

                if item_id:
                    id_key = f"{store_type.upper()}_{item_id}"
                    if id_key in seen_in_batch or is_already_posted(id_key):
                        mark_as_posted(post_dedup, "Ignored_DuplicateID", raw_link, aff_link)
                        continue
                    seen_in_batch.add(id_key)

                product_name = d["product_name"]
                current_price = d["current_price"]
                original_price = d["original_price"]
                img_url = d["image_url"]
                is_available = True

                # Detect brand early so curated multi-product brand collections can pass cleanly
                detected_brand = detect_reputable_brand(d["raw_text"], product_name)

                # Multi-product collection links (no single item_id) are allowed ONLY for trusted brands with explicit offer info
                if not item_id:
                    has_offer = bool(re.search(r'(?:\d+\s*%\s*off|₹|\brs\.?|\bstarts?\s*@)', d["raw_text"], re.IGNORECASE))
                    if not detected_brand or not has_offer or any(b in d["raw_text"].lower() for b in BLOCKED_BRANDS):
                        mark_as_posted(post_dedup, "Ignored_UnbrandedCollection", raw_link, aff_link)
                        continue
                    pct_m = re.search(r'(?:upto|up\s*to|flat|min(?:imum)?)?\s*(\d{2}\s*%\s*off)', d["raw_text"], re.IGNORECASE)
                    if not current_price and pct_m:
                        current_price = pct_m.group(0).strip().title()

                if store_type == "amazon" and item_id:
                    product_name, current_price, original_price, img_url, is_available = enrich_amazon_deal(
                        asin=item_id,
                        title=product_name,
                        current_price=current_price,
                        mrp=original_price,
                        img_url=img_url
                    )
                elif store_type == "flipkart" and item_id:
                    product_name, current_price, original_price, img_url, is_available = enrich_flipkart_deal(
                        url=aff_link,
                        title=product_name,
                        current_price=current_price,
                        mrp=original_price,
                        img_url=img_url
                    )

                # Skip out-of-stock products or deals without a verified price/offer
                if not is_available or not current_price or not re.search(r'\d', str(current_price)):
                    mark_as_posted(post_dedup, "Ignored_OutOfStockOrNoPrice", raw_link, aff_link)
                    continue

                # Quality Check 1: Skip blocked brands & unbranded / small-brand clothing & footwear
                if is_small_brand_apparel(d["raw_text"], product_name):
                    mark_as_posted(post_dedup, "Ignored_SmallBrandApparel", raw_link, aff_link)
                    continue

                # Refresh brand detection after title enrichment
                detected_brand = detect_reputable_brand(d["raw_text"], product_name)

                # Quality Check 2: Valid 2-3 word product title
                if not product_name or len(product_name.strip()) < 3:
                    mark_as_posted(post_dedup, "Ignored_ShortTitle", raw_link, aff_link)
                    continue

                # Quality Check 3: Reject weak discounts (<35%) unless explicit glitch/loot alert
                cp_num = None
                try:
                    cp_m = re.search(r'[\d,]+(?:\.\d+)?', str(current_price))
                    if cp_m:
                        cp_num = float(cp_m.group(0).replace(",", ""))
                    if cp_num is not None and "%" not in str(current_price) and original_price and re.search(r'\d', str(original_price)):
                        mp_num = float(re.sub(r'[^\d.]', '', str(original_price)))
                        if mp_num > 0 and ((mp_num - cp_num) / mp_num) * 100 < 35:
                            if not any(k in d["raw_text"].lower() for k in ("glitch", "mistake", "mismatch", "loot")):
                                mark_as_posted(post_dedup, "Ignored_WeakDiscount", raw_link, aff_link)
                                continue
                except Exception:
                    cp_num = None

                clean_title = product_name.strip().lower()
                if clean_title in seen_in_batch or is_already_posted(post_dedup, title=clean_title):
                    mark_as_posted(post_dedup, "Ignored_DuplicateTitle", raw_link, aff_link)
                    continue
                seen_in_batch.add(clean_title)

                status = get_deal_status(d["raw_text"], current_price, original_price)

                # Exact Flipkart Price Comparison (only if same product, quantity & size found)
                flipkart_price = None
                if store_type == "amazon" and item_id:
                    flipkart_price = find_exact_flipkart_price(
                        brand=detected_brand,
                        product_title=product_name,
                        full_text=f"{d['raw_text']} {product_name}"
                    )
                    # If Flipkart is strictly cheaper than Amazon, skip posting overpriced Amazon link
                    if flipkart_price and cp_num is not None:
                        try:
                            fk_num = float(re.sub(r'[^\d.]', '', flipkart_price))
                            if fk_num < cp_num * 0.95:
                                mark_as_posted(post_dedup, "Ignored_CheaperOnFlipkart", raw_link, aff_link)
                                continue
                        except Exception:
                            pass

                print(f"\n⚡ NEW UNIQUE DEEP DEAL:")
                print(f"   📦 Product:        {product_name}")
                if detected_brand:
                    print(f"   🏷️ Brand:          {detected_brand}")
                print(f"   💰 Current Price:   {current_price or 'Discounted'}")
                print(f"   ❌ Original Price:  {original_price or 'MRP'}")
                if flipkart_price:
                    print(f"   📊 Flipkart Price:  {flipkart_price}")
                print(f"   ⚡ Status:          {status}")
                print(f"   🛒 Link:            {aff_link}")

                # 1. ATOMIC LOCK: Pre-record in database before sending to prevent ANY race condition
                mark_as_posted(post_dedup, product_name, raw_link, aff_link)
                if item_id:
                    mark_as_posted(f"{store_type.upper()}_{item_id}", product_name, raw_link, aff_link)

                # Instant non-blocking WhatsApp alert for 🚨 price-mismatch / crazy loot deals
                if "🚨" in status:
                    wa_text = format_deal_whatsapp_text(
                        product_name=product_name,
                        current_price=current_price,
                        original_price=original_price,
                        status=status,
                        link=aff_link,
                        brand=detected_brand,
                        flipkart_price=flipkart_price,
                    )
                    send_whatsapp_async(wa_text)

                sent = send_deal_to_telegram(
                    product_name=product_name,
                    current_price=current_price,
                    original_price=original_price,
                    status=status,
                    link=aff_link,
                    brand=detected_brand,
                    flipkart_price=flipkart_price,
                    image_url=img_url
                )

                if sent:
                    print("   ✅ Sent ONE clean deal to Telegram!")
                    deals_in_round += 1
                    posted_count += 1
                else:
                    print("   ❌ Telegram delivery failed.")

                time.sleep(1)

                if limit and posted_count >= limit:
                    print(f"\n🎯 Reached limit of {limit}. Stopping.")
                    return

            if deals_in_round == 0:
                print(f"💤 All deals up-to-date. Re-checking channels in {CHECK_INTERVAL_SECONDS}s...")

            if once:
                break

            time.sleep(CHECK_INTERVAL_SECONDS)

        except Exception as e:
            print(f"\n⚠️ Engine cycle encountered unexpected error: {e}. Auto-recovering in {CHECK_INTERVAL_SECONDS}s...")
            time.sleep(CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    is_test = "--test" in sys.argv
    limit_arg = None
    for arg in sys.argv:
        if arg.startswith("--limit="):
            limit_arg = int(arg.split("=")[1])

    run_deal_engine(once=is_test, limit=limit_arg, deep=True)
