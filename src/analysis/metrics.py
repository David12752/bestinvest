"""Business Quality Metrics Engine.

All calculations operate on CompanyData statements (list[dict]) sorted ascending by year.
"""

from __future__ import annotations

import statistics
from typing import Any

from src.config.settings import QualityConfig, ValuationConfig
from src.models.analysis import ScoreSummary


# ──────────────────────────────────────────────────────────────────────────────
# CAGR helpers
# ──────────────────────────────────────────────────────────────────────────────

def compute_cagr(
    values: list[float | None],
    years: int,
    *,
    base_year_normalized: bool = False,
) -> dict[str, Any]:
    """Compute CAGR over `years` from the last `years+1` non-None values.

    Returns a dict with:
      value (float|None), reason_code (str),
      base_year_normalized (bool), growth_stability_fail (bool).
    """
    if len(values) < years + 1:
        return {
            'value': None,
            'reason_code': 'insufficient_data',
            'base_year_normalized': False,
            'growth_stability_fail': False,
        }

    window = values[-(years + 1):]
    non_none_window = [v for v in window if v is not None]
    if len(non_none_window) < 2:
        return {
            'value': None,
            'reason_code': 'insufficient_data',
            'base_year_normalized': False,
            'growth_stability_fail': False,
        }

    beginning = non_none_window[0]
    ending = non_none_window[-1]

    if beginning <= 0 and not base_year_normalized:
        return {
            'value': None,
            'reason_code': 'negative_beginning_value',
            'base_year_normalized': False,
            'growth_stability_fail': True,
        }

    if ending <= 0 and beginning > 0:
        return {
            'value': None,
            'reason_code': 'negative_ending_value',
            'base_year_normalized': base_year_normalized,
            'growth_stability_fail': True,
        }

    try:
        cagr = (ending / beginning) ** (1 / years) - 1
        return {
            'value': round(cagr, 6),
            'reason_code': 'ok',
            'base_year_normalized': base_year_normalized,
            'growth_stability_fail': False,
        }
    except (ZeroDivisionError, ValueError):
        return {
            'value': None,
            'reason_code': 'calculation_error',
            'base_year_normalized': base_year_normalized,
            'growth_stability_fail': True,
        }


def _extract_pillar(statements: list[dict], field: str) -> list[float | None]:
    """Return field values from statements sorted ascending by year."""
    return [s.get(field) for s in sorted(statements, key=lambda s: s.get('year', 0))]


def compute_growth_pillars(statements: list[dict]) -> dict[str, dict[int, Any]]:
    """Compute 1Y (YoY), 3Y, 5Y, 10Y growth for EPS, Revenue, Equity, FCF."""
    result: dict[str, dict[int, Any]] = {}
    for field in ['eps', 'revenue', 'equity', 'fcf']:
        values = _extract_pillar(statements, field)
        result[field] = {y: compute_cagr(values, y) for y in [1, 3, 5, 10]}
    return result


# ──────────────────────────────────────────────────────────────────────────────
# ROIC
# ──────────────────────────────────────────────────────────────────────────────

def compute_roic(
    statements: list[dict],
    *,
    statutory_tax_rate: float = 0.21,
) -> dict[str, Any]:
    """ROIC per year. NOPAT = OI × (1 − eff_tax); IC = equity + LTD − cash."""
    yearly: list[dict] = []
    for s in sorted(statements, key=lambda x: x.get('year', 0)):
        year = s.get('year')
        oi = s.get('operating_income')
        pretax = s.get('pretax_income')
        tax_exp = s.get('tax_expense')
        equity = s.get('equity')
        ltd = s.get('long_term_debt') or 0.0
        cash = s.get('cash_and_equivalents') or 0.0

        if oi is None or equity is None:
            yearly.append({'year': year, 'roic': None, 'flag': 'missing_data'})
            continue

        if pretax and pretax > 0 and tax_exp is not None:
            eff_tax = max(0.0, min(0.6, tax_exp / pretax))
            tax_flag = None
        else:
            eff_tax = statutory_tax_rate
            tax_flag = 'tax_rate_estimated'

        nopat = oi * (1 - eff_tax)
        ic = equity + ltd - cash

        if ic <= 0:
            yearly.append({'year': year, 'roic': None, 'flag': 'negative_invested_capital', 'tax_flag': tax_flag})
            continue

        yearly.append({
            'year': year,
            'roic': round(nopat / ic, 6),
            'nopat': round(nopat, 4),
            'invested_capital': round(ic, 4),
            'effective_tax_rate': round(eff_tax, 4),
            'flag': tax_flag,
        })

    valid = [r['roic'] for r in yearly if r.get('roic') is not None]
    neg_ic = any(r.get('flag') == 'negative_invested_capital' for r in yearly)
    avg = round(statistics.mean(valid), 6) if valid else None
    return {
        'yearly': yearly,
        'average_roic': avg,
        'recent_roic': valid[-1] if valid else None,
        'negative_invested_capital_flag': neg_ic,
        'roic_pass': avg is not None and avg >= 0.15,
        'years_above_15pct': sum(1 for r in valid if r >= 0.15),
    }


