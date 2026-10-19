# BestInvest Review - Priority Actions

This memo converts the March 2026 external review into concrete product and engineering actions.

## Immediate decisions

### 1. Data provider
**Decision:** make `FMP` the primary provider from the first implementation.

**Why:** the review identifies `yfinance` as the largest delivery and reliability risk.

**Action:**
- open FMP account
- test 10 representative tickers
- define fallback path to `yfinance`
- add `source_confidence` and `data_source` to all provider outputs

### 2. Architecture direction
**Decision:** treat Streamlit as MVP UI only.

**Why:** the service-layer design already supports a later React + FastAPI migration.

**Action:**
- write ADR for prototype-vs-production UI path
- keep business logic isolated under `src/services` and `src/analysis`
- avoid UI-coupled calculations

### 3. Concurrency model
**Decision:** start async-first in provider and service layers.

**Why:** screener workflows will become slow and difficult to retrofit otherwise.

**Action:**
- use async fetch orchestration
- preserve sync wrapper only where required by the UI

---

## Highest-priority PRD deltas

### A. Add explicit Sprint 0
Include:
- FMP account setup
- reference ticker validation
- async project skeleton
- ADR creation

### B. Change Sprint 1 provider order
Old:
- `yfinance` first
- FMP later

New:
- `FMPProvider` primary
- `YFinanceProvider` fallback

### C. Add post-MVP product roadmap items
Add the following as named roadmap items:
- AI analysis summary
- reverse DCF
- two-stage DCF
- peer comparison
- mobile/PWA strategy
- portfolio tracking
- PDF export and alerts
- backtesting

### D. Add operational roadmap
Add:
- Sentry
- data quality dashboard
- price freshness TTL
- release monitoring

---

## Recommended implementation order

## Phase 1 - foundation
1. FMP verification
2. provider abstraction complete
3. async service skeleton
4. central settings model
5. golden test cases for known tickers

## Phase 2 - MVP delivery
1. single-stock analysis
2. quality gate
3. valuation screen
4. screener basic mode
5. analytics tracking

## Phase 3 - fast follow
1. AI summary card
2. reverse DCF
3. compare mode
4. responsive improvements
5. alerts/export

## Phase 4 - scale path
1. React + FastAPI migration plan
2. mobile-first rebuild
3. portfolio features
4. broader market support

---

## Product positioning to preserve

Keep these as core brand assets:
- educational friction-by-design
- Three Circles Gate
- separation of business quality from valuation quality
- strict edge-case handling
- Hebrew-first opportunity

Do **not** trade these away just to imitate mainstream dashboards.

---

## Naming risk

The external review flags `BestInvest` as a likely branding risk.

**Next step:** run trademark and SEO screening on 3 alternatives before public release.

Candidate directions:
- ValueThink
- MoatScore
- InvestorLens
- CircleCheck

---

## 30-day execution checklist

- [ ] Create FMP account
- [ ] Validate 10 reference tickers
- [ ] Write prototype architecture ADR
- [ ] Define async provider contract
- [ ] Centralize config via Pydantic settings
- [ ] Add golden tests for reference tickers
- [ ] Add reverse DCF to planned scope
- [ ] Add AI summary prototype to planned scope
- [ ] Decide on naming alternatives
