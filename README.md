# BioResearch Intelligence (Phase 4 foundation)
🌐 Live Demo

Explore the project: "BHRI – BioHealth & Research Intelligence" (https://odd-mountain-7d96.affanabdulgafoor123.workers.dev/)

Deployment: Cloudflare Workers

Development Status: Work in Progress

Python 3.10+; no packages to install.

    python app.py                    # then open http://localhost:8000
    python -m unittest -v test_app   # tests, no internet needed

Settings (environment variables): `PORT` (default 8000), `DB_PATH` (default bioresearch.db).

API: `/api/health`, `/api/search/{literature|protein|gene|genome|health}?q=...`

Files: `app.py` server and migration, `connectors.py` one class per source,
`schema.sql` data model, `index.html` frontend, `render.yaml` hosting blueprint.

Add a source: subclass `Connector`, write `records()`, register it in `build()`.

Paging: pass the returned `next` value as `cursor`.

Limits: cache is in memory; SQLite holds only the
source registry so far; not load tested; the database is disposable.

WHO is switched off until its reuse terms are confirmed.
The app logs no search text or visitor address; the hosting provider may keep its own logs.

Preview: opening `index.html` directly works for literature, proteins and World Bank only.