# ──────────────────────────────────────────────────────────────────────────────
# ROE  (secondary indicator)
# ──────────────────────────────────────────────────────────────────────────────

def compute_roe(statements: list[dict]) -> dict[str, Any]:
    """ROE = net_income / equity; approximates net_income as eps × shares."""
    yearly: list[dict] = []
    for s in sorted(statements, key=lambda x: x.get('year', 0)):
        year = s.get('year')
        equity = s.get('equity')
        eps = s.get('eps')
        shares = s.get('shares_outstanding')

        if equity is None or equity <= 0:
            yearly.append({'year': year, 'roe': None, 'flag': 'negative_or_missing_equity'})
            continue

        net_income = (eps * shares) if (eps is not None and shares is not None) else None
        if net_income is None:
            yearly.append({'year': year, 'roe': None, 'flag': 'missing_net_income'})
            continue

        yearly.append({'year': year, 'roe': round(net_income / equity, 6), 'flag': None})

    valid = [r['roe'] for r in yearly if r.get('roe') is not None]
    avg = round(statistics.mean(valid), 6) if valid else None
    return {
        'yearly': yearly,
        'average_roe': avg,
        'recent_roe': valid[-1] if valid else None,
        'roe_pass': bool(avg is not None and avg >= 0.15),
    }


# ──────────────────────────────────────────────────────────────────────────────
# Debt / FCF
# ──────────────────────────────────────────────────────────────────────────────

def compute_debt_fcf(statements: list[dict]) -> dict[str, Any]:
    """Debt/FCF years using most-recent statement with both fields."""
    for s in reversed(sorted(statements, key=lambda x: x.get('year', 0))):
        ltd = s.get('long_term_debt')
        fcf = s.get('fcf')
        if ltd is None or fcf is None:
            continue
        if fcf > 0:
            years = round(ltd / fcf, 2)
            return {
                'debt_years': years,
                'long_term_debt': ltd,
                'fcf_used': fcf,
                'debt_pass': years <= 4.0,
                'debt_watch': 4.0 < years <= 7.0,
                'flag': None,
            }
        return {
            'debt_years': None,
            'long_term_debt': ltd,
            'fcf_used': fcf,
            'debt_pass': False,
            'debt_watch': False,
            'flag': 'negative_fcf',
        }
    return {'debt_years': None, 'debt_pass': False, 'debt_watch': False, 'flag': 'missing_data'}


# ──────────────────────────────────────────────────────────────────────────────
# Earnings Stability
# ──────────────────────────────────────────────────────────────────────────────

def compute_earnings_stability(
    statements: list[dict],
    *,
    graham_strict_mode: bool = False,
) -> dict[str, Any]:
    """Score earnings stability from EPS history. Returns 0–100 stability_score."""
    eps_series = [
        s.get('eps')
        for s in sorted(statements, key=lambda x: x.get('year', 0))
        if s.get('eps') is not None
    ]
    if not eps_series:
        return {
            'stability_score': 0,
            'negative_years_count': 0,
            'eps_years_available': 0,
            'coefficient_of_variation': None,
            'earnings_stability_pass': False,
            'flag': 'no_eps_data',
        }

    negative_count = sum(1 for e in eps_series if e < 0)
    mean_eps = statistics.mean(eps_series)
    cv: float | None = None
    if mean_eps != 0 and len(eps_series) >= 2:
        try:
            cv = round(abs(statistics.stdev(eps_series) / mean_eps), 4)
        except statistics.StatisticsError:
            cv = None

    n = len(eps_series)
    neg_penalty = min(50, negative_count * 10)
    cv_penalty = 0
    if cv is not None:
        cv_penalty = 30 if cv > 1.5 else 15 if cv > 0.75 else 5 if cv > 0.35 else 0
    scarcity_penalty = max(0, (5 - n) * 5) if n < 5 else 0
    stability_score = max(0, min(100, 100 - neg_penalty - cv_penalty - scarcity_penalty))

    if graham_strict_mode:
        stability_pass = negative_count == 0
    else:
        stability_pass = negative_count <= 1 and (cv is None or cv <= 0.75)

    return {
        'stability_score': stability_score,
        'negative_years_count': negative_count,
        'eps_years_available': n,
        'coefficient_of_variation': cv,
        'mean_eps': round(mean_eps, 4),
        'earnings_stability_pass': stability_pass,
        'flag': None if n >= 5 else 'limited_history',
    }


