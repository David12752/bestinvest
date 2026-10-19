"""Tests for the Valuation Engine (src/analysis/valuation.py)."""

import pytest

from src.analysis.metrics import compute_growth_pillars
from src.analysis.valuation import (
    build_valuation_summary,
    compute_fair_value,
    compute_graham_number,
    compute_payback_time,
    compute_reverse_dcf,
    compute_valuation_score,
)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def make_stmts(
    n: int = 11,
    *,
    base_eps: float = 5.0,
    growth: float = 0.10,
    equity_growth: float | None = None,
) -> list[dict]:
    eg = equity_growth if equity_growth is not None else growth
    stmts = []
    for i in range(n):
        f = (1 + growth) ** i
        ef = (1 + eg) ** i
        eps = round(base_eps * f, 4)
        revenue = round(10_000_000 * f, 2)
        equity = round(20_000_000 * ef, 2)
        fcf = round(1_500_000 * f, 2)
        stmts.append({
            'year': 2014 + i,
            'eps': eps,
            'revenue': revenue,
            'equity': equity,
            'fcf': fcf,
            'operating_income': round(1_200_000 * f, 2),
            'pretax_income': round(1_300_000 * f, 2),
            'tax_expense': round(273_000 * f, 2),
            'cash_and_equivalents': 500_000,
            'current_assets': 5_000_000,
            'current_liabilities': 2_000_000,
            'total_liabilities': 8_000_000,
            'long_term_debt': 4_000_000,
            'shares_outstanding': 2_000_000,
            'gross_margin': 0.50,
            'book_value_per_share': round(equity / 2_000_000, 4),
            'pe_ratio': round(eps * 18, 2),
        })
    return stmts


# ─────────────────────────────────────────────────────────────────────────────
# compute_fair_value
# ─────────────────────────────────────────────────────────────────────────────

class TestComputeFairValue:
    def _pillars(self, stmts):
        return compute_growth_pillars(stmts)

    def test_returns_positive_fair_value(self):
        stmts = make_stmts()
        pillars = self._pillars(stmts)
        result = compute_fair_value(
            statements=stmts,
            current_price=100.0,
            pillars=pillars,
            quality_gate_passed=True,
        )
        assert result['reason_code'] == 'ok'
        assert result['fair_value'] is not None
        assert result['fair_value'] > 0
        assert result['margin_of_safety_price'] == pytest.approx(result['fair_value'] * 0.5)

    def test_quality_gate_blocks_valuation(self):
        stmts = make_stmts()
        pillars = self._pillars(stmts)
        result = compute_fair_value(
            statements=stmts,
            current_price=100.0,
            pillars=pillars,
            quality_gate_passed=False,
        )
        assert result['reason_code'] == 'quality_gate_not_passed'
        assert result['fair_value'] is None

    def test_no_positive_eps_returns_none(self):
        stmts = make_stmts()
        for s in stmts:
            s['eps'] = -1.0
        pillars = self._pillars(stmts)
        result = compute_fair_value(
            statements=stmts,
            current_price=100.0,
            pillars=pillars,
            quality_gate_passed=True,
        )
        assert result['reason_code'] in {'no_positive_eps', 'no_valid_growth_rate'}

    def test_windage_applied(self):
        stmts = make_stmts(growth=0.15)
        pillars = self._pillars(stmts)
        result = compute_fair_value(
            statements=stmts,
            current_price=100.0,
            pillars=pillars,
            quality_gate_passed=True,
        )
        if result['g_selected'] is not None and result['g_final'] is not None:
            assert result['g_final'] == pytest.approx(result['g_selected'] * 0.75, rel=1e-4)

    def test_max_growth_cap_respected(self):
        stmts = make_stmts(growth=0.40)  # extremely high growth
        pillars = self._pillars(stmts)
        result = compute_fair_value(
            statements=stmts,
            current_price=100.0,
            pillars=pillars,
            quality_gate_passed=True,
        )
        if result.get('g_selected') is not None:
            assert result['g_selected'] <= 0.25  # MAX_GROWTH_CAP default


