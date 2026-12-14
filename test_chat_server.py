"""Offline tests for chat_server.py and chat_ui (handlers, caching, shortcuts, DOM consistency)."""
import concurrent.futures
import io
import json
import re
from http import HTTPStatus
from pathlib import Path

import pytest

import brewbuddy
import chat_server


@pytest.fixture(autouse=True)
def clean_cache():
    chat_server.clear_cache()
    yield
    chat_server.clear_cache()


def _invoke_handler(
    method: str,
    path: str,
    body: bytes = b"",
    extra_headers: dict[str, str] | None = None,
) -> tuple[int, dict, bytes]:
    """Invoke BrewBuddyHandler HTTP methods in-memory without opening TCP sockets."""
    raw_headers = f"{method} {path} HTTP/1.1\r\nHost: localhost\r\n"
    if body:
        raw_headers += f"Content-Type: application/json\r\nContent-Length: {len(body)}\r\n"
    for key, val in (extra_headers or {}).items():
        raw_headers += f"{key}: {val}\r\n"
    raw_headers += "\r\n"

    class InMemoryHandler(chat_server.BrewBuddyHandler):
        def __init__(self):
            self.rfile = io.BytesIO(raw_headers.encode("utf-8") + body)
            self.wfile = io.BytesIO()
            self.raw_requestline = self.rfile.readline()
            self.error_message_format = ""
            self.client_address = ("127.0.0.1", 0)
            self.directory = str(chat_server.UI_DIR)
            self.headers_sent = {}
            self._headers_buffer = []
            self.status_code = None

        def send_response(self, code, message=None):
            self.status_code = int(code)

        def send_header(self, keyword, value):
            self.headers_sent[keyword.lower()] = value

        def end_headers(self):
            super().end_headers()

        def flush_headers(self):
            pass

    handler = InMemoryHandler()
    handler.parse_request()
    getattr(handler, f"do_{method}")()
    return handler.status_code, handler.headers_sent, handler.wfile.getvalue()


def test_empty_and_whitespace_messages_rejected():
    with pytest.raises(ValueError):
        chat_server.handle_chat_message("")
    with pytest.raises(ValueError):
        chat_server.handle_chat_message("   \n\t ")


