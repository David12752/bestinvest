# BestInvest

BestInvest is a value-investing analysis workspace with a Streamlit MVP UI, a Python service layer, fixture-backed testing, and SQLite-based analytics/cache support.

## Current status

Sprints 0–8 are now covered in the repository baseline:
- async provider pipeline with fixture fallback
- metrics, valuation, verdict, and explainability engines
- Streamlit dashboard with guided workflow and screener
- analytics tracking, benchmark script, and data quality dashboard
- hardening hooks for config-gated Sentry observability

## Quick start

### Python MVP

1. Create and activate a virtual environment.
2. Install dependencies with `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env`.
4. Optional: add `FMP_API_KEY` for live data and `SENTRY_DSN` for hosted error tracking.
5. Run tests with `pytest`.
6. Launch the Streamlit MVP with `streamlit run app.py`.
7. Run a CLI smoke check with `python app.py AAPL`.

### Performance benchmark

- Run `python scripts/benchmark.py` for a default 10-ticker latency report.
- Run `python scripts/benchmark.py --repeats 3 --tickers AAPL MSFT JNJ` for a focused benchmark.

## Key runtime features

- Single-company analysis with guided checklist inputs
- Screener batch workflow with CSV import/export
- Data Quality dashboard for confidence, completeness, flags, and recent analytics errors
- Local analytics tracking in [src/analytics/tracker.py](src/analytics/tracker.py)
- Config-gated Sentry bootstrap in [src/analytics/observability.py](src/analytics/observability.py)

## Structure

- [app.py](app.py) — Streamlit MVP and CLI entrypoint
- [src/services/analysis_service.py](src/services/analysis_service.py) — service boundary for analysis
- [src/analysis](src/analysis) — metrics, valuation, scoring
- [src/ui](src/ui) — charts, components, screener, quality helpers
- [src/analytics](src/analytics) — local tracking and observability hooks
- [scripts/benchmark.py](scripts/benchmark.py) — latency benchmarking
- [tests](tests) — fixtures, golden baselines, helpers, smoke coverage

## Notes

- Without an API key, the workspace automatically falls back to deterministic fixtures for core reference tickers.
- The production target remains React + FastAPI, while Streamlit is the prototype UI for MVP validation.
