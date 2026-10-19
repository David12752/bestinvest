from __future__ import annotations

from src.models.analysis import AnalysisResult
from src.ui.strings import (
    AI_SUMMARY_PLACEHOLDER,
    BUY_AND_HOLD_HEADLINE,
    EDUCATIONAL_DISCLAIMER,
    HOLD_SELL_TITLE,
)
from src.utils.formatters import format_currency, format_percent


PALETTE = {
    'bg': '#0B0E11',
    'surface': '#141921',
    'surface_hover': '#1A2230',
    'card': '#171E28',
    'card_border': '#1E2A3A',
    'accent': '#00D4AA',
    'accent_dim': 'rgba(0,212,170,0.12)',
    'warn': '#F5A623',
    'warn_dim': 'rgba(245,166,35,0.12)',
    'fail': '#EF4444',
    'fail_dim': 'rgba(239,68,68,0.12)',
    'gray': '#6B7A8D',
    'gray_dim': 'rgba(107,122,141,0.15)',
    'text': '#E8ECF1',
    'text_muted': '#8B97A8',
    'text_dim': '#4A5568',
    'gold': '#D4A843',
}

SHADOWS = {
    'soft': '0 18px 60px rgba(0, 0, 0, 0.22)',
    'card': '0 14px 42px rgba(0, 0, 0, 0.22)',
    'glow': '0 0 0 1px rgba(255,255,255,0.02), 0 24px 60px rgba(0, 0, 0, 0.28)',
}


def status_tone(label: str) -> str:
    normalized = (label or '').lower()
    if normalized in {'pass', 'attractive', 'full criteria pass', 'עבר', 'אטרקטיבי'}:
        return 'pass'
    if normalized in {'watch', 'fair', 'partial criteria match', 'watch – wait for a better price', 'watch – good business but expensive', 'מעקב', 'הוגן'}:
        return 'watch'
    if normalized in {'fail', 'overpriced', 'נכשל', 'יקר מדי'} or normalized.startswith('fail'):
        return 'fail'
    return 'na'


def badge_html(label: str) -> str:
    tone = status_tone(label)
    palette = {
        'pass': (PALETTE['accent_dim'], PALETTE['accent']),
        'watch': (PALETTE['warn_dim'], PALETTE['warn']),
        'fail': (PALETTE['fail_dim'], PALETTE['fail']),
        'na': (PALETTE['gray_dim'], PALETTE['gray']),
    }
    background, color = palette[tone]
    return (
        f"<span style='display:inline-flex;align-items:center;gap:8px;padding:7px 12px;border-radius:999px;"
        f"background:{background};color:{color};font-weight:700;font-size:12px;"
        f"border:1px solid {color}22;box-shadow:inset 0 1px 0 rgba(255,255,255,0.05);font-family:DM Mono, monospace;'>"
        f"<span style='width:7px;height:7px;border-radius:999px;background:{color};display:inline-block;box-shadow:0 0 14px {color}88;'></span>{label}</span>"
    )


def _tone_color(tone: str) -> str:
    palette = {
        'pass': PALETTE['accent'],
        'watch': PALETTE['warn'],
        'fail': PALETTE['fail'],
        'na': PALETTE['gray'],
    }
    return palette.get(tone, palette['na'])


def _sparkline_svg(spark_data: list[float] | None, *, tone: str) -> str:
    if not spark_data:
        return ''
    if len(spark_data) == 1:
        spark_data = [spark_data[0], spark_data[0]]

    min_val = min(spark_data)
    max_val = max(spark_data)
    span = max(max_val - min_val, 0.0001)
    points: list[str] = []
    for index, value in enumerate(spark_data):
        x = (index / max(len(spark_data) - 1, 1)) * 120
        normalized = (value - min_val) / span
        y = 28 - (normalized * 22)
        points.append(f'{x:.1f},{y:.1f}')
    color = _tone_color(tone)
    joined = ' '.join(points)
    return (
        "<svg viewBox='0 0 120 30' style='width:100%;height:30px;margin-top:10px;'>"
        f"<polyline points='{joined}' fill='none' stroke='{color}' stroke-width='2' "
        "stroke-linecap='round' stroke-linejoin='round' opacity='0.65'></polyline>"
        "</svg>"
    )


