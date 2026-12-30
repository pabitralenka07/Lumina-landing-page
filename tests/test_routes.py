"""Integration and security tests for Flask routes and application startup."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from app import create_app


class FakeClock:
    """Injectable monotonic clock for deterministic rate-limit testing."""

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture()
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture()
def app_paths(tmp_path: Path) -> dict[str, Path]:
    return {
        "db": tmp_path / "test.sqlite3",
        "outbox": tmp_path / "outbox.log",
    }


@pytest.fixture()
def client(app_paths: dict[str, Path], clock: FakeClock):
    app = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": str(app_paths["db"]),
            "OUTBOX_PATH": str(app_paths["outbox"]),
            "RATE_LIMIT_CLOCK": clock,
        }
    )
    return app.test_client()


def test_index_renders_product_sections_and_security_headers(client) -> None:
    response = client.get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)

    assert "Lumina" in html
    assert "Thoughtful hardware features" in html
    assert "Why Lumina belongs on your desk" in html
    assert "Reserve Lumina (Mock Demo Checkout)" in html
    assert "Frequently asked questions" in html
    assert "Get notified about updates" in html
    assert "Questions? Get in touch" in html
    assert "hello@example.com" in html
    assert '"@type": "Product"' in html
    assert "aggregateRating" not in html
    assert "style=" not in html
    assert "onclick=" not in html

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "Permissions-Policy" in response.headers
    csp = response.headers["Content-Security-Policy"]
    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp


def test_contact_success_stores_db_and_masked_outbox(client, app_paths: dict[str, Path]) -> None:
    resp = client.post(
        "/api/contact",
        json={
            "name": "Taylor Reed",
            "email": "Taylor.Reed@Example.COM",
            "message": "Does Lumina support warm 2700K reading mode?",
            "website": "",
        },
    )
    assert resp.status_code == 200
    assert resp.get_json()["ok"] is True

    with sqlite3.connect(app_paths["db"]) as conn:
        rows = conn.execute("SELECT name, email, message FROM contacts").fetchall()
    assert rows == [
        ("Taylor Reed", "taylor.reed@example.com", "Does Lumina support warm 2700K reading mode?")
    ]

    outbox_text = app_paths["outbox"].read_text(encoding="utf-8")
    assert "ta***@example.com" in outbox_text
    assert "taylor.reed@example.com" not in outbox_text
    assert "Does Lumina support warm" not in outbox_text


def test_contact_validation_returns_multiple_field_errors(client) -> None:
    resp = client.post(
        "/api/contact",
        json={"name": "", "email": "bad-email", "message": "short", "website": ""},
    )
    assert resp.status_code == 422
    data = resp.get_json()
    assert data["ok"] is False
    assert set(data["errors"].keys()) == {"name", "email", "message"}


def test_contact_honeypot_looks_successful_and_stores_nothing(
    client, app_paths: dict[str, Path]
) -> None:
    resp = client.post(
        "/api/contact",
        json={
            "name": "Bot User",
            "email": "bot@example.com",
            "message": "Buy cheap links right now!",
            "website": "https://spam.example",
        },
    )
    assert resp.status_code == 200
    assert resp.get_json()["ok"] is True

    with sqlite3.connect(app_paths["db"]) as conn:
        count = conn.execute("SELECT COUNT(*) FROM contacts").fetchone()[0]
    assert count == 0
    assert not app_paths["outbox"].exists()


def test_subscribe_success_duplicate_no_leak_and_missing_consent(
    client, app_paths: dict[str, Path]
) -> None:
    first = client.post(
        "/api/subscribe",
        json={"email": "  Alex@Example.COM ", "consent": True},
    )
    assert first.status_code == 200
    assert first.get_json()["ok"] is True

    duplicate = client.post(
        "/api/subscribe",
        json={"email": "alex@example.com", "consent": True},
    )
    assert duplicate.status_code == 200
    assert duplicate.get_json() == first.get_json()

    with sqlite3.connect(app_paths["db"]) as conn:
        rows = conn.execute("SELECT email, consent FROM subscribers").fetchall()
    assert rows == [("alex@example.com", 1)]

    no_consent = client.post(
        "/api/subscribe",
        json={"email": "alex@example.com", "consent": False},
    )
    assert no_consent.status_code == 422
    assert "consent" in no_consent.get_json()["errors"]


def test_order_computes_server_totals_and_ignores_tampered_price(
    client, app_paths: dict[str, Path]
) -> None:
    resp = client.post(
        "/api/order",
        json={
            "quantity": 2,
            "name": "Jordan Park",
            "email": "jordan@example.com",
            "address_line1": "100 Main St",
            "city": "Seattle",
            "postal_code": "98101",
            "country": "USA",
            "price_cents": 1,
            "total_cents": 1,
            "shipping_cents": 0,
            "discount": 99999,
        },
    )
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["ok"] is True
    order = body["order"]
    assert order["status"] == "demo"
    assert order["order_ref"].startswith("LUM-")
    assert order["unit_price_cents"] == 12900
    assert order["subtotal_cents"] == 25800
    assert order["shipping_cents"] == 0
    assert order["tax_cents"] == 2064
    assert order["total_cents"] == 27864

    with sqlite3.connect(app_paths["db"]) as conn:
        saved = conn.execute("SELECT order_ref, status, total_cents FROM orders").fetchone()
    assert saved == (order["order_ref"], "demo", 27864)


def test_order_rejects_bad_quantity(client) -> None:
    resp = client.post(
        "/api/order",
        json={
            "quantity": 99,
            "name": "Jordan Park",
            "email": "jordan@example.com",
            "address_line1": "100 Main St",
            "city": "Seattle",
            "postal_code": "98101",
            "country": "USA",
        },
    )
    assert resp.status_code == 422
    assert "quantity" in resp.get_json()["errors"]


def test_malformed_json_and_wrong_content_type_and_cross_origin(client) -> None:
    malformed = client.post(
        "/api/contact",
        data="{not valid json",
        content_type="application/json",
    )
    assert malformed.status_code == 400

    wrong_type = client.post(
        "/api/contact",
        data="name=Ada",
        content_type="application/x-www-form-urlencoded",
    )
    assert wrong_type.status_code == 415

    cross_origin = client.post(
        "/api/contact",
        json={"name": "Ada", "email": "ada@example.com", "message": "Hello world!"},
        headers={"Origin": "https://evil.example"},
    )
    assert cross_origin.status_code == 403

    cross_fetch_site = client.post(
        "/api/contact",
        json={"name": "Ada", "email": "ada@example.com", "message": "Hello world!"},
        headers={"Sec-Fetch-Site": "cross-site"},
    )
    assert cross_fetch_site.status_code == 403


def test_rate_limit_enforced_and_resets_with_injected_clock(client, clock: FakeClock) -> None:
    payload = {"email": "rate@example.com", "consent": True}
    for _ in range(5):
        resp = client.post("/api/subscribe", json=payload)
        assert resp.status_code == 200

    limited = client.post("/api/subscribe", json=payload)
    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) >= 1

    clock.advance(61.0)
    recovered = client.post("/api/subscribe", json=payload)
    assert recovered.status_code == 200


def test_sql_injection_and_html_payloads_stored_safely(client, app_paths: dict[str, Path]) -> None:
    sqli_name = "Robert'); DROP TABLE contacts; --"
    xss_message = "<script>alert('xss')</script> Testing safe handling of HTML tags."
    resp = client.post(
        "/api/contact",
        json={
            "name": sqli_name,
            "email": "bobby@example.com",
            "message": xss_message,
            "website": "",
        },
    )
    assert resp.status_code == 200

    with sqlite3.connect(app_paths["db"]) as conn:
        rows = conn.execute("SELECT name, message FROM contacts").fetchall()
    assert rows == [(sqli_name, xss_message)]


def test_template_escapes_html_from_product_json(tmp_path: Path) -> None:
    source = Path(__file__).resolve().parents[1] / "app" / "data" / "product.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    data["hero"]["headline"] = "<script>alert('injected')</script>Safe Lamp"
    bad_json = tmp_path / "product.json"
    bad_json.write_text(json.dumps(data), encoding="utf-8")

    app = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": str(tmp_path / "db.sqlite3"),
            "OUTBOX_PATH": str(tmp_path / "outbox.log"),
            "PRODUCT_DATA_PATH": str(bad_json),
        }
    )
    resp = app.test_client().get("/")
    html = resp.get_data(as_text=True)
    assert "<script>alert('injected')</script>" not in html
    assert "&lt;script&gt;alert(&#39;injected&#39;)&lt;/script&gt;" in html


def test_missing_or_malformed_product_json_fails_fast(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError):
        create_app(
            {
                "DATABASE_PATH": str(tmp_path / "db.sqlite3"),
                "PRODUCT_DATA_PATH": str(tmp_path / "does_not_exist.json"),
            }
        )

    malformed = tmp_path / "bad.json"
    malformed.write_text("{broken", encoding="utf-8")
    with pytest.raises(RuntimeError):
        create_app(
            {
                "DATABASE_PATH": str(tmp_path / "db.sqlite3"),
                "PRODUCT_DATA_PATH": str(malformed),
            }
        )


def test_readonly_database_returns_clean_500_without_traceback(tmp_path: Path) -> None:
    db_file = tmp_path / "readonly.sqlite3"
    app = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": str(db_file),
            "OUTBOX_PATH": str(tmp_path / "outbox.log"),
        }
    )
    db_file.chmod(0o444)
    try:
        resp = app.test_client().post(
            "/api/subscribe",
            json={"email": "user@example.com", "consent": True},
        )
        assert resp.status_code == 500
        body = resp.get_json()
        assert body["ok"] is False
        assert "Traceback" not in resp.get_data(as_text=True)
    finally:
        db_file.chmod(0o644)
