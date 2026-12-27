# Business requirements — research platform
Purpose: provide transparent, scenario-driven sovereign fiscal and refinancing analysis, not a credit rating. User roles: research analyst selects economy and stress, treasury analyst reviews debt composition, macro analyst studies external risk, reviewer checks reproducibility.
## Functional requirements and acceptance
1. Economy universe: 16 fictional archetypes; filter ID/profile and display local currency, historical time series, 20-year forecast. Never aggregate monetary values across X currencies.
2. Debt dashboard: debt/GDP, PB, deficit, GFN, interest-growth, stabilising PB, fiscal adjustment; expose annual bridge including FX and cash SFA and funding gap separately. Compare base/stress, show sign and denominator.
3. Fiscal workspace: tax/spend composition, cyclical adjustment, consolidation grid, real growth trade-off. Display infrastructure spending as capex proxy.
4. Bond book: filter instrument, currency, maturity; face/PV/cost/duration/convexity, maturity ladder, parallel and slope shocks. No live prices.
5. External vulnerability: reserves, months imports, short debt ratio, flows, uncovered external gap; distinguish public liquid assets from FX reserves.
6. Contingencies: display six categories apart from recognised debt; call is first-year aggregate proxy.
7. Risk scorecard: six factors, weights, score band, explicit synthetic notice.
8. Stress lab: 43 presets or valid overrides; compare per-economy Y1/Y5/Y20 outcomes, show financing and reserve gaps with explanatory flags. Do not sum currencies.
9. Stochastic lab: default SOV03, 30k paths, seed and assumption provenance; percentile fans, gap and stabilization probabilities, tail losses. State that results are conditional/modelled.
10. Optimisation: show candidate grids with feasible constraints, cost/risk objective, and infeasible reasons. Never imply a management recommendation.
11. Validation and export: show actual run results, case ID, expected, actual, tolerance. Export selected data with units, scenario ID and seed.
## Nonfunctional
Deterministic reproducibility, precision double floats, input validation, audit trail, no lookahead real data, safe null handling, accessible tables, keyboard filters. UI must separate live calculations vs cached outputs. Acceptance: base matches CSV to 1e-6 relative, every annual bridge within 1e-6 absolute where feasible, 384 instruments, 43 stress presets, 30k paths. Capture version, timestamps and input overrides on each run.