def metric_card_html(
    *,
    title: str,
    value: str,
    subtitle: str = '',
    tone: str = 'na',
    tooltip: str = '',
    spark_data: list[float] | None = None,
    compact: bool = False,
) -> str:
    color = _tone_color(tone)
    badge = badge_html('עבר' if tone == 'pass' else 'מעקב' if tone == 'watch' else 'נכשל' if tone == 'fail' else 'לא זמין')
    padding = '16px 18px' if compact else '20px 22px'
    font_size = '22px' if compact else '28px'
    pad_v, pad_h = (16, 18) if compact else (20, 22)
    title_html = (
        f"<div style='font-size:12px;color:{PALETTE['text_muted']};text-transform:uppercase;letter-spacing:1.2px;font-family:DM Mono, monospace;' title='{tooltip}'>{title}</div>"
        if tooltip
        else f"<div style='font-size:12px;color:{PALETTE['text_muted']};text-transform:uppercase;letter-spacing:1.2px;font-family:DM Mono, monospace;'>{title}</div>"
    )
    return f"""
    <div style='background:linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.01)), {PALETTE['card']};border:1px solid {PALETTE['card_border']};border-radius:18px;padding:{padding};height:100%;position:relative;overflow:hidden;box-shadow:{SHADOWS['card']};backdrop-filter:blur(10px);'>
      <div style='position:absolute;inset:0;background:radial-gradient(circle at top right, {color}18, transparent 36%);pointer-events:none;'></div>
      <div style='height:3px;background:linear-gradient(90deg,{color},{color}88,transparent);opacity:0.9;border-radius:8px;margin:-{pad_v}px -{pad_h}px 16px -{pad_h}px;'></div>
      <div style='display:flex;justify-content:space-between;align-items:flex-start;gap:12px;margin-bottom:12px;'>
        {title_html}
        <div>{badge}</div>
      </div>
      <div style='font-size:{font_size};color:{PALETTE['text']};font-weight:700;margin-bottom:6px;font-family:Space Grotesk, DM Mono, monospace;letter-spacing:-0.03em;direction:ltr;unicode-bidi:embed;'>{value}</div>
      <div style='font-size:12px;color:{PALETTE['text_muted']};line-height:1.45;direction:ltr;unicode-bidi:embed;'>{subtitle}</div>
      {_sparkline_svg(spark_data, tone=tone)}
    </div>
    """


def score_ring_html(*, score: float, tone: str, label: str, subtitle: str = 'מתוך 100') -> str:
    normalized = max(0.0, min(float(score) / 100.0, 1.0))
    circumference = 327
    dash = max(4.0, normalized * circumference) if normalized > 0 else 0.0
    color = _tone_color(tone)
    return f"""
    <div style='text-align:center;padding:12px 0 8px 0;'>
      <svg width='120' height='120' viewBox='0 0 120 120'>
        <circle cx='60' cy='60' r='52' fill='none' stroke='{PALETTE['card_border']}' stroke-width='6'></circle>
        <circle cx='60' cy='60' r='52' fill='none' stroke='{color}' stroke-width='6'
          stroke-dasharray='{dash:.1f} {circumference}' stroke-linecap='round'
          transform='rotate(-90 60 60)'></circle>
        <text x='60' y='55' text-anchor='middle' fill='{PALETTE['text']}' font-size='28' font-weight='800' font-family='DM Mono, monospace'>{int(round(score))}</text>
        <text x='60' y='72' text-anchor='middle' fill='{PALETTE['text_muted']}' font-size='11'>{subtitle}</text>
      </svg>
      <div style='margin-top:8px;color:{color};font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:1px;font-family:DM Mono, monospace;'>{label}</div>
    </div>
    """


def mini_kpi_html(*, label: str, value: str, tone: str) -> str:
    color = _tone_color(tone)
    return f"""
        <div style='background:linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.01)), {PALETTE['card']};border:1px solid {PALETTE['card_border']};border-radius:14px;padding:14px 16px;text-align:center;height:100%;box-shadow:{SHADOWS['card']};'>
      <div style='font-size:10px;color:{PALETTE['text_muted']};text-transform:uppercase;letter-spacing:1px;margin-bottom:6px;font-family:DM Mono, monospace;'>{label}</div>
      <div style='font-size:20px;font-weight:700;color:{color};font-family:DM Mono, monospace;direction:ltr;unicode-bidi:embed;'>{value}</div>
    </div>
    """


