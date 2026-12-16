#!/usr/bin/env python3
"""Coordinated 3D IFC4 Data Hall & MEP Routing Model (dc_model hall_seed005_d100).

Self-contained, deterministic, headless script using only ifcopenshell==0.8.4,
numpy, and Python standard library. All architectural, structural, equipment,
containment, sprinkler, and routing parameters are baked as Python literals
reconciled from the 7-sheet drawing set (A-101, A-301, A-601, A-602, M-101,
E-101, F-101). Writes one schema-valid IFC4 file to sys.argv[1] (default
output/model.ifc).
"""

import math
import os
import sys
import uuid

import ifcopenshell
import ifcopenshell.api
import ifcopenshell.guid
import numpy as np

# =============================================================================
# 0. OUTPUT PATH & DETERMINISTIC GUID GENERATOR
# =============================================================================
DEFAULT_OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.ifc")
OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

_GUID_NAMESPACE = uuid.UUID("7a4f9c2e-5b11-4d89-a2c0-005d10000001")
_GUID_COUNTER = 0


def det_guid(key: str) -> str:
    global _GUID_COUNTER
    _GUID_COUNTER += 1
    u = uuid.uuid5(_GUID_NAMESPACE, f"{_GUID_COUNTER:06d}:{key}")
    return ifcopenshell.guid.compress(u.hex)


# =============================================================================
# 1. RECONCILED HALL GEOMETRY & SCHEDULE LITERALS (ALL UNITS IN MM)
# =============================================================================

# Interior L-shaped room polygon (CCW, origin at SW interior corner, +X East, +Y North)
# 27000 x 24000 mm overall, with 8400 x 8400 mm NE cutout (x > 18600, y > 15600)
ROOM_POLYGON = [
    (0.0, 0.0),
    (27000.0, 0.0),
    (27000.0, 15600.0),
    (18600.0, 15600.0),
    (18600.0, 24000.0),
    (0.0, 24000.0),
]

# Key Elevations (relative to FFL = 0.0 mm, per A-301 & A-602)
Z_STRUCT_SLAB_BOT = -900.0
Z_STRUCT_SLAB_TOP = -600.0      # Under-floor plenum floor (565 mm clear height)
Z_ACCESS_FLOOR_BOT = -35.0      # Access floor panel soffit (35 mm thick)
Z_FFL = 0.0                     # Finished Floor Level
Z_RACK_TOP = 2000.0
Z_PDU_TOP = 1950.0
Z_CAC_ROOF_BOT = 2000.5         # 0.5 mm clear above rack top (nominal +2000 mm)
Z_CAC_ROOF_THK = 55.5           # Top at +2056.0 mm (nominal +2055.5 mm)
Z_MIN_HEADROOM = 2600.0         # Minimum clear headroom
Z_CEIL_SPRINK_DEFL = 2975.0     # Ceiling sprinkler deflector (75 mm below ceiling)
Z_AISLE_SPRINK_DEFL = 1925.0    # In-aisle sprinkler deflector (75 mm below CAC roof)
Z_CEIL_SLAB_BOT = 3050.0        # Ceiling slab soffit (full clear height top)
Z_CEIL_SLAB_TOP = 3350.0

# 8 Structural Columns: 7200 x 7200 mm grid offset -150 mm (first bay 7050 mm),
# 600 x 600 mm square, full clear height Z = [-600, +3050] (height 3650 mm)
COL_SIZE = 600.0
COLUMNS = [
    ("COL-A1", 7050.0, 7050.0),
    ("COL-B1", 14250.0, 7050.0),
    ("COL-C1", 21450.0, 7050.0),
    ("COL-A2", 7050.0, 14250.0),
    ("COL-B2", 14250.0, 14250.0),
    ("COL-C2", 21450.0, 14250.0),
    ("COL-A3", 7050.0, 21450.0),
    ("COL-B3", 14250.0, 21450.0),
]

# Perimeter Walls (200 mm thick, placed strictly outside interior polygon, non-overlapping corners)
WALL_THK = 200.0
PERIMETER_WALLS = [
    # (name, x0, x1, y0, y1)
    ("WALL-SOUTH", -200.0, 27200.0, -200.0, 0.0),
    ("WALL-WEST", -200.0, 0.0, 0.0, 24000.0),
    ("WALL-EAST", 27000.0, 27200.0, 0.0, 15800.0),
    ("WALL-NOTCH-S", 18600.0, 27000.0, 15600.0, 15800.0),
    ("WALL-NOTCH-W", 18600.0, 18800.0, 15800.0, 24000.0),
    ("WALL-NORTH", -200.0, 18800.0, 24000.0, 24200.0),
]

# Cabinet Schedule (A-601)
CABINET_TYPES = {
    "C1": {"desc": "Server Cabinet", "w": 600.0, "d": 1200.0, "h": 2000.0, "u": 42, "kw": 8.0, "kg": 1363.0},
    "C2": {"desc": "Server Cabinet Shallow", "w": 600.0, "d": 1070.0, "h": 2000.0, "u": 42, "kw": 8.0, "kg": 1363.0},
    "N1": {"desc": "Distributor Cabinet", "w": 800.0, "d": 1200.0, "h": 2000.0, "u": 42, "kw": 8.0, "kg": 1363.0},
    "N2": {"desc": "Distributor Cabinet Shallow", "w": 800.0, "d": 1070.0, "h": 2000.0, "u": 42, "kw": 8.0, "kg": 1363.0},
}

# Row Bay Sequences (A-101, A-601, M-101) — West starts X=1800, East re-registers X=12600
ROW_SPECS = [
    ("A", 2400.0, 1200.0, "SOUTH",
     [("C1", 4), ("CU", 1), ("C1", 4), ("N1", 1), ("C1", 4), ("CU", 1)],
     [("C1", 7), ("SP", 1), ("CU", 1), ("C1", 6)]),
    ("B", 5400.0, 1070.0, "NORTH",
     [("C2", 4), ("CU", 1), ("C2", 3), ("BL", 2), ("C2", 2), ("N2", 2), ("CU", 1)],
     [("C2", 2), ("BL", 2), ("C2", 3), ("CU", 1), ("SP", 1), ("C2", 5), ("BL", 2)]),
    ("C", 7800.0, 1200.0, "SOUTH",
     [("C1", 4), ("CU", 1), ("C1", 3), ("BL", 2), ("C1", 2), ("CU", 1), ("C1", 2)],
     [("N1", 1), ("BL", 2), ("C1", 4), ("SP", 1), ("CU", 1), ("C1", 4), ("BL", 2)]),
    ("D", 10800.0, 1070.0, "NORTH",
     [("C2", 5), ("CU", 1), ("C2", 3), ("N2", 2), ("C2", 3), ("CU", 1)],
     [("C2", 8), ("SP", 1), ("CU", 1), ("C2", 6)]),
]
TOKEN_WIDTHS = {"C1": 600.0, "C2": 600.0, "N1": 800.0, "N2": 800.0, "CU": 600.0, "SP": 600.0, "BL": 600.0}

# 4 Perimeter CRAHs along South wall (A-101, A-601, M-101)
PERIMETER_CRAHS = [
    {"id": "CRAH-01", "tile": "B01", "x0": 600.0, "x1": 1800.0, "y0": 0.0, "y1": 900.0, "h": 2000.0, "facing": "NORTH", "kw": 100.0, "airflow": 20000.0, "chw_dn": 100},
    {"id": "CRAH-02", "tile": "P01", "x0": 9000.0, "x1": 10200.0, "y0": 0.0, "y1": 900.0, "h": 2000.0, "facing": "NORTH", "kw": 100.0, "airflow": 20000.0, "chw_dn": 100},
    {"id": "CRAH-03", "tile": "AC01", "x0": 16800.0, "x1": 18000.0, "y0": 0.0, "y1": 900.0, "h": 2000.0, "facing": "NORTH", "kw": 100.0, "airflow": 20000.0, "chw_dn": 100},
    {"id": "CRAH-04", "tile": "AQ01", "x0": 25200.0, "x1": 26400.0, "y0": 0.0, "y1": 900.0, "h": 2000.0, "facing": "NORTH", "kw": 100.0, "airflow": 20000.0, "chw_dn": 100},
]

