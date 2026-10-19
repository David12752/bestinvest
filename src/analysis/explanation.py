"""E4 — Explanation text generator.

Produces beginner-friendly text that explains:
  - Business quality verdict and why
  - Valuation verdict and why
  - Active flags (sector, methodology, data quality)
  - Data-quality caveats
  - base_year_normalized / eps_normalized caveats
  - methodology_mismatch context (REIT / young company etc.)
"""

from __future__ import annotations

from src.models.analysis import AnalysisResult


def _quality_explanation(result: AnalysisResult) -> str:
    """Describe why business quality got its label."""
    bq = result.business_quality
    parts: list[str] = []
    if bq.label == 'Pass':
        parts.append(
            f'העסק קיבל ציון איכות גבוה ({bq.score:.0f}/100). '
            'צמיחה, רווחיות והון עצמי נראים יציבים.'
        )
    elif bq.label == 'Watch':
        parts.append(
            f'ציון איכות העסק גבולי ({bq.score:.0f}/100). '
            'חלק מהמדדים עברו את הסף אך חלק דורשים מעקב.'
        )
    else:
        parts.append(
            f'ציון איכות העסק נמוך ({bq.score:.0f}/100). '
            'מדדי הצמיחה, הרווחיות או יציבות הרווחים לא עמדו בסף הנדרש.'
        )
    if bq.summary:
        parts.append(bq.summary)
    return ' '.join(parts)


def _valuation_explanation(result: AnalysisResult) -> str:
    """Describe why valuation got its label."""
    val = result.valuation
    parts: list[str] = []
    if not result.quality_gate_passed:
        parts.append(
            'העסק לא עבר את שער האיכות — לא בוצעה הערכת שווי מלאה. '
            'אין טעם לבדוק מחיר לעסק שלא עומד בסף איכות מינימלי.'
        )
        return ' '.join(parts)

    if val.label == 'Attractive':
        parts.append(
            f'התמחור נראה אטרקטיבי ({val.score:.0f}/100). '
            'המחיר הנוכחי נמוך ממחיר ה-Margin of Safety שחישבנו.'
        )
    elif val.label == 'Fair':
        parts.append(
            f'התמחור הוגן ({val.score:.0f}/100). '
            'המחיר לא רחוק מהשווי הפנימי, אבל עדיין לא עומד בסף ה-MOS של 50%.'
        )
    else:
        parts.append(
            f'התמחור יקר ({val.score:.0f}/100). '
            'המחיר הנוכחי גבוה משמעותית מהשווי הפנימי שחישבנו.'
        )
    if val.summary:
        parts.append(val.summary)
    return ' '.join(parts)


def _flag_explanation(result: AnalysisResult) -> str:
    """Describe active flags and edge cases."""
    parts: list[str] = []

    # Methodology mismatch
    if result.methodology_mismatch:
        reasons = ', '.join(result.methodology_mismatch_reasons) if result.methodology_mismatch_reasons else 'סקטור'
        parts.append(
            f'⚠ מתודולוגיית DCF / Value Investing עשויה להיות פחות מדויקת עבור מניה זו ({reasons}). '
            'זה לא אומר שהעסק גרוע — רק שהכלי לא מותאם לחלוטין לפרופיל הזה.'
        )

    # Sector-specific warnings
    detail = result.business_quality_detail or {}
    sector_flags = detail.get('sector_flags', {})
    if sector_flags.get('sector_financial_flag'):
        parts.append('חברה פיננסית — ROIC פחות רלוונטי. ROE ומדדים ייעודיים עדיפים.')
    if sector_flags.get('sector_reit_flag'):
        parts.append('REIT — EPS ו-ROIC פחות מייצגים. בעתיד יש להעדיף FFO/AFFO.')
    if sector_flags.get('sector_utility_flag'):
        parts.append('תשתיות — רווחיות מושפעת מרגולציה ולא רק מכוחות שוק.')
    if sector_flags.get('sector_cyclical_flag'):
        parts.append('סקטור ציקלי — המדדים עשויים להיות מושפעים ממחזוריות התעשייה.')

    # Small cap
    if result.small_cap_flag:
        parts.append('שווי שוק קטן מהרף השמרני — נזילות ואיכות נתונים עלולות להיות חלשות יותר.')

    # NCAV opportunity
    if result.ncav_opportunity_flag:
        parts.append('הזדמנות NCAV — המניה נסחרת מתחת לשווי נכסים שוטפים נטו (net-net גרהאמי).')

    # Base-year / EPS normalization
    val_detail = result.valuation_detail or {}
    if val_detail.get('base_year_normalized'):
        parts.append(
            'שנת הבסיס נורמלה עקב חריגה חד-פעמית. '
            'נעשה שימוש בממוצע שנים סמוכות כדי לא לעוות את חישוב הצמיחה.'
        )
    if val_detail.get('eps_normalized'):
        parts.append(
            'ה-EPS שנבחר כנקודת מוצא הוא ממוצע של 3 שנים (ולא האחרון בלבד) — '
            'כדי לייצר הערכה יציבה יותר.'
        )

    return ' '.join(parts)


def _data_quality_explanation(result: AnalysisResult) -> str:
    """Describe data-quality caveats."""
    parts: list[str] = []

    if result.source_confidence < 0.75:
        parts.append(
            f'אמינות הנתונים ({result.source_confidence:.0%}) נמוכה מהרף המומלץ. '
            'מסקנות יש לפרש בזהירות מוגברת.'
        )

    if result.degraded_mode:
        parts.append('הניתוח בוצע במצב ירוד (fallback או נתונים חלקיים).')

    if result.data_quality_flags:
        _FLAG_LABELS: dict[str, str] = {
            'cache_hit': 'נתונים ממטמון',
            'currency_mismatch': 'פיזול מטבע בין מחיר לדוחות',
            'contains_ttm': 'נתונים TTM חלקיים',
            'missing_fields': 'שדות נתונים חסרים',
            'stale_data': 'נתונים ישנים',
        }
        friendly = [_FLAG_LABELS.get(f, f) for f in sorted(result.data_quality_flags) if f != 'cache_hit']
        if friendly:
            parts.append(f'דגלי איכות נתונים פעילים: {", ".join(friendly)}.')

    if 'currency_mismatch' in (result.data_quality_flags or []):
        parts.append('קיים פער מטבע בין מחיר המניה לדוחות — התוצאות עלולות להיות לא מדויקות.')

    return ' '.join(parts)


def build_explanation_text(result: AnalysisResult) -> str:
    """Build a complete beginner-friendly explanation string.

    Combines quality explanation, valuation explanation, flag context,
    and data-quality caveats into a single coherent paragraph.
    """
    sections: list[str] = []

    quality_text = _quality_explanation(result)
    if quality_text:
        sections.append(quality_text)

    valuation_text = _valuation_explanation(result)
    if valuation_text:
        sections.append(valuation_text)

    flag_text = _flag_explanation(result)
    if flag_text:
        sections.append(flag_text)

    data_text = _data_quality_explanation(result)
    if data_text:
        sections.append(data_text)

    return ' '.join(sections) if sections else 'אין מספיק נתונים להפקת הסבר מלא.'
