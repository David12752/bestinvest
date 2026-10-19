# ADR 0001 — Electron desktop shell for MVP

## Status
Accepted

## Context
The original planning documents describe a Streamlit prototype UI and a later React plus FastAPI production target.

The implementation request changes the delivery shape: MVP should start as an Electron desktop app.

We still want to preserve:
- Python as the analysis engine
- provider and service layering
- API-first boundaries inside the business logic
- a future path to React plus FastAPI if web delivery is needed later

## Decision
BestInvest will start with this structure:
- Electron as the desktop shell
- React in the renderer process for the UI
- Python service and analysis layers under `src/`
- a clean service boundary in `src/services/analysis_service.py`

## Consequences
Positive:
- Desktop packaging becomes possible early.
- The existing React mockup can be reused directly.
- We keep the analysis engine independent from the UI shell.

Trade-offs:
- We add a Node.js toolchain earlier than the original plan.
- Electron to Python communication must be designed explicitly in a later sprint.
- Some Streamlit-specific plan items are replaced by Electron renderer tasks.

## Follow-up
- Keep the mockup as the visual reference.
- Build the Python engine first, then bind it into Electron.
- Reassess whether FastAPI is still needed once the desktop integration path is stable.
