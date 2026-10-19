from src.models.analysis import AnalysisResult, ScoreSummary
from src.ui.charts import build_growth_pillars_chart, build_price_comparison_chart
from src.ui.components import (
    build_checklist_mode_steps,
    build_hold_sell_guidance,
    dividend_info_html,
    evaluate_three_circles_gate,
    first_run_banner_html,
    generate_ai_summary,
    graham_pe_pb_badges_html,
    insight_panel_html,
    insider_ownership_html,
    mini_kpi_html,
    methodology_mismatch_badge,
    metric_card_html,
    ncav_opportunity_html,
    owner_earnings_card_html,
    parameter_card_html,
    progress_card_html,
    reverse_dcf_placeholder,
    score_ring_html,
    small_cap_warning_html,
    status_tone,
    top_nav_html,
    valuation_bar_html,
)
from src.ui.quality import compute_statement_completeness, summarize_result_quality, summarize_screener_quality


def test_status_tone_maps_labels() -> None:
    assert status_tone('Pass') == 'pass'
    assert status_tone('Attractive') == 'pass'
    assert status_tone('Watch – wait for a better price') == 'watch'
    assert status_tone('Overpriced') == 'fail'
    assert status_tone('Unknown') == 'na'


def test_price_comparison_chart_has_values() -> None:
    figure = build_price_comparison_chart(current_price=100.0, fair_value=150.0, margin_of_safety_price=75.0)
    assert len(figure.data) == 1
    assert list(figure.data[0].y) == ['Current Price', 'Fair Value', 'MOS Price']


def test_growth_pillars_chart_has_four_traces() -> None:
    figure = build_growth_pillars_chart(
        {
            'eps': {1: {'value': 0.1}, 3: {'value': 0.1}, 5: {'value': 0.1}, 10: {'value': 0.1}},
            'revenue': {1: {'value': 0.08}, 3: {'value': 0.08}, 5: {'value': 0.08}, 10: {'value': 0.08}},
            'equity': {1: {'value': 0.06}, 3: {'value': 0.06}, 5: {'value': 0.06}, 10: {'value': 0.06}},
            'fcf': {1: {'value': 0.12}, 3: {'value': 0.12}, 5: {'value': 0.12}, 10: {'value': 0.12}},
        }
    )
    assert len(figure.data) == 4


def test_generate_ai_summary_mentions_scores() -> None:
    result = AnalysisResult(
        ticker='MSFT',
        company_name='Microsoft Corporation',
        current_price=28.0,
        fair_value=76.42,
        business_quality=ScoreSummary(score=97, label='Pass', summary='Strong quality.'),
        valuation=ScoreSummary(score=99, label='Attractive', summary='Attractive price.'),
        overall_verdict='Full Criteria Pass',
        explanation_text='Strong business and attractive valuation.',
        valuation_detail={'g_selected': 0.1},
        benchmark_ticker='SPY',
        benchmark_5y_cagr=0.09,
    )
    summary = generate_ai_summary(result)
    assert 'Microsoft Corporation' in summary
    assert 'pass' in summary.lower()
    assert 'attractive' in summary.lower()


def test_reverse_dcf_placeholder_contains_hook_data() -> None:
    result = AnalysisResult(
        ticker='MSFT',
        company_name='Microsoft Corporation',
        current_price=28.0,
        fair_value=76.42,
        business_quality=ScoreSummary(score=97, label='Pass', summary='Strong quality.'),
        valuation=ScoreSummary(score=99, label='Attractive', summary='Attractive price.'),
        overall_verdict='Full Criteria Pass',
        explanation_text='Strong business and attractive valuation.',
        valuation_detail={'g_selected': 0.1},
    )
    placeholder = reverse_dcf_placeholder(result)
    assert placeholder['status'] == 'placeholder'
    assert placeholder['g_selected'] == 0.1


def test_three_circles_gate_fails_when_inputs_missing() -> None:
    gate = evaluate_three_circles_gate(
        circle_of_competence=False,
        business_model_note='short',
        moat_types_selected=[],
    )
    assert gate['soft_gate_passed'] is False
    assert gate['passed_count'] == 0
    assert len(gate['warnings']) == 3


def test_three_circles_gate_passes_when_all_inputs_exist() -> None:
    gate = evaluate_three_circles_gate(
        circle_of_competence=True,
        business_model_note='The company sells software subscriptions to enterprises.',
        moat_types_selected=['Switching', 'Brand'],
    )
    assert gate['soft_gate_passed'] is True
    assert gate['passed_count'] == 3


