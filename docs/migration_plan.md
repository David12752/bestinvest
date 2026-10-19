# Migration Plan — Streamlit MVP → Electron Desktop

> Sprint 8 deliverable. Outlines the path from the current Streamlit prototype
> to the long-term Electron + React desktop application.

## Current Architecture (MVP)

```
Streamlit (app.py)
  └── src/ui/            # Python rendering helpers
  └── src/services/      # analysis_service.py
  └── src/analysis/      # metrics, valuation, scoring
  └── src/data/          # providers, cache, normalizer
  └── src/config/        # pydantic settings
```

Everything runs in a single Python process. Streamlit re-runs the full script
on each user interaction.

## Target Architecture (Electron)

```
Electron Shell (TypeScript)
  └── React Frontend     # Components, charts, state management
      └── REST/gRPC      # HTTP bridge to Python backend
  └── FastAPI Backend     # Replaces Streamlit session-state layer
      └── src/services/  # Same analysis pipeline
      └── src/analysis/  # Unchanged
      └── src/data/      # Unchanged
```

## Migration Phases

### Phase 1 — API Extraction (Sprint 10)

- [ ] Create `src/api/router.py` with FastAPI endpoints:
  - `POST /api/v1/analyze` → calls `analyze_ticker()`
  - `POST /api/v1/screener` → batch analysis
  - `GET /api/v1/health` → liveness check
- [ ] Add Pydantic response schemas (reuse `AnalysisResult`)
- [ ] Validate that all UI data flows through the API, not direct imports

### Phase 2 — React Shell (Sprint 11)

- [ ] Scaffold Electron app with `electron-forge`
- [ ] Implement React dashboard matching current Streamlit tabs
- [ ] Port `src/ui/charts.py` Plotly charts to React + Plotly.js
- [ ] Implement Three Circles Gate, Checklist Mode, Hold/Sell in React

### Phase 3 — Desktop Integration (Sprint 12)

- [ ] Package Python backend with PyInstaller or Nuitka
- [ ] Auto-start FastAPI server from Electron main process
- [ ] Add offline caching (IndexedDB + SQLite)
- [ ] Add auto-update via electron-updater

## What Stays the Same

| Layer | Changes? |
| --- | --- |
| `src/analysis/` | No changes |
| `src/data/` | No changes |
| `src/services/` | No changes (called by FastAPI instead of Streamlit) |
| `src/config/` | No changes |
| `src/models/` | No changes |
| `tests/` | Add API integration tests; unit tests unchanged |

## What Gets Replaced

| Layer | Replacement |
| --- | --- |
| `app.py` | FastAPI app + Electron entry |
| `src/ui/components.py` | React components |
| `src/ui/charts.py` | Plotly.js React wrappers |
| `src/ui/screener.py` | React screener table |
| `src/ui/strings.py` | i18n JSON files |

## Risk Mitigation

1. **Dual-run period** — Keep Streamlit functional until React achieves feature parity.
2. **API contract tests** — Lock the REST schema with pytest + httpx.
3. **Bundle size** — Python backend packaged separately; Electron shell stays lightweight.
4. **Offline mode** — SQLite cache already supports offline analysis for cached tickers.

## Timeline Estimate

| Phase | Duration | Dependencies |
| --- | --- | --- |
| API Extraction | 1 week | None |
| React Shell | 2–3 weeks | API Extraction |
| Desktop Integration | 1–2 weeks | React Shell |
| **Total** | **4–6 weeks** | |