# ─────────────────────────────────────────────────────────────────────────────
# compute_graham_number
# ─────────────────────────────────────────────────────────────────────────────

class TestComputeGrahamNumber:
    def test_positive_values(self):
        stmts = [{'year': 2023, 'eps': 6.0, 'book_value_per_share': 40.0}]
        r = compute_graham_number(stmts)
        import math
        expected = round(math.sqrt(22.5 * 6.0 * 40.0), 4)
        assert r['graham_number'] == pytest.approx(expected)

    def test_negative_eps_returns_none(self):
        stmts = [{'year': 2023, 'eps': -2.0, 'book_value_per_share': 30.0}]
        r = compute_graham_number(stmts)
        assert r['graham_number'] is None
        assert r['flag'] == 'eps_or_bvps_not_positive'

    def test_zero_bvps_returns_none(self):
        stmts = [{'year': 2023, 'eps': 5.0, 'book_value_per_share': 0.0}]
        r = compute_graham_number(stmts)
        assert r['graham_number'] is None

    def test_uses_most_recent_year(self):
        stmts = [
            {'year': 2020, 'eps': 1.0, 'book_value_per_share': 10.0},
            {'year': 2023, 'eps': 6.0, 'book_value_per_share': 40.0},
        ]
        r = compute_graham_number(stmts)
        assert r['eps_used'] == 6.0
        assert r['bvps_used'] == 40.0


# ─────────────────────────────────────────────────────────────────────────────
# compute_payback_time
# ─────────────────────────────────────────────────────────────────────────────

class TestComputePaybackTime:
    def test_fast_payback_attractive(self):
        # small market_cap → pays back very quickly
        r = compute_payback_time(
            statements=[{'year': 2023, 'fcf': 1_000_000, 'equity': 5_000_000}],
            market_cap=3_000_000,
            g_final=0.08,
        )
        assert r['payback_years'] is not None
        assert r['payback_label'] == 'Attractive'

    def test_missing_market_cap(self):
        r = compute_payback_time(
            statements=[{'year': 2023, 'fcf': 1_000_000}],
            market_cap=None,
            g_final=0.08,
        )
        assert r['payback_years'] is None
        assert r['flag'] == 'missing_market_cap_or_growth'

    def test_no_positive_fcf(self):
        r = compute_payback_time(
            statements=[{'year': 2023, 'fcf': -500_000}],
            market_cap=10_000_000,
            g_final=0.08,
        )
        assert r['flag'] == 'no_positive_fcf'

    def test_very_high_market_cap_not_recovered(self):
        # market_cap so large it will never pay back in 20 years
        r = compute_payback_time(
            statements=[{'year': 2023, 'fcf': 1_000}],
            market_cap=1_000_000_000_000,
            g_final=0.05,
        )
        assert r['payback_years'] is None


# ─────────────────────────────────────────────────────────────────────────────
# compute_valuation_score
# ─────────────────────────────────────────────────────────────────────────────

class TestComputeValuationScore:
    def _fv_data(self, fv: float) -> dict:
        return {'fair_value': fv, 'margin_of_safety_price': fv * 0.5}

    def _pb_data(self, years: int | None, label: str) -> dict:
        return {'payback_years': years, 'payback_label': label}

    def _graham_data(self, gn: float | None) -> dict:
        return {'graham_number': gn}

    def test_price_below_mos_high_score(self):
        r = compute_valuation_score(
            current_price=40.0,  # below MOS=50
            fair_value_data=self._fv_data(100.0),
            payback_data=self._pb_data(6, 'Attractive'),
            graham_data=self._graham_data(120.0),
            source_confidence=1.0,
        )
        assert r['valuation_score'] >= 70
        assert r['label'] == 'Attractive'

    def test_price_above_fair_value_low_score(self):
        r = compute_valuation_score(
            current_price=200.0,  # 2× fair value
            fair_value_data=self._fv_data(100.0),
            payback_data=self._pb_data(None, 'Overpriced'),
            graham_data=self._graham_data(90.0),
            source_confidence=0.5,
        )
        assert r['valuation_score'] < 40

    def test_missing_fair_value(self):
        r = compute_valuation_score(
            current_price=100.0,
            fair_value_data={'fair_value': None, 'margin_of_safety_price': None},
            payback_data=self._pb_data(None, 'Overpriced'),
            graham_data=self._graham_data(None),
        )
        assert r['reason_code'] == 'missing_price_or_fair_value'
        assert r['valuation_score'] == 0

    def test_score_bounds(self):
        r = compute_valuation_score(
            current_price=50.0,
            fair_value_data=self._fv_data(80.0),
            payback_data=self._pb_data(10, 'Watch'),
            graham_data=self._graham_data(70.0),
            source_confidence=0.8,
        )
        assert 0 <= r['valuation_score'] <= 100


