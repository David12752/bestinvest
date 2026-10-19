from __future__ import annotations

from pydantic import BaseModel, Field


class HistoricalStatement(BaseModel):
    year: int
    eps: float | None = None
    revenue: float | None = None
    equity: float | None = None
    fcf: float | None = None
    operating_income: float | None = None
    pretax_income: float | None = None
    tax_expense: float | None = None
    cash_and_equivalents: float | None = None
    current_assets: float | None = None
    current_liabilities: float | None = None
    total_liabilities: float | None = None
    long_term_debt: float | None = None
    depreciation_amortization: float | None = None
    capex: float | None = None
    shares_outstanding: float | None = None
    gross_margin: float | None = None
    book_value_per_share: float | None = None
    pe_ratio: float | None = None
    pb_ratio: float | None = None


class CompanyData(BaseModel):
    ticker: str
    company_name: str
    sector: str = 'Unknown'
    currency: str = 'USD'
    price_currency: str = 'USD'
    current_price: float | None = None
    market_cap: float | None = None
    dividend_yield: float | None = None
    payout_ratio: float | None = None
    analyst_growth_estimate: float | None = None
    insider_ownership: float | None = None
    ceo_tenure: float | None = None
    statements_period: str = 'annual'
    benchmark_ticker: str = 'SPY'
    benchmark_price_history: list[dict] = Field(default_factory=list)
    statements: list[HistoricalStatement] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)