def overview_panel_html(
    *,
    bq_score: float,
    bq_tone: str,
    bq_label: str,
    bq_summary: str,
    val_score: float,
    val_tone: str,
    val_label: str,
    val_summary: str,
    price: str,
    price_tone: str,
    price_verdict: str,
    fair_value: str,
    mos_price: str,
    payback: str,
    data_source: str,
    explanation_title: str,
    explanation_body: str,
    label_fair_value: str,
    label_mos: str,
    label_payback: str,
    label_source: str,
    rtl: bool = True,
) -> str:
    """Render the entire overview tab as a single HTML block — no Streamlit column gaps."""
    dir_ = 'rtl' if rtl else 'ltr'

    def ring(score: float, tone: str, label: str) -> str:
        circ = 327
        normalized = max(0.0, min(float(score) / 100.0, 1.0))
        dash = max(4.0, normalized * circ) if normalized > 0 else 0.0
        color = _tone_color(tone)
        return (
            f"<div style='text-align:center;'>"
            f"<svg width='100' height='100' viewBox='0 0 120 120'>"
            f"<circle cx='60' cy='60' r='52' fill='none' stroke='{PALETTE['card_border']}' stroke-width='6'></circle>"
            f"<circle cx='60' cy='60' r='52' fill='none' stroke='{color}' stroke-width='6' "
            f"stroke-dasharray='{dash:.1f} {circ}' stroke-linecap='round' transform='rotate(-90 60 60)'></circle>"
            f"<text x='60' y='55' text-anchor='middle' fill='{PALETTE['text']}' font-size='26' font-weight='800' font-family='DM Mono, monospace'>{int(round(score))}</text>"
            f"<text x='60' y='72' text-anchor='middle' fill='{PALETTE['text_muted']}' font-size='10'>מתוך 100</text>"
            f"</svg>"
            f"<div style='margin-top:4px;color:{color};font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:1px;font-family:DM Mono, monospace;'>{label}</div>"
            f"</div>"
        )

    def mini_kpi(label: str, value: str, tone: str) -> str:
        color = _tone_color(tone)
        return (
            f"<div style='background:{PALETTE['surface']};border:1px solid {PALETTE['card_border']};"
            f"border-radius:10px;padding:8px 10px;text-align:center;'>"
            f"<div style='font-size:9px;color:{PALETTE['text_muted']};text-transform:uppercase;letter-spacing:1px;margin-bottom:3px;font-family:DM Mono,monospace;'>{label}</div>"
            f"<div style='font-size:15px;font-weight:700;color:{color};font-family:DM Mono,monospace;direction:ltr;unicode-bidi:embed;'>{value}</div>"
            f"</div>"
        )

    def summary_pill(tone: str, label: str) -> str:
        color = _tone_color(tone)
        bg = {'pass': PALETTE['accent_dim'], 'watch': PALETTE['warn_dim'], 'fail': PALETTE['fail_dim']}.get(tone, PALETTE['gray_dim'])
        return (
            f"<span style='display:inline-flex;align-items:center;gap:5px;padding:3px 9px;border-radius:999px;"
            f"background:{bg};color:{color};font-weight:700;font-size:11px;border:1px solid {color}22;font-family:DM Mono,monospace;'>"
            f"<span style='width:5px;height:5px;border-radius:999px;background:{color};display:inline-block;'></span>{label}</span>"
        )

    price_color = _tone_color(price_tone)
    exp_bg = {'pass': PALETTE['accent_dim'], 'watch': PALETTE['warn_dim'], 'fail': PALETTE['fail_dim']}.get(price_tone, PALETTE['gray_dim'])

    bq_ring = ring(bq_score, bq_tone, bq_label)
    val_ring = ring(val_score, val_tone, val_label)

    return f"""
<div style='direction:{dir_};font-family:DM Mono,monospace;display:flex;flex-direction:column;gap:10px;'>

  <!-- ROW 1: rings + price + kpis -->
  <div style='display:grid;grid-template-columns:1fr 1fr 1.1fr;gap:10px;align-items:stretch;'>

    <!-- BQ ring card -->
    <div style='background:{PALETTE['card']};border:1px solid {PALETTE['card_border']};border-radius:16px;padding:14px 10px;display:flex;flex-direction:column;align-items:center;justify-content:center;box-shadow:{SHADOWS['card']};'>
      <div style='height:3px;background:linear-gradient(90deg,{_tone_color(bq_tone)},{_tone_color(bq_tone)}88,transparent);border-radius:8px;margin:-14px -10px 12px -10px;'></div>
      {bq_ring}
      <div style='margin-top:8px;font-size:11px;color:{PALETTE['text_muted']};text-align:center;max-width:140px;line-height:1.4;direction:{dir_};'>{bq_summary}</div>
    </div>

    <!-- Val ring card -->
    <div style='background:{PALETTE['card']};border:1px solid {PALETTE['card_border']};border-radius:16px;padding:14px 10px;display:flex;flex-direction:column;align-items:center;justify-content:center;box-shadow:{SHADOWS['card']};'>
      <div style='height:3px;background:linear-gradient(90deg,{_tone_color(val_tone)},{_tone_color(val_tone)}88,transparent);border-radius:8px;margin:-14px -10px 12px -10px;'></div>
      {val_ring}
      <div style='margin-top:8px;font-size:11px;color:{PALETTE['text_muted']};text-align:center;max-width:140px;line-height:1.4;direction:{dir_};'>{val_summary}</div>
    </div>

    <!-- Price + KPIs column -->
    <div style='display:flex;flex-direction:column;gap:8px;'>
      <!-- Price card -->
      <div style='background:{PALETTE['card']};border:1px solid {PALETTE['card_border']};border-radius:16px;padding:12px 16px;box-shadow:{SHADOWS['card']};'>
        <div style='height:3px;background:linear-gradient(90deg,{price_color},{price_color}88,transparent);border-radius:8px;margin:-12px -16px 10px -16px;'></div>
        <div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;'>
          <div style='font-size:10px;color:{PALETTE['text_muted']};text-transform:uppercase;letter-spacing:1.2px;'>מחיר נוכחי</div>
          {summary_pill(price_tone, price_verdict)}
        </div>
        <div style='font-size:26px;font-weight:700;color:{PALETTE['text']};direction:ltr;unicode-bidi:embed;letter-spacing:-0.02em;'>{price}</div>
      </div>
      <!-- 4 mini KPIs in 2x2 grid -->
      <div style='display:grid;grid-template-columns:1fr 1fr;gap:6px;'>
        {mini_kpi(label_fair_value, fair_value, 'watch')}
        {mini_kpi(label_mos, mos_price, 'pass')}
        {mini_kpi(label_payback, payback, 'watch')}
        {mini_kpi(label_source, data_source, 'na')}
      </div>
    </div>
  </div>

  <!-- ROW 2: explanation panel -->
  <div style='background:{exp_bg};border:1px solid {price_color}33;border-radius:14px;padding:12px 18px;direction:{dir_};position:relative;overflow:hidden;'>
    <div style='position:absolute;top:0;bottom:0;{"right" if not rtl else "left"}:0;width:3px;background:linear-gradient(180deg,{price_color},transparent);opacity:0.9;'></div>
    <div style='font-size:13px;font-weight:700;color:{price_color};margin-bottom:4px;'>{explanation_title}</div>
    <div style='font-size:12px;color:{PALETTE['text_muted']};line-height:1.7;display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden;'>{explanation_body}</div>
  </div>

</div>
"""


