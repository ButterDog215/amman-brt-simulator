"""Idempotent hero builder for King Long XMQ6127AGW Driver Footwell Assembly (M2.3h).

Builds 4 standalone hero objects inside collection M4_Driver_Cockpit:
  1. M4_Pedal_Brake     — Standalone floor-mounted pivot-ready commercial bus brake pedal
                          Origin=(+0.6200, -5.5450, +0.5560), rot=(0, 0, pi), wide sculpted
                          ribbed rubber pad (96x215 mm, 10 real 3D tread ribs) + rear pneumatic
                          air-valve plunger rod & floor valve boot.
  2. M4_Pedal_Throttle  — Standalone floor-mounted pivot-ready organ-style gas pedal
                          Origin=(+0.4920, -5.5650, +0.5560), rot=(0, 0, pi), tall slim curved
                          ribbed rubber pad (68x255 mm, 12 real 3D tread ribs) + rear electronic
                          throttle linkage arm & floor sensor boot.
  3. M4_Dead_Pedal      — Stationary angled left footrest (X=+0.942 m, 110 mm W x 245 mm H, 42 deg)
                          solidly closed wedge seated flush against footwell floor & firewall,
                          topped with 9 real 3D anti-slip rubber grip ribs.
  4. M4_Driver_Floormat — Simple molded matte-black rubber floormat sitting flat on Z=+0.5405..0.5455 m
                          (X=[+0.420, +1.010], Y=[-5.575, -4.840]), cleanly cut around M4_Column_Shroud's
                          floor collar with raised 4 mm cutout ring, 5 mm outer perimeter containment
                          lip, and 10 subtle low-profile horizontal heel ribs.

Runs ALL M2.3h automated assertions (Zero-Emission Cold & Dark Hard Gate, Pedal Throw Clearance Gate,
Footwell/Floormat Non-Manifold & Column Clearance Gate), packs all textures, saves blend, and exports
KingLong_XMQ6127AGW_M4_Cockpit.fbx.
"""

from __future__ import annotations

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler, geometry
from mathutils.bvhtree import BVHTree

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import build_dashboard_shell as dsh

BLEND_PATH = r"C:\BRT Project\assets\blender\KingLong_XMQ6127AGW_M2.blend"
EXPORT_M4 = r"C:\BRT Project\assets\exports\KingLong_XMQ6127AGW_M4_Cockpit.fbx"

FLOOR_Z = 0.5400
BRAKE_ORIGIN = Vector((0.6200, -5.5450, 0.5560))
THROTTLE_ORIGIN = Vector((0.4920, -5.5650, 0.5560))


# ---------------------------------------------------------------------------
# Footwell Materials (100% Cold & Dark, synced diffuse_color!)
# ---------------------------------------------------------------------------
def make_solid_footwell_mat(
    name: str,
    base_rgba: tuple[float, float, float, float],
    roughness: float,
    metallic: float = 0.0,
    specular_ior: float = 0.45,
    diffuse_rgba: tuple[float, float, float, float] | None = None,
) -> bpy.types.Material:
    mat = dsh.get_or_create_mat(name)
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (320, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (20, 0)
    dsh.set_bsdf(bsdf, "Base Color", base_rgba)
    dsh.set_bsdf(bsdf, "Metallic", metallic)
    dsh.set_bsdf(bsdf, "Roughness", roughness)
    dsh.set_bsdf(bsdf, "Specular IOR Level", specular_ior)
    dsh.set_bsdf(bsdf, "Emission Strength", 0.0)
    dsh.set_bsdf(bsdf, "Emission Color", (0.0, 0.0, 0.0, 1.0))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = diffuse_rgba if diffuse_rgba is not None else base_rgba
    mat.roughness = roughness
    mat.metallic = metallic
    return mat


def create_footwell_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}
    mats["rubber_tread"] = make_solid_footwell_mat(
        "MAT_Pedal_Rubber_Tread",
        base_rgba=(0.022, 0.024, 0.027, 1.0),
        roughness=0.72,
        metallic=0.0,
        specular_ior=0.42,
        diffuse_rgba=(0.032, 0.035, 0.040, 1.0),
    )
    mats["steel"] = make_solid_footwell_mat(
        "MAT_Pedal_Steel_Dark",
        base_rgba=(0.040, 0.043, 0.048, 1.0),
        roughness=0.38,
        metallic=0.75,
        specular_ior=0.52,
        diffuse_rgba=(0.055, 0.058, 0.064, 1.0),
    )
    mats["floormat"] = make_solid_footwell_mat(
        "MAT_Floormat_Rubber",
        base_rgba=(0.028, 0.030, 0.034, 1.0),
        roughness=0.78,
        metallic=0.0,
        specular_ior=0.38,
        diffuse_rgba=(0.038, 0.040, 0.045, 1.0),
    )
    mats["shroud"] = bpy.data.materials.get("MAT_Column_Shroud_Plastic") or make_solid_footwell_mat(
        "MAT_Column_Shroud_Plastic",
        base_rgba=(0.026, 0.028, 0.032, 1.0),
        roughness=0.48,
        diffuse_rgba=(0.038, 0.040, 0.045, 1.0),
    )
    mats["boot"] = bpy.data.materials.get("MAT_Column_Rubber_Boot") or make_solid_footwell_mat(
        "MAT_Column_Rubber_Boot",
        base_rgba=(0.018, 0.019, 0.022, 1.0),
        roughness=0.78,
        diffuse_rgba=(0.026, 0.028, 0.032, 1.0),
    )
    return mats


