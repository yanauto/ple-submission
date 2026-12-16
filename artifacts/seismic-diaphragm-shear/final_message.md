The delegated lateral design package for **Building B** at the Continental Divide Data Center has been completed, verified, and packaged to:

- **`/filesystem/final_batch4__structural_task6_seismic_diaphragm_shear__blind/output/submission.zip`** (50,559 bytes)

### Contents of `output/submission.zip` (at archive root, no enclosing folder)

1. **`design_record.json`** — Complete machine-readable design record matching `templates/design_record.json` (zero nulls/placeholders), populated with seismic basis, Kabsch-registered as-built piers, deck zone patterns, chord/collector/opening framing, wall connector/anchorage selections, erection bracing, resolved document conflicts, and reported analysis quantities across Cases `S01`–`S12`.
2. **`diaphragm_plan.dxf`** — AutoCAD DXF in feet (411 entities, 0 audit errors, 0 text overlaps) with side-by-side **E-W (X)** and **N-S (Y)** roof plan views on all seven required layers (`DIAPHRAGM_SHEAR`, `WALL_FORCE`, `CHORD`, `COLLECTOR`, `DECK_ZONE`, `GRID`, `TITLE`, plus `OPENING` and `NOTE`), showing distributed diaphragm forces `w_px` (plf), envelope zone design shears and patterns (`Z1`–`Z12`), applied shear wall loads `F_x` (kips) on all four wall lines, chord/collector/drag-strut runs with design axial forces, as-built openings, revision block, and explicit `LRFD` designation.
3. **`seismic_calculations.xlsx`** — Formula-driven calculation workbook (149 verified formulas) across the six required sheets (`WEIGHTS`, `BASE_SHEAR`, `DIAPHRAGM_FORCES`, `WALL_FORCES`, `PARAPET_ANCHORAGE`, `CHORD_FORCES`) covering effective seismic weights, `C_s`, vertical distribution, diaphragm forces and zone checks, parapet lever-action transfer, wall anchorage and subdiaphragms, chord/collector checks, and wall forces / `A_x` across all 12 design cases `S01`–`S12`.
4. **`constraint_register.xlsx`** — 44 governing requirements on sheet `CONSTRAINT REGISTER` citing only active Building B project documents and applicable standards (zero citations to superseded, wrong-building, or archived records).
5. **`design_basis.md`** — Full 9-section design narrative stating `LRFD` format, SFRS selection and permitting clause, resolution of all 7 document conflicts, `DAP-2` VP-1 benchmark verification, diaphragm/wall force summaries, parapet transfer and anchorage, governing checks per wall line, installed cost vs. budget, and rejected alternatives.

---

### Key Engineering Results

- **Governing Seismic Basis (`LRFD`, 2024 IBC / ASCE/SEI 7-22)**:
  - **Risk Category III** (`I_e = 1.25`, east-side 911 dispatch tenant per `OBD-CDDC-B Rev 4` Sec 1.4), **Site Class D** (`GEO-2026-071` boring B-204, `V_s,100 = 905 ft/s`), **`S_DS = 0.44`**, **`S_D1 = 0.24`**, **SDC D** (Table 11.6-2).
  - **SFRS**: **Intermediate precast shear walls** (`intermediate_precast`, ASCE 7-22 Table 12.2-1 Row A.6, `h_n = 28 ft <= 40 ft` limit): `R = 4`, `C_d = 4`, `Omega_0 = 2.5` reduced to **`2.0`** for collectors under Table 12.2-1 Footnote b (flexible diaphragm). Ordinary precast is NP in SDC D; Special precast exceeds the `$395,000` budget.
  - **Diaphragm Design & Idealization**: ASCE 7-22 Sections 12.10.1 and 12.10.2; **envelope** of flexible, rigid (`10^7` rigidity multiplier), and semi-rigid `DAP-2` FEM models for all forces, and **semi-rigid** for deflections/drifts (`PR-07` Comment 7, `SDC-02 Rev 2` Sec 10).