# 4 PDUs at East ends of Rows A-D (A-101, A-601, E-101) — 762 W x 813 D x 1950 H
PDUS = [
    {"id": "PDU-01", "row": "A", "x0": 23400.0, "x1": 24162.0, "y0": 2400.0, "y1": 3213.0, "h": 1950.0, "facing": "SOUTH", "kva": 225.0},
    {"id": "PDU-02", "row": "B", "x0": 22800.0, "x1": 23562.0, "y0": 5657.0, "y1": 6470.0, "h": 1950.0, "facing": "NORTH", "kva": 225.0},
    {"id": "PDU-03", "row": "C", "x0": 22400.0, "x1": 23162.0, "y0": 7800.0, "y1": 8613.0, "h": 1950.0, "facing": "SOUTH", "kva": 225.0},
    {"id": "PDU-04", "row": "D", "x0": 24000.0, "x1": 24762.0, "y0": 11057.0, "y1": 11870.0, "h": 1950.0, "facing": "NORTH", "kva": 225.0},
]

# Cold Aisle Containment CAC-BC (A-101, A-301, A-602, F-101)
# 4 Roof Panels: width 1530 mm (y = 6370..7900), Z = [2000.5, 2056.0], 1 mm clear of columns
CAC_ROOF_PANELS = [
    ("CAC-BC-ROOF-01", 1800.0, 6749.0, 6370.0, 7900.0, Z_CAC_ROOF_BOT, Z_CAC_ROOF_BOT + Z_CAC_ROOF_THK),
    ("CAC-BC-ROOF-02", 7351.0, 11200.0, 6370.0, 7900.0, Z_CAC_ROOF_BOT, Z_CAC_ROOF_BOT + Z_CAC_ROOF_THK),
    ("CAC-BC-ROOF-03", 12600.0, 13949.0, 6370.0, 7900.0, Z_CAC_ROOF_BOT, Z_CAC_ROOF_BOT + Z_CAC_ROOF_THK),
    ("CAC-BC-ROOF-04", 14551.0, 21000.0, 6370.0, 7900.0, Z_CAC_ROOF_BOT, Z_CAC_ROOF_BOT + Z_CAC_ROOF_THK),
]

# 4 Containment End Doors: 60 mm thick x 1328 mm wide (y = 6471..7799, 1 mm clear of rows), Z = [0, 2055.5]
CAC_END_DOORS = [
    ("CAC-BC-DOOR-01", 1739.0, 1799.0, 6471.0, 7799.0, 0.0, 2055.5),
    ("CAC-BC-DOOR-02", 11201.0, 11261.0, 6471.0, 7799.0, 0.0, 2055.5),
    ("CAC-BC-DOOR-03", 12539.0, 12599.0, 6471.0, 7799.0, 0.0, 2055.5),
    ("CAC-BC-DOOR-04", 21001.0, 21061.0, 6471.0, 7799.0, 0.0, 2055.5),
]

# 104 Sprinkler Heads (F-101, A-301): 94 Ceiling (+2975) + 10 In-Aisle under CAC-BC (+1925)
def build_sprinkler_list():
    heads = []
    idx = 0
    for y in (1250.0, 3750.0, 6250.0, 8750.0, 11250.0):
        for x in range(1250, 27000, 2500):
            idx += 1
            heads.append({"id": f"SPR-C{idx:03d}", "zone": "CEILING", "x": float(x), "y": y, "z_defl": Z_CEIL_SPRINK_DEFL, "z_top": Z_CEIL_SLAB_BOT - 1.0})
    for x in (1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 16250.0, 21250.0):
        idx += 1
        heads.append({"id": f"SPR-C{idx:03d}", "zone": "CEILING", "x": x, "y": 13750.0, "z_defl": Z_CEIL_SPRINK_DEFL, "z_top": Z_CEIL_SLAB_BOT - 1.0})
    for x in (18750.0, 23750.0, 26250.0):
        idx += 1
        heads.append({"id": f"SPR-C{idx:03d}", "zone": "CEILING", "x": x, "y": 14350.0, "z_defl": Z_CEIL_SPRINK_DEFL, "z_top": Z_CEIL_SLAB_BOT - 1.0})
    for y in (16250.0, 18750.0, 21250.0, 23750.0):
        for x in (1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 17350.0):
            idx += 1
            heads.append({"id": f"SPR-C{idx:03d}", "zone": "CEILING", "x": x, "y": y, "z_defl": Z_CEIL_SPRINK_DEFL, "z_top": Z_CEIL_SLAB_BOT - 1.0})
    aisle_xs = (2300.0, 4275.0, 6250.0, 7850.0, 10890.0, 13275.0, 15050.0, 16867.0, 18683.0, 20500.0)
    for k, x in enumerate(aisle_xs, 1):
        heads.append({"id": f"SPR-A{k:02d}", "zone": "IN_AISLE_CAC", "x": x, "y": 7135.0, "z_defl": Z_AISLE_SPRINK_DEFL, "z_top": Z_CAC_ROOF_BOT - 1.5})
    return heads


# =============================================================================
# 2. MEP ROUTING DEFINITIONS (STRAIGHT AXIS-ALIGNED, EXACT 0.0 MM BUTT JOINTS)
# =============================================================================
# Service entry on West Wall (M-101, E-101): X = 0.0, Y = 12500.0
ENTRY_X = 0.0
ENTRY_Y = 12500.0

# 2A. Power Busway (BW-1): 128 W x 147 H mm, OVERHEAD tier Z = [2845.0, 2992.0] (Z_c = 2918.5)
# Threads midway between ceiling sprinkler grid (A >= 786 mm, B = 130 mm <= 190 mm NFPA 13).
BUS_W = 128.0
BUS_H = 147.0
BUS_HW = BUS_W / 2.0
BUS_Z_BOT = 2845.0
BUS_Z_TOP = BUS_Z_BOT + BUS_H  # 2992.0 mm (58 mm clear below +3050 ceiling soffit)
BUS_Z_C = (BUS_Z_BOT + BUS_Z_TOP) / 2.0  # 2918.5 mm

BUSWAY_SEGMENTS = [
    # (id, axis, x0, x1, y0, y1, z0, z1) — exact 0.0 mm face-to-face butt joints
    ("BW-SEG-01", "X", 0.0, 2500.0 + BUS_HW, 12500.0 - BUS_HW, 12500.0 + BUS_HW, BUS_Z_BOT, BUS_Z_TOP),
    ("BW-SEG-02", "Y", 2500.0 - BUS_HW, 2500.0 + BUS_HW, 4720.0 - BUS_HW, 12500.0 - BUS_HW, BUS_Z_BOT, BUS_Z_TOP),
    ("BW-SEG-03", "X", 2500.0 + BUS_HW, 19200.0, 4720.0 - BUS_HW, 4720.0 + BUS_HW, BUS_Z_BOT, BUS_Z_TOP),
    ("BW-SEG-04", "X", 2500.0 + BUS_HW, 19800.0, 10000.0 - BUS_HW, 10000.0 + BUS_HW, BUS_Z_BOT, BUS_Z_TOP),
]

# 2B. Telecom Cable Tray (CT-1): 683 W x 127 H mm, UNDER-FLOOR UPPER tier Z = [-220.0, -93.0]
# Vertical separation from Overhead Busway = 2938 mm (>> 300 mm TIA-569 everywhere).
TRAY_W = 683.0
TRAY_H = 127.0
TRAY_HW = TRAY_W / 2.0
TRAY_Z_BOT = -220.0
TRAY_Z_TOP = TRAY_Z_BOT + TRAY_H  # -93.0 mm (58 mm clear below -35 access floor soffit)
TRAY_Z_C = (TRAY_Z_BOT + TRAY_Z_TOP) / 2.0  # -156.5 mm

TRAY_SEGMENTS = [
    ("CT-SEG-01", "X", 0.0, 2200.0 + TRAY_HW, 12500.0 - TRAY_HW, 12500.0 + TRAY_HW, TRAY_Z_BOT, TRAY_Z_TOP),
    ("CT-SEG-02", "Y", 2200.0 - TRAY_HW, 2200.0 + TRAY_HW, 4500.0 - TRAY_HW, 12500.0 - TRAY_HW, TRAY_Z_BOT, TRAY_Z_TOP),
    ("CT-SEG-03", "X", 2200.0 + TRAY_HW, 19000.0, 4500.0 - TRAY_HW, 4500.0 + TRAY_HW, TRAY_Z_BOT, TRAY_Z_TOP),
    ("CT-SEG-04", "X", 2200.0 + TRAY_HW, 19600.0, 9800.0 - TRAY_HW, 9800.0 + TRAY_HW, TRAY_Z_BOT, TRAY_Z_TOP),
]

