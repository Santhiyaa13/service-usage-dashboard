# Service Usage Dashboard

A small Flask API and responsive dashboard for reviewing 30 days of usage across eight services.

## Run locally

Python 3.10 or newer is recommended.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. The assessment JSON is downloaded automatically from the supplied source the first time the app starts and cached in `data/service-usage.json`. An internet connection is needed for that first run.

## API

- `GET /api/health` — basic health check
- `GET /api/services` — normalized service names
- `GET /api/usage` — cleaned records
- `GET /api/summary` — decision metrics and service totals

The usage and summary endpoints accept optional `service`, `start`, `end`, and `search` query parameters. Example: `/api/summary?service=search&start=2026-10-10&end=2026-10-30`.

## Data quality decisions

- Service names are trimmed and lowercased so inconsistent casing is grouped together.
- Duplicate daily rows for the same normalized service are removed; the first occurrence is retained.
- Negative or missing costs are excluded from spend totals and counted in the quality report.
- Missing/invalid latency is kept as unavailable rather than treated as zero.
- Invalid rows are skipped, and request/error counts are prevented from going below zero.

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests cover service-name normalization, duplicate removal, negative costs and missing latency.

## What I would improve with more time

I would add trend comparisons against the previous period and more focused alert thresholds configurable by each operations team.

## Stack

Python, Flask, HTML, CSS and vanilla JavaScript. No database or frontend build step is required.