# ──────────────────────────────────────────────────────────────────────────────
# Moat Proxy
# ──────────────────────────────────────────────────────────────────────────────

def compute_moat_proxy(statements: list[dict]) -> dict[str, Any]:
    """Score ROIC consistency + gross margin trend as a moat proxy (0–100)."""
    sorted_stmts = sorted(statements, key=lambda x: x.get('year', 0))
    roic_values: list[float] = []
    for s in sorted_stmts:
        oi = s.get('operating_income')
        eq = s.get('equity')
        ltd = s.get('long_term_debt') or 0.0
        cash = s.get('cash_and_equivalents') or 0.0
        pretax = s.get('pretax_income')
        tax_exp = s.get('tax_expense')
        if oi is None or eq is None:
            continue
        eff_tax = (
            max(0.0, min(0.6, tax_exp / pretax))
            if pretax and pretax > 0 and tax_exp is not None
            else 0.21
        )
        ic = eq + ltd - cash
        if ic > 0:
            roic_values.append(oi * (1 - eff_tax) / ic)

    gm_values = [s.get('gross_margin') for s in sorted_stmts if s.get('gross_margin') is not None]

    roic_score = 0
    if roic_values:
        pct_above_15 = sum(1 for r in roic_values if r >= 0.15) / len(roic_values)
        roic_score = round(pct_above_15 * 50)

    gm_score = 0
    if len(gm_values) >= 3:
        recent_avg = statistics.mean(gm_values[-3:])
        early_avg = statistics.mean(gm_values[:3])
        gm_score = 30 if recent_avg >= early_avg else 15 if recent_avg >= early_avg * 0.9 else 0

    gm_level_score = 0
    if gm_values:
        avg_gm = statistics.mean(gm_values)
        gm_level_score = 20 if avg_gm >= 0.50 else 10 if avg_gm >= 0.30 else 5 if avg_gm >= 0.15 else 0

    moat_score = min(100, roic_score + gm_score + gm_level_score)
    return {
        'moat_proxy_score': moat_score,
        'roic_consistency_pct': (
            round(sum(1 for r in roic_values if r >= 0.15) / len(roic_values), 4)
            if roic_values else None
        ),
        'avg_gross_margin': round(statistics.mean(gm_values), 4) if gm_values else None,
        'gross_margin_trend': (
            'stable_or_improving' if gm_score >= 30
            else 'slight_decline' if gm_score >= 15
            else 'declining'
        ),
        'flag': None if (roic_values or gm_values) else 'no_data',
    }


# ──────────────────────────────────────────────────────────────────────────────
# Current Ratio
# ──────────────────────────────────────────────────────────────────────────────

def compute_current_ratio_flag(statements: list[dict]) -> dict[str, Any]:
    """Most-recent current ratio with pass/watch/fail per Graham thresholds."""
    for s in reversed(sorted(statements, key=lambda x: x.get('year', 0))):
        ca = s.get('current_assets')
        cl = s.get('current_liabilities')
        if ca is not None and cl is not None and cl > 0:
            cr = round(ca / cl, 4)
            return {
                'current_ratio': cr,
                'current_ratio_pass': cr >= 2.0,
                'current_ratio_watch': 1.5 <= cr < 2.0,
                'current_ratio_fail': cr < 1.5,
                'flag': None,
            }
    return {
        'current_ratio': None,
        'current_ratio_pass': False,
        'current_ratio_watch': False,
        'current_ratio_fail': False,
        'flag': 'missing_data',
    }


# ──────────────────────────────────────────────────────────────────────────────
# NCAV
# ──────────────────────────────────────────────────────────────────────────────