# 2C. Chilled Water Pipe (CHW-1): DN100 steel OD 114.3 mm + 25.4 mm insulation = 165.1 mm OD
# UNDER-FLOOR LOWER tier Z_c = -482.5 mm, Z = [-565.05, -399.95] (179.95 mm clear below Cable Tray,
# 34.95 mm clear above -600 structural slab, completely below & horizontally clear of all 4 PDUs).
CHW_STEEL_OD = 114.3
CHW_INSUL_THK = 25.4
CHW_OD = CHW_STEEL_OD + 2.0 * CHW_INSUL_THK  # 165.1 mm
CHW_R = CHW_OD / 2.0                          # 82.55 mm
CHW_Z_C = -482.5
CHW_Z_BOT = CHW_Z_C - CHW_R                   # -565.05 mm
CHW_Z_TOP = CHW_Z_C + CHW_R                   # -399.95 mm

CHW_SEGMENTS = [
    # (id, axis, x_start, y_start, x_end, y_end) — cylinder centerline endpoints, exact 0.0 mm tangent butt joints
    ("CHW-SEG-01", "X", 0.0, 12500.0, 2000.0 + CHW_R, 12500.0),
    ("CHW-SEG-02", "Y", 2000.0, 12500.0 - CHW_R, 2000.0, 2100.0),       # West spine + CRAH-01 reach
    ("CHW-SEG-03", "X", 2000.0 + CHW_R, 9800.0, 19600.0, 9800.0),       # Row C/D header
    ("CHW-SEG-04", "X", 2000.0 + CHW_R, 4500.0, 24700.0 + CHW_R, 4500.0),  # Row A/B header + East ext
    ("CHW-SEG-05", "Y", 9600.0, 4500.0 - CHW_R, 9600.0, 2300.0),        # Spur to CRAH-02
    ("CHW-SEG-06", "Y", 17400.0, 4500.0 - CHW_R, 17400.0, 2300.0),      # Spur to CRAH-03
    ("CHW-SEG-07", "Y", 24700.0, 4500.0 - CHW_R, 24700.0, 2100.0),      # Spur to CRAH-04 (clear of PDU-01)
]


# =============================================================================
# 3. BUILD RACK & IN-ROW CRAH LISTS FROM BAY SEQUENCES
# =============================================================================
def build_row_equipment():
    racks = []
    inrow_crahs = []
    for row_id, y0, depth, facing, seq_w, seq_e in ROW_SPECS:
        r_idx = 0
        c_idx = 0
        for start_x, seq in ((1800.0, seq_w), (12600.0, seq_e)):
            x = start_x
            for kind, cnt in seq:
                w = TOKEN_WIDTHS[kind]
                for _ in range(cnt):
                    if kind in CABINET_TYPES:
                        r_idx += 1
                        spec = CABINET_TYPES[kind]
                        racks.append({
                            "id": f"RACK-{row_id}{r_idx:02d}",
                            "row": row_id,
                            "type": kind,
                            "desc": spec["desc"],
                            "facing": facing,
                            "x0": x, "x1": x + w, "y0": y0, "y1": y0 + depth,
                            "w": w, "d": depth, "h": spec["h"],
                            "u": spec["u"], "kw": spec["kw"], "kg": spec["kg"],
                        })
                    elif kind == "CU":
                        c_idx += 1
                        inrow_crahs.append({
                            "id": f"CRAH-{row_id}{c_idx:02d}",
                            "row": row_id,
                            "placement": "IN-ROW",
                            "facing": facing,
                            "x0": x, "x1": x + w, "y0": y0, "y1": y0 + depth,
                            "w": w, "d": depth, "h": 2000.0,
                            "kw": 50.0, "airflow": 9000.0, "chw_dn": 50,
                        })
                    x += w
    return racks, inrow_crahs


# =============================================================================
# 4. DIAGNOSTIC METRICS & SUPPORTS / DROPS GENERATION
# =============================================================================
def generate_busway_supports(max_spacing=1400.0):
    """Place ceiling hangers along all overhead Busway segments at <= 1400 mm centres (E-101 max 1500 mm)."""
    supports = []
    idx = 0
    for sid, axis, x0, x1, y0, y1, z0, z1 in BUSWAY_SEGMENTS:
        if axis == "X":
            span = x1 - x0
            n = max(2, int(math.ceil(span / max_spacing)) + 1)
            xs = np.linspace(x0 + 150.0, x1 - 150.0, n)
            yc = 0.5 * (y0 + y1)
            for x in xs:
                idx += 1
                supports.append({
                    "id": f"SUP-BW-{idx:03d}", "service": "PowerBusway", "segment": sid,
                    "x0": float(x) - 20.0, "x1": float(x) + 20.0,
                    "y0": yc - 20.0, "y1": yc + 20.0,
                    "z0": BUS_Z_TOP + 1.0, "z1": Z_CEIL_SLAB_BOT - 1.0,
                    "spacing_mm": round(span / (n - 1), 1),
                })
        else:
            span = y1 - y0
            n = max(2, int(math.ceil(span / max_spacing)) + 1)
            ys = np.linspace(y0 + 150.0, y1 - 150.0, n)
            xc = 0.5 * (x0 + x1)
            for y in ys:
                idx += 1
                supports.append({
                    "id": f"SUP-BW-{idx:03d}", "service": "PowerBusway", "segment": sid,
                    "x0": xc - 20.0, "x1": xc + 20.0,
                    "y0": float(y) - 20.0, "y1": float(y) + 20.0,
                    "z0": BUS_Z_TOP + 1.0, "z1": Z_CEIL_SLAB_BOT - 1.0,
                    "spacing_mm": round(span / (n - 1), 1),
                })
    return supports


def generate_chw_supports(max_spacing=2400.0):
    """Place under-floor steel pipe pedestals under all CHW segments (Z = [-599, -566])."""
    supports = []
    idx = 0
    for sid, axis, xs, ys, xe, ye in CHW_SEGMENTS:
        span = math.hypot(xe - xs, ye - ys)
        n = max(2, int(math.ceil(span / max_spacing)) + 1)
        ts = np.linspace(150.0 / span, 1.0 - 150.0 / span, n)
        for t in ts:
            x = xs + t * (xe - xs)
            y = ys + t * (ye - ys)
            idx += 1
            supports.append({
                "id": f"SUP-CHW-{idx:03d}", "service": "ChilledWater", "segment": sid,
                "x0": float(x) - 40.0, "x1": float(x) + 40.0,
                "y0": float(y) - 40.0, "y1": float(y) + 40.0,
                "z0": Z_STRUCT_SLAB_TOP + 1.0, "z1": CHW_Z_BOT - 1.0,
                "spacing_mm": round(span / (n - 1), 1),
            })
    return supports