- **As-Built Geometry & Verification**:
  - Laser scan (`ScanB_2026-08-07_interior.ply`) registered to `CP_control_points.csv` (RMS residual `0.00395 ft`), confirming South `D-3 = 15.5 ft` (`78.0–93.5`), `D-4 = 14.0 ft` (`109.5–123.5`), `S-P5 = 14.5 ft`; North `L-2 = 16.0 ft` (`154.0–170.0` spandrel); West `EY-1 = 44.0 ft` (`66.0–110.0`); **79 erected panels** across 21 wall segments.
  - `DAP-2 Rev 1` Stage A solver reproduced all 6 published **VP-1** benchmark quantities exactly (`k_seg = 1,279.4` and `769.2 kip/in`, joint shears `0.2630` / `0.2527`, base moment `88.91 kip-in/kip`, axial `0.2630`).
- **Weights, Base Shear, Diaphragm Forces & Wall Anchorage**:
  - Tributary wall height `h_trib = 31^2 / (2 × 28) = 17.1607 ft` (`1,716.07 plf`, including **`316.07 plf`** parapet lever-action transfer on all four walls).
  - Effective seismic weight `W = 2,270.50 kips` (`base`, 6 Phase 1 RTUs = 45 kips) and `2,286.50 kips` (`future`, +16 kips); `T_a = 0.2434 s`; **`C_s = 0.1375`**; **`V = 312.19 kips`** (`base`) / `314.39 kips` (`future`).
  - Diaphragm forces (`base`): **E-W (X)** `F_px = 198.93 kips` (`w_px = 1,105.2 plf`); **N-S (Y)** `F_px = 227.25 kips` (`w_px = 946.9 plf`).
  - Wall-to-diaphragm anchorage: `k_a = 2.0` both directions; ASCE 7-22 Sec 12.11.2.1 minimum **`0.2 k_a I_e W_p = 858.04 plf`** governs over Eq. 12.11-1 (`755.07 plf`); `1.4×` steel-element demand (Sec 12.11.2.2.2) = **`1,201.25 plf`**.
- **Final Optimized Lateral Design (100% pass across all 12 listed cases `S01`–`S12` plus 12 symmetric unseen combinations)**:
  - **Deck Zones (`Z1`–`Z12`)**: `Z1=P5`, `Z2=P3`, `Z3=P3`, `Z4=P4`, `Z5=P4`, `Z6=P4`, `Z7=P2`, `Z8=P4`, `Z9=P4`, `Z10=P3`, `Z11=P3`, `Z12=P4` (max shear D/C = `0.946` listed / `0.963` full 24-case envelope; max amplified deflection `C_d Δ / I_e = 3.234 in` final, `3.619 in` `S12`, `3.937 in` worst unseen erection case `<= 4.00 in`; max wall drift `0.165 in <= 5.04 in`).
  - **Chords, Collectors & Opening Framing**: `C1` (`L4x4x3/8`, A36) on all 4 perimeter chords (`CH-*`), all 8 opening frames (`OP-1*`, `OP-2*`), and `DR-S1`, `DR-N1`, `DR-E1`, `DR-E2`; `C2` (`L6x4x1/2`, A36) on `DR-S2`, `DR-N2`, `DR-W1`, `DR-W2`.
  - **Precast Wall Connections & Anchorage (S, N, W, E)**: Isolated panel piers **`JC0`** (`0` vertical joint connectors), **`BA2`** base tie-downs (`φT_n = 66.0 kips` vs. max demands `S = 54.6 k`, `N = 33.0 k`, `W = 50.1 k`, `E = 43.2 k`), **`WA2 @ 10.0 ft`** wall anchors (`1,395.0 plf >= 1,201.25 plf`), `60 ft × 60 ft` subdiaphragms (`L/d = 1.0 <= 2.5`, `v_sub = 600.6 plf <= 663 plf`), and `15.0 kip @ 10.0 ft` erection bracing.
  - **Envelope Wall Forces (`S01`–`S12` maxima)**: `S = 197.8 kips`, `N = 192.4 kips`, `W = 195.8 kips`, `E = 183.7 kips`; torsional amplification `A_x = 1.000` for all final cases and `1.303` in erection Case `S11`.
  - **Installed Cost (`PROC-114 Rev 2`)**: **`$329,432.08`** (`$65,567.92` / `16.6%` under the `$395,000` budget cap).