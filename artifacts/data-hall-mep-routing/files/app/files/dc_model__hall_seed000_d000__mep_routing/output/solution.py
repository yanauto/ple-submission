#!/usr/bin/env python3
"""
Coordinated IFC4 BIM generator for data hall `hall_seed000_d000`.

Rebuilds the full architectural/structural/MEP coordination background from the
seven-sheet drawing set (A-101, A-301, A-601, A-602, M-101, E-101, F-101) and
routes Telecom Cable Tray (CT-1), Power Busway (BW-1), and Chilled Water (CHW-1)
clash-free, code-compliant, and length-optimized.

Usage:
    python3 output/solution.py [output_ifc_path]
Default output path: output/model.ifc
"""

import hashlib
import math
import os
import sys
import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.guid


# =============================================================================
# 1. DRAWING-EXTRACTED LITERALS (A-101, A-301, A-601, A-602, M-101, E-101, F-101)
# =============================================================================

# Hall interior dimensions and vertical datums (mm, FFL = 0.0)
HALL_W = 27000.0
HALL_D = 21000.0
WALL_THK = 200.0
SLAB_TOP_Z = -900.0
SLAB_THK = 200.0
ACCESS_FLOOR_THK = 35.0
ACCESS_FLOOR_CLEAR_UNDER = 20.0  # A-301 Detail 2 & Note 3: net plenum -900..-55 (845 mm)
CEILING_SOFFIT_Z = 3600.0
CEILING_THK = 200.0
MIN_HEADROOM_Z = 2600.0
SPRINKLER_CEIL_DEFLECTOR_Z = 3574.6  # 3600 - 25.4 mm (A-301: 25.4 below soffit; A-602: +3575)
SPRINKLER_STANDOFF = 460.0
TILE_PITCH = 600.0

# Structural columns: 600 x 600 mm on 8400 x 8400 mm grid (A-101, A-301 Note 4, F-101)
COL_SIZE = 600.0
COLUMNS = [
    ("Col-A1", "A-1", 8400.0, 8400.0),
    ("Col-B1", "B-1", 16800.0, 8400.0),
    ("Col-C1", "C-1", 25200.0, 8400.0),
    ("Col-A2", "A-2", 8400.0, 16800.0),
    ("Col-B2", "B-2", 16800.0, 16800.0),
    ("Col-C2", "C-2", 25200.0, 16800.0),
]

# Cabinet row sequences (A-601 Table 1 + A-101/M-101 verified)
# West half starts at X=1800 (Tile D), East half starts at X=11400 (Tile T)
# Bay types: C1=600 Server, N1=800 Network, CU=600 In-Row CRAH, SP=600 Spare, COL=600 Structural gap
BAY_WIDTHS = {"C1": 600.0, "N1": 800.0, "CU": 600.0, "SP": 600.0, "COL": 600.0}
CABINET_DEPTH = 1200.0
CABINET_HEIGHT = 2000.0

ROW_SPECS = [
    ("A", 2400.0, "SOUTH",
     [("C1", 4), ("CU", 1), ("C1", 3), ("N1", 1), ("C1", 3), ("CU", 1)],
     [("C1", 6), ("SP", 1), ("CU", 1), ("C1", 5)]),
    ("B", 5400.0, "NORTH",
     [("C1", 4), ("CU", 1), ("C1", 5), ("N1", 2), ("CU", 1)],
     [("C1", 7), ("SP", 1), ("CU", 1), ("C1", 5)]),
    ("C", 7800.0, "SOUTH",
     [("C1", 3), ("CU", 1), ("C1", 6), ("COL", 2), ("CU", 1)],
     [("N1", 1), ("C1", 4), ("CU", 1), ("SP", 1), ("C1", 1), ("COL", 2), ("C1", 3)]),
    ("D", 10800.0, "NORTH",
     [("C1", 4), ("CU", 1), ("C1", 3), ("N1", 2), ("C1", 2), ("CU", 1)],
     [("C1", 7), ("SP", 1), ("CU", 1), ("C1", 5)]),
    ("E", 13200.0, "SOUTH",
     [("C1", 4), ("CU", 1), ("C1", 5), ("N1", 1), ("C1", 1), ("CU", 1)],
     [("C1", 6), ("SP", 1), ("CU", 1), ("C1", 5)]),
    ("F", 16200.0, "NORTH",
     [("C1", 4), ("CU", 1), ("C1", 5), ("COL", 2), ("CU", 1)],
     [("N1", 2), ("C1", 5), ("SP", 1), ("COL", 1), ("CU", 1), ("C1", 4)]),
]

