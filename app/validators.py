"""Pure input validation functions with no Flask dependencies.

Each field is validated independently so forms receive all field-level errors
in a single response.
"""

from __future__ import annotations

from app.config import (
    ADDRESS_LINE_MAX_LEN,
    ADDRESS_LINE_MIN_LEN,
    CITY_MAX_LEN,
    CITY_MIN_LEN,
    COUNTRY_MAX_LEN,
    COUNTRY_MIN_LEN,
    EMAIL_MAX_LEN,
    MESSAGE_MAX_LEN,
    MESSAGE_MIN_LEN,
    MESSAGES,
    NAME_MAX_LEN,
    NAME_MIN_LEN,
    ORDER_MAX_QUANTITY,
    ORDER_MIN_QUANTITY,
    POSTAL_CODE_MAX_LEN,
    POSTAL_CODE_MIN_LEN,
)


def _has_disallowed_control_chars(value: str, *, allow_newlines_and_tabs: bool = False) -> bool:
    """Return True if value contains ASCII or C1 control characters."""
    for ch in value:
        code = ord(ch)
        if allow_newlines_and_tabs and ch in ("\n", "\r", "\t"):
            continue
        if code < 32 or code == 127 or 0x80 <= code <= 0x9F:
            return True
    return False


def validate_name(raw: object) -> tuple[str | None, str | None]:
    """Validate a person's name (1-80 chars after strip, no control characters)."""
    if not isinstance(raw, str):
        return None, MESSAGES["name_type"]

    # Reject newlines and control characters in names so email header injection
    # would be impossible if real email sending is wired up later.
    if _has_disallowed_control_chars(raw):
        return None, MESSAGES["name_control_chars"]

    cleaned = raw.strip()
    if not (NAME_MIN_LEN <= len(cleaned) <= NAME_MAX_LEN):
        return None, MESSAGES["name_required"]

    return cleaned, None


def validate_email(raw: object) -> tuple[str | None, str | None]:
    """Validate and normalize an email address using a practical pattern check."""
    if not isinstance(raw, str):
        return None, MESSAGES["email_type"]

    # Reject newlines and control characters to block SMTP/header injection if
    # real email delivery is ever added later.
    if _has_disallowed_control_chars(raw):
        return None, MESSAGES["email_control_chars"]

    cleaned = raw.strip().lower()
    if not cleaned:
        return None, MESSAGES["email_invalid"]

    if len(cleaned) > EMAIL_MAX_LEN:
        return None, MESSAGES["email_length"]

    # Intentionally use a practical pattern check (one '@', a dot in the domain,
    # no spaces) instead of full RFC 5322 parsing, which accepts edge cases that
    # users almost never enter intentionally and adds needless complexity.
    if any(ch.isspace() for ch in cleaned):
        return None, MESSAGES["email_invalid"]

    parts = cleaned.split("@")
    if len(parts) != 2:
        return None, MESSAGES["email_invalid"]

    local_part, domain = parts
    if not local_part or not domain:
        return None, MESSAGES["email_invalid"]

    if "." not in domain or domain.startswith(".") or domain.endswith(".") or ".." in domain:
        return None, MESSAGES["email_invalid"]

    return cleaned, None


def validate_message(raw: object) -> tuple[str | None, str | None]:
    """Validate contact message text (10-2000 chars after strip)."""
    if not isinstance(raw, str):
        return None, MESSAGES["message_type"]

    if _has_disallowed_control_chars(raw, allow_newlines_and_tabs=True):
        return None, MESSAGES["message_control_chars"]

    cleaned = raw.strip()
    if not (MESSAGE_MIN_LEN <= len(cleaned) <= MESSAGE_MAX_LEN):
        return None, MESSAGES["message_length"]

    return cleaned, None


def validate_consent(raw: object) -> tuple[bool | None, str | None]:
    """Validate that marketing/update consent is explicitly boolean True."""
    if not isinstance(raw, bool) or raw is not True:
        return None, MESSAGES["consent_required"]
    return True, None


