### Deliverables

- **`output/solution.py`** — Self-contained, deterministic, headless Python 3.11 IFC4 generator using only `ifcopenshell==0.8.4`, `numpy`, and the Python standard library (zero runtime PNG/file reads; all reconciled drawing geometry baked as literals). Executes in **~2.2 s** (limit 300 s) and writes one schema-valid IFC4 file to `sys.argv[1]` (default `output/model.ifc`).
- **`output/model.ifc`** — Coordinated 3D IFC4 model of `dc_model hall_seed005_d100` (millimetre project units, placement translations in metres, 2D profile points only, `IfcProject` → `IfcSite` → `IfcBuilding` → `IfcBuildingStorey` + 4 `IfcDistributionSystem`s + `Pset_DCM_*` property sets).
- **`output/reconciliation.json`** — Drawing-note reconciliation log documenting 16 reconciled numeric clearances, sizes, elevations, grid offsets, and spacing rules extracted across all seven sheets (`A-101`, `A-301`, `A-601`, `A-602`, `M-101`, `E-101`, `F-101`) and how each was applied.

---

### Coordinated Hall Fit-Out Rebuilt from Drawings

- **Room Shell & Elevations (`A-101`, `A-301`, `A-602`)**: Exact L-shaped interior floor plan `[(0,0), (27000,0), (27000,15600), (18600,15600), (18600,24000), (0,24000)]` mm (27 × 24 m with 8.4 × 8.4 m NE cutout), structural floor slab `[-900, -600]`, 565 mm clear under-floor plenum `[-600, -35]`, 35 mm raised access floor `[-35, 0]` (`IfcArbitraryProfileDefWithVoids` with exact 602 × 602 mm column cutouts), ceiling slab `[+3050, +3350]`, and 6 exterior 200 mm perimeter walls.
- **Structural Columns (8)**: `600 × 600` mm full clear height (`[-600, +3050]`) on the `7200 × 7200` mm grid offset `-150` mm (`X, Y ∈ {7050, 14250, 21450}` excluding the NE cutout).
- **Cabinets (94)** (`IfcFurniture` / `USERDEFINED` / `"Rack"`): Exact West (`X = 1800`) and East cross-aisle re-registered (`X = 12600`) bay sequences resolving column conflicts via drawn blanking bays (`44 C1`, `44 C2`, `2 N1`, `4 N2`), rotated about footprint centres (Rows A & C facing South `-Y` / 180°; Rows B & D facing North `+Y` / 0°).
- **CRAHs (16) & PDUs (4)**: 4 perimeter CRAHs (`1200 × 900 × 2000`, South wall) + 12 in-row CRAHs (`600 × 1200/1070 × 2000`); 4 PDUs (`762 × 813 × 1950`) at the East ends of Rows A–D.
- **Cold Aisle Containment (`CAC-BC`) & Sprinklers (104)**: 4 roof panels (`1530` mm wide, `Z = [2000.5, 2056.0]`, clear of columns and racks) + 4 end doors (`60 × 1328 × 2055.5`); 94 ceiling sprinkler heads (deflectors at `+2975` mm) + 10 in-aisle heads beneath `CAC-BC` (deflectors at `+1925` mm).

---

### MEP Routing & Verification Results

All three services start flush at the West-wall entry `(0, 12500)` mm using straight, axis-aligned, `0.0 mm` face-to-face butt-jointed segments:

| Service | IFC Class / Profile | Elevation Tier (`Z` mm) | Segments | Overhead / Under-Floor Length | Row Coverage (2D / X-proj) |
|---|---|---|---|---|---|
| **Power Busway (`BW-1`)** | `IfcCableSegment` / `BUSBARSEGMENT` (`128 × 147`) | Overhead `[+2845.0, +2992.0]` | 4 | **44.22 m** / 0.00 m | A: 97.3% (84.0%), B: 100% (86.7%), C: 100% (92.3%), D: 98.8% (88.2%) |
| **Telecom Cable Tray (`CT-1`)** | `IfcCableCarrierSegment` / `CABLETRAYSEGMENT` (`683 × 127`) | Under-floor upper `[-220.0, -93.0]` | 4 | 0.00 m / **44.06 m** | A: 98.1% (83.1%), B: 100% (89.3%), C: 100% (94.4%), D: 98.0% (87.3%) |
| **Chilled Water (`CHW-1`)** | `IfcPipeSegment` / `RIGIDSEGMENT` (DN100 + 25.4 mm insul = `165.1` mm OD) | Under-floor lower `[-565.05, -399.95]` | 7 | 0.00 m / **59.17 m** | A: 100% (98.6%), B: 100% (99.4%), C: 100% (94.0%), D: 97.2% (87.3%) |
| **Total** | — | — | **15** | **147.44 m** (44.22 m OH / 103.23 m UF) | All rows ≥ 83% X-proj / ≥ 97% 2D |

- **Schema Gate**: `ifcopenshell.validate.validate(..., express_rules=True)` → **0 errors**; 100% deterministic across repeated runs.
- **Hard Clash Gate**: Full tessellated check across all **353 solid elements (62,128 pairs)** → **0 clashes > 2 mm** (**0.0000 mm** maximum overlap; exact 1.00 mm clearance around all 8 columns in the access-floor mesh).
- **Connectivity Gate**: Each service is **1 connected component** reaching `(0, 12500)` at `0.00 mm` distance; all **16 CRAHs** (including all 4 perimeter units) are within **1938.5 mm** (2D) / **2391.2 mm** (3D) of CHW (`≤ 2500 mm`).
- **Code Compliance Gate**: Minimum overhead headroom **`2845.0 mm ≥ 2600 mm`**; zero overhead runs beneath any sprinkler deflector; minimum horizontal edge clearance to ceiling deflectors **`A = 906.0 mm`** with **`B = 130.0 mm`** (compliant with both NFPA 13 Table 10.2.7.1.2 `B ≤ 190 mm` and the 3× rule); tray–busway separation **`2938.0 mm ≥ 300 mm`**; zero CHW pipe in the 1800 mm dedicated electrical space above all 4 PDUs; full 25.4 mm pipe insulation (`165.1 mm` OD) modeled in solid geometry; 10 in-aisle heads protecting the 1530 mm `CAC-BC` roof.
- **Diagnostics (Reqs 1–6)**: Populated achieved clearances, overhead/under-floor splits, and elevation tiers in `Pset_DCM_*` property sets; placed **37 `BuswaySupport`** ceiling hangers at **≤ 1386.3 mm** centres (`≤ 1500 mm` max per `E-101`), **34 `CHWPipeSupport`** under-floor pedestals, and **24 explicit service drops/terminations** (`8 BuswayTapDrop`, `8 CableTrayTermination`, `8 CHWBranchTermination`), all 0.00 mm clash-free.