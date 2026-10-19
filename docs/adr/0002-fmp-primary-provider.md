# ADR 0002 — FMP is the primary provider

## Status
Accepted

## Context
BestInvest needs stable commercial-grade fundamentals for 10-year analysis.

The product plan explicitly states:
- `FMP` should be the primary provider from the start
- `yfinance` should remain fallback-only for development and emergency degradation

## Decision
- Use `FMP` as the default provider in configuration.
- Keep `yfinance` behind the same async provider interface.
- Mark `yfinance` as development-grade in code and docs.

## Consequences
Positive:
- Aligns with the planned commercial path.
- Reduces provider lock-in through a shared interface.

Trade-off:
- A valid API key is now part of baseline developer setup.
