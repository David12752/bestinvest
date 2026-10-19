import pandas as pd

from src.models.analysis import AnalysisResult, ScoreSummary
from src.ui.screener import (
    build_screener_dataframe,
    parse_ticker_text,
    parse_tickers_from_dataframe,
    screener_csv_bytes,
)


def _result(ticker: str) -> AnalysisResult:
    return AnalysisResult(
        ticker=ticker,
        company_name=f'{ticker} Corp',
        current_price=10.0,
        fair_value=20.0,
        business_quality=ScoreSummary(score=80, label='Pass', summary='Good'),
        valuation=ScoreSummary(score=75, label='Attractive', summary='Cheap'),
        overall_verdict='Full Criteria Pass',
        explanation_text='Good and cheap.',
        data_source='fixture',
    )


def test_parse_ticker_text_dedupes_and_normalizes() -> None:
    assert parse_ticker_text('aapl, msft\njnj; aapl') == ['AAPL', 'MSFT', 'JNJ']


def test_parse_tickers_from_dataframe_prefers_ticker_column() -> None:
    frame = pd.DataFrame({'ticker': ['aapl', 'msft', 'aapl']})
    assert parse_tickers_from_dataframe(frame) == ['AAPL', 'MSFT']


def test_parse_tickers_from_dataframe_falls_back_to_first_column() -> None:
    frame = pd.DataFrame({'symbols': ['jnj', 'sbux']})
    assert parse_tickers_from_dataframe(frame) == ['JNJ', 'SBUX']


def test_build_screener_dataframe_contains_expected_columns() -> None:
    frame = build_screener_dataframe([_result('AAPL'), _result('MSFT')])
    assert list(frame.columns) == [
        'Ticker',
        'Company',
        'Business Quality',
        'Valuation',
        'Verdict',
        'Current Price',
        'Fair Value',
        'MOS %',
        'Data Source',
    ]
    assert frame.iloc[0]['MOS %'] == 50.0


def test_screener_csv_bytes_returns_csv() -> None:
    frame = build_screener_dataframe([_result('AAPL')])
    payload = screener_csv_bytes(frame)
    assert b'Ticker,Company' in payload
    assert b'AAPL' in payload
