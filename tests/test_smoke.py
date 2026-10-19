import asyncio
import sqlite3

from src.analytics.tracker import AnalyticsTracker
from src.config.settings import get_settings
from src.services.analysis_service import analyze_ticker


def test_settings_load() -> None:
    settings = get_settings()
    assert settings['app'].desktop_shell == 'electron'
    assert settings['app'].user_tier == 'free'
    assert settings['data'].primary_data_provider in {'fmp', 'yfinance'}
    assert settings['valuation'].max_growth_cap == 0.25
    assert settings['quality'].min_dividend_years_graham == 20


def test_analysis_service_returns_result() -> None:
    result = asyncio.run(analyze_ticker('AAPL'))
    assert result.ticker == 'AAPL'
    assert result.company_name == 'Apple Inc.'
    assert result.business_quality.label in {'Pass', 'Watch', 'Fail'}
    assert result.valuation.label in {'Attractive', 'Fair', 'Overpriced'}
    assert result.data_source in {'fixture', 'fmp', 'yfinance'}


def test_analytics_tracker_writes_event(tmp_path) -> None:
    db_path = tmp_path / 'analytics.db'
    tracker = AnalyticsTracker(str(db_path))
    tracker.initialize()
    tracker.track_event('analysis_started', 'AAPL', {'source': 'test'})

    with sqlite3.connect(db_path) as connection:
        row = connection.execute(
            'SELECT event_type, ticker FROM analytics_events ORDER BY rowid DESC LIMIT 1'
        ).fetchone()

    assert row == ('analysis_started', 'AAPL')


def test_analytics_tracker_reports_aggregates(tmp_path) -> None:
    db_path = tmp_path / 'analytics.db'
    tracker = AnalyticsTracker(str(db_path))
    tracker.initialize()
    tracker.track_event('single_analysis_completed', 'AAPL', {'source': 'fixture'})
    tracker.track_event('single_analysis_completed', 'AAPL', {'source': 'fixture'})
    tracker.track_event('screener_error', 'MSFT', {'error': 'boom'})

    event_counts = tracker.get_event_counts()
    top_tickers = tracker.get_top_tickers()
    recent_errors = tracker.get_recent_errors()

    assert event_counts[0]['count'] >= 1
    assert top_tickers[0]['ticker'] == 'AAPL'
    assert recent_errors[0]['event_type'] == 'screener_error'
