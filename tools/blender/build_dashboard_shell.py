"""Idempotent DriverPOV-aligned bare-console hero builder for M4_Dashboard_Body (M2.3e-2).

Rebuilds ONLY M4_Dashboard_Body inside M4_Driver_Cockpit — 100% bare sculpted King Long
3-panel horseshoe wraparound console shell with ZERO buttons, ZERO gauges, ZERO screens,
ZERO levers, and ZERO pedals:
  - Exact 39.8-deg backward-tilted Center Panel (CL/CR hinges, 450x352 mm, 72mm deep empty
    arched gauge tunnel rising +9.2 cm visibly ABOVE top steering-wheel rim from DriverPOV!)
  - Huge Right Wraparound Wing (~342x352 mm, wrapped rearward beside 3 o'clock of wheel,
    hugging flush inside M3_Driver_Partition half-door with ZERO wall clipping!)
  - Tall Left Wraparound Wing (288x352 mm, wrapped 40 deg rearward beside 9 o'clock of wheel!)
  - Sleek non-blocking upper soft-touch dash cowl (+45 mm visor cap, dynamic windshield kiss)
  - Prominent stepped lower-right matte console terrace (195 mm tall) + solid light-gray pedestal
  - Lower-left stepped shelf + continuous left-side driver console shell (Z=0.865 m to Y=-4.00 m)
  - Solid under-wheel knee bolster (with column clearance arch) + sealed angled footwell firewall
  - Full-width passenger-side front dash brow & light-gray lower service bulkhead (clears door & fire ext)

Runs automated DriverPOV sightline, windshield poke-through, door clearance, column clearance,
and full animated stalk throw assertions, packs textures, saves blend, and exports M4_Cockpit.fbx.
"""

from __future__ import annotations

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

TEX_DIR = r"C:\BRT Project\assets\textures\cockpit"
BLEND_PATH = r"C:\BRT Project\assets\blender\KingLong_XMQ6127AGW_M2.blend"
EXPORT_PATH = r"C:\BRT Project\assets\exports\KingLong_XMQ6127AGW_M4_Cockpit.fbx"

# Locked scene & DriverPOV references
DRIVER_EYE = Vector((0.760, -4.520, 1.560))
P_HUB = Vector((0.760, -5.035, 1.085))
TILT_RAD = math.radians(30.0)
R_COL = Matrix((
    (-1.0,  0.0,                 0.0),
    ( 0.0, -math.cos(TILT_RAD),  math.sin(TILT_RAD)),
    ( 0.0,  math.sin(TILT_RAD),  math.cos(TILT_RAD)),
))
DRIVER_FLOOR_Z = 0.540
ENTRY_FLOOR_Z = 0.346

# Locked Exact 3-Panel Wraparound Hinge & Outer Corner Coordinates!
CL_TOP = Vector((0.990, -5.525, 1.145))
CL_BOT = Vector((0.990, -5.300, 0.875))
CR_TOP = Vector((0.540, -5.525, 1.145))
CR_BOT = Vector((0.540, -5.300, 0.875))

# Left Wing (288 mm diag W x 352 mm diag H, wrapped 40 deg rearward beside 9 o'clock!)
LO_TOP = Vector((1.210, -5.340, 1.115))
LO_BOT = Vector((1.210, -5.115, 0.845))

# Right Wing (HUGE sweeping hero trapezoid wrapped sharply back beside 3 o'clock of wheel,
# hugging flush inside M3_Driver_Partition cab half-door X = +0.298 with ZERO wall clipping!)
RO_TOP = Vector((0.302, -5.280, 1.105))
RO_BOT = Vector((0.302, -5.055, 0.835))

# Material slot indices on M4_Dashboard_Body
M_SOFT = 0    # MAT_Dash_SoftTouch_Dark
M_SILVER = 1  # MAT_Dash_Brushed_Silver
M_TUNNEL = 2  # MAT_Dash_Tunnel_Matte
M_LCONS = 3   # MAT_Dash_LeftConsole_Trim
M_WALL = 4    # MAT_Cabin_Wall_LightGray


def smoothstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-9:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# 1. Materials (Cool Bright Satin Brushed Silver + Matte Soft-Touch)
# ---------------------------------------------------------------------------
def load_image_fresh(filepath: str, colorspace: str = "sRGB") -> bpy.types.Image:
    name = os.path.basename(filepath)
    img = bpy.data.images.get(name)
    if img is not None:
        if img.packed_file is not None:
            img.unpack(method="REMOVE")
        img.filepath = filepath
        img.reload()
    else:
        img = bpy.data.images.load(filepath, check_existing=True)
        img.name = name
    img.colorspace_settings.name = colorspace
    return img


def get_or_create_mat(name: str) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat


def set_bsdf(bsdf: bpy.types.Node, key: str, val) -> None:
    inp = bsdf.inputs.get(key)
    if inp is not None:
        inp.default_value = val


