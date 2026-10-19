import json
import asyncio

from src.data.fetcher import CompanyDataFetcher
from src.data.cache import SQLiteCache
from src.data.normalizer import normalize_company_payload


def test_cache_roundtrip(tmp_path) -> None:
    cache = SQLiteCache(str(tmp_path / 'cache.db'))
    cache.initialize()

    payload = {'ticker': 'AAPL', 'metadata': {'provider': 'fixture'}}
    cache.set_payload('AAPL', 'company_data', payload)

    cached = cache.get_payload('AAPL', 'company_data', ttl_days=1)
    assert cached == payload


def test_normalizer_flags_currency_mismatch_and_ttm() -> None:
    raw_payload = json.loads(
        '{"ticker": "TEST", "company_name": "Test", "currency": "EUR", "price_currency": "USD", "statements_period": "ttm", "statements": []}'
    )
    normalized = normalize_company_payload(raw_payload)
    assert normalized['metadata']['currency_mismatch'] is True
    assert normalized['metadata']['contains_ttm'] is True


def test_fetcher_uses_fixture_when_no_api_key(tmp_path) -> None:
    fetcher = CompanyDataFetcher(cache=SQLiteCache(str(tmp_path / 'cache.db')))
    payload = asyncio.run(fetcher.fetch_company_data('AAPL', use_cache=False))

    assert payload['ticker'] == 'AAPL'
    assert payload['metadata']['data_source'] == 'fixture'