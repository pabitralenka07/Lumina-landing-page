"""HTTP routes for the Lumina landing page and JSON API endpoints."""

from __future__ import annotations

import logging
import secrets
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from flask import Blueprint, Response, current_app, jsonify, render_template, request

from app.config import (
    CURRENCY,
    FREE_SHIPPING_THRESHOLD_CENTS,
    MESSAGES,
    SHIPPING_FLAT_CENTS,
    TAX_RATE,
)
from app.db import insert_contact, insert_order, upsert_subscriber
from app.pricing import calculate_order_pricing, format_cents
from app.validators import (
    mask_email,
    validate_contact_payload,
    validate_order_payload,
    validate_subscribe_payload,
)

bp = Blueprint("main", __name__)
logger = logging.getLogger(__name__)


def _utc_now_iso() -> str:
    """Return the current UTC timestamp in ISO-8601 format."""
    return datetime.now(UTC).isoformat()


def _is_same_origin_request() -> bool:
    """Verify Origin and Sec-Fetch-Site headers match same-origin expectations.

    Because every state-changing endpoint accepts only ``application/json`` (which
    triggers a CORS preflight for cross-origin requests) and does not rely on
    ambient cookie authentication, checking ``Origin`` and ``Sec-Fetch-Site``
    when present blocks cross-site requests for this stateless demo. A
    production site using cookie-backed sessions should also add per-session
    CSRF tokens (for example, Synchronizer Token or Double-Submit Cookie).
    """
    sec_fetch_site = request.headers.get("Sec-Fetch-Site")
    if sec_fetch_site and sec_fetch_site.lower() not in ("same-origin", "none"):
        return False

    origin = request.headers.get("Origin")
    if origin:
        parsed_origin = urlparse(origin)
        parsed_host = urlparse(request.host_url)
        if parsed_origin.scheme != parsed_host.scheme or parsed_origin.netloc != parsed_host.netloc:
            return False

    return True


def _parse_api_post(endpoint_key: str) -> tuple[dict[str, Any] | None, tuple[Response, int] | None]:
    """Enforce rate limiting, JSON content type, same-origin checks, and body parsing."""
    rate_limiter = current_app.extensions["rate_limiter"]
    client_ip = request.remote_addr or "unknown"
    allowed, retry_after = rate_limiter.check_and_record(f"{endpoint_key}:{client_ip}")
    if not allowed:
        response = jsonify({"ok": False, "error": MESSAGES["rate_limit_exceeded"]})
        response.headers["Retry-After"] = str(retry_after)
        return None, (response, 429)

    if not request.is_json:
        return None, (jsonify({"ok": False, "error": MESSAGES["unsupported_media_type"]}), 415)

    if not _is_same_origin_request():
        return None, (jsonify({"ok": False, "error": MESSAGES["cross_origin_forbidden"]}), 403)

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return None, (jsonify({"ok": False, "error": MESSAGES["invalid_json"]}), 400)

    return payload, None


def _append_outbox_log(outbox_path: Path, *, name: str, email: str, message_len: int) -> None:
    """Append a masked demo delivery entry to outbox.log without sending real email."""
    outbox_path.parent.mkdir(parents=True, exist_ok=True)
    line = (
        f"{_utc_now_iso()} | DEMO_OUTBOX | to=hello@example.com | "
        f"from={mask_email(email)} | name_len={len(name)} | message_chars={message_len}\n"
    )
    with outbox_path.open("a", encoding="utf-8") as handle:
        handle.write(line)


@bp.get("/")
def index() -> str:
    """Render the single-page marketing site from product.json."""
    product: dict[str, Any] = current_app.extensions["product"]
    purchase = product["purchase"]
    currency = purchase.get("currency", CURRENCY)
    unit_price_cents = purchase["price_cents"]

    pricing_meta = {
        "unit_price_cents": unit_price_cents,
        "unit_price_formatted": format_cents(unit_price_cents, currency),
        "shipping_flat_cents": SHIPPING_FLAT_CENTS,
        "shipping_flat_formatted": format_cents(SHIPPING_FLAT_CENTS, currency),
        "free_shipping_threshold_cents": FREE_SHIPPING_THRESHOLD_CENTS,
        "free_shipping_threshold_formatted": format_cents(FREE_SHIPPING_THRESHOLD_CENTS, currency),
        "tax_rate": str(TAX_RATE),
        "tax_rate_percent": f"{(TAX_RATE * 100):.0f}%",
        "currency": currency,
    }

    json_ld = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": product["brand"]["name"],
        "description": product["meta"]["description"],
        "image": [request.url_root.rstrip("/") + img["src"] for img in product["images"]],
        "offers": {
            "@type": "Offer",
            "priceCurrency": currency,
            "price": f"{unit_price_cents / 100:.2f}",
            "availability": "https://schema.org/InStock",
        },
    }

    return render_template(
        "index.html",
        product=product,
        pricing=pricing_meta,
        json_ld=json_ld,
    )


