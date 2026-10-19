"""Tests for the Business Quality Metrics Engine (src/analysis/metrics.py)."""

import pytest

from src.analysis.metrics import (
    build_business_quality_summary,
    compute_business_quality_score,
    compute_cagr,
    compute_current_ratio_flag,
    compute_debt_fcf,
    compute_earnings_stability,
    compute_growth_pillars,
    compute_moat_proxy,
    compute_ncav,
    compute_owner_earnings,
    compute_pe_pb_graham_pass,
    compute_roic,
    compute_roe,
    compute_small_cap_flag,
    detect_dilution_flag,
    detect_methodology_mismatch,
    detect_negative_equity_flag,
    detect_sector_flags,
)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def make_statements(n: int = 10, *, base_eps: float = 2.0, growth: float = 0.10) -> list[dict]:
    """Generate synthetic annual statements growing at `growth` rate."""
    stmts = []
    for i in range(n):
        factor = (1 + growth) ** i
        eps = round(base_eps * factor, 4)
        revenue = round(5_000_000 * factor, 2)
        equity = round(10_000_000 * factor, 2)
        fcf = round(800_000 * factor, 2)
        oi = round(600_000 * factor, 2)
        stmts.append({
            'year': 2015 + i,
            'eps': eps,
            'revenue': revenue,
            'equity': equity,
            'fcf': fcf,
            'operating_income': oi,
            'pretax_income': round(oi * 1.05, 2),
            'tax_expense': round(oi * 0.21, 2),
            'cash_and_equivalents': 200_000,
            'current_assets': 3_000_000,
            'current_liabilities': 1_200_000,
            'total_liabilities': 5_000_000,
            'long_term_debt': 2_000_000,
            'depreciation_amortization': 50_000,
            'capex': 80_000,
            'shares_outstanding': 1_000_000,
            'gross_margin': 0.45,
            'book_value_per_share': round(equity / 1_000_000, 4),
            'pe_ratio': round(eps * 20, 2),
        })
    return stmts


# ─────────────────────────────────────────────────────────────────────────────
# compute_cagr
# ─────────────────────────────────────────────────────────────────────────────

class TestComputeCagr:
    def test_standard_growth(self):
        # 10% annual growth over 5 years → CAGR ≈ 0.10
        values = [100.0, 110.0, 121.0, 133.1, 146.41, 161.05]
        result = compute_cagr(values, 5)
        assert result['reason_code'] == 'ok'
        assert abs(result['value'] - 0.10) < 0.0001
        assert not result['growth_stability_fail']

    def test_insufficient_data(self):
        result = compute_cagr([1.0, 2.0], 5)
        assert result['reason_code'] == 'insufficient_data'
        assert result['value'] is None

    def test_negative_beginning_value(self):
        result = compute_cagr([-1.0, 1.0, 2.0, 3.0, 4.0, 5.0], 5)
        assert result['reason_code'] == 'negative_beginning_value'
        assert result['growth_stability_fail'] is True

    def test_negative_ending_value(self):
        result = compute_cagr([5.0, 4.0, 3.0, 2.0, 1.0, -1.0], 5)
        assert result['reason_code'] == 'negative_ending_value'
        assert result['growth_stability_fail'] is True

    def test_none_values_skipped(self):
        values = [100.0, None, 121.0, None, 146.41, 161.05]
        result = compute_cagr(values, 5)
        assert result['reason_code'] == 'ok'

    def test_one_year_yoy(self):
        result = compute_cagr([100.0, 110.0], 1)
        assert result['reason_code'] == 'ok'
        assert abs(result['value'] - 0.10) < 0.001


# ─────────────────────────────────────────────────────────────────────────────
# compute_growth_pillars
# ─────────────────────────────────────────────────────────────────────────────