def insight_panel_html(*, title: str, body: str, tone: str = 'watch', rtl: bool = False) -> str:
    color = _tone_color(tone)
    background = {
        'pass': PALETTE['accent_dim'],
        'watch': PALETTE['warn_dim'],
        'fail': PALETTE['fail_dim'],
        'na': PALETTE['gray_dim'],
    }[tone if tone in {'pass', 'watch', 'fail'} else 'na']
    direction = 'rtl' if rtl else 'ltr'
    return f"""
        <div style='position:relative;padding:20px 22px 20px 24px;background:linear-gradient(180deg, rgba(255,255,255,0.03), rgba(255,255,255,0.015)), {background};border-radius:18px;border:1px solid {color}33;direction:{direction};box-shadow:{SHADOWS['soft']};overflow:hidden;'>
            <div style='position:absolute;top:0;bottom:0;right:{'auto' if rtl else '0'};left:{'0' if rtl else 'auto'};width:4px;background:linear-gradient(180deg,{color},transparent);opacity:0.9;'></div>
            <div style='font-size:14px;font-weight:700;color:{color};margin-bottom:6px;letter-spacing:0.01em;'>{title}</div>
            <div style='font-size:13px;color:{PALETTE['text_muted']};line-height:1.8;'>{body}</div>
    </div>
    """


def valuation_bar_html(*, label: str, value: float | None, display_value: str, color: str, max_value: float) -> str:
    ratio = 0.0 if value is None or max_value <= 0 else max(0.0, min(value / max_value, 1.0))
    width = ratio * 100
    return f"""
    <div style='margin-bottom:20px;'>
      <div style='display:flex;justify-content:space-between;margin-bottom:6px;'>
        <span style='font-size:13px;color:{PALETTE['text_muted']};'>{label}</span>
        <span style='font-size:16px;font-weight:700;color:{color};font-family:DM Mono, monospace;'>{display_value}</span>
      </div>
            <div style='height:12px;background:{PALETTE['surface']};border-radius:999px;overflow:hidden;border:1px solid rgba(255,255,255,0.04);box-shadow:inset 0 1px 4px rgba(0,0,0,0.35);'>
                <div style='width:{width:.1f}%;height:100%;background:linear-gradient(90deg,{color}55,{color});border-radius:999px;box-shadow:0 0 24px {color}55;'></div>
      </div>
    </div>
    """