def compute_ncav(
    statements: list[dict],
    current_price: float | None = None,
) -> dict[str, Any]:
    """NCAV = Current Assets − Total Liabilities; NCAV per share; opportunity flag."""
    for s in reversed(sorted(statements, key=lambda x: x.get('year', 0))):
        ca = s.get('current_assets')
        tl = s.get('total_liabilities')
        shares = s.get('shares_outstanding')
        if ca is not None and tl is not None:
            ncav = round(ca - tl, 4)
            ncav_per_share = round(ncav / shares, 4) if shares and shares > 0 else None
            opportunity = (
                ncav_per_share is not None
                and ncav_per_share > 0
                and current_price is not None
                and current_price < ncav_per_share
            )
            return {
                'ncav': ncav,
                'ncav_per_share': ncav_per_share,
                'ncav_opportunity_flag': opportunity,
                'flag': None if ncav_per_share is not None else 'missing_shares',
            }
    return {
        'ncav': None,
        'ncav_per_share': None,
        'ncav_opportunity_flag': False,
        'flag': 'missing_data',
    }


# ──────────────────────────────────────────────────────────────────────────────
# Sector flags
# ──────────────────────────────────────────────────────────────────────────────

def detect_sector_flags(sector: str, config: QualityConfig | None = None) -> dict[str, bool]:
    """Return boolean flags for cyclical, financial, REIT, and utility sectors."""
    if config is None:
        config = QualityConfig()
    sl = (sector or '').lower()
    return {
        'cyclical_sector_flag': any(s.lower() in sl for s in config.cyclical_sectors),
        'sector_financial_flag': any(s.lower() in sl for s in config.financial_sectors),
        'sector_reit_flag': any(s.lower() in sl for s in config.reit_sectors),
        'sector_utility_flag': any(s.lower() in sl for s in config.utility_sectors),
    }


# ──────────────────────────────────────────────────────────────────────────────
# Dilution / Buyback
# ──────────────────────────────────────────────────────────────────────────────

def detect_dilution_flag(statements: list[dict]) -> dict[str, Any]:
    """Detect share dilution (>10% cumulative increase) or buyback bonus (>5% decrease)."""
    shares = [
        s.get('shares_outstanding')
        for s in sorted(statements, key=lambda x: x.get('year', 0))
        if s.get('shares_outstanding') is not None
    ]
    if len(shares) < 2:
        return {
            'dilution_flag': False,
            'buyback_bonus': False,
            'shares_pct_change': None,
            'flag': 'insufficient_data',
        }
    base = shares[0]
    if base == 0:
        return {'dilution_flag': False, 'buyback_bonus': False, 'shares_pct_change': None, 'flag': 'zero_base'}

    pct = round((shares[-1] - base) / abs(base), 6)
    return {
        'dilution_flag': pct > 0.10,
        'buyback_bonus': pct < -0.05,
        'shares_pct_change': pct,
        'flag': None,
    }


# ──────────────────────────────────────────────────────────────────────────────
# Negative equity flag
# ──────────────────────────────────────────────────────────────────────────────

def detect_negative_equity_flag(statements: list[dict]) -> bool:
    """True if the most recent equity value is negative."""
    for s in reversed(sorted(statements, key=lambda x: x.get('year', 0))):
        eq = s.get('equity')
        if eq is not None:
            return eq < 0
    return False


# ──────────────────────────────────────────────────────────────────────────────
# Owner Earnings  (Buffett-style)
# ──────────────────────────────────────────────────────────────────────────────

def compute_owner_earnings(statements: list[dict]) -> dict[str, Any]:
    """Owner Earnings = Net Income + D&A − CapEx (most recent available)."""
    for s in reversed(sorted(statements, key=lambda x: x.get('year', 0))):
        eps = s.get('eps')
        shares = s.get('shares_outstanding')
        da = s.get('depreciation_amortization')
        capex = s.get('capex')
        if eps is not None and shares is not None and da is not None and capex is not None:
            net_income = eps * shares
            oe = net_income + da - abs(capex)
            return {
                'owner_earnings': round(oe, 4),
                'owner_earnings_per_share': round(oe / shares, 4) if shares > 0 else None,
                'net_income': round(net_income, 4),
                'depreciation_amortization': round(da, 4),
                'capex': round(abs(capex), 4),
                'year': s.get('year'),
                'flag': None,
            }
    return {
        'owner_earnings': None,
        'owner_earnings_per_share': None,
        'flag': 'missing_data',
    }