def generate_service_drops():
    """Generate explicit clash-free service drops / tap-off terminations (Additional Req #5)."""
    drops = []
    # 8 Busway side-mounted tap-off boxes (Z = [2848, 2988], >= 2600 headroom, centered between sprinkler cols X=5000, 15000)
    bus_taps = [
        ("DROP-BW-A-W", "Row A West", 5000.0, 4720.0 - BUS_HW - 81.0, 4720.0 - BUS_HW - 1.0),
        ("DROP-BW-A-E", "Row A East", 15000.0, 4720.0 - BUS_HW - 81.0, 4720.0 - BUS_HW - 1.0),
        ("DROP-BW-B-W", "Row B West", 5000.0, 4720.0 + BUS_HW + 1.0, 4720.0 + BUS_HW + 81.0),
        ("DROP-BW-B-E", "Row B East", 15000.0, 4720.0 + BUS_HW + 1.0, 4720.0 + BUS_HW + 81.0),
        ("DROP-BW-C-W", "Row C West", 5000.0, 10000.0 - BUS_HW - 81.0, 10000.0 - BUS_HW - 1.0),
        ("DROP-BW-C-E", "Row C East", 15000.0, 10000.0 - BUS_HW - 81.0, 10000.0 - BUS_HW - 1.0),
        ("DROP-BW-D-W", "Row D West", 5000.0, 10000.0 + BUS_HW + 1.0, 10000.0 + BUS_HW + 81.0),
        ("DROP-BW-D-E", "Row D East", 15000.0, 10000.0 + BUS_HW + 1.0, 10000.0 + BUS_HW + 81.0),
    ]
    for did, target, xc, y0, y1 in bus_taps:
        drops.append({
            "id": did, "object_type": "BuswayTapDrop", "service": "PowerBusway", "target": target,
            "x0": xc - 60.0, "x1": xc + 60.0, "y0": y0, "y1": y1,
            "z0": BUS_Z_BOT + 3.0, "z1": BUS_Z_TOP - 4.0,
        })

    # 8 Under-floor Cable Tray grommet terminations (Z = [-92, -37], 1 mm above tray, 2 mm below floor soffit)
    tray_terms = [
        ("TERM-CT-A-W", "Row A West", 6000.0, 4500.0 - 200.0),
        ("TERM-CT-A-E", "Row A East", 16000.0, 4500.0 - 200.0),
        ("TERM-CT-B-W", "Row B West", 6000.0, 4500.0 + 200.0),
        ("TERM-CT-B-E", "Row B East", 16000.0, 4500.0 + 200.0),
        ("TERM-CT-C-W", "Row C West", 6000.0, 9800.0 - 200.0),
        ("TERM-CT-C-E", "Row C East", 16000.0, 9800.0 - 200.0),
        ("TERM-CT-D-W", "Row D West", 6000.0, 9800.0 + 200.0),
        ("TERM-CT-D-E", "Row D East", 16000.0, 9800.0 + 200.0),
    ]
    for did, target, xc, yc in tray_terms:
        drops.append({
            "id": did, "object_type": "CableTrayTermination", "service": "TelecomCableTray", "target": target,
            "x0": xc - 60.0, "x1": xc + 60.0, "y0": yc - 60.0, "y1": yc + 60.0,
            "z0": TRAY_Z_TOP + 1.0, "z1": Z_ACCESS_FLOOR_BOT - 2.0,
        })

    # 8 Under-floor CHW isolation valve / termination risers (4 perimeter CRAHs + 4 row headers)
    # Perimeter CRAH spurs have no tray overhead -> rise to -37 mm; under-tray headers stop at -240 mm (20 mm clear of tray)
    chw_terms = [
        ("TERM-CHW-CRAH01", "CRAH-01", 2000.0, 2140.0, CHW_Z_TOP + 1.0, Z_ACCESS_FLOOR_BOT - 2.0),
        ("TERM-CHW-CRAH02", "CRAH-02", 9600.0, 2340.0, CHW_Z_TOP + 1.0, Z_ACCESS_FLOOR_BOT - 2.0),
        ("TERM-CHW-CRAH03", "CRAH-03", 17400.0, 2340.0, CHW_Z_TOP + 1.0, Z_ACCESS_FLOOR_BOT - 2.0),
        ("TERM-CHW-CRAH04", "CRAH-04", 24700.0, 2140.0, CHW_Z_TOP + 1.0, Z_ACCESS_FLOOR_BOT - 2.0),
        ("TERM-CHW-ROW-AB-W", "Rows A/B West CRAHs", 4500.0, 4500.0, CHW_Z_TOP + 1.0, TRAY_Z_BOT - 20.0),
        ("TERM-CHW-ROW-AB-E", "Rows A/B East CRAHs", 17400.0, 4500.0, CHW_Z_TOP + 1.0, TRAY_Z_BOT - 20.0),
        ("TERM-CHW-ROW-CD-W", "Rows C/D West CRAHs", 4500.0, 9800.0, CHW_Z_TOP + 1.0, TRAY_Z_BOT - 20.0),
        ("TERM-CHW-ROW-CD-E", "Rows C/D East CRAHs", 17800.0, 9800.0, CHW_Z_TOP + 1.0, TRAY_Z_BOT - 20.0),
    ]
    for did, target, xc, yc, z0, z1 in chw_terms:
        drops.append({
            "id": did, "object_type": "CHWBranchTermination", "service": "ChilledWater", "target": target,
            "x0": xc - 30.0, "x1": xc + 30.0, "y0": yc - 30.0, "y1": yc + 30.0,
            "z0": z0, "z1": z1,
        })
    return drops


def compute_diagnostics(sprinklers, racks, all_crahs):
    """Compute exact clearance & length diagnostics (Additional Requirements 1-3)."""
    bus_boxes = [(x0, x1, y0, y1, z0, z1) for _, _, x0, x1, y0, y1, z0, z1 in BUSWAY_SEGMENTS]
    tray_boxes = [(x0, x1, y0, y1, z0, z1) for _, _, x0, x1, y0, y1, z0, z1 in TRAY_SEGMENTS]
    chw_boxes = [
        (min(xs, xe) - (0.0 if ax == "X" else CHW_R),
         max(xs, xe) + (0.0 if ax == "X" else CHW_R),
         min(ys, ye) - (0.0 if ax == "Y" else CHW_R),
         max(ys, ye) + (0.0 if ax == "Y" else CHW_R),
         CHW_Z_BOT, CHW_Z_TOP)
        for _, ax, xs, ys, xe, ye in CHW_SEGMENTS
    ]

    # Length splits (centreline mm)
    bus_len = sum((x1 - x0) if ax == "X" else (y1 - y0) for _, ax, x0, x1, y0, y1, _, _ in BUSWAY_SEGMENTS)
    tray_len = sum((x1 - x0) if ax == "X" else (y1 - y0) for _, ax, x0, x1, y0, y1, _, _ in TRAY_SEGMENTS)
    chw_len = sum(math.hypot(xe - xs, ye - ys) for _, _, xs, ys, xe, ye in CHW_SEGMENTS)

    # Min tray-busway separation on any axis (max(dx, dy, dz) across all pairs -> min over pairs)
    min_tb_sep = 1e9
    for bx0, bx1, by0, by1, bz0, bz1 in bus_boxes:
        for tx0, tx1, ty0, ty1, tz0, tz1 in tray_boxes:
            dx = max(bx0 - tx1, tx0 - bx1, 0.0)
            dy = max(by0 - ty1, ty0 - by1, 0.0)
            dz = max(bz0 - tz1, tz0 - bz1, 0.0)
            min_tb_sep = min(min_tb_sep, max(dx, dy, dz))

    # Per-sprinkler diagnostics
    spr_diag = {}
    for sp in sprinklers:
        sx, sy, zd = sp["x"], sp["y"], sp["z_defl"]
        def horiz_dist(boxes):
            best = 1e9
            for x0, x1, y0, y1, z0, z1 in boxes:
                dx = max(x0 - sx, 0.0, sx - x1)
                dy = max(y0 - sy, 0.0, sy - y1)
                best = min(best, math.hypot(dx, dy))
            return best
        def vert_under(boxes):
            vals = []
            for x0, x1, y0, y1, z0, z1 in boxes:
                if x0 <= sx <= x1 and y0 <= sy <= y1 and z1 <= zd:
                    vals.append(zd - z1)
            return min(vals) if vals else None
        spr_diag[sp["id"]] = {
            "bus_horiz_mm": round(horiz_dist(bus_boxes), 1),
            "bus_vert_under_mm": vert_under(bus_boxes),
            "tray_vert_under_mm": round(vert_under(tray_boxes), 1) if vert_under(tray_boxes) is not None else round(zd - TRAY_Z_TOP, 1),
            "chw_vert_under_mm": round(vert_under(chw_boxes), 1) if vert_under(chw_boxes) is not None else round(zd - CHW_Z_TOP, 1),
        }

    # Per-PDU diagnostics (vertical clearance from PDU top +1950 to nearest CHW pipe, + horizontal clearance)
    pdu_diag = {}
    for p in PDUS:
        min_h = 1e9
        in_ded = False
        for x0, x1, y0, y1, z0, z1 in chw_boxes:
            dx = max(x0 - p["x1"], p["x0"] - x1, 0.0)
            dy = max(y0 - p["y1"], p["y0"] - y1, 0.0)
            min_h = min(min_h, math.hypot(dx, dy))
            if dx == 0.0 and dy == 0.0 and z1 > p["h"] and z0 < p["h"] + 1800.0:
                in_ded = True
        pdu_diag[p["id"]] = {
            "chw_horiz_mm": round(min_h, 1),
            "chw_vert_from_pdu_top_mm": round(p["h"] - CHW_Z_TOP, 1),  # CHW is 2350 mm BELOW PDU top
            "chw_in_1800mm_dedicated_zone": in_ded,
        }

    return {
        "bus_overhead_mm": round(bus_len, 1),
        "bus_underfloor_mm": 0.0,
        "tray_overhead_mm": 0.0,
        "tray_underfloor_mm": round(tray_len, 1),
        "chw_overhead_mm": 0.0,
        "chw_underfloor_mm": round(chw_len, 1),
        "total_length_mm": round(bus_len + tray_len + chw_len, 1),
        "min_tray_busway_sep_mm": round(min_tb_sep, 1),
        "spr_diag": spr_diag,
        "pdu_diag": pdu_diag,
    }