def test_hold_sell_guidance_buy_and_hold_for_full_pass() -> None:
    result = AnalysisResult(
        ticker='MSFT',
        company_name='Microsoft Corporation',
        current_price=28.0,
        fair_value=76.42,
        business_quality=ScoreSummary(score=97, label='Pass', summary='Strong quality.'),
        valuation=ScoreSummary(score=99, label='Attractive', summary='Attractive price.'),
        overall_verdict='Full Criteria Pass',
        explanation_text='Strong business and attractive valuation.',
    )
    guidance = build_hold_sell_guidance(result)
    assert guidance['headline'] == 'קנייה והחזקה'
    assert len(guidance['checklist']) == 3


def test_checklist_mode_steps_returns_five_steps() -> None:
    result = AnalysisResult(
        ticker='MSFT',
        company_name='Microsoft Corporation',
        current_price=28.0,
        fair_value=76.42,
        business_quality=ScoreSummary(score=97, label='Pass', summary='Strong quality.'),
        valuation=ScoreSummary(score=99, label='Attractive', summary='Attractive price.'),
        overall_verdict='Full Criteria Pass',
        explanation_text='Strong business and attractive valuation.',
    )
    gate = evaluate_three_circles_gate(
        circle_of_competence=True,
        business_model_note='The company sells software subscriptions to enterprises.',
        moat_types_selected=['Switching'],
    )
    steps = build_checklist_mode_steps(result, gate)
    assert len(steps) == 5
    assert steps[0]['title'] == 'איכות העסק'
    assert steps[-1]['title'] == 'תמחור — Valuation'


def test_compute_statement_completeness_returns_ratio() -> None:
    completeness = compute_statement_completeness(
        [
            {'year': 2024, 'revenue': 100.0, 'eps': 6.0},
            {'year': 2023, 'revenue': 90.0, 'eps': None},
        ]
    )
    assert completeness == 0.75


def test_summarize_result_quality_exposes_flags() -> None:
    result = AnalysisResult(
        ticker='AAPL',
        company_name='Apple Inc.',
        current_price=100.0,
        business_quality=ScoreSummary(score=90, label='Pass', summary='Strong quality.'),
        valuation=ScoreSummary(score=60, label='Fair', summary='Fair price.'),
        overall_verdict='Watch',
        explanation_text='Good business.',
        data_source='fixture',
        source_confidence=0.8,
        degraded_mode=True,
        data_quality_flags=['cache_hit'],
        historical_statements=[{'year': 2024, 'revenue': 100.0, 'eps': 6.0}],
    )

    summary = summarize_result_quality(result)
    assert summary['flag_count'] == 1
    assert summary['degraded_mode'] is True
    assert summary['statement_completeness'] == 1.0


def test_summarize_screener_quality_aggregates_rows() -> None:
    first = AnalysisResult(
        ticker='AAPL',
        company_name='Apple Inc.',
        current_price=100.0,
        business_quality=ScoreSummary(score=90, label='Pass', summary='Strong quality.'),
        valuation=ScoreSummary(score=60, label='Fair', summary='Fair price.'),
        overall_verdict='Watch',
        explanation_text='Good business.',
        data_source='fixture',
        source_confidence=0.8,
        degraded_mode=False,
        data_quality_flags=['cache_hit'],
        historical_statements=[{'year': 2024, 'revenue': 100.0, 'eps': 6.0}],
    )
    second = AnalysisResult(
        ticker='MSFT',
        company_name='Microsoft Corporation',
        current_price=100.0,
        business_quality=ScoreSummary(score=92, label='Pass', summary='Strong quality.'),
        valuation=ScoreSummary(score=65, label='Fair', summary='Fair price.'),
        overall_verdict='Watch',
        explanation_text='Good business.',
        data_source='fixture',
        source_confidence=0.6,
        degraded_mode=True,
        data_quality_flags=['cache_hit', 'contains_ttm'],
        historical_statements=[{'year': 2024, 'revenue': 120.0, 'eps': 8.0}],
    )

    summary = summarize_screener_quality([first, second])
    assert summary['count'] == 2
    assert summary['degraded_count'] == 1
    assert summary['flag_frequency']['cache_hit'] == 2


# ─────────────────────────────────────────────────────────────────────────────
# Sprint 9 — new UI helpers
# ─────────────────────────────────────────────────────────────────────────────

def _make_result(**overrides) -> AnalysisResult:
    """Helper to build AnalysisResult with defaults and overrides."""
    defaults = dict(
        ticker='TEST',
        company_name='Test Corp',
        current_price=100.0,
        fair_value=150.0,
        business_quality=ScoreSummary(score=80, label='Pass', summary='Strong quality.'),
        valuation=ScoreSummary(score=70, label='Attractive', summary='Attractive.'),
        overall_verdict='Full Criteria Pass',
        explanation_text='Good.',
    )
    defaults.update(overrides)
    return AnalysisResult(**defaults)