def test_order_status_shortcut_works_and_never_exposes_kb_ids(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("LLM must not be called for order-status shortcut")

    monkeypatch.setattr(brewbuddy, "call_llm", boom)
    res = chat_server.handle_chat_message("My order hasn't arrived.")
    assert res["route"] == "order-status-shortcut"
    assert res["cached"] is False
    assert "retrieved" not in res
    assert "kb-" not in res["answer"].lower()


def test_repeated_question_uses_cache_without_second_llm_call(monkeypatch):
    calls = {"n": 0}

    def fake_answer(q):
        calls["n"] += 1
        return {
            "question": q,
            "answer": "Steep 1:8 coarse coffee in cold water for 12-16 hours.",
            "input_tokens": 250,
            "output_tokens": 40,
            "latency_s": 0.5,
            "route": "retrieval",
            "retrieved": ["kb-002"],
        }

    monkeypatch.setattr(brewbuddy, "answer", fake_answer)
    first = chat_server.handle_chat_message("How do I make cold brew?", now=100.0)
    second = chat_server.handle_chat_message("  how do i make   cold brew? ", now=120.0)

    assert calls["n"] == 1
    assert first["cached"] is False
    assert "retrieved" not in first
    assert second["cached"] is True
    assert second["route"] == "cache"
    assert second["answer"] == first["answer"]


def test_cache_expires_after_ttl(monkeypatch):
    calls = {"n": 0}

    def fake_answer(q):
        calls["n"] += 1
        return {
            "question": q,
            "answer": "Keep refrigerated for 7 days.",
            "input_tokens": 200,
            "output_tokens": 30,
            "latency_s": 0.4,
            "route": "retrieval",
            "retrieved": ["kb-001"],
        }

    monkeypatch.setattr(brewbuddy, "answer", fake_answer)
    chat_server.handle_chat_message("Shelf life?", now=100.0)
    chat_server.handle_chat_message("Shelf life?", now=100.0 + chat_server.CACHE_TTL_SECONDS + 1)
    assert calls["n"] == 2


def test_http_handler_health_ui_and_chat_endpoints(monkeypatch):
    def fake_answer(q):
        return {
            "question": q,
            "answer": "Mocked Brew Buddy reply.",
            "input_tokens": 100,
            "output_tokens": 20,
            "latency_s": 0.25,
            "route": "retrieval",
            "retrieved": ["kb-001"],
        }

    monkeypatch.setattr(brewbuddy, "answer", fake_answer)

    status, _, html_bytes = _invoke_handler("GET", "/")
    html = html_bytes.decode("utf-8")
    assert status == HTTPStatus.OK
    assert "Daily Brew" in html
    assert "Brew Buddy" in html
    assert "view-dashboard" in html
    assert "view-products" in html
    assert "view-offers" in html
    assert "view-chat" in html
    assert "view-about" in html

    status, _, products_bytes = _invoke_handler("GET", "/api/products")
    products_payload = json.loads(products_bytes.decode("utf-8"))
    assert status == HTTPStatus.OK
    slugs = [p["slug"] for p in products_payload["products"]]
    assert slugs == ["classic-cold-brew", "hazelnut-cold-brew"]

    status, _, offer_bytes = _invoke_handler("GET", "/api/offer")
    offer_payload = json.loads(offer_bytes.decode("utf-8"))
    assert status == HTTPStatus.OK
    assert offer_payload["code"] == "BREW15"

    status, _, storefront_bytes = _invoke_handler("GET", "/storefront/")
    assert status == HTTPStatus.OK
    assert "Daily Brew" in storefront_bytes.decode("utf-8")

    status, _, classic_json_bytes = _invoke_handler("GET", "/storefront/data/classic-cold-brew.json")
    classic_data = json.loads(classic_json_bytes.decode("utf-8"))
    assert status == HTTPStatus.OK
    assert classic_data["price"] == 540 and classic_data["mrp"] == 600

    status, _, traversal_bytes = _invoke_handler("GET", "/storefront/../.env")
    assert status == HTTPStatus.NOT_FOUND

    status, _, health_bytes = _invoke_handler("GET", "/api/health")
    health = json.loads(health_bytes.decode("utf-8"))
    assert status == HTTPStatus.OK
    assert health["status"] == "ok"
    assert "GROQ_API_KEY" not in json.dumps(health)

    status, _, chat_bytes = _invoke_handler(
        "POST", "/api/chat", json.dumps({"message": "Hello?"}).encode("utf-8")
    )
    payload = json.loads(chat_bytes.decode("utf-8"))
    assert status == HTTPStatus.OK
    assert payload["answer"] == "Mocked Brew Buddy reply."
    assert payload["cached"] is False

    status, _, err_bytes = _invoke_handler(
        "POST", "/api/chat", json.dumps({"message": "   "}).encode("utf-8")
    )
    assert status == HTTPStatus.BAD_REQUEST
    assert "error" in json.loads(err_bytes.decode("utf-8"))

    status, _, bad_json_bytes = _invoke_handler("POST", "/api/chat", b"{not json")
    assert status == HTTPStatus.BAD_REQUEST
    assert "error" in json.loads(bad_json_bytes.decode("utf-8"))


def test_empty_model_answer_raises_runtime_error(monkeypatch):
    monkeypatch.setattr(
        brewbuddy,
        "answer",
        lambda q: {
            "question": q,
            "answer": None,
            "input_tokens": 50,
            "output_tokens": 0,
            "latency_s": 0.2,
            "route": "retrieval",
            "retrieved": [],
        },
    )
    status, _, body = _invoke_handler(
        "POST", "/api/chat", json.dumps({"message": "hi"}).encode("utf-8")
    )
    assert status == HTTPStatus.SERVICE_UNAVAILABLE
    assert "empty response" in json.loads(body.decode("utf-8"))["error"].lower()


def test_timeout_returns_gateway_timeout(monkeypatch):
    class HangingFuture:
        def result(self, timeout=None):
            raise concurrent.futures.TimeoutError()

    monkeypatch.setattr(chat_server._executor, "submit", lambda *a, **k: HangingFuture())
    status, _, body = _invoke_handler(
        "POST", "/api/chat", json.dumps({"message": "hi"}).encode("utf-8")
    )
    assert status == HTTPStatus.GATEWAY_TIMEOUT
    assert "too long" in json.loads(body.decode("utf-8"))["error"].lower()


def test_all_js_get_element_by_id_targets_exist_in_html_and_no_metrics_ui():
    ui_dir = Path(__file__).parent / "chat_ui"
    html = (ui_dir / "index.html").read_text(encoding="utf-8")
    css = (ui_dir / "styles.css").read_text(encoding="utf-8")
    js = (ui_dir / "app.js").read_text(encoding="utf-8")
    html_ids = set(re.findall(r'\bid="([^"]+)"', html))
    js_ids = set(re.findall(r'document\.getElementById\("([^"]+)"\)', js))
    assert js_ids, "Expected getElementById calls in app.js"
    missing = js_ids - html_ids
    assert not missing, f"Missing DOM IDs in index.html: {missing}"
    for combined in (html, css, js):
        assert "Session Metrics" not in combined
        assert "metric" not in combined.lower()


def test_suggested_prompts_match_required_five():
    html = (Path(__file__).parent / "chat_ui" / "index.html").read_text(encoding="utf-8")
    prompts = re.findall(r'data-prompt="([^"]+)"', html)
    assert prompts == [
        "How do I make cold brew at home?",
        "cold brew khulne ke baad kitne din chalega?",
        "My order hasn't arrived.",
        "Do you have any discount code?",
        "Is it okay to drink coffee during pregnancy?",
    ]


def test_static_files_serve_with_version_query_and_no_store():
    for path in ("/", "/styles.css?v=4", "/app.js?v=4"):
        status, headers, _ = _invoke_handler("GET", path)
        assert status == HTTPStatus.OK
        assert headers.get("cache-control") == "no-store"


@pytest.mark.parametrize(
    "greeting",
    [
        "hi",
        "hii",
        "hello",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
        "namaste",
        "hello brew buddy",
        "Namaste!",
    ],
)
def test_greetings_handled_without_llm(monkeypatch, greeting):
    def boom(*a, **k):
        raise AssertionError("LLM must not be called for pure greetings")

    monkeypatch.setattr(brewbuddy, "call_llm", boom)
    res = chat_server.handle_chat_message(greeting)
    assert res["route"] == "greeting-shortcut"
    assert res["cached"] is False
    assert "brew buddy" in res["answer"].lower()


def test_greeting_prefix_with_real_question_still_retrieves():
    assert not brewbuddy.is_greeting("hi how do I make cold brew at home?")
    assert not brewbuddy.is_greeting("hello, where is my order?")


def test_opened_cold_brew_hinglish_variation_retrieves_storage():
    hits = [e["id"] for e in brewbuddy.retrieve("opened cold brew kitne din tak safe hai?")]
    assert "kb-001" in hits


@pytest.mark.parametrize(
    "query, expected",
    [
        ("कोल्ड ब्रू घर पर कैसे बनाते हैं?", "kb-002"),
        ("કોલ્ડ બ્રુ ઘરે કેવી રીતે બનાવવું?", "kb-002"),
        ("કોલ્ડ બ્રુ કેટલા દિવસ ચાલે?", "kb-001"),
    ],
)
def test_hindi_and_gujarati_queries_retrieve_expected_entries(query, expected):
    hits = [e["id"] for e in brewbuddy.retrieve(query)]
    assert expected in hits


def test_customer_auth_and_order_checkout_lifecycle(monkeypatch, tmp_path):
    monkeypatch.setattr(chat_server, "DB_PATH", tmp_path / "test_daily_brew.db")
    chat_server.init_db()

    # Unauthenticated order is rejected
    status, _, body = _invoke_handler(
        "POST",
        "/api/orders",
        json.dumps(
            {
                "full_name": "Aarav Sharma",
                "phone": "9876543210",
                "address": "42 MG Road",
                "city": "Bengaluru",
                "pincode": "560001",
                "items": [{"slug": "classic-cold-brew", "qty": 1}],
            }
        ).encode("utf-8"),
    )
    assert status == HTTPStatus.UNAUTHORIZED

    # Register customer
    status, _, reg_body = _invoke_handler(
        "POST",
        "/api/auth/register",
        json.dumps(
            {
                "name": "Aarav Sharma",
                "email": "aarav@example.com",
                "password": "secretpassword",
            }
        ).encode("utf-8"),
    )
    assert status == HTTPStatus.CREATED
    reg_data = json.loads(reg_body.decode("utf-8"))
    token = reg_data["token"]
    assert reg_data["user"]["email"] == "aarav@example.com"

    # Duplicate email rejected
    status, _, _ = _invoke_handler(
        "POST",
        "/api/auth/register",
        json.dumps(
            {
                "name": "Aarav Sharma",
                "email": "aarav@example.com",
                "password": "secretpassword",
            }
        ).encode("utf-8"),
    )
    assert status == HTTPStatus.CONFLICT

    # Session lookup works
    status, _, me_body = _invoke_handler(
        "GET", "/api/auth/me", extra_headers={"Authorization": f"Bearer {token}"}
    )
    assert status == HTTPStatus.OK
    assert json.loads(me_body.decode("utf-8"))["user"]["name"] == "Aarav Sharma"

    # Place real order with BREW15 coupon (during active Dec 2026 range)
    monkeypatch.setattr(chat_server, "_today_ist", lambda: "2026-12-14")
    status, _, order_body = _invoke_handler(
        "POST",
        "/api/orders",
        json.dumps(
            {
                "full_name": "Aarav Sharma",
                "phone": "9876543210",
                "address": "42 MG Road",
                "city": "Bengaluru",
                "pincode": "560001",
                "coupon_code": "brew15",
                "items": [{"slug": "classic-cold-brew", "qty": 2}],
            }
        ).encode("utf-8"),
        extra_headers={"Authorization": f"Bearer {token}"},
    )
    assert status == HTTPStatus.CREATED
    order = json.loads(order_body.decode("utf-8"))["order"]
    assert order["order_ref"].startswith("DB-20261214-")
    assert order["subtotal_inr"] == 1080
    assert order["discount_inr"] == 162
    assert order["total_inr"] == 918
    assert order["coupon_code"] == "BREW15"

    # Logout invalidates session token
    status, _, _ = _invoke_handler(
        "POST", "/api/auth/logout", extra_headers={"Authorization": f"Bearer {token}"}
    )
    assert status == HTTPStatus.OK
    status, _, _ = _invoke_handler(
        "GET", "/api/auth/me", extra_headers={"Authorization": f"Bearer {token}"}
    )
    assert status == HTTPStatus.UNAUTHORIZED

    # Login restores access
    status, _, login_body = _invoke_handler(
        "POST",
        "/api/auth/login",
        json.dumps({"email": "aarav@example.com", "password": "secretpassword"}).encode("utf-8"),
    )
    assert status == HTTPStatus.OK
    assert json.loads(login_body.decode("utf-8"))["token"]


def test_removed_clutter_headings_and_auth_views_present():
    html = (Path(__file__).parent / "chat_ui" / "index.html").read_text(encoding="utf-8")
    for removed in (
        "16-Hour Cold Steep",
        "Zero Added Sugar",
        "Chilled &amp; Ready",
        "Chilled & Ready",
        "Cold Brew Collection",
        "Find Your Daily Brew",
    ):
        assert removed not in html
    for view_id in ("view-auth", "view-checkout", "view-confirmation", "view-orders"):
        assert view_id in html
    for fake in ("(placeholder)", "(fictional brand)", "support@dailybrew.example", "Aarav Sharma", "cart-demo-note"):
        assert fake not in html


def test_real_db_empty_states_reviews_and_order_history(monkeypatch, tmp_path):
    monkeypatch.setattr(chat_server, "DB_PATH", tmp_path / "real_state.db")
    chat_server.init_db()

    # Fresh DB must not contain fake users, orders, or reviews
    with chat_server._connect_db() as conn:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == 0

    # Register user and verify empty orders & reviews initially
    status, _, reg_body = _invoke_handler(
        "POST",
        "/api/auth/register",
        json.dumps({"name": "Meera Iyer", "email": "meera@dailybrew.test", "password": "password123"}).encode("utf-8"),
    )
    assert status == HTTPStatus.CREATED
    token = json.loads(reg_body.decode("utf-8"))["token"]

    status, _, orders_body = _invoke_handler(
        "GET", "/api/orders", extra_headers={"Authorization": f"Bearer {token}"}
    )
    assert status == HTTPStatus.OK
    assert json.loads(orders_body.decode("utf-8"))["orders"] == []

    status, _, reviews_body = _invoke_handler("GET", "/api/reviews")
    assert status == HTTPStatus.OK
    assert json.loads(reviews_body.decode("utf-8"))["reviews"] == []

    # Submit a real review
    status, _, rev_resp = _invoke_handler(
        "POST",
        "/api/reviews",
        json.dumps({"product_slug": "classic-cold-brew", "rating": 5, "comment": "Crisp and refreshing cold brew."}).encode("utf-8"),
        extra_headers={"Authorization": f"Bearer {token}"},
    )
    assert status == HTTPStatus.CREATED
    assert json.loads(rev_resp.decode("utf-8"))["review"]["author"] == "Meera Iyer"

    status, _, detail_body = _invoke_handler("GET", "/api/products/classic-cold-brew")
    assert status == HTTPStatus.OK
    detail = json.loads(detail_body.decode("utf-8"))["product"]
    assert len(detail["reviews"]) == 1
    assert detail["reviews"][0]["author"] == "Meera Iyer"

    # Place an order and confirm GET /api/orders returns it
    monkeypatch.setattr(chat_server, "_today_ist", lambda: "2026-12-14")
    status, _, order_resp = _invoke_handler(
        "POST",
        "/api/orders",
        json.dumps(
            {
                "full_name": "Meera Iyer",
                "phone": "9876543210",
                "address": "12 Church Street",
                "city": "Bengaluru",
                "pincode": "560001",
                "items": [{"slug": "classic-cold-brew", "qty": 1}],
            }
        ).encode("utf-8"),
        extra_headers={"Authorization": f"Bearer {token}"},
    )
    assert status == HTTPStatus.CREATED
    order_ref = json.loads(order_resp.decode("utf-8"))["order"]["order_ref"]

    status, _, orders_after = _invoke_handler(
        "GET", "/api/orders", extra_headers={"Authorization": f"Bearer {token}"}
    )
    assert status == HTTPStatus.OK
    orders_list = json.loads(orders_after.decode("utf-8"))["orders"]
    assert len(orders_list) == 1
    assert orders_list[0]["order_ref"] == order_ref

    # Empty products & offers in DB must NOT auto-reseed fake records
    with chat_server._connect_db() as conn:
        conn.execute("DELETE FROM products")
        conn.execute("DELETE FROM offers")

    status, _, empty_prods = _invoke_handler("GET", "/api/products")
    assert status == HTTPStatus.OK
    assert json.loads(empty_prods.decode("utf-8"))["products"] == []

    status, _, missing_prod = _invoke_handler("GET", "/api/products/classic-cold-brew")
    assert status == HTTPStatus.NOT_FOUND

    status, _, empty_offer = _invoke_handler("GET", "/api/offer")
    assert status == HTTPStatus.NOT_FOUND
    assert json.loads(empty_offer.decode("utf-8"))["error"] == "No offers available."


def test_live_chat_includes_db_product_prices_and_offer(monkeypatch, tmp_path):
    monkeypatch.setattr(chat_server, "DB_PATH", tmp_path / "chat_live.db")
    chat_server.init_db()
    captured = {}

    def fake_call_llm(prompt, question):
        captured["prompt"] = prompt
        return ("Classic is ₹540 and Hazelnut is ₹570.", 120, 20)

    monkeypatch.setattr(brewbuddy, "call_llm", fake_call_llm)
    res = chat_server.handle_chat_message("What is the price of Hazelnut Cold Brew?")
    assert res["route"] == "retrieval"
    assert "₹570" in captured["prompt"]
    assert "₹540" in captured["prompt"]
    assert "BREW15" in captured["prompt"]


def test_product_json_files_contain_no_fake_reviews():
    for name in ("classic-cold-brew.json", "hazelnut-cold-brew.json"):
        data = json.loads((Path(__file__).parent / "storefront" / "data" / name).read_text(encoding="utf-8"))
        assert data["reviews"] == []


def test_hidden_attribute_overrides_flex_and_auth_opens_on_login_only():
    for css_path in ("chat_ui/styles.css", "storefront/styles.css"):
        css = (Path(__file__).parent / css_path).read_text(encoding="utf-8")
        assert "[hidden]" in css and "display: none !important;" in css
    html = (Path(__file__).parent / "chat_ui" / "index.html").read_text(encoding="utf-8")
    assert 'id="registerForm" class="stack-form" novalidate hidden' in html
    assert 'auth-tabs' not in html
