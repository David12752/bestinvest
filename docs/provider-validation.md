# Provider validation baseline

This file tracks Task A8 validation for the 10 reference tickers.

## Primary provider decision

- Primary provider: `FMP`
- Fallback provider: `yfinance`
- Rule: `yfinance` stays development-only until a licensed production setup is confirmed.

## Reference ticker checklist

| Ticker | Scenario | Validation status |
|---|---|---|
| AAPL | Large-cap tech baseline | Pending live validation |
| MSFT | Large-cap tech baseline | Pending live validation |
| JNJ | Dividend history / healthcare | Pending live validation |
| JPM | Financial sector | Pending live validation |
| SBUX | Negative equity case | Pending live validation |
| XOM | Cyclical sector case | Pending live validation |
| O | REIT case | Pending live validation |
| KO | Stable dividend profile | Pending live validation |
| TSLA | Growth / valuation stress test | Pending live validation |
| BRK-B | Conglomerate / methodology mismatch | Pending live validation |

## Blocking input

Live validation requires a working `FMP_API_KEY` in `.env`.