# ─────────────────────────────────────────────────────────────────────────────
# build_valuation_summary  (public API)
# ─────────────────────────────────────────────────────────────────────────────

class TestBuildValuationSummary:
    def test_returns_summary_and_detail(self):
        stmts = make_stmts()
        pillars = compute_growth_pillars(stmts)
        summary, detail = build_valuation_summary(
            statements=stmts,
            current_price=50.0,
            market_cap=100_000_000,
            pillars=pillars,
            quality_gate_passed=True,
            source_confidence=1.0,
        )
        assert hasattr(summary, 'score')
        assert hasattr(summary, 'label')
        assert 'fair_value' in detail

    def test_label_matches_score(self):
        stmts = make_stmts(growth=0.12)
        pillars = compute_growth_pillars(stmts)
        summary, _ = build_valuation_summary(
            statements=stmts,
            current_price=30.0,
            market_cap=60_000_000,
            pillars=pillars,
            quality_gate_passed=True,
            source_confidence=1.0,
        )
        if summary.score >= 70:
            assert summary.label == 'Attractive'
        elif summary.score >= 40:
            assert summary.label == 'Fair'
        else:
            assert summary.label == 'Overpriced'

    def test_quality_gate_fail_yields_no_fair_value(self):
        stmts = make_stmts()
        pillars = compute_growth_pillars(stmts)
        _, detail = build_valuation_summary(
            statements=stmts,
            current_price=100.0,
            pillars=pillars,
            quality_gate_passed=False,
        )
        assert detail.get('fair_value') is None


# ─────────────────────────────────────────────────────────────────────────────
# compute_reverse_dcf  (Sprint 9)
# ─────────────────────────────────────────────────────────────────────────────

class TestReverseDcf:
    def test_returns_implied_growth(self):
        stmts = make_stmts()
        result = compute_reverse_dcf(statements=stmts, current_price=100.0)
        assert result['implied_growth_rate'] is not None
        assert result['flag'] is None

    def test_higher_price_implies_higher_growth(self):
        stmts = make_stmts()
        low = compute_reverse_dcf(statements=stmts, current_price=50.0)
        high = compute_reverse_dcf(statements=stmts, current_price=200.0)
        assert low['implied_growth_rate'] < high['implied_growth_rate']

    def test_missing_price_returns_none(self):
        stmts = make_stmts()
        result = compute_reverse_dcf(statements=stmts, current_price=None)
        assert result['implied_growth_rate'] is None
        assert result['flag'] == 'missing_price'

    def test_no_eps_returns_none(self):
        stmts = make_stmts()
        for s in stmts:
            s['eps'] = -1.0
        result = compute_reverse_dcf(statements=stmts, current_price=100.0)
        assert result['implied_growth_rate'] is None

    def test_summary_includes_reverse_dcf(self):
        stmts = make_stmts()
        pillars = compute_growth_pillars(stmts)
        _, detail = build_valuation_summary(
            statements=stmts,
            current_price=100.0,
            market_cap=200_000_000,
            pillars=pillars,
            quality_gate_passed=True,
            source_confidence=1.0,
        )
        assert 'reverse_dcf' in detail
        assert detail['reverse_dcf'].get('implied_growth_rate') is not None