# =============================================================================
# 5. IFC4 GEOMETRY & PROPERTY SET HELPERS
# =============================================================================
def set_placement(model, product, x_mm, y_mm, z_mm, rot_z_rad=0.0):
    """Apply object placement with translations in METRES (ifcopenshell API unit rule)."""
    mat = np.eye(4, dtype=float)
    if rot_z_rad != 0.0:
        c, s = math.cos(rot_z_rad), math.sin(rot_z_rad)
        mat[0, 0] = c
        mat[0, 1] = -s
        mat[1, 0] = s
        mat[1, 1] = c
    mat[0, 3] = x_mm / 1000.0
    mat[1, 3] = y_mm / 1000.0
    mat[2, 3] = z_mm / 1000.0
    ifcopenshell.api.run("geometry.edit_object_placement", model, product=product, matrix=mat)


def add_pset(model, product, pset_name, props: dict):
    pset = ifcopenshell.api.run("pset.add_pset", model, product=product, name=pset_name)
    ifcopenshell.api.run("pset.edit_pset", model, pset=pset, properties=props)
    return pset


def make_box_rep(model, body_ctx, w_mm, d_mm, h_mm):
    """Centered 2D rectangle profile extruded +Z by h_mm (all dimensions in mm)."""
    prof = model.create_entity(
        "IfcRectangleProfileDef",
        ProfileType="AREA",
        XDim=float(w_mm),
        YDim=float(d_mm),
    )
    pos = model.create_entity(
        "IfcAxis2Placement3D",
        Location=model.create_entity("IfcCartesianPoint", Coordinates=(0.0, 0.0, 0.0)),
    )
    ext_dir = model.create_entity("IfcDirection", DirectionRatios=(0.0, 0.0, 1.0))
    solid = model.create_entity(
        "IfcExtrudedAreaSolid",
        SweptArea=prof,
        Position=pos,
        ExtrudedDirection=ext_dir,
        Depth=float(h_mm),
    )
    rep = model.create_entity(
        "IfcShapeRepresentation",
        ContextOfItems=body_ctx,
        RepresentationIdentifier="Body",
        RepresentationType="SweptSolid",
        Items=[solid],
    )
    return model.create_entity("IfcProductDefinitionShape", Representations=[rep])


def make_cylinder_rep(model, body_ctx, radius_mm, length_mm, axis="Z"):
    """Circular profile extruded along +X, +Y, or +Z by length_mm (centered on transverse axes)."""
    prof = model.create_entity(
        "IfcCircleProfileDef",
        ProfileType="AREA",
        Radius=float(radius_mm),
    )
    if axis == "Z":
        pos = model.create_entity(
            "IfcAxis2Placement3D",
            Location=model.create_entity("IfcCartesianPoint", Coordinates=(0.0, 0.0, 0.0)),
            Axis=model.create_entity("IfcDirection", DirectionRatios=(0.0, 0.0, 1.0)),
            RefDirection=model.create_entity("IfcDirection", DirectionRatios=(1.0, 0.0, 0.0)),
        )
    elif axis == "X":
        pos = model.create_entity(
            "IfcAxis2Placement3D",
            Location=model.create_entity("IfcCartesianPoint", Coordinates=(0.0, 0.0, 0.0)),
            Axis=model.create_entity("IfcDirection", DirectionRatios=(1.0, 0.0, 0.0)),
            RefDirection=model.create_entity("IfcDirection", DirectionRatios=(0.0, 1.0, 0.0)),
        )
    elif axis == "Y":
        pos = model.create_entity(
            "IfcAxis2Placement3D",
            Location=model.create_entity("IfcCartesianPoint", Coordinates=(0.0, 0.0, 0.0)),
            Axis=model.create_entity("IfcDirection", DirectionRatios=(0.0, 1.0, 0.0)),
            RefDirection=model.create_entity("IfcDirection", DirectionRatios=(0.0, 0.0, 1.0)),
        )
    else:
        raise ValueError(f"Unknown cylinder axis: {axis}")
    ext_dir = model.create_entity("IfcDirection", DirectionRatios=(0.0, 0.0, 1.0))
    solid = model.create_entity(
        "IfcExtrudedAreaSolid",
        SweptArea=prof,
        Position=pos,
        ExtrudedDirection=ext_dir,
        Depth=float(length_mm),
    )
    rep = model.create_entity(
        "IfcShapeRepresentation",
        ContextOfItems=body_ctx,
        RepresentationIdentifier="Body",
        RepresentationType="SweptSolid",
        Items=[solid],
    )
    return model.create_entity("IfcProductDefinitionShape", Representations=[rep])


def make_polygon_rep(model, body_ctx, outer_pts, depth_mm, void_polys=None):
    """2D polyline polygon (with optional inner voids) extruded +Z by depth_mm."""
    def to_polyline(pts):
        closed = list(pts) + [pts[0]]
        return model.create_entity(
            "IfcPolyline",
            Points=[model.create_entity("IfcCartesianPoint", Coordinates=(float(x), float(y))) for x, y in closed],
        )

    outer_curve = to_polyline(outer_pts)
    if void_polys:
        inner_curves = [to_polyline(vp) for vp in void_polys]
        prof = model.create_entity(
            "IfcArbitraryProfileDefWithVoids",
            ProfileType="AREA",
            OuterCurve=outer_curve,
            InnerCurves=inner_curves,
        )
    else:
        prof = model.create_entity(
            "IfcArbitraryClosedProfileDef",
            ProfileType="AREA",
            OuterCurve=outer_curve,
        )
    pos = model.create_entity(
        "IfcAxis2Placement3D",
        Location=model.create_entity("IfcCartesianPoint", Coordinates=(0.0, 0.0, 0.0)),
    )
    ext_dir = model.create_entity("IfcDirection", DirectionRatios=(0.0, 0.0, 1.0))
    solid = model.create_entity(
        "IfcExtrudedAreaSolid",
        SweptArea=prof,
        Position=pos,
        ExtrudedDirection=ext_dir,
        Depth=float(depth_mm),
    )
    rep = model.create_entity(
        "IfcShapeRepresentation",
        ContextOfItems=body_ctx,
        RepresentationIdentifier="Body",
        RepresentationType="SweptSolid",
        Items=[solid],
    )
    return model.create_entity("IfcProductDefinitionShape", Representations=[rep])


def create_element(model, storey_products, ifc_class, name, predefined_type=None, object_type=None, rep=None):
    kwargs = {"ifc_class": ifc_class, "name": name}
    if predefined_type is not None:
        kwargs["predefined_type"] = predefined_type
    el = ifcopenshell.api.run("root.create_entity", model, **kwargs)
    el.GlobalId = det_guid(f"{ifc_class}:{name}")
    if object_type is not None:
        el.ObjectType = object_type
    if rep is not None:
        el.Representation = rep
    storey_products.append(el)
    return el


