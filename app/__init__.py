"""Flask application factory, product data loader, rate limiter, and security headers."""

from __future__ import annotations

import json
import logging
import math
import sqlite3
import time
from collections import defaultdict, deque
from collections.abc import Callable
from pathlib import Path
from typing import Any

from flask import Flask, Response, jsonify, request

from app.config import (
    DEFAULT_DB_PATH,
    DEFAULT_OUTBOX_PATH,
    MAX_CONTENT_LENGTH,
    MESSAGES,
    PRODUCT_DATA_PATH,
    RATE_LIMIT_MAX_REQUESTS,
    RATE_LIMIT_WINDOW_SECONDS,
)
from app.db import init_db
from app.routes import bp as main_bp

logger = logging.getLogger(__name__)

REQUIRED_PRODUCT_KEYS = (
    "meta",
    "brand",
    "nav",
    "hero",
    "images",
    "features_section",
    "benefits_section",
    "social_proof",
    "purchase",
    "faq_section",
    "signup_section",
    "contact_section",
    "footer",
)


class RateLimiter:
    """In-memory sliding-window rate limiter keyed by endpoint and client IP.

    Designed for single-process local/demo deployments. Production deployments
    with multiple workers should use a shared store such as Redis or edge WAF
    rate limiting.
    """

    def __init__(
        self,
        *,
        max_requests: int = RATE_LIMIT_MAX_REQUESTS,
        window_seconds: int = RATE_LIMIT_WINDOW_SECONDS,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._clock = clock or time.monotonic
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def check_and_record(self, key: str) -> tuple[bool, int]:
        """Check whether a request is within budget and record it if allowed."""
        now = self._clock()
        bucket = self._buckets[key]
        cutoff = now - self.window_seconds

        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        if len(bucket) >= self.max_requests:
            retry_after = max(1, math.ceil(self.window_seconds - (now - bucket[0])))
            return False, retry_after

        bucket.append(now)
        return True, 0


def load_product_data(path: Path) -> dict[str, Any]:
    """Load and validate product.json at startup so configuration errors fail fast."""
    if not path.is_file():
        raise RuntimeError(f"Product data file not found: {path}")

    try:
        raw_text = path.read_text(encoding="utf-8")
        data = json.loads(raw_text)
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Failed to load valid JSON from {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise RuntimeError(f"Product data root in {path} must be a JSON object.")

    missing = [key for key in REQUIRED_PRODUCT_KEYS if key not in data]
    if missing:
        raise RuntimeError(f"Product data in {path} is missing required keys: {', '.join(missing)}")

    images = data.get("images")
    if not isinstance(images, list) or len(images) < 3:
        raise RuntimeError("Product data 'images' must contain at least 3 image entries.")

    purchase = data.get("purchase")
    if not isinstance(purchase, dict):
        raise RuntimeError("Product data 'purchase' must be an object.")

    price_cents = purchase.get("price_cents")
    max_quantity = purchase.get("max_quantity")
    if not isinstance(price_cents, int) or isinstance(price_cents, bool) or price_cents < 0:
        raise RuntimeError("Product data 'purchase.price_cents' must be a non-negative integer.")
    if not isinstance(max_quantity, int) or isinstance(max_quantity, bool) or max_quantity < 1:
        raise RuntimeError("Product data 'purchase.max_quantity' must be a positive integer.")

    return data


def _register_security_headers(app: Flask) -> None:
    """Attach defensive HTTP security headers and CSP to all responses."""
    csp = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self'; "
        "img-src 'self' data:; "
        "font-src 'self'; "
        "connect-src 'self'; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'none'"
    )

    @app.after_request
    def add_security_headers(response: Response) -> Response:
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=()"
        )
        # Strict CSP prevents inline scripts/styles and restricts assets to same-origin
        # (plus data: URLs for the inline SVG favicon).
        response.headers["Content-Security-Policy"] = csp
        return response


def _register_error_handlers(app: Flask) -> None:
    """Register safe error handlers that never leak stack traces."""

    def _error_response(status_code: int, message: str) -> tuple[Response | str, int]:
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": message}), status_code
        return message, status_code

    @app.errorhandler(400)
    def handle_bad_request(_error: Exception) -> tuple[Response | str, int]:
        return _error_response(400, MESSAGES["invalid_json"])

    @app.errorhandler(404)
    def handle_not_found(_error: Exception) -> tuple[Response | str, int]:
        return _error_response(404, "Resource not found.")

    @app.errorhandler(405)
    def handle_method_not_allowed(_error: Exception) -> tuple[Response | str, int]:
        return _error_response(405, "Method not allowed.")

    @app.errorhandler(413)
    def handle_payload_too_large(_error: Exception) -> tuple[Response | str, int]:
        return _error_response(413, "Request payload is too large.")

    @app.errorhandler(500)
    def handle_internal_error(error: Exception) -> tuple[Response | str, int]:
        logger.error("Unhandled server error (%s).", type(error).__name__)
        return _error_response(500, MESSAGES["service_unavailable"])


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """Application factory creating and configuring the Flask app."""
    app = Flask(__name__)

    app.config.from_mapping(
        MAX_CONTENT_LENGTH=MAX_CONTENT_LENGTH,
        DATABASE_PATH=str(DEFAULT_DB_PATH),
        OUTBOX_PATH=str(DEFAULT_OUTBOX_PATH),
        PRODUCT_DATA_PATH=str(PRODUCT_DATA_PATH),
        RATE_LIMIT_MAX_REQUESTS=RATE_LIMIT_MAX_REQUESTS,
        RATE_LIMIT_WINDOW_SECONDS=RATE_LIMIT_WINDOW_SECONDS,
        RATE_LIMIT_CLOCK=None,
    )

    if test_config:
        app.config.update(test_config)

    product_data = load_product_data(Path(app.config["PRODUCT_DATA_PATH"]))
    app.extensions["product"] = product_data

    app.extensions["rate_limiter"] = RateLimiter(
        max_requests=int(app.config["RATE_LIMIT_MAX_REQUESTS"]),
        window_seconds=int(app.config["RATE_LIMIT_WINDOW_SECONDS"]),
        clock=app.config["RATE_LIMIT_CLOCK"],
    )

    try:
        init_db(app.config["DATABASE_PATH"])
    except (sqlite3.Error, OSError) as exc:
        # Log cleanly without crashing the whole server so GET / remains readable
        # and POST routes can return a clean 500 error without exposing tracebacks.
        logger.error("Database initialization failed (%s).", type(exc).__name__)

    app.register_blueprint(main_bp)
    _register_security_headers(app)
    _register_error_handlers(app)

    return app
