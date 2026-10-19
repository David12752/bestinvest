"""AI Summary Service — orchestrates LLM calls with rate-limiting, cost
tracking, feature-flag gating, and graceful fallback.

Usage::

    from src.ai.ai_summary_service import get_ai_summary
    summary_text = get_ai_summary(analysis_result)
"""

from __future__ import annotations

import json
import logging
import sqlite3
import time
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader

from src.ai.llm_adapter import LLMResponse, create_adapter
from src.config.settings import get_settings
from src.models.analysis import AnalysisResult
from src.ui.strings import AI_SUMMARY_PLACEHOLDER
from src.utils.dates import utc_now_iso

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Prompt rendering
# ---------------------------------------------------------------------------

_PROMPT_DIR = Path(__file__).resolve().parent / 'prompts'
_JINJA_ENV = Environment(loader=FileSystemLoader(str(_PROMPT_DIR)), autoescape=False)


def _render_prompt(result: AnalysisResult, language: str = 'he') -> str:
    """Render the Jinja2 prompt template with data from *result*."""
    template = _JINJA_ENV.get_template('stock_summary.jinja2')
    return template.render(
        company_name=result.company_name or '',
        ticker=result.ticker or '',
        quality_score=result.quality_score if result.quality_score is not None else '—',
        quality_label=result.business_quality.label if result.business_quality else '—',
        valuation_label=result.valuation.label if result.valuation else '—',
        fair_value=result.fair_value,
        current_price=result.current_price,
        currency=result.currency or 'USD',
        mos_percent=f'{result.mos_percent:.0%}' if result.mos_percent is not None else '—',
        moat_type=result.moat_type or 'לא זוהה',
        key_strengths=getattr(result, 'key_strengths', None) or [],
        key_risks=getattr(result, 'key_risks', None) or [],
        verdict=result.verdict or '',
        language=language,
    )


# ---------------------------------------------------------------------------
# Rate limiter (simple in-memory token-bucket per day)
# ---------------------------------------------------------------------------

class _RateLimiter:
    """Simple daily call counter with circuit-breaker behaviour."""

    def __init__(self, max_calls_per_day: int = 200) -> None:
        self.max_calls = max_calls_per_day
        self._count = 0
        self._day: str = ''
        self._consecutive_errors = 0
        self._circuit_open = False

    def _reset_if_new_day(self) -> None:
        today = time.strftime('%Y-%m-%d')
        if today != self._day:
            self._day = today
            self._count = 0
            self._consecutive_errors = 0
            self._circuit_open = False

    def allow(self) -> bool:
        self._reset_if_new_day()
        if self._circuit_open:
            return False
        return self._count < self.max_calls

    def record_success(self) -> None:
        self._count += 1
        self._consecutive_errors = 0

    def record_failure(self) -> None:
        self._consecutive_errors += 1
        if self._consecutive_errors >= 5:
            self._circuit_open = True
            logger.warning('AI circuit breaker opened after %d consecutive errors', self._consecutive_errors)


_rate_limiter = _RateLimiter()


# ---------------------------------------------------------------------------
# Cost tracking (SQLite)
# ---------------------------------------------------------------------------

_COST_DB_PATH = Path('data/analytics.db')


def _ensure_cost_table() -> None:
    _COST_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(_COST_DB_PATH) as conn:
        conn.execute(
            '''
            CREATE TABLE IF NOT EXISTS ai_cost_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                ticker TEXT,
                provider TEXT NOT NULL,
                model TEXT NOT NULL,
                tokens_used INTEGER NOT NULL,
                estimated_cost_usd REAL,
                language TEXT DEFAULT 'he'
            )
            '''
        )


def _log_cost(ticker: str | None, response: LLMResponse, language: str = 'he') -> None:
    """Persist a cost record for an LLM call."""
    try:
        _ensure_cost_table()
        # rough cost estimates
        cost_per_token: dict[str, float] = {
            'gpt-4o-mini': 0.00000015,
            'claude-haiku-4-20250414': 0.00000025,
        }
        est_cost = response.tokens_used * cost_per_token.get(response.model, 0.0002 / 1000)
        with sqlite3.connect(_COST_DB_PATH) as conn:
            conn.execute(
                'INSERT INTO ai_cost_log (timestamp, ticker, provider, model, tokens_used, estimated_cost_usd, language) '
                'VALUES (?, ?, ?, ?, ?, ?, ?)',
                (utc_now_iso(), ticker, response.provider, response.model, response.tokens_used, est_cost, language),
            )
    except Exception:
        logger.exception('Failed to log AI cost')


def get_ai_cost_summary() -> list[dict[str, Any]]:
    """Return aggregated AI cost data for the admin dashboard."""
    try:
        _ensure_cost_table()
        with sqlite3.connect(_COST_DB_PATH) as conn:
            rows = conn.execute(
                '''
                SELECT provider, model, COUNT(*) AS calls, SUM(tokens_used) AS total_tokens,
                       ROUND(SUM(estimated_cost_usd), 4) AS total_cost_usd
                FROM ai_cost_log
                GROUP BY provider, model
                ORDER BY total_cost_usd DESC
                '''
            ).fetchall()
        return [
            {
                'provider': r[0],
                'model': r[1],
                'calls': r[2],
                'total_tokens': r[3],
                'total_cost_usd': r[4],
            }
            for r in rows
        ]
    except Exception:
        logger.exception('Failed to read AI cost summary')
        return []


# ---------------------------------------------------------------------------
# Banned-word filter (safety net)
# ---------------------------------------------------------------------------

_BANNED_WORDS = {'buy', 'sell', 'קנה', 'מכור', 'תקנה', 'תמכור', 'strong buy', 'strong sell'}


def _sanitize(text: str) -> str:
    """Strip any accidental buy/sell language from the model output."""
    lower = text.lower()
    for word in _BANNED_WORDS:
        if word in lower:
            text = text.replace(word, '***')
            text = text.replace(word.capitalize(), '***')
            text = text.replace(word.upper(), '***')
    return text


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def is_ai_summary_available() -> bool:
    """Check whether AI Summary is enabled and the user tier allows it."""
    settings = get_settings()
    app_cfg = settings['app']
    if not app_cfg.ai_summary_enabled:
        return False
    if app_cfg.user_tier not in ('pro', 'advisor', 'dev'):
        return False
    return True


def get_ai_summary(result: AnalysisResult, language: str = 'he') -> str:
    """Generate an AI-powered plain-language summary for a stock analysis.

    Returns the AI text on success, or the standard E4 explanation /
    placeholder on failure (silent fallback — no scary error messages).
    """
    # Gate: feature flag + tier
    if not is_ai_summary_available():
        return result.explanation_text or AI_SUMMARY_PLACEHOLDER

    # Gate: rate limiter
    if not _rate_limiter.allow():
        logger.info('AI rate limit reached — falling back to template summary')
        return result.explanation_text or AI_SUMMARY_PLACEHOLDER

    settings = get_settings()
    app_cfg = settings['app']

    try:
        adapter = create_adapter(
            provider=app_cfg.ai_summary_provider,
        )
        prompt = _render_prompt(result, language=language)
        response: LLMResponse = adapter.complete(prompt, max_tokens=app_cfg.ai_summary_max_tokens)

        _rate_limiter.record_success()
        _log_cost(result.ticker, response, language=language)

        sanitized = _sanitize(response.text)
        return sanitized

    except Exception:
        logger.exception('AI Summary generation failed — falling back')
        _rate_limiter.record_failure()
        return result.explanation_text or AI_SUMMARY_PLACEHOLDER
