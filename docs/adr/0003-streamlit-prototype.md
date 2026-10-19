# ADR 0003 — Streamlit as MVP UI Framework

## Status

Accepted

## Context

BestInvest needs a user-facing dashboard for the MVP phase. Options considered:

1. **Streamlit** — Python-native, rapid prototyping, built-in components, zero frontend build step.
2. **Electron + React** — Full desktop shell (see ADR-0001), richer UX, but slower to ship.
3. **FastAPI + vanilla HTML** — Lightweight, but requires manual UI work.

## Decision

Use **Streamlit** for the MVP and early production phases.

### Rationale

- All business logic is Python; Streamlit keeps the stack uniform.
- Built-in `st.tabs`, `st.columns`, `st.plotly_chart`, `st.dataframe` cover 90% of the needed UI.
- Session state is sufficient for single-user local deployment.
- The Electron shell (ADR-0001) remains the long-term target — Streamlit is intentionally disposable.

## Trade-offs

| Advantage | Limitation |
| --- | --- |
| Ship in days not weeks | No offline support |
| Zero JS/CSS build pipeline | Limited custom styling |
| Hot reload during dev | Full page re-run on interaction |
| Free Community Cloud hosting | Not suitable for multi-tenant SaaS |

## Migration Path

When the product graduates to Electron (ADR-0001):

1. Extract all computation behind a FastAPI boundary.
2. Re-implement the dashboard in React inside Electron.
3. Reuse `src/ui/components.py` helpers for data preparation; only the rendering layer changes.

## Consequences

- All UI code lives in `app.py` + `src/ui/` and is expected to be replaced.
- Custom theme is applied via `_inject_theme()` CSS injection — fragile but acceptable for MVP.
- Performance is adequate for single-user, local-first usage with ≤ 20-ticker screener batches.
