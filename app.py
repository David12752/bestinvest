from __future__ import annotations

import argparse
import asyncio
import json
import os
import time
from pathlib import Path
from string import Template
from typing import Any

import pandas as pd
import streamlit as st

from src.analytics.observability import capture_exception, capture_message, configure_observability
from src.analytics.tracker import AnalyticsTracker
from src.config.settings import get_settings
from src.services.analysis_service import analyze_ticker
from src.ui.charts import build_growth_pillars_chart
from src.ui.components import (
    badge_html,
    checklist_step_html,
    dividend_info_html,
    footer_html,
    graham_pe_pb_badges_html,
    insight_panel_html,
    insider_ownership_html,
    metric_card_html,
    mini_kpi_html,
    ncav_opportunity_html,
    owner_earnings_card_html,
    overview_panel_html,
    parameter_card_html,
    progress_card_html,
    reverse_dcf_card_html,
    reverse_dcf_placeholder,
    score_ring_html,
    small_cap_warning_html,
    status_tone,
    top_nav_html,
    valuation_bar_html,
)
from src.ui.quality import summarize_result_quality, summarize_screener_quality
from src.ui.screener import (
    build_screener_dataframe,
    parse_ticker_text,
    parse_tickers_from_dataframe,
    screener_csv_bytes,
)
from src.ui.strings import APP_TITLE, BUSINESS_MODEL_PROMPT, QUICK_PICKS
from src.utils.formatters import format_currency, format_percent
from src.utils.logging_utils import configure_logging, get_logger, timed_operation

LOGGER = get_logger(__name__)
ROOT_DIR = Path(__file__).resolve().parent
ENV_PATH = ROOT_DIR / '.env'