class TestGrowthPillars:
    def test_all_four_fields_present(self):
        stmts = make_statements(11)
        result = compute_growth_pillars(stmts)
        for field in ['eps', 'revenue', 'equity', 'fcf']:
            assert field in result
            for years in [1, 3, 5, 10]:
                assert years in result[field]

    def test_10pct_growth_recognized(self):
        stmts = make_statements(11, growth=0.10)
        result = compute_growth_pillars(stmts)
        cagr_5 = result['eps'][5]['value']
        assert cagr_5 is not None
        assert abs(cagr_5 - 0.10) < 0.001


# ─────────────────────────────────────────────────────────────────────────────
# compute_roic
# ─────────────────────────────────────────────────────────────────────────────

class TestComputeRoic:
    def test_roic_pass_above_15pct(self):
        stmts = make_statements(5)
        result = compute_roic(stmts)
        assert result['average_roic'] is not None
        assert result['roic_pass'] == (result['average_roic'] >= 0.15)

    def test_negative_ic_flag(self):
        # equity=1, ltd=0, cash=500 → IC < 0
        stmts = [{'year': 2020, 'operating_income': 100, 'equity': 1,
                  'long_term_debt': 0, 'cash_and_equivalents': 500,
                  'pretax_income': 120, 'tax_expense': 25}]
        result = compute_roic(stmts)
        assert result['negative_invested_capital_flag'] is True
        assert result['recent_roic'] is None

    def test_missing_data_handled(self):
        stmts = [{'year': 2020, 'operating_income': None, 'equity': None}]
        result = compute_roic(stmts)
        assert result['average_roic'] is None


# ─────────────────────────────────────────────────────────────────────────────
# compute_roe
# ─────────────────────────────────────────────────────────────────────────────

class TestComputeRoe:
    def test_positive_roe(self):
        stmts = [{'year': 2022, 'eps': 5.0, 'shares_outstanding': 1_000,
                  'equity': 25_000}]
        result = compute_roe(stmts)
        # net_income = 5*1000=5000; equity=25000 → ROE=0.2
        assert result['recent_roe'] is not None
        assert abs(result['recent_roe'] - 0.2) < 0.001

    def test_negative_equity_skipped(self):
        stmts = [{'year': 2022, 'eps': 5.0, 'shares_outstanding': 100,
                  'equity': -1000}]
        result = compute_roe(stmts)
        assert result['recent_roe'] is None


# ─────────────────────────────────────────────────────────────────────────────
# compute_debt_fcf
# ─────────────────────────────────────────────────────────────────────────────

class TestDebtFcf:
    def test_pass_under_4_years(self):
        stmts = [{'year': 2023, 'long_term_debt': 3_000_000, 'fcf': 1_000_000}]
        result = compute_debt_fcf(stmts)
        assert result['debt_pass'] is True
        assert result['debt_years'] == 3.0

    def test_watch_4_to_7_years(self):
        stmts = [{'year': 2023, 'long_term_debt': 5_000_000, 'fcf': 1_000_000}]
        result = compute_debt_fcf(stmts)
        assert result['debt_pass'] is False
        assert result['debt_watch'] is True

    def test_negative_fcf_flagged(self):
        stmts = [{'year': 2023, 'long_term_debt': 1_000_000, 'fcf': -200_000}]
        result = compute_debt_fcf(stmts)
        assert result['flag'] == 'negative_fcf'

    def test_no_data(self):
        result = compute_debt_fcf([{'year': 2023}])
        assert result['flag'] == 'missing_data'


# ─────────────────────────────────────────────────────────────────────────────
# compute_earnings_stability
# ─────────────────────────────────────────────────────────────────────────────

class TestEarningsStability:
    def test_stable_positive_eps_passes(self):
        stmts = [{'year': 2015 + i, 'eps': 2.0 + i * 0.1} for i in range(10)]
        result = compute_earnings_stability(stmts)
        assert result['earnings_stability_pass'] is True
        assert result['negative_years_count'] == 0
        assert result['stability_score'] > 80

    def test_many_negative_eps_fails(self):
        stmts = [{'year': 2015 + i, 'eps': -1.0 + i * 0.2} for i in range(8)]
        result = compute_earnings_stability(stmts)
        assert result['negative_years_count'] >= 4
        assert result['stability_score'] < 70

    def test_graham_strict_mode_zero_negatives(self):
        stmts = [{'year': 2015 + i, 'eps': 2.0 if i != 3 else -0.5} for i in range(10)]
        result = compute_earnings_stability(stmts, graham_strict_mode=True)
        assert result['earnings_stability_pass'] is False

    def test_no_eps_data(self):
        result = compute_earnings_stability([{'year': 2020}])
        assert result['flag'] == 'no_eps_data'


