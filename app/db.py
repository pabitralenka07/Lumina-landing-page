"""SQLite persistence helpers using parameterized queries only (no ORM)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS contacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS subscribers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    consent INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_ref TEXT NOT NULL UNIQUE,
    quantity INTEGER NOT NULL,
    unit_price_cents INTEGER NOT NULL,
    subtotal_cents INTEGER NOT NULL,
    shipping_cents INTEGER NOT NULL,
    tax_cents INTEGER NOT NULL,
    total_cents INTEGER NOT NULL,
    currency TEXT NOT NULL,
    status TEXT NOT NULL,
    customer_name TEXT NOT NULL,
    customer_email TEXT NOT NULL,
    address_line1 TEXT NOT NULL,
    city TEXT NOT NULL,
    postal_code TEXT NOT NULL,
    country TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def get_connection(db_path: str | Path) -> sqlite3.Connection:
    """Open a SQLite connection configured with Row access."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str | Path) -> None:
    """Create the SQLite database directory and tables if they do not exist."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with get_connection(path) as conn:
        conn.executescript(SCHEMA_SQL)


def insert_contact(
    db_path: str | Path,
    *,
    name: str,
    email: str,
    message: str,
    created_at: str,
) -> int:
    """Persist a validated contact inquiry and return its row ID."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO contacts (name, email, message, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (name, email, message, created_at),
        )
        return int(cursor.lastrowid)


def upsert_subscriber(
    db_path: str | Path,
    *,
    email: str,
    consent: bool,
    created_at: str,
) -> bool:
    """Insert a normalized subscriber email, returning True if newly inserted."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO subscribers (email, consent, created_at)
            VALUES (?, ?, ?)
            ON CONFLICT(email) DO NOTHING
            """,
            (email, int(consent), created_at),
        )
        return cursor.rowcount == 1


def insert_order(
    db_path: str | Path,
    *,
    order_ref: str,
    quantity: int,
    unit_price_cents: int,
    subtotal_cents: int,
    shipping_cents: int,
    tax_cents: int,
    total_cents: int,
    currency: str,
    status: str,
    customer_name: str,
    customer_email: str,
    address_line1: str,
    city: str,
    postal_code: str,
    country: str,
    created_at: str,
) -> int:
    """Persist a demo order record and return its row ID."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO orders (
                order_ref, quantity, unit_price_cents, subtotal_cents,
                shipping_cents, tax_cents, total_cents, currency, status,
                customer_name, customer_email, address_line1, city,
                postal_code, country, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order_ref,
                quantity,
                unit_price_cents,
                subtotal_cents,
                shipping_cents,
                tax_cents,
                total_cents,
                currency,
                status,
                customer_name,
                customer_email,
                address_line1,
                city,
                postal_code,
                country,
                created_at,
            ),
        )
        return int(cursor.lastrowid)