UI_TEXT = {
    'he': {
        'home': 'בית',
        'analysis': 'ניתוח מניה',
        'screener': 'סקרינר',
        'ops': 'נתונים ותפעול',
        'settings': 'הגדרות',
        'overview': 'סקירה',
        'metrics': 'מדדים',
        'valuation': 'שווי',
        'data_quality': 'איכות נתונים',
        'raw_data': 'נתונים גולמיים',
        'settings_general': 'כללי',
        'settings_api': 'API וספקים',
        'settings_appearance': 'שפה וערכת נושא',
        'settings_workflow': 'משמעת ותהליך',
        'nav_title': 'ניווט קבוע',
        'home_hint': 'חלון עבודה אחד עם ניווט קבוע, טאבים עליונים, וחיפוש מהיר.',
        'save_settings': 'שמור הגדרות',
        'saved_ok': 'ההגדרות נשמרו והוחלו.',
        'fmp_help': 'הכנס FMP API Key כדי לקבל כיסוי פיננסי רחב ועשיר יותר. בלי מפתח, המערכת תשתמש ב-yfinance או fallback.',
        'ai_help': 'ל-AI Summary יש להזין OPENAI_API_KEY או ANTHROPIC_API_KEY לפי הספק שתבחר.',
        'language_help': 'עברית מציגה ניווט קבוע בצד ימין. English בצד שמאל.',
        'theme_help': 'ערכת הנושא מוחלת על כל מעטפת העבודה.',
        'active_ticker': 'טיקר פעיל',
        'no_ticker': 'אין טיקר פעיל',
        'current_provider': 'ספק ראשי',
        'provider_status': 'סטטוס ספקים',
        'theme': 'ערכת נושא',
        'language': 'שפה',
        'open_analysis': 'פתח ניתוח',
        'open_screener': 'פתח סקרינר',
        'open_settings': 'פתח הגדרות',
        'home_cards': 'לאן ממשיכים?',
        'home_empty': 'הרץ ניתוח או בחר טיקר מהיר כדי להתחיל.',
        'analysis_empty': 'הרץ ניתוח בודד או פתח טיקר מהסקרינר.',
        'ops_empty': 'מידע תפעולי יוצג לאחר הרצת ניתוח.',
        'primary_provider': 'ספק נתונים ראשי',
        'fallback_provider': 'ספק נתונים חלופי',
        'fmp_key': 'FMP API Key',
        'openai_key': 'OpenAI API Key',
        'anthropic_key': 'Anthropic API Key',
        'ai_provider': 'ספק AI',
        'ai_enabled': 'הפעל AI Summary',
        'search_placeholder': 'הקלד סימול מניה...',
        'run_analysis': '🔍 נתח',
        'workflow_note': 'מצבים אלו נועדו לשלוט על משמעת הניתוח ולא על נתוני המקור.',
        'business_note': 'הערת מודל עסקי',
        'compact_prompt': 'החיפוש מתקצר אוטומטית אחרי שיש תוצאה.',
        'workspace_title': 'מסך עבודה מרכזי',
        'workspace_subtitle': 'חיפוש מהיר, סטטוס מערכת, וזרימת עבודה אחת ברורה.',
        'start_analysis': 'התחל ניתוח',
        'quick_access': 'גישה מהירה',
        'recent_activity': 'ניתוח אחרון',
        'system_overview': 'סקירת מערכת',
        'workflow_focus': 'פוקוס עבודה',
        'market_snapshot': 'רשימת מעקב מהירה',
        'open_last_analysis': 'פתח את הניתוח האחרון',
        'no_recent_analysis': 'עדיין לא בוצע ניתוח במושב העבודה הנוכחי.',
        'search_help': 'חפש מניה ישירות מהמסך הראשי והמשך אוטומטית למסך הניתוח.',
        'analysis_ready': 'הניתוח מוכן',
        'provider_display_fmp': 'Financial Modeling Prep',
        'provider_display_yfinance': 'Yahoo Finance',
        'theme_midnight': 'Midnight',
        'theme_graphite': 'Graphite',
        'theme_ocean': 'Ocean',
        'lang_he': 'עברית',
        'lang_en': 'English',
        'status_live': 'חי',
        'status_last_run': 'ניתוח אחרון',
        'status_shell': 'מעטפת',
        'analysis_workspace_title': 'תחנת ניתוח',
        'analysis_workspace_subtitle': 'כל הנתונים העסקיים, התמחור, ואיכות המקור במסך אחד.',
        'screener_title': 'סקרינר השקעות',
        'screener_subtitle': 'בניית universe, הרצה מרוכזת, ופתיחה מהירה של מועמדים.',
        'ops_title': 'בקרה ותפעול',
        'ops_subtitle': 'איכות נתונים, דגלי אזהרה, ודיבוג תהליך הניתוח.',
        'settings_title': 'הגדרות מערכת',
        'settings_subtitle': 'שליטה על ספקים, מפתחות API, שפה, וערכת נושא.',
        'watchlist_empty': 'בחר טיקר מהיר כדי להתחיל ניתוח.',
        'nav_hint': 'נווט בין המודולים',
        'overview_title': 'סקירה כללית',
        'overview_subtitle': 'ציון איכות, הערכת שווי, ומחיר נוכחי במבט אחד.',
        'metrics_title': 'מדדי Rule #1',
        'metrics_subtitle': 'ROIC, צמיחה, רווחיות, ואיתנות מאזנית.',
        'valuation_title': 'הערכת שווי',
        'valuation_subtitle': 'Sticker Price, Margin of Safety, ומודלים נוספים.',
        'verdict_fair': 'תמחור הוגן — לא זול אך לא מנופח.',
        'verdict_cheap': 'מחיר אטרקטיבי — מתחת ל-Margin of Safety.',
        'verdict_expensive': 'מחיר גבוה — מעל לשווי ההוגן.',
        'confidence_of': 'מתוך 100%',
        # Screener
        'screener_tab_universe': 'יקום מניות',
        'screener_tab_results': 'תוצאות',
        'screener_build_title': 'בניית רשימת מועמדים',
        'screener_build_body': 'הדבק סימולים, העלה CSV, או השתמש ברשימת מעקב מוכנה.',
        'screener_watchlist_title': 'רשימת מעקב מהירה',
        'screener_watchlist_body': 'יקום התחלתי מהיר לבדיקה ולידציה.',
        'screener_run': 'הרץ סקרינר',
        'screener_add': 'הוסף',
        'screener_upload': 'העלה CSV',
        'screener_tickers_label': 'סימולים',
        'screener_empty_results': 'הרץ את הסקרינר כדי לאכלס את הטבלה.',
        'screener_coverage': 'כיסוי',
        'screener_universe_size': 'גודל יקום',
        'screener_qualified': 'עברו סינון',
        'screener_download': 'הורד CSV',
        'screener_open_ticker': 'פתח טיקר',
        'screener_open_selected': 'פתח ניתוח נבחר',
        'screener_no_tickers': 'לא נמצאו סימולים תקינים.',
        'screener_submitted': 'סימולים שהוזנו',
        'screener_completed': 'ניתוחים שהושלמו',
        # Ops
        'ops_tab_status': 'סטטוס',
        'ops_tab_quality': 'איכות',
        'ops_tab_debug': 'דיבוג',
        'ops_source': 'מקור',
        'ops_confidence_label': 'ביטחון',
        'ops_degraded': 'מצב מופחת',
        'ops_fallback_mode': 'מצב חלופי',
        'ops_provider_label': 'ספק',
        'ops_yes': 'כן',
        'ops_no': 'לא',
        'ops_pipeline': 'שרשרת',
        'ops_data_fetch': 'שליפת נתונים',
        'ops_business_quality': 'איכות עסקית',
        'ops_valuation_step': 'הערכת שווי',
        'ops_verdict_step': 'פסק דין',
        'ops_completed': 'הושלם.',
        # Settings workflow
        'checklist_mode': 'מצב צ׳קליסט',
        'graham_strict_mode': 'מצב גרהם מחמיר',
        'circle_of_competence': 'שער מעגל יכולת',
        # Analysis header labels
        'ticker_label': 'טיקר',
        'company_label': 'חברה',
        'quality_label': 'איכות',
        'currency_label': 'מטבע',
        'source_label': 'מקור',
        'price_label': 'מחיר נוכחי',
        # AI provider display
        'ai_provider_openai': 'OpenAI',
        'ai_provider_anthropic': 'Anthropic',
        'verdict_pass_short': 'עבר',
        'verdict_watch_short': 'מעקב',
        'verdict_fail_short': 'נכשל',
        'verdict_unknown_short': 'לא זמין',
        'quality_high': 'איכות גבוהה',
        'quality_medium': 'איכות בינונית',
        'quality_low': 'איכות נמוכה',
        'quality_none': 'אין נתונים',
        'quality_no_issues': 'ללא בעיות',
        'quality_degraded': 'מצב מופחת',
        'quality_flags_suffix': 'דגלים',
        'quality_complete_suffix': 'שלמות',
        # Overview tab
        'investment_summary': 'סיכום השקעה',
        'business_quality_label': 'איכות עסקית',
        'fair_value': 'שווי הוגן',
        'mos_price': 'מחיר בטיחות',
        'payback_label': 'תשואה',
        'data_source_label': 'מקור נתונים',
        # Metrics tab
        'roic_label': 'ROIC',
        'operating_margin': 'שולי תפעול',
        'capital_efficiency': 'יעילות הון',
        'profitability': 'רווחיות',
        'debt_equity': 'חוב/הון',
        'balance_sheet': 'מאזן',
        'no_history': 'לא זמינים נתונים היסטוריים לניתוח זה.',
        # Valuation tab
        'margin_of_safety_label': 'מרחק בטיחות',
        'reverse_dcf_label': 'Reverse DCF',
        'owner_earnings_label': 'רווחי בעלים',
        'not_available_label': 'לא זמין',
        'graham_number_label': 'מספר גרהם',
        'defensive_threshold': 'סף הגנה',
        'benchmark_5y_cagr': 'ביצועים 5Y CAGR',
        # Data quality tab
        'data_quality_headline': 'כותרת',
        'confidence_label': 'ביטחון',
        'flags_label': 'דגלים',
        'data_quality_warnings': 'אזהרות איכות נתונים',
        'no_flags': 'לא זוהו דגלי איכות מרכזיים.',
    },
    'en': {
        'home': 'Home',
        'analysis': 'Analysis',
        'screener': 'Screener',
        'ops': 'Data & Ops',
        'settings': 'Settings',
        'overview': 'Overview',
        'metrics': 'Metrics',
        'valuation': 'Valuation',
        'data_quality': 'Data Quality',
        'raw_data': 'Raw Data',
        'settings_general': 'General',
        'settings_api': 'API & Providers',
        'settings_appearance': 'Language & Theme',
        'settings_workflow': 'Workflow',
        'nav_title': 'Persistent navigation',
        'home_hint': 'One professional workspace with fixed navigation, top tabs, and fast search.',
        'save_settings': 'Save settings',
        'saved_ok': 'Settings were saved and applied.',
        'fmp_help': 'Enter an FMP API Key for richer direct financial coverage. Without it, the app uses yfinance or fallback mode.',
        'ai_help': 'AI Summary requires OPENAI_API_KEY or ANTHROPIC_API_KEY depending on the provider you choose.',
        'language_help': 'Hebrew places persistent navigation on the right. English places it on the left.',
        'theme_help': 'The theme applies to the full application shell.',
        'active_ticker': 'Active ticker',
        'no_ticker': 'No active ticker',
        'current_provider': 'Primary provider',
        'provider_status': 'Provider status',
        'theme': 'Theme',
        'language': 'Language',
        'open_analysis': 'Open analysis',
        'open_screener': 'Open screener',
        'open_settings': 'Open settings',
        'home_cards': 'Where next?',
        'home_empty': 'Run an analysis or choose a quick ticker to begin.',
        'analysis_empty': 'Run a single analysis or open a ticker from the screener.',
        'ops_empty': 'Operational data appears after running an analysis.',
        'primary_provider': 'Primary data provider',
        'fallback_provider': 'Fallback data provider',
        'fmp_key': 'FMP API Key',
        'openai_key': 'OpenAI API Key',
        'anthropic_key': 'Anthropic API Key',
        'ai_provider': 'AI provider',
        'ai_enabled': 'Enable AI Summary',
        'search_placeholder': 'Type a ticker symbol...',
        'run_analysis': '🔍 Analyze',
        'workflow_note': 'These modes control analysis discipline, not source data.',
        'business_note': 'Business model note',
        'compact_prompt': 'Search shrinks automatically after a result exists.',
        'workspace_title': 'Central workspace',
        'workspace_subtitle': 'Fast search, system status, and one clear workflow.',
        'start_analysis': 'Start analysis',
        'quick_access': 'Quick access',
        'recent_activity': 'Last analysis',
        'system_overview': 'System overview',
        'workflow_focus': 'Workflow focus',
        'market_snapshot': 'Quick watchlist',
        'open_last_analysis': 'Open last analysis',
        'no_recent_analysis': 'No analysis has been run in the current session yet.',
        'search_help': 'Search a ticker directly from the home screen and jump into analysis automatically.',
        'analysis_ready': 'Analysis ready',
        'provider_display_fmp': 'Financial Modeling Prep',
        'provider_display_yfinance': 'Yahoo Finance',
        'theme_midnight': 'Midnight',
        'theme_graphite': 'Graphite',
        'theme_ocean': 'Ocean',
        'lang_he': 'Hebrew',
        'lang_en': 'English',
        'status_live': 'Live',
        'status_last_run': 'Last run',
        'status_shell': 'Shell',
        'analysis_workspace_title': 'Analysis station',
        'analysis_workspace_subtitle': 'Business quality, valuation, and source quality in one screen.',
        'screener_title': 'Investment screener',
        'screener_subtitle': 'Build a universe, run batch analysis, and open candidates fast.',
        'ops_title': 'Control & ops',
        'ops_subtitle': 'Data quality, warning flags, and pipeline debugging.',
        'settings_title': 'System settings',
        'settings_subtitle': 'Manage providers, API keys, language, and theme.',
        'watchlist_empty': 'Choose a quick ticker to start analysis.',
        'nav_hint': 'Navigate across modules',
        'overview_title': 'Overview',
        'overview_subtitle': 'Business quality, valuation, and current price at a glance.',
        'metrics_title': 'Rule #1 Metrics',
        'metrics_subtitle': 'ROIC, growth pillars, profitability, and balance sheet strength.',
        'valuation_title': 'Valuation',
        'valuation_subtitle': 'Sticker Price, Margin of Safety, and additional models.',
        'verdict_fair': 'Fair pricing — not cheap but not inflated.',
        'verdict_cheap': 'Attractive price — below Margin of Safety.',
        'verdict_expensive': 'Expensive — above fair value.',
        'confidence_of': 'out of 100%',
        # Screener
        'screener_tab_universe': 'Universe',
        'screener_tab_results': 'Results',
        'screener_build_title': 'Build candidate list',
        'screener_build_body': 'Paste symbols, upload CSV, or reuse your common watchlist.',
        'screener_watchlist_title': 'Quick watchlist',
        'screener_watchlist_body': 'Fast universe starters for demo and validation.',
        'screener_run': 'Run Screener',
        'screener_add': 'Add',
        'screener_upload': 'Upload CSV',
        'screener_tickers_label': 'Tickers',
        'screener_empty_results': 'Run the screener to populate this grid.',
        'screener_coverage': 'Coverage',
        'screener_universe_size': 'Universe Size',
        'screener_qualified': 'Qualified',
        'screener_download': 'Download CSV',
        'screener_open_ticker': 'Open ticker',
        'screener_open_selected': 'Open selected analysis',
        'screener_no_tickers': 'No valid tickers found.',
        'screener_submitted': 'Submitted tickers',
        'screener_completed': 'Completed analyses',
        # Ops
        'ops_tab_status': 'Status',
        'ops_tab_quality': 'Quality',
        'ops_tab_debug': 'Debug',
        'ops_source': 'Source',
        'ops_confidence_label': 'Confidence',
        'ops_degraded': 'Degraded',
        'ops_fallback_mode': 'Fallback mode',
        'ops_provider_label': 'Provider',
        'ops_yes': 'Yes',
        'ops_no': 'No',
        'ops_pipeline': 'Pipeline',
        'ops_data_fetch': 'Data fetch',
        'ops_business_quality': 'Business quality',
        'ops_valuation_step': 'Valuation',
        'ops_verdict_step': 'Verdict',
        'ops_completed': 'completed.',
        # Settings workflow
        'checklist_mode': 'Checklist mode',
        'graham_strict_mode': 'Graham strict mode',
        'circle_of_competence': 'Circle of competence gate',
        # Analysis header labels
        'ticker_label': 'Ticker',
        'company_label': 'Company',
        'quality_label': 'Quality',
        'currency_label': 'Currency',
        'source_label': 'Source',
        'price_label': 'Current Price',
        # AI provider display
        'ai_provider_openai': 'OpenAI',
        'ai_provider_anthropic': 'Anthropic',
        'verdict_pass_short': 'Pass',
        'verdict_watch_short': 'Watch',
        'verdict_fail_short': 'Fail',
        'verdict_unknown_short': 'Unknown',
        'quality_high': 'High Quality',
        'quality_medium': 'Medium Quality',
        'quality_low': 'Low Quality',
        'quality_none': 'No Data',
        'quality_no_issues': 'No issues',
        'quality_degraded': 'degraded mode',
        'quality_flags_suffix': 'flag(s)',
        'quality_complete_suffix': 'complete',
        # Overview tab
        'investment_summary': 'Investment Summary',
        'business_quality_label': 'Business Quality',
        'fair_value': 'Fair Value',
        'mos_price': 'MOS Price',
        'payback_label': 'Payback',
        'data_source_label': 'Data Source',
        # Metrics tab
        'roic_label': 'ROIC',
        'operating_margin': 'Operating Margin',
        'capital_efficiency': 'Capital efficiency',
        'profitability': 'Profitability',
        'debt_equity': 'Debt / Equity',
        'balance_sheet': 'Balance sheet',
        'no_history': 'No historical statements available for this analysis.',
        # Valuation tab
        'margin_of_safety_label': 'Margin of Safety',
        'reverse_dcf_label': 'Reverse DCF',
        'owner_earnings_label': 'Owner Earnings',
        'not_available_label': 'Not available',
        'graham_number_label': 'Graham Number',
        'defensive_threshold': 'Defensive threshold',
        'benchmark_5y_cagr': 'Benchmark 5Y CAGR',
        # Data quality tab
        'data_quality_headline': 'Headline',
        'confidence_label': 'Confidence',
        'flags_label': 'Flags',
        'data_quality_warnings': 'Data quality warnings',
        'no_flags': 'No major data-quality flags were raised.',
    },
}