# ──────────────────────────────────────────────────────────────────────────────
# Small-Cap Flag
# ──────────────────────────────────────────────────────────────────────────────

def compute_small_cap_flag(
    market_cap: float | None,
    config: QualityConfig | None = None,
) -> dict[str, Any]:
    """Flag stocks with market cap below MIN_MARKET_CAP threshold."""
    if config is None:
        config = QualityConfig()
    if market_cap is None:
        return {'small_cap_flag': False, 'market_cap': None, 'flag': 'missing_market_cap'}
    threshold = config.min_market_cap
    return {
        'small_cap_flag': market_cap < threshold,
        'market_cap': market_cap,
        'min_market_cap_threshold': threshold,
        'flag': None,
    }


# ──────────────────────────────────────────────────────────────────────────────
# P/E & P/B Graham Screens
# ──────────────────────────────────────────────────────────────────────────────

def compute_pe_pb_graham_pass(statements: list[dict]) -> dict[str, Any]:
    """Check Graham defensive criteria: P/E ≤ 15, P/B ≤ 1.5, P/E × P/B ≤ 22.5."""
    for s in reversed(sorted(statements, key=lambda x: x.get('year', 0))):
        pe = s.get('pe_ratio')
        pb = s.get('pb_ratio')
        if pe is not None and pb is not None:
            pe_pass = pe <= 15
            pb_pass = pb <= 1.5
            product_pass = (pe * pb) <= 22.5
            return {
                'pe_ratio': round(pe, 2),
                'pb_ratio': round(pb, 2),
                'pe_graham_pass': pe_pass,
                'pb_graham_pass': pb_pass,
                'pe_x_pb': round(pe * pb, 2),
                'pe_x_pb_graham_pass': product_pass,
                'flag': None,
            }
    return {
        'pe_ratio': None,
        'pb_ratio': None,
        'pe_graham_pass': False,
        'pb_graham_pass': False,
        'pe_x_pb': None,
        'pe_x_pb_graham_pass': False,
        'flag': 'missing_data',
    }


# ──────────────────────────────────────────────────────────────────────────────
# Methodology Mismatch
# ──────────────────────────────────────────────────────────────────────────────

def detect_methodology_mismatch(sector_flags: dict[str, bool]) -> dict[str, Any]:
    """Flag stocks where DCF/Rule-1 methodology may not apply well."""
    mismatch = (
        sector_flags.get('sector_financial_flag', False)
        or sector_flags.get('sector_reit_flag', False)
        or sector_flags.get('sector_utility_flag', False)
    )
    reasons: list[str] = []
    if sector_flags.get('sector_financial_flag'):
        reasons.append('financial_sector')
    if sector_flags.get('sector_reit_flag'):
        reasons.append('reit_sector')
    if sector_flags.get('sector_utility_flag'):
        reasons.append('utility_sector')
    return {
        'methodology_mismatch': mismatch,
        'mismatch_reasons': reasons,
    }


# ──────────────────────────────────────────────────────────────────────────────
# Business Quality Score  (composite)
# ──────────────────────────────────────────────────────────────────────────────