def create_dash_materials() -> list[bpy.types.Material]:
    # 0. MAT_Dash_SoftTouch_Dark
    m_soft = get_or_create_mat("MAT_Dash_SoftTouch_Dark")
    nt = m_soft.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (400, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (100, 0)
    set_bsdf(bsdf, "Base Color", (0.036, 0.039, 0.044, 1.0))
    set_bsdf(bsdf, "Roughness", 0.54)
    set_bsdf(bsdf, "Specular IOR Level", 0.48)
    set_bsdf(bsdf, "Metallic", 0.0)
    uv = nt.nodes.new("ShaderNodeTexCoord"); uv.location = (-620, -100)
    tex_b = nt.nodes.new("ShaderNodeTexImage"); tex_b.location = (-340, -100)
    tex_b.image = load_image_fresh(os.path.join(TEX_DIR, "dash_softtouch_grain_bump.png"), "Non-Color")
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (-80, -100)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.0012
    nt.links.new(uv.outputs["UV"], tex_b.inputs["Vector"])
    nt.links.new(tex_b.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_soft.diffuse_color = (0.050, 0.054, 0.060, 1.0)
    m_soft.roughness = 0.54
    m_soft.metallic = 0.0

    # 1. MAT_Dash_Brushed_Silver — Crisp COOL satin brushed aluminum (NOT warm/brown!)
    m_silver = get_or_create_mat("MAT_Dash_Brushed_Silver")
    nt = m_silver.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (420, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (120, 0)
    set_bsdf(bsdf, "Metallic", 0.56)
    set_bsdf(bsdf, "Roughness", 0.33)
    set_bsdf(bsdf, "Specular IOR Level", 0.65)
    uv = nt.nodes.new("ShaderNodeTexCoord"); uv.location = (-640, 0)
    tex_c = nt.nodes.new("ShaderNodeTexImage"); tex_c.location = (-350, 160)
    tex_c.image = load_image_fresh(os.path.join(TEX_DIR, "dash_brushed_silver_albedo.png"), "sRGB")
    tex_b = nt.nodes.new("ShaderNodeTexImage"); tex_b.location = (-350, -140)
    tex_b.image = load_image_fresh(os.path.join(TEX_DIR, "dash_brushed_silver_bump.png"), "Non-Color")
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (-80, -140)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.0008
    nt.links.new(uv.outputs["UV"], tex_c.inputs["Vector"])
    nt.links.new(uv.outputs["UV"], tex_b.inputs["Vector"])
    nt.links.new(tex_c.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_b.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_silver.diffuse_color = (0.74, 0.77, 0.81, 1.0)
    m_silver.metallic = 0.56
    m_silver.roughness = 0.33

    # 2. MAT_Dash_Tunnel_Matte
    m_tun = get_or_create_mat("MAT_Dash_Tunnel_Matte")
    nt = m_tun.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (300, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (0, 0)
    set_bsdf(bsdf, "Base Color", (0.020, 0.022, 0.025, 1.0))
    set_bsdf(bsdf, "Roughness", 0.78)
    set_bsdf(bsdf, "Specular IOR Level", 0.30)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_tun.diffuse_color = (0.030, 0.032, 0.036, 1.0)
    m_tun.roughness = 0.78

    # 3. MAT_Dash_LeftConsole_Trim
    m_lcons = get_or_create_mat("MAT_Dash_LeftConsole_Trim")
    nt = m_lcons.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (300, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (0, 0)
    set_bsdf(bsdf, "Base Color", (0.14, 0.15, 0.17, 1.0))
    set_bsdf(bsdf, "Metallic", 0.45)
    set_bsdf(bsdf, "Roughness", 0.36)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_lcons.diffuse_color = (0.16, 0.17, 0.19, 1.0)
    m_lcons.metallic = 0.45
    m_lcons.roughness = 0.36

    # 4. MAT_Cabin_Wall_LightGray (reused!)
    m_wall = bpy.data.materials.get("MAT_Cabin_Wall_LightGray")
    if m_wall is None:
        m_wall = get_or_create_mat("MAT_Cabin_Wall_LightGray")
        nt = m_wall.node_tree
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        set_bsdf(bsdf, "Base Color", (0.76, 0.78, 0.80, 1.0))
        set_bsdf(bsdf, "Roughness", 0.52)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        m_wall.diffuse_color = (0.76, 0.78, 0.80, 1.0)

    return [m_soft, m_silver, m_tun, m_lcons, m_wall]


# ---------------------------------------------------------------------------
# Dynamic Windshield & Body Shell Inner Boundary Query
# ---------------------------------------------------------------------------
class ExteriorBoundary:
    def __init__(self) -> None:
        deps = bpy.context.evaluated_depsgraph_get()
        self.targets = []
        for name in ("M1_Glass_Windshield", "M1_Body_Shell_Base"):
            obj = bpy.data.objects.get(name)
            if obj is not None:
                mw = obj.matrix_world.copy()
                self.targets.append((BVHTree.FromObject(obj, deps), mw, mw.inverted()))

    def safe_front_y(self, x: float, z: float, margin: float = 0.018) -> float:
        orig = Vector((x, -5.0, z))
        ray_d = Vector((0.0, -1.0, 0.0))
        hits = []
        for bvh, mw, inv in self.targets:
            loc, _, _, _ = bvh.ray_cast(inv @ orig, (inv.to_3x3() @ ray_d).normalized(), 2.0)
            if loc is not None:
                hits.append((mw @ loc).y)
        if z < 1.18:
            orig2 = Vector((x, -5.0, 1.18))
            for bvh, mw, inv in self.targets:
                loc, _, _, _ = bvh.ray_cast(inv @ orig2, (inv.to_3x3() @ ray_d).normalized(), 2.0)
                if loc is not None:
                    hits.append((mw @ loc).y)
        fallback = -5.935 + 0.105 * (abs(x) / 1.212) ** 3.2
        if not hits:
            return fallback
        return max(max(hits) + margin, fallback)


# ---------------------------------------------------------------------------
# Clean Closed-Manifold Geometry Helpers
# ---------------------------------------------------------------------------
def triplanar_uv(co: Vector, normal: Vector, scale: float = 3.2) -> tuple[float, float]:
    ax, ay, az = abs(normal.x), abs(normal.y), abs(normal.z)
    if az >= ax and az >= ay:
        return (co.x * scale, co.y * scale)
    elif ay >= ax:
        return (co.x * scale, co.z * scale)
    return (co.y * scale, co.z * scale)


def add_loft(
    bm: bmesh.types.BMesh,
    uv_layer,
    rings: list[list[Vector]],
    mat_idx: int = M_SOFT,
    closed_u: bool = False,
    cap_start: bool = False,
    cap_end: bool = False,
    sharp_rings: set[int] | None = None,
    face_mat_fn=None,
    uv_scale: float = 3.2,
    silver_h: Vector | None = None,
    silver_v: Vector | None = None,
) -> list[bmesh.types.BMFace]:
    bm_rings = [[bm.verts.new(p) for p in ring] for ring in rings]
    n_r = len(bm_rings)
    n_c = len(bm_rings[0])
    faces: list[bmesh.types.BMFace] = []
    u_lim = n_r if closed_u else n_r - 1

    def set_uv(f: bmesh.types.BMFace) -> None:
        f.normal_update()
        if f.material_index == M_SILVER and silver_h is not None and silver_v is not None:
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (co.dot(silver_h) * 2.2, co.dot(silver_v) * 2.2)
        else:
            for loop in f.loops:
                loop[uv_layer].uv = triplanar_uv(loop.vert.co, f.normal, uv_scale)

    for i in range(u_lim):
        r0 = bm_rings[i]
        r1 = bm_rings[(i + 1) % n_r]
        for j in range(n_c):
            jn = (j + 1) % n_c
            try:
                f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            except ValueError:
                continue
            f.material_index = face_mat_fn(i, j, f) if face_mat_fn else mat_idx
            f.smooth = True
            set_uv(f)
            faces.append(f)

    if sharp_rings:
        for idx in sharp_rings:
            ring = bm_rings[idx % n_r]
            for j in range(n_c):
                e = bm.edges.get((ring[j], ring[(j + 1) % n_c]))
                if e is not None:
                    e.smooth = False

    if cap_start:
        ctr = sum((v.co for v in bm_rings[0]), Vector((0, 0, 0))) / float(n_c)
        vc = bm.verts.new(ctr)
        for j in range(n_c):
            jn = (j + 1) % n_c
            try:
                f = bm.faces.new((vc, bm_rings[0][jn], bm_rings[0][j]))
                f.material_index = mat_idx
                f.smooth = False
                set_uv(f)
                faces.append(f)
            except ValueError:
                pass

    if cap_end:
        ctr = sum((v.co for v in bm_rings[-1]), Vector((0, 0, 0))) / float(n_c)
        vc = bm.verts.new(ctr)
        for j in range(n_c):
            jn = (j + 1) % n_c
            try:
                f = bm.faces.new((vc, bm_rings[-1][j], bm_rings[-1][jn]))
                f.material_index = mat_idx
                f.smooth = False
                set_uv(f)
                faces.append(f)
            except ValueError:
                pass
    return faces


def add_beveled_box(
    bm: bmesh.types.BMesh,
    uv_layer,
    corners_8: list[Vector],
    bevel_width: float,
    bevel_segs: int,
    mat_idx: int,
    uv_scale: float = 3.2,
    silver_h: Vector | None = None,
    silver_v: Vector | None = None,
) -> None:
    tmp = bmesh.new()
    vs = [tmp.verts.new(p) for p in corners_8]
    for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        tmp.faces.new([vs[i] for i in q])
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    if bevel_width > 1e-5 and bevel_segs > 0:
        bmesh.ops.bevel(
            tmp,
            geom=list(tmp.edges),
            offset=bevel_width,
            offset_type="OFFSET",
            segments=bevel_segs,
            profile=0.55,
            affect="EDGES",
            clamp_overlap=True,
        )
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    tmp.verts.index_update()
    vmap = {v.index: bm.verts.new(v.co.copy()) for v in tmp.verts}
    for f in tmp.faces:
        try:
            nf = bm.faces.new([vmap[v.index] for v in f.verts])
            nf.material_index = mat_idx
            nf.smooth = True
            nf.normal_update()
            for loop in nf.loops:
                if mat_idx == M_SILVER and silver_h is not None and silver_v is not None:
                    loop[uv_layer].uv = (loop.vert.co.dot(silver_h) * 2.2, loop.vert.co.dot(silver_v) * 2.2)
                else:
                    loop[uv_layer].uv = triplanar_uv(loop.vert.co, nf.normal, uv_scale)
        except ValueError:
            pass
    tmp.free()


def add_screw_dimple(
    bm: bmesh.types.BMesh,
    uv_layer,
    center: Vector,
    normal: Vector,
    u_ax: Vector,
    v_ax: Vector,
    radius: float = 0.0038,
) -> None:
    n = 10
    rings = []
    for rad, off in ((radius * 1.15, -0.0012), (radius, 0.0005), (radius * 0.60, -0.0012)):
        ring = [
            center + normal * off + (u_ax * math.cos(2 * math.pi * j / n) + v_ax * math.sin(2 * math.pi * j / n)) * rad
            for j in range(n)
        ]
        rings.append(ring)
    add_loft(bm, uv_layer, rings, mat_idx=M_TUNNEL, cap_start=True, cap_end=True)


def rounded_quad_2d(
    corners_ccw: list[tuple[float, float, float]],
    arc_steps: int = 5,
    edge_div_len: float = 0.055,
) -> list[tuple[float, float]]:
    """Smooth CCW rounded polygon from (u, v, corner_radius) tuples with subdivided straights."""
    n = len(corners_ccw)
    arcs: list[list[tuple[float, float]]] = []
    for i in range(n):
        x, y, r = corners_ccw[i]
        px, py, _ = corners_ccw[(i - 1) % n]
        nx, ny, _ = corners_ccw[(i + 1) % n]
        v1 = Vector((px - x, py - y))
        v2 = Vector((nx - x, ny - y))
        u1, u2 = v1.normalized(), v2.normalized()
        half_ang = 0.5 * math.acos(max(-0.9999, min(0.9999, u1.dot(u2))))
        td = min(r / math.tan(half_ang), v1.length * 0.44, v2.length * 0.44)
        er = td * math.tan(half_ang)
        t1 = Vector((x, y)) + u1 * td
        t2 = Vector((x, y)) + u2 * td
        bis = (u1 + u2).normalized()
        ctr = Vector((x, y)) + bis * (er / math.sin(half_ang))
        a1 = math.atan2(t1.y - ctr.y, t1.x - ctr.x)
        a2 = math.atan2(t2.y - ctr.y, t2.x - ctr.x)
        da = (a2 - a1 + math.pi) % (2.0 * math.pi) - math.pi
        apts = [(ctr.x + er * math.cos(a1 + da * s / arc_steps), ctr.y + er * math.sin(a1 + da * s / arc_steps))
                for s in range(arc_steps + 1)]
        arcs.append(apts)

    out: list[tuple[float, float]] = []
    for i in range(n):
        a_cur = arcs[i]
        a_nxt = arcs[(i + 1) % n]
        out.extend(a_cur)
        # Subdivide straight segment between end of arc i and start of arc i+1
        p0, p1 = a_cur[-1], a_nxt[0]
        dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        steps = max(1, int(round(dist / edge_div_len)))
        for k in range(1, steps):
            t = k / float(steps)
            out.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
    return out


# ---------------------------------------------------------------------------
# STEP 1 — Exact 3-Panel Hinged Brushed-Silver Wraparound Fascia (39.8-deg Tilt!)
# ---------------------------------------------------------------------------
def build_3panel_silver_fascia(bm: bmesh.types.BMesh, uv_layer) -> dict[str, Vector]:
    """Build Center Panel (w/ 72mm deep arched gauge tunnel), Huge Right Wraparound Wing,
    and Tall Left Wraparound Wing on exact hinged 3D planes. Returns sightline targets."""
    sight_targets: dict[str, Vector] = {}

    # === 1A. CENTER PANEL (450 mm W x 352 mm diag H, tilted 39.8 deg backward from vertical!) ===
    orig_c = 0.25 * (CL_TOP + CL_BOT + CR_TOP + CR_BOT)  # (0.765, -5.4125, 1.010)
    ex_c = (CR_TOP - CL_TOP).normalized()               # (-1, 0, 0) -> Driver Right
    ey_c = (CL_TOP - CL_BOT).normalized()               # (0, -0.6402, +0.7682) -> Up along 39.8-deg slope!
    ez_c = ex_c.cross(ey_c).normalized()                # (0, +0.7682, +0.6402) -> Straight at DriverPOV!
    if ez_c.y < 0.0:
        ez_c = -ez_c

    W_c = (CR_TOP - CL_TOP).length  # 0.450 m
    H_c = (CL_TOP - CL_BOT).length  # 0.3515 m
    sight_targets["Center_Gauge_Tunnel"] = orig_c + ey_c * 0.015 - ez_c * 0.068

    def c_pt(u: float, v: float, n: float) -> Vector:
        return orig_c + ex_c * u + ey_c * v + ez_c * n

    n_rad = 48

    def arch_ring(hw: float, v_bot: float, v_side_top: float, arch_rise: float, r_bot: float) -> list[tuple[float, float]]:
        dense: list[tuple[float, float]] = [(-hw + r_bot, v_bot), (hw - r_bot, v_bot)]
        for k in range(1, 9):
            a = -math.pi * 0.5 + (math.pi * 0.5) * (k / 8.0)
            dense.append(((hw - r_bot) + r_bot * math.cos(a), (v_bot + r_bot) + r_bot * math.sin(a)))
        dense.append((hw, v_side_top))
        for k in range(1, 25):
            ang = math.pi * (k / 24.0)
            dense.append((hw * math.cos(ang), v_side_top + arch_rise * (math.sin(ang) ** 0.85)))
        for k in range(1, 9):
            a = math.pi + (math.pi * 0.5) * (k / 8.0)
            dense.append(((-hw + r_bot) + r_bot * math.cos(a), (v_bot + r_bot) + r_bot * math.sin(a)))
        dense.append(dense[0])
        cum = [0.0]
        for i in range(1, len(dense)):
            cum.append(cum[-1] + math.hypot(dense[i][0] - dense[i - 1][0], dense[i][1] - dense[i - 1][1]))
        total = cum[-1]
        out: list[tuple[float, float]] = []
        for k in range(n_rad):
            s = total * (k / float(n_rad))
            idx = 0
            while idx < len(cum) - 2 and cum[idx + 1] < s:
                idx += 1
            f = (s - cum[idx]) / max(1e-9, cum[idx + 1] - cum[idx])
            out.append((dense[idx][0] * (1 - f) + dense[idx + 1][0] * f,
                        dense[idx][1] * (1 - f) + dense[idx + 1][1] * f))
        return out

    # Outer surround covers full 450x352 mm panel (rising +9.2cm visibly above wheel rim!)
    outer_2d = arch_ring(W_c * 0.5, -H_c * 0.5, H_c * 0.5 - 0.040, 0.048, 0.016)
    # Deeply recessed smooth-arched empty gauge tunnel: 390 mm W x 195 mm H, centered inside upper wheel opening!
    inner_2d = arch_ring(0.195, -0.088, 0.058, 0.049, 0.028)

    tun_specs = [
        (0.00, 1.00, -0.105, M_SOFT,   False),  # 0: solid dark housing backing
        (0.00, 1.00,  0.000, M_SILVER, True),   # 1: brushed-silver outer rim back
        (0.04, 1.00,  0.012, M_SILVER, False),  # 2: beveled silver perimeter lip
        (0.92, 1.00,  0.012, M_SILVER, True),   # 3: flat cool brushed-silver surround face
        (1.00, 1.00,  0.003, M_TUNNEL, True),   # 4: crisp chamfered tunnel entry bezel
        (1.00, 0.99, -0.024, M_TUNNEL, False),  # 5: tunnel front wall
        (1.00, 0.97, -0.052, M_TUNNEL, False),  # 6: tunnel rear wall
        (1.00, 0.95, -0.072, M_TUNNEL, True),   # 7: 72 mm deep tunnel backplate perimeter!
        (1.00, 0.45, -0.072, M_TUNNEL, False),  # 8: inner flat dark empty gauge backplate
    ]
    tun_rings: list[list[Vector]] = []
    tun_sharp = set()
    for idx, (bl, sc, nd, _, is_sh) in enumerate(tun_specs):
        if is_sh:
            tun_sharp.add(idx)
        ring = []
        for j in range(n_rad):
            ou, ov = outer_2d[j]
            iu, iv = inner_2d[j]
            ring.append(c_pt((ou * (1 - bl) + iu * bl) * sc, (ov * (1 - bl) + iv * bl) * sc, nd))
        tun_rings.append(ring)

    tun_faces = add_loft(
        bm, uv_layer, tun_rings, mat_idx=M_TUNNEL, cap_start=True, cap_end=True,
        sharp_rings=tun_sharp, face_mat_fn=lambda i, j, f: tun_specs[i][3],
        silver_h=ex_c, silver_v=ey_c,
    )
    for f in tun_faces[-n_rad * 2 : -n_rad]:
        f.material_index = M_SOFT

    # 4 recessed corner screw dimples on center silver surround
    for su, sv in ((-0.206, -0.148), (0.206, -0.148), (-0.202, 0.125), (0.202, 0.125)):
        add_screw_dimple(bm, uv_layer, c_pt(su, sv, 0.0124), ez_c, ex_c, ey_c)

    # Lower Horizontal Stepped Brushed-Silver Lip (26 mm tall along CL_bot -> CR_bot!)
    sill_c8 = [
        CL_BOT - ez_c * 0.040 - ey_c * 0.014, CR_BOT - ez_c * 0.040 - ey_c * 0.014,
        CR_BOT + ez_c * 0.018 - ey_c * 0.014, CL_BOT + ez_c * 0.018 - ey_c * 0.014,
        CL_BOT - ez_c * 0.040 + ey_c * 0.012, CR_BOT - ez_c * 0.040 + ey_c * 0.012,
        CR_BOT + ez_c * 0.016 + ey_c * 0.012, CL_BOT + ez_c * 0.016 + ey_c * 0.012,
    ]
    add_beveled_box(bm, uv_layer, sill_c8, 0.005, 2, M_SILVER, silver_h=ex_c, silver_v=ey_c)

    # === Helper to Build Exact 4-Corner Planar Hinged Wraparound Wing + Thick Rounded Silver Rim ===
    def build_planar_wing(
        p_in_bot: Vector,
        p_in_top: Vector,
        p_out_bot: Vector,
        p_out_top: Vector,
        is_right_wing: bool,
        rim_width: float,
        rim_proud: float,
        corner_r: float,
        sight_key: str,
    ) -> None:
        # Construct exact orthonormal plane basis from the 4 coplanar corners!
        # v_ax = Hinge Up (parallel to p_in_top - p_in_bot = p_out_top - p_out_bot!)
        v_ax = (p_in_top - p_in_bot).normalized()
        out_vec = p_out_bot - p_in_bot
        # Orthogonalize u_ax cleanly in the plane
        u_raw = out_vec - v_ax * out_vec.dot(v_ax)
        u_ax = u_raw.normalized()
        n_ax = u_ax.cross(v_ax).normalized()
        # Ensure +n_ax always points inward toward DriverPOV!
        mid_pt = 0.25 * (p_in_bot + p_in_top + p_out_bot + p_out_top)
        if n_ax.dot(DRIVER_EYE - mid_pt) < 0.0:
            n_ax = -n_ax

        # Horizontal brush direction always runs Driver-Left -> Driver-Right cleanly!
        h_silver = (u_ax if is_right_wing else -u_ax).normalized()

        # Project the 4 corners onto local (u, v) relative to p_in_bot
        def to_uv(p: Vector) -> tuple[float, float]:
            d = p - p_in_bot
            return (d.dot(u_ax), d.dot(v_ax))

        uv_ib = to_uv(p_in_bot)   # (0, 0)
        uv_it = to_uv(p_in_top)   # (0, H)
        uv_ob = to_uv(p_out_bot)  # (W, dv_bot)
        uv_ot = to_uv(p_out_top)  # (W, dv_top)

        def wpt(u: float, v: float, n: float) -> Vector:
            return p_in_bot + u_ax * u + v_ax * v + n_ax * n

        # Sightline verification target right at center of empty brushed-silver plate!
        cu = 0.25 * (uv_ib[0] + uv_it[0] + uv_ob[0] + uv_ot[0])
        cv = 0.25 * (uv_ib[1] + uv_it[1] + uv_ob[1] + uv_ot[1])
        sight_targets[sight_key] = wpt(cu, cv, 0.002)

        # Inset inner seam by 3 mm from hinge line for a crisp automotive parting crease
        u_pad = 0.003
        corners_2d = [
            (uv_ib[0] + u_pad, uv_ib[1] + 0.003, corner_r * 0.72),
            (uv_ob[0] - 0.003, uv_ob[1] + 0.003, corner_r),
            (uv_ot[0] - 0.003, uv_ot[1] - 0.003, corner_r),
            (uv_it[0] + u_pad, uv_it[1] - 0.003, corner_r * 0.72),
        ]
        poly_2d = rounded_quad_2d(corners_2d, arc_steps=5, edge_div_len=0.055)

        # 1. Clean Smooth Empty Recessed Brushed-Silver Faceplate + Deep Solid Housing Backing
        plate_specs = [
            (0.95, -0.105, M_SOFT),    # rear solid housing tucked into dash
            (1.00, -0.015, M_SOFT),    # outer dark flank
            (0.99,  0.001, M_SILVER),  # flat empty recessed brushed-silver plate perimeter
            (0.60,  0.0015, M_SILVER), # smooth empty brushed-silver inner ring
        ]
        plate_rings = []
        for sc, nd, _ in plate_specs:
            ring = [wpt(cu + (pu - cu) * sc, cv + (pv - cv) * sc, nd) for (pu, pv) in poly_2d]
            if not is_right_wing:
                ring.reverse()
            plate_rings.append(ring)

        p_faces = add_loft(
            bm, uv_layer, plate_rings, mat_idx=M_SILVER, cap_start=True, cap_end=True,
            sharp_rings={1, 2}, face_mat_fn=lambda i, j, f: plate_specs[i][2],
            silver_h=h_silver, silver_v=v_ax,
        )
        n_pl = len(poly_2d)
        for f in p_faces[-n_pl * 2 : -n_pl]:
            f.material_index = M_SOFT

        # 2. Signature Thick 3D Rounded Brushed-Silver Perimeter Rim Frame!
        hw = rim_width * 0.5
        rim_xsec = [
            (-hw,        -0.004),
            (-hw,         rim_proud * 0.55),
            (-hw * 0.58,  rim_proud * 0.96),
            ( 0.0,        rim_proud * 1.00),
            ( hw * 0.58,  rim_proud * 0.96),
            ( hw,         rim_proud * 0.52),
            ( hw,        -0.010),
            ( 0.0,       -0.012),
        ]
        n_p = len(poly_2d)
        rim_rings: list[list[Vector]] = []
        for i in range(n_p):
            p_prev = Vector(poly_2d[(i - 1) % n_p])
            p_curr = Vector(poly_2d[i])
            p_next = Vector(poly_2d[(i + 1) % n_p])
            t1 = (p_curr - p_prev).normalized()
            t2 = (p_next - p_curr).normalized()
            tang = (t1 + t2).normalized()
            n_out = Vector((tang.y, -tang.x))
            if n_out.dot(p_curr - Vector((cu, cv))) < 0.0:
                n_out = -n_out
            n_out.normalize()
            c2 = p_curr - n_out * hw
            ring = [wpt(c2.x + n_out.x * lx, c2.y + n_out.y * lx, lz) for (lx, lz) in rim_xsec]
            if not is_right_wing:
                ring.reverse()
            rim_rings.append(ring)

        add_loft(bm, uv_layer, rim_rings, mat_idx=M_SILVER, closed_u=True, silver_h=h_silver, silver_v=v_ax)

        # 4 subtle recessed corner Torx screw dimples inside the empty brushed-silver plate
        ins = rim_width + 0.015
        for su, sv in (
            (uv_ib[0] + ins, uv_ib[1] + ins),
            (uv_ob[0] - ins, uv_ob[1] + ins),
            (uv_ot[0] - ins, uv_ot[1] - ins),
            (uv_it[0] + ins, uv_it[1] - ins),
        ):
            add_screw_dimple(bm, uv_layer, wpt(su, sv, 0.0018), n_ax, h_silver, v_ax)

    # === 1B. HUGE RIGHT WRAPAROUND WING (342 mm diag W x 352 mm diag H!) ===
    build_planar_wing(
        p_in_bot=CR_BOT, p_in_top=CR_TOP,
        p_out_bot=RO_BOT, p_out_top=RO_TOP,
        is_right_wing=True,
        rim_width=0.018, rim_proud=0.014, corner_r=0.026,
        sight_key="Right_Silver_Wing",
    )

    # === 1C. TALL LEFT WRAPAROUND WING (288 mm diag W x 352 mm diag H!) ===
    build_planar_wing(
        p_in_bot=CL_BOT, p_in_top=CL_TOP,
        p_out_bot=LO_BOT, p_out_top=LO_TOP,
        is_right_wing=False,
        rim_width=0.016, rim_proud=0.013, corner_r=0.022,
        sight_key="Left_Silver_Wing",
    )

    return sight_targets


# ---------------------------------------------------------------------------
# STEP 2 — Sleek Non-Blocking Upper Soft-Touch Dash Cowl (Follows Exact Horseshoe!)
# ---------------------------------------------------------------------------
def build_sleek_upper_cowl(bm: bmesh.types.BMesh, uv_layer, ext: ExteriorBoundary) -> None:
    """Sleek low-profile arched visor cap (+45mm above center panel, +30mm tight pad above
    both wraparound wings) — NEVER blocks a single millimeter of silver fascia from DriverPOV!"""
    xs_raw = [
        1.213, 1.185, 1.135, 1.075, 1.020,
        0.994, 0.990, 0.986,  # crisp left binnacle seam
        0.955, 0.910, 0.855, 0.805, 0.765, 0.720, 0.670, 0.615, 0.568,
        0.544, 0.540, 0.536,  # crisp right binnacle seam
        0.490, 0.435, 0.375, 0.320, 0.295, 0.245, 0.190,
        0.100, 0.000, -0.120, -0.240, -0.360,
        -0.500, -0.640, -0.780, -0.920, -1.060, -1.160, -1.213,
    ]
    seam_xs = {0.990, 0.540}

    def cowl_eval(x: float) -> tuple[float, float, float, float, float]:
        # Follow exact top horseshoe contour LO_TOP -> CL_TOP -> CR_TOP -> RO_TOP -> Passenger Brow!
        if x >= 0.990:
            # Left wing tight 32mm top pad (+30mm proud of silver rim!)
            t = (x - 0.990) / (1.213 - 0.990)
            y_rim = CL_TOP.y * (1 - t) + LO_TOP.y * t
            z_rim = CL_TOP.z * (1 - t) + LO_TOP.z * t
            y_r = y_rim + 0.032
            z_c = z_rim + 0.034
            z_u = z_rim + 0.002
        elif x >= 0.540:
            # Sleek low-profile arched binnacle visor cap (+45mm rearward -> Y=-5.480, Z=1.192!)
            u = (x - 0.765) / 0.225
            arch = max(0.0, 1.0 - u * u)
            y_r = CL_TOP.y + 0.034 + 0.012 * (arch ** 0.85)  # peaks at Y = -5.479 m!
            z_c = CL_TOP.z + 0.034 + 0.015 * (arch ** 0.80)  # crowns softly at Z = +1.194 m!
            z_u = CL_TOP.z + 0.002 + 0.010 * (arch ** 0.80)
        elif x >= 0.295:
            # Right wing tight 32mm sculpted top pad following exact wraparound sweep CR_TOP -> RO_TOP!
            t = (0.540 - x) / (0.540 - 0.295)
            y_rim = CR_TOP.y * (1 - t) + RO_TOP.y * t
            z_rim = CR_TOP.z * (1 - t) + RO_TOP.z * t
            y_r = y_rim + 0.032
            z_c = z_rim + 0.034
            z_u = z_rim + 0.002
        else:
            # Smooth transition from Right Wing outer corner (0.295, -5.248) into Passenger Front Brow (Y <= -5.65!)
            t = smoothstep(0.295, -0.350, x)
            y_r = (-5.248) * (1 - t) + (-5.655) * t
            z_c = 1.138 * (1 - t) + 1.112 * t
            z_u = 1.106 * (1 - t) + 1.066 * t

        z_f = 1.132 if x > 0.22 else 1.110
        y_f = ext.safe_front_y(x, z_f, margin=0.018)
        y_f = min(y_f, y_r - 0.16)
        return y_f, y_r, z_f, z_c, z_u

    rings: list[list[Vector]] = []
    vent_flags: list[list[bool]] = []
    n_prof = 14
    for x in xs_raw:
        y_f, y_r, z_f, z_c, z_u = cowl_eval(x)
        seam_dip = -0.0022 if x in seam_xs else 0.0
        has_vent = (-0.92 <= x <= 0.96)
        v_dip = -0.0085 if has_vent else 0.0
        dy = y_r - y_f

        prof = [
            (y_f,              z_f - 0.022, False),
            (y_f + 0.008,      z_f + 0.001, False),
            (y_f + 0.045,      z_f + 0.005 + seam_dip, False),
            (y_f + 0.062,      z_f + 0.004 + v_dip, True),
            (y_f + 0.108,      z_f + 0.006 + v_dip, True),
            (y_f + 0.125,      z_f + 0.012 + seam_dip, False),
            (y_f + dy * 0.58,  0.40 * z_f + 0.60 * z_c + seam_dip, False),
            (y_r - 0.048,      z_c + seam_dip, False),
            (y_r - 0.014,      z_c - 0.003 + seam_dip, False),
            (y_r,              0.5 * (z_c + z_u) + 0.004, False),
            (y_r - 0.012,      z_u + 0.001, False),
            (y_r - 0.048,      z_u - 0.005, False),
            (y_r - 0.120,      z_u - 0.032, False),
            (y_f + 0.015,      z_f - 0.055, False),
        ]
        rings.append([Vector((x, py, pz)) for (py, pz, _) in prof])
        vent_flags.append([vf for (_, _, vf) in prof])

    def cowl_mat(i: int, j: int, f: bmesh.types.BMFace) -> int:
        jn = (j + 1) % n_prof
        if vent_flags[i][j] and vent_flags[i][jn] and vent_flags[i + 1][j] and vent_flags[i + 1][jn]:
            return M_TUNNEL
        return M_SOFT

    add_loft(bm, uv_layer, rings, mat_idx=M_SOFT, cap_start=True, cap_end=True, face_mat_fn=cowl_mat, uv_scale=3.4)


# ---------------------------------------------------------------------------
# STEP 2B — Prominent Stepped Lower Terraces, Solid Pedestals & Left Console
# ---------------------------------------------------------------------------
def build_lower_terraces_and_pedestals(bm: bmesh.types.BMesh, uv_layer) -> Vector:
    # === 1. PROMINENT LOWER-RIGHT STEPPED CONSOLE TERRACE & SOLID LIGHT-GRAY PEDESTAL ===
    # Horizontal unit normal of the Right Wing pointing inward/rearward toward Driver!
    r_edge = Vector((RO_BOT.x - CR_BOT.x, RO_BOT.y - CR_BOT.y, 0.0)).normalized()
    r_nrm = Vector((-r_edge.y, r_edge.x, 0.0)).normalized()
    if r_nrm.y < 0.0:
        r_nrm = -r_nrm

    # Step +55 mm outward/rearward directly beneath Right Wing bottom rim (CR_BOT -> RO_BOT)!
    # Then drop 195 mm tall tilted ~24 deg backward down to Z = 0.695 (inner) / 0.655 (outer)!
    rt_in_top_back = CR_BOT - r_nrm * 0.090 + Vector((0, 0, 0.008))
    rt_out_top_back = RO_BOT - r_nrm * 0.090 + Vector((0, 0, 0.008))
    rt_in_top_front = CR_BOT + r_nrm * 0.055 + Vector((0, 0, -0.004))
    rt_out_top_front = RO_BOT + r_nrm * 0.055 + Vector((0, 0, -0.004))

    # Drop 195 mm down along ~24 deg slope (+85 mm rearward protrusion at bottom!)
    rt_in_bot_front = CR_BOT + r_nrm * 0.132 + Vector((0, 0, -0.180))   # Z = 0.695 m!
    rt_out_bot_front = RO_BOT + r_nrm * 0.132 + Vector((0, 0, -0.180))  # Z = 0.655 m!
    rt_in_bot_back = CR_BOT - r_nrm * 0.090 + Vector((0, 0, -0.180))
    rt_out_bot_back = RO_BOT - r_nrm * 0.090 + Vector((0, 0, -0.180))

    # Note: keep outer X >= 0.300 so ZERO clipping with M3_Driver_Partition (X=[0.228,0.298])!
    def clamp_rx(p: Vector) -> Vector:
        return Vector((max(0.300, p.x), p.y, p.z))

    rt_c8 = [
        clamp_rx(rt_in_bot_back), clamp_rx(rt_out_bot_back),
        clamp_rx(rt_out_bot_front), clamp_rx(rt_in_bot_front),
        clamp_rx(rt_in_top_back), clamp_rx(rt_out_top_back),
        clamp_rx(rt_out_top_front), clamp_rx(rt_in_top_front),
    ]
    add_beveled_box(bm, uv_layer, rt_c8, 0.011, 3, M_SOFT, uv_scale=3.4)

    lower_right_sight = 0.25 * (rt_in_top_front + rt_out_top_front + rt_in_bot_front + rt_out_bot_front)

    # Crisp beveled 20 mm light-gray horizontal trim lip bordering bottom of lower-right terrace!
    lip_c8 = [
        clamp_rx(rt_in_bot_back - Vector((0, 0, 0.022))), clamp_rx(rt_out_bot_back - Vector((0, 0, 0.022))),
        clamp_rx(rt_out_bot_front + r_nrm * 0.004 - Vector((0, 0, 0.022))), clamp_rx(rt_in_bot_front + r_nrm * 0.004 - Vector((0, 0, 0.022))),
        clamp_rx(rt_in_bot_back + Vector((0, 0, 0.004))), clamp_rx(rt_out_bot_back + Vector((0, 0, 0.004))),
        clamp_rx(rt_out_bot_front + r_nrm * 0.005 + Vector((0, 0, 0.004))), clamp_rx(rt_in_bot_front + r_nrm * 0.005 + Vector((0, 0, 0.004))),
    ]
    add_beveled_box(bm, uv_layer, lip_c8, 0.005, 2, M_WALL, uv_scale=2.2)

    # Solid Sculpted Light-Gray Lower Pedestal dropping solidly from Z=0.695/0.655 all the way to Z=0.540 floor!
    ped_in_b = Vector((max(0.300, rt_in_bot_back.x), rt_in_bot_back.y, DRIVER_FLOOR_Z))
    ped_out_b = Vector((max(0.300, rt_out_bot_back.x), rt_out_bot_back.y, DRIVER_FLOOR_Z))
    ped_out_f = Vector((max(0.300, rt_out_bot_front.x - r_nrm.x * 0.015), rt_out_bot_front.y - r_nrm.y * 0.015, DRIVER_FLOOR_Z))
    ped_in_f = Vector((max(0.300, rt_in_bot_front.x - r_nrm.x * 0.015), rt_in_bot_front.y - r_nrm.y * 0.015, DRIVER_FLOOR_Z))

    ped_c8 = [
        ped_in_b, ped_out_b, ped_out_f, ped_in_f,
        clamp_rx(rt_in_bot_back - Vector((0, 0, 0.015))), clamp_rx(rt_out_bot_back - Vector((0, 0, 0.015))),
        clamp_rx(rt_out_bot_front - r_nrm * 0.006 - Vector((0, 0, 0.015))), clamp_rx(rt_in_bot_front - r_nrm * 0.006 - Vector((0, 0, 0.015))),
    ]
    add_beveled_box(bm, uv_layer, ped_c8, 0.007, 2, M_WALL, uv_scale=2.2)

    # Seamless solid cap filling the gap between outer right console housing (X=0.300) and
    # M3_Driver_Partition cab half-door front post (X=0.228..0.302, Y=-5.185) down to entry floor Z=0.346!
    cap_c8 = [
        Vector((0.226, -5.660, ENTRY_FLOOR_Z)), Vector((0.306, -5.660, ENTRY_FLOOR_Z)),
        Vector((0.306, -5.182, ENTRY_FLOOR_Z)), Vector((0.226, -5.182, ENTRY_FLOOR_Z)),
        Vector((0.226, -5.660, 1.075)),         Vector((0.306, -5.660, 1.075)),
        Vector((0.306, -5.182, 1.100)),         Vector((0.226, -5.182, 1.100)),
    ]
    add_beveled_box(bm, uv_layer, cap_c8, 0.007, 2, M_WALL, uv_scale=2.2)

    # Solid clean dark cheek wall at X=0.540 closing left side of right terrace beside driver's right knee
    cheek_c8 = [
        Vector((0.525, -5.560, DRIVER_FLOOR_Z)), Vector((0.555, -5.560, DRIVER_FLOOR_Z)),
        Vector((0.555, -5.230, DRIVER_FLOOR_Z)), Vector((0.525, -5.230, DRIVER_FLOOR_Z)),
        Vector((0.525, -5.560, 0.855)),          Vector((0.555, -5.560, 0.855)),
        Vector((0.555, -5.278, 0.855)),          Vector((0.525, -5.278, 0.855)),
    ]
    add_beveled_box(bm, uv_layer, cheek_c8, 0.006, 2, M_SOFT, uv_scale=3.2)

    # === 2. LOWER-LEFT STEPPED CONSOLE SHELF & CONTINUOUS LEFT-SIDE DRIVER CONSOLE ===
    l_edge = Vector((LO_BOT.x - CL_BOT.x, LO_BOT.y - CL_BOT.y, 0.0)).normalized()
    l_nrm = Vector((-l_edge.y, l_edge.x, 0.0)).normalized()
    if l_nrm.y < 0.0:
        l_nrm = -l_nrm

    def clamp_lx(p: Vector) -> Vector:
        return Vector((min(1.211, p.x), p.y, p.z))

    # Tucked cleanly BENEATH Left Wing's bottom silver rim (CL_BOT -> LO_BOT) so 100% of silver rim gleams!
    ls_c8 = [
        clamp_lx(CL_BOT - l_nrm * 0.080 + Vector((0, 0, -0.160))), clamp_lx(LO_BOT - l_nrm * 0.080 + Vector((0, 0, -0.160))),
        clamp_lx(LO_BOT + l_nrm * 0.105 + Vector((0, 0, -0.155))), clamp_lx(CL_BOT + l_nrm * 0.105 + Vector((0, 0, -0.160))),
        clamp_lx(CL_BOT - l_nrm * 0.080 + Vector((0, 0, -0.014))), clamp_lx(LO_BOT - l_nrm * 0.080 + Vector((0, 0, -0.014))),
        clamp_lx(LO_BOT + l_nrm * 0.048 + Vector((0, 0, -0.020))), clamp_lx(CL_BOT + l_nrm * 0.048 + Vector((0, 0, -0.020))),
    ]
    add_beveled_box(bm, uv_layer, ls_c8, 0.009, 3, M_SOFT, uv_scale=3.4)

    # Continuous Left-Side Driver Console (X = +1.030..+1.212, Y = -5.12..-4.00, top deck Z = 0.865 m,
    # dipping smoothly at forward lip Y < -5.02 to tuck cleanly beneath Left Wing bottom rim LO_BOT Z=0.845!)
    ys_l = [-5.140, -5.085, -5.025, -4.920, -4.650, -4.320, -4.000]
    x_in, x_out = 1.030, 1.211

    deck_rings = []
    for y in ys_l:
        t_dip = smoothstep(-5.020, -5.125, y)
        z_deck = 0.865 - 0.036 * t_dip
        prof = [
            (x_out,        z_deck - 0.028),
            (x_out,        z_deck),
            (x_in + 0.015, z_deck),
            (x_in + 0.004, z_deck - 0.003),
            (x_in,         z_deck - 0.012),
            (x_in,         z_deck - 0.022),
            (x_in + 0.008, z_deck - 0.028),
            (x_out - 0.010, z_deck - 0.028),
        ]
        deck_rings.append([Vector((px, y, pz)) for (px, pz) in prof])
    add_loft(bm, uv_layer, deck_rings, mat_idx=M_LCONS, cap_start=True, cap_end=True)

    # Vertical inner matte-charcoal skirt dropping dead-flat onto Z = 0.540 m floor!
    skirt_rings = []
    for y in ys_l:
        t_dip = smoothstep(-5.020, -5.125, y)
        z_deck = 0.865 - 0.036 * t_dip
        prof = [(x_out, DRIVER_FLOOR_Z), (x_out, z_deck - 0.016), (x_in + 0.006, z_deck - 0.016), (x_in + 0.006, DRIVER_FLOOR_Z)]
        skirt_rings.append([Vector((px, y, pz)) for (px, pz) in prof])
    add_loft(bm, uv_layer, skirt_rings, mat_idx=M_SOFT, cap_start=True, cap_end=True, sharp_rings={0, len(ys_l) - 1})

    # Clean light-gray upper wall panel sealing X=+1.212 from Z=0.860 up to driver window sill Z=1.195!
    wall_c8 = [
        Vector((1.198, -5.140, 0.860)), Vector((1.212, -5.140, 0.860)),
        Vector((1.212, -4.000, 0.860)), Vector((1.198, -4.000, 0.860)),
        Vector((1.198, -5.140, 1.195)), Vector((1.212, -5.140, 1.195)),
        Vector((1.212, -4.000, 1.195)), Vector((1.198, -4.000, 1.195)),
    ]
    add_beveled_box(bm, uv_layer, wall_c8, 0.003, 1, M_WALL, uv_scale=2.2)

    # === 3. SOLID UNDER-WHEEL KNEE BOLSTER & SEALED ANGLED FOOTWELL FIREWALL ===
    # Directly beneath center lower silver lip (Z = 0.710..0.875 m, X = 0.540..0.990 m)
    # Curved arched relief pocket around M4_Column_Shroud (X=0.760) keeping >= 30 mm radial clearance!
    kb_xs = [1.035, 0.985, 0.910, 0.860, 0.825, 0.760, 0.695, 0.660, 0.610, 0.540]
    kb_rings = []
    for x in kb_xs:
        dist_col = abs(x - 0.760)
        notch = 1.0 - smoothstep(0.068, 0.140, dist_col)
        # Main bolster face sits at Y = -5.305, stepping forward to -5.390 right behind column sleeve (-5.294 at Z=0.71)!
        y_top = -5.308 - 0.068 * notch
        y_bot = -5.335 - 0.065 * notch
        z_bot = 0.710 + 0.015 * notch
        prof = [
            (y_bot - 0.14, z_bot),
            (y_top - 0.14, 0.876),
            (y_top,        0.876),
            (y_top + 0.006, 0.858),
            (y_bot + 0.004, z_bot + 0.014),
            (y_bot - 0.010, z_bot),
        ]
        kb_rings.append([Vector((x, py, pz)) for (py, pz) in prof])
    add_loft(bm, uv_layer, kb_rings, mat_idx=M_SOFT, cap_start=True, cap_end=True)

    # Sealed angled dark footwell firewall sloping cleanly from (Y=-5.41, Z=0.715) -> (Y=-5.74, Z=0.540)!
    # Keeps >= 45 mm clearance behind M4_Column_Shroud floor base (Y_min=-5.387 at Z=0.540)!
    fw_c8 = [
        Vector((1.040, -5.825, DRIVER_FLOOR_Z)), Vector((0.300, -5.825, DRIVER_FLOOR_Z)),
        Vector((0.300, -5.740, DRIVER_FLOOR_Z)), Vector((1.040, -5.740, DRIVER_FLOOR_Z)),
        Vector((1.040, -5.825, 0.735)),          Vector((0.300, -5.825, 0.735)),
        Vector((0.300, -5.425, 0.735)),          Vector((1.040, -5.425, 0.735)),
    ]
    add_beveled_box(bm, uv_layer, fw_c8, 0.006, 2, M_SOFT, uv_scale=3.0)

    # Left footwell side kick seal closing space under lower-left shelf cleanly to floor
    kick_l = [
        Vector((1.028, -5.800, DRIVER_FLOOR_Z)), Vector((1.210, -5.800, DRIVER_FLOOR_Z)),
        Vector((1.210, -5.125, DRIVER_FLOOR_Z)), Vector((1.028, -5.125, DRIVER_FLOOR_Z)),
        Vector((1.028, -5.800, 0.875)),          Vector((1.210, -5.800, 0.875)),
        Vector((1.210, -5.125, 0.875)),          Vector((1.028, -5.125, 0.875)),
    ]
    add_beveled_box(bm, uv_layer, kick_l, 0.004, 1, M_SOFT, uv_scale=3.0)

    return lower_right_sight


# ---------------------------------------------------------------------------
# STEP 2C — Full-Width Passenger-Side Front Dash Bulkhead (X = +0.23 .. -1.212 m)
# ---------------------------------------------------------------------------
def build_passenger_bulkhead(bm: bmesh.types.BMesh, uv_layer) -> None:
    xs = [
        0.232, 0.160, 0.040, -0.100,
        -0.246, -0.250, -0.254,
        -0.420, -0.600,
        -0.776, -0.780, -0.784,
        -0.960, -1.120, -1.212,
    ]
    seam_xs = {-0.250, -0.780}

    # Upper dark charcoal apron (Z = 0.955 .. 1.095 m, clears Arabic fire extinguisher sign below Z=0.955!)
    up_rings = []
    for x in xs:
        t_in = smoothstep(-0.220, 0.232, x)
        y_top = -5.735 + 0.340 * (t_in ** 1.45)
        y_bot = -5.775 + 0.310 * (t_in ** 1.45)
        y_back = -5.845
        prof = [
            (y_back, 0.955), (y_back, 1.095), (y_top, 1.090),
            (y_top + 0.006, 1.050), (y_bot + 0.004, 0.968), (y_bot - 0.006, 0.955),
        ]
        up_rings.append([Vector((x, py, pz)) for (py, pz) in prof])
    add_loft(bm, uv_layer, up_rings, mat_idx=M_SOFT, cap_start=True, cap_end=True, uv_scale=3.2)

    # Lower light-gray molded service bulkhead (Z = 0.346 .. 0.962 m, clears fire extinguisher & front door!)
    lo_rings = []
    for x in xs:
        t_in = smoothstep(-0.200, 0.232, x)
        seam_dip = -0.0028 if x in seam_xs else 0.0
        y_front = -5.806 + 0.305 * (t_in ** 1.65) + seam_dip
        y_back = -5.845
        prof = [
            (y_back, ENTRY_FLOOR_Z), (y_back, 0.962), (y_front, 0.962),
            (y_front + 0.004, 0.948), (y_front + 0.002, ENTRY_FLOOR_Z + 0.012), (y_front - 0.004, ENTRY_FLOOR_Z),
        ]
        lo_rings.append([Vector((x, py, pz)) for (py, pz) in prof])
    add_loft(bm, uv_layer, lo_rings, mat_idx=M_WALL, cap_start=True, cap_end=True, uv_scale=2.2)


# ---------------------------------------------------------------------------
# Automated Sightline + Clearance Verification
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


def verify_all(dash: bpy.types.Object, sight_targets: dict[str, Vector]) -> None:
    print("\n=== AUTOMATED SIGHTLINE, CLEARANCE & BOUNDS CHECK ===")
    bpy.context.view_layer.update()
    pts = [dash.matrix_world @ v.co for v in dash.data.vertices]
    z_min_all = min(p.z for p in pts)
    z_min_driver = min(p.z for p in pts if p.x >= 0.31)
    y_max_door = max(p.y for p in pts if p.x < -0.45)
    y_min_all = min(p.y for p in pts)

    print(f"  Z_min (all/passenger): {z_min_all:.4f} m (>= {ENTRY_FLOOR_Z})")
    print(f"  Z_min (driver X>=0.31): {z_min_driver:.4f} m (>= {DRIVER_FLOOR_Z})")
    print(f"  Y_max door zone (X<-0.45): {y_max_door:.4f} m (<= -5.620)")
    print(f"  Y_min overall: {y_min_all:.4f} m")
    assert z_min_all >= ENTRY_FLOOR_Z - 0.002
    assert z_min_driver >= DRIVER_FLOOR_Z - 0.002
    assert y_max_door <= -5.620

    ws = bpy.data.objects.get("M1_Glass_Windshield")
    if ws:
        ws_ymin = min((ws.matrix_world @ v.co).y for v in ws.data.vertices)
        assert y_min_all > ws_ymin + 0.008, f"Windshield poke: {y_min_all} vs {ws_ymin}"

    # Column & Animated Stalk Clearance (>= 20 mm!)
    col_shroud = bpy.data.objects.get("M4_Column_Shroud")
    if col_shroud:
        d_col = min_dist_objects(col_shroud, dash) * 1000.0
        print(f"  M4_Column_Shroud <-> Dash clearance: {d_col:.1f} mm (>=20mm)")
        assert d_col >= 20.0, f"Column too close to dash: {d_col:.1f} mm"

    left_stalk = bpy.data.objects.get("M4_Stalk_Left_Signal")
    if left_stalk:
        orig_l = left_stalk.rotation_euler.copy()
        for label, rot_m in [
            ("Rest", Matrix.Identity(3)),
            ("Left +18Z", Matrix.Rotation(math.radians(18.0), 3, "Z")),
            ("Right -18Z", Matrix.Rotation(math.radians(-18.0), 3, "Z")),
            ("Pull +12Y", Matrix.Rotation(math.radians(12.0), 3, "Y")),
            ("Push -10Y", Matrix.Rotation(math.radians(-10.0), 3, "Y")),
        ]:
            left_stalk.rotation_euler = (R_COL @ rot_m).to_euler("XYZ")
            d = min_dist_objects(left_stalk, dash) * 1000.0
            print(f"  Left Stalk [{label:10s}] <-> Dash clearance: {d:.1f} mm (>=20mm)")
            assert d >= 20.0, f"Left stalk too close in {label}: {d:.1f} mm"
        left_stalk.rotation_euler = orig_l

    right_stalk = bpy.data.objects.get("M4_Stalk_Right_Retarder")
    if right_stalk:
        orig_r = right_stalk.rotation_euler.copy()
        for label, deg_z in [("Stage 0", 0.0), ("Stage 2", -18.0), ("Stage 4", -36.0)]:
            right_stalk.rotation_euler = (R_COL @ Matrix.Rotation(math.radians(deg_z), 3, "Z")).to_euler("XYZ")
            d = min_dist_objects(right_stalk, dash) * 1000.0
            print(f"  Right Stalk [{label:7s}] <-> Dash clearance: {d:.1f} mm (>=20mm)")
            assert d >= 20.0, f"Right stalk too close in {label}: {d:.1f} mm"
        right_stalk.rotation_euler = orig_r

    # Direct DriverPOV Line-of-Sight Raycast Check to All 4 Hero Zones!
    deps = bpy.context.evaluated_depsgraph_get()
    bvh_dash = BVHTree.FromObject(dash, deps)
    bvh_part = BVHTree.FromObject(bpy.data.objects["M3_Driver_Partition"], deps)
    mw_part = bpy.data.objects["M3_Driver_Partition"].matrix_world
    inv_part = mw_part.inverted()

    print("\n  DriverPOV Direct Sightline Checks from (+0.760, -4.520, +1.560):")
    for label, tgt in sight_targets.items():
        vec = tgt - DRIVER_EYE
        dist_target = vec.length
        rdir = vec.normalized()
        # Check dash self-occlusion (upper brow must NOT block target!)
        loc_d, _, _, d_hit = bvh_dash.ray_cast(DRIVER_EYE, rdir, dist_target - 0.012)
        # Check partition occlusion
        loc_p, _, _, p_hit = bvh_part.ray_cast(inv_part @ DRIVER_EYE, (inv_part.to_3x3() @ rdir).normalized(), dist_target - 0.012)
        blocked_d = loc_d is not None
        blocked_p = loc_p is not None
        print(f"    {label:22s} @ ({tgt.x:.3f},{tgt.y:.3f},{tgt.z:.3f}) dist={dist_target:.3f}m | Clear={not (blocked_d or blocked_p)}")
        assert not blocked_d, f"Dash brow/self blocks DriverPOV sightline to {label} at {loc_d}!"
        assert not blocked_p, f"Partition blocks DriverPOV sightline to {label}!"

    bpy.context.view_layer.update()
    print("  ALL SIGHTLINES, CLEARANCES & BOUNDS PASSED 100%!\n")


def main() -> None:
    col = bpy.data.collections.get("M4_Driver_Cockpit")
    assert col is not None, "M4_Driver_Cockpit missing!"

    mats = create_dash_materials()
    ext = ExteriorBoundary()

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    sight_targets = build_3panel_silver_fascia(bm, uv_layer)
    build_sleek_upper_cowl(bm, uv_layer, ext)
    sight_targets["Lower_Right_Terrace"] = build_lower_terraces_and_pedestals(bm, uv_layer)
    build_passenger_bulkhead(bm, uv_layer)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)

    old = bpy.data.objects.get("M4_Dashboard_Body")
    if old is not None:
        om = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if om and om.users == 0 and isinstance(om, bpy.types.Mesh):
            bpy.data.meshes.remove(om)

    mesh = bpy.data.meshes.new("M4_Dashboard_Body_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)

    dash = bpy.data.objects.new("M4_Dashboard_Body", mesh)
    col.objects.link(dash)
    dash.location = Vector((0.0, 0.0, 0.0))
    dash.rotation_mode = "XYZ"
    dash.rotation_euler = (0.0, 0.0, 0.0)
    dash.scale = Vector((1.0, 1.0, 1.0))

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    dash.select_set(True)
    bpy.context.view_layer.objects.active = dash
    mod = dash.modifiers.new(name="WeightedNormal", type="WEIGHTED_NORMAL")
    mod.mode = "FACE_AREA"
    mod.weight = 50
    mod.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=mod.name)

    tris = sum(len(p.vertices) - 2 for p in dash.data.polygons)
    print(f"Built M4_Dashboard_Body: {tris} tris (target 5500..9200), non_manifold={nm}")
    assert 5500 <= tris <= 9200, f"M4_Dashboard_Body tri count out of range: {tris}"
    assert nm == 0, f"M4_Dashboard_Body has {nm} non-manifold edges!"

    verify_all(dash, sight_targets)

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
    bpy.context.view_layer.objects.active = dash

    bpy.ops.export_scene.fbx(
        filepath=EXPORT_PATH,
        use_selection=True,
        axis_forward="-Y",
        axis_up="Z",
        bake_space_transform=False,
        path_mode="COPY",
        embed_textures=True,
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
    )
    print(f"Exported M4 FBX: {EXPORT_PATH} ({os.path.getsize(EXPORT_PATH):,} bytes)")

    print("\n=== M4_Driver_Cockpit SUMMARY ===")
    for o in col.objects:
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        print(f"  {o.name:26s} | {t:5d} tris")


if __name__ == "__main__":
    main()
