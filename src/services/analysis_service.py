from datetime import datetime

from src.analysis.explanation import build_explanation_text
from src.analysis.metrics import (
    build_business_quality_summary,
    compute_ncav,
    compute_owner_earnings,
    compute_pe_pb_graham_pass,
    compute_small_cap_flag,
    detect_methodology_mismatch,
    detect_sector_flags,
)
from src.analysis.scoring import build_overall_verdict
from src.analysis.valuation import build_valuation_summary
from src.analysis.version_history import get_current_version
from src.data.fetcher import CompanyDataFetcher
from src.models.analysis import AnalysisResult


async def analyze_ticker(
    ticker: str,
    *,
    graham_strict_mode: bool = False,
) -> AnalysisResult:
    normalized = ticker.strip().upper()
    fetched = await CompanyDataFetcher().fetch_company_data(normalized)

    company_name: str = fetched.get('company_name') or normalized
    sector: str = fetched.get('sector') or 'Unknown'
    current_price: float = fetched.get('current_price') or 0.0
    market_cap: float | None = fetched.get('market_cap')
    analyst_estimate: float | None = fetched.get('analyst_growth_estimate')
    metadata: dict = fetched.get('metadata', {})

    # Statements list — each statement is a dict from HistoricalStatement.model_dump()
    statements: list[dict] = fetched.get('statements', [])

    source_confidence = float(metadata.get('source_confidence', 0.0) or 0.0)
    benchmark_ticker = fetched.get('benchmark_ticker', 'SPY')
    benchmark_5y_cagr = _compute_benchmark_cagr(fetched.get('benchmark_price_history', []))

    # ── Business Quality ──────────────────────────────────────────────────────
    quality_summary, quality_detail = build_business_quality_summary(
        statements,
        sector,
        graham_strict_mode=graham_strict_mode,
    )
    quality_gate_passed: bool = quality_detail.get('quality_gate_passed', False)
    pillars = quality_detail.get('pillars', {})

    # ── Valuation ─────────────────────────────────────────────────────────────
    valuation_summary, valuation_detail = build_valuation_summary(
        statements=statements,
        current_price=current_price,
        market_cap=market_cap,
        analyst_growth_estimate=analyst_estimate,
        pillars=pillars,
        quality_gate_passed=quality_gate_passed,
        source_confidence=source_confidence,
    )

    # ── Verdict ───────────────────────────────────────────────────────────────
    data_quality_flags = [
        flag
        for flag, enabled in {
            'currency_mismatch': metadata.get('currency_mismatch', False),
            'contains_ttm': metadata.get('contains_ttm', False),
            'cache_hit': metadata.get('cache_hit', False),
        }.items()
        if enabled
    ]

    verdict, explanation = build_overall_verdict(
        ticker=normalized,
        company_name=company_name,
        business_quality=quality_summary,
        valuation=valuation_summary,
        source_confidence=source_confidence,
        data_quality_flags=data_quality_flags,
    )

    # ── Sprint 9: additional metrics ──────────────────────────────────────────
    owner_earnings_data = compute_owner_earnings(statements)
    ncav_data = compute_ncav(statements, current_price=current_price)
    small_cap_data = compute_small_cap_flag(market_cap)
    pe_pb_data = compute_pe_pb_graham_pass(statements)
    sector_flags = quality_detail.get('sector_flags', detect_sector_flags(sector))
    mismatch_data = detect_methodology_mismatch(sector_flags)

    # Count passed rules for transparency
    rules_checked = [
        quality_detail.get('quality_gate_passed', False),
        valuation_detail.get('reason_code') == 'ok',
        bool(valuation_detail.get('fair_value')),
        bool(valuation_detail.get('graham_number')),
        pe_pb_data.get('pe_graham_pass', False),
        pe_pb_data.get('pb_graham_pass', False),
        quality_detail.get('roic', {}).get('roic_pass', False),
        quality_detail.get('stability', {}).get('earnings_stability_pass', False),
        quality_detail.get('debt', {}).get('debt_pass', False),
        quality_detail.get('liquidity', {}).get('current_ratio_pass', False),
    ]
    passed_rules_count = sum(1 for r in rules_checked if r)

    reverse_dcf = valuation_detail.get('reverse_dcf', {})

    # ── Assemble AnalysisResult ───────────────────────────────────────────────
    preliminary_result = AnalysisResult(
        ticker=normalized,
        company_name=company_name,
        sector=sector,
        currency=fetched.get('currency', 'USD'),
        current_price=current_price,
        fair_value=valuation_detail.get('fair_value'),
        margin_of_safety_price=valuation_detail.get('margin_of_safety_price'),
        payback_time_years=valuation_detail.get('payback_time_years'),
        graham_number=valuation_detail.get('graham_number'),
        business_quality=quality_summary,
        valuation=valuation_summary,
        overall_verdict=verdict,
        explanation_text=explanation,  # placeholder from scoring
        data_source=metadata.get('data_source', metadata.get('provider', 'unknown')),
        source_confidence=source_confidence,
        degraded_mode=bool(metadata.get('degraded_mode', False)),
        data_quality_flags=data_quality_flags,
        business_quality_detail=quality_detail,
        valuation_detail=valuation_detail,
        historical_statements=statements,
        benchmark_ticker=benchmark_ticker,
        benchmark_5y_cagr=benchmark_5y_cagr,
        # Sprint 9 fields
        analysis_version=get_current_version(),
        owner_earnings=owner_earnings_data.get('owner_earnings'),
        owner_earnings_per_share=owner_earnings_data.get('owner_earnings_per_share'),
        dividend_yield=fetched.get('dividend_yield'),
        payout_ratio=fetched.get('payout_ratio'),
        insider_ownership=fetched.get('insider_ownership'),
        pe_ratio=pe_pb_data.get('pe_ratio'),
        pb_ratio=pe_pb_data.get('pb_ratio'),
        pe_graham_pass=pe_pb_data.get('pe_graham_pass', False),
        pb_graham_pass=pe_pb_data.get('pb_graham_pass', False),
        small_cap_flag=small_cap_data.get('small_cap_flag', False),
        ncav_per_share=ncav_data.get('ncav_per_share'),
        ncav_opportunity_flag=ncav_data.get('ncav_opportunity_flag', False),
        methodology_mismatch=mismatch_data.get('methodology_mismatch', False),
        methodology_mismatch_reasons=mismatch_data.get('mismatch_reasons', []),
        quality_gate_passed=quality_gate_passed,
        passed_rules_count=passed_rules_count,
        reverse_dcf_implied_growth=reverse_dcf.get('implied_growth_rate'),
    )

    # ── E4: Rich explanation text (replaces the short scoring explanation) ─────
    rich_explanation = build_explanation_text(preliminary_result)
    preliminary_result.explanation_text = rich_explanation

    return preliminary_result


def _compute_benchmark_cagr(price_history: list[dict]) -> float | None:
    if len(price_history) < 2:
        return None

    sorted_history = sorted(
        [point for point in price_history if point.get('close') is not None and point.get('date')],
        key=lambda point: point['date'],
    )
    if len(sorted_history) < 2:
        return None

    start_close = sorted_history[0].get('close')
    end_close = sorted_history[-1].get('close')
    if start_close is None or end_close is None or start_close <= 0 or end_close <= 0:
        return None

    try:
        start_dt = datetime.fromisoformat(str(sorted_history[0]['date']).replace('Z', '+00:00'))
        end_dt = datetime.fromisoformat(str(sorted_history[-1]['date']).replace('Z', '+00:00'))
    except ValueError:
        return None

    years = max((end_dt - start_dt).days / 365.25, 0)
    if years < 1:
        return None

    return round((end_close / start_close) ** (1 / years) - 1, 6)