@bp.post("/api/contact")
def submit_contact() -> tuple[Response, int]:
    """Validate and store a demo contact inquiry (with silent honeypot handling)."""
    payload, error_response = _parse_api_post("contact")
    if error_response is not None:
        return error_response
    assert payload is not None

    honeypot = payload.get("website", "")
    if not isinstance(honeypot, str):
        return jsonify({"ok": False, "error": MESSAGES["invalid_json"]}), 400

    # If the hidden honeypot field is filled, return a normal success response
    # without storing anything so automated bots cannot tell they were caught.
    if honeypot.strip():
        logger.info("Filtered contact submission via honeypot.")
        return jsonify({"ok": True, "message": MESSAGES["contact_success"]}), 200

    cleaned, errors = validate_contact_payload(payload)
    if errors:
        return jsonify({"ok": False, "errors": errors}), 422

    db_path = Path(current_app.config["DATABASE_PATH"])
    outbox_path = Path(current_app.config["OUTBOX_PATH"])
    try:
        insert_contact(
            db_path,
            name=cleaned["name"],
            email=cleaned["email"],
            message=cleaned["message"],
            created_at=_utc_now_iso(),
        )
        _append_outbox_log(
            outbox_path,
            name=cleaned["name"],
            email=cleaned["email"],
            message_len=len(cleaned["message"]),
        )
    except (sqlite3.Error, OSError):
        logger.error(
            "Failed to persist contact submission for %s.",
            mask_email(cleaned["email"]),
        )
        return jsonify({"ok": False, "error": MESSAGES["service_unavailable"]}), 500

    return jsonify({"ok": True, "message": MESSAGES["contact_success"]}), 200


@bp.post("/api/subscribe")
def submit_subscribe() -> tuple[Response, int]:
    """Validate and record a product-update subscription without account enumeration."""
    payload, error_response = _parse_api_post("subscribe")
    if error_response is not None:
        return error_response
    assert payload is not None

    cleaned, errors = validate_subscribe_payload(payload)
    if errors:
        return jsonify({"ok": False, "errors": errors}), 422

    db_path = Path(current_app.config["DATABASE_PATH"])
    email = str(cleaned["email"])
    consent = bool(cleaned["consent"])
    try:
        # Return the exact same success payload regardless of whether the email
        # was newly added or already present so callers cannot enumerate signups.
        upsert_subscriber(
            db_path,
            email=email,
            consent=consent,
            created_at=_utc_now_iso(),
        )
    except (sqlite3.Error, OSError):
        logger.error("Failed to persist subscription for %s.", mask_email(email))
        return jsonify({"ok": False, "error": MESSAGES["service_unavailable"]}), 500

    return jsonify({"ok": True, "message": MESSAGES["subscribe_success"]}), 200


@bp.post("/api/order")
def submit_order() -> tuple[Response, int]:
    """Validate a mock checkout request and calculate pricing strictly on the server."""
    payload, error_response = _parse_api_post("order")
    if error_response is not None:
        return error_response
    assert payload is not None

    product: dict[str, Any] = current_app.extensions["product"]
    purchase = product["purchase"]
    max_quantity = int(purchase["max_quantity"])
    unit_price_cents = int(purchase["price_cents"])
    currency = str(purchase.get("currency", CURRENCY))

    cleaned, errors = validate_order_payload(payload, max_quantity=max_quantity)
    if errors:
        return jsonify({"ok": False, "errors": errors}), 422

    quantity = int(cleaned["quantity"])
    # Always compute prices from trusted product.json and server config; any
    # client-supplied price, discount, shipping, or total fields are ignored.
    pricing = calculate_order_pricing(
        quantity,
        unit_price_cents,
        currency=currency,
        max_quantity=max_quantity,
    )

    order_ref = f"LUM-{secrets.token_hex(4).upper()}"
    db_path = Path(current_app.config["DATABASE_PATH"])
    customer_email = str(cleaned["email"])
    try:
        insert_order(
            db_path,
            order_ref=order_ref,
            quantity=pricing.quantity,
            unit_price_cents=pricing.unit_price_cents,
            subtotal_cents=pricing.subtotal_cents,
            shipping_cents=pricing.shipping_cents,
            tax_cents=pricing.tax_cents,
            total_cents=pricing.total_cents,
            currency=pricing.currency,
            status="demo",
            customer_name=str(cleaned["name"]),
            customer_email=customer_email,
            address_line1=str(cleaned["address_line1"]),
            city=str(cleaned["city"]),
            postal_code=str(cleaned["postal_code"]),
            country=str(cleaned["country"]),
            created_at=_utc_now_iso(),
        )
    except (sqlite3.Error, OSError):
        logger.error("Failed to persist demo order for %s.", mask_email(customer_email))
        return jsonify({"ok": False, "error": MESSAGES["service_unavailable"]}), 500

    return (
        jsonify(
            {
                "ok": True,
                "order": {
                    "order_ref": order_ref,
                    "status": "demo",
                    "quantity": pricing.quantity,
                    "currency": pricing.currency,
                    "unit_price_cents": pricing.unit_price_cents,
                    "subtotal_cents": pricing.subtotal_cents,
                    "shipping_cents": pricing.shipping_cents,
                    "tax_cents": pricing.tax_cents,
                    "total_cents": pricing.total_cents,
                    "formatted": {
                        "unit_price": format_cents(pricing.unit_price_cents, pricing.currency),
                        "subtotal": format_cents(pricing.subtotal_cents, pricing.currency),
                        "shipping": format_cents(pricing.shipping_cents, pricing.currency),
                        "tax": format_cents(pricing.tax_cents, pricing.currency),
                        "total": format_cents(pricing.total_cents, pricing.currency),
                    },
                    "notice": MESSAGES["order_demo_notice"],
                },
            }
        ),
        201,
    )