# ─────────────────────────────────────────────────────────────────────────────
# compute_moat_proxy
# ─────────────────────────────────────────────────────────────────────────────

class TestMoatProxy:
    def test_high_roic_and_stable_gm(self):
        stmts = make_statements(7)
        result = compute_moat_proxy(stmts)
        assert result['moat_proxy_score'] >= 0
        assert result['moat_proxy_score'] <= 100

    def test_no_data_returns_zero(self):
        stmts = [{'year': 2020}]
        result = compute_moat_proxy(stmts)
        assert result['flag'] == 'no_data'
        assert result['moat_proxy_score'] == 0


# ─────────────────────────────────────────────────────────────────────────────
# compute_current_ratio_flag
# ─────────────────────────────────────────────────────────────────────────────

class TestCurrentRatioFlag:
    def test_pass_above_2(self):
        stmts = [{'year': 2023, 'current_assets': 300_000, 'current_liabilities': 100_000}]
        r = compute_current_ratio_flag(stmts)
        assert r['current_ratio_pass'] is True
        assert r['current_ratio'] == pytest.approx(3.0)

    def test_watch_between_1_5_and_2(self):
        stmts = [{'year': 2023, 'current_assets': 175, 'current_liabilities': 100}]
        r = compute_current_ratio_flag(stmts)
        assert r['current_ratio_watch'] is True

    def test_fail_below_1_5(self):
        stmts = [{'year': 2023, 'current_assets': 100, 'current_liabilities': 100}]
        r = compute_current_ratio_flag(stmts)
        assert r['current_ratio_fail'] is True


# ─────────────────────────────────────────────────────────────────────────────
# compute_ncav
# ─────────────────────────────────────────────────────────────────────────────

class TestNcav:
    def test_positive_ncav(self):
        stmts = [{'year': 2023, 'current_assets': 10_000, 'total_liabilities': 4_000,
                  'shares_outstanding': 1_000}]
        r = compute_ncav(stmts)
        assert r['ncav'] == 6_000
        assert r['ncav_per_share'] == 6.0

    def test_negative_ncav(self):
        stmts = [{'year': 2023, 'current_assets': 3_000, 'total_liabilities': 8_000,
                  'shares_outstanding': 1_000}]
        r = compute_ncav(stmts)
        assert r['ncav'] == -5_000


# ─────────────────────────────────────────────────────────────────────────────
# detect_sector_flags
# ─────────────────────────────────────────────────────────────────────────────

class TestSectorFlags:
    def test_energy_is_cyclical(self):
        flags = detect_sector_flags('Energy')
        assert flags['cyclical_sector_flag'] is True
        assert flags['sector_financial_flag'] is False

    def test_banks_financial(self):
        flags = detect_sector_flags('Banks')
        assert flags['sector_financial_flag'] is True

    def test_reit(self):
        flags = detect_sector_flags('REITs')
        assert flags['sector_reit_flag'] is True

    def test_utilities(self):
        flags = detect_sector_flags('Utilities')
        assert flags['sector_utility_flag'] is True

    def test_tech_no_flags(self):
        flags = detect_sector_flags('Technology')
        assert not any(flags.values())


# ─────────────────────────────────────────────────────────────────────────────
# detect_dilution_flag
# ─────────────────────────────────────────────────────────────────────────────

