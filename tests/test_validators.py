"""Unit tests for pure validation helpers (targeting 100% coverage)."""

from __future__ import annotations

from app.config import EMAIL_MAX_LEN, MESSAGE_MAX_LEN, NAME_MAX_LEN
from app.validators import (
    mask_email,
    validate_consent,
    validate_contact_payload,
    validate_email,
    validate_message,
    validate_name,
    validate_order_payload,
    validate_quantity,
    validate_subscribe_payload,
    validate_text_field,
)


def test_validate_name_valid_and_unicode() -> None:
    assert validate_name("  Ada Lovelace  ") == ("Ada Lovelace", None)
    assert validate_name("José Álvarez") == ("José Álvarez", None)
    assert validate_name("Łukasz 田中") == ("Łukasz 田中", None)
    assert validate_name("A" * NAME_MAX_LEN) == ("A" * NAME_MAX_LEN, None)


def test_validate_name_invalid_cases() -> None:
    assert validate_name(123)[1] is not None
    assert validate_name("")[1] is not None
    assert validate_name("   \t ")[1] is not None
    assert validate_name("   ")[1] is not None
    assert validate_name("A" * (NAME_MAX_LEN + 1))[1] is not None
    assert validate_name("Ada\nBcc: evil@example.com")[1] is not None
    assert validate_name("Ada\rLovelace")[1] is not None
    assert validate_name("Ada\x00Lovelace")[1] is not None
    assert validate_name("Ada\x7fLovelace")[1] is not None
    assert validate_name("Ada\x85Lovelace")[1] is not None


def test_validate_email_valid_and_normalized() -> None:
    assert validate_email("  Alice.Example+news@Example.COM ") == (
        "alice.example+news@example.com",
        None,
    )
    max_local = "a" * (EMAIL_MAX_LEN - len("@example.com"))
    assert validate_email(f"{max_local}@example.com") == (
        f"{max_local}@example.com",
        None,
    )


def test_validate_email_invalid_cases() -> None:
    bad_inputs: list[object] = [
        None,
        42,
        "",
        "   ",
        "a@b",
        "a b@c.com",
        "@c.com",
        "a@",
        "a@.com",
        "a@b.com.",
        "a@b..com",
        "a@b@c.com",
        "user\n@example.com",
        "user\r@example.com",
        "user\x00@example.com",
        f"{'a' * EMAIL_MAX_LEN}@example.com",
    ]
    for candidate in bad_inputs:
        cleaned, err = validate_email(candidate)
        assert cleaned is None
        assert err is not None


def test_validate_message_valid_and_invalid() -> None:
    valid_msg = "Hello team,\n\tCan Lumina ship with a spare cable? 💡"
    assert validate_message(f"  {valid_msg}  ") == (valid_msg, None)
    assert validate_message("1234567890") == ("1234567890", None)
    assert validate_message("a" * MESSAGE_MAX_LEN) == ("a" * MESSAGE_MAX_LEN, None)

    assert validate_message(999)[1] is not None
    assert validate_message("short")[1] is not None
    assert validate_message("   too short   ")[1] is not None
    assert validate_message("a" * (MESSAGE_MAX_LEN + 1))[1] is not None
    assert validate_message("Hello there\x00world")[1] is not None
    assert validate_message("Hello there\x7fworld")[1] is not None


def test_validate_consent() -> None:
    assert validate_consent(True) == (True, None)
    for bad in (False, None, 1, "true", []):
        assert validate_consent(bad)[1] is not None


def test_validate_quantity() -> None:
    assert validate_quantity(1) == (1, None)
    assert validate_quantity(10) == (10, None)
    for bad in (0, -1, 11, True, False, "2", 2.5, None):
        assert validate_quantity(bad)[1] is not None


def test_validate_text_field() -> None:
    assert validate_text_field(" 123 Oak St ", min_len=3, max_len=20, length_error="len") == (
        "123 Oak St",
        None,
    )
    assert validate_text_field(123, min_len=3, max_len=20, length_error="len")[1] is not None
    assert validate_text_field("ab\ncd", min_len=3, max_len=20, length_error="len")[1] is not None
    assert validate_text_field("ab", min_len=3, max_len=20, length_error="len") == (None, "len")


def test_validate_contact_payload_returns_all_errors() -> None:
    cleaned, errors = validate_contact_payload({"name": "", "email": "bad", "message": "hi"})
    assert cleaned == {}
    assert set(errors.keys()) == {"name", "email", "message"}

    ok_cleaned, ok_errors = validate_contact_payload(
        {"name": "Sam", "email": "SAM@EXAMPLE.COM", "message": "This lamp looks very neat!"}
    )
    assert ok_errors == {}
    assert ok_cleaned == {
        "name": "Sam",
        "email": "sam@example.com",
        "message": "This lamp looks very neat!",
    }


def test_validate_subscribe_payload() -> None:
    cleaned, errors = validate_subscribe_payload({"email": "bad", "consent": False})
    assert cleaned == {}
    assert set(errors.keys()) == {"email", "consent"}

    ok_cleaned, ok_errors = validate_subscribe_payload(
        {"email": "  Reader@Example.com ", "consent": True}
    )
    assert ok_errors == {}
    assert ok_cleaned == {"email": "reader@example.com", "consent": True}


def test_validate_order_payload() -> None:
    cleaned, errors = validate_order_payload(
        {
            "quantity": 0,
            "name": "",
            "email": "nope",
            "address_line1": "1",
            "city": "A",
            "postal_code": "1",
            "country": "X",
        }
    )
    assert cleaned == {}
    assert set(errors.keys()) == {
        "quantity",
        "name",
        "email",
        "address_line1",
        "city",
        "postal_code",
        "country",
    }

    ok_cleaned, ok_errors = validate_order_payload(
        {
            "quantity": 2,
            "name": "Morgan Lee",
            "email": "Morgan@Example.COM",
            "address_line1": "742 Evergreen Terrace",
            "city": "Portland",
            "postal_code": "97205",
            "country": "United States",
        }
    )
    assert ok_errors == {}
    assert ok_cleaned["quantity"] == 2
    assert ok_cleaned["email"] == "morgan@example.com"


def test_mask_email() -> None:
    assert mask_email("alice@example.com") == "al***@example.com"
    assert mask_email("ab@example.com") == "a***@example.com"
    assert mask_email("not-an-email") == "***"
