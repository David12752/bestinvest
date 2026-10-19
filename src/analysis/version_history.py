"""Analysis model version registry.

Each entry maps a version string to a human-readable summary of what changed.
When scoring weights, metric definitions, or CAGR policies change the version
should be bumped and a new entry added here.  Golden-file updates must reference
the new version in their PR title.
"""

from __future__ import annotations

CURRENT_VERSION: str = 'v1.0'

VERSION_CHANGELOG: dict[str, str] = {
    'v1.0': (
        'Initial MVP release. '
        'Business quality weighted 25/20/15/15/10/5/5/5. '
        'Valuation weighted 40/25/15/10/10. '
        'Windage factor 0.75 (static). '
        'Quality gate threshold 40. '
        'MARR 15% static. '
        'Reverse DCF via bisection. '
        'Owner Earnings = NI + D&A − CapEx. '
        'NCAV, small-cap flag, methodology mismatch included.'
    ),
}


def get_current_version() -> str:
    """Return the current analysis model version string."""
    return CURRENT_VERSION


def get_changelog(version: str | None = None) -> str:
    """Return changelog text for a specific version (or the current one)."""
    key = version or CURRENT_VERSION
    return VERSION_CHANGELOG.get(key, 'No changelog entry for this version.')


def list_versions() -> list[str]:
    """Return all known version strings in chronological order."""
    return list(VERSION_CHANGELOG.keys())
