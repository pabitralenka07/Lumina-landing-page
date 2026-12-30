<div align="center">

# 💡 Lumina — Smart Reading Lamp

**A modern, accessible, security-hardened product landing page built with Flask, SQLite, and progressive-enhancement Vanilla JS — deployable both as a full-stack app and as a static GitHub Pages site.**

[![Live Demo](https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-amber?style=for-the-badge&logo=github)](https://pabitralenka07.github.io/Lumina-landing-page/)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.1.3-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Tests](https://img.shields.io/badge/Tests-43%20Passing-16a34a?style=for-the-badge&logo=pytest&logoColor=white)](tests/)
[![Ruff](https://img.shields.io/badge/Code%20Style-Ruff-D7FF64?style=for-the-badge&logo=ruff&logoColor=black)](pyproject.toml)
[![GitHub Actions](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)](.github/workflows/pages.yml)

[Live Demo](https://pabitralenka07.github.io/Lumina-landing-page/) · [Features](#-features) · [Quick Start](#-quick-start) · [API Reference](#-api-reference) · [Deployment](#-deployment)

</div>

---

## 📖 Overview

**Lumina** is a fictional smart reading lamp showcase designed to demonstrate production-grade web engineering without heavy frontend frameworks. All copy, images, pricing, features, benefits, and FAQs are driven from a single source of truth ([`app/data/product.json`](app/data/product.json)), making it easy to rebrand or reuse for any product.

It runs in **two modes** from the exact same codebase:

- **🖥️ Full-Stack Mode (Flask + SQLite):** Serves server-rendered Jinja2 HTML with validated JSON APIs, server-authoritative pricing, rate limiting, and local SQLite persistence.
- **🌐 Static Mode (GitHub Pages):** Pre-renders the page via `build_static.py` into `dist/` and switches the frontend to browser-only demo mode (`data-static-demo="true"`) with matching validation and exact fixed-point pricing math.

> **ℹ️ Demo Notice:** Lumina is a fictional product. No real payments are collected, no payment card fields exist, and no external emails are sent.

---

## ✨ Features

- **🎨 Responsive, Zero-Framework UI:** Fluid CSS typography & spacing tokens, automatic dark/light mode (`prefers-color-scheme`), high-contrast support (`prefers-contrast: more`), and reduced-motion respect (`prefers-reduced-motion`).
- **♿ Accessibility First:** Skip link, semantic landmarks, ≥44px touch targets, `aria-live` gallery captions and price estimates, `aria-invalid` / `aria-describedby` form errors, keyboard arrow navigation on gallery thumbnails, and `<noscript>` fallbacks.
- **🖼️ Interactive Product Gallery:** Custom SVG product illustrations (`hero`, `detail`, `in-use`) with accessible thumbnail switching.
- **🛒 Mock Checkout Dialog:** Native HTML `<dialog>` checkout with live subtotal, shipping, tax, and total estimates plus server-authoritative confirmation refs (`LUM-XXXXXXXX`).
- **🧮 Exact Currency Math:** Integer cents + `Decimal` (`ROUND_HALF_UP`) on the backend and matching fixed-point half-up rounding on the frontend — zero binary floating-point drift.
- **📋 Single-File Content Management:** Edit [`app/data/product.json`](app/data/product.json) to swap the entire product catalog, validated fail-fast at startup.
- **🔍 SEO & Structured Data:** Open Graph, Twitter Card, canonical URLs, and Schema.org `Product` JSON-LD metadata.

---

## 🛡️ Security Highlights

| Control | Implementation |
| --- | --- |
| **Content Security Policy** | Strict CSP (`default-src 'self'`, no inline scripts/styles, `frame-ancestors 'none'`) |
| **Security Headers** | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy` |
| **SQL Injection Protection** | Parameterized SQLite queries exclusively (no string interpolation) |
| **Request Hardening** | 16 KB `MAX_CONTENT_LENGTH`, strict `application/json` enforcement, `Origin` & `Sec-Fetch-Site` checks |
| **Rate Limiting** | In-memory sliding-window limiter (5 requests / 60s per IP and endpoint) with `Retry-After` header |
| **Anti-Spam & Privacy** | Silent honeypot field on `/api/contact`, enumeration-safe `/api/subscribe`, masked emails in logs |
| **Input Validation** | Pure validators rejecting control characters, header-injection characters, and `bool`-as-`int` edge cases |

> For multi-worker production deployments, replace the in-memory `RateLimiter` with a shared store (e.g., Redis) or edge WAF rules, and add per-session CSRF tokens if introducing cookie-based authentication.

---

## 🗂️ Project Structure

```text
Lumina-landing-page/
├── .github/
│   └── workflows/
│       └── pages.yml            # Automated build & deploy to GitHub Pages
├── app/
│   ├── __init__.py              # App factory, product loader, CSP headers, RateLimiter
│   ├── config.py                # Constants, validation limits, pricing rules, messages
│   ├── db.py                    # Parameterized SQLite persistence helpers
│   ├── pricing.py               # Server-authoritative integer-cent & Decimal pricing
│   ├── routes.py                # GET / and JSON API endpoints
│   ├── validators.py            # Pure, independent field-level validators
│   ├── data/
│   │   └── product.json         # Single source of truth for all product content
│   ├── static/
│   │   ├── css/styles.css       # Design tokens, dark/light themes, responsive grid
│   │   ├── img/                 # Custom SVG product illustrations
│   │   └── js/app.js            # Progressive enhancement & static demo mode
│   └── templates/
│       └── index.html           # Accessible Jinja2 landing page template
├── tests/
│   ├── test_pricing.py          # Pricing & rounding edge-case tests
│   ├── test_routes.py           # API, headers, rate limit & honeypot tests
│   └── test_validators.py       # Field validation & email masking tests
├── build_static.py              # Pre-renders Flask app into dist/ for GitHub Pages
├── pyproject.toml               # Pytest, coverage, and Ruff configuration
├── requirements.txt             # Pinned Python dependencies
└── .gitignore
```

---

## 🚀 Quick Start

### Prerequisites

- Python **3.11+**
- Git

### 1. Clone the repository

```bash
git clone https://github.com/pabitralenka07/Lumina-landing-page.git
cd Lumina-landing-page
```

### 2. Set up the virtual environment & install dependencies

```bash
python3.11 -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows PowerShell

pip install -r requirements.txt
```

### 3. Run the Flask development server

```bash
flask --app app:create_app run --debug
```

Open **http://127.0.0.1:5000** in your browser. Demo submissions are stored locally in `instance/lumina.sqlite3` and masked delivery entries are written to `instance/outbox.log`.

---

## 🔌 API Reference

All `POST` endpoints require `Content-Type: application/json`, enforce same-origin headers when present, and return structured JSON responses.

| Method | Endpoint | Purpose | Success Status |
| --- | --- | --- | --- |
| `GET` | `/` | Render the landing page | `200 OK` |
| `POST` | `/api/contact` | Validate & store a demo contact message (with silent honeypot) | `200 OK` |
| `POST` | `/api/subscribe` | Record a product-update signup (non-enumerating upsert) | `200 OK` |
| `POST` | `/api/order` | Calculate authoritative pricing & record a demo order | `201 Created` |

### Pricing Rules (Server-Authoritative)

- **Unit price:** `$129.00` (`12900` cents) — configurable in [`app/data/product.json`](app/data/product.json)
- **Shipping:** `$9.00` flat rate, **free** on subtotals of `$150.00` or more
- **Tax:** `8%` calculated on subtotal using `Decimal` with `ROUND_HALF_UP`
- **Quantity limits:** `1–10` per demo order

<details>
<summary><strong>Example: <code>POST /api/order</code></strong></summary>

```json
// Request
{
  "quantity": 2,
  "name": "Alex Reader",
  "email": "alex@example.com",
  "address_line1": "123 Reading Way",
  "city": "Booktown",
  "postal_code": "10001",
  "country": "United States"
}

// Response (201 Created)
{
  "ok": true,
  "order": {
    "order_ref": "LUM-A1B2C3D4",
    "status": "demo",
    "quantity": 2,
    "currency": "USD",
    "subtotal_cents": 25800,
    "shipping_cents": 0,
    "tax_cents": 2064,
    "total_cents": 27864,
    "formatted": {
      "unit_price": "$129.00",
      "subtotal": "$258.00",
      "shipping": "$0.00",
      "tax": "$20.64",
      "total": "$278.64"
    }
  }
}
```

</details>

---

## 🧪 Testing & Linting

Run the full test suite and linter with:

```bash
# Run pytest (43 unit & integration tests)
pytest

# Run tests with branch coverage report
pytest --cov=app --cov-report=term-missing

# Check code style and lint rules with Ruff
ruff check .
```

---

## 🌍 Deployment

### Option 1: GitHub Pages (Automated Static Build)

This repository includes a ready-to-use GitHub Actions workflow at [`.github/workflows/pages.yml`](.github/workflows/pages.yml).

1. Go to **Settings → Pages** in your GitHub repository.
2. Under **Build and deployment**, set **Source** to **GitHub Actions**.
3. Push to `main` (or trigger **Deploy to GitHub Pages** manually in the **Actions** tab).

To preview the exact static build locally:

```bash
python build_static.py --out dist
python -m http.server 8000 --directory dist
```

Then visit **http://127.0.0.1:8000**.

### Option 2: Full-Stack Python Host

To run with the live Flask API and SQLite backend, deploy to a platform that supports Python WSGI apps (e.g., Render, Railway, Fly.io, or PythonAnywhere). For production, serve with a WSGI server like Gunicorn and configure persistent storage or a managed database.

---

## 🎨 Customization

All product details live in [`app/data/product.json`](app/data/product.json):

- Page `<title>`, meta description, theme color, and Open Graph image
- Brand name, tagline, navigation links, and hero copy
- Product gallery images, alt text, and captions
- Features, benefits, FAQ items, social proof notes, and footer disclaimers
- Unit price (`price_cents`), currency, and `max_quantity`

Startup validation in [`app/__init__.py`](app/__init__.py) checks required keys and data types so misconfigurations fail fast.

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome!

1. Fork the repository
2. Create a feature branch (`git checkout -b feat/my-change`)
3. Commit your changes (`git commit -m "Add my change"`)
4. Run `pytest` and `ruff check .`
5. Push the branch and open a Pull Request

---

## 📄 License

This project is open source and available for learning, portfolio showcases, and customization.

<div align="center">
  <br />
  <sub>Built with care for clean architecture, accessibility, and practical web security. ✨</sub>
</div>
