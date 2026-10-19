import pytest

from src.analysis.scoring import build_overall_verdict
from src.models.analysis import ScoreSummary


@pytest.mark.parametrize(
    ('quality_label', 'valuation_label', 'expected'),
    [
        ('Pass', 'Attractive', 'Full Criteria Pass'),
        ('Pass', 'Fair', 'Watch – wait for a better price'),
        ('Pass', 'Overpriced', 'Watch – good business but expensive'),
        ('Watch', 'Attractive', 'Partial Criteria Match'),
        ('Watch', 'Fair', 'Watch'),
        ('Watch', 'Overpriced', 'Fail – does not meet criteria'),
        ('Fail', 'Attractive', 'Fail – cheap price does not offset weak quality'),
        ('Fail', 'Fair', 'Fail'),
        ('Fail', 'Overpriced', 'Fail'),
    ],
)
def test_build_overall_verdict_matches_matrix(
    quality_label: str,
    valuation_label: str,
    expected: str,
) -> None:
    verdict, _ = build_overall_verdict(
        ticker='TEST',
        company_name='Test Corp',
        business_quality=ScoreSummary(score=50, label=quality_label, summary='Quality summary.'),
        valuation=ScoreSummary(score=50, label=valuation_label, summary='Valuation summary.'),
    )

    assert verdict == expected


def test_build_overall_verdict_includes_quality_flags() -> None:
    verdict, explanation = build_overall_verdict(
        ticker='TEST',
        company_name='Test Corp',
        business_quality=ScoreSummary(score=75, label='Pass', summary='Strong fundamentals.'),
        valuation=ScoreSummary(score=45, label='Fair', summary='Not deeply discounted.'),
        source_confidence=0.6,
        data_quality_flags=['contains_ttm', 'currency_mismatch'],
    )

    assert verdict == 'Watch – wait for a better price'
    assert 'Strong fundamentals.' in explanation
    assert 'Not deeply discounted.' in explanation
    assert 'Data confidence is below the preferred threshold' in explanation
    assert 'contains_ttm' in explanation
    assert 'currency_mismatch' in explanation