THEME_PRESETS = {
    'midnight': {'bg': '#071019', 'bg_soft': '#0D1723', 'border': 'rgba(255,255,255,0.08)', 'accent': '#35E0C5', 'accent_2': '#7AA7FF', 'text': '#EAF1F7', 'muted': '#94A4B8'},
    'graphite': {'bg': '#111318', 'bg_soft': '#1A1F29', 'border': 'rgba(255,255,255,0.09)', 'accent': '#6EE7B7', 'accent_2': '#9CA3AF', 'text': '#F3F4F6', 'muted': '#9CA3AF'},
    'ocean': {'bg': '#07111F', 'bg_soft': '#0C2138', 'border': 'rgba(125,211,252,0.14)', 'accent': '#38BDF8', 'accent_2': '#22C55E', 'text': '#E0F2FE', 'muted': '#93C5FD'},
}


def _g(obj: Any, name: str, default: Any = None) -> Any:
    return getattr(obj, name, default)


def _is_streamlit_context() -> bool:
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        return get_script_run_ctx() is not None
    except Exception:  # noqa: BLE001
        return False


def _run_cli() -> None:
    parser = argparse.ArgumentParser(description='BestInvest analysis engine entrypoint')
    parser.add_argument('ticker', nargs='?', default='AAPL', help='Ticker symbol to analyze')
    args = parser.parse_args()
    with timed_operation(LOGGER, f'cli_analysis:{args.ticker.upper()}'):
        result = asyncio.run(analyze_ticker(args.ticker))
    print(json.dumps(result.model_dump(), indent=2, default=str))


def _initialize_runtime() -> None:
    if st.session_state.get('_runtime_initialized', False):
        return
    configure_logging()
    st.session_state['_observability_enabled'] = configure_observability()
    st.session_state['_runtime_initialized'] = True


def _read_env_file() -> dict[str, str]:
    values: dict[str, str] = {}
    if not ENV_PATH.exists():
        return values
    for line in ENV_PATH.read_text(encoding='utf-8').splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith('#') or '=' not in stripped:
            continue
        key, value = stripped.split('=', 1)
        values[key.strip()] = value.strip()
    return values


def _write_env_updates(updates: dict[str, str]) -> None:
    existing_lines = ENV_PATH.read_text(encoding='utf-8').splitlines() if ENV_PATH.exists() else []
    new_lines: list[str] = []
    handled: set[str] = set()
    for line in existing_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith('#') or '=' not in line:
            new_lines.append(line)
            continue
        key, _ = line.split('=', 1)
        key = key.strip()
        if key in updates:
            new_lines.append(f'{key}={updates[key]}')
            handled.add(key)
        else:
            new_lines.append(line)
    for key, value in updates.items():
        if key not in handled:
            new_lines.append(f'{key}={value}')
    ENV_PATH.write_text('\n'.join(new_lines).rstrip() + '\n', encoding='utf-8')
    for key, value in updates.items():
        os.environ[key] = value
    get_settings.cache_clear()


def _ui_text() -> dict[str, str]:
    return UI_TEXT.get(st.session_state.get('ui_language', 'he'), UI_TEXT['he'])


def _display_provider_name(provider: str | None) -> str:
    ui = _ui_text()
    mapping = {
        'fmp': ui['provider_display_fmp'],
        'yfinance': ui['provider_display_yfinance'],
    }
    return mapping.get((provider or '').lower(), provider or '—')


def _display_theme_name(theme: str | None) -> str:
    ui = _ui_text()
    mapping = {
        'midnight': ui['theme_midnight'],
        'graphite': ui['theme_graphite'],
        'ocean': ui['theme_ocean'],
    }
    return mapping.get((theme or '').lower(), theme or '—')


def _display_language_name(language: str | None) -> str:
    ui = _ui_text()
    mapping = {
        'he': ui['lang_he'],
        'en': ui['lang_en'],
    }
    return mapping.get((language or '').lower(), language or '—')


def _display_verdict(label: str | None) -> str:
    ui = _ui_text()
    normalized = (label or '').strip().lower()
    mapping = {
        'pass': ui['verdict_pass_short'],
        'attractive': ui['verdict_pass_short'],
        'full criteria pass': ui['verdict_pass_short'],
        'watch': ui['verdict_watch_short'],
        'fair': ui['verdict_watch_short'],
        'partial criteria match': ui['verdict_watch_short'],
        'watch – wait for a better price': ui['verdict_watch_short'],
        'watch – good business but expensive': ui['verdict_watch_short'],
        'fail': ui['verdict_fail_short'],
        'overpriced': ui['verdict_fail_short'],
        'unknown': ui['verdict_unknown_short'],
    }
    return mapping.get(normalized, label or ui['verdict_unknown_short'])


def _display_quality_headline(headline: str | None) -> str:
    ui = _ui_text()
    mapping = {
        'high quality': ui['quality_high'],
        'medium quality': ui['quality_medium'],
        'low quality': ui['quality_low'],
        'no data': ui['quality_none'],
    }
    return mapping.get((headline or '').strip().lower(), headline or ui['quality_none'])


