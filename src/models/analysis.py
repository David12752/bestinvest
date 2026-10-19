from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class MetricStatus(str, Enum):
    PASS = 'pass'
    WATCH = 'watch'
    FAIL = 'fail'
    NA = 'na'


class ScoreSummary(BaseModel):
    score: float
    label: str
    summary: str


class AnalysisResult(BaseModel):
    ticker: str
    company_name: str
    sector: str = 'Unknown'
    currency: str = 'USD'
    current_price: float = 0.0
    fair_value: Optional[float] = None
    margin_of_safety_price: Optional[float] = None
    payback_time_years: Optional[float] = None
    graham_number: Optional[float] = None
    business_quality: ScoreSummary
    valuation: ScoreSummary
    overall_verdict: str
    explanation_text: str
    data_source: str = Field(default='seed-demo')
    source_confidence: float = 0.0
    degraded_mode: bool = False
    data_quality_flags: list[str] = Field(default_factory=list)
    business_quality_detail: dict = Field(default_factory=dict)
    valuation_detail: dict = Field(default_factory=dict)
    historical_statements: list[dict] = Field(default_factory=list)
    benchmark_ticker: str = 'SPY'
    benchmark_5y_cagr: Optional[float] = None

    # ── Sprint 9 additions ──────────────────────────────────────────────────
    analysis_version: str = 'v1.0'
    owner_earnings: Optional[float] = None
    owner_earnings_per_share: Optional[float] = None
    dividend_yield: Optional[float] = None
    payout_ratio: Optional[float] = None
    insider_ownership: Optional[float] = None
    pe_ratio: Optional[float] = None
    pb_ratio: Optional[float] = None
    pe_graham_pass: bool = False
    pb_graham_pass: bool = False
    small_cap_flag: bool = False
    ncav_per_share: Optional[float] = None
    ncav_opportunity_flag: bool = False
    methodology_mismatch: bool = False
    methodology_mismatch_reasons: list[str] = Field(default_factory=list)
    quality_gate_passed: bool = False
    passed_rules_count: int = 0
    reverse_dcf_implied_growth: Optional[float] = None
