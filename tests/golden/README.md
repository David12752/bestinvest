Golden result baselines for full `AnalysisResult` regressions.

Policy:
- Update only when scoring or valuation logic intentionally changes.
- Review diffs explicitly in PRs.
- Keep snapshots limited to stable fields: verdict, score labels, score values, fair value, MOS percent, and data source.
