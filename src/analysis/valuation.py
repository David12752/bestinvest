"""Valuation Engine — Fair Value, Graham Number, Payback Time, valuation score."""

from __future__ import annotations

import math
import statistics
from typing import Any

from src.config.settings import ValuationConfig
from src.models.analysis import ScoreSummary


# ──────────────────────────────────────────────────────────────────────────────
# Growth-rate selection
# ──────────────────────────────────────────────────────────────────────────────

def _select_growth_rate(
    *,
    pillars: dict[str, dict[int, Any]],
    analyst_estimate: float | None,
    max_growth_cap: float,
) -> dict[str, Any]:
    """g = min(Equity_5Y, EPS_5Y, Revenue_5Y, analyst_estimate, MAX_GROWTH_CAP)."""
    candidates: dict[str, float] = {}
    for field in ['equity', 'eps', 'revenue']:
        val = pillars.get(field, {}).get(5, {}).get('value')
        if val is not None:
            candidates[f'{field}_cagr_5y'] = val
    if analyst_estimate is not None:
        candidates['analyst_estimate'] = analyst_estimate

    if not candidates:
        return {
            'g_selected': None,
            'g_source': None,
            'g_capped': False,
            'growth_divergence_flag': False,
            'analyst_data_missing': analyst_estimate is None,
            'reason_code': 'no_valid_growth_inputs',
        }

    g_min_key = min(candidates, key=lambda k: candidates[k])
    g_min = candidates[g_min_key]
    capped = g_min > max_growth_cap
    g_selected = min(g_min, max_growth_cap)

    divergence = False
    if len(candidates) >= 2:
        vals = list(candidates.values())
        divergence = (max(vals) - min(vals)) >= 0.15

    return {
        'g_selected': round(g_selected, 6),
        'g_source': g_min_key,
        'g_capped': capped,
        'growth_divergence_flag': divergence,
        'analyst_data_missing': analyst_estimate is None,
        'reason_code': 'ok',
        'all_candidates': {k: round(v, 6) for k, v in candidates.items()},
    }


# ──────────────────────────────────────────────────────────────────────────────
# Fair Value
# ──────────────────────────────────────────────────────────────────────────────

def compute_fair_value(
    *,
    statements: list[dict],
    current_price: float | None,
    analyst_growth_estimate: float | None = None,
    market_cap: float | None = None,
    pillars: dict[str, dict[int, Any]],
    config: ValuationConfig | None = None,
    quality_gate_passed: bool = True,
) -> dict[str, Any]:
    """Fair Value = (EPS₀ × (1+g_final)^10 × FuturePE) / (1+MARR)^10.  MOS = 0.5 × FV."""
    if config is None:
        config = ValuationConfig()

    if not quality_gate_passed:
        return {
            'fair_value': None,
            'margin_of_safety_price': None,
            'g_selected': None,
            'g_final': None,
            'future_pe': None,
            'windage_factor': config.windage_factor,
            'reason_code': 'quality_gate_not_passed',
        }

    sorted_stmts = sorted(statements, key=lambda x: x.get('year', 0))
    valid_eps = [s.get('eps') for s in sorted_stmts if s.get('eps') is not None and s.get('eps') > 0]
    if not valid_eps:
        return {
            'fair_value': None,
            'margin_of_safety_price': None,
            'g_selected': None,
            'g_final': None,
            'future_pe': None,
            'reason_code': 'no_positive_eps',
        }
    eps0 = valid_eps[-1]

    g_result = _select_growth_rate(
        pillars=pillars,
        analyst_estimate=analyst_growth_estimate,
        max_growth_cap=config.max_growth_cap,
    )
    g_selected = g_result['g_selected']
    if g_selected is None or g_selected <= 0:
        return {
            'fair_value': None,
            'margin_of_safety_price': None,
            'g_result': g_result,
            'reason_code': 'no_valid_growth_rate',
        }

    g_final = round(g_selected * config.windage_factor, 6)

    # Historical median P/E
    pe_values: list[float] = [
        s['pe_ratio'] for s in sorted_stmts
        if s.get('pe_ratio') is not None and s.get('pe_ratio') > 0
    ]
    hist_median_pe = round(statistics.median(pe_values), 2) if pe_values else None

    g_percent = g_final * 100
    pe_candidates = [2 * g_percent, float(config.max_pe_cap)]
    if hist_median_pe is not None:
        pe_candidates.append(hist_median_pe)
    future_pe = max(5.0, round(min(pe_candidates), 2))

    future_eps = eps0 * (1 + g_final) ** 10
    fair_value = round(future_eps * future_pe / (1 + config.marr) ** 10, 4)
    mos = round(fair_value * 0.5, 4)

    return {
        'fair_value': fair_value,
        'margin_of_safety_price': mos,
        'eps0': round(eps0, 4),
        'g_selected': g_selected,
        'g_final': g_final,
        'windage_factor': config.windage_factor,
        'future_pe': future_pe,
        'historical_median_pe': hist_median_pe,
        'marr': config.marr,
        'g_result': g_result,
        'reason_code': 'ok',
    }


