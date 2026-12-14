"""chat_server.py: Lightweight Python stdlib HTTP server for the Brew Buddy chat UI.

Serves chat_ui/ static files and exposes POST /api/chat backed by brewbuddy.py
(Groq + BM25 + Hinglish/Indic expansion + greeting & order-status shortcuts) with
an in-memory TTL cache for repeated questions.

Run:
    python chat_server.py
    # Then open http://127.0.0.1:8000
"""
import argparse
import concurrent.futures
import datetime
import hashlib
import hmac
import json
import os
import posixpath
import re
import secrets
import sqlite3
import sys
import threading
import time
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")

import baseline
import brewbuddy

_DEFAULT_BREWBUDDY_ANSWER = brewbuddy.answer

UI_DIR = ROOT / "chat_ui"
STOREFRONT_DIR = ROOT / "storefront"
STOREFRONT_DATA_DIR = STOREFRONT_DIR / "data"
DB_PATH = ROOT / "daily_brew.db"
CACHE_TTL_SECONDS = 300
MAX_MESSAGE_LENGTH = 2000
LLM_TIMEOUT_SECONDS = 35.0
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PINCODE_PATTERN = re.compile(r"^\d{6}$")

_executor = concurrent.futures.ThreadPoolExecutor(max_workers=4)
_cache_lock = threading.Lock()
_response_cache: dict[str, dict] = {}
_db_lock = threading.Lock()


