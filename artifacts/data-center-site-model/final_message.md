Delivered the complete IFC4 BIM model for the phased data-center campus (`p6_002`) at **`submission/model.ifc`** (166 STEP entities, 175 lines, 11,255 bytes).

### Site & Building Massing Summary

All seven program structures are modeled as `IfcBuilding` entities aggregated under `IfcSite` (`SITE_p6_002`) with extruded-solid (`Body`/`SweptSolid`) geometry in SI metres (`IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.)`), aggregated `IfcBuildingStorey` entities, and complete `DCD_Layout` property sets:

| Building | Type | Phase | Footprint (`[x0, x1] × [y0, y1]`, m) | Area (`m²`) | Aspect | Z-Range (`m`) | Storeys (Elev., m) | GFA (`m²`) |
|---|---|---:|---|---:|---:|---|---:|---:|
| `DH_P1` | `data_hall` | 1 | `[178, 247] × [177, 243]` | 4,554 | 1.05 | `[0.0, 10.0]` | 2 (`0.0`, `5.0`) | 9,108 |
| `DH_P2` | `data_hall` | 2 | `[78, 158] × [192, 250]` | 4,640 | 1.38 | `[0.0, 10.0]` | 2 (`0.0`, `5.0`) | 9,280 |
| `SUB` | `substation` | 1 | `[261, 301] × [177, 205]` | 1,120 | 1.43 | `[0.0, 5.0]` | 1 (`0.0`) | 1,120 |
| `GEN` | `generator_yard` | 1 | `[278, 301] × [236, 261]` | 575 | 1.09 | `[0.0, 3.5]` | 1 (`0.0`) | 575 |
| `CTP` | `cooling_plant` | 1 | `[189, 247] × [246, 261]` | 870 | 3.87 | `[0.0, 3.5]` | 1 (`0.0`) | 870 |
| `BRM` | `berm` | 1 | `[260, 301] × [226, 234]` | 328 | — | `[0.0, 9.0]` | 1 (`0.0`) | 328 |
| `RET` | `stormwater_retention` | 1 | `[25, 95] × [20, 55]` | 2,450 | 2.00 | `[-0.3, 0.0]` | 1 (`0.0`) | 2,450 |

### Networks & Connectivity (`DCD_Networks` on `IfcSite`)

- **Road network (`width_m: 6.0`)**: Single continuous tree entering at the south frontage `(180.0, 0.0)` and traversing the upland corridor between `WET1` and `WET2` via exact shared junction endpoints: `road_p1_entry` (172.0 m), `road_p1_east` (123.0 m), `road_p1_gen` (28.0 m), `road_p1_ctp` (32.0 m) in Phase 1 (total **355.0 m**), plus `road_p2_dh2` (35.15 m) in Phase 2 (full total **390.15 m**).
- **MV power network (`width_m: 0.0`)**: Routed from POI `(320.0, 195.0)` through an exact shared bus vertex `(260.0, 191.0)` 1.0 m outside `SUB` without intersecting any building footprint: `mv_util` (100.0 m) and `mv_p1` (24.0 m) in Phase 1 (total **124.0 m**), plus `mv_p2` (147.0 m) in Phase 2 (full total **271.0 m**).
- **Connectivity graph**: Includes all 7 building IDs plus `GATE` and `UTILITY`, with typed `utility_feed`, `power_feed`, and `vehicle_access` edges referencing their realizing network IDs.

### Verification Summary (Independent STEP/IFC4 Re-Parse & 17-Constraint Audit)

- **IFC4 / Geometry / Semantic Gates**: Verified valid STEP ISO-10303-21 syntax, `FILE_SCHEMA(('IFC4'))`, single `IfcProject` with SI `METRE` length unit, `Body` subcontext, unique 22-char IFC GUIDs, zero dangling references, zero `BoundingBox` representations, exact attribute counts, positive-volume CCW extruded solids, valid storey elevations (`0.0` ground, `5.0 m` floor-to-floor ∈ `[3.2, 5.5] m`), exact `HeightM` / `GrossFloorAreaM2` agreement, and `IFCTEXT` serialization of `DCD_Networks.json`.
- **Phase 1 Standalone**:
  - Min setback: **19.0 m** (≥ 18 m); coverage: **7.95%** (≤ 15.1%); hazard separation (`GEN`): **31.0 m** (≥ 28 m).
  - Min wetland clearance: buildings **17.0 m** (≥ 8 m), roads **12.0 m** (edge ≥ 9.0 m > 8 m).
  - Max apparatus access distance: **15.0 m** (≤ 18 m); stormwater retention: **2,450 m²** (≥ 1,130.1 m² required).
  - Cumulative noise: **36.28 dB(A)** at `R1`, **36.62 dB(A)** at `R2` (≤ 42.35 dB(A)); `GEN` fully screened from `R1` (`DH_P1`) and `R2` (`BRM`/`DH_P1`) with **+5.51 m** minimum vertical clearance across all corners and centroid.
  - Phase 1 weighted cost: `124.0 + 0.3 × 355.0 =` **230.50** (≤ 314.0 cap).
- **Full Build-Out (Phase 1 + Phase 2)**:
  - Min setback: **19.0 m** (≥ 18 m); coverage: **13.12%** (≤ 15.1%); hazard separation (`GEN`): **31.0 m** (≥ 28 m).
  - Min wetland clearance: buildings **15.9 m** (≥ 8 m), roads **12.0 m**; max apparatus access: **15.0 m** (≤ 18 m).
  - Stormwater retention: **2,450 m²** (≥ 1,702.5 m² required); max height: **10.0 m** (≤ 13.8 m).
  - Cumulative noise: **36.67 dB(A)** at `R1`, **36.87 dB(A)** at `R2` (≤ 42.35 dB(A)); visual screening margin **+5.51 m**.
  - Full weighted objective cost: `271.0 + 0.3 × 390.15 =` **388.05** (≤ 473.0 cap; below reference cost 454.7).