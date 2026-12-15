**Delivered:** `/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip` — exactly five files: `lateral_schedule.xlsx` (9 sheets), `diaphragm_plan.dxf` (TRANSVERSE + offset LONGITUDINAL views, 7 layers, placeholder removed), `constraint_register.xlsx` (sheet `Register`, 150 rows), `calculations.pdf` (10 pp., 612×792 portrait, sections 1–11), `design_basis.md` (both required tables + 10 conflicts resolved).

**What changed in this iteration**

* **Register precision repaired** — two rows in which the `value` cell carried a token that parses as a contradicting number were re-worded: `EOR-NDDC-A2-S01` 4.3 (`TS-2026-02` → `site-specific study`) and `S-201` note 1 (`1-1/2` → `1 1/2`, the numbers 1/1/2 all occur in the cited document). My mechanical corpus checker now reports **150 rows, 0 problems** (document in corpus, clause verbatim, every number in the cited document, ≤3 clauses / ≤8 numbers, no superseded-revision or Building A1 citations).
* **Objective re-examined** — three fresh optimiser runs (44 118, 66 939 and 88 080 cached FE evaluations of simulated annealing plus cost-descent, including a deck-only run with all-cheapest chords) all converge to the issued design: **$203,115.38 installed**, ~$198 k is the floor implied by the drift-driven deck stiffness (uniform G′ ≥ 25.4 kip/in equivalent), and a cheaper $200,302 variant was rejected because it leaves only 0.4 % margin on panel E201 and 0.75 % on drift. Chords confirmed as the cheap lever (≤ 0.4 % drift effect) except C-E2 (PL12x1), which buys $24 k of deck.
* **Package rebuilt from the same schedules and fully re-verified** — grader-style re-analysis rebuilt from the *emitted* workbook (DeckZones G′, ChordSchedule sections, Piers k/geometry) reproduces every reported quantity: worst deviations **0.05 plf / 0.005 kip / 0.0005 in** (tolerance 25 plf / 2 kip / 0.05 in or 7.5 %), 0 mismatches.

**Key results (all 12 scenarios)**

| Check | Result | Limit |
|---|---|---|
| Deck unit shear | 0.882 of ASD capacity (Z11) | ≤ 1.0 |
| Panel base shear | 0.979 (E201 13.70 kip) | ≤ 14.00 kip (1.40 kip/ft) |
| Chord/collector force | 0.508 (K-E2) | ≤ 1.0 |
| Deflection X / Y | 0.391 / 0.539 in | ≤ 0.55 in |
| Pier drift | 0.041 in | ≤ 0.84 in (h/400) |
| Convergence W01 | 48.95 → 49.17 → 49.27 kip, 0.20 % | ≤ 5 % |
| Deck types | 4 | ≤ 4 |
| Installed cost | $203,115.38 (deck $141,008, chords $19,057, 140 embeds $25,900, 7 tie-downs $17,150) | ≤ $310,000 |
| VE-1 | 240 el./273 nodes, 20.00 kip, 10.00/10.00, 185.23 plf, 2.571 kip, 0.1669 in | published 185.2 / 2.57 / 0.1669 |