def _display_quality_summary(summary: str | None) -> str:
    if not summary:
        return _ui_text()['quality_no_issues']

    ui = _ui_text()
    normalized = summary.strip()
    if st.session_state.get('ui_language', 'he') != 'he':
        return normalized

    if normalized == 'No issues':
        return ui['quality_no_issues']

    parts: list[str] = []
    for part in normalized.split(', '):
        if part == 'degraded mode':
            parts.append(ui['quality_degraded'])
            continue
        if part.endswith(' flag(s)'):
            count = part.replace(' flag(s)', '')
            parts.append(f'{ui["quality_flags_suffix"]}: {count}')
            continue
        if part.endswith('% complete'):
            count = part.replace('% complete', '')
            parts.append(f'{count}% {ui["quality_complete_suffix"]}')
            continue
        if part.endswith(' degraded'):
            count = part.replace(' degraded', '')
            parts.append(f'{count} {ui["quality_degraded"]}')
            continue
        parts.append(part)
    return ' • '.join(parts)


def _shell_card_html(*, eyebrow: str, title: str, body: str = '', accent: str = 'var(--bi-accent)') -> str:
    return f"""
    <div class='bi-shell-card'>
      <div class='bi-shell-eyebrow' style='color:{accent};'>{eyebrow}</div>
      <div class='bi-shell-title'>{title}</div>
      <div class='bi-shell-body'>{body}</div>
    </div>
    """


def _section_header(title: str, subtitle: str, meta: list[tuple[str, str]] | None = None) -> None:
    chips = ''.join(
        f"<span class='bi-meta-chip'><span>{label}</span><strong>{value}</strong></span>" for label, value in (meta or [])
    )
    st.markdown(
        f"""
        <div class='bi-section-header'>
          <div>
            <div class='bi-section-title'>{title}</div>
            <div class='bi-section-subtitle'>{subtitle}</div>
          </div>
          <div class='bi-section-meta'>{chips}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _inject_theme() -> None:
    theme = THEME_PRESETS.get(st.session_state.get('ui_theme', 'midnight'), THEME_PRESETS['midnight'])
    is_rtl = st.session_state.get('ui_language', 'he') == 'he'
    css = Template(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600;700&family=Instrument+Serif&display=swap');
        :root { --bi-bg:$bg; --bi-bg-soft:$bg_soft; --bi-border:$border; --bi-accent:$accent; --bi-accent-2:$accent_2; --bi-text:$text; --bi-muted:$muted; }
        [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"], footer, #MainMenu, header[data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="collapsedControl"] { display:none !important; }
        html, body, .stApp { min-height:100vh !important; }
        .stApp { background:linear-gradient(180deg, var(--bi-bg) 0%, var(--bi-bg-soft) 100%); color:var(--bi-text); font-family:'IBM Plex Sans', sans-serif; }
        .block-container { max-width:100% !important; padding:0.4rem 0.8rem 0.45rem !important; }
        .stMainBlockContainer { padding-top:0.1rem !important; }
        .stVerticalBlock { gap:0.3rem !important; }
        .element-container { margin-bottom:0 !important; }
        .stColumn { min-width:0 !important; }
        .stTabs [data-baseweb="tab-list"] { gap:4px; background:rgba(9,15,23,0.75); padding:4px 6px; border:1px solid rgba(255,255,255,0.05); border-radius:12px; }
        .stTabs [data-baseweb="tab"] { background:rgba(255,255,255,0.02); border-radius:8px; border:1px solid transparent; color:#C8D2DE; padding:6px 14px; min-height:32px; font-size:13px; }
        .stTabs [aria-selected="true"] { color:var(--bi-text); background:linear-gradient(180deg, color-mix(in srgb, var(--bi-accent) 16%, transparent), rgba(255,255,255,0.04)); border-color:color-mix(in srgb, var(--bi-accent) 28%, transparent); }
        .stTabs [data-baseweb="tab-panel"] { padding-top:0.25rem !important; overflow-y:auto; max-height:calc(100vh - 170px); }
        .stTabs .stTabs [data-baseweb="tab-panel"] { max-height:calc(100vh - 210px); }
        .stTextInput label, .stTextArea label, .stFileUploader label, .stSelectbox label, .stMultiSelect label { color:var(--bi-muted) !important; font-size:12px !important; }
        .stTextInput input, .stTextArea textarea { background:rgba(11,18,28,0.92) !important; color:var(--bi-text) !important; border:1px solid var(--bi-border) !important; border-radius:10px !important; font-family:'DM Mono', monospace !important; padding:6px 12px !important; min-height:36px !important; height:36px !important; }
        .stSelectbox div[data-baseweb="select"], .stMultiSelect div[data-baseweb="select"] { background:rgba(11,18,28,0.92) !important; border:1px solid var(--bi-border) !important; border-radius:10px !important; min-height:36px; }
        .stButton > button, .stDownloadButton > button, .stForm button { border-radius:10px !important; border:1px solid var(--bi-border) !important; background:linear-gradient(180deg, rgba(20,29,43,0.96), rgba(12,20,31,0.96)) !important; color:var(--bi-text) !important; font-weight:600 !important; min-height:36px !important; font-size:13px !important; }
        .stButton > button[kind="primary"], .stForm button[kind="primary"], .stFormSubmitButton button, [data-testid="stFormSubmitButton"] button, button[kind="primaryFormSubmit"] { background:linear-gradient(135deg, var(--bi-accent), var(--bi-accent-2)) !important; color:#071019 !important; border-color:transparent !important; }
        .bi-shell-header { display:flex; align-items:center; justify-content:center; gap:16px; padding:10px 14px; margin:0 0 8px 0; border:1px solid rgba(255,255,255,0.05); border-radius:16px; background:linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.008)); }
        .bi-brand-title { font-size:24px; font-weight:800; color:#E8ECF1; font-family:Instrument Serif, Georgia, serif; letter-spacing:-0.02em; }
        .bi-meta-chip { display:inline-flex; align-items:center; gap:8px; padding:8px 10px; border-radius:999px; background:rgba(255,255,255,0.02); border:1px solid rgba(255,255,255,0.06); color:var(--bi-muted); font-size:11px; font-family:DM Mono, monospace; }
        .bi-meta-chip strong { color:var(--bi-text); font-weight:600; }
        .bi-section-header { display:flex; align-items:flex-start; justify-content:space-between; gap:14px; padding:2px 0 6px; }
        .bi-section-title { font-size:18px; font-weight:700; color:var(--bi-text); letter-spacing:-0.02em; }
        .bi-section-subtitle { font-size:12px; color:var(--bi-muted); margin-top:1px; }
        .bi-section-meta { display:flex; gap:8px; flex-wrap:wrap; justify-content:flex-end; }
        .bi-shell-card { background:linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.01)); border:1px solid var(--bi-border); border-radius:16px; padding:16px; height:100%; }
        .bi-shell-eyebrow { font-size:10px; text-transform:uppercase; letter-spacing:1.3px; font-family:DM Mono, monospace; margin-bottom:8px; }
        .bi-shell-title { font-size:18px; color:var(--bi-text); font-weight:700; margin-bottom:6px; }
        .bi-shell-body { font-size:13px; color:var(--bi-muted); line-height:1.65; }
        .bi-nav-wrap { position:sticky; top:8px; background:linear-gradient(180deg, rgba(7,16,25,0.82), rgba(7,16,25,0.65)); border:1px solid rgba(255,255,255,0.05); border-radius:16px; padding:12px 10px; }
        .bi-nav-caption { font-size:10px; color:var(--bi-muted); font-family:DM Mono, monospace; margin-bottom:10px; }
        .bi-nav-status { margin-top:10px; padding-top:10px; border-top:1px solid rgba(255,255,255,0.06); }
        .bi-status-line { display:flex; justify-content:space-between; gap:8px; font-size:11px; color:var(--bi-muted); margin:6px 0; }
        .bi-status-line strong { color:var(--bi-text); }
        .bi-action-note { padding:12px 14px; border-radius:14px; border:1px solid rgba(56,189,248,0.12); background:rgba(56,189,248,0.08); color:#93C5FD; font-size:13px; }
        @media (max-width: 1100px) { .bi-section-header, .bi-shell-header { flex-direction:column; align-items:flex-start; } .bi-section-meta { justify-content:flex-start; } }
        [data-testid="stMetric"], [data-testid="stExpander"], [data-testid="stDataFrame"], div[data-testid="stTable"] { border-radius:12px; border:1px solid var(--bi-border); overflow:hidden; }
        [data-testid="stAlert"] { border-radius:10px; border:1px solid rgba(255,255,255,0.06); padding:8px 14px !important; font-size:13px; }
        .bestinvest-nav-legend { font-size:11px; letter-spacing:1.6px; text-transform:uppercase; color:var(--bi-accent); font-family:DM Mono, monospace; margin-bottom:6px; }
        </style>
        """
    ).substitute(**theme)
    st.markdown(css, unsafe_allow_html=True)
    if is_rtl:
        st.markdown("""
        <style>
        .stApp { direction:rtl; text-align:right; }
        .bi-section-header { direction:rtl; }
        .bi-shell-card { direction:rtl; }
        .bi-status-line { direction:rtl; }
        .bi-nav-status { direction:rtl; }
        .bi-action-note { direction:rtl; text-align:right; }
        .bi-section-meta { direction:rtl; }
        .stTextInput input, .stTextArea textarea { direction:ltr; text-align:left; }
        .stSelectbox div[data-baseweb="select"] { direction:ltr; }
        [data-testid="stMetric"] { direction:rtl; text-align:right; }
        [data-testid="stAlert"] { direction:rtl; text-align:right; }
        </style>
        """, unsafe_allow_html=True)