def _normalize_question(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def clear_cache() -> None:
    with _cache_lock:
        _response_cache.clear()


def _live_catalog_context() -> str:
    """Build live product & offer context from SQLite so Brew Buddy answers with actual store data."""
    products = load_products_catalog()
    offer = load_offer_config()
    lines = ["LIVE DAILY BREW STORE DATA (use these exact current prices and offers when answering):"]
    if not products:
        lines.append("- Products: No products available in the catalog right now.")
    else:
        for p in products:
            cur = p.get("currency", "₹")
            lines.append(
                f"- {p.get('name', p.get('slug'))}: Selling price {cur}{p.get('price')}, "
                f"MRP {cur}{p.get('mrp')}, Pack: {p.get('pack_info', '')}, "
                f"Ingredients: {', '.join(p.get('ingredients', []))}. "
                f"{p.get('nutrition_note', '')}"
            )
    if offer:
        today = _today_ist()
        active = str(offer.get("start_date", "")) <= today <= str(offer.get("end_date", ""))
        status = "ACTIVE NOW" if active else f"scheduled {offer.get('start_date')} to {offer.get('end_date')}"
        lines.append(
            f"- Current offer ({status}): {offer.get('title', '')} | Code: {offer.get('code', '')} | {offer.get('note', '')}"
        )
    else:
        lines.append("- Current offer: No offers available right now.")
    return "\n".join(lines)


def _answer_live_chat(question: str) -> dict:
    start = time.time()
    if brewbuddy.is_greeting(question) or brewbuddy.is_order_status(question):
        return brewbuddy.answer(question)
    hits = brewbuddy.retrieve(question)
    prompt = brewbuddy.build_prompt(hits) + "\n\n" + _live_catalog_context()
    text, tok_in, tok_out = brewbuddy.call_llm(prompt, question)
    return {
        "question": question,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "latency_s": round(time.time() - start, 2),
        "route": "retrieval",
        "retrieved": [e["id"] for e in hits],
    }


def _call_brewbuddy_with_timeout(question: str) -> dict:
    runner = _answer_live_chat if brewbuddy.answer is _DEFAULT_BREWBUDDY_ANSWER else brewbuddy.answer
    future = _executor.submit(runner, question)
    try:
        return future.result(timeout=LLM_TIMEOUT_SECONDS)
    except concurrent.futures.TimeoutError as exc:
        raise TimeoutError(
            "Brew Buddy took too long to respond (Groq rate limit or network delay). Please try again."
        ) from exc


def handle_chat_message(message: str, now: float | None = None) -> dict:
    """Validate input, check TTL cache, call brewbuddy.answer, and return safe JSON payload."""
    if not isinstance(message, str):
        raise ValueError("Message must be text.")
    cleaned = message.strip()
    if not cleaned:
        raise ValueError("Please enter a question before sending.")
    if len(cleaned) > MAX_MESSAGE_LENGTH:
        raise ValueError(f"Please keep your question under {MAX_MESSAGE_LENGTH} characters.")

    ts = time.time() if now is None else now
    cache_key = _normalize_question(cleaned)

    with _cache_lock:
        cached = _response_cache.get(cache_key)
        if cached and (ts - cached["stored_at"]) < CACHE_TTL_SECONDS:
            return {
                "answer": cached["answer"],
                "route": "cache",
                "cached": True,
            }

    result = _call_brewbuddy_with_timeout(cleaned)
    answer_text = result.get("answer")
    if not isinstance(answer_text, str) or not answer_text.strip():
        raise RuntimeError("Brew Buddy received an empty response from the model. Please try again.")
    route = result.get("route", "retrieval")

    # Never expose internal KB IDs, API keys, or prompt internals to the chat client.
    payload = {
        "answer": answer_text,
        "route": route,
        "cached": False,
    }

    with _cache_lock:
        _response_cache[cache_key] = {
            "answer": payload["answer"],
            "stored_at": ts,
        }

    return payload


def _row_to_product(row: sqlite3.Row, reviews: list[dict] | None = None) -> dict:
    return {
        "slug": row["slug"],
        "name": row["name"],
        "subtitle": row["subtitle"],
        "badge": row["badge"],
        "bottleLabel": row["bottle_label"],
        "image": row["image"],
        "gallery": json.loads(row["gallery_json"]),
        "price": int(row["price"]),
        "mrp": int(row["mrp"]),
        "currency": row["currency"],
        "pack_info": row["pack_info"],
        "description": row["description"],
        "benefits": json.loads(row["benefits_json"]),
        "ingredients": json.loads(row["ingredients_json"]),
        "nutrition_note": row["nutrition_note"],
        "how_to_serve": json.loads(row["how_to_serve_json"]),
        "faqs": json.loads(row["faqs_json"]),
        "reviews": reviews if reviews is not None else [],
    }


def _seed_catalog_once(conn: sqlite3.Connection) -> None:
    """Import configured products and offers into SQLite once when the database is first initialized."""
    flag = conn.execute("SELECT value FROM meta WHERE key = 'catalog_initialized'").fetchone()
    if flag is not None:
        return

    now = _now_iso()
    if STOREFRONT_DATA_DIR.exists():
        for path in sorted(STOREFRONT_DATA_DIR.glob("*.json")):
            if path.name == "offer.json":
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(data, dict) or not data.get("name"):
                continue
            slug = str(data.get("slug") or path.stem)
            conn.execute(
                """
                INSERT OR IGNORE INTO products (
                    slug, name, subtitle, badge, bottle_label, image, gallery_json,
                    price, mrp, currency, pack_info, description, benefits_json,
                    ingredients_json, nutrition_note, how_to_serve_json, faqs_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    slug,
                    str(data.get("name", "")),
                    str(data.get("subtitle", "")),
                    str(data.get("badge", "")),
                    str(data.get("bottleLabel", "")),
                    str(data.get("image", "")),
                    json.dumps(data.get("gallery", []), ensure_ascii=False),
                    int(data.get("price", 0)),
                    int(data.get("mrp", 0)),
                    str(data.get("currency", "₹")),
                    str(data.get("pack_info", "")),
                    str(data.get("description", "")),
                    json.dumps(data.get("benefits", []), ensure_ascii=False),
                    json.dumps(data.get("ingredients", []), ensure_ascii=False),
                    str(data.get("nutrition_note", "")),
                    json.dumps(data.get("how_to_serve", []), ensure_ascii=False),
                    json.dumps(data.get("faqs", []), ensure_ascii=False),
                    now,
                ),
            )

        offer_path = STOREFRONT_DATA_DIR / "offer.json"
        if offer_path.exists():
            try:
                offer_data = json.loads(offer_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                offer_data = None
            if isinstance(offer_data, dict) and offer_data.get("code"):
                conn.execute(
                    """
                    INSERT INTO offers (title, code, note, start_date, end_date)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        str(offer_data.get("title", "")),
                        str(offer_data.get("code", "")).upper(),
                        str(offer_data.get("note", "")),
                        str(offer_data.get("start_date", "")),
                        str(offer_data.get("end_date", "")),
                    ),
                )

    conn.execute(
        "INSERT OR REPLACE INTO meta (key, value) VALUES ('catalog_initialized', '1')"
    )


