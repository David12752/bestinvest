import asyncio
import json
from pathlib import Path

import pytest

from src.services.analysis_service import analyze_ticker


GOLDEN_DIR = Path(__file__).parent / 'golden'
GOLDEN_TICKERS = ['AAPL', 'MSFT', 'JNJ', 'JPM', 'SBUX']


def _snapshot(result) -> dict:
    fair_value = round(result.fair_value, 2) if result.fair_value is not None else None
    mos_percent = None
    if result.fair_value and result.current_price:
        mos_percent = round((1 - (result.current_price / result.fair_value)) * 100, 2)

    return {
        'ticker': result.ticker,
        'overall_verdict': result.overall_verdict,
        'business_quality_score': int(result.business_quality.score),
        'business_quality_label': result.business_quality.label,
        'valuation_score': int(result.valuation.score),
        'valuation_label': result.valuation.label,
        'fair_value': fair_value,
        'mos_percent': mos_percent,
        'data_source': result.data_source,
    }


@pytest.mark.parametrize('ticker', GOLDEN_TICKERS)
def test_analysis_result_matches_golden_file(ticker: str) -> None:
    result = asyncio.run(analyze_ticker(ticker))
    current = _snapshot(result)
    expected = json.loads((GOLDEN_DIR / f'{ticker}_result.json').read_text(encoding='utf-8'))

    assert current.keys() == expected.keys()
    assert current['ticker'] == expected['ticker']
    assert current['overall_verdict'] == expected['overall_verdict']
    assert current['business_quality_score'] == expected['business_quality_score']
    assert current['business_quality_label'] == expected['business_quality_label']
    assert current['valuation_score'] == expected['valuation_score']
    assert current['valuation_label'] == expected['valuation_label']
    assert current['data_source'] == expected['data_source']

    if expected['fair_value'] is None:
        assert current['fair_value'] is None
        assert current['mos_percent'] is None
    else:
        assert current['fair_value'] == pytest.approx(expected['fair_value'], abs=0.05)
        assert current['mos_percent'] == pytest.approx(expected['mos_percent'], abs=0.05)