# ──────────────────────────────────────────────────────────────────────────────
# Graham Number
# ──────────────────────────────────────────────────────────────────────────────

def compute_graham_number(statements: list[dict]) -> dict[str, Any]:
    """Graham Number = sqrt(22.5 × EPS × Book Value Per Share)."""
    for s in reversed(sorted(statements, key=lambda x: x.get('year', 0))):
        eps = s.get('eps')
        bvps = s.get('book_value_per_share')
        if eps is not None and bvps is not None and eps > 0 and bvps > 0:
            return {
                'graham_number': round(math.sqrt(22.5 * eps * bvps), 4),
                'eps_used': eps,
                'bvps_used': bvps,
                'flag': None,
            }
    return {'graham_number': None, 'flag': 'eps_or_bvps_not_positive'}


# ──────────────────────────────────────────────────────────────────────────────
# Payback Time
# ──────────────────────────────────────────────────────────────────────────────

def compute_payback_time(
    *,
    statements: list[dict],
    market_cap: float | None,
    g_final: float | None,
    max_years: int = 20,
) -> dict[str, Any]:
    """Years until cumulative projected FCF >= market_cap."""
    if market_cap is None or market_cap <= 0 or g_final is None:
        return {'payback_years': None, 'payback_label': 'Overpriced', 'flag': 'missing_market_cap_or_growth'}

    sorted_stmts = sorted(statements, key=lambda x: x.get('year', 0))
    fcf0 = next(
        (s.get('fcf') for s in reversed(sorted_stmts) if s.get('fcf') is not None and s.get('fcf') > 0),
        None,
    )
    if fcf0 is None:
        return {'payback_years': None, 'payback_label': 'Overpriced', 'flag': 'no_positive_fcf'}

    cumulative = 0.0
    for year in range(1, max_years + 1):
        cumulative += fcf0 * (1 + g_final) ** year
        if cumulative >= market_cap:
            label = 'Attractive' if year <= 8 else 'Watch' if year <= 12 else 'Overpriced'
            return {'payback_years': year, 'payback_label': label, 'flag': None}

    return {
        'payback_years': None,
        'payback_label': 'Overpriced',
        'flag': f'not_recovered_within_{max_years}_years',
    }


# ──────────────────────────────────────────────────────────────────────────────
# Reverse DCF  (implied growth rate from current market price)
# ──────────────────────────────────────────────────────────────────────────────

def compute_reverse_dcf(
    *,
    statements: list[dict],
    current_price: float | None,
    config: ValuationConfig | None = None,
) -> dict[str, Any]:
    """What growth rate does the market price imply?

    Solve for g in: Price = EPS₀ × (1+g)^10 × 2g×100 / (1+MARR)^10.
    Uses iterative bisection between -20% and +50%.
    """
    if config is None:
        config = ValuationConfig()

    if current_price is None or current_price <= 0:
        return {'implied_growth_rate': None, 'flag': 'missing_price'}

    sorted_stmts = sorted(statements, key=lambda x: x.get('year', 0))
    valid_eps = [s.get('eps') for s in sorted_stmts if s.get('eps') is not None and s.get('eps') > 0]
    if not valid_eps:
        return {'implied_growth_rate': None, 'flag': 'no_positive_eps'}
    eps0 = valid_eps[-1]

    discount = (1 + config.marr) ** 10

    def _fair_value_at_g(g: float) -> float:
        future_eps = eps0 * (1 + g) ** 10
        pe = max(5.0, min(2 * g * 100, float(config.max_pe_cap)))
        return future_eps * pe / discount

    lo, hi = -0.20, 0.50
    for _ in range(80):
        mid = (lo + hi) / 2
        fv = _fair_value_at_g(mid)
        if fv < current_price:
            lo = mid
        else:
            hi = mid
        if abs(hi - lo) < 0.0001:
            break

    implied_g = round((lo + hi) / 2, 4)
    label = (
        'Market expects high growth' if implied_g >= 0.15
        else 'Moderate growth priced in' if implied_g >= 0.08
        else 'Low or negative growth priced in'
    )
    return {
        'implied_growth_rate': implied_g,
        'eps0': round(eps0, 4),
        'label': label,
        'flag': None,
    }


# ──────────────────────────────────────────────────────────────────────────────
# Valuation Score
# ──────────────────────────────────────────────────────────────────────────────