class TestDilutionFlag:
    def test_dilution_detected(self):
        # shares grew > 10%
        stmts = [
            {'year': 2015, 'shares_outstanding': 1_000_000},
            {'year': 2024, 'shares_outstanding': 1_200_000},
        ]
        r = detect_dilution_flag(stmts)
        assert r['dilution_flag'] is True

    def test_buyback_bonus(self):
        stmts = [
            {'year': 2015, 'shares_outstanding': 1_000_000},
            {'year': 2024, 'shares_outstanding': 900_000},
        ]
        r = detect_dilution_flag(stmts)
        assert r['buyback_bonus'] is True

    def test_stable_shares_no_flag(self):
        stmts = [
            {'year': 2015, 'shares_outstanding': 1_000_000},
            {'year': 2024, 'shares_outstanding': 1_050_000},
        ]
        r = detect_dilution_flag(stmts)
        assert r['dilution_flag'] is False
        assert r['buyback_bonus'] is False


# ─────────────────────────────────────────────────────────────────────────────
# detect_negative_equity_flag
# ─────────────────────────────────────────────────────────────────────────────

class TestNegativeEquityFlag:
    def test_negative_equity(self):
        stmts = [{'year': 2023, 'equity': -5_000_000}]
        assert detect_negative_equity_flag(stmts) is True

    def test_positive_equity(self):
        stmts = [{'year': 2023, 'equity': 5_000_000}]
        assert detect_negative_equity_flag(stmts) is False


# ─────────────────────────────────────────────────────────────────────────────
# compute_business_quality_score  (integration)
# ─────────────────────────────────────────────────────────────────────────────

class TestBusinessQualityScore:
    def test_high_quality_company_passes(self):
        stmts = make_statements(11, growth=0.12)
        result = compute_business_quality_score(statements=stmts, sector='Technology')
        assert result['score'] > 40
        assert result['label'] in {'Pass', 'Watch', 'Fail'}
        assert 'components' in result

    def test_score_bounds(self):
        stmts = make_statements(6)
        result = compute_business_quality_score(statements=stmts)
        assert 0 <= result['score'] <= 100

    def test_financial_sector_flag_penalty(self):
        stmts = make_statements(6)
        base = compute_business_quality_score(statements=stmts, sector='Technology')
        financial = compute_business_quality_score(statements=stmts, sector='Banks')
        assert financial['sector_flags']['sector_financial_flag'] is True
        # financial penalty means score is same or lower
        assert financial['score'] <= base['score']

    def test_negative_equity_penalizes_score(self):
        stmts = make_statements(6)
        # Flip equity negative in most recent year
        stmts[-1] = {**stmts[-1], 'equity': -1_000_000}
        result = compute_business_quality_score(statements=stmts)
        assert result['negative_equity_flag'] is True


# ─────────────────────────────────────────────────────────────────────────────
# build_business_quality_summary  (public API)
# ─────────────────────────────────────────────────────────────────────────────

class TestBuildBusinessQualitySummary:
    def test_returns_score_summary_and_detail(self):
        stmts = make_statements(11)
        summary, detail = build_business_quality_summary(stmts, 'Technology')
        assert hasattr(summary, 'score')
        assert hasattr(summary, 'label')
        assert 'components' in detail

    def test_label_matches_score_range(self):
        stmts = make_statements(11, growth=0.15)
        summary, _ = build_business_quality_summary(stmts)
        if summary.score >= 70:
            assert summary.label == 'Pass'
        elif summary.score >= 40:
            assert summary.label == 'Watch'
        else:
            assert summary.label == 'Fail'


# ─────────────────────────────────────────────────────────────────────────────
# compute_owner_earnings  (Sprint 9)
# ─────────────────────────────────────────────────────────────────────────────

class TestOwnerEarnings:
    def test_positive_owner_earnings(self):
        stmts = make_statements(5)
        result = compute_owner_earnings(stmts)
        assert result['owner_earnings'] is not None
        assert result['owner_earnings'] > 0
        assert result['flag'] is None
        # Owner earnings = net_income + D&A - capex
        assert result['net_income'] is not None

    def test_owner_earnings_per_share(self):
        stmts = make_statements(3)
        result = compute_owner_earnings(stmts)
        assert result['owner_earnings_per_share'] is not None
        assert result['owner_earnings_per_share'] > 0

    def test_missing_data_returns_none(self):
        stmts = [{'year': 2024, 'eps': 5.0, 'shares_outstanding': 1_000_000}]
        result = compute_owner_earnings(stmts)
        assert result['owner_earnings'] is None
        assert result['flag'] == 'missing_data'


