from __future__ import annotations

import argparse
import asyncio
import statistics
import time
from typing import Any

from src.services.analysis_service import analyze_ticker


DEFAULT_TICKERS = ['AAPL', 'MSFT', 'JNJ', 'JPM', 'SBUX', 'XOM', 'O', 'KO', 'TSLA', 'BRK-B']


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    if len(values) == 1:
        return values[0]

    ordered = sorted(values)
    index = (len(ordered) - 1) * percentile
    lower = int(index)
    upper = min(lower + 1, len(ordered) - 1)
    weight = index - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


async def run_benchmark(tickers: list[str], repeats: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for run_number in range(1, repeats + 1):
        for ticker in tickers:
            started_at = time.perf_counter()
            try:
                result = await analyze_ticker(ticker)
                rows.append(
                    {
                        'run': run_number,
                        'ticker': ticker,
                        'success': True,
                        'duration_seconds': time.perf_counter() - started_at,
                        'data_source': result.data_source,
                        'source_confidence': result.source_confidence,
                        'verdict': result.overall_verdict,
                    }
                )
            except Exception as exc:  # noqa: BLE001
                rows.append(
                    {
                        'run': run_number,
                        'ticker': ticker,
                        'success': False,
                        'duration_seconds': time.perf_counter() - started_at,
                        'error': str(exc),
                    }
                )
    return rows


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Benchmark BestInvest analysis latency.')
    parser.add_argument('--repeats', type=int, default=1, help='How many full benchmark passes to run.')
    parser.add_argument('--tickers', nargs='*', default=DEFAULT_TICKERS, help='Tickers to benchmark.')
    return parser.parse_args()


def _print_report(rows: list[dict[str, Any]]) -> None:
    durations = [row['duration_seconds'] for row in rows if row.get('success')]
    failures = [row for row in rows if not row.get('success')]
    if not durations:
        print('No successful benchmark runs completed.')
        return

    print('BestInvest benchmark summary')
    print('-' * 72)
    print(
        'avg={avg:.4f}s median={median:.4f}s p95={p95:.4f}s max={max_value:.4f}s successes={successes} failures={failures}'.format(
            avg=statistics.mean(durations),
            median=statistics.median(durations),
            p95=_percentile(durations, 0.95),
            max_value=max(durations),
            successes=len(durations),
            failures=len(failures),
        )
    )
    print('-' * 72)

    for row in rows:
        if row.get('success'):
            print(
                '{ticker:<8} run={run:<2} duration={duration:.4f}s source={source:<10} confidence={confidence:.0%} verdict={verdict}'.format(
                    ticker=row['ticker'],
                    run=row['run'],
                    duration=row['duration_seconds'],
                    source=row.get('data_source', 'unknown'),
                    confidence=row.get('source_confidence', 0.0),
                    verdict=row.get('verdict', 'n/a'),
                )
            )
        else:
            print(
                '{ticker:<8} run={run:<2} duration={duration:.4f}s ERROR={error}'.format(
                    ticker=row['ticker'],
                    run=row['run'],
                    duration=row['duration_seconds'],
                    error=row.get('error', 'unknown error'),
                )
            )


if __name__ == '__main__':
    arguments = _parse_args()
    benchmark_rows = asyncio.run(run_benchmark(arguments.tickers, max(arguments.repeats, 1)))
    _print_report(benchmark_rows)
