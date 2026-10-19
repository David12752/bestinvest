"""G1 — Universe management for the screener.

Provides:
  - A default sample universe of well-known tickers.
  - Market-cap tier classification and filtering.
  - Loading a universe from a CSV file or DataFrame.
  - Parsing / deduplication of ticker lists.
"""

from __future__ import annotations

from io import StringIO
from typing import Literal

import pandas as pd


# ── Default sample universe ───────────────────────────────────────────────────
SAMPLE_UNIVERSE: list[str] = [
    'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META',
    'JNJ', 'UNH', 'PFE', 'ABBV', 'MRK',
    'JPM', 'BAC', 'WFC', 'GS', 'BLK',
    'KO', 'PEP', 'PG', 'CL', 'COST',
    'XOM', 'CVX', 'COP',
    'SBUX', 'MCD', 'NKE',
    'TSLA', 'HD', 'LOW',
    'V', 'MA', 'AXP',
    'BRK-B', 'O', 'SPG',
]

# ── Market-cap tier definitions (USD) ─────────────────────────────────────────
MarketCapTier = Literal['micro', 'small', 'mid', 'large', 'mega', 'all']

MARKET_CAP_TIERS: dict[str, tuple[float, float]] = {
    'micro': (0, 300_000_000),
    'small': (300_000_000, 2_000_000_000),
    'mid': (2_000_000_000, 10_000_000_000),
    'large': (10_000_000_000, 200_000_000_000),
    'mega': (200_000_000_000, float('inf')),
}


def classify_market_cap(market_cap: float | None) -> str:
    """Return the tier name for a given market-cap value."""
    if market_cap is None:
        return 'unknown'
    for tier_name, (low, high) in MARKET_CAP_TIERS.items():
        if low <= market_cap < high:
            return tier_name
    return 'unknown'


def filter_by_market_cap_tier(
    tickers_with_cap: list[dict],
    *,
    tier: MarketCapTier = 'all',
) -> list[str]:
    """Filter a list of ``{ticker, market_cap}`` dicts to a specific tier.

    Args:
        tickers_with_cap: List of dicts, each with at least ``ticker`` and
            optionally ``market_cap``.
        tier: One of ``micro``, ``small``, ``mid``, ``large``, ``mega``, or
            ``all`` (no filter).

    Returns:
        Filtered list of ticker strings.
    """
    if tier == 'all':
        return [entry['ticker'] for entry in tickers_with_cap]

    low, high = MARKET_CAP_TIERS.get(tier, (0, float('inf')))
    return [
        entry['ticker']
        for entry in tickers_with_cap
        if entry.get('market_cap') is not None and low <= entry['market_cap'] < high
    ]


# ── CSV / DataFrame loading ──────────────────────────────────────────────────

def load_tickers_from_csv(csv_content: str | bytes) -> list[str]:
    """Parse ticker symbols from CSV text.

    Looks for a column named ``ticker`` or ``symbol`` (case-insensitive).
    Falls back to the first column if neither is found.
    """
    if isinstance(csv_content, bytes):
        csv_content = csv_content.decode('utf-8', errors='replace')
    frame = pd.read_csv(StringIO(csv_content))
    return _extract_tickers(frame)


def load_tickers_from_dataframe(frame: pd.DataFrame) -> list[str]:
    """Extract tickers from a DataFrame."""
    return _extract_tickers(frame)


def _extract_tickers(frame: pd.DataFrame) -> list[str]:
    if frame.empty:
        return []
    columns = {str(col).strip().lower(): col for col in frame.columns}
    source_col = columns.get('ticker') or columns.get('symbol') or frame.columns[0]
    raw_values = frame[source_col].dropna().astype(str).tolist()
    return deduplicate_tickers(raw_values)


def deduplicate_tickers(tickers: list[str]) -> list[str]:
    """Upper-case, strip and deduplicate a list of ticker strings."""
    seen: set[str] = set()
    result: list[str] = []
    for raw in tickers:
        clean = raw.strip().upper()
        if clean and clean not in seen:
            seen.add(clean)
            result.append(clean)
    return result


def get_sample_universe() -> list[str]:
    """Return the built-in sample universe."""
    return list(SAMPLE_UNIVERSE)
