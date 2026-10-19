from __future__ import annotations

from collections import Counter
from typing import Any

from src.models.analysis import AnalysisResult


EXCLUDED_STATEMENT_FIELDS = {'year', 'date', 'calendar_year', 'reported_currency'}


def _is_present(value: Any) -> bool:
    return value not in (None, '', [], {})


def compute_statement_completeness(statements: list[dict[str, Any]]) -> float | None:
    if not statements:
        return None

    fields = sorted(
        {
            key
            for statement in statements
            for key in statement.keys()
            if key not in EXCLUDED_STATEMENT_FIELDS
        }
    )
    if not fields:
        return None

    filled_cells = sum(1 for statement in statements for field in fields if _is_present(statement.get(field)))
    total_cells = len(statements) * len(fields)
    if total_cells == 0:
        return None

    return round(filled_cells / total_cells, 4)


def summarize_result_quality(result: AnalysisResult) -> dict[str, Any]:
    completeness = compute_statement_completeness(result.historical_statements)
    confidence = result.source_confidence or 0.0
    flag_count = len(result.data_quality_flags)
    degraded = result.degraded_mode

    if confidence >= 0.8 and not degraded and flag_count == 0:
        headline = 'High Quality'
        tone = 'pass'
    elif confidence >= 0.5 and not degraded and flag_count <= 2:
        headline = 'Medium Quality'
        tone = 'watch'
    else:
        headline = 'Low Quality'
        tone = 'fail'

    parts = []
    if degraded:
        parts.append('degraded mode')
    if flag_count:
        parts.append(f'{flag_count} flag(s)')
    if completeness is not None:
        parts.append(f'{completeness * 100:.0f}% complete')
    summary = ', '.join(parts) if parts else 'No issues'

    return {
        'ticker': result.ticker,
        'source_confidence': confidence,
        'statement_completeness': completeness,
        'degraded_mode': degraded,
        'flag_count': flag_count,
        'flags': sorted(result.data_quality_flags),
        'data_source': result.data_source,
        'headline': headline,
        'summary': summary,
        'tone': tone,
    }


def summarize_screener_quality(results: list[AnalysisResult]) -> dict[str, Any]:
    if not results:
        return {
            'count': 0,
            'average_source_confidence': None,
            'average_statement_completeness': None,
            'degraded_count': 0,
            'flag_frequency': {},
            'rows': [],
            'headline': 'No Data',
            'summary': 'No results yet',
            'tone': 'na',
        }

    rows = [summarize_result_quality(result) for result in results]
    confidence_values = [row['source_confidence'] for row in rows]
    completeness_values = [row['statement_completeness'] for row in rows if row['statement_completeness'] is not None]
    flag_counter = Counter(flag for row in rows for flag in row['flags'])

    avg_conf = round(sum(confidence_values) / len(confidence_values), 4)
    degraded_count = sum(1 for row in rows if row['degraded_mode'])
    avg_completeness = (
        round(sum(completeness_values) / len(completeness_values), 4) if completeness_values else None
    )

    if avg_conf >= 0.8 and degraded_count == 0:
        headline = 'High Quality'
        tone = 'pass'
    elif avg_conf >= 0.5 and degraded_count <= len(rows) // 2:
        headline = 'Medium Quality'
        tone = 'watch'
    else:
        headline = 'Low Quality'
        tone = 'fail'

    summary_parts = []
    if degraded_count:
        summary_parts.append(f'{degraded_count} degraded')
    if avg_completeness is not None:
        summary_parts.append(f'{avg_completeness * 100:.0f}% complete')
    summary = ', '.join(summary_parts) if summary_parts else 'No issues'

    return {
        'count': len(rows),
        'average_source_confidence': avg_conf,
        'average_statement_completeness': avg_completeness,
        'degraded_count': degraded_count,
        'flag_frequency': dict(sorted(flag_counter.items(), key=lambda item: (-item[1], item[0]))),
        'rows': rows,
        'headline': headline,
        'summary': summary,
        'tone': tone,
    }