def test_methodology_mismatch_badge_shown() -> None:
    result = _make_result(methodology_mismatch=True, methodology_mismatch_reasons=['financial_sector'])
    badge = methodology_mismatch_badge(result)
    assert badge is not None
    assert 'financial_sector' in badge


def test_methodology_mismatch_badge_hidden() -> None:
    result = _make_result(methodology_mismatch=False)
    assert methodology_mismatch_badge(result) is None


def test_graham_pe_pb_badges() -> None:
    result = _make_result(pe_ratio=12.0, pb_ratio=1.2, pe_graham_pass=True, pb_graham_pass=True)
    html = graham_pe_pb_badges_html(result)
    assert 'P/E 12.0' in html
    assert 'P/B 1.2' in html
    assert '✓' in html


def test_dividend_info_html_present() -> None:
    result = _make_result(dividend_yield=0.025, payout_ratio=0.35)
    html = dividend_info_html(result)
    assert html is not None
    assert '2.50%' in html
    assert '35.0%' in html


def test_dividend_info_html_none_when_missing() -> None:
    result = _make_result()
    assert dividend_info_html(result) is None


def test_insider_ownership_html_present() -> None:
    result = _make_result(insider_ownership=0.08)
    html = insider_ownership_html(result)
    assert html is not None
    assert '8.0%' in html


def test_insider_ownership_html_none_when_missing() -> None:
    result = _make_result()
    assert insider_ownership_html(result) is None


def test_ncav_opportunity_html_shown() -> None:
    result = _make_result(ncav_opportunity_flag=True, ncav_per_share=12.0, current_price=8.0)
    html = ncav_opportunity_html(result)
    assert html is not None
    assert 'הזדמנות NCAV' in html


def test_ncav_opportunity_html_hidden() -> None:
    result = _make_result(ncav_opportunity_flag=False)
    assert ncav_opportunity_html(result) is None


def test_small_cap_warning_shown() -> None:
    result = _make_result(small_cap_flag=True)
    html = small_cap_warning_html(result)
    assert html is not None
    assert 'שווי שוק קטן' in html


def test_small_cap_warning_hidden() -> None:
    result = _make_result(small_cap_flag=False)
    assert small_cap_warning_html(result) is None


def test_owner_earnings_card() -> None:
    result = _make_result(owner_earnings=5_000_000.0, owner_earnings_per_share=5.0)
    html = owner_earnings_card_html(result)
    assert html is not None
    assert 'רווחי בעלים' in html


def test_first_run_banner() -> None:
    html = first_run_banner_html()
    assert 'ברוך הבא' in html


def test_reverse_dcf_computed_when_data_present() -> None:
    result = _make_result(
        reverse_dcf_implied_growth=0.12,
        valuation_detail={'g_selected': 0.10},
    )
    data = reverse_dcf_placeholder(result)
    assert data['status'] == 'computed'
    assert data['implied_growth_rate'] == 0.12


def test_reverse_dcf_placeholder_when_no_data() -> None:
    result = _make_result(reverse_dcf_implied_growth=None, valuation_detail={'g_selected': 0.10})
    data = reverse_dcf_placeholder(result)
    assert data['status'] == 'placeholder'


def test_metric_card_html_renders_sparkline() -> None:
    html = metric_card_html(
        title='EPS Growth',
        value='14.2%',
        subtitle='CAGR 10Y',
        tone='pass',
        spark_data=[1, 2, 3, 4],
    )
    assert 'polyline' in html
    assert 'EPS Growth' in html


def test_score_ring_html_shows_score() -> None:
    html = score_ring_html(score=78, tone='pass', label='Overall')
    assert '>78<' in html
    assert 'Overall' in html


def test_mini_kpi_html_renders() -> None:
    html = mini_kpi_html(label='ROIC', value='28.3%', tone='pass')
    assert 'ROIC' in html
    assert '28.3%' in html


def test_insight_panel_html_supports_rtl() -> None:
    html = insight_panel_html(title='תמחור', body='טקסט', tone='watch', rtl=True)
    assert 'direction:rtl' in html
    assert 'תמחור' in html


def test_valuation_bar_html_renders_width() -> None:
    html = valuation_bar_html(label='Sticker Price', value=200.0, display_value='$200.00', color='#00D4AA', max_value=400.0)
    assert 'width:50.0%' in html
    assert 'Sticker Price' in html


def test_parameter_card_html_renders() -> None:
    html = parameter_card_html(label='Current EPS', value='$6.50')
    assert 'Current EPS' in html
    assert '$6.50' in html


def test_progress_card_html_renders_percentage() -> None:
    html = progress_card_html(current=5, total=20, label='Scanning')
    assert '25%' in html
    assert 'Scanning' in html


def test_top_nav_html_includes_ticker() -> None:
    html = top_nav_html(active_ticker='AAPL')
    assert 'Best' in html
    assert 'Invest' in html
    assert 'AAPL' in html