def load_products_catalog() -> list[dict]:
    """Load all products and their real customer reviews from SQLite."""
    init_db()
    with _db_lock:
        with _connect_db() as conn:
            rows = conn.execute("SELECT * FROM products").fetchall()
            review_rows = conn.execute(
                """
                SELECT product_slug, author_name, rating, comment, created_at
                FROM reviews
                ORDER BY id DESC
                """
            ).fetchall()

    reviews_by_slug: dict[str, list[dict]] = {}
    for rev in review_rows:
        reviews_by_slug.setdefault(rev["product_slug"], []).append(
            {
                "author": rev["author_name"],
                "rating": int(rev["rating"]),
                "comment": rev["comment"],
                "created_at": rev["created_at"],
            }
        )

    products = [_row_to_product(row, reviews_by_slug.get(row["slug"], [])) for row in rows]
    products.sort(key=lambda item: (0 if item.get("slug") == "classic-cold-brew" else 1, item.get("slug", "")))
    return products


def get_product_by_slug(slug: str) -> dict | None:
    clean_slug = str(slug or "").strip().lower()
    if not clean_slug:
        return None
    init_db()
    with _db_lock:
        with _connect_db() as conn:
            row = conn.execute("SELECT * FROM products WHERE slug = ?", (clean_slug,)).fetchone()
            if row is None:
                return None
            review_rows = conn.execute(
                """
                SELECT author_name, rating, comment, created_at
                FROM reviews
                WHERE product_slug = ?
                ORDER BY id DESC
                """,
                (clean_slug,),
            ).fetchall()
    reviews = [
        {
            "author": r["author_name"],
            "rating": int(r["rating"]),
            "comment": r["comment"],
            "created_at": r["created_at"],
        }
        for r in review_rows
    ]
    return _row_to_product(row, reviews)


def load_offer_config() -> dict | None:
    init_db()
    with _db_lock:
        with _connect_db() as conn:
            row = conn.execute(
                "SELECT title, code, note, start_date, end_date FROM offers ORDER BY id DESC LIMIT 1"
            ).fetchone()
            if row is None:
                return None
            return {
                "title": row["title"],
                "code": row["code"],
                "note": row["note"],
                "start_date": row["start_date"],
                "end_date": row["end_date"],
            }


