from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ValuationConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_prefix='', extra='ignore')

    marr: float = Field(default=0.15, alias='MARR')
    max_pe_cap: int = Field(default=25, alias='MAX_PE_CAP')
    max_growth_cap: float = Field(default=0.25, alias='MAX_GROWTH_CAP')
    windage_factor: float = Field(default=0.75, alias='WINDAGE_FACTOR')
    dynamic_windage_enabled: bool = Field(default=False, alias='DYNAMIC_WINDAGE_ENABLED')
    windage_min: float = Field(default=0.65, alias='WINDAGE_MIN')
    windage_max: float = Field(default=0.85, alias='WINDAGE_MAX')
    quality_gate_threshold: int = Field(default=40, alias='QUALITY_GATE_THRESHOLD')
    marr_mode: str = Field(default='static', alias='MARR_MODE')
    risk_free_rate_source: str = Field(default='manual', alias='RISK_FREE_RATE_SOURCE')


class QualityConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_prefix='', extra='ignore')

    min_market_cap: int = Field(default=2_000_000_000, alias='MIN_MARKET_CAP')
    statutory_tax_rate: float = Field(default=0.21, alias='STATUTORY_TAX_RATE')
    business_model_note_min_length: int = Field(default=15, alias='BUSINESS_MODEL_NOTE_MIN_LENGTH')
    normalization_window_years: int = Field(default=3, alias='NORMALIZATION_WINDOW_YEARS')
    min_dividend_years_graham: int = Field(default=20, alias='MIN_DIVIDEND_YEARS_GRAHAM')
    cyclical_sectors: list[str] = Field(
        default=['Energy', 'Materials', 'Industrials', 'Automotive', 'Airlines', 'Construction'],
        alias='CYCLICAL_SECTORS',
    )
    financial_sectors: list[str] = Field(
        default=['Financial Services', 'Banks', 'Insurance', 'Asset Management'],
        alias='FINANCIAL_SECTORS',
    )
    reit_sectors: list[str] = Field(default=['REITs', 'Real Estate'], alias='REIT_SECTORS')
    utility_sectors: list[str] = Field(
        default=['Utilities', 'Infrastructure'],
        alias='UTILITY_SECTORS',
    )


class DataConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_prefix='', extra='ignore')

    primary_data_provider: str = Field(default='fmp', alias='PRIMARY_DATA_PROVIDER')
    fallback_data_provider: str = Field(default='yfinance', alias='FALLBACK_DATA_PROVIDER')
    request_timeout: int = Field(default=10, alias='REQUEST_TIMEOUT')
    max_retries: int = Field(default=3, alias='MAX_RETRIES')
    retry_delay_min: float = Field(default=1.0, alias='RETRY_DELAY_MIN')
    retry_delay_max: float = Field(default=3.0, alias='RETRY_DELAY_MAX')
    current_price_ttl_minutes: int = Field(default=15, alias='CURRENT_PRICE_TTL_MINUTES')
    historical_cache_ttl_days: int = Field(default=1, alias='HISTORICAL_CACHE_TTL_DAYS')
    price_refresh_market_hours_only: bool = Field(
        default=True,
        alias='PRICE_REFRESH_MARKET_HOURS_ONLY',
    )
    provider_concurrency_limit: int = Field(default=5, alias='PROVIDER_CONCURRENCY_LIMIT')
    fmp_api_key: str = Field(default='', alias='FMP_API_KEY')


class AppConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_prefix='', extra='ignore')

    streamlit_is_prototype: bool = Field(default=False, alias='STREAMLIT_IS_PROTOTYPE')
    desktop_shell: str = Field(default='electron', alias='DESKTOP_SHELL')
    user_tier: str = Field(default='free', alias='USER_TIER')
    ai_summary_enabled: bool = Field(default=False, alias='AI_SUMMARY_ENABLED')
    ai_summary_provider: str = Field(default='openai', alias='AI_SUMMARY_PROVIDER')
    ai_summary_max_tokens: int = Field(default=300, alias='AI_SUMMARY_MAX_TOKENS')
    sentry_dsn: str = Field(default='', alias='SENTRY_DSN')


@lru_cache(maxsize=1)
def get_settings() -> dict[str, BaseSettings]:
    return {
        'valuation': ValuationConfig(),
        'quality': QualityConfig(),
        'data': DataConfig(),
        'app': AppConfig(),
    }