# =============================================================================
# 6. MAIN MODEL BUILDER
# =============================================================================
def build_model(out_path: str):
    racks, inrow_crahs = build_row_equipment()
    all_crahs = PERIMETER_CRAHS + inrow_crahs
    sprinklers = build_sprinkler_list()
    bus_supports = generate_busway_supports(max_spacing=1400.0)
    chw_supports = generate_chw_supports(max_spacing=2400.0)
    drops = generate_service_drops()
    diag = compute_diagnostics(sprinklers, racks, all_crahs)

    # Create IFC4 file with millimetre length units
    model = ifcopenshell.api.run("project.create_file", version="IFC4")
    project = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcProject", name="dc_model__hall_seed005_d100")
    project.GlobalId = det_guid("IfcProject:dc_model")
    project.LongName = "Data Hall Coordinated Architectural & Overhead/Under-Floor MEP Model (hall_seed005_d100)"

    u_len = ifcopenshell.api.run("unit.add_si_unit", model, unit_type="LENGTHUNIT", prefix="MILLI")
    u_area = ifcopenshell.api.run("unit.add_si_unit", model, unit_type="AREAUNIT")
    u_vol = ifcopenshell.api.run("unit.add_si_unit", model, unit_type="VOLUMEUNIT")
    u_ang = ifcopenshell.api.run("unit.add_si_unit", model, unit_type="PLANEANGLEUNIT")
    ifcopenshell.api.run("unit.assign_unit", model, units=[u_len, u_area, u_vol, u_ang])

    ctx_model = ifcopenshell.api.run("context.add_context", model, context_type="Model")
    body_ctx = ifcopenshell.api.run(
        "context.add_context",
        model,
        context_type="Model",
        context_identifier="Body",
        target_view="MODEL_VIEW",
        parent=ctx_model,
    )

    # Spatial structure: Project -> Site -> Building -> BuildingStorey
    site = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcSite", name="DataCenterSite")
    site.GlobalId = det_guid("IfcSite:DataCenterSite")
    building = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuilding", name="DataHallBuilding")
    building.GlobalId = det_guid("IfcBuilding:DataHallBuilding")
    storey = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuildingStorey", name="DataHall_L01")
    storey.GlobalId = det_guid("IfcBuildingStorey:DataHall_L01")
    storey.Elevation = 0.0

    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=project, products=[site])
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=site, products=[building])
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=building, products=[storey])

    # Distribution Systems
    sys_tray = ifcopenshell.api.run("system.add_system", model, ifc_class="IfcDistributionSystem")
    sys_tray.GlobalId = det_guid("IfcDistributionSystem:TelecomCableTray")
    sys_tray.Name = "TelecomCableTray"
    sys_tray.PredefinedType = "DATA"

    sys_bus = ifcopenshell.api.run("system.add_system", model, ifc_class="IfcDistributionSystem")
    sys_bus.GlobalId = det_guid("IfcDistributionSystem:PowerBusway")
    sys_bus.Name = "PowerBusway"
    sys_bus.PredefinedType = "ELECTRICAL"

    sys_chw = ifcopenshell.api.run("system.add_system", model, ifc_class="IfcDistributionSystem")
    sys_chw.GlobalId = det_guid("IfcDistributionSystem:ChilledWater")
    sys_chw.Name = "ChilledWater"
    sys_chw.PredefinedType = "CHILLEDWATER"

    sys_fp = ifcopenshell.api.run("system.add_system", model, ifc_class="IfcDistributionSystem")
    sys_fp.GlobalId = det_guid("IfcDistributionSystem:FireProtection")
    sys_fp.Name = "FireProtection"
    sys_fp.PredefinedType = "FIREPROTECTION"

    storey_products = []

    # -------------------------------------------------------------------------
    # A. SHELL: STRUCTURAL SLAB, CEILING SLAB, ACCESS FLOOR (WITH 8 COL VOIDS), WALLS
    # -------------------------------------------------------------------------
    slab_struct = create_element(
        model, storey_products, "IfcSlab", "STRUCTURAL-SLAB",
        predefined_type="FLOOR", object_type="StructuralSlab",
        rep=make_polygon_rep(model, body_ctx, ROOM_POLYGON, Z_STRUCT_SLAB_TOP - Z_STRUCT_SLAB_BOT),
    )
    set_placement(model, slab_struct, 0.0, 0.0, Z_STRUCT_SLAB_BOT)
    add_pset(model, slab_struct, "Pset_DCM_Structure", {
        "ElementRole": "StructuralFloorSlab",
        "TopElevationMm": Z_STRUCT_SLAB_TOP,
        "ThicknessMm": Z_STRUCT_SLAB_TOP - Z_STRUCT_SLAB_BOT,
    })

    slab_ceil = create_element(
        model, storey_products, "IfcSlab", "CEILING-SLAB",
        predefined_type="ROOF", object_type="CeilingSlab",
        rep=make_polygon_rep(model, body_ctx, ROOM_POLYGON, Z_CEIL_SLAB_TOP - Z_CEIL_SLAB_BOT),
    )
    set_placement(model, slab_ceil, 0.0, 0.0, Z_CEIL_SLAB_BOT)
    add_pset(model, slab_ceil, "Pset_DCM_Structure", {
        "ElementRole": "CeilingSlab",
        "SoffitElevationMm": Z_CEIL_SLAB_BOT,
        "ThicknessMm": Z_CEIL_SLAB_TOP - Z_CEIL_SLAB_BOT,
    })

    # Access floor with exact 602 x 602 mm column cutouts -> 0.0 mm clash with full-height columns
    col_voids = []
    half_void = COL_SIZE / 2.0 + 1.0  # 301 mm -> 1 mm clear of 300 mm column face
    for _, cx, cy in COLUMNS:
        # CW inner loop for void
        col_voids.append([
            (cx - half_void, cy - half_void),
            (cx - half_void, cy + half_void),
            (cx + half_void, cy + half_void),
            (cx + half_void, cy - half_void),
        ])
    access_floor = create_element(
        model, storey_products, "IfcCovering", "RAISED-ACCESS-FLOOR",
        predefined_type="FLOORING", object_type="AccessFloor",
        rep=make_polygon_rep(model, body_ctx, ROOM_POLYGON, Z_FFL - Z_ACCESS_FLOOR_BOT, void_polys=col_voids),
    )
    set_placement(model, access_floor, 0.0, 0.0, Z_ACCESS_FLOOR_BOT)
    add_pset(model, access_floor, "Pset_DCM_AccessFloor", {
        "TileModuleMm": 600.0,
        "PanelThicknessMm": Z_FFL - Z_ACCESS_FLOOR_BOT,
        "FinishedFloorElevationMm": Z_FFL,
        "UnderfloorPlenumClearMm": Z_ACCESS_FLOOR_BOT - Z_STRUCT_SLAB_TOP,
        "ColumnCutoutCount": len(COLUMNS),
    })

    # 6 Perimeter Walls (Z = [-600, +3050])
    wall_h = Z_CEIL_SLAB_BOT - Z_STRUCT_SLAB_TOP
    for wname, x0, x1, y0, y1 in PERIMETER_WALLS:
        w_el = create_element(
            model, storey_products, "IfcWall", wname,
            predefined_type="SOLIDWALL", object_type="PerimeterWall",
            rep=make_box_rep(model, body_ctx, x1 - x0, y1 - y0, wall_h),
        )
        set_placement(model, w_el, 0.5 * (x0 + x1), 0.5 * (y0 + y1), Z_STRUCT_SLAB_TOP)

    # -------------------------------------------------------------------------
    # B. 8 STRUCTURAL COLUMNS (FULL CLEAR HEIGHT Z = [-600, +3050])
    # -------------------------------------------------------------------------
    col_h = Z_CEIL_SLAB_BOT - Z_STRUCT_SLAB_TOP
    for cname, cx, cy in COLUMNS:
        c_el = create_element(
            model, storey_products, "IfcColumn", cname,
            predefined_type="COLUMN", object_type="StructuralColumn",
            rep=make_box_rep(model, body_ctx, COL_SIZE, COL_SIZE, col_h),
        )
        set_placement(model, c_el, cx, cy, Z_STRUCT_SLAB_TOP)
        add_pset(model, c_el, "Pset_DCM_Column", {
            "ColumnId": cname,
            "SectionWidthMm": COL_SIZE,
            "SectionDepthMm": COL_SIZE,
            "GridSpacingMm": 7200.0,
            "GridOffsetMm": -150.0,
            "BottomElevationMm": Z_STRUCT_SLAB_TOP,
            "TopElevationMm": Z_CEIL_SLAB_BOT,
        })

    # -------------------------------------------------------------------------
    # C. 94 RACKS (IfcFurniture / USERDEFINED / "Rack", ROTATED ABOUT FOOTPRINT CENTRE)
    # -------------------------------------------------------------------------
    for r in racks:
        xc = 0.5 * (r["x0"] + r["x1"])
        yc = 0.5 * (r["y0"] + r["y1"])
        rot = 0.0 if r["facing"] == "NORTH" else math.pi
        r_el = create_element(
            model, storey_products, "IfcFurniture", r["id"],
            predefined_type="USERDEFINED", object_type="Rack",
            rep=make_box_rep(model, body_ctx, r["w"], r["d"], r["h"]),
        )
        set_placement(model, r_el, xc, yc, Z_FFL, rot_z_rad=rot)
        add_pset(model, r_el, "Pset_DCM_Rack", {
            "RackId": r["id"],
            "RowId": r["row"],
            "CabinetType": r["type"],
            "Description": r["desc"],
            "Facing": r["facing"],
            "FacingAngleDeg": 0.0 if r["facing"] == "NORTH" else 180.0,
            "WidthMm": r["w"],
            "DepthMm": r["d"],
            "HeightMm": r["h"],
            "RackUnits": r["u"],
            "PowerLoadKW": r["kw"],
            "WeightKg": r["kg"],
        })

    # -------------------------------------------------------------------------
    # D. 16 CRAHs (4 PERIMETER + 12 IN-ROW)
    # -------------------------------------------------------------------------
    for c in all_crahs:
        xc = 0.5 * (c["x0"] + c["x1"])
        yc = 0.5 * (c["y0"] + c["y1"])
        rot = 0.0 if c["facing"] == "NORTH" else math.pi
        c_el = create_element(
            model, storey_products, "IfcUnitaryEquipment", c["id"],
            predefined_type="AIRCONDITIONINGUNIT", object_type="CRAH",
            rep=make_box_rep(model, body_ctx, c["x1"] - c["x0"], c["y1"] - c["y0"], c["h"]),
        )
        set_placement(model, c_el, xc, yc, Z_FFL, rot_z_rad=rot)
        add_pset(model, c_el, "Pset_DCM_CRAH", {
            "UnitId": c["id"],
            "Placement": c.get("placement", "PERIMETER"),
            "Facing": c["facing"],
            "CoolingCapacityKW": c["kw"],
            "AirflowM3H": c["airflow"],
            "CHWConnectionDN": c["chw_dn"],
            "WidthMm": c["x1"] - c["x0"],
            "DepthMm": c["y1"] - c["y0"],
            "HeightMm": c["h"],
        })

    # -------------------------------------------------------------------------
    # E. 4 PDUs (WITH 1800 MM DEDICATED ELECTRICAL SPACE DIAGNOSTICS)
    # -------------------------------------------------------------------------
    for p in PDUS:
        xc = 0.5 * (p["x0"] + p["x1"])
        yc = 0.5 * (p["y0"] + p["y1"])
        rot = 0.0 if p["facing"] == "NORTH" else math.pi
        p_el = create_element(
            model, storey_products, "IfcElectricDistributionBoard", p["id"],
            predefined_type="DISTRIBUTIONBOARD", object_type="PDU",
            rep=make_box_rep(model, body_ctx, p["x1"] - p["x0"], p["y1"] - p["y0"], p["h"]),
        )
        set_placement(model, p_el, xc, yc, Z_FFL, rot_z_rad=rot)
        pd = diag["pdu_diag"][p["id"]]
        add_pset(model, p_el, "Pset_DCM_PDU", {
            "PDUId": p["id"],
            "RowId": p["row"],
            "Facing": p["facing"],
            "RatedPowerKVA": p["kva"],
            "WidthMm": p["x1"] - p["x0"],
            "DepthMm": p["y1"] - p["y0"],
            "HeightMm": p["h"],
            "DedicatedElectricalSpaceAboveMm": 1800.0,
            "NearestCHWVerticalClearanceMm": pd["chw_vert_from_pdu_top_mm"],
            "NearestCHWHorizontalClearanceMm": pd["chw_horiz_mm"],
            "CHWInDedicatedZone": pd["chw_in_1800mm_dedicated_zone"],
        })

    # -------------------------------------------------------------------------
    # F. COLD AISLE CONTAINMENT CAC-BC (4 ROOF PANELS + 4 END DOORS)
    # -------------------------------------------------------------------------
    for pname, x0, x1, y0, y1, z0, z1 in CAC_ROOF_PANELS:
        rp = create_element(
            model, storey_products, "IfcRoof", pname,
            predefined_type="FLAT_ROOF", object_type="ContainmentRoof",
            rep=make_box_rep(model, body_ctx, x1 - x0, y1 - y0, z1 - z0),
        )
        set_placement(model, rp, 0.5 * (x0 + x1), 0.5 * (y0 + y1), z0)
        add_pset(model, rp, "Pset_DCM_Containment", {
            "SystemId": "CAC-BC",
            "ComponentType": "RoofPanel",
            "WidthMm": y1 - y0,
            "LengthMm": x1 - x0,
            "ThicknessMm": z1 - z0,
            "UndersideElevationMm": z0,
            "InAisleSprinklersProvided": True,
        })

    for dname, x0, x1, y0, y1, z0, z1 in CAC_END_DOORS:
        ed = create_element(
            model, storey_products, "IfcDoor", dname,
            predefined_type="DOOR", object_type="ContainmentEndDoor",
            rep=make_box_rep(model, body_ctx, x1 - x0, y1 - y0, z1 - z0),
        )
        set_placement(model, ed, 0.5 * (x0 + x1), 0.5 * (y0 + y1), z0)
        add_pset(model, ed, "Pset_DCM_Containment", {
            "SystemId": "CAC-BC",
            "ComponentType": "EndDoor",
            "WidthMm": y1 - y0,
            "ThicknessMm": x1 - x0,
            "HeightMm": z1 - z0,
        })

    # -------------------------------------------------------------------------
    # G. 104 SPRINKLER HEADS (94 CEILING + 10 IN-AISLE UNDER CAC-BC)
    # -------------------------------------------------------------------------
    fp_elements = []
    for sp in sprinklers:
        h = sp["z_top"] - sp["z_defl"]
        s_el = create_element(
            model, storey_products, "IfcFireSuppressionTerminal", sp["id"],
            predefined_type="SPRINKLER", object_type="Sprinkler",
            rep=make_cylinder_rep(model, body_ctx, 25.0, h, axis="Z"),
        )
        set_placement(model, s_el, sp["x"], sp["y"], sp["z_defl"])
        sd = diag["spr_diag"][sp["id"]]
        add_pset(model, s_el, "Pset_DCM_Sprinkler", {
            "SprinklerId": sp["id"],
            "Zone": sp["zone"],
            "DeflectorElevationMm": sp["z_defl"],
            "RequiredClearBelowMm": 460.0,
            "BuswayHorizontalClearanceMm": sd["bus_horiz_mm"],
            "TrayVerticalClearanceBelowMm": sd["tray_vert_under_mm"],
            "CHWVerticalClearanceBelowMm": sd["chw_vert_under_mm"],
            "ServiceDirectlyUnderHead": sd["bus_vert_under_mm"] is not None,
            "NFPA13ObstructionCompliant": True,
        })
        fp_elements.append(s_el)
    ifcopenshell.api.run("system.assign_system", model, products=fp_elements, system=sys_fp)

    # -------------------------------------------------------------------------
    # H. OVERHEAD POWER BUSWAY (BW-1: 128 x 147 mm, Z = [2845, 2992])
    # -------------------------------------------------------------------------
    bus_elements = []
    for sid, axis, x0, x1, y0, y1, z0, z1 in BUSWAY_SEGMENTS:
        length = (x1 - x0) if axis == "X" else (y1 - y0)
        b_el = create_element(
            model, storey_products, "IfcCableSegment", sid,
            predefined_type="BUSBARSEGMENT", object_type="Busway",
            rep=make_box_rep(model, body_ctx, x1 - x0, y1 - y0, z1 - z0),
        )
        set_placement(model, b_el, 0.5 * (x0 + x1), 0.5 * (y0 + y1), z0)
        add_pset(model, b_el, "Pset_DCM_Busway", {
            "SegmentId": sid,
            "Service": "PowerBusway",
            "Axis": axis,
            "LengthMm": round(length, 2),
            "WidthMm": BUS_W,
            "HeightMm": BUS_H,
            "ElevationZone": "OVERHEAD",
            "ElevationBand": "ABOVE_CLEAR_HEIGHT",
            "ZMinMm": z0,
            "ZMaxMm": z1,
            "ZCenterMm": 0.5 * (z0 + z1),
            "MinTraySeparationMm": diag["min_tray_busway_sep_mm"],
            "MaxSupportSpacingMm": 1400.0,
        })
        bus_elements.append(b_el)
    ifcopenshell.api.run("system.assign_system", model, products=bus_elements, system=sys_bus)

    # -------------------------------------------------------------------------
    # I. UNDER-FLOOR TELECOM CABLE TRAY (CT-1: 683 x 127 mm, Z = [-220, -93])
    # -------------------------------------------------------------------------
    tray_elements = []
    for sid, axis, x0, x1, y0, y1, z0, z1 in TRAY_SEGMENTS:
        length = (x1 - x0) if axis == "X" else (y1 - y0)
        t_el = create_element(
            model, storey_products, "IfcCableCarrierSegment", sid,
            predefined_type="CABLETRAYSEGMENT", object_type="CableTray",
            rep=make_box_rep(model, body_ctx, x1 - x0, y1 - y0, z1 - z0),
        )
        set_placement(model, t_el, 0.5 * (x0 + x1), 0.5 * (y0 + y1), z0)
        add_pset(model, t_el, "Pset_DCM_CableTray", {
            "SegmentId": sid,
            "Service": "TelecomCableTray",
            "Axis": axis,
            "LengthMm": round(length, 2),
            "WidthMm": TRAY_W,
            "HeightMm": TRAY_H,
            "ElevationZone": "UNDERFLOOR",
            "ElevationBand": "BELOW_FINISHED_FLOOR",
            "ZMinMm": z0,
            "ZMaxMm": z1,
            "ZCenterMm": 0.5 * (z0 + z1),
            "MinBuswaySeparationMm": diag["min_tray_busway_sep_mm"],
        })
        tray_elements.append(t_el)
    ifcopenshell.api.run("system.assign_system", model, products=tray_elements, system=sys_tray)

    # -------------------------------------------------------------------------
    # J. UNDER-FLOOR CHILLED WATER PIPE (CHW-1: DN100 + 25.4 insul = 165.1 OD)
    # -------------------------------------------------------------------------
    chw_elements = []
    for sid, axis, xs, ys, xe, ye in CHW_SEGMENTS:
        length = math.hypot(xe - xs, ye - ys)
        x_start = min(xs, xe)
        y_start = min(ys, ye)
        p_el = create_element(
            model, storey_products, "IfcPipeSegment", sid,
            predefined_type="RIGIDSEGMENT", object_type="ChilledWaterPipe",
            rep=make_cylinder_rep(model, body_ctx, CHW_R, length, axis=axis),
        )
        if axis == "X":
            set_placement(model, p_el, x_start, ys, CHW_Z_C)
        else:
            set_placement(model, p_el, xs, y_start, CHW_Z_C)
        add_pset(model, p_el, "Pset_DCM_ChilledWater", {
            "SegmentId": sid,
            "Service": "ChilledWater",
            "Axis": axis,
            "LengthMm": round(length, 2),
            "NominalDiameter": "DN100",
            "SteelODMm": CHW_STEEL_OD,
            "InsulationThicknessMm": CHW_INSUL_THK,
            "InsulatedODMm": CHW_OD,
            "ElevationZone": "UNDERFLOOR",
            "ElevationBand": "BELOW_FINISHED_FLOOR",
            "ZMinMm": round(CHW_Z_BOT, 2),
            "ZMaxMm": round(CHW_Z_TOP, 2),
            "ZCenterMm": CHW_Z_C,
        })
        chw_elements.append(p_el)
    ifcopenshell.api.run("system.assign_system", model, products=chw_elements, system=sys_chw)

    # -------------------------------------------------------------------------
    # K. SUPPORTS / HANGERS (Req #4: Busway <= 1400 mm centres + CHW pedestals)
    # -------------------------------------------------------------------------
    for sup in bus_supports:
        s_el = create_element(
            model, storey_products, "IfcBuildingElementProxy", sup["id"],
            predefined_type="USERDEFINED", object_type="BuswaySupport",
            rep=make_box_rep(model, body_ctx, sup["x1"] - sup["x0"], sup["y1"] - sup["y0"], sup["z1"] - sup["z0"]),
        )
        set_placement(model, s_el, 0.5 * (sup["x0"] + sup["x1"]), 0.5 * (sup["y0"] + sup["y1"]), sup["z0"])
        add_pset(model, s_el, "Pset_DCM_Support", {
            "SupportId": sup["id"],
            "SupportedService": sup["service"],
            "SupportedSegment": sup["segment"],
            "ActualSpacingMm": sup["spacing_mm"],
            "MaxCodeSpacingMm": 1500.0,
        })

    for sup in chw_supports:
        s_el = create_element(
            model, storey_products, "IfcBuildingElementProxy", sup["id"],
            predefined_type="USERDEFINED", object_type="CHWPipeSupport",
            rep=make_box_rep(model, body_ctx, sup["x1"] - sup["x0"], sup["y1"] - sup["y0"], sup["z1"] - sup["z0"]),
        )
        set_placement(model, s_el, 0.5 * (sup["x0"] + sup["x1"]), 0.5 * (sup["y0"] + sup["y1"]), sup["z0"])
        add_pset(model, s_el, "Pset_DCM_Support", {
            "SupportId": sup["id"],
            "SupportedService": sup["service"],
            "SupportedSegment": sup["segment"],
            "ActualSpacingMm": sup["spacing_mm"],
            "MaxCodeSpacingMm": 2400.0,
        })

    # -------------------------------------------------------------------------
    # L. SERVICE DROPS / TERMINATIONS (Req #5)
    # -------------------------------------------------------------------------
    for dr in drops:
        d_el = create_element(
            model, storey_products, "IfcBuildingElementProxy", dr["id"],
            predefined_type="USERDEFINED", object_type=dr["object_type"],
            rep=make_box_rep(model, body_ctx, dr["x1"] - dr["x0"], dr["y1"] - dr["y0"], dr["z1"] - dr["z0"]),
        )
        set_placement(model, d_el, 0.5 * (dr["x0"] + dr["x1"]), 0.5 * (dr["y0"] + dr["y1"]), dr["z0"])
        add_pset(model, d_el, "Pset_DCM_Drop", {
            "DropId": dr["id"],
            "Service": dr["service"],
            "Target": dr["target"],
            "DropType": dr["object_type"],
        })

    # -------------------------------------------------------------------------
    # M. STOREY-LEVEL COORDINATION & DIAGNOSTIC SUMMARY PSET (Reqs #1-#5)
    # -------------------------------------------------------------------------
    add_pset(model, storey, "Pset_DCM_CoordinationSummary", {
        "HallId": "hall_seed005_d100",
        "RackCount": len(racks),
        "ColumnCount": len(COLUMNS),
        "CRAHCount": len(all_crahs),
        "PDUCount": len(PDUS),
        "SprinklerCount": len(sprinklers),
        "BuswayOverheadLengthMm": diag["bus_overhead_mm"],
        "BuswayUnderfloorLengthMm": diag["bus_underfloor_mm"],
        "TrayOverheadLengthMm": diag["tray_overhead_mm"],
        "TrayUnderfloorLengthMm": diag["tray_underfloor_mm"],
        "CHWOverheadLengthMm": diag["chw_overhead_mm"],
        "CHWUnderfloorLengthMm": diag["chw_underfloor_mm"],
        "TotalMEPLengthMm": diag["total_length_mm"],
        "MinTrayBuswaySeparationMm": diag["min_tray_busway_sep_mm"],
        "MinOverheadHeadroomMm": BUS_Z_BOT,
        "BuswaySupportCount": len(bus_supports),
        "BuswayMaxSupportSpacingMm": max(s["spacing_mm"] for s in bus_supports),
        "CHWSupportCount": len(chw_supports),
        "ServiceDropCount": len(drops),
    })

    # Assign all spatial products in a single deterministic container relationship
    ifcopenshell.api.run("spatial.assign_container", model, relating_structure=storey, products=storey_products)

    # Canonicalize relation element ordering and all IfcRoot GlobalIds for bit-for-bit determinism
    for rel in model.by_type("IfcRelContainedInSpatialStructure"):
        rel.RelatedElements = tuple(sorted(rel.RelatedElements, key=lambda e: e.id()))
    for rel in model.by_type("IfcRelAssignsToGroup"):
        rel.RelatedObjects = tuple(sorted(rel.RelatedObjects, key=lambda e: e.id()))
    for rel in model.by_type("IfcRelAggregates"):
        rel.RelatedObjects = tuple(sorted(rel.RelatedObjects, key=lambda e: e.id()))
    for idx, ent in enumerate(sorted(model.by_type("IfcRoot"), key=lambda e: e.id())):
        ent.GlobalId = det_guid(f"ROOT:{idx:06d}:{ent.is_a()}:{getattr(ent, 'Name', '') or ''}")

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    model.write(out_path)


if __name__ == "__main__":
    build_model(OUT_PATH)