# Perimeter CRAHs (A-601 Table 2 & M-101): SW corners on South wall, 1200 x 900 x 2000, NORTH facing
PERIMETER_CRAHS = [
    ("CRAH-01", "B01", 600.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
    ("CRAH-02", "P01", 9000.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
    ("CRAH-03", "AC01", 16800.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
    ("CRAH-04", "AQ01", 25200.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
]

# PDUs (A-601 Table 3 & E-101): 762 x 813 x 1959, 1800 mm east of row end, flush with row front
PDUS = [
    ("PDU-01", "A", 21000.0, 2400.0, 762.0, 813.0, 1959.0, "SOUTH"),
    ("PDU-02", "B", 21600.0, 5787.0, 762.0, 813.0, 1959.0, "NORTH"),
    ("PDU-03", "C", 21200.0, 7800.0, 762.0, 813.0, 1959.0, "SOUTH"),
    ("PDU-04", "D", 21600.0, 11187.0, 762.0, 813.0, 1959.0, "NORTH"),
    ("PDU-05", "E", 21000.0, 13200.0, 762.0, 813.0, 1959.0, "SOUTH"),
    ("PDU-06", "F", 22000.0, 16587.0, 762.0, 813.0, 1959.0, "NORTH"),
]

# Cold-Aisle Containment (A-602 Table 1 & A-101/F-101):
# Two contained cold aisles (CAC-BC at Yc=7200, CAC-DE at Yc=12600)
# Each has 2 roof panels (X=1800..10200 and 11400..19800; W=1400; THK=55.5; Z=2000..2055.5)
# and 4 end doors (60 x 1200 x 2055.5, flush outside roof ends with zero overlap)
CAC_ROOF_W = 1400.0
CAC_ROOF_THK = 55.5
CAC_ROOF_Z0 = 2000.0
CAC_DOOR_THK = 60.0
CAC_DOOR_W = 1200.0
CAC_DOOR_H = 2055.5
CAC_AISLES = [
    ("CAC-BC", "Rows B / C", 7200.0),
    ("CAC-DE", "Rows D / E", 12600.0),
]
CAC_ROOF_SPANS = [
    ("W", 1800.0, 10200.0),
    ("E", 11400.0, 19800.0),
]
CAC_DOOR_XS = [
    ("W1", 1740.0, 1800.0),
    ("W2", 10200.0, 10260.0),
    ("E1", 11340.0, 11400.0),
    ("E2", 19800.0, 19860.0),
]

# Sprinklers (F-101 & A-301):
# 63 ceiling heads on 3000 x 3000 mm grid (1500..25500 x 1500..19500)
# Two heads relocated to clear structural columns Col-B2 (16800,16800) & Col-C2 (25200,16800):
#   (16500, 16500) -> (16437.0, 16500.0)
#   (25500, 16500) -> (25500.0, 16437.0)
# 16 in-aisle heads under containment roofs at Z_deflector = 1974.6 mm (2000 - 25.4)
SPRINKLER_OD = 50.0
SPRINKLER_H = 25.4
SPRINKLER_RELOCATIONS = {
    (16500, 16500): (16437.0, 16500.0),
    (25500, 16500): (25500.0, 16437.0),
}
IN_AISLE_SPRINKLER_XS = [
    2300.0, 4766.7, 7233.3, 9700.0,
    11900.0, 14366.7, 16833.3, 19300.0,
]

# Service Entry (M-101 & E-101): West wall at (X=0.0, Y=9900.0)
SERVICE_ENTRY_X = 0.0
SERVICE_ENTRY_Y = 9900.0

# MEP Pathway Section Sizes (A-602 Table 2, M-101 Note 4, E-101 Notes 4-5)
TRAY_W = 603.0
TRAY_H = 127.0
BUSWAY_W = 128.0
BUSWAY_H = 147.0
CHW_PIPE_OD = 114.3
CHW_INSUL_THK = 25.4
CHW_OUTER_OD = CHW_PIPE_OD + 2.0 * CHW_INSUL_THK  # 165.1 mm

# Tier elevations (centreline Z in mm relative to FFL = 0)
BUSWAY_Z = 2700.0  # Overhead: 2626.5..2773.5 (>=2600 headroom; 801.1 mm below +3574.6 deflectors)
TRAY_Z = -180.0    # Under-floor plenum: -243.5..-116.5 (clear of -55 under-panel & -900 slab)
CHW_Z = -550.0     # Under-floor plenum: -632.55..-467.45 (224 mm below tray, 267.45 mm above slab)

# Routing spine & branch coordinates (mm)
TRUNK_X = 1450.0   # Inside West Service Strip (0..1800), clear of all racks & columns
AISLE_AB_Y = 4500.0   # Hot aisle A-B centerline (1500 mm to Row A & Row B)
AISLE_CD_Y = 9900.0   # Hot aisle C-D centerline (1500 mm to Row C & Row D; matches entry!)
AISLE_EF_Y = 15300.0  # Hot aisle E-F centerline (1500 mm to Row E & Row F)
BRANCH_AB_XEND = 17150.0
BRANCH_CD_XEND = 17150.0
BRANCH_EF_XEND = 18150.0
CHW_PERIM_STUB_Y = 2250.0  # 1800 mm 2D (2375 mm 3D) from perimeter CRAH centroids at Y=450
CHW_CRAH04_X = 25200.0     # 1897 mm 2D (2450 mm 3D) from CRAH-04 (25800, 450), clear of PDUs/cols


# =============================================================================
# 2. DETERMINISTIC HELPERS & IFC GEOMETRY BUILDERS
# =============================================================================

def det_guid(key: str) -> str:
    """Generate a deterministic IFC GlobalId from a unique string key."""
    digest = hashlib.md5(f"dc_model:hall_seed000_d000:{key}".encode("utf-8")).hexdigest()
    return ifcopenshell.guid.compress(digest)


def create_entity(model, ifc_class: str, name: str, key: str,
                  predefined_type=None, object_type=None):
    kwargs = {"ifc_class": ifc_class, "name": name}
    if predefined_type is not None:
        kwargs["predefined_type"] = predefined_type
    ent = ifcopenshell.api.run("root.create_entity", model, **kwargs)
    ent.GlobalId = det_guid(key)
    if object_type is not None:
        ent.ObjectType = object_type
    return ent


def add_pset(model, product, pset_name: str, props: dict):
    pset = ifcopenshell.api.run("pset.add_pset", model, product=product, name=pset_name)
    pset.GlobalId = det_guid(f"pset:{product.GlobalId}:{pset_name}")
    ifcopenshell.api.run("pset.edit_pset", model, pset=pset, properties=props)
    return pset


def set_placement_mm(model, product, tx_mm: float, ty_mm: float, tz_mm: float,
                     rot_3x3=None):
    """Set object placement. Converts mm translations to METRES for ifcopenshell API."""
    M = np.eye(4, dtype=float)
    if rot_3x3 is not None:
        M[:3, :3] = rot_3x3
    M[0, 3] = tx_mm / 1000.0
    M[1, 3] = ty_mm / 1000.0
    M[2, 3] = tz_mm / 1000.0
    ifcopenshell.api.run("geometry.edit_object_placement", model, product=product, matrix=M)


def rot_z(deg: float) -> np.ndarray:
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    return np.array([
        [c, -s, 0.0],
        [s,  c, 0.0],
        [0.0, 0.0, 1.0],
    ], dtype=float)


def facing_angle_deg(facing: str) -> float:
    """Front face is local +Y: NORTH (+Y) = 0 deg, SOUTH (-Y) = 180 deg."""
    return {"NORTH": 0.0, "SOUTH": 180.0, "EAST": -90.0, "WEST": 90.0}[facing]


def make_rect_solid(model, body_ctx, xdim_mm: float, ydim_mm: float, height_mm: float):
    """Create a centered 2D rectangle extruded along local +Z (all mm)."""
    prof = model.createIfcRectangleProfileDef("AREA", None, None, float(xdim_mm), float(ydim_mm))
    direction = model.createIfcDirection((0.0, 0.0, 1.0))
    solid = model.createIfcExtrudedAreaSolid(prof, None, direction, float(height_mm))
    rep = model.createIfcShapeRepresentation(body_ctx, "Body", "SweptSolid", [solid])
    return model.createIfcProductDefinitionShape(None, None, [rep])


def make_cyl_solid(model, body_ctx, radius_mm: float, length_mm: float):
    """Create a centered 2D circle extruded along local +Z (all mm)."""
    prof = model.createIfcCircleProfileDef("AREA", None, None, float(radius_mm))
    direction = model.createIfcDirection((0.0, 0.0, 1.0))
    solid = model.createIfcExtrudedAreaSolid(prof, None, direction, float(length_mm))
    rep = model.createIfcShapeRepresentation(body_ctx, "Body", "SweptSolid", [solid])
    return model.createIfcProductDefinitionShape(None, None, [rep])


# Axis-aligned segment orientation matrices (det = +1)
# Local +Z = extrusion axis along run; Local +X = horizontal width; Local +Y = vertical height
ROT_ALONG_X = np.array([
    [0.0, 0.0, 1.0],
    [1.0, 0.0, 0.0],
    [0.0, 1.0, 0.0],
], dtype=float)

ROT_ALONG_Y = np.array([
    [-1.0, 0.0, 0.0],
    [0.0,  0.0, 1.0],
    [0.0,  1.0, 0.0],
], dtype=float)


def place_axis_segment(model, product, p0, p1):
    """Place an extruded segment starting at p0 and ending at p1 along +X or +Y."""
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    assert abs(dz) < 1e-6, "Horizontal segment expected"
    if abs(dx) > abs(dy):
        assert abs(dy) < 1e-6
        xa, xb = (x0, x1) if x0 < x1 else (x1, x0)
        set_placement_mm(model, product, xa, y0, z0, ROT_ALONG_X)
        return xb - xa
    else:
        assert abs(dx) < 1e-6
        ya, yb = (y0, y1) if y0 < y1 else (y1, y0)
        set_placement_mm(model, product, x0, ya, z0, ROT_ALONG_Y)
        return yb - ya


# =============================================================================
# 3. ROUTE GEOMETRY DEFINITION (ZERO OVERLAP AT ALL TEES / ELBOWS)
# =============================================================================

def build_busway_segments():
    """
    100% overhead Power Busway (BW-1: 128 W x 147 H, Zc = +2700 mm).
    Every perpendicular branch starts cleanly at the trunk outer face (0.0 mm overlap).
    """
    hw = BUSWAY_W / 2.0  # 64.0 mm
    z = BUSWAY_Z
    return [
        # Entry stub from West wall (0, 9900) to West face of West trunk
        ("BW-ENTRY", (SERVICE_ENTRY_X, AISLE_CD_Y, z), (TRUNK_X - hw, AISLE_CD_Y, z)),
        # West N-S trunk inside West Service Strip, extending full corner widths at ends
        ("BW-TRUNK-W", (TRUNK_X, AISLE_AB_Y - hw, z), (TRUNK_X, AISLE_EF_Y + hw, z)),
        # Hot aisle A-B branch (serves Rows A & B)
        ("BW-BR-AB", (TRUNK_X + hw, AISLE_AB_Y, z), (BRANCH_AB_XEND, AISLE_AB_Y, z)),
        # Hot aisle C-D branch (serves Rows C & D)
        ("BW-BR-CD", (TRUNK_X + hw, AISLE_CD_Y, z), (BRANCH_CD_XEND, AISLE_CD_Y, z)),
        # Hot aisle E-F branch (serves Rows E & F)
        ("BW-BR-EF", (TRUNK_X + hw, AISLE_EF_Y, z), (BRANCH_EF_XEND, AISLE_EF_Y, z)),
    ]


def build_tray_segments():
    """
    100% under-floor Telecom Cable Tray (CT-1: 603 W x 127 H, Zc = -180 mm).
    2743 mm vertical separation from overhead Busway (>> 300 mm required).
    Every perpendicular branch starts cleanly at trunk outer face (0.0 mm overlap).
    """
    hw = TRAY_W / 2.0  # 301.5 mm
    z = TRAY_Z
    return [
        ("CT-ENTRY", (SERVICE_ENTRY_X, AISLE_CD_Y, z), (TRUNK_X - hw, AISLE_CD_Y, z)),
        ("CT-TRUNK-W", (TRUNK_X, AISLE_AB_Y - hw, z), (TRUNK_X, AISLE_EF_Y + hw, z)),
        ("CT-BR-AB", (TRUNK_X + hw, AISLE_AB_Y, z), (BRANCH_AB_XEND, AISLE_AB_Y, z)),
        ("CT-BR-CD", (TRUNK_X + hw, AISLE_CD_Y, z), (BRANCH_CD_XEND, AISLE_CD_Y, z)),
        ("CT-BR-EF", (TRUNK_X + hw, AISLE_EF_Y, z), (BRANCH_EF_XEND, AISLE_EF_Y, z)),
    ]


def build_chw_segments():
    """
    100% under-floor Chilled Water Pipe (CHW-1: OD 165.1 mm incl. 25.4 mm insulation,
    Zc = -550 mm; 224 mm below Tray, 267.45 mm above structural slab).
    Serves all 6 rack rows, all 18 in-row CRAHs, and all 4 perimeter CRAHs.
    Every branch starts cleanly at the parent pipe outer tangent face (0.0 mm overlap).
    """
    r = CHW_OUTER_OD / 2.0  # 82.55 mm
    z = CHW_Z
    return [
        # Entry stub from West wall (0, 9900) to West trunk
        ("CHW-ENTRY", (SERVICE_ENTRY_X, AISLE_CD_Y, z), (TRUNK_X - r, AISLE_CD_Y, z)),
        # West N-S trunk extending South to serve CRAH-01 (Xc=1200, Yc=450) and North to E-F
        ("CHW-TRUNK-W", (TRUNK_X, CHW_PERIM_STUB_Y, z), (TRUNK_X, AISLE_EF_Y + r, z)),
        # Hot aisle A-B header serving Rows A/B, in-row CRAHs A/B, and feeding CRAH-02 & CRAH-03/04
        ("CHW-BR-AB", (TRUNK_X + r, AISLE_AB_Y, z), (17400.0 + r, AISLE_AB_Y, z)),
        # South stub from A-B header to perimeter CRAH-02 (Xc=9600, Yc=450)
        ("CHW-STUB-CRAH02", (9600.0, CHW_PERIM_STUB_Y, z), (9600.0, AISLE_AB_Y - r, z)),
        # South drop at X=17400 to serve perimeter CRAH-03 and turn East for CRAH-04
        ("CHW-STUB-CRAH03", (17400.0, CHW_PERIM_STUB_Y - r, z), (17400.0, AISLE_AB_Y - r, z)),
        # South perimeter East extension to serve CRAH-04 (Xc=25800, Yc=450; clear of PDU-01)
        ("CHW-EXT-CRAH04", (17400.0 + r, CHW_PERIM_STUB_Y, z), (CHW_CRAH04_X, CHW_PERIM_STUB_Y, z)),
        # Hot aisle C-D header (serves Rows C & D + in-row CRAHs C/D)
        ("CHW-BR-CD", (TRUNK_X + r, AISLE_CD_Y, z), (BRANCH_CD_XEND, AISLE_CD_Y, z)),
        # Hot aisle E-F header (serves Rows E & F + in-row CRAHs E/F)
        ("CHW-BR-EF", (TRUNK_X + r, AISLE_EF_Y, z), (BRANCH_EF_XEND, AISLE_EF_Y, z)),
    ]


# =============================================================================
# 4. MAIN MODEL GENERATOR
# =============================================================================

def build_model(output_path: str):
    model = ifcopenshell.api.run("project.create_file", version="IFC4")

    # Project & Millimetre Units
    project = create_entity(model, "IfcProject", "DataHall_hall_seed000_d000", "project")
    ifcopenshell.api.run("unit.assign_unit", model, length={"is_metric": True, "raw": "MILLIMETRE"})

    # Geometric Representation Context
    ctx_model = ifcopenshell.api.run("context.add_context", model, context_type="Model")
    body_ctx = ifcopenshell.api.run(
        "context.add_context", model,
        context_type="Model",
        context_identifier="Body",
        target_view="MODEL_VIEW",
        parent=ctx_model,
    )

    # Spatial Hierarchy: Project -> Site -> Building -> BuildingStorey
    site = create_entity(model, "IfcSite", "Site", "site")
    building = create_entity(model, "IfcBuilding", "DataCenterBuilding", "building")
    storey = create_entity(model, "IfcBuildingStorey", "DataHall_Level00", "storey")
    storey.Elevation = 0.0

    ifcopenshell.api.run("aggregate.assign_object", model, products=[site], relating_object=project)
    ifcopenshell.api.run("aggregate.assign_object", model, products=[building], relating_object=site)
    ifcopenshell.api.run("aggregate.assign_object", model, products=[storey], relating_object=building)

    add_pset(model, storey, "Pset_DCM_Hall", {
        "HallWidth_mm": HALL_W,
        "HallDepth_mm": HALL_D,
        "ClearHeight_mm": CEILING_SOFFIT_Z,
        "MinHeadroom_mm": MIN_HEADROOM_Z,
        "PlenumDepth_mm": abs(SLAB_TOP_Z),
        "AccessFloorThickness_mm": ACCESS_FLOOR_THK,
        "NetPlenumClear_mm": abs(SLAB_TOP_Z) - ACCESS_FLOOR_THK - ACCESS_FLOOR_CLEAR_UNDER,
        "TilePitch_mm": TILE_PITCH,
        "ServiceEntryX_mm": SERVICE_ENTRY_X,
        "ServiceEntryY_mm": SERVICE_ENTRY_Y,
    })

    all_products = []

    def contain(prod):
        all_products.append(prod)

    # -------------------------------------------------------------------------
    # A. STRUCTURAL / ARCHITECTURAL ENVELOPE
    # -------------------------------------------------------------------------
    # Structural Floor Slab (top at -900 mm)
    struct_slab = create_entity(model, "IfcSlab", "StructuralSlab", "struct_slab",
                                predefined_type="BASESLAB")
    struct_slab.Representation = make_rect_solid(model, body_ctx, HALL_W, HALL_D, SLAB_THK)
    set_placement_mm(model, struct_slab, HALL_W / 2.0, HALL_D / 2.0, SLAB_TOP_Z - SLAB_THK)
    contain(struct_slab)

    # Access Floor Slab (top at 0 mm, bottom at -35 mm, voided cleanly around 6 columns)
    access_floor = create_entity(model, "IfcSlab", "AccessFloor", "access_floor",
                                 predefined_type="FLOOR")
    access_floor.Representation = make_rect_solid(model, body_ctx, HALL_W, HALL_D, ACCESS_FLOOR_THK)
    set_placement_mm(model, access_floor, HALL_W / 2.0, HALL_D / 2.0, -ACCESS_FLOOR_THK)
    contain(access_floor)

    for tag, grid, cx, cy in COLUMNS:
        void = create_entity(model, "IfcOpeningElement", f"FloorVoid_{tag}", f"void:{tag}",
                             predefined_type="OPENING")
        # 2 mm clearance around 600x600 column ensures 0.0 mm overlap on tessellated meshes
        void.Representation = make_rect_solid(model, body_ctx, COL_SIZE + 2.0, COL_SIZE + 2.0,
                                              ACCESS_FLOOR_THK + 4.0)
        set_placement_mm(model, void, cx, cy, -ACCESS_FLOOR_THK - 2.0)
        ifcopenshell.api.run("feature.add_feature", model, feature=void, element=access_floor)

    # Ceiling Slab (soffit at +3600 mm)
    ceil_slab = create_entity(model, "IfcSlab", "CeilingSlab", "ceil_slab",
                              predefined_type="ROOF")
    ceil_slab.Representation = make_rect_solid(model, body_ctx, HALL_W, HALL_D, CEILING_THK)
    set_placement_mm(model, ceil_slab, HALL_W / 2.0, HALL_D / 2.0, CEILING_SOFFIT_Z)
    contain(ceil_slab)

    # Perimeter Walls (placed outside 27000 x 21000 interior envelope, Z = -900..3600)
    wall_h = CEILING_SOFFIT_Z - SLAB_TOP_Z
    wall_defs = [
        ("Wall-West",  -WALL_THK / 2.0,          HALL_D / 2.0,            WALL_THK, HALL_D),
        ("Wall-East",  HALL_W + WALL_THK / 2.0,  HALL_D / 2.0,            WALL_THK, HALL_D),
        ("Wall-South", HALL_W / 2.0,             -WALL_THK / 2.0,         HALL_W + 2.0 * WALL_THK, WALL_THK),
        ("Wall-North", HALL_W / 2.0,             HALL_D + WALL_THK / 2.0, HALL_W + 2.0 * WALL_THK, WALL_THK),
    ]
    for wname, wx, wy, ww, wd in wall_defs:
        wall = create_entity(model, "IfcWall", wname, f"wall:{wname}", predefined_type="STANDARD")
        wall.Representation = make_rect_solid(model, body_ctx, ww, wd, wall_h)
        set_placement_mm(model, wall, wx, wy, SLAB_TOP_Z)
        contain(wall)

    # Structural Columns (600 x 600 mm, full clear height -900..3600 mm)
    for tag, grid, cx, cy in COLUMNS:
        col = create_entity(model, "IfcColumn", tag, f"col:{tag}",
                            predefined_type="COLUMN", object_type="Column")
        col.Representation = make_rect_solid(model, body_ctx, COL_SIZE, COL_SIZE, wall_h)
        set_placement_mm(model, col, cx, cy, SLAB_TOP_Z)
        add_pset(model, col, "Pset_DCM_Column", {
            "Tag": tag,
            "Grid": grid,
            "Width_mm": COL_SIZE,
            "Depth_mm": COL_SIZE,
            "BottomElevation_mm": SLAB_TOP_Z,
            "TopElevation_mm": CEILING_SOFFIT_Z,
        })
        contain(col)

    # -------------------------------------------------------------------------
    # B. RACKS (128 CABINETS) & IN-ROW CRAHs (18 UNITS)
    # -------------------------------------------------------------------------
    for row_name, y0, facing, west_seq, east_seq in ROW_SPECS:
        rack_idx = 0
        crah_idx = 0
        yc = y0 + CABINET_DEPTH / 2.0
        rot = rot_z(facing_angle_deg(facing))

        for half_start_x, seq in [(1800.0, west_seq), (11400.0, east_seq)]:
            cur_x = half_start_x
            for kind, count in seq:
                w = BAY_WIDTHS[kind]
                for _ in range(count):
                    xc = cur_x + w / 2.0
                    if kind in ("C1", "N1"):
                        rack_idx += 1
                        tag = f"Rack-{row_name}{rack_idx:02d}"
                        rack = create_entity(model, "IfcFurniture", tag, f"rack:{tag}",
                                             predefined_type="USERDEFINED", object_type="Rack")
                        rack.Representation = make_rect_solid(model, body_ctx, w, CABINET_DEPTH, CABINET_HEIGHT)
                        set_placement_mm(model, rack, xc, yc, 0.0, rot)
                        add_pset(model, rack, "Pset_DCM_Rack", {
                            "Tag": tag,
                            "Row": row_name,
                            "Position": rack_idx,
                            "CabinetType": kind,
                            "Facing": facing,
                            "Width_mm": w,
                            "Depth_mm": CABINET_DEPTH,
                            "Height_mm": CABINET_HEIGHT,
                            "RU": 42,
                            "Power_kW": 8.0,
                            "Load_kg": 1363.0,
                        })
                        contain(rack)
                    elif kind == "CU":
                        crah_idx += 1
                        tag = f"CRAH-{row_name}{crah_idx:02d}"
                        crah = create_entity(model, "IfcUnitaryEquipment", tag, f"crah:{tag}",
                                             predefined_type="AIRHANDLER", object_type="CRAH")
                        crah.Representation = make_rect_solid(model, body_ctx, w, CABINET_DEPTH, CABINET_HEIGHT)
                        set_placement_mm(model, crah, xc, yc, 0.0, rot)
                        add_pset(model, crah, "Pset_DCM_CRAH", {
                            "Tag": tag,
                            "Placement": "IN-ROW",
                            "Row": row_name,
                            "Facing": facing,
                            "Width_mm": w,
                            "Depth_mm": CABINET_DEPTH,
                            "Height_mm": CABINET_HEIGHT,
                            "Capacity_kW": 50.0,
                            "Airflow_m3h": 9000.0,
                            "Service": "CHILLED WATER, DN50",
                        })
                        contain(crah)
                    cur_x += w

    # -------------------------------------------------------------------------
    # C. PERIMETER CRAHs (4 UNITS ON SOUTH WALL)
    # -------------------------------------------------------------------------
    for tag, tile, x0, y0, w, d, h, facing in PERIMETER_CRAHS:
        crah = create_entity(model, "IfcUnitaryEquipment", tag, f"crah:{tag}",
                             predefined_type="AIRHANDLER", object_type="CRAH")
        crah.Representation = make_rect_solid(model, body_ctx, w, d, h)
        set_placement_mm(model, crah, x0 + w / 2.0, y0 + d / 2.0, 0.0, rot_z(facing_angle_deg(facing)))
        add_pset(model, crah, "Pset_DCM_CRAH", {
            "Tag": tag,
            "Placement": "PERIMETER",
            "Tile": tile,
            "Row": "PERIMETER",
            "Facing": facing,
            "Width_mm": w,
            "Depth_mm": d,
            "Height_mm": h,
            "Capacity_kW": 100.0,
            "Airflow_m3h": 20000.0,
            "Service": "CHILLED WATER, DN100",
        })
        contain(crah)

    # -------------------------------------------------------------------------
    # D. PDUs (6 UNITS)
    # -------------------------------------------------------------------------
    for tag, row_name, x0, y0, w, d, h, facing in PDUS:
        pdu = create_entity(model, "IfcElectricDistributionBoard", tag, f"pdu:{tag}",
                            predefined_type="DISTRIBUTIONBOARD", object_type="PDU")
        pdu.Representation = make_rect_solid(model, body_ctx, w, d, h)
        set_placement_mm(model, pdu, x0 + w / 2.0, y0 + d / 2.0, 0.0, rot_z(facing_angle_deg(facing)))
        add_pset(model, pdu, "Pset_DCM_PDU", {
            "Tag": tag,
            "ServesRow": row_name,
            "Facing": facing,
            "Width_mm": w,
            "Depth_mm": d,
            "Height_mm": h,
            "Rating_kVA": 225.0,
            "WorkingSpaceFront_mm": 900.0,
            "DedicatedSpaceAbove_mm": 1800.0,
        })
        contain(pdu)

    # -------------------------------------------------------------------------
    # E. COLD-AISLE CONTAINMENT (CAC-BC & CAC-DE: 4 ROOF PANELS + 8 END DOORS)
    # -------------------------------------------------------------------------
    for cac_tag, contains_str, yc in CAC_AISLES:
        for half_id, xa, xb in CAC_ROOF_SPANS:
            rtag = f"{cac_tag}-ROOF-{half_id}"
            panel = create_entity(model, "IfcPlate", rtag, f"cac:{rtag}",
                                  predefined_type="USERDEFINED", object_type="ContainmentRoof")
            panel.Representation = make_rect_solid(model, body_ctx, xb - xa, CAC_ROOF_W, CAC_ROOF_THK)
            set_placement_mm(model, panel, (xa + xb) / 2.0, yc, CAC_ROOF_Z0)
            add_pset(model, panel, "Pset_DCM_Containment", {
                "Tag": cac_tag,
                "Contains": contains_str,
                "ComponentType": "RoofPanel",
                "RoofWidth_mm": CAC_ROOF_W,
                "RoofThickness_mm": CAC_ROOF_THK,
                "RoofUnderside_mm": CAC_ROOF_Z0,
            })
            contain(panel)

        for door_id, xa, xb in CAC_DOOR_XS:
            dtag = f"{cac_tag}-DOOR-{door_id}"
            door = create_entity(model, "IfcDoor", dtag, f"cac:{dtag}",
                                 predefined_type="DOOR", object_type="ContainmentDoor")
            door.Representation = make_rect_solid(model, body_ctx, xb - xa, CAC_DOOR_W, CAC_DOOR_H)
            set_placement_mm(model, door, (xa + xb) / 2.0, yc, 0.0)
            add_pset(model, door, "Pset_DCM_Containment", {
                "Tag": cac_tag,
                "Contains": contains_str,
                "ComponentType": "EndDoor",
                "DoorThickness_mm": CAC_DOOR_THK,
                "DoorHeight_mm": CAC_DOOR_H,
            })
            contain(door)

    # -------------------------------------------------------------------------
    # F. SPRINKLER HEADS (63 CEILING + 16 IN-AISLE = 79 HEADS)
    # -------------------------------------------------------------------------
    sys_fp = create_entity(model, "IfcDistributionSystem", "FireProtection", "sys:fp",
                           predefined_type="FIREPROTECTION")
    fp_elements = []

    spr_idx = 0
    for j in range(7):
        ynom = 1500 + 3000 * j
        for i in range(9):
            xnom = 1500 + 3000 * i
            spr_idx += 1
            relocated = (xnom, ynom) in SPRINKLER_RELOCATIONS
            sx, sy = SPRINKLER_RELOCATIONS.get((xnom, ynom), (float(xnom), float(ynom)))
            tag = f"SPR-C{spr_idx:02d}"
            spr = create_entity(model, "IfcFireSuppressionTerminal", tag, f"spr:{tag}",
                                predefined_type="SPRINKLER", object_type="Sprinkler")
            spr.Representation = make_cyl_solid(model, body_ctx, SPRINKLER_OD / 2.0, SPRINKLER_H)
            set_placement_mm(model, spr, sx, sy, SPRINKLER_CEIL_DEFLECTOR_Z)
            add_pset(model, spr, "Pset_DCM_Sprinkler", {
                "Tag": tag,
                "Mounting": "CEILING",
                "DeflectorElevation_mm": SPRINKLER_CEIL_DEFLECTOR_Z,
                "Standoff_mm": SPRINKLER_STANDOFF,
                "ProtectionArea_m2": 9.0,
                "RelocatedForColumn": relocated,
            })
            contain(spr)
            fp_elements.append(spr)

    aisle_spr_idx = 0
    in_aisle_deflector_z = CAC_ROOF_Z0 - SPRINKLER_H  # 1974.6 mm
    for cac_tag, _, yc in CAC_AISLES:
        for sx in IN_AISLE_SPRINKLER_XS:
            aisle_spr_idx += 1
            tag = f"SPR-A{aisle_spr_idx:02d}"
            spr = create_entity(model, "IfcFireSuppressionTerminal", tag, f"spr:{tag}",
                                predefined_type="SPRINKLER", object_type="Sprinkler")
            spr.Representation = make_cyl_solid(model, body_ctx, SPRINKLER_OD / 2.0, SPRINKLER_H)
            set_placement_mm(model, spr, sx, yc, in_aisle_deflector_z)
            add_pset(model, spr, "Pset_DCM_Sprinkler", {
                "Tag": tag,
                "Mounting": "UNDER_CONTAINMENT",
                "ContainmentTag": cac_tag,
                "DeflectorElevation_mm": in_aisle_deflector_z,
                "Standoff_mm": SPRINKLER_STANDOFF,
            })
            contain(spr)
            fp_elements.append(spr)

    ifcopenshell.api.run("group.assign_group", model, products=fp_elements, group=sys_fp)

    # -------------------------------------------------------------------------
    # G. ROUTED MEP SERVICES (TELECOM TRAY, POWER BUSWAY, CHILLED WATER)
    # -------------------------------------------------------------------------
    # 1. Telecom Cable Tray (CT-1)
    sys_tray = create_entity(model, "IfcDistributionSystem", "Telecom_CableTray", "sys:tray",
                             predefined_type="DATA")
    tray_elements = []
    for tag, p0, p1 in build_tray_segments():
        seg = create_entity(model, "IfcCableCarrierSegment", tag, f"tray:{tag}",
                            predefined_type="CABLELADDERSEGMENT", object_type="CableTray")
        length = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        seg.Representation = make_rect_solid(model, body_ctx, TRAY_W, TRAY_H, length)
        place_axis_segment(model, seg, p0, p1)
        add_pset(model, seg, "Pset_DCM_CableTray", {
            "Tag": tag,
            "Service": "Telecom",
            "Spec": "CT-1",
            "Width_mm": TRAY_W,
            "Height_mm": TRAY_H,
            "Zone": "UNDER_FLOOR",
            "Tier": "PLENUM_UPPER",
            "ElevationFFL_mm": TRAY_Z,
            "BottomElevation_mm": TRAY_Z - TRAY_H / 2.0,
            "TopElevation_mm": TRAY_Z + TRAY_H / 2.0,
            "Length_mm": length,
        })
        contain(seg)
        tray_elements.append(seg)
    ifcopenshell.api.run("group.assign_group", model, products=tray_elements, group=sys_tray)

    # 2. Power Busway (BW-1) + Supports at <= 1400 mm spacing (A-602/E-101: 1500 mm MAX)
    sys_bus = create_entity(model, "IfcDistributionSystem", "Power_Busway", "sys:busway",
                            predefined_type="ELECTRICAL")
    bus_elements = []
    bus_segments = build_busway_segments()
    for tag, p0, p1 in bus_segments:
        seg = create_entity(model, "IfcCableSegment", tag, f"bus:{tag}",
                            predefined_type="BUSBARSEGMENT", object_type="Busway")
        length = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        seg.Representation = make_rect_solid(model, body_ctx, BUSWAY_W, BUSWAY_H, length)
        place_axis_segment(model, seg, p0, p1)
        add_pset(model, seg, "Pset_DCM_Busway", {
            "Tag": tag,
            "Service": "Power",
            "Spec": "BW-1",
            "Width_mm": BUSWAY_W,
            "Height_mm": BUSWAY_H,
            "Zone": "OVERHEAD",
            "Tier": "OVERHEAD_BUSWAY",
            "ElevationFFL_mm": BUSWAY_Z,
            "BottomElevation_mm": BUSWAY_Z - BUSWAY_H / 2.0,
            "TopElevation_mm": BUSWAY_Z + BUSWAY_H / 2.0,
            "MaxSupportSpacing_mm": 1500.0,
            "Length_mm": length,
        })
        contain(seg)
        bus_elements.append(seg)

    # Compact saddle supports under overhead busway at <= 1400 mm spacing (Z = 2606.5..2626.5)
    sup_idx = 0
    sup_h = 20.0
    sup_z0 = BUSWAY_Z - BUSWAY_H / 2.0 - sup_h  # 2606.5 mm (>= 2600 clear height, 0 overlap with busway)
    for tag, p0, p1 in bus_segments:
        length = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        along_x = abs(p1[0] - p0[0]) > abs(p1[1] - p0[1])
        n_spans = max(1, int(math.ceil(length / 1400.0)))
        step = length / (n_spans + 1)
        for k in range(1, n_spans + 1):
            frac = (k * step) / length
            sx = p0[0] + frac * (p1[0] - p0[0])
            sy = p0[1] + frac * (p1[1] - p0[1])
            sup_idx += 1
            stag = f"SUP-BW-{sup_idx:03d}"
            sup = create_entity(model, "IfcBuildingElementProxy", stag, f"sup:{stag}",
                                predefined_type="USERDEFINED", object_type="BuswayHangerSupport")
            sw, sd = (30.0, BUSWAY_W + 12.0) if along_x else (BUSWAY_W + 12.0, 30.0)
            sup.Representation = make_rect_solid(model, body_ctx, sw, sd, sup_h)
            set_placement_mm(model, sup, sx, sy, sup_z0)
            add_pset(model, sup, "Pset_DCM_Support", {
                "Tag": stag,
                "SupportedService": "Power_Busway",
                "SegmentTag": tag,
                "Spacing_mm": round(step, 1),
                "MaxAllowedSpacing_mm": 1500.0,
            })
            contain(sup)
            bus_elements.append(sup)

    ifcopenshell.api.run("group.assign_group", model, products=bus_elements, group=sys_bus)

    # 3. Chilled Water Pipe (CHW-1: OD 165.1 mm including 25.4 mm insulation)
    sys_chw = create_entity(model, "IfcDistributionSystem", "ChilledWater", "sys:chw",
                            predefined_type="CHILLEDWATER")
    chw_elements = []
    for tag, p0, p1 in build_chw_segments():
        seg = create_entity(model, "IfcPipeSegment", tag, f"chw:{tag}",
                            predefined_type="RIGIDSEGMENT", object_type="ChilledWaterPipe")
        length = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        seg.Representation = make_cyl_solid(model, body_ctx, CHW_OUTER_OD / 2.0, length)
        place_axis_segment(model, seg, p0, p1)
        add_pset(model, seg, "Pset_DCM_Pipe", {
            "Tag": tag,
            "Service": "ChilledWater",
            "Spec": "CHW-1",
            "NominalDiameter_mm": 100.0,
            "PipeOD_mm": CHW_PIPE_OD,
            "InsulationThickness_mm": CHW_INSUL_THK,
            "InsulatedOD_mm": CHW_OUTER_OD,
            "Zone": "UNDER_FLOOR",
            "Tier": "PLENUM_LOWER",
            "ElevationFFL_mm": CHW_Z,
            "BottomElevation_mm": CHW_Z - CHW_OUTER_OD / 2.0,
            "TopElevation_mm": CHW_Z + CHW_OUTER_OD / 2.0,
            "Length_mm": length,
        })
        contain(seg)
        chw_elements.append(seg)
    ifcopenshell.api.run("group.assign_group", model, products=chw_elements, group=sys_chw)

    # Assign all physical products to the Data Hall storey
    ifcopenshell.api.run("spatial.assign_container", model, products=all_products, relating_structure=storey)

    # Ensure 100% deterministic GlobalIds on all auto-created relationship entities
    for idx, rel in enumerate(sorted(model.by_type("IfcRelationship"), key=lambda e: e.id())):
        rel.GlobalId = det_guid(f"rel:{rel.is_a()}:{idx}")

    # Write output IFC4 file
    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    model.write(output_path)


def main():
    output_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join("output", "model.ifc")
    build_model(output_path)


if __name__ == "__main__":
    main()