def parameter_card_html(*, label: str, value: str) -> str:
    return f"""
        <div style='padding:14px 16px;background:linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.01)), {PALETTE['surface']};border-radius:14px;border:1px solid {PALETTE['card_border']};height:100%;box-shadow:{SHADOWS['card']};'>
      <div style='font-size:10px;color:{PALETTE['text_muted']};text-transform:uppercase;letter-spacing:1px;margin-bottom:4px;font-family:DM Mono, monospace;'>{label}</div>
      <div style='font-size:18px;font-weight:600;color:{PALETTE['text']};font-family:DM Mono, monospace;'>{value}</div>
    </div>
    """


def progress_card_html(*, current: int, total: int, label: str) -> str:
    pct = 0 if total <= 0 else round((current / total) * 100)
    width = 0 if total <= 0 else max(0.0, min((current / total) * 100, 100.0))
    return f"""
        <div style='background:linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.01)), {PALETTE['card']};border:1px solid {PALETTE['card_border']};border-radius:18px;padding:16px 22px;box-shadow:{SHADOWS['soft']};'>
      <div style='display:flex;justify-content:space-between;margin-bottom:8px;'>
        <span style='font-size:13px;color:{PALETTE['text']};'>{label}</span>
        <span style='font-size:13px;color:{PALETTE['accent']};font-family:DM Mono, monospace;'>{pct}%</span>
      </div>
            <div style='height:10px;background:{PALETTE['surface']};border-radius:999px;overflow:hidden;border:1px solid rgba(255,255,255,0.04);'>
                <div style='width:{width:.1f}%;height:100%;background:linear-gradient(90deg,{PALETTE['accent']},{PALETTE['gold']});border-radius:999px;box-shadow:0 0 20px rgba(0,212,170,0.28);'></div>
      </div>
    </div>
    """


def top_nav_html(*, active_ticker: str | None) -> str:
    ticker_badge = (
        f"<span style='padding:3px 10px;background:rgba(0,212,170,0.10);border-radius:6px;font-size:12px;color:{PALETTE['accent']};font-family:DM Mono, monospace;'>{active_ticker}</span>"
        if active_ticker else ''
    )
    return f"""
        <div style='display:flex;justify-content:space-between;align-items:center;padding:6px 16px;margin:0 0 2px 0;border-bottom:1px solid rgba(255,255,255,0.06);background:rgba(8,12,18,0.92);'>
            <div style='display:flex;align-items:center;gap:10px;'>
                <span style='font-size:16px;font-weight:800;color:{PALETTE['text']};font-family:Instrument Serif, Georgia, serif;'>Best<span style='color:{PALETTE['accent']};'>Invest</span></span>
                {ticker_badge}
            </div>
            <span style='font-size:10px;color:{PALETTE['text_muted']};font-family:DM Mono, monospace;'>LIVE DATA</span>
        </div>
    """


def generate_ai_summary(result: AnalysisResult, use_ai: bool = False) -> str:
    """Generate a summary for the given analysis result.

    When *use_ai* is True and the AI feature flag is active the function
    delegates to the LLM-powered :func:`get_ai_summary`.  Otherwise it
    returns a template-based summary using local data only.
    """
    if use_ai:
        try:
            from src.ai.ai_summary_service import get_ai_summary, is_ai_summary_available
            if is_ai_summary_available():
                return get_ai_summary(result)
        except Exception:
            pass  # silent fallback

    benchmark_text = (
        f" הקשר מול {result.benchmark_ticker}: CAGR של {format_percent(result.benchmark_5y_cagr)} ל-5 שנים."
        if result.benchmark_5y_cagr is not None
        else ''
    )
    return (
        f"{result.company_name} מדורגת כרגע ברמה של {result.business_quality.label.lower()} באיכות העסק "
        f"ו-{result.valuation.label.lower()} בתמחור. {result.explanation_text} "
        f"המחיר הנוכחי הוא {format_currency(result.current_price, result.currency)} לעומת שווי הוגן של "
        f"{format_currency(result.fair_value, result.currency)}.{benchmark_text}"
        if result.business_quality or result.valuation
        else AI_SUMMARY_PLACEHOLDER
    )


