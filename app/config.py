"""Application configuration constants, validation limits, pricing rules, and messages."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

PRODUCT_DATA_PATH = BASE_DIR / "data" / "product.json"
DEFAULT_DB_PATH = PROJECT_ROOT / "instance" / "lumina.sqlite3"
DEFAULT_OUTBOX_PATH = PROJECT_ROOT / "instance" / "outbox.log"

# Cap incoming request bodies at 16 KB to reduce memory exhaustion risk.
MAX_CONTENT_LENGTH = 16 * 1024

# Field validation limits (no magic numbers in validators).
NAME_MIN_LEN = 1
NAME_MAX_LEN = 80
EMAIL_MAX_LEN = 254
MESSAGE_MIN_LEN = 10
MESSAGE_MAX_LEN = 2000

ADDRESS_LINE_MIN_LEN = 3
ADDRESS_LINE_MAX_LEN = 120
CITY_MIN_LEN = 2
CITY_MAX_LEN = 80
POSTAL_CODE_MIN_LEN = 3
POSTAL_CODE_MAX_LEN = 20
COUNTRY_MIN_LEN = 2
COUNTRY_MAX_LEN = 80

ORDER_MIN_QUANTITY = 1
ORDER_MAX_QUANTITY = 10

# Server-authoritative pricing rules (integer cents + Decimal tax rate).
CURRENCY = "USD"
SHIPPING_FLAT_CENTS = 900
FREE_SHIPPING_THRESHOLD_CENTS = 15000
TAX_RATE = Decimal("0.08")

# In-memory rate limit defaults per IP and endpoint.
RATE_LIMIT_MAX_REQUESTS = 5
RATE_LIMIT_WINDOW_SECONDS = 60

# Standardized validation and API messages.
MESSAGES: dict[str, str] = {
    "invalid_json": "Request body must be a valid JSON object.",
    "unsupported_media_type": "Content-Type must be application/json.",
    "cross_origin_forbidden": "Cross-origin API requests are not allowed.",
    "rate_limit_exceeded": "Too many requests. Please wait a moment and try again.",
    "service_unavailable": "Service is temporarily unavailable. Please try again later.",
    "name_type": "Name must be text.",
    "name_required": f"Name must be between {NAME_MIN_LEN} and {NAME_MAX_LEN} characters.",
    "name_control_chars": "Name cannot contain control characters or line breaks.",
    "email_type": "Email must be text.",
    "email_control_chars": "Email cannot contain control characters or line breaks.",
    "email_length": f"Email must be {EMAIL_MAX_LEN} characters or fewer.",
    "email_invalid": "Enter a valid email address (for example, name@example.com).",
    "message_type": "Message must be text.",
    "message_control_chars": "Message contains unsupported control characters.",
    "message_length": (
        f"Message must be between {MESSAGE_MIN_LEN} and {MESSAGE_MAX_LEN} characters."
    ),
    "consent_required": "Please confirm that you want to receive updates.",
    "quantity_invalid": (
        f"Quantity must be a whole number from {ORDER_MIN_QUANTITY} to {ORDER_MAX_QUANTITY}."
    ),
    "address_type": "This field must be text.",
    "address_control_chars": "This field cannot contain control characters or line breaks.",
    "address_line1_length": (
        f"Street address must be between {ADDRESS_LINE_MIN_LEN} "
        f"and {ADDRESS_LINE_MAX_LEN} characters."
    ),
    "city_length": f"City must be between {CITY_MIN_LEN} and {CITY_MAX_LEN} characters.",
    "postal_code_length": (
        f"Postal code must be between {POSTAL_CODE_MIN_LEN} and {POSTAL_CODE_MAX_LEN} characters."
    ),
    "country_length": (
        f"Country must be between {COUNTRY_MIN_LEN} and {COUNTRY_MAX_LEN} characters."
    ),
    "contact_success": "Message recorded for this demo. No real email was sent.",
    "subscribe_success": "You are subscribed to demo product updates.",
    "order_demo_notice": (
        "Demo order recorded. No payment card was collected and no charge was made."
    ),
}
