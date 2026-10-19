from src.models.analysis import ScoreSummary


def _select_verdict(quality_label: str, valuation_label: str) -> str:
    if quality_label == 'Pass' and valuation_label == 'Attractive':
        return 'Full Criteria Pass'
    if quality_label == 'Pass' and valuation_label == 'Fair':
        return 'Watch – wait for a better price'
    if quality_label == 'Pass' and valuation_label == 'Overpriced':
        return 'Watch – good business but expensive'
    if quality_label == 'Watch' and valuation_label == 'Attractive':
        return 'Partial Criteria Match'
    if quality_label == 'Watch' and valuation_label == 'Fair':
        return 'Watch'
    if quality_label == 'Watch' and valuation_label == 'Overpriced':
        return 'Fail – does not meet criteria'
    if quality_label == 'Fail' and valuation_label == 'Attractive':
        return 'Fail – cheap price does not offset weak quality'
    return 'Fail'


def build_overall_verdict(
    *,
    ticker: str,
    company_name: str,
    business_quality: ScoreSummary,
    valuation: ScoreSummary,
    source_confidence: float | None = None,
    data_quality_flags: list[str] | None = None,
) -> tuple[str, str]:
    quality_label = business_quality.label
    valuation_label = valuation.label
    verdict = _select_verdict(quality_label, valuation_label)

    explanation_parts = [
        f'{company_name} ({ticker}) has business quality rated {quality_label} '
        f'and valuation rated {valuation_label}.',
        business_quality.summary,
        valuation.summary,
    ]

    if quality_label == 'Fail':
        explanation_parts.append('Low business quality keeps the stock outside the core methodology.')
    elif quality_label == 'Pass' and valuation_label == 'Overpriced':
        explanation_parts.append('The business looks strong, but the current market price leaves limited upside.')
    elif quality_label == 'Watch' and valuation_label == 'Attractive':
        explanation_parts.append('The price may be interesting, but business quality still needs more confirmation.')

    if source_confidence is not None and source_confidence < 0.75:
        explanation_parts.append('Data confidence is below the preferred threshold, so conclusions should be treated cautiously.')

    if data_quality_flags:
        flags_text = ', '.join(sorted(data_quality_flags))
        explanation_parts.append(f'Data quality flags: {flags_text}.')

    return verdict, ' '.join(explanation_parts)