def reverse_dcf_placeholder(result: AnalysisResult) -> dict:
    implied = result.reverse_dcf_implied_growth
    if implied is not None:
        label = (
            'השוק מגלם צמיחה גבוהה' if implied >= 0.15
            else 'מגולמת צמיחה בינונית' if implied >= 0.08
            else 'מגולמת צמיחה נמוכה או שלילית'
        )
        return {
            'status': 'computed',
            'headline': f'צמיחה מגולמת בשוק: {format_percent(implied)}',
            'label': label,
            'implied_growth_rate': implied,
            'current_price': result.current_price,
            'fair_value': result.fair_value,
            'g_selected': result.valuation_detail.get('g_selected') if result.valuation_detail else None,
        }
    return {
        'status': 'placeholder',
        'headline': 'Reverse DCF — נתונים לא מספיקים',
        'message': 'לא ניתן לחשב את קצב הצמיחה המגולם. השתמש בשווי הוגן, MOS וזמן החזר כעוגני השווי המרכזיים.',
        'current_price': result.current_price,
        'fair_value': result.fair_value,
        'g_selected': result.valuation_detail.get('g_selected') if result.valuation_detail else None,
    }


def evaluate_three_circles_gate(
    *,
    circle_of_competence: bool,
    business_model_note: str,
    moat_types_selected: list[str],
    min_note_length: int = 15,
) -> dict:
    note = (business_model_note or '').strip()
    checks = {
        'circle_of_competence': {
            'label': 'משמעות — אתה מבין את העסק',
            'passed': bool(circle_of_competence),
            'message': 'אושר.' if circle_of_competence else 'לא אישרת שהעסק הזה נמצא בתוך מעגל היכולת שלך.',
        },
        'business_model_note': {
            'label': 'הערת מודל עסקי',
            'passed': len(note) >= min_note_length,
            'message': 'נשמר הסבר ברור.' if len(note) >= min_note_length else f'כתוב לפחות {min_note_length} תווים שמסבירים כיצד החברה מרוויחה כסף.',
        },
        'moat_types': {
            'label': 'חפיר שנבחר',
            'passed': len(moat_types_selected) > 0,
            'message': 'סוגי חפיר שנבחרו: ' + ', '.join(moat_types_selected) if moat_types_selected else 'עדיין לא נבחר סוג חפיר.',
        },
    }
    passed_count = sum(1 for item in checks.values() if item['passed'])
    warnings = [item['message'] for item in checks.values() if not item['passed']]
    return {
        'checks': checks,
        'passed_count': passed_count,
        'total_checks': len(checks),
        'soft_gate_passed': passed_count == len(checks),
        'warnings': warnings,
    }


def build_hold_sell_guidance(result: AnalysisResult) -> dict:
    quality_label = result.business_quality.label
    valuation_label = result.valuation.label

    if quality_label == 'Pass' and valuation_label == 'Attractive':
        headline = BUY_AND_HOLD_HEADLINE
        summary = 'העסק עובר את רף האיכות והמחיר עדיין מציע אפסייד תחת הנחות שמרניות.'
    elif quality_label == 'Pass':
        headline = HOLD_SELL_TITLE
        summary = 'איכות העסק נראית טובה, אבל המחיר אולי לא מצדיק קנייה חדשה כרגע.'
    else:
        headline = HOLD_SELL_TITLE
        summary = 'לא נכון להסתמך על תמחור בלבד כאשר איכות העסק חלשה או חלקית.'

    checklist = [
        'בדוק מחדש את איכות העסק אם יציבות הרווחים, עוצמת החפיר או איכות המאזן נחלשות.',
        'שקול לצמצם פוזיציה רק אם התמחור הופך לקיצוני ביחס לאיכות וקיימות חלופות טובות יותר.',
        'בחן מחדש את התזה אם ביצועי ההנהלה או הקצאת ההון משתנים מהותית.',
    ]
    return {'headline': headline, 'summary': summary, 'checklist': checklist}


def build_checklist_mode_steps(result: AnalysisResult, gate: dict) -> list[dict]:
    return [
        {
            'step': 1,
            'title': 'איכות העסק',
            'status': status_tone(result.business_quality.label),
            'message': f"ציון איכות: {result.business_quality.score:.0f}/100 — {result.business_quality.summary}",
            'confirm_key': 'checklist_confirmed_quality',
        },
        {
            'step': 2,
            'title': 'הבנה — Circle of Competence',
            'status': 'pass' if gate.get('checks', {}).get('circle_of_competence', {}).get('passed') else 'watch',
            'message': gate.get('checks', {}).get('circle_of_competence', {}).get('message', ''),
            'confirm_key': 'checklist_confirmed_understanding',
        },
        {
            'step': 3,
            'title': 'חפיר כלכלי — Moat',
            'status': 'pass' if gate.get('checks', {}).get('moat_types', {}).get('passed') else 'watch',
            'message': gate.get('checks', {}).get('moat_types', {}).get('message', ''),
            'confirm_key': 'checklist_confirmed_moat',
        },
        {
            'step': 4,
            'title': 'אותות ניהול — Management',
            'status': 'pass' if (result.insider_ownership or 0) >= 0.05 else 'watch' if (result.insider_ownership or 0) > 0 else 'na',
            'message': (
                f"אחוז החזקות בעלי עניין: {result.insider_ownership:.1%}" if result.insider_ownership is not None
                else 'נתוני ניהול לא זמינים — בדוק ידנית.'
            ),
            'confirm_key': 'checklist_confirmed_management',
        },
        {
            'step': 5,
            'title': 'תמחור — Valuation',
            'status': status_tone(result.valuation.label),
            'message': f"ציון תמחור: {result.valuation.score:.0f}/100 — {result.valuation.summary}",
            'confirm_key': 'checklist_confirmed_valuation',
        },
    ]


