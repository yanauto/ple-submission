I have resolved all narrative-vs-table/workbook inconsistencies in `conveyance_study_report.pdf` and repackaged the final deliverable at:

- `/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip` (containing `conveyance_study.xlsx` and `conveyance_study_report.pdf` at the zip root)

### Summary of Fixes Applied
In `work/build_submission.py`, `build_report_pdf()` is now driven directly by a formula evaluator (`evaluate_workbook_alternatives()`) reading the exact evaluated live Excel formulas from `output/conveyance_study.xlsx`, eliminating every hardcoded narrative discrepancy:

1. **Section 1 (Executive Summary, p. 1):** Updated portfolio total project cost to **`$1,403,019.74`** (exact sum of the seven recommended rows in `conveyance_study.xlsx`), portfolio savings vs. an all-underground CEDB site portfolio to **`$395,906`** (`$395,905.80`), and formatted `Amp/Set (A)` in the Executive Summary table to two decimal places matching the `Items` sheet (`331.55`, `299.15`, `466.09`, `196.00`, `160.00`, `196.00`, `315.90`).
2. **Section 4.1 (Item C01, p. 4):** Corrected `"saving 2,184 vs. a two-manhole layout"` (previously missing `$3` from string formatting) to the dynamically computed **`saving $32,188 vs. a two-manhole layout`**.
3. **Section 4.2 (Item C02, p. 4):** Updated narrative dynamically from evaluated workbook values to **`saving $128,478 vs. CEDB ($204.81/LF vs. $350.00/LF)`** and overhead span statistics to **`1,057.1 ft overhead (78.3% of total 1,349.4 ft route)`**, matching the table and workbook (`OH = $276,364.99` vs. `CEDB = $404,843.16`).
4. **Section 4.3 (Item C03, p. 5):** Removed the un-tabulated detour dollar figure and aligned narrative ampacity (`466.09 A ≥ 400 A`) with the `Items` sheet and Executive Summary table.
5. **Section 4.4 (Item C04, p. 5):** Updated narrative dynamically to **`saving $70,942 vs. CEDB ($170.10/LF vs. $231.48/LF)`**, matching the table and workbook (`OH = $233,449.73` vs. `CEDB = $304,392.07`).
6. **Section 4.6 (Item C06, p. 7):** Updated narrative dynamically to **`saving $196,485 vs. CEDB ($100.10/LF vs. $204.70/LF)`**, matching the table and workbook (`OH = $189,062.16` vs. `CEDB = $385,547.46`).
7. **Section 4 Evaluation Tables:** Driven directly from the evaluated workbook formulas, aligning `C04 CEDB` (`588.7 MH`), `C06 UEDB` (`734.7 MH`), and `C07 HDD` (`222.4 MH`) to the exact workbook values.

### Verification Results
- `python3 work/verify_submission.py`: **0 failures** across zip structure, 11-sheet template schema, live formula & perturbation tests (`JOOH`, `ACF=1.16`, `LaborRates` base wage), alternatives optimality (all 34 rows), geometry/setback/shared-ductbank checks, and final portfolio total (`$1,403,019.74`).
- `unzip -t output/submission.zip` and `pdftotext` inspection confirmed archive integrity and 100% agreement between `conveyance_study.xlsx`, report tables, and report prose.