def _init_session_state() -> None:
    env_values = _read_env_file()
    cfg = get_settings()
    st.session_state.setdefault('ticker', 'AAPL')
    st.session_state.setdefault('analysis_result', None)
    st.session_state.setdefault('main_section', 'home')
    st.session_state.setdefault('ui_language', env_values.get('UI_LANGUAGE', 'he'))
    st.session_state.setdefault('ui_theme', env_values.get('UI_THEME', 'midnight'))
    st.session_state.setdefault('checklist_mode', False)
    st.session_state.setdefault('graham_strict_mode', False)
    st.session_state.setdefault('circle_of_competence', False)
    st.session_state.setdefault('business_model_note', '')
    st.session_state.setdefault('screener_text', 'AAPL, MSFT, JNJ, JPM, SBUX, XOM')
    st.session_state.setdefault('screener_text_widget', st.session_state['screener_text'])
    st.session_state.setdefault('screener_text_pending', None)
    st.session_state.setdefault('screener_upload_signature', None)
    st.session_state.setdefault('screener_results', [])
    st.session_state.setdefault('screener_result_map', {})
    st.session_state.setdefault('screener_last_run', [])
    st.session_state.setdefault('fmp_api_key_input', env_values.get('FMP_API_KEY', cfg['data'].fmp_api_key))
    st.session_state.setdefault('openai_api_key_input', env_values.get('OPENAI_API_KEY', ''))
    st.session_state.setdefault('anthropic_api_key_input', env_values.get('ANTHROPIC_API_KEY', ''))
    st.session_state.setdefault('primary_data_provider_ui', cfg['data'].primary_data_provider)
    st.session_state.setdefault('fallback_data_provider_ui', cfg['data'].fallback_data_provider)
    st.session_state.setdefault('ai_summary_enabled_ui', cfg['app'].ai_summary_enabled)
    st.session_state.setdefault('ai_provider_ui', cfg['app'].ai_summary_provider)


def _tracker() -> AnalyticsTracker:
    if '_tracker' not in st.session_state:
        tracker = AnalyticsTracker()
        tracker.initialize()
        st.session_state['_tracker'] = tracker
    return st.session_state['_tracker']


def _set_screener_text(value: str) -> None:
    st.session_state['screener_text'] = value
    st.session_state['screener_text_widget'] = value


def _apply_pending_screener_text() -> None:
    pending = st.session_state.pop('screener_text_pending', None)
    if pending is not None:
        _set_screener_text(pending)


def _series_from_history(history: Any, label: str) -> pd.DataFrame | None:
    if not history:
        return None
    if isinstance(history, pd.DataFrame):
        df = history.copy()
        if label not in df.columns and len(df.columns) >= 1:
            first = df.columns[0]
            df = df.rename(columns={first: label})
        return df[[label]] if label in df.columns else df
    if isinstance(history, dict):
        if all(isinstance(v, (int, float)) for v in history.values()):
            return pd.DataFrame({label: list(history.values())}, index=list(history.keys()))
        if 'dates' in history and 'values' in history:
            return pd.DataFrame({label: history['values']}, index=history['dates'])
    if isinstance(history, list) and history and isinstance(history[0], dict):
        df = pd.DataFrame(history)
        if 'date' in df.columns:
            value_col = next((c for c in df.columns if c != 'date'), None)
            if value_col:
                df = df.set_index('date')[[value_col]].rename(columns={value_col: label})
                return df
    return None


def _historical_table(result: Any) -> pd.DataFrame | None:
    statements = _g(result, 'historical_statements', None)
    if not statements:
        return None
    try:
        if isinstance(statements, dict):
            rows = []
            for period, payload in statements.items():
                row = {'period': period}
                if isinstance(payload, dict):
                    row.update(payload)
                rows.append(row)
            if rows:
                df = pd.DataFrame(rows)
                if 'period' in df.columns:
                    df = df.set_index('period')
                return df
        if isinstance(statements, list):
            return pd.DataFrame(statements)
    except Exception:  # noqa: BLE001
        return None
    return None