def checklist_step_html(
    *,
    step_number: int,
    title: str,
    status: str,
    message: str,
    is_locked: bool = False,
    is_confirmed: bool = False,
) -> str:
    """Render a single checklist step as styled HTML."""
    color = _tone_color(status) if not is_locked else PALETTE['text_dim']
    icon = '✅' if is_confirmed else ('🔒' if is_locked else '➡️')
    opacity = '0.4' if is_locked else '1.0'
    return f"""
        <div style='background:linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.01)), {PALETTE['card']};border:1px solid {PALETTE['card_border']};border-radius:16px;
                 padding:16px 20px;margin-bottom:10px;opacity:{opacity};box-shadow:{SHADOWS['card']};position:relative;overflow:hidden;'>
            <div style='position:absolute;top:0;left:0;right:0;height:2px;background:linear-gradient(90deg,{color},transparent);opacity:0.8;'></div>
      <div style='display:flex;align-items:center;gap:10px;margin-bottom:6px;'>
        <span style='font-size:18px;'>{icon}</span>
        <span style='font-size:12px;color:{PALETTE['text_muted']};font-family:DM Mono, monospace;'>שלב {step_number}</span>
        <span style='font-size:14px;font-weight:600;color:{color};'>{title}</span>
      </div>
      <div style='font-size:13px;color:{PALETTE['text_muted']};line-height:1.6;padding-right:28px;'>{message}</div>
    </div>
    """


def footer_html() -> str:
    return (
        "<div style='padding:4px 16px;color:#6B7A8D;font-size:10px;text-align:center;'>"
        f"{EDUCATIONAL_DISCLAIMER}</div>"
    )


def methodology_mismatch_badge(result: AnalysisResult) -> str | None:
    if not result.methodology_mismatch:
        return None
    reasons = ', '.join(result.methodology_mismatch_reasons) if result.methodology_mismatch_reasons else 'sector'
    return (
        "<div style='background:rgba(245,166,35,0.12);border:1px solid rgba(245,166,35,0.3);"
        "border-radius:10px;padding:10px 14px;margin-bottom:12px;color:#F5A623;font-size:13px;'>"
        f"⚠️ <strong>הערת מתודולוגיה:</strong> ייתכן שהערכת DCF/Rule-1 לא חלה באופן מלא על המניה הזו ({reasons}). יש לפרש את התוצאות בזהירות מוגברת."
        "</div>"
    )


def graham_pe_pb_badges_html(result: AnalysisResult) -> str:
    parts: list[str] = []
    if result.pe_ratio is not None:
        label = f"P/E {result.pe_ratio:.1f}" + (' ✓' if result.pe_graham_pass else '')
        parts.append(f"<span style='margin-right:8px;'>{badge_html(label)}</span>")
    if result.pb_ratio is not None:
        label = f"P/B {result.pb_ratio:.1f}" + (' ✓' if result.pb_graham_pass else '')
        parts.append(f"<span>{badge_html(label)}</span>")
    return ''.join(parts)


def dividend_info_html(result: AnalysisResult) -> str | None:
    if result.dividend_yield is None and result.payout_ratio is None:
        return None
    parts: list[str] = []
    if result.dividend_yield is not None:
        parts.append(f"תשואת דיבידנד: <strong>{result.dividend_yield:.2%}</strong>")
    if result.payout_ratio is not None:
        parts.append(f"יחס חלוקה: <strong>{result.payout_ratio:.1%}</strong>")
    return (
        "<div style='background:#171E28;border:1px solid #1E2A3A;border-radius:10px;"
        "padding:10px 14px;margin-bottom:8px;color:#B9C4D0;font-size:13px;'>"
        + ' &nbsp;|&nbsp; '.join(parts)
        + "</div>"
    )