def compute_business_quality_score(
    *,
    statements: list[dict],
    sector: str = 'Unknown',
    config: QualityConfig | None = None,
    val_config: ValuationConfig | None = None,
    graham_strict_mode: bool = False,
) -> dict[str, Any]:
    """Compute business_quality_score (0–100) per PLAN section 10 weights:
    Growth 25% | ROIC/ROE 20% | Stability 15% | Debt 15% |
    Moat 10% | Liquidity 5% | Dilution 5% | Adjustments 5%
    """
    if config is None:
        config = QualityConfig()
    if val_config is None:
        val_config = ValuationConfig()

    pillars = compute_growth_pillars(statements)
    roic_data = compute_roic(statements, statutory_tax_rate=config.statutory_tax_rate)
    roe_data = compute_roe(statements)
    debt_data = compute_debt_fcf(statements)
    stability = compute_earnings_stability(statements, graham_strict_mode=graham_strict_mode)
    moat = compute_moat_proxy(statements)
    liquidity = compute_current_ratio_flag(statements)
    dilution = detect_dilution_flag(statements)
    sector_flags = detect_sector_flags(sector, config)
    neg_equity = detect_negative_equity_flag(statements)

    # Growth (25 pts)
    growth_scores: list[float] = []
    for field in ['eps', 'revenue', 'equity', 'fcf']:
        v = pillars[field][5].get('value')
        if v is not None:
            growth_scores.append(100 if v >= 0.12 else 75 if v >= 0.08 else 50 if v >= 0.04 else 25 if v >= 0.0 else 0)
        else:
            growth_scores.append(0)
    growth_component = (statistics.mean(growth_scores) if growth_scores else 0) * 0.25

    # ROIC / ROE (20 pts)
    if not roic_data['negative_invested_capital_flag'] and roic_data['average_roic'] is not None:
        r = roic_data['average_roic']
        roic_raw = 100 if r >= 0.20 else 75 if r >= 0.15 else 40 if r >= 0.08 else 15
    elif roe_data['average_roe'] is not None:
        r = roe_data['average_roe']
        roic_raw = 75 if r >= 0.15 else 40 if r >= 0.08 else 15
    else:
        roic_raw = 0
    roic_component = roic_raw * 0.20

    # Earnings Stability (15 pts)
    stability_component = stability['stability_score'] * 0.15

    # Debt (15 pts)
    if debt_data['debt_pass']:
        debt_raw = 100
    elif debt_data.get('debt_watch', False):
        debt_raw = 60
    elif debt_data['flag'] == 'missing_data':
        debt_raw = 50
    else:
        debt_raw = 0
    debt_component = debt_raw * 0.15

    # Moat (10 pts)
    moat_component = moat['moat_proxy_score'] * 0.10

    # Liquidity (5 pts)
    if liquidity['current_ratio_pass']:
        liq_raw = 100
    elif liquidity.get('current_ratio_watch', False):
        liq_raw = 60
    elif liquidity['flag'] == 'missing_data':
        liq_raw = 50
    else:
        liq_raw = 0
    liq_component = liq_raw * 0.05

    # Dilution (5 pts)
    if dilution.get('buyback_bonus'):
        dil_raw = 100
    elif not dilution['dilution_flag']:
        dil_raw = 75
    else:
        dil_raw = 0
    dil_component = dil_raw * 0.05

    # Adjustments (5 pts)
    adj_raw = 75
    if neg_equity:
        adj_raw -= 25
    if sector_flags['cyclical_sector_flag']:
        adj_raw -= 10
    if sector_flags['sector_financial_flag'] or sector_flags['sector_reit_flag']:
        adj_raw -= 5
    adj_component = max(0, adj_raw) * 0.05

    total = int(
        growth_component + roic_component + stability_component + debt_component
        + moat_component + liq_component + dil_component + adj_component
    )
    total = max(0, min(100, total))
    label = 'Pass' if total >= 70 else 'Watch' if total >= 40 else 'Fail'

    return {
        'score': total,
        'label': label,
        'quality_gate_passed': total >= val_config.quality_gate_threshold,
        'components': {
            'growth': round(growth_component, 2),
            'roic_roe': round(roic_component, 2),
            'earnings_stability': round(stability_component, 2),
            'debt': round(debt_component, 2),
            'moat': round(moat_component, 2),
            'liquidity': round(liq_component, 2),
            'dilution': round(dil_component, 2),
            'adjustments': round(adj_component, 2),
        },
        'pillars': pillars,
        'roic': roic_data,
        'roe': roe_data,
        'debt': debt_data,
        'stability': stability,
        'moat': moat,
        'liquidity': liquidity,
        'dilution': dilution,
        'sector_flags': sector_flags,
        'negative_equity_flag': neg_equity,
    }


# ──────────────────────────────────────────────────────────────────────────────
# Public entry-point  (called by analysis_service)
# ──────────────────────────────────────────────────────────────────────────────

def build_business_quality_summary(
    statements: list[dict],
    sector: str = 'Unknown',
    *,
    config: QualityConfig | None = None,
    val_config: ValuationConfig | None = None,
    graham_strict_mode: bool = False,
) -> tuple[ScoreSummary, dict[str, Any]]:
    """Return (ScoreSummary, full_detail_dict) from real computed data."""
    detail = compute_business_quality_score(
        statements=statements,
        sector=sector,
        config=config,
        val_config=val_config,
        graham_strict_mode=graham_strict_mode,
    )
    score = detail['score']
    label = detail['label']
    summary_text = {
        'Pass': 'Strong business quality with durable fundamentals.',
        'Watch': 'Mixed quality signals — needs deeper review.',
        'Fail': 'Quality gate not met — insufficient fundamental strength.',
    }[label]
    return ScoreSummary(score=score, label=label, summary=summary_text), detail