# ─────────────────────────────────────────────────────────────────────────────
# compute_ncav with opportunity flag  (Sprint 9)
# ─────────────────────────────────────────────────────────────────────────────

class TestNcavOpportunity:
    def test_ncav_opportunity_detected(self):
        stmts = [{'year': 2024, 'current_assets': 10_000_000, 'total_liabilities': 5_000_000,
                   'shares_outstanding': 1_000_000}]
        # NCAV/share = 5.0, price = 3.0 → opportunity
        result = compute_ncav(stmts, current_price=3.0)
        assert result['ncav_opportunity_flag'] is True
        assert result['ncav_per_share'] == 5.0

    def test_ncav_no_opportunity_when_price_above(self):
        stmts = [{'year': 2024, 'current_assets': 10_000_000, 'total_liabilities': 5_000_000,
                   'shares_outstanding': 1_000_000}]
        result = compute_ncav(stmts, current_price=10.0)
        assert result['ncav_opportunity_flag'] is False

    def test_ncav_no_opportunity_when_ncav_negative(self):
        stmts = [{'year': 2024, 'current_assets': 2_000_000, 'total_liabilities': 5_000_000,
                   'shares_outstanding': 1_000_000}]
        result = compute_ncav(stmts, current_price=1.0)
        assert result['ncav_opportunity_flag'] is False


# ─────────────────────────────────────────────────────────────────────────────
# compute_small_cap_flag  (Sprint 9)
# ─────────────────────────────────────────────────────────────────────────────

class TestSmallCapFlag:
    def test_small_cap_detected(self):
        result = compute_small_cap_flag(500_000_000)
        assert result['small_cap_flag'] is True

    def test_large_cap_no_flag(self):
        result = compute_small_cap_flag(50_000_000_000)
        assert result['small_cap_flag'] is False

    def test_missing_market_cap(self):
        result = compute_small_cap_flag(None)
        assert result['small_cap_flag'] is False
        assert result['flag'] == 'missing_market_cap'


# ─────────────────────────────────────────────────────────────────────────────
# compute_pe_pb_graham_pass  (Sprint 9)
# ─────────────────────────────────────────────────────────────────────────────

class TestPePbGrahamPass:
    def test_graham_pass(self):
        stmts = [{'year': 2024, 'pe_ratio': 12.0, 'pb_ratio': 1.2}]
        result = compute_pe_pb_graham_pass(stmts)
        assert result['pe_graham_pass'] is True
        assert result['pb_graham_pass'] is True
        assert result['pe_x_pb_graham_pass'] is True

    def test_graham_fail(self):
        stmts = [{'year': 2024, 'pe_ratio': 30.0, 'pb_ratio': 5.0}]
        result = compute_pe_pb_graham_pass(stmts)
        assert result['pe_graham_pass'] is False
        assert result['pb_graham_pass'] is False
        assert result['pe_x_pb_graham_pass'] is False

    def test_missing_data(self):
        stmts = [{'year': 2024}]
        result = compute_pe_pb_graham_pass(stmts)
        assert result['pe_ratio'] is None
        assert result['flag'] == 'missing_data'


# ─────────────────────────────────────────────────────────────────────────────
# detect_methodology_mismatch  (Sprint 9)
# ─────────────────────────────────────────────────────────────────────────────

class TestMethodologyMismatch:
    def test_financial_sector_mismatch(self):
        flags = detect_sector_flags('Banks')
        result = detect_methodology_mismatch(flags)
        assert result['methodology_mismatch'] is True
        assert 'financial_sector' in result['mismatch_reasons']

    def test_technology_no_mismatch(self):
        flags = detect_sector_flags('Technology')
        result = detect_methodology_mismatch(flags)
        assert result['methodology_mismatch'] is False
        assert result['mismatch_reasons'] == []