def compute_valuation_score(
    *,
    current_price: float | None,
    fair_value_data: dict[str, Any],
    payback_data: dict[str, Any],
    graham_data: dict[str, Any],
    source_confidence: float = 1.0,
    config: ValuationConfig | None = None,
) -> dict[str, Any]:
    """Score 0–100 per PLAN weights: MOS 40% | FV 25% | Payback 15% | Graham 10% | Conf 10%."""
    if config is None:
        config = ValuationConfig()

    fv = fair_value_data.get('fair_value')
    mos = fair_value_data.get('margin_of_safety_price')

    if current_price is None or fv is None:
        return {'valuation_score': 0, 'label': 'Overpriced', 'reason_code': 'missing_price_or_fair_value'}

    # MOS component (40 pts)
    if mos and current_price <= mos:
        mos_raw = 100
    elif current_price <= fv:
        mos_raw = 60
    elif current_price <= fv * 1.2:
        mos_raw = 30
    else:
        mos_raw = 0
    mos_component = mos_raw * 0.40

    # Fair Value component (25 pts)
    ratio = current_price / fv if fv > 0 else 999
    fv_raw = 100 if ratio <= 0.5 else 80 if ratio <= 0.75 else 60 if ratio <= 1.0 else 30 if ratio <= 1.25 else 0
    fv_component = fv_raw * 0.25

    # Payback component (15 pts)
    pb_label = payback_data.get('payback_label', 'Overpriced')
    pb_raw = 100 if pb_label == 'Attractive' else 50 if pb_label == 'Watch' else 0
    pb_component = pb_raw * 0.15

    # Graham component (10 pts)
    gn = graham_data.get('graham_number')
    if gn and current_price and current_price < gn:
        graham_raw = 100
    elif gn and current_price and current_price < gn * 1.25:
        graham_raw = 50
    else:
        graham_raw = 0
    graham_component = graham_raw * 0.10

    # Confidence modifier (10 pts)
    conf_component = source_confidence * 100 * 0.10

    total = int(mos_component + fv_component + pb_component + graham_component + conf_component)
    total = max(0, min(100, total))
    label = 'Attractive' if total >= 70 else 'Fair' if total >= 40 else 'Overpriced'

    return {
        'valuation_score': total,
        'label': label,
        'components': {
            'mos': round(mos_component, 2),
            'fair_value': round(fv_component, 2),
            'payback': round(pb_component, 2),
            'graham': round(graham_component, 2),
            'confidence': round(conf_component, 2),
        },
        'reason_code': 'ok',
    }


# ──────────────────────────────────────────────────────────────────────────────
# Public entry-point  (called by analysis_service)
# ──────────────────────────────────────────────────────────────────────────────

def build_valuation_summary(
    *,
    statements: list[dict],
    current_price: float | None,
    market_cap: float | None = None,
    analyst_growth_estimate: float | None = None,
    pillars: dict[str, dict[int, Any]],
    quality_gate_passed: bool = True,
    source_confidence: float = 1.0,
    config: ValuationConfig | None = None,
) -> tuple[ScoreSummary, dict[str, Any]]:
    """Return (ScoreSummary, full_detail_dict) from real computed valuation data."""
    if config is None:
        config = ValuationConfig()

    fv_data = compute_fair_value(
        statements=statements,
        current_price=current_price,
        analyst_growth_estimate=analyst_growth_estimate,
        market_cap=market_cap,
        pillars=pillars,
        config=config,
        quality_gate_passed=quality_gate_passed,
    )
    graham_data = compute_graham_number(statements)
    payback_data = compute_payback_time(
        statements=statements,
        market_cap=market_cap,
        g_final=fv_data.get('g_final'),
    )
    reverse_dcf_data = compute_reverse_dcf(
        statements=statements,
        current_price=current_price,
        config=config,
    )
    score_data = compute_valuation_score(
        current_price=current_price,
        fair_value_data=fv_data,
        payback_data=payback_data,
        graham_data=graham_data,
        source_confidence=source_confidence,
        config=config,
    )

    detail = {
        **fv_data,
        'graham_number': graham_data.get('graham_number'),
        'payback_time_years': payback_data.get('payback_years'),
        'payback_label': payback_data.get('payback_label'),
        'reverse_dcf': reverse_dcf_data,
    }

    score = score_data['valuation_score']
    label = score_data['label']
    summary_text = {
        'Attractive': 'Price sits in an attractive range versus conservative assumptions.',
        'Fair': 'Price looks reasonable but not deeply discounted.',
        'Overpriced': 'Price leaves limited margin of safety.',
    }[label]

    return ScoreSummary(score=score, label=label, summary=summary_text), detail