def list_recent_reviews(limit: int = 6) -> list[dict]:
    init_db()
    with _db_lock:
        with _connect_db() as conn:
            rows = conn.execute(
                """
                SELECT r.id, r.product_slug, p.name AS product_name, r.author_name, r.rating, r.comment, r.created_at
                FROM reviews r
                JOIN products p ON p.slug = r.product_slug
                ORDER BY r.id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
    return [
        {
            "id": int(r["id"]),
            "product_slug": r["product_slug"],
            "product_name": r["product_name"],
            "author": r["author_name"],
            "rating": int(r["rating"]),
            "comment": r["comment"],
            "created_at": r["created_at"],
        }
        for r in rows
    ]


def create_product_review(user: dict, payload: dict) -> dict:
    slug = str(payload.get("product_slug", "")).strip().lower()
    comment = str(payload.get("comment", "")).strip()
    try:
        rating = int(payload.get("rating", 0))
    except (TypeError, ValueError) as exc:
        raise ValueError("Please choose a rating between 1 and 5.") from exc

    if not slug:
        raise ValueError("Product identifier is required.")
    if rating < 1 or rating > 5:
        raise ValueError("Rating must be between 1 and 5.")
    if len(comment) < 5 or len(comment) > 500:
        raise ValueError("Review comment must be between 5 and 500 characters.")

    init_db()
    created_at = _now_iso()
    with _db_lock:
        with _connect_db() as conn:
            prod = conn.execute("SELECT slug FROM products WHERE slug = ?", (slug,)).fetchone()
            if prod is None:
                raise LookupError("Product not found.")
            cur = conn.execute(
                """
                INSERT INTO reviews (product_slug, user_id, author_name, rating, comment, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (slug, user["id"], user["name"], rating, comment, created_at),
            )
            review_id = int(cur.lastrowid)
    clear_cache()
    return {
        "id": review_id,
        "product_slug": slug,
        "author": user["name"],
        "rating": rating,
        "comment": comment,
        "created_at": created_at,
    }


def list_customer_orders(user_id: int) -> list[dict]:
    init_db()
    with _db_lock:
        with _connect_db() as conn:
            rows = conn.execute(
                """
                SELECT order_ref, full_name, phone, address, city, pincode,
                       items_json, coupon_code, subtotal_inr, discount_inr, total_inr, created_at
                FROM orders
                WHERE user_id = ?
                ORDER BY id DESC
                """,
                (user_id,),
            ).fetchall()
    return [
        {
            "order_ref": r["order_ref"],
            "delivery": {
                "full_name": r["full_name"],
                "phone": r["phone"],
                "address": r["address"],
                "city": r["city"],
                "pincode": r["pincode"],
            },
            "items": json.loads(r["items_json"]),
            "coupon_code": r["coupon_code"] or "",
            "subtotal_inr": int(r["subtotal_inr"]),
            "discount_inr": int(r["discount_inr"]),
            "total_inr": int(r["total_inr"]),
            "created_at": r["created_at"],
        }
        for r in rows
    ]


# ------------------------------------------------------------------ customer auth & orders (SQLite)
def _connect_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _db_lock:
        with _connect_db() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    token TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS products (
                    slug TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    subtitle TEXT NOT NULL,
                    badge TEXT NOT NULL,
                    bottle_label TEXT NOT NULL,
                    image TEXT NOT NULL,
                    gallery_json TEXT NOT NULL,
                    price INTEGER NOT NULL,
                    mrp INTEGER NOT NULL,
                    currency TEXT NOT NULL,
                    pack_info TEXT NOT NULL,
                    description TEXT NOT NULL,
                    benefits_json TEXT NOT NULL,
                    ingredients_json TEXT NOT NULL,
                    nutrition_note TEXT NOT NULL,
                    how_to_serve_json TEXT NOT NULL,
                    faqs_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS offers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    code TEXT NOT NULL,
                    note TEXT NOT NULL,
                    start_date TEXT NOT NULL,
                    end_date TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_ref TEXT NOT NULL UNIQUE,
                    user_id INTEGER NOT NULL,
                    full_name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    address TEXT NOT NULL,
                    city TEXT NOT NULL,
                    pincode TEXT NOT NULL,
                    items_json TEXT NOT NULL,
                    coupon_code TEXT,
                    subtotal_inr INTEGER NOT NULL,
                    discount_inr INTEGER NOT NULL,
                    total_inr INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    product_slug TEXT NOT NULL,
                    user_id INTEGER NOT NULL,
                    author_name TEXT NOT NULL,
                    rating INTEGER NOT NULL,
                    comment TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (product_slug) REFERENCES products (slug) ON DELETE CASCADE,
                    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
                );
                """
            )
            _seed_catalog_once(conn)


def _hash_password(password: str, salt: bytes | None = None) -> str:
    salt_bytes = salt if salt is not None else os.urandom(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt_bytes, n=16384, r=8, p=1)
    return f"{salt_bytes.hex()}${digest.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, hash_hex = stored.split("$", 1)
        expected = _hash_password(password, bytes.fromhex(salt_hex))
        return hmac.compare_digest(expected, stored)
    except (ValueError, TypeError):
        return False


def _now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def _today_ist() -> str:
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    return datetime.datetime.now(ist).strftime("%Y-%m-%d")


def register_customer(name: str, email: str, password: str) -> dict:
    if not isinstance(name, str) or len(name.strip()) < 2:
        raise ValueError("Please enter your full name (at least 2 characters).")
    if not isinstance(email, str) or not EMAIL_PATTERN.match(email.strip()):
        raise ValueError("Please enter a valid email address.")
    if not isinstance(password, str) or len(password) < 6:
        raise ValueError("Password must be at least 6 characters long.")

    clean_name = name.strip()
    clean_email = email.strip().lower()
    pw_hash = _hash_password(password)
    token = secrets.token_urlsafe(32)
    created_at = _now_iso()

    init_db()
    with _db_lock:
        with _connect_db() as conn:
            existing = conn.execute("SELECT id FROM users WHERE email = ?", (clean_email,)).fetchone()
            if existing is not None:
                raise LookupError("An account with this email already exists. Please sign in.")
            cur = conn.execute(
                "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (clean_name, clean_email, pw_hash, created_at),
            )
            user_id = cur.lastrowid
            conn.execute(
                "INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)",
                (token, user_id, created_at),
            )
    return {
        "token": token,
        "user": {"id": user_id, "name": clean_name, "email": clean_email},
    }


def login_customer(email: str, password: str) -> dict:
    if not isinstance(email, str) or not EMAIL_PATTERN.match(email.strip()):
        raise ValueError("Please enter a valid email address.")
    if not isinstance(password, str) or not password:
        raise ValueError("Please enter your password.")

    clean_email = email.strip().lower()
    init_db()
    with _db_lock:
        with _connect_db() as conn:
            row = conn.execute(
                "SELECT id, name, email, password_hash FROM users WHERE email = ?",
                (clean_email,),
            ).fetchone()
            if row is None or not _verify_password(password, row["password_hash"]):
                raise PermissionError("Incorrect email or password.")
            token = secrets.token_urlsafe(32)
            conn.execute(
                "INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)",
                (token, row["id"], _now_iso()),
            )
            return {
                "token": token,
                "user": {"id": row["id"], "name": row["name"], "email": row["email"]},
            }


def get_session_user(token: str | None) -> dict | None:
    if not token:
        return None
    init_db()
    with _db_lock:
        with _connect_db() as conn:
            row = conn.execute(
                """
                SELECT u.id, u.name, u.email
                FROM sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.token = ?
                """,
                (token,),
            ).fetchone()
            return {"id": row["id"], "name": row["name"], "email": row["email"]} if row else None


def logout_session(token: str | None) -> None:
    if not token:
        return
    init_db()
    with _db_lock:
        with _connect_db() as conn:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


def place_customer_order(user: dict, payload: dict) -> dict:
    full_name = str(payload.get("full_name", "")).strip()
    phone = re.sub(r"\s+", "", str(payload.get("phone", "")).strip())
    address = str(payload.get("address", "")).strip()
    city = str(payload.get("city", "")).strip()
    pincode = str(payload.get("pincode", "")).strip()
    coupon_code = str(payload.get("coupon_code", "")).strip().upper()
    raw_items = payload.get("items")

    if len(full_name) < 2:
        raise ValueError("Please enter a recipient full name.")
    if not re.match(r"^\+?\d{10,13}$", phone):
        raise ValueError("Please enter a valid 10-digit mobile number.")
    if len(address) < 6:
        raise ValueError("Please enter a complete delivery address.")
    if len(city) < 2:
        raise ValueError("Please enter your city.")
    if not PINCODE_PATTERN.match(pincode):
        raise ValueError("Please enter a valid 6-digit PIN code.")
    if not isinstance(raw_items, list) or len(raw_items) == 0:
        raise ValueError("Your cart is empty.")

    catalog = {p["slug"]: p for p in load_products_catalog()}
    verified_items = []
    subtotal = 0
    for entry in raw_items:
        if not isinstance(entry, dict):
            raise ValueError("Invalid cart item.")
        slug = str(entry.get("slug", "")).strip().lower()
        try:
            qty = int(entry.get("qty", 0))
        except (TypeError, ValueError) as exc:
            raise ValueError("Invalid item quantity.") from exc
        if slug not in catalog or qty < 1 or qty > 20:
            raise ValueError(f"Invalid product or quantity for '{slug}'.")
        product = catalog[slug]
        unit_price = int(product["price"])
        line_total = unit_price * qty
        subtotal += line_total
        verified_items.append(
            {
                "slug": slug,
                "name": product["name"],
                "unit_price": unit_price,
                "qty": qty,
                "line_total": line_total,
            }
        )

    discount_inr = 0
    applied_coupon = ""
    if coupon_code:
        offer = load_offer_config()
        today = _today_ist()
        if (
            offer
            and coupon_code == str(offer.get("code", "")).upper()
            and str(offer.get("start_date", "")) <= today <= str(offer.get("end_date", ""))
        ):
            if subtotal <= 499:
                raise ValueError(f"Coupon {coupon_code} requires an order subtotal above ₹499.")
            discount_inr = round(subtotal * 0.15)
            applied_coupon = coupon_code
        else:
            raise ValueError(f"Coupon code '{coupon_code}' is invalid or expired.")

    total_inr = max(0, subtotal - discount_inr)
    order_ref = f"DB-{_today_ist().replace('-', '')}-{secrets.token_hex(2).upper()}"
    created_at = _now_iso()

    init_db()
    with _db_lock:
        with _connect_db() as conn:
            conn.execute(
                """
                INSERT INTO orders (
                    order_ref, user_id, full_name, phone, address, city, pincode,
                    items_json, coupon_code, subtotal_inr, discount_inr, total_inr, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    order_ref,
                    user["id"],
                    full_name,
                    phone,
                    address,
                    city,
                    pincode,
                    json.dumps(verified_items, ensure_ascii=False),
                    applied_coupon,
                    subtotal,
                    discount_inr,
                    total_inr,
                    created_at,
                ),
            )

    return {
        "order_ref": order_ref,
        "customer_email": user["email"],
        "delivery": {
            "full_name": full_name,
            "phone": phone,
            "address": address,
            "city": city,
            "pincode": pincode,
        },
        "items": verified_items,
        "coupon_code": applied_coupon,
        "subtotal_inr": subtotal,
        "discount_inr": discount_inr,
        "total_inr": total_inr,
        "created_at": created_at,
    }


class BrewBuddyHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(UI_DIR), **kwargs)

    def translate_path(self, path: str) -> str:
        raw_path = unquote(urlparse(path).path)
        if raw_path == "/storefront" or raw_path.startswith("/storefront/"):
            base_dir = STOREFRONT_DIR.resolve()
            rel = raw_path[len("/storefront"):].lstrip("/")
            if not rel:
                rel = "index.html"
        else:
            base_dir = UI_DIR.resolve()
            rel = raw_path.lstrip("/")
            if not rel:
                rel = "index.html"

        normalized = posixpath.normpath("/" + rel).lstrip("/")
        candidate = (base_dir / normalized).resolve()
        if candidate != base_dir and base_dir not in candidate.parents:
            return str(base_dir / "__forbidden__")
        return str(candidate)

    def log_message(self, format: str, *args) -> None:
        # Keep console output clean and never log request bodies or secrets.
        return

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _send_json(self, status: int, data: dict) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _bearer_token(self) -> str | None:
        auth = self.headers.get("Authorization", "")
        if auth.lower().startswith("bearer "):
            return auth[7:].strip() or None
        return None

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self._send_json(
                HTTPStatus.OK,
                {
                    "status": "ok",
                    "model": baseline.MODEL,
                },
            )
            return
        if parsed.path == "/api/auth/me":
            user = get_session_user(self._bearer_token())
            if user is None:
                self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Not signed in."})
                return
            self._send_json(HTTPStatus.OK, {"user": user})
            return
        if parsed.path == "/api/products":
            self._send_json(HTTPStatus.OK, {"products": load_products_catalog()})
            return
        if parsed.path.startswith("/api/products/"):
            slug = unquote(parsed.path[len("/api/products/"):]).strip("/")
            product = get_product_by_slug(slug)
            if product is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Product not found."})
                return
            self._send_json(HTTPStatus.OK, {"product": product})
            return
        if parsed.path == "/api/reviews":
            self._send_json(HTTPStatus.OK, {"reviews": list_recent_reviews()})
            return
        if parsed.path == "/api/orders":
            user = get_session_user(self._bearer_token())
            if user is None:
                self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Please sign in to view your orders."})
                return
            self._send_json(HTTPStatus.OK, {"orders": list_customer_orders(user["id"])})
            return
        if parsed.path == "/api/offer":
            offer = load_offer_config()
            if offer is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "No offers available."})
                return
            self._send_json(HTTPStatus.OK, offer)
            return
        if parsed.path in ("", "/"):
            self.path = "/index.html"
        elif parsed.path == "/storefront":
            self.path = "/storefront/index.html"
        super().do_GET()

    def _read_json_body(self) -> dict | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid Content-Length."})
            return None

        if length <= 0 or length > 32_768:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid request body size."})
            return None

        raw = self.rfile.read(length)
        try:
            body = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Request body must be valid JSON."})
            return None

        if not isinstance(body, dict):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "JSON body must be an object."})
            return None
        return body

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/auth/register":
            body = self._read_json_body()
            if body is None:
                return
            try:
                res = register_customer(
                    body.get("name", ""), body.get("email", ""), body.get("password", "")
                )
            except ValueError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return
            except LookupError as exc:
                self._send_json(HTTPStatus.CONFLICT, {"error": str(exc)})
                return
            self._send_json(HTTPStatus.CREATED, res)
            return

        if parsed.path == "/api/auth/login":
            body = self._read_json_body()
            if body is None:
                return
            try:
                res = login_customer(body.get("email", ""), body.get("password", ""))
            except ValueError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return
            except PermissionError as exc:
                self._send_json(HTTPStatus.UNAUTHORIZED, {"error": str(exc)})
                return
            self._send_json(HTTPStatus.OK, res)
            return

        if parsed.path == "/api/auth/logout":
            logout_session(self._bearer_token())
            self._send_json(HTTPStatus.OK, {"status": "logged_out"})
            return

        if parsed.path == "/api/orders":
            user = get_session_user(self._bearer_token())
            if user is None:
                self._send_json(
                    HTTPStatus.UNAUTHORIZED,
                    {"error": "Please sign in or create an account before placing your order."},
                )
                return
            body = self._read_json_body()
            if body is None:
                return
            try:
                order = place_customer_order(user, body)
            except ValueError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return
            self._send_json(HTTPStatus.CREATED, {"order": order})
            return

        if parsed.path == "/api/reviews":
            user = get_session_user(self._bearer_token())
            if user is None:
                self._send_json(
                    HTTPStatus.UNAUTHORIZED,
                    {"error": "Please sign in before submitting a product review."},
                )
                return
            body = self._read_json_body()
            if body is None:
                return
            try:
                review = create_product_review(user, body)
            except ValueError as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return
            except LookupError as exc:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
                return
            self._send_json(HTTPStatus.CREATED, {"review": review})
            return

        if parsed.path != "/api/chat":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
            return

        body = self._read_json_body()
        if body is None:
            return

        if "message" not in body:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Missing 'message' field."})
            return

        try:
            response = handle_chat_message(body["message"])
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return
        except TimeoutError as exc:
            print(f"[chat_server] TimeoutError: {exc}", file=sys.stderr)
            self._send_json(HTTPStatus.GATEWAY_TIMEOUT, {"error": str(exc)})
            return
        except RuntimeError as exc:
            print(f"[chat_server] RuntimeError: {exc}", file=sys.stderr)
            self._send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": str(exc)})
            return
        except Exception as exc:
            print(f"[chat_server] {type(exc).__name__}: {exc}", file=sys.stderr)
            self._send_json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"error": f"Brew Buddy error ({type(exc).__name__}). Check terminal logs and try again."},
            )
            return

        print(f"[chat_server] POST /api/chat route={response['route']} cached={response['cached']}", flush=True)
        self._send_json(HTTPStatus.OK, response)


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    # Pre-warm BM25 index so the first customer query has zero KB-loading delay.
    brewbuddy._index()
    try:
        server = ReusableThreadingHTTPServer((host, port), BrewBuddyHandler)
    except OSError as exc:
        print(
            f"Could not start server on http://{host}:{port} ({exc}).\n"
            f"Try another port: /Users/foram/Desktop/daily-brew/.venv/bin/python "
            f"/Users/foram/Desktop/daily-brew/chat_server.py --port 8080",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc
    print(f"Brew Buddy chat server running at http://{host}:{port}")
    print(f"Model: {baseline.MODEL} | Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Brew Buddy server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the Brew Buddy chat web interface.")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface to bind")
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "8000")), help="Port to listen on")
    args = parser.parse_args()
    run_server(host=args.host, port=args.port)
