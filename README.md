# Lumina — Smart Reading Lamp Landing Page

Demo product landing page built with Flask, SQLite, vanilla JavaScript, and responsive CSS. All product content lives in `app/data/product.json`.

## Run locally (Flask backend)

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
flask --app app:create_app run --debug
```

Open http://127.0.0.1:5000.

## Tests & lint

```bash
pytest
ruff check .
```

## Deploy to GitHub Pages (static demo mode)

GitHub Pages serves static files only, so `build_static.py` pre-renders the Jinja template into `dist/` and enables browser-only demo mode (`data-static-demo="true"`) so the contact, signup, and mock checkout forms work without a backend.

Test the static build locally:

```bash
python build_static.py --out dist
python -m http.server 8000 --directory dist
```

Deploy automatically:

1. Push this repository to GitHub with default branch `main`.
2. In your repository settings, go to **Settings → Pages** and set **Source** to **GitHub Actions**.
3. The included `.github/workflows/pages.yml` workflow builds `dist/` and deploys it on every push to `main`.
