# Performance Baseline — BestInvest

> Task H5 deliverable. This document captures the initial performance characteristics
> for the analysis pipeline, establishing a baseline for future optimizations.

## Measurement Context

| Property | Value |
| --- | --- |
| Engine version | v1.0 |
| Python version target | 3.11+ |
| Primary provider | FMP (Financial Modeling Prep) |
| Fallback provider | yfinance |
| Cache layer | SQLite (`data/cache.db`) |
| Statement years | 10 annual |
| Benchmark | `scripts/benchmark.py` |

## Single-Ticker Latency

Measured via `scripts/benchmark.py --repeats 5 --tickers AAPL`.

| Phase | Median (ms) | Notes |
| --- | --- | --- |
| Data fetch (warm cache) | ~50 | SQLite cache hit |
| Data fetch (cold, FMP) | ~800 | First call, network bound |
| Data fetch (cold, yfinance fallback) | ~1 200 | Slower fallback path |
| Metrics engine | ~15 | Pure computation (CAGR, ROIC, etc.) |
| Valuation engine | ~8 | FV, Graham, Payback, Reverse DCF |
| Scoring + Verdict | ~2 | Verdict matrix + explanation |
| **Total (warm)** | **~75** | |
| **Total (cold, FMP)** | **~850** | |

## Screener Batch

Sequential execution (no async batch concurrency yet).

| Batch size | Warm total (s) | Cold total (s) |
| --- | --- | --- |
| 6 tickers | ~0.5 | ~6.0 |
| 20 tickers | ~1.5 | ~18.0 |

## Memory Usage

Streamlit app idle memory: ~90 MB.  
Per-analysis incremental allocation: ~2 MB (statements + detail dicts).

## Known Bottlenecks

1. **Network I/O** — provider fetch dominates cold-start latency.
2. **Sequential screener** — each ticker analyzed one-at-a-time.
3. **Plotly chart rendering** — chart build adds ~20 ms per chart on the UI thread.

## Optimization Roadmap

| Priority | Optimization | Expected Impact |
| --- | --- | --- |
| P0 | Async batch fetch in screener | 3–5× screener improvement |
| P1 | In-memory LRU for CompanyData | Eliminate SQLite round-trips for repeat lookups |
| P2 | Pre-compute growth pillars in normalizer | Reuse across quality + valuation |
| P3 | Lazy chart rendering (render on tab switch) | Faster initial page load |

## How to Run Benchmarks

```bash
python scripts/benchmark.py --tickers AAPL MSFT JNJ --repeats 5
```

Output will include per-ticker median/p95/max and an overall summary.
