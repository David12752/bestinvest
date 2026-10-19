# BestInvest — Development Guide

> Full product requirements live in `PLAN`. This guide helps a new developer get running in under 5 minutes.

---

## Quick Start

```bash
git clone <repo>
cd BestInvest
npm install
npm run dev

python -m venv .venv && .venv\Scripts\activate   # Windows
# or: source .venv/bin/activate                  # macOS/Linux
pip install -r requirements.txt
cp .env.example .env          # then add FMP_API_KEY
pytest
streamlit run app.py
# CLI smoke check: python app.py AAPL
```

---

## Architecture at a Glance (8 Layers)

```
┌─────────────────────────────────────────────────────┐
│  Layer 8 — Prototype UI                            │
│  app.py (Streamlit MVP)                            │
└──────────────────────────┬──────────────────────────┘
                           │ AnalysisResult
┌──────────────────────────▼──────────────────────────┐
│  Layer 7 — Future Production UI                    │
│  electron/, frontend/, bestinvest-ui-mockup.jsx    │
└──────────────────────────┬──────────────────────────┘
                           │ AnalysisResult
┌──────────────────────────▼──────────────────────────┐
│  Layer 6 — Service Layer                            │
│  src/services/analysis_service.py                   │
└──────────────────────────┬──────────────────────────┘
                           │
         ┌─────────────────┼─────────────────┐
         │                 │                 │
┌────────▼──────┐ ┌────────▼──────┐ ┌────────▼──────┐
│  Layer 5      │ │  Layer 4      │ │  Layer 3      │
│  Scoring &    │ │  Valuation    │ │  Metrics      │
│  Explainability│ │  Engine      │ │  Engine       │
│  src/analysis/│ │  src/analysis/│ │  src/analysis/│
│  scoring.py   │ │  valuation.py │ │  metrics.py   │
└───────────────┘ └───────────────┘ └───────────────┘
                           │
┌──────────────────────────▼──────────────────────────┐
│  Layer 2 — Normalizer                               │
│  src/data/normalizer.py                             │
└──────────────────────────┬──────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────┐
│  Layer 1 — Provider (async, FMP-first)              │
│  src/data/providers/fmp_provider.py                 │
│  src/data/providers/yfinance_provider.py            │
└──────────────────────────┬──────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────┐
│  Layer 0 — Cache (SQLite)                           │
│  src/data/cache.py  — TTL per DataConfig            │
└─────────────────────────────────────────────────────┘
```

**Data flow**: `ticker` → Provider (FMP → yfinance fallback → cache → error) → Normalizer → Metrics → Valuation → Scoring → `AnalysisResult` → Streamlit MVP / future production UI

---

## Key Configuration

All settings live in `src/config/settings.py` (4 Pydantic classes):

| Class | Key params |
|---|---|
| `ValuationConfig` | `MARR=0.15`, `MAX_PE_CAP=25`, `WINDAGE_FACTOR=0.75` |
| `QualityConfig` | `QUALITY_GATE_THRESHOLD=40`, `MIN_MARKET_CAP=2B` |
| `DataConfig` | `PRIMARY_DATA_PROVIDER=fmp`, `CURRENT_PRICE_TTL_MINUTES=15` |
| `AppConfig` | `DESKTOP_SHELL=electron`, `AI_SUMMARY_ENABLED=false`, `SENTRY_DSN=` |

Copy `.env.example` → `.env` and set `FMP_API_KEY`. Add `SENTRY_DSN` only when you want hosted error tracking.

---

## 10 Reference Tickers

These tickers cover every edge case in the system. Use them for fixtures, golden files, and manual QA:

| Ticker | Why it's here |
|---|---|
| `AAPL` | Standard large-cap tech baseline |
| `MSFT` | Large-cap tech, different revenue mix |
| `JNJ` | Healthcare / dividend aristocrat |
| `JPM` | Financial sector → `sector_financial_flag` |
| `SBUX` | Negative equity → `negative_equity_flag` |
| `XOM` | Cyclical energy → `cyclical_sector_flag` |
| `O` | REIT → `sector_reit_flag` |
| `KO` | Dividend king, long stable history |
| `TSLA` | High-growth, no dividend, P/E stress test |
| `BRK-B` | Conglomerate → `methodology_mismatch` expected |

---

## MVP Scope Boundary

| Phase | Sprints | Excludes |
|---|---|---|
| **MVP-Core** | 0–7 | D3.3, F10, F11 |
| **MVP-Full** | 8 + tagged tasks | Adds hardening, benchmark/reporting, observability, richer data quality UX |

Goal: MVP-Core is demoed to real users first. MVP-Full follows once Core is stable.

---

## Common Commands

```bash
npm run dev      # vite + electron
npm run build    # renderer production build
pytest           # python tests
ruff check .     # lint
python scripts/benchmark.py   # latency report for 10 tickers
```

## Hardening notes

- Local analytics events are written to `data/analytics.db` via [src/analytics/tracker.py](src/analytics/tracker.py).
- Hosted error tracking is optional and initialized only when `SENTRY_DSN` is present.
- The Streamlit Data Quality tab surfaces `source_confidence`, statement completeness, degradation flags, batch quality summaries, and recent tracked errors.
- Prefer fixture-backed benchmark runs for repeatable local profiling when an API key is not configured.

---

## Where to Find What

| Topic | Location in PLAN |
|---|---|
| Full sprint plan | Section 14 |
| Architecture (7 layers) | Section 7 |
| Scoring weights | Section 10 |
| Data policies (N/A, Fail, flags) | Sections 12–13 |
| Configuration reference | Task A3 |
| Golden file policy | Task H4 |
| Strategic differentiators | Section 29 |