def insider_ownership_html(result: AnalysisResult) -> str | None:
    if result.insider_ownership is None:
        return None
    pct = result.insider_ownership
    tone = 'pass' if pct >= 0.05 else 'watch' if pct >= 0.01 else 'na'
    color = {'pass': '#00D4AA', 'watch': '#F5A623', 'na': '#6B7A8D'}[tone]
    return f"<span style='color:{color};font-size:13px;' title='שיעור החזקות בעלי עניין'>🏠 החזקות בעלי עניין: <strong>{pct:.1%}</strong></span>"


def ncav_opportunity_html(result: AnalysisResult) -> str | None:
    if not result.ncav_opportunity_flag:
        return None
    return (
        "<div style='background:rgba(0,212,170,0.10);border:1px solid rgba(0,212,170,0.25);"
        "border-radius:10px;padding:10px 14px;margin-bottom:8px;color:#00D4AA;font-size:13px;'>"
        f"🏷️ <strong>הזדמנות NCAV:</strong> המחיר ({format_currency(result.current_price, result.currency)}) נמוך מ-NCAV למניה ({format_currency(result.ncav_per_share, result.currency)}). הזדמנות Net-Net בסגנון בנג'מין גרהאם."
        "</div>"
    )


def small_cap_warning_html(result: AnalysisResult) -> str | None:
    if not result.small_cap_flag:
        return None
    return (
        "<div style='background:rgba(245,166,35,0.08);border:1px solid rgba(245,166,35,0.20);"
        "border-radius:10px;padding:8px 12px;margin-bottom:8px;color:#F5A623;font-size:12px;'>"
        "📏 <strong>שווי שוק קטן:</strong> שווי השוק נמוך מהרף השמרני. יש לנקוט זהירות נוספת לגבי נזילות ואיכות הנתונים."
        "</div>"
    )


def owner_earnings_card_html(result: AnalysisResult) -> str | None:
    if result.owner_earnings is None:
        return None
    subtitle = f"למניה: {format_currency(result.owner_earnings_per_share, result.currency)}" if result.owner_earnings_per_share is not None else ''
    return metric_card_html(
        title='רווחי בעלים',
        value=format_currency(result.owner_earnings, result.currency),
        subtitle=subtitle,
        tone='na',
    )


def reverse_dcf_card_html(result: AnalysisResult) -> str | None:
    data = reverse_dcf_placeholder(result)
    if data['status'] != 'computed':
        return None
    implied = data['implied_growth_rate']
    tone = 'fail' if implied >= 0.15 else 'watch' if implied >= 0.08 else 'pass'
    return metric_card_html(
        title='Reverse DCF',
        value=format_percent(implied),
        subtitle=data['label'],
        tone=tone,
    )


def first_run_banner_html() -> str:
    return (
        "<div style='position:relative;background:linear-gradient(135deg,rgba(0,212,170,0.12),rgba(59,130,246,0.11),rgba(212,168,67,0.06));"
        "border:1px solid rgba(0,212,170,0.18);border-radius:24px;padding:24px 26px;margin-bottom:22px;overflow:hidden;box-shadow:0 24px 64px rgba(0,0,0,0.24);'>"
        "<div style='position:absolute;inset:auto -80px -100px auto;width:240px;height:240px;border-radius:999px;background:radial-gradient(circle, rgba(255,255,255,0.14), transparent 60%);'></div>"
        "<div style='font-size:11px;letter-spacing:2.4px;text-transform:uppercase;color:#9BC5FF;margin-bottom:10px;font-family:DM Mono, monospace;'>Market intelligence • premium prototype</div>"
        "<div style='font-size:24px;font-weight:700;color:#E8ECF1;margin-bottom:10px;font-family:Instrument Serif, Georgia, serif;'>👋 ברוך הבא ל-BestInvest</div>"
        "<div style='color:#B9C4D0;font-size:14px;line-height:1.8;max-width:760px;'>"
        "הזן טיקר בסרגל הצד כדי לנתח איכות עסק ותמחור. המערכת בודקת צמיחה, ROIC, חוב, חפיר, יציבות רווחים ועוד — לפי עקרונות Rule #1 / Value Investing.<br/>"
        "<span style='display:inline-flex;gap:8px;flex-wrap:wrap;margin-top:10px;color:#8B97A8;font-size:12px;'>"
        "<span style='padding:6px 10px;border-radius:999px;background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.08);'>AAPL</span>"
        "<span style='padding:6px 10px;border-radius:999px;background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.08);'>MSFT</span>"
        "<span style='padding:6px 10px;border-radius:999px;background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.08);'>JNJ</span>"
        "<span style='padding:6px 10px;border-radius:999px;background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.08);'>SBUX</span>"
        "</span>"
        "</div></div>"
    )
