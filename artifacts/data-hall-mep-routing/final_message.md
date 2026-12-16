### Deliverables
- **`output/solution.py`** — Self-contained, deterministic Python script (stdlib + `ifcopenshell==0.8.4` + `numpy` only; no runtime dependency on `input/*.png` or CWD) that builds the coordinated IFC4 model and writes to `sys.argv[1]` (default `output/model.ifc`) in ~2.6 s.
- **`output/model.ifc`** — Generated IFC4 coordination model (`407 KB`, millimetre length units, 2D extruded profiles, deterministic `GlobalId`s across all 985 `IfcRoot` entities).
- **`output/reconciliation.json`** — Machine-readable drawing reconciliation log documenting every dimension, datum, clearance, spacing, and schedule item extracted from `A-101`, `A-301`, `A-601`, `A-602`, `M-101`, `E-101`, and `F-101` and how each was applied.

### Coordination Background Rebuilt from Drawing Set
- **Hall Envelope & Datums**: `27000 × 21000 mm` clear interior (`X=0..27000`, `Y=0..21000`), `600 × 600 mm` access floor grid (`35 mm` panel at `Z=-35..0` with `IfcOpeningElement` voids around columns), structural slab top at `-900 mm` (`845 mm` net under-floor plenum `-900..-55 mm` per `A-301`), ceiling soffit at `+3600 mm`, minimum clear height `+2600 mm`.
- **Equipment & Structure**:
  - **6 Structural Columns** (`600 × 600 mm`, full height `-900..+3600 mm` on `8400 × 8400 mm` grid).
  - **128 Cabinets** (`119 × C1 600×1200×2000`, `9 × N1 800×1200×2000` across Rows A–F, `IfcFurniture`/`USERDEFINED`/`"Rack"` with footprint-centre facing rotations and `Pset_DCM_Rack`).
  - **22 CRAHs** (`18` in-row `CU` units + `4` perimeter units `CRAH-01..04` along South wall, `IfcUnitaryEquipment`/`AIRHANDLER` with `Pset_DCM_CRAH`).
  - **6 PDUs** (`762 × 813 × 1959 mm`, `IfcElectricDistributionBoard`/`DISTRIBUTIONBOARD` with `Pset_DCM_PDU`).
  - **Cold-Aisle Containment (`CAC-BC`, `CAC-DE`)**: `4` roof panels (`8400 × 1400 × 55.5 mm`, `Z=2000..2055.5`) and `8` flush end doors (`60 × 1200 × 2055.5 mm`).
  - **79 Sprinkler Heads** (`63` ceiling heads on `3000 × 3000 mm` grid at `+3574.6 mm` with the two column-relocated heads at `(16437, 16500)` and `(25500, 16437)` + `16` under-containment in-aisle heads at `+1974.6 mm`).

### MEP Routing & Mechanical Verification Results
All three services originate at the West wall service entry `(0, 9900)` and use a shared 3-hot-aisle spine (`Y = 4500, 9900, 15300`) with zero-overlap flush junctions:

| Service | Spec / Profile | Elevation / Zone | Segments | Length (m) |
|---|---|---|---:|---:|
| **Telecom Cable Tray** (`CT-1`) | `603 × 127 mm` | Under-floor (`Zc = -180 mm`, `-243.5..-116.5`) | 5 | 59.75 |
| **Power Busway** (`BW-1`) | `128 × 147 mm` | Overhead (`Zc = +2700 mm`, `+2626.5..+2773.5`) | 5 (+ 45 supports) | 60.22 |
| **Chilled Water** (`CHW-1`) | DN100 (`165.1 mm` insulated OD) | Under-floor (`Zc = -550 mm`, `-632.55..-467.45`) | 8 | 74.82 |
| **Combined Total** | — | — | **18 (+ 45 supports)** | **194.79** |

- **Schema Gate**: `ifcopenshell.validate(..., express_rules=True)` → **0 issues**.
- **Clash Gate**: **0 hard clashes (`> 2.0 mm`)** across all solid elements (`0.000 mm` maximum pairwise overlap).
- **Connectivity & Coverage Gate**: 1 connected component per service reaching `(0, 9900)` (`0.00 mm` gap); every row A–F served `≥ 85.2%` by span (`≥ 82.6%` by cabinet count) within `1500 mm` (`≤ 2500 mm`); CHW reaches all 22 CRAHs including all 4 perimeter units within `1819.7 mm` 2D (`2390.4 mm` 3D, `≤ 2500 mm`).
- **Code Compliance & Diagnostics**: Minimum overhead height `2606.5 mm` (`≥ 2600 mm`); minimum vertical clearance below ceiling sprinkler deflectors `801.1 mm` (`≥ 460 mm` and clear of the `450 mm` NFPA 13 obstruction band); minimum Tray–Busway separation `2743.0 mm` (`≥ 300 mm`); `0` CHW pipes in the `1800 mm` dedicated electrical space above any PDU (`2426.6 mm` vertical separation from PDU top to CHW top); 45 busway hanger supports spaced `≤ 1400 mm` (`≤ 1500 mm` max).