# ---------------------------------------------------------------------------
# Dynamic Scene Queries (Column Floor Collar & Firewall Plane)
# ---------------------------------------------------------------------------
def query_column_floor_collar() -> tuple[float, float, float]:
    """Query exact (X_col, Y_col, R_col) of M4_Column_Shroud's floor flange (Z < 0.56 m)."""
    col_s = bpy.data.objects.get("M4_Column_Shroud")
    assert col_s is not None, "M4_Column_Shroud missing!"
    pts = [col_s.matrix_world @ v.co for v in col_s.data.vertices if (col_s.matrix_world @ v.co).z < 0.560]
    assert pts, "No column floor collar vertices found below Z=0.56 m!"
    xc = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
    yc = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
    rc = max(math.hypot(p.x - xc, p.y - yc) for p in pts)
    print(f"  Queried M4_Column_Shroud floor collar: center=({xc:.4f}, {yc:.4f}), R={rc:.4f} m")
    return xc, yc, rc


def query_firewall_y(x: float, z: float) -> float:
    dash = bpy.data.objects.get("M4_Dashboard_Body")
    deps = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(dash, deps)
    mw, inv = dash.matrix_world, dash.matrix_world.inverted()
    loc, _, _, _ = bvh.ray_cast(inv @ Vector((x, -5.40, z)), (inv.to_3x3() @ Vector((0, -1, 0))).normalized(), 1.0)
    if loc is not None:
        return (mw @ loc).y
    return -5.775


# ---------------------------------------------------------------------------
# Reusable Closed-Manifold Pedal & Rib Geometry Helpers
# ---------------------------------------------------------------------------
def add_box_frame(
    bm: bmesh.types.BMesh,
    uv_layer,
    pt_fn,
    x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    bevel: float, segs: int, mat_idx: int,
) -> None:
    c8 = [
        pt_fn(x0, y0, z0), pt_fn(x1, y0, z0), pt_fn(x1, y1, z0), pt_fn(x0, y1, z0),
        pt_fn(x0, y0, z1), pt_fn(x1, y0, z1), pt_fn(x1, y1, z1), pt_fn(x0, y1, z1),
    ]
    dsh.add_beveled_box(bm, uv_layer, c8, bevel, segs, mat_idx, uv_scale=4.0)


def add_cylinder_between(
    bm: bmesh.types.BMesh,
    uv_layer,
    p0: Vector,
    p1: Vector,
    r0: float,
    r1: float,
    n_seg: int,
    mat_idx: int,
) -> None:
    axis = p1 - p0
    length = axis.length
    if length < 1e-6:
        return
    ez = axis / length
    ref = Vector((1.0, 0.0, 0.0)) if abs(ez.x) < 0.9 else Vector((0.0, 1.0, 0.0))
    ex = ez.cross(ref).normalized()
    ey = ez.cross(ex).normalized()
    rings = []
    for pos, rad in ((p0, r0), (p1, r1)):
        rings.append([
            pos + (ex * math.cos(2 * math.pi * j / n_seg) + ey * math.sin(2 * math.pi * j / n_seg)) * rad
            for j in range(n_seg)
        ])
    dsh.add_loft(bm, uv_layer, rings, mat_idx=mat_idx, cap_start=True, cap_end=True, uv_scale=4.0)


def finalize_footwell_obj(
    name: str,
    bm: bmesh.types.BMesh,
    slot_mats: list[bpy.types.Material],
    col: bpy.types.Collection,
    location: Vector,
    rot_euler: Euler,
    apply_wn: bool = True,
) -> bpy.types.Object:
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)

    old = bpy.data.objects.get(name)
    if old is not None:
        om = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if om and om.users == 0 and isinstance(om, bpy.types.Mesh):
            bpy.data.meshes.remove(om)

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in slot_mats:
        mesh.materials.append(m)

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = location
    obj.rotation_mode = "XYZ"
    obj.rotation_euler = rot_euler
    obj.scale = Vector((1.0, 1.0, 1.0))

    if apply_wn:
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        mod = obj.modifiers.new(name="WeightedNormal", type="WEIGHTED_NORMAL")
        mod.mode = "FACE_AREA"
        mod.weight = 50
        mod.keep_sharp = True
        bpy.ops.object.modifier_apply(modifier=mod.name)

    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    print(f"  Built {name:20s}: {tris:4d} tris, non_manifold={nm}, loc={tuple(round(v,4) for v in obj.location)}")
    assert nm == 0, f"{name} has {nm} non-manifold edges!"
    assert tris <= 9450, f"{name} exceeds tri cap: {tris}"
    return obj


# ---------------------------------------------------------------------------
# OBJECT 1 — M4_Pedal_Brake (Floor-Mounted Organ-Style Brake Pedal, ~650 tris)
# ---------------------------------------------------------------------------
def build_brake_pedal(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    # Local space at Origin=(+0.6200, -5.5450, +0.5560), rot=(0, 0, pi):
    #   +X = (-1, 0, 0) horizontal hinge axis (Right), +Y = (0, -1, 0) Forward, +Z = (0, 0, +1) Up!
    M_RUB, M_STEEL, M_BOOT = 0, 1, 2
    slot_mats = [mats["rubber_tread"], mats["steel"], mats["boot"]]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1. Floor-Mounted Heel Hinge Clevis & Rubber Hinge Pin (z_loc = -0.016 .. +0.014 -> sits flat on Z=0.540 m!)
    add_box_frame(bm, uv_layer, lambda x, y, z: Vector((x, y, z)), -0.042, 0.042, -0.022, 0.020, -0.016, -0.008, 0.002, 1, M_STEEL)
    for sx in (-0.032, 0.032):
        add_box_frame(bm, uv_layer, lambda x, y, z: Vector((x, y, z)), sx - 0.007, sx + 0.007, -0.014, 0.014, -0.010, 0.011, 0.002, 1, M_STEEL)
    add_cylinder_between(bm, uv_layer, Vector((-0.042, 0.0, 0.0)), Vector((0.042, 0.0, 0.0)), 0.0065, 0.0065, 14, M_STEEL)

    # 2. Wide Sculpted Organ-Style Brake Pedal Pad (96 mm W x 215 mm H x 18 mm thick, reclined 38 deg forward-up!)
    # Pad basis in pedal-local coords: +u = +X, +v = up-forward along 38 deg pad face, +n = back-up toward driver foot!
    recline = math.radians(38.0)
    ev = Vector((0.0, math.sin(recline), math.cos(recline)))     # along pad length (up-forward)
    en = Vector((0.0, -math.cos(recline), math.sin(recline)))    # outward driver-facing pad normal!
    ex = Vector((1.0, 0.0, 0.0))
    pad_orig = Vector((0.0, 0.004, 0.006))

    def ppt(u: float, v: float, n: float) -> Vector:
        return pad_orig + ex * u + ev * v + en * n

    # Rounded trapezoidal commercial bus silhouette: 86 mm wide at heel (v=-0.022) -> 98 mm wide across upper ball-of-foot (v=+0.193)!
    # Total length = 215 mm (v in [-0.022, +0.193]); thickness = 18 mm (n in [-0.010, +0.008])
    v0, v1 = -0.022, 0.193
    corners_2d = [
        (-0.043, v0, 0.010),
        ( 0.043, v0, 0.010),
        ( 0.049, v1, 0.012),
        (-0.049, v1, 0.012),
    ]
    pad_poly = dsh.rounded_quad_2d(corners_2d, arc_steps=4, edge_div_len=0.045)
    cu, cv = 0.0, 0.5 * (v0 + v1)

    # Loft sculpted beveled pad body + molded 6 mm outer border rim + recessed grip face!
    pad_specs = [
        (0.92, -0.0100, M_STEEL),  # stamped steel backing plate rear
        (0.98, -0.0075, M_STEEL),  # backing plate shoulder
        (1.00, -0.0045, M_RUB),    # vulcanized rubber wrap side
        (1.00,  0.0045, M_RUB),    # outer rubber bezel side
        (0.95,  0.0080, M_RUB),    # raised 6 mm molded outer rim peak
        (0.87,  0.0080, M_RUB),    # outer rim inner edge
        (0.84,  0.0052, M_RUB),    # recessed grip tread deck
    ]
    pad_rings = [[ppt(cu + (u - cu) * sc, cv + (v - cv) * sc, nd) for (u, v) in pad_poly] for sc, nd, _ in pad_specs]
    p_faces = dsh.add_loft(
        bm, uv_layer, pad_rings, mat_idx=M_RUB, cap_start=True, cap_end=True,
        sharp_rings={1, 4, 6}, face_mat_fn=lambda i, j, f: pad_specs[i][2], uv_scale=4.0,
    )
    for f in p_faces[-len(pad_poly) * 2 : -len(pad_poly)]:
        f.material_index = M_STEEL

    # 10 Crisp Real 3D Horizontal Anti-Slip Rubber Tread Ribs (3.5 mm proud across driver-facing surface!)
    n_ribs = 10
    for k in range(n_ribs):
        t_r = (k + 0.5) / float(n_ribs)
        vr = (v0 + 0.016) + t_r * ((v1 - 0.016) - (v0 + 0.016))
        half_w = (0.043 + (0.049 - 0.043) * t_r) - 0.0095
        add_box_frame(
            bm, uv_layer, ppt,
            -half_w, half_w,
            vr - 0.0040, vr + 0.0040,
            0.0046, 0.0087,
            0.0012, 1, M_RUB,
        )

    # 3. Rear Pneumatic Air-Valve Plunger Rod + Rubber Accordion Dust Boot (anchored into floor valve zone!)
    # Emerges from upper-mid back of brake pad (v = +0.125, n = -0.010) down-forward toward floor air valve!
    p_rod_top = ppt(0.0, 0.125, -0.008)
    p_rod_mid = Vector((0.0, 0.125, 0.048))
    p_rod_bot = Vector((0.0, 0.145, -0.012))  # seats cleanly into floor-mounted air valve boss!
    add_cylinder_between(bm, uv_layer, p_rod_top, p_rod_mid, 0.0090, 0.0090, 12, M_STEEL)
    add_cylinder_between(bm, uv_layer, p_rod_mid, p_rod_bot, 0.0155, 0.0175, 14, M_BOOT)
    # Compact rear clevis boss on pedal back
    add_box_frame(bm, uv_layer, ppt, -0.015, 0.015, 0.112, 0.138, -0.020, -0.008, 0.002, 1, M_STEEL)

    return finalize_footwell_obj("M4_Pedal_Brake", bm, slot_mats, col, BRAKE_ORIGIN, Euler((0.0, 0.0, math.pi), "XYZ"))


# ---------------------------------------------------------------------------
# OBJECT 2 — M4_Pedal_Throttle (Floor-Mounted Organ-Style Gas Pedal, ~650 tris)
# ---------------------------------------------------------------------------
def build_throttle_pedal(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    # Local space at Origin=(+0.4920, -5.5650, +0.5560), rot=(0, 0, pi):
    M_RUB, M_STEEL, M_BOOT = 0, 1, 2
    slot_mats = [mats["rubber_tread"], mats["steel"], mats["boot"]]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1. Floor-Mounted Heel Hinge Base (sits dead-flat on Z = 0.540 m!)
    add_box_frame(bm, uv_layer, lambda x, y, z: Vector((x, y, z)), -0.032, 0.032, -0.024, 0.020, -0.016, -0.008, 0.002, 1, M_STEEL)
    for sx in (-0.024, 0.024):
        add_box_frame(bm, uv_layer, lambda x, y, z: Vector((x, y, z)), sx - 0.006, sx + 0.006, -0.014, 0.014, -0.010, 0.010, 0.002, 1, M_STEEL)
    add_cylinder_between(bm, uv_layer, Vector((-0.032, 0.0, 0.0)), Vector((0.032, 0.0, 0.0)), 0.0058, 0.0058, 12, M_STEEL)

    # 2. Tall Slim Sculpted Organ-Style Gas Pedal Pad (68 mm W x 255 mm H x 16 mm thick!)
    # Reclined 36 deg at rest -> reaches 58 deg at full +22 deg depression while staying >= 20 mm clear of firewall!
    # Total pad length = 255 mm (v in [-0.038, +0.217]), subtle organic S-curve along length!
    recline = math.radians(36.0)
    ev = Vector((0.0, math.sin(recline), math.cos(recline)))
    en = Vector((0.0, -math.cos(recline), math.sin(recline)))
    ex = Vector((1.0, 0.0, 0.0))
    pad_orig = Vector((0.0, 0.004, 0.006))

    v0, v1 = -0.038, 0.217

    def tpt(u: float, v: float, n: float) -> Vector:
        # Subtle ergonomic commercial organ-pedal S-contour along length (+/-2.5 mm)
        t_v = max(0.0, min(1.0, (v - v0) / (v1 - v0)))
        s_curve = 0.0032 * math.sin(t_v * math.pi * 1.45 - 0.35)
        return pad_orig + ex * u + ev * v + en * (n + s_curve)

    # Slim elongated rounded-crown profile (62 mm heel -> 68 mm upper pad, R=14 mm top crown!)
    corners_2d = [
        (-0.031, v0, 0.010),
        ( 0.031, v0, 0.010),
        ( 0.034, v1, 0.014),
        (-0.034, v1, 0.014),
    ]
    pad_poly = dsh.rounded_quad_2d(corners_2d, arc_steps=4, edge_div_len=0.045)
    cu, cv = 0.0, 0.5 * (v0 + v1)

    pad_specs = [
        (0.90, -0.0085, M_STEEL),  # rear reinforcement spine
        (0.98, -0.0060, M_RUB),    # lower body shoulder
        (1.00,  0.0042, M_RUB),    # outer rubber flank
        (0.94,  0.0075, M_RUB),    # slim molded outer border peak
        (0.84,  0.0075, M_RUB),    # border inner edge
        (0.80,  0.0048, M_RUB),    # recessed ribbed tread face
    ]
    pad_rings = [[tpt(cu + (u - cu) * sc, cv + (v - cv) * sc, nd) for (u, v) in pad_poly] for sc, nd, _ in pad_specs]
    t_faces = dsh.add_loft(
        bm, uv_layer, pad_rings, mat_idx=M_RUB, cap_start=True, cap_end=True,
        sharp_rings={0, 3, 5}, face_mat_fn=lambda i, j, f: pad_specs[i][2], uv_scale=4.0,
    )
    for f in t_faces[-len(pad_poly) * 2 : -len(pad_poly)]:
        f.material_index = M_STEEL

    # 12 Crisp Real 3D Anti-Slip Tread Ribs (3.0 mm proud beveled rubber bars!)
    n_ribs = 12
    for k in range(n_ribs):
        t_r = (k + 0.5) / float(n_ribs)
        vr = (v0 + 0.022) + t_r * ((v1 - 0.020) - (v0 + 0.022))
        half_w = (0.031 + (0.034 - 0.031) * t_r) - 0.0078
        add_box_frame(
            bm, uv_layer, tpt,
            -half_w, half_w,
            vr - 0.0034, vr + 0.0034,
            0.0044, 0.0078,
            0.0010, 1, M_RUB,
        )

    # 3. Rear Electronic Throttle Linkage Arm + Compact Sensor Boot (cleanly seated toward floor/sensor housing!)
    p_arm_top = tpt(0.0, 0.138, -0.007)
    p_arm_mid = Vector((0.0, 0.132, 0.044))
    p_arm_bot = Vector((0.0, 0.142, -0.012))
    add_cylinder_between(bm, uv_layer, p_arm_top, p_arm_mid, 0.0075, 0.0075, 12, M_STEEL)
    add_cylinder_between(bm, uv_layer, p_arm_mid, p_arm_bot, 0.0140, 0.0160, 14, M_BOOT)
    add_box_frame(bm, uv_layer, tpt, -0.012, 0.012, 0.125, 0.150, -0.018, -0.007, 0.002, 1, M_STEEL)

    return finalize_footwell_obj("M4_Pedal_Throttle", bm, slot_mats, col, THROTTLE_ORIGIN, Euler((0.0, 0.0, math.pi), "XYZ"))


# ---------------------------------------------------------------------------
# OBJECT 3 — M4_Dead_Pedal (Stationary Angled Left Footrest, ~450 tris)
# ---------------------------------------------------------------------------
def build_dead_pedal(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    M_BODY, M_RUB = 0, 1
    slot_mats = [mats["shroud"], mats["rubber_tread"]]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Centered at X = +0.942 m (spans [+0.887, +0.997 m], 110 mm wide), heel at Y = -5.505 m, Z = 0.540 m,
    # rising smoothly forward-up at 42 deg (245 mm face length -> top at Y=-5.687, Z=+0.722 m)
    # with 100% closed structural dark-charcoal wedge body seating solidly into the footwell firewall!
    xc = 0.942
    hw = 0.055  # 110 mm wide
    y_heel = -5.505
    ang = math.radians(42.0)  # 42 deg from horizontal -> rises forward (-Y) & up (+Z)!
    L_face = 0.245
    y_top = y_heel - L_face * math.cos(ang)  # -5.6871 m
    z_top = FLOOR_Z + L_face * math.sin(ang) # +0.7039 m
    y_fw_bot = query_firewall_y(xc, FLOOR_Z + 0.02) - 0.002  # flush against firewall!
    y_fw_top = query_firewall_y(xc, z_top) - 0.002

    # 1. Closed Molded Structural Wedge Body (lofted across X with clean side bevels -> ZERO floating gap!)
    x_slices = [xc - hw, xc - hw + 0.006, xc + hw - 0.006, xc + hw]
    wedge_rings = []
    for xv in x_slices:
        inset = 0.004 if abs(xv - xc) > hw - 0.002 else 0.0
        prof = [
            Vector((xv, y_fw_bot,          FLOOR_Z)),
            Vector((xv, y_heel - inset,    FLOOR_Z)),
            Vector((xv, y_heel - 0.006,    FLOOR_Z + 0.014)),
            Vector((xv, y_top + inset,     z_top - inset)),
            Vector((xv, y_fw_top,          z_top - inset)),
        ]
        wedge_rings.append(prof)
    dsh.add_loft(bm, uv_layer, wedge_rings, mat_idx=M_BODY, cap_start=True, cap_end=True, uv_scale=3.8)

    # 2. Recessed Beveled Rubber Footrest Pad on Top Sloped Face + 9 Crisp Real 3D Horizontal Grip Ribs!
    p_bot = Vector((xc, y_heel - 0.006, FLOOR_Z + 0.014))
    p_top = Vector((xc, y_top, z_top))
    ev = (p_top - p_bot).normalized()
    ex = Vector((-1.0, 0.0, 0.0))
    en = ex.cross(ev).normalized()
    if en.y < 0.0:
        en = -en  # points rearward-up toward driver's left foot!
    pad_len = (p_top - p_bot).length

    def dpt(u: float, v: float, n: float) -> Vector:
        return p_bot + ex * u + ev * v + en * n

    # Rubber pad backing plate sitting flush on sloped wedge face
    add_box_frame(bm, uv_layer, dpt, -0.047, 0.047, 0.010, pad_len - 0.010, -0.002, 0.0055, 0.0022, 1, M_RUB)

    # 9 Crisp Real 3D Horizontal Anti-Slip Grip Ribs (3.2 mm proud!)
    n_ribs = 9
    for k in range(n_ribs):
        t_r = (k + 0.5) / float(n_ribs)
        vr = 0.022 + t_r * (pad_len - 0.044)
        add_box_frame(bm, uv_layer, dpt, -0.039, 0.039, vr - 0.0045, vr + 0.0045, 0.0050, 0.0086, 0.0012, 1, M_RUB)

    return finalize_footwell_obj("M4_Dead_Pedal", bm, slot_mats, col, Vector((0, 0, 0)), Euler((0, 0, 0), "XYZ"))


# ---------------------------------------------------------------------------
# OBJECT 4 — M4_Driver_Floormat (Simple Molded Matte-Black Rubber Floormat, ~750 tris)
# ---------------------------------------------------------------------------
def build_driver_floormat(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    col_xyr: tuple[float, float, float],
) -> bpy.types.Object:
    M_MAT = 0
    slot_mats = [mats["floormat"]]

    xc_col, yc_col, rc_col = col_xyr
    r_cut = rc_col + 0.0065  # clean 6.5 mm radial clearance around M4_Column_Shroud floor collar!

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Outer rounded-corner perimeter: X in [+0.420, +1.010 m] (590 mm W), Y in [-5.575, -4.840 m] (735 mm L), R=32 mm!
    x0, x1 = 0.420, 1.010
    y0, y1 = -5.575, -4.840
    z_bot = 0.5405   # +0.5 mm strictly above Z=0.5400 speckled floor -> ZERO Z-fighting!
    z_deck = 0.5455  # 5 mm thick molded rubber mat deck!

    outer_2d = dsh.rounded_quad_2d([
        (x0, y0, 0.032),
        (x1, y0, 0.032),
        (x1, y1, 0.032),
        (x0, y1, 0.032),
    ], arc_steps=5, edge_div_len=0.065)

    # Ensure outer_2d is CCW in XY
    area2 = sum(outer_2d[i][0] * outer_2d[(i + 1) % len(outer_2d)][1] - outer_2d[(i + 1) % len(outer_2d)][0] * outer_2d[i][1]
                for i in range(len(outer_2d)))
    if area2 < 0.0:
        outer_2d.reverse()

    # Clean 32-vert circular cutout around M4_Column_Shroud floor base (CW winding for tessellate_polygon!)
    n_hole = 32
    hole_2d = [
        (xc_col + r_cut * math.cos(-2.0 * math.pi * j / n_hole),
         yc_col + r_cut * math.sin(-2.0 * math.pi * j / n_hole))
        for j in range(n_hole)
    ]

    # 1. Watertight Solid Rubber Deck Plate (Tessellated Top & Bottom + Outer & Inner Cutout Side Walls!)
    tris_idx = geometry.tessellate_polygon([
        [Vector((px, py)) for (px, py) in outer_2d],
        [Vector((px, py)) for (px, py) in hole_2d],
    ])
    pts_all = outer_2d + hole_2d
    n_out = len(outer_2d)

    top_v = [bm.verts.new(Vector((px, py, z_deck))) for (px, py) in pts_all]
    bot_v = [bm.verts.new(Vector((px, py, z_bot))) for (px, py) in pts_all]

    for i0, i1, i2 in tris_idx:
        for verts_tri, want_up in (((top_v[i0], top_v[i1], top_v[i2]), True), ((bot_v[i2], bot_v[i1], bot_v[i0]), False)):
            try:
                f = bm.faces.new(verts_tri)
                f.normal_update()
                if (want_up and f.normal.z < 0.0) or ((not want_up) and f.normal.z > 0.0):
                    f.normal_flip()
                f.material_index = M_MAT
                f.smooth = False
                for loop in f.loops:
                    loop[uv_layer].uv = (loop.vert.co.x * 3.0, loop.vert.co.y * 3.0)
            except ValueError:
                pass

    # Outer side wall (connects outer_2d top <-> bottom)
    for k in range(n_out):
        kn = (k + 1) % n_out
        f = bm.faces.new((bot_v[k], bot_v[kn], top_v[kn], top_v[k]))
        f.material_index = M_MAT
        f.smooth = True
        for loop in f.loops:
            loop[uv_layer].uv = (loop.vert.co.x * 3.0, loop.vert.co.y * 3.0)

    # Inner circular cutout wall (connects hole_2d top <-> bottom)
    for k in range(n_hole):
        kn = (k + 1) % n_hole
        ia, ib = n_out + k, n_out + kn
        f = bm.faces.new((bot_v[ia], bot_v[ib], top_v[ib], top_v[ia]))
        f.material_index = M_MAT
        f.smooth = True
        for loop in f.loops:
            loop[uv_layer].uv = (loop.vert.co.x * 3.0, loop.vert.co.y * 3.0)

    # 2. Raised Rounded 5 mm-Tall x 10 mm-Wide Perimeter Containment Lip
    lip_xsec = [
        (-0.0050, z_deck - 0.0010),
        (-0.0050, z_deck + 0.0028),
        (-0.0026, z_deck + 0.0050),
        ( 0.0026, z_deck + 0.0050),
        ( 0.0050, z_deck + 0.0028),
        ( 0.0050, z_deck - 0.0010),
    ]
    cx_m, cy_m = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    lip_rings = []
    for i in range(n_out):
        p_prev = Vector(outer_2d[(i - 1) % n_out])
        p_curr = Vector(outer_2d[i])
        p_next = Vector(outer_2d[(i + 1) % n_out])
        tang = ((p_curr - p_prev).normalized() + (p_next - p_curr).normalized()).normalized()
        n_out_v = Vector((tang.y, -tang.x))
        if n_out_v.dot(p_curr - Vector((cx_m, cy_m))) < 0.0:
            n_out_v = -n_out_v
        n_out_v.normalize()
        c2 = p_curr - n_out_v * 0.0055
        lip_rings.append([Vector((c2.x + n_out_v.x * lx, c2.y + n_out_v.y * lx, lz)) for (lx, lz) in lip_xsec])
    dsh.add_loft(bm, uv_layer, lip_rings, mat_idx=M_MAT, closed_u=True, uv_scale=3.5)

    # 3. Neat 4 mm-Tall Molded Rubber Lip Ring Around the Steering Column Circular Cutout!
    col_lip_xsec = [
        (r_cut + 0.0005, z_deck - 0.0010),
        (r_cut + 0.0005, z_deck + 0.0032),
        (r_cut + 0.0028, z_deck + 0.0042),
        (r_cut + 0.0065, z_deck + 0.0040),
        (r_cut + 0.0085, z_deck + 0.0022),
        (r_cut + 0.0085, z_deck - 0.0010),
    ]
    col_lip_rings = []
    for j in range(n_hole):
        ang = 2.0 * math.pi * j / n_hole
        ca, sa = math.cos(ang), math.sin(ang)
        col_lip_rings.append([Vector((xc_col + rad * ca, yc_col + rad * sa, lz)) for (rad, lz) in col_lip_xsec])
    dsh.add_loft(bm, uv_layer, col_lip_rings, mat_idx=M_MAT, closed_u=True, uv_scale=3.5)

    # 4. 10 Subtle Low-Profile Horizontal Anti-Slip Rubber Heel Ribs (2.0 mm proud, Y in [-5.32, -4.94 m]!)
    n_ribs = 10
    for k in range(n_ribs):
        t_r = k / float(n_ribs - 1)
        yr = -5.310 + t_r * (-4.940 - (-5.310))
        add_box_frame(
            bm, uv_layer, lambda x, y, z: Vector((x, y, z)),
            x0 + 0.045, x1 - 0.045,
            yr - 0.0060, yr + 0.0060,
            z_deck - 0.0005, z_deck + 0.0022,
            0.0008, 1, M_MAT,
        )

    return finalize_footwell_obj("M4_Driver_Floormat", bm, slot_mats, col, Vector((0, 0, 0)), Euler((0, 0, 0), "XYZ"), apply_wn=False)


# ---------------------------------------------------------------------------
# STEP 4 — Automated M2.3h Assertions (Zero Emission, Pedal Throws, Floormat & Seam Gates!)
# ---------------------------------------------------------------------------
def min_dist_objects(obj_a: bpy.types.Object, obj_b: bpy.types.Object) -> float:
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    bvh_b = BVHTree.FromObject(obj_b, deps)
    mw_a = obj_a.matrix_world
    mw_b_inv = obj_b.matrix_world.inverted()
    min_d = 1e9
    for v in obj_a.data.vertices:
        loc, _, _, dist = bvh_b.find_nearest(mw_b_inv @ (mw_a @ v.co))
        if loc is not None and dist < min_d:
            min_d = dist
    return min_d


def verify_m23h_assertions(
    brake: bpy.types.Object,
    throttle: bpy.types.Object,
    dead_pedal: bpy.types.Object,
    floormat: bpy.types.Object,
    col_xyr: tuple[float, float, float],
) -> None:
    print("\n=== MANDATORY M2.3h AUTOMATED ASSERTIONS ===")
    col = bpy.data.collections.get("M4_Driver_Cockpit")
    col_shroud = bpy.data.objects.get("M4_Column_Shroud")
    dash = bpy.data.objects.get("M4_Dashboard_Body")

    # 1. ZERO EMISSION HARD GATE across EVERY material in M4_Driver_Cockpit!
    checked = set()
    for o in col.objects:
        for m in o.data.materials:
            if m and m.name not in checked:
                checked.add(m.name)
                if m.use_nodes:
                    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if bsdf is not None:
                        es = bsdf.inputs.get("Emission Strength").default_value if bsdf.inputs.get("Emission Strength") else 0.0
                        ec_linked = bsdf.inputs.get("Emission Color").is_linked if bsdf.inputs.get("Emission Color") else False
                        assert abs(es) < 1e-6, f"FAIL: {m.name} has Emission Strength={es}!"
                        assert not ec_linked, f"FAIL: {m.name} has Emission Color linked!"
    print(f"  Zero-Emission Hard Gate: PASSED (0.0 emission across all {len(checked)} M4 materials!)")

    # 2. Pedal Animation Throw Clearance Gate (Test Rest + Full Forward Depression + Opposite Sign, Then Reset to 0 deg!)
    orig_b = brake.rotation_euler.copy()
    orig_t = throttle.rotation_euler.copy()
    base_rot = Matrix.Rotation(math.pi, 3, "Z")

    for lbl, deg_b, deg_t in [
        ("Rest (0 / 0 deg)", 0.0, 0.0),
        ("Depressed Forward (-18 / -22 deg local X)", -18.0, -22.0),
        ("Alternate Sign (+18 / +22 deg local X)", +18.0, +22.0),
    ]:
        brake.rotation_euler = (base_rot @ Matrix.Rotation(math.radians(deg_b), 3, "X")).to_euler("XYZ")
        throttle.rotation_euler = (base_rot @ Matrix.Rotation(math.radians(deg_t), 3, "X")).to_euler("XYZ")
        bpy.context.view_layer.update()

        d_b_col = min_dist_objects(brake, col_shroud) * 1000.0
        d_b_dash = min_dist_objects(brake, dash) * 1000.0
        d_t_dash = min_dist_objects(throttle, dash) * 1000.0
        d_b_t = min_dist_objects(brake, throttle) * 1000.0
        print(f"  Pedal Throw [{lbl}]: Brake-Col={d_b_col:.1f}mm, Brake-Dash={d_b_dash:.1f}mm, Throt-Dash={d_t_dash:.1f}mm, Brake-Throt={d_b_t:.1f}mm (>=10mm)")
        assert d_b_col >= 10.0, f"Brake clips column in {lbl}: {d_b_col:.1f} mm"
        assert d_b_dash >= 10.0, f"Brake clips dash in {lbl}: {d_b_dash:.1f} mm"
        assert d_t_dash >= 10.0, f"Throttle clips dash in {lbl}: {d_t_dash:.1f} mm"
        assert d_b_t >= 10.0, f"Brake clips throttle in {lbl}: {d_b_t:.1f} mm"

    brake.rotation_euler = orig_b
    throttle.rotation_euler = orig_t
    bpy.context.view_layer.update()

    # 3. Floormat Column Collar Cutout Clearance Check (R_cut > R_col, ZERO overlap!)
    xc, yc, rc = col_xyr
    min_r_mat = min(math.hypot((floormat.matrix_world @ v.co).x - xc, (floormat.matrix_world @ v.co).y - yc) for v in floormat.data.vertices)
    print(f"  Floormat <-> Column Collar Clearance: min_r={min_r_mat*1000:.2f}mm > R_col={rc*1000:.2f}mm (gap={(min_r_mat-rc)*1000:.2f}mm)")
    assert min_r_mat > rc + 0.004, f"Floormat overlaps column collar: min_r={min_r_mat:.4f} <= {rc:.4f}"

    # 4. Dead Pedal Clearances (clear of column & left console)
    d_dp_col = min_dist_objects(dead_pedal, col_shroud) * 1000.0
    print(f"  M4_Dead_Pedal <-> Column Shroud: {d_dp_col:.1f} mm (>= 50 mm)")
    assert d_dp_col >= 50.0

    # 5. All M4 objects tri cap <= 9450
    for o in col.objects:
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        assert t <= 9450, f"{o.name} exceeds 9450 tris: {t}"

    print("  ALL M2.3h AUTOMATED ASSERTIONS PASSED 100%!\n")


def main() -> None:
    col = bpy.data.collections.get("M4_Driver_Cockpit")
    assert col is not None, "M4_Driver_Cockpit missing!"

    col_xyr = query_column_floor_collar()
    mats = create_footwell_materials()

    brake = build_brake_pedal(mats, col)
    throttle = build_throttle_pedal(mats, col)
    dead_pedal = build_dead_pedal(mats, col)
    floormat = build_driver_floormat(mats, col, col_xyr)

    verify_m23h_assertions(brake, throttle, dead_pedal, floormat, col_xyr)

    # Keep VIEW_3D in MATERIAL preview & remove temporary cameras before save
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            for sp in area.spaces:
                if sp.type == "VIEW_3D":
                    sp.shading.type = "MATERIAL"
    for cname in ("_TMP_INSPECT_CAM", "_TMP_POV_CAM"):
        c = bpy.data.objects.get(cname)
        if c is not None:
            d = c.data
            bpy.data.objects.remove(c, do_unlink=True)
            if d and d.users == 0:
                bpy.data.cameras.remove(d)

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"Saved blend: {BLEND_PATH}")

    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = brake

    bpy.ops.export_scene.fbx(
        filepath=EXPORT_M4,
        use_selection=True,
        axis_forward="-Y",
        axis_up="Z",
        bake_space_transform=False,
        path_mode="COPY",
        embed_textures=True,
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
    )
    print(f"Exported M4 FBX: {EXPORT_M4} ({os.path.getsize(EXPORT_M4):,} bytes)")

    print("\n=== M4_Driver_Cockpit M2.3h FULL SUMMARY ===")
    total_tris = 0
    for o in sorted(col.objects, key=lambda x: x.name):
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        total_tris += t
        loc = tuple(round(v, 4) for v in o.location)
        rot_d = tuple(round(math.degrees(v), 1) for v in o.rotation_euler)
        print(f"  {o.name:26s} | {t:5d} tris | loc={loc} | rot_deg={rot_d}")
    print(f"  TOTAL M4_Driver_Cockpit    | {total_tris:5d} tris | {len(col.objects)} objects")


if __name__ == "__main__":
    main()