def validate_quantity(
    raw: object,
    *,
    min_quantity: int = ORDER_MIN_QUANTITY,
    max_quantity: int = ORDER_MAX_QUANTITY,
) -> tuple[int | None, str | None]:
    """Validate order quantity as an integer within the allowed range."""
    # Explicitly exclude bool because isinstance(True, int) is True in Python.
    if not isinstance(raw, int) or isinstance(raw, bool):
        return None, f"Quantity must be a whole number from {min_quantity} to {max_quantity}."

    if not (min_quantity <= raw <= max_quantity):
        return None, f"Quantity must be a whole number from {min_quantity} to {max_quantity}."

    return raw, None


def validate_text_field(
    raw: object,
    *,
    min_len: int,
    max_len: int,
    length_error: str,
) -> tuple[str | None, str | None]:
    """Validate a single-line text field such as a street address or city."""
    if not isinstance(raw, str):
        return None, MESSAGES["address_type"]

    if _has_disallowed_control_chars(raw):
        return None, MESSAGES["address_control_chars"]

    cleaned = raw.strip()
    if not (min_len <= len(cleaned) <= max_len):
        return None, length_error

    return cleaned, None


def _record_field(
    field_name: str,
    result: tuple[object | None, str | None],
    cleaned: dict[str, object],
    errors: dict[str, str],
) -> None:
    """Record either the validated value or the validation error for one field."""
    value, err = result
    if err is not None:
        errors[field_name] = err
    else:
        cleaned[field_name] = value


def validate_contact_payload(data: dict[str, object]) -> tuple[dict[str, str], dict[str, str]]:
    """Validate all fields of a contact form submission independently."""
    cleaned: dict[str, object] = {}
    errors: dict[str, str] = {}

    _record_field("name", validate_name(data.get("name")), cleaned, errors)
    _record_field("email", validate_email(data.get("email")), cleaned, errors)
    _record_field("message", validate_message(data.get("message")), cleaned, errors)

    return {k: str(v) for k, v in cleaned.items()}, errors


def validate_subscribe_payload(
    data: dict[str, object],
) -> tuple[dict[str, object], dict[str, str]]:
    """Validate a newsletter/updates signup payload independently."""
    cleaned: dict[str, object] = {}
    errors: dict[str, str] = {}

    _record_field("email", validate_email(data.get("email")), cleaned, errors)
    _record_field("consent", validate_consent(data.get("consent")), cleaned, errors)

    return cleaned, errors


def validate_order_payload(
    data: dict[str, object],
    *,
    max_quantity: int = ORDER_MAX_QUANTITY,
) -> tuple[dict[str, object], dict[str, str]]:
    """Validate all fields of a mock checkout order independently."""
    cleaned: dict[str, object] = {}
    errors: dict[str, str] = {}

    _record_field(
        "quantity",
        validate_quantity(data.get("quantity"), max_quantity=max_quantity),
        cleaned,
        errors,
    )
    _record_field("name", validate_name(data.get("name")), cleaned, errors)
    _record_field("email", validate_email(data.get("email")), cleaned, errors)

    address_specs = (
        ("address_line1", ADDRESS_LINE_MIN_LEN, ADDRESS_LINE_MAX_LEN, "address_line1_length"),
        ("city", CITY_MIN_LEN, CITY_MAX_LEN, "city_length"),
        ("postal_code", POSTAL_CODE_MIN_LEN, POSTAL_CODE_MAX_LEN, "postal_code_length"),
        ("country", COUNTRY_MIN_LEN, COUNTRY_MAX_LEN, "country_length"),
    )
    for field_name, min_len, max_len, error_key in address_specs:
        _record_field(
            field_name,
            validate_text_field(
                data.get(field_name),
                min_len=min_len,
                max_len=max_len,
                length_error=MESSAGES[error_key],
            ),
            cleaned,
            errors,
        )

    return cleaned, errors


def mask_email(email: str) -> str:
    """Mask an email address so server logs never store full user emails."""
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    prefix = local[:2] if len(local) > 2 else local[:1]
    return f"{prefix}***@{domain}"