def _render_home_header() -> None:
    st.markdown(
        """
        <div class='bi-shell-header'>
          <div class='bi-brand-title'>Best<span style='color:var(--bi-accent);'>Invest</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_search_bar(compact: bool = False, show_quick_picks: bool = True) -> None:
    ui = _ui_text()
    if compact:
        with st.form('ticker-form-compact', clear_on_submit=False):
            cols = st.columns([5, 1])
            with cols[0]:
                ticker = st.text_input(ui['ticker_label'], value=st.session_state.get('ticker', 'AAPL'), placeholder=ui['search_placeholder'], label_visibility='collapsed').strip().upper()
            with cols[1]:
                submitted = st.form_submit_button(ui['run_analysis'], use_container_width=True)
        st.caption(ui['compact_prompt'])
        if submitted and ticker:
            _run_analysis(ticker)
        return

    with st.form('ticker-form', clear_on_submit=False):
        ticker = st.text_input(ui['ticker_label'], value=st.session_state.get('ticker', 'AAPL'), placeholder=ui['search_placeholder']).strip().upper()
        submitted = st.form_submit_button(ui['run_analysis'], use_container_width=True, type='primary')
    if submitted and ticker:
        _run_analysis(ticker)
    if show_quick_picks:
        cols = st.columns(len(QUICK_PICKS))
        for col, tick in zip(cols, QUICK_PICKS):
            if col.button(tick, use_container_width=True):
                _run_analysis(tick)


def _render_home_dashboard() -> None:
    ui = _ui_text()
    result = st.session_state.get('analysis_result')

    _section_header(ui['workspace_title'], ui['workspace_subtitle'])

    hero_col, side_col = st.columns([1.6, 1], gap='medium')
    with hero_col:
        st.markdown(_shell_card_html(eyebrow=ui['start_analysis'], title=ui['start_analysis'], body=ui['search_help']), unsafe_allow_html=True)
        _render_search_bar(compact=False, show_quick_picks=True)

    with side_col:
        if result is not None:
            st.markdown(_shell_card_html(eyebrow=ui['recent_activity'], title=result.ticker, body=_g(result, 'company_name', '')), unsafe_allow_html=True)
            if st.button(ui['open_last_analysis'], key='open-last-analysis', use_container_width=True, type='primary'):
                st.session_state['main_section'] = 'analysis'
                st.rerun()
        else:
            st.markdown(_shell_card_html(eyebrow=ui['recent_activity'], title=ui['no_recent_analysis'], body=ui['home_empty']), unsafe_allow_html=True)

    if result is None:
        return

    cols = st.columns([1.25, 1.25, 1])
    cols[0].markdown(metric_card_html(title=ui['analysis'], value=f"{_g(result.business_quality, 'score', 0):.0f}/100", subtitle=_g(result.business_quality, 'summary', ''), tone=status_tone(_g(result.business_quality, 'label', 'watch'))), unsafe_allow_html=True)
    cols[1].markdown(metric_card_html(title=ui['valuation'], value=f"{_g(result.valuation, 'score', 0):.0f}/100", subtitle=_g(result.valuation, 'summary', ''), tone=status_tone(_g(result.valuation, 'label', 'watch'))), unsafe_allow_html=True)
    cols[2].markdown(metric_card_html(title=ui['price_label'], value=format_currency(_g(result, 'current_price', None), _g(result, 'currency', 'USD')), subtitle=_display_verdict(_g(result, 'overall_verdict', '')), tone=status_tone(_g(result, 'overall_verdict', 'watch'))), unsafe_allow_html=True)

    st.markdown(insight_panel_html(title=_g(result, 'company_name', result.ticker), body=_g(result, 'explanation_text', ''), tone=status_tone(_g(result, 'overall_verdict', 'watch')), rtl=st.session_state.get('ui_language', 'he') == 'he'), unsafe_allow_html=True)


def _render_settings_tab() -> None:
    ui = _ui_text()
    _section_header(ui['settings_title'], ui['settings_subtitle'])
    api_tab, appearance_tab, workflow_tab = st.tabs([
        ui['settings_api'],
        ui['settings_appearance'],
        ui['settings_workflow'],
    ])

    with api_tab:
        providers = ['fmp', 'yfinance']
        ai_providers = ['openai', 'anthropic']
        st.selectbox(ui['primary_provider'], providers, index=providers.index(st.session_state.get('primary_data_provider_ui', 'yfinance')) if st.session_state.get('primary_data_provider_ui', 'yfinance') in providers else 0, key='primary_data_provider_ui', format_func=lambda x: _display_provider_name(x))
        st.selectbox(ui['fallback_provider'], providers, index=providers.index(st.session_state.get('fallback_data_provider_ui', 'yfinance')) if st.session_state.get('fallback_data_provider_ui', 'yfinance') in providers else 0, key='fallback_data_provider_ui', format_func=lambda x: _display_provider_name(x))
        st.text_input(ui['fmp_key'], key='fmp_api_key_input', type='password')
        st.caption(ui['fmp_help'])
        st.selectbox(ui['ai_provider'], ai_providers, index=ai_providers.index(st.session_state.get('ai_provider_ui', 'openai')) if st.session_state.get('ai_provider_ui', 'openai') in ai_providers else 0, key='ai_provider_ui', format_func=lambda x: ui.get(f'ai_provider_{x}', x))
        st.checkbox(ui['ai_enabled'], key='ai_summary_enabled_ui')
        st.text_input(ui['openai_key'], key='openai_api_key_input', type='password')
        st.text_input(ui['anthropic_key'], key='anthropic_api_key_input', type='password')
        st.caption(ui['ai_help'])

    with appearance_tab:
        languages = ['he', 'en']
        themes = list(THEME_PRESETS.keys())
        st.selectbox(ui['language'], languages, index=languages.index(st.session_state.get('ui_language', 'he')), key='ui_language', format_func=lambda x: _display_language_name(x))
        st.selectbox(ui['theme'], themes, index=themes.index(st.session_state.get('ui_theme', 'midnight')), key='ui_theme', format_func=lambda x: _display_theme_name(x))
        st.caption(ui['language_help'])
        st.caption(ui['theme_help'])

    with workflow_tab:
        st.checkbox(ui['checklist_mode'], key='checklist_mode')
        st.checkbox(ui['graham_strict_mode'], key='graham_strict_mode')
        st.checkbox(ui['circle_of_competence'], key='circle_of_competence')
        st.text_area(ui['business_note'], key='business_model_note', placeholder=BUSINESS_MODEL_PROMPT, height=90)
        st.caption(ui['workflow_note'])

    if st.button(ui['save_settings'], use_container_width=True, type='primary'):
        _write_env_updates({
            'FMP_API_KEY': st.session_state.get('fmp_api_key_input', ''),
            'OPENAI_API_KEY': st.session_state.get('openai_api_key_input', ''),
            'ANTHROPIC_API_KEY': st.session_state.get('anthropic_api_key_input', ''),
            'PRIMARY_DATA_PROVIDER': st.session_state.get('primary_data_provider_ui', 'yfinance'),
            'FALLBACK_DATA_PROVIDER': st.session_state.get('fallback_data_provider_ui', 'yfinance'),
            'AI_SUMMARY_PROVIDER': st.session_state.get('ai_provider_ui', 'openai'),
            'AI_SUMMARY_ENABLED': 'true' if st.session_state.get('ai_summary_enabled_ui', False) else 'false',
            'UI_LANGUAGE': st.session_state.get('ui_language', 'he'),
            'UI_THEME': st.session_state.get('ui_theme', 'midnight'),
        })
        st.success(ui['saved_ok'])
        st.rerun()


def _run_analysis(ticker: str) -> None:
    normalized = ticker.strip().upper()
    if not normalized:
        return
    st.session_state['ticker'] = normalized
    tracker = _tracker()
    tracker.track_event('analysis_requested', ticker=normalized)
    start = time.perf_counter()
    try:
        with st.spinner(f'Analyzing {normalized}...'):
            result = asyncio.run(analyze_ticker(normalized))
        st.session_state['analysis_result'] = result
        st.session_state['main_section'] = 'analysis'
        tracker.track_event(
            'analysis_completed',
            ticker=normalized,
            details={'duration_ms': int((time.perf_counter() - start) * 1000)},
        )
    except Exception as exc:  # noqa: BLE001
        capture_exception(exc, ticker=normalized, stage='analysis')
        LOGGER.exception('Analysis failed for %s', normalized)
        st.error(f'Analysis failed for {normalized}: {exc}')


def _run_screener(tickers: list[str]) -> None:
    tracker = _tracker()
    results: list[Any] = []
    result_map: dict[str, Any] = {}
    progress = st.progress(0)
    for idx, ticker in enumerate(tickers, start=1):
        try:
            result = asyncio.run(analyze_ticker(ticker))
            results.append(result)
            result_map[ticker] = result
        except Exception as exc:  # noqa: BLE001
            capture_exception(exc, ticker=ticker, stage='screener')
            LOGGER.warning('Screener failed for %s: %s', ticker, exc)
        progress.progress(idx / max(len(tickers), 1))
    st.session_state['screener_results'] = results
    st.session_state['screener_result_map'] = result_map
    st.session_state['screener_last_run'] = tickers
    tracker.track_event(
        'screener_completed',
        details={'tickers': len(tickers), 'successes': len(results)},
    )


def _render_analysis_header(result: Any) -> None:
    ui = _ui_text()
    summary = summarize_result_quality(result)
    _section_header(
        ui['analysis_workspace_title'],
        ui['analysis_workspace_subtitle'],
        meta=[
            (ui['ticker_label'], result.ticker),
            (ui['quality_label'], _display_quality_headline(summary['headline'])),
            (ui['source_label'], _display_provider_name(_g(result, 'data_source', 'yfinance'))),
        ],
    )
    # Compact info strip — replaces the 3 large metric cards to save vertical space
    company = ' '.join(_g(result, 'company_name', result.ticker).split())
    sector = _g(result, 'sector', '') or 'N/A'
    currency = _g(result, 'currency', 'USD')
    q_headline = _display_quality_headline(summary['headline'])
    q_tone_color = {'pass': '#00D4AA', 'watch': '#F5A623', 'fail': '#EF4444'}.get(summary['tone'], '#6B7A8D')
    st.markdown(
        f"<div style='display:flex;align-items:center;gap:10px;padding:8px 14px;background:#141921;"
        f"border:1px solid #1E2A3A;border-radius:12px;margin-bottom:4px;flex-wrap:wrap;direction:rtl;'>"
        f"<span style='font-size:14px;font-weight:700;color:#E8ECF1;direction:ltr;unicode-bidi:embed;'>{company}</span>"
        f"<span style='color:#1E2A3A;'>|</span>"
        f"<span style='font-size:12px;color:#8B97A8;'>{sector}</span>"
        f"<span style='color:#1E2A3A;'>|</span>"
        f"<span style='font-size:12px;color:#8B97A8;direction:ltr;unicode-bidi:embed;'>{currency}</span>"
        f"<span style='color:#1E2A3A;'>|</span>"
        f"<span style='font-size:12px;font-weight:600;color:{q_tone_color};'>{q_headline}</span>"
        f"</div>",
        unsafe_allow_html=True,
    )


def _render_overview_tab(result: Any) -> None:
    ui = _ui_text()
    _pb = _g(result, 'payback_time_years', None)
    rtl = st.session_state.get('ui_language', 'he') == 'he'
    st.markdown(
        overview_panel_html(
            bq_score=_g(result.business_quality, 'score', 0),
            bq_tone=status_tone(_g(result.business_quality, 'label', 'watch')),
            bq_label=ui['business_quality_label'],
            bq_summary=_g(result.business_quality, 'summary', ''),
            val_score=_g(result.valuation, 'score', 0),
            val_tone=status_tone(_g(result.valuation, 'label', 'watch')),
            val_label=ui['valuation'],
            val_summary=_g(result.valuation, 'summary', ''),
            price=format_currency(_g(result, 'current_price', None), _g(result, 'currency', 'USD')),
            price_tone=status_tone(_g(result, 'overall_verdict', 'watch')),
            price_verdict=_display_verdict(_g(result, 'overall_verdict', '')),
            fair_value=format_currency(_g(result, 'fair_value', None), _g(result, 'currency', 'USD')),
            mos_price=format_currency(_g(result, 'margin_of_safety_price', None), _g(result, 'currency', 'USD')),
            payback=f'{_pb}y' if _pb is not None else '—',
            data_source=_display_provider_name(_g(result, 'data_source', 'yfinance')),
            explanation_title=ui['investment_summary'],
            explanation_body=_g(result, 'explanation_text', ''),
            label_fair_value=ui['fair_value'],
            label_mos=ui['mos_price'],
            label_payback=ui['payback_label'],
            label_source=ui['data_source_label'],
            rtl=rtl,
        ),
        unsafe_allow_html=True,
    )


def _render_metrics_tab(result: Any) -> None:
    ui = _ui_text()
    st.markdown(f"<div class='bi-section-title' style='font-size:18px;'>{ui['metrics_title']}</div><div class='bi-section-subtitle'>{ui['metrics_subtitle']}</div>", unsafe_allow_html=True)
    business_detail = _g(result, 'business_quality_detail', None)
    growth_pillars = _g(business_detail, 'growth_pillars', None)
    cols = st.columns(3)
    cols[0].markdown(metric_card_html(title=ui['roic_label'], value=format_percent(_g(business_detail, 'roic', None)), subtitle=ui['capital_efficiency'], tone='pass' if (_g(business_detail, 'roic', 0) or 0) >= 0.12 else 'watch'), unsafe_allow_html=True)
    cols[1].markdown(metric_card_html(title=ui['operating_margin'], value=format_percent(_g(business_detail, 'operating_margin', None)), subtitle=ui['profitability'], tone='pass' if (_g(business_detail, 'operating_margin', 0) or 0) >= 0.15 else 'watch'), unsafe_allow_html=True)
    cols[2].markdown(metric_card_html(title=ui['debt_equity'], value=f"{(_g(business_detail, 'debt_to_equity', None) if _g(business_detail, 'debt_to_equity', None) is not None else '—')}", subtitle=ui['balance_sheet'], tone='watch'), unsafe_allow_html=True)

    if growth_pillars:
        try:
            st.plotly_chart(build_growth_pillars_chart(growth_pillars), use_container_width=True)
        except Exception:  # noqa: BLE001
            st.dataframe(pd.DataFrame(list(growth_pillars.items()), columns=['Metric', 'Value']), use_container_width=True)

    hist_df = _historical_table(result)
    if hist_df is not None and not hist_df.empty:
        st.dataframe(hist_df, use_container_width=True, height=320)
    else:
        st.info(ui['no_history'])


def _render_valuation_tab(result: Any) -> None:
    ui = _ui_text()
    st.markdown(f"<div class='bi-section-title' style='font-size:18px;'>{ui['valuation_title']}</div><div class='bi-section-subtitle'>{ui['valuation_subtitle']}</div>", unsafe_allow_html=True)
    valuation = _g(result, 'valuation', None)
    detail = _g(result, 'valuation_detail', None)
    max_value = max(v for v in [_g(result, 'current_price', 0) or 0, _g(result, 'fair_value', 0) or 0, _g(result, 'margin_of_safety_price', 0) or 0] if v is not None) if any(v is not None for v in [_g(result, 'current_price', None), _g(result, 'fair_value', None), _g(result, 'margin_of_safety_price', None)]) else 1
    st.markdown(valuation_bar_html(label=ui['price_label'], value=_g(result, 'current_price', None), display_value=format_currency(_g(result, 'current_price', None), _g(result, 'currency', 'USD')), color='#38BDF8', max_value=max_value), unsafe_allow_html=True)
    st.markdown(valuation_bar_html(label=ui['fair_value'], value=_g(result, 'fair_value', None), display_value=format_currency(_g(result, 'fair_value', None), _g(result, 'currency', 'USD')), color='#35E0C5', max_value=max_value), unsafe_allow_html=True)
    st.markdown(valuation_bar_html(label=ui['margin_of_safety_label'], value=_g(result, 'margin_of_safety_price', None), display_value=format_currency(_g(result, 'margin_of_safety_price', None), _g(result, 'currency', 'USD')), color='#F5A623', max_value=max_value), unsafe_allow_html=True)

    _vt = status_tone(_g(result, 'overall_verdict', 'watch'))
    _vtext = ui['verdict_cheap'] if _vt == 'pass' else ui['verdict_expensive'] if _vt == 'fail' else ui['verdict_fair']
    st.markdown(f"<div class='bi-action-note'>{_vtext}</div>", unsafe_allow_html=True)

    cols = st.columns(2)
    if detail:
        reverse_dcf_card = reverse_dcf_card_html(result)
        owner_earnings_card = owner_earnings_card_html(result)
        if reverse_dcf_card:
            cols[0].markdown(reverse_dcf_card, unsafe_allow_html=True)
        else:
            cols[0].markdown(metric_card_html(title=ui['reverse_dcf_label'], value='N/A', subtitle=ui['not_available_label'], tone='watch'), unsafe_allow_html=True)
        if owner_earnings_card:
            cols[1].markdown(owner_earnings_card, unsafe_allow_html=True)
        else:
            cols[1].markdown(metric_card_html(title=ui['owner_earnings_label'], value='N/A', subtitle=ui['not_available_label'], tone='watch'), unsafe_allow_html=True)
    else:
        cols[0].markdown(metric_card_html(title=ui['reverse_dcf_label'], value='N/A', subtitle=ui['not_available_label'], tone='watch'), unsafe_allow_html=True)
        cols[1].markdown(metric_card_html(title=ui['owner_earnings_label'], value='N/A', subtitle=ui['not_available_label'], tone='watch'), unsafe_allow_html=True)

    secondary = st.columns(3)
    secondary[0].markdown(metric_card_html(title=ui['graham_number_label'], value=format_currency(_g(result, 'graham_number', None), _g(result, 'currency', 'USD')), subtitle=ui['defensive_threshold'], tone='watch'), unsafe_allow_html=True)
    secondary[1].markdown(metric_card_html(title=ui['benchmark_5y_cagr'], value=format_percent(_g(result, 'benchmark_5y_cagr', None)), subtitle=_g(result, 'benchmark_ticker', 'benchmark'), tone='watch'), unsafe_allow_html=True)
    secondary[2].markdown(graham_pe_pb_badges_html(result), unsafe_allow_html=True)

    ncav_html = ncav_opportunity_html(result)
    if ncav_html:
        st.markdown(ncav_html, unsafe_allow_html=True)


def _render_data_quality_tab(result: Any) -> None:
    ui = _ui_text()
    quality_summary = summarize_result_quality(result)
    cols = st.columns(3)
    cols[0].markdown(metric_card_html(title=ui['data_quality_headline'], value=_display_quality_headline(quality_summary['headline']), subtitle=_display_quality_summary(quality_summary['summary']), tone=quality_summary['tone']), unsafe_allow_html=True)
    cols[1].markdown(metric_card_html(title=ui['confidence_label'], value=f"{(_g(result, 'source_confidence', 0) or 0) * 100:.0f}%", subtitle=_display_provider_name(_g(result, 'data_source', 'yfinance')), tone='watch'), unsafe_allow_html=True)
    cols[2].markdown(metric_card_html(title=ui['flags_label'], value=str(len(_g(result, 'data_quality_flags', []) or [])), subtitle=ui['data_quality_warnings'], tone='watch' if _g(result, 'data_quality_flags', []) else 'pass'), unsafe_allow_html=True)

    flags = _g(result, 'data_quality_flags', []) or []
    if flags:
        for flag in flags:
            st.warning(flag)
    else:
        st.success(ui['no_flags'])

    st.json({
        'degraded_mode': _g(result, 'degraded_mode', False),
        'analysis_version': _g(result, 'analysis_version', 'n/a'),
        'passed_rules_count': _g(result, 'passed_rules_count', None),
        'data_source': _g(result, 'data_source', 'n/a'),
    })


def _render_raw_data_tab(result: Any) -> None:
    model_dump = result.model_dump() if hasattr(result, 'model_dump') else {}
    st.json(model_dump, expanded=False)


def _render_analysis_workspace() -> None:
    result = st.session_state.get('analysis_result')
    if result is None:
        _section_header(_ui_text()['analysis_workspace_title'], _ui_text()['analysis_workspace_subtitle'])
        st.info(_ui_text()['analysis_empty'])
        _render_search_bar(compact=False)
        return
    _render_search_bar(compact=True)
    _render_analysis_header(result)
    overview_tab, metrics_tab, valuation_tab, quality_tab, raw_tab = st.tabs([
        _ui_text()['overview'],
        _ui_text()['metrics'],
        _ui_text()['valuation'],
        _ui_text()['data_quality'],
        _ui_text()['raw_data'],
    ])
    with overview_tab:
        _render_overview_tab(result)
    with metrics_tab:
        _render_metrics_tab(result)
    with valuation_tab:
        _render_valuation_tab(result)
    with quality_tab:
        _render_data_quality_tab(result)
    with raw_tab:
        _render_raw_data_tab(result)


def _render_screener_workspace() -> None:
    ui = _ui_text()
    _apply_pending_screener_text()
    _section_header(ui['screener_title'], ui['screener_subtitle'])
    input_tab, results_tab = st.tabs([ui['screener_tab_universe'], ui['screener_tab_results']])
    with input_tab:
        left, right = st.columns([1.6, 1], gap='medium')
        with left:
            st.markdown(_shell_card_html(eyebrow=ui['screener_tab_universe'], title=ui['screener_build_title'], body=ui['screener_build_body']), unsafe_allow_html=True)
            uploaded = st.file_uploader(ui['screener_upload'], type=['csv'], key='screener_csv_upload')
            if uploaded is not None:
                signature = f'{uploaded.name}:{getattr(uploaded, "size", 0)}'
                if signature != st.session_state.get('screener_upload_signature'):
                    df = pd.read_csv(uploaded)
                    tickers = parse_tickers_from_dataframe(df)
                    _set_screener_text(', '.join(tickers))
                    st.session_state['screener_upload_signature'] = signature
            screener_text = st.text_area(ui['screener_tickers_label'], key='screener_text_widget', height=140)
            st.session_state['screener_text'] = screener_text
            if st.button(ui['screener_run'], use_container_width=True, type='primary'):
                tickers = parse_ticker_text(st.session_state.get('screener_text_widget', ''))
                if tickers:
                    _run_screener(tickers)
                else:
                    st.warning(ui['screener_no_tickers'])
        with right:
            st.markdown(_shell_card_html(eyebrow=ui['screener_watchlist_title'], title=', '.join(QUICK_PICKS[:4]), body=ui['screener_watchlist_body']), unsafe_allow_html=True)
            quick_cols = st.columns(2)
            for idx, tick in enumerate(QUICK_PICKS[:4]):
                if quick_cols[idx % 2].button(f"{ui['screener_add']} {tick}", key=f'screener-add-{tick}', use_container_width=True):
                    current = parse_ticker_text(st.session_state.get('screener_text_widget', st.session_state.get('screener_text', '')))
                    if tick not in current:
                        current.append(tick)
                        st.session_state['screener_text_pending'] = ', '.join(current)
                        st.rerun()
    with results_tab:
        results = st.session_state.get('screener_results', [])
        if not results:
            st.info(ui['screener_empty_results'])
            return
        quality = summarize_screener_quality(results)
        summary_cols = st.columns(3)
        summary_cols[0].markdown(metric_card_html(title=ui['screener_coverage'], value=_display_quality_headline(quality['headline']), subtitle=_display_quality_summary(quality['summary']), tone=quality['tone'], compact=True), unsafe_allow_html=True)
        summary_cols[1].markdown(metric_card_html(title=ui['screener_universe_size'], value=str(len(st.session_state.get('screener_last_run', []))), subtitle=ui['screener_submitted'], tone='na', compact=True), unsafe_allow_html=True)
        summary_cols[2].markdown(metric_card_html(title=ui['screener_qualified'], value=str(len(results)), subtitle=ui['screener_completed'], tone='pass', compact=True), unsafe_allow_html=True)
        df = build_screener_dataframe(results)
        st.dataframe(df, use_container_width=True, height=360)
        action_left, action_right = st.columns([1, 1])
        action_left.download_button(ui['screener_download'], data=screener_csv_bytes(df), file_name='bestinvest-screener.csv', mime='text/csv', use_container_width=True)
        selected = action_right.selectbox(ui['screener_open_ticker'], options=[''] + list(df['Ticker']) if 'Ticker' in df.columns else [''])
        if selected and st.button(ui['screener_open_selected'], use_container_width=True, type='primary'):
            result_map = st.session_state.get('screener_result_map', {})
            if selected in result_map:
                st.session_state['analysis_result'] = result_map[selected]
                st.session_state['ticker'] = selected
                st.session_state['main_section'] = 'analysis'
                st.rerun()


def _render_ops_workspace() -> None:
    result = st.session_state.get('analysis_result')
    if result is None:
        _section_header(_ui_text()['ops_title'], _ui_text()['ops_subtitle'])
        st.info(_ui_text()['ops_empty'])
        return
    _section_header(_ui_text()['ops_title'], _ui_text()['ops_subtitle'])
    ui = _ui_text()
    ops_tab, quality_tab, debug_tab = st.tabs([ui['ops_tab_status'], ui['ops_tab_quality'], ui['ops_tab_debug']])
    with ops_tab:
        cols = st.columns(3)
        cols[0].markdown(metric_card_html(title=ui['ops_source'], value=_display_provider_name(_g(result, 'data_source', 'yfinance')), subtitle=ui['ops_provider_label'], tone='pass'), unsafe_allow_html=True)
        cols[1].markdown(metric_card_html(title=ui['ops_confidence_label'], value=f"{(_g(result, 'source_confidence', 0) or 0) * 100:.0f}%", subtitle=ui['confidence_of'], tone='watch'), unsafe_allow_html=True)
        cols[2].markdown(metric_card_html(title=ui['ops_degraded'], value=ui['ops_yes'] if _g(result, 'degraded_mode', False) else ui['ops_no'], subtitle=ui['ops_fallback_mode'], tone='watch' if _g(result, 'degraded_mode', False) else 'pass'), unsafe_allow_html=True)
        if _g(result, 'data_quality_flags', []):
            for flag in _g(result, 'data_quality_flags', []):
                st.warning(flag)
    with quality_tab:
        dividend_html = dividend_info_html(result)
        if dividend_html:
            st.markdown(dividend_html, unsafe_allow_html=True)
        insider_html = insider_ownership_html(result)
        if insider_html:
            st.markdown(insider_html, unsafe_allow_html=True)
        small_cap_html = small_cap_warning_html(result)
        if small_cap_html:
            st.markdown(small_cap_html, unsafe_allow_html=True)
    with debug_tab:
        st.markdown(progress_card_html(current=4, total=4, label=ui['ops_pipeline']), unsafe_allow_html=True)
        for idx, title in enumerate([ui['ops_data_fetch'], ui['ops_business_quality'], ui['ops_valuation_step'], ui['ops_verdict_step']], start=1):
            st.markdown(checklist_step_html(step_number=idx, title=title, status='pass', message=f"{title} {ui['ops_completed']}", is_locked=False, is_confirmed=True), unsafe_allow_html=True)
        st.json(result.model_dump() if hasattr(result, 'model_dump') else {})


def _render_nav_rail() -> None:
    ui = _ui_text()
    settings = get_settings()
    st.markdown(
        f"""
        <div class='bi-shell-card' style='padding:12px 10px;margin-bottom:8px;'>
          <div class='bestinvest-nav-legend'>{ui['nav_hint']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    nav_items = [
        ('home', ui['home']),
        ('analysis', ui['analysis']),
        ('screener', ui['screener']),
        ('ops', ui['ops']),
        ('settings', ui['settings']),
    ]
    for key, label in nav_items:
        button_type = 'primary' if st.session_state.get('main_section') == key else 'secondary'
        if st.button(label, key=f'nav-{key}', use_container_width=True, type=button_type):
            st.session_state['main_section'] = key
            st.rerun()
    result = st.session_state.get('analysis_result')
    st.markdown(
        f"""
                <div class='bi-shell-card bi-nav-status' style='padding:12px 10px;'>
          <div class='bi-status-line'><span>{ui['active_ticker']}</span><strong>{result.ticker if result else ui['no_ticker']}</strong></div>
          <div class='bi-status-line'><span>{ui['current_provider']}</span><strong>{_display_provider_name(settings['data'].primary_data_provider)}</strong></div>
          <div class='bi-status-line'><span>{ui['theme']}</span><strong>{_display_theme_name(st.session_state.get('ui_theme', 'midnight'))}</strong></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _run_streamlit() -> None:
    st.set_page_config(page_title=APP_TITLE, layout='wide', initial_sidebar_state='collapsed')
    _initialize_runtime()
    _init_session_state()
    _inject_theme()
    _render_home_header()

    is_hebrew = st.session_state.get('ui_language', 'he') == 'he'
    if is_hebrew:
        content_col, nav_col = st.columns([6.2, 1.15], gap='medium')
    else:
        nav_col, content_col = st.columns([1.15, 6.2], gap='medium')

    with nav_col:
        _render_nav_rail()

    with content_col:
        section = st.session_state.get('main_section', 'home')
        if section == 'home':
            _render_home_dashboard()
        elif section == 'analysis':
            _render_analysis_workspace()
        elif section == 'screener':
            _render_screener_workspace()
        elif section == 'ops':
            _render_ops_workspace()
        elif section == 'settings':
            _render_settings_tab()
        else:
            st.session_state['main_section'] = 'home'
            st.rerun()

    st.html(footer_html())


def main() -> None:
    if _is_streamlit_context():
        _run_streamlit()
    else:
        _run_cli()


if __name__ == '__main__':
    main()
