"""Build a static version of the Lumina landing page for GitHub Pages."""

from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path

from app import create_app

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "dist"
STATIC_SRC_DIR = PROJECT_ROOT / "app" / "static"


def _normalize_site_url(raw_url: str) -> str:
    cleaned = raw_url.strip()
    if not cleaned:
        return "http://localhost/"
    return cleaned if cleaned.endswith("/") else f"{cleaned}/"


def _rewrite_for_static_hosting(html: str) -> str:
    """Use relative asset paths and enable browser-only demo mode in app.js."""
    html = html.replace('<body id="top">', '<body id="top" data-static-demo="true">', 1)
    for attr in ('src="', 'href="', 'data-src="'):
        html = html.replace(f"{attr}/static/", f"{attr}static/")
    return html


def build_static_site(output_dir: Path, site_url: str) -> Path:
    """Render GET / via Flask's test client and copy static assets to output_dir."""
    normalized_url = _normalize_site_url(site_url)
    app = create_app()
    client = app.test_client()

    response = client.get("/", base_url=normalized_url)
    if response.status_code != 200:
        raise RuntimeError(f"Expected HTTP 200 rendering '/', got {response.status_code}.")

    html = _rewrite_for_static_hosting(response.get_data(as_text=True))

    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    index_path = output_dir / "index.html"
    index_path.write_text(html, encoding="utf-8")

    shutil.copytree(STATIC_SRC_DIR, output_dir / "static")
    (output_dir / ".nojekyll").write_text("", encoding="utf-8")
    return index_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build static site for GitHub Pages.")
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Output directory for generated static files (default: dist).",
    )
    parser.add_argument(
        "--site-url",
        default=os.environ.get("SITE_URL", ""),
        help="Absolute base URL for canonical/OG metadata (defaults to $SITE_URL).",
    )
    args = parser.parse_args()

    index_path = build_static_site(args.out.resolve(), args.site_url)
    print(f"Static site built: {index_path}")


if __name__ == "__main__":
    main()
