"""Idempotent bare-console hero builder for King Long XMQ6127AGW M4_Dashboard_Body (M2.3e).

Builds ONLY M4_Dashboard_Body inside M4_Driver_Cockpit — the complete, watertight, 1:1
sculpted bare dashboard & left-console shell with ZERO buttons, ZERO gauges, ZERO screens,
ZERO levers, and ZERO pedals:
  - Zone 1: Continuous wall-to-wall sweeping upper soft-touch dash cowl (dynamic windshield kiss)
  - Zone 2: 3-panel raised beveled brushed-silver wraparound fascia + 72mm recessed empty gauge tunnel
  - Zone 3: Stepped lower matte-dark plastic console terraces + light-gray angled trim bar
  - Zone 4: Left-side driver console shell (gunmetal deck, forward step-up, dark skirt, wall seal)
  - Zone 5: Right lower light-gray pedestal, column-cleared knee bolster & sealed footwell firewall
  - Zone 6: Full-width passenger-side front dash brow & light-gray lower service bulkhead

Runs automated windshield poke-through, door clearance, column clearance, and full animated
stalk throw checks, packs textures, saves blend, and exports KingLong_XMQ6127AGW_M4_Cockpit.fbx.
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

# Locked scene constants
P_HUB = Vector((0.760, -5.035, 1.085))
TILT_RAD = math.radians(30.0)
R_COL = Matrix((
    (-1.0,  0.0,                 0.0),
    ( 0.0, -math.cos(TILT_RAD),  math.sin(TILT_RAD)),
    ( 0.0,  math.sin(TILT_RAD),  math.cos(TILT_RAD)),
))
DRIVER_FLOOR_Z = 0.540
ENTRY_FLOOR_Z = 0.346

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
# 1. Materials (Sync diffuse_color on every material!)
# ---------------------------------------------------------------------------
def load_image_fresh(filepath: str, colorspace: str = "sRGB") -> bpy.types.Image:
    name = os.path.basename(filepath)
    img = bpy.data.images.get(name)
    if img is not None:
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
    # 0. MAT_Dash_SoftTouch_Dark (fine micro-pebble matte-satin charcoal)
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

    # 1. MAT_Dash_Brushed_Silver (horizontal brushed satin aluminum)
    m_silver = get_or_create_mat("MAT_Dash_Brushed_Silver")
    nt = m_silver.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (420, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (120, 0)
    set_bsdf(bsdf, "Metallic", 0.84)
    set_bsdf(bsdf, "Roughness", 0.27)
    set_bsdf(bsdf, "Specular IOR Level", 0.55)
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
    m_silver.diffuse_color = (0.68, 0.71, 0.75, 1.0)
    m_silver.metallic = 0.84
    m_silver.roughness = 0.27

    # 2. MAT_Dash_Tunnel_Matte (ultra-matte glare-absorbing tunnel interior & vents)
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

    # 3. MAT_Dash_LeftConsole_Trim (satin dark-gunmetal / brushed-slate deck)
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

    # 4. Reuse existing MAT_Cabin_Wall_LightGray for exact cabin color match!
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
        """Return safe inner Y coordinate strictly inside M1_Glass_Windshield & M1_Body_Shell_Base."""
        orig = Vector((x, -5.0, z))
        ray_d = Vector((0.0, -1.0, 0.0))
        hits = []
        for bvh, mw, inv in self.targets:
            loc, _, _, _ = bvh.ray_cast(inv @ orig, (inv.to_3x3() @ ray_d).normalized(), 2.0)
            if loc is not None:
                hits.append((mw @ loc).y)
        # Also sample slightly higher (z=1.18) in case z is right at the windshield sill transition
        if z < 1.18:
            orig2 = Vector((x, -5.0, 1.18))
            for bvh, mw, inv in self.targets:
                loc, _, _, _ = bvh.ray_cast(inv @ orig2, (inv.to_3x3() @ ray_d).normalized(), 2.0)
                if loc is not None:
                    hits.append((mw @ loc).y)
        # Fallback analytical inner curve matching the XMQ6127AGW nose
        fallback = -5.935 + 0.105 * (abs(x) / 1.212) ** 3.2
        if not hits:
            return fallback
        y_inner = max(hits) + margin
        return max(y_inner, fallback)


# ---------------------------------------------------------------------------
# Clean Geometry Helpers (All Closed Manifold, Clean UVs!)
# ---------------------------------------------------------------------------
def triplanar_uv(co: Vector, normal: Vector, scale: float = 3.2) -> tuple[float, float]:
    """Isotropic soft-touch grain UV (zero stretching on curved cowls/shelves)."""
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
    silver_horiz_axis: Vector | None = None,
    silver_vert_axis: Vector | None = None,
) -> list[bmesh.types.BMFace]:
    bm_rings = [[bm.verts.new(p) for p in ring] for ring in rings]
    n_r = len(bm_rings)
    n_c = len(bm_rings[0])
    faces: list[bmesh.types.BMFace] = []
    u_lim = n_r if closed_u else n_r - 1

    def assign_uvs(f: bmesh.types.BMFace) -> None:
        f.normal_update()
        if f.material_index == M_SILVER and silver_horiz_axis is not None and silver_vert_axis is not None:
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (co.dot(silver_horiz_axis) * 2.4, co.dot(silver_vert_axis) * 2.4)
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
            assign_uvs(f)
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
                assign_uvs(f)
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
                assign_uvs(f)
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
    """Create a smooth beveled hexahedron from 8 world-space vertices (bottom 0..3 CCW, top 4..7 CCW)."""
    tmp = bmesh.new()
    vs = [tmp.verts.new(p) for p in corners_8]
    quads = [
        (0, 3, 2, 1),  # bottom
        (4, 5, 6, 7),  # top
        (0, 1, 5, 4),  # front
        (1, 2, 6, 5),  # right
        (2, 3, 7, 6),  # back
        (3, 0, 4, 7),  # left
    ]
    for q in quads:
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
                    loop[uv_layer].uv = (loop.vert.co.dot(silver_h) * 2.4, loop.vert.co.dot(silver_v) * 2.4)
                else:
                    loop[uv_layer].uv = triplanar_uv(loop.vert.co, nf.normal, uv_scale)
        except ValueError:
            pass
    tmp.free()


def rounded_trapezoid_2d(
    w_bot_l: float,
    w_bot_r: float,
    w_top_l: float,
    w_top_r: float,
    h_bot_l: float,
    h_bot_r: float,
    h_top_l: float,
    h_top_r: float,
    radii: tuple[float, float, float, float],
    arc_steps: int = 4,
) -> list[tuple[float, float]]:
    """CCW rounded 4-corner polygon (BL, BR, TR, TL) with independent corner radii."""
    corners = [
        (w_bot_l, h_bot_l, radii[0]),
        (w_bot_r, h_bot_r, radii[1]),
        (w_top_r, h_top_r, radii[2]),
        (w_top_l, h_top_l, radii[3]),
    ]
    pts: list[tuple[float, float]] = []
    for i in range(4):
        x, y, r = corners[i]
        px, py, _ = corners[(i - 1) % 4]
        nx, ny, _ = corners[(i + 1) % 4]
        v1 = Vector((px - x, py - y))
        v2 = Vector((nx - x, ny - y))
        l1, l2 = v1.length, v2.length
        u1, u2 = v1 / l1, v2 / l2
        half_ang = 0.5 * math.acos(max(-0.9999, min(0.9999, u1.dot(u2))))
        td = min(r / math.tan(half_ang), l1 * 0.44, l2 * 0.44)
        er = td * math.tan(half_ang)
        t1 = Vector((x, y)) + u1 * td
        t2 = Vector((x, y)) + u2 * td
        bis = (u1 + u2).normalized()
        ctr = Vector((x, y)) + bis * (er / math.sin(half_ang))
        a1 = math.atan2(t1.y - ctr.y, t1.x - ctr.x)
        a2 = math.atan2(t2.y - ctr.y, t2.x - ctr.x)
        da = (a2 - a1 + math.pi) % (2.0 * math.pi) - math.pi
        for s in range(arc_steps + 1):
            ang = a1 + da * (s / float(arc_steps))
            pts.append((ctr.x + er * math.cos(ang), ctr.y + er * math.sin(ang)))
    return pts


def add_screw_dimple(
    bm: bmesh.types.BMesh,
    uv_layer,
    center: Vector,
    normal: Vector,
    u_ax: Vector,
    v_ax: Vector,
    radius: float = 0.0036,
) -> None:
    """Tiny subtle recessed circular corner screw dimple on brushed-silver panels."""
    n = 10
    rings = []
    for rad, off in ((radius * 1.15, -0.0012), (radius, 0.0004), (radius * 0.65, -0.0010)):
        ring = [
            center + normal * off + (u_ax * math.cos(2 * math.pi * j / n) + v_ax * math.sin(2 * math.pi * j / n)) * rad
            for j in range(n)
        ]
        rings.append(ring)
    add_loft(bm, uv_layer, rings, mat_idx=M_TUNNEL, cap_start=True, cap_end=True)


# ---------------------------------------------------------------------------
# ZONE 1 — Continuous Sweeping Upper Soft-Touch Dash Cowl (Wall-to-Wall)
# ---------------------------------------------------------------------------
def build_zone1_upper_cowl(bm: bmesh.types.BMesh, uv_layer, ext: ExteriorBoundary) -> None:
    # Build 54 non-uniform X-stations from +1.210 (Driver Left Wall) to -1.210 (Curb Right Wall)
    # Include triple-loop crisp panel-parting seam grooves at X = +0.990 and X = +0.530!
    xs_raw = [
        1.213, 1.185, 1.140, 1.080, 1.020,
        0.994, 0.990, 0.986,  # left binnacle hood panel seam!
        0.955, 0.910, 0.855, 0.805, 0.760, 0.715, 0.665, 0.610, 0.565,
        0.534, 0.530, 0.526,  # right binnacle hood panel seam!
        0.480, 0.420, 0.355, 0.290, 0.230, 0.175,
        0.100, 0.020, -0.070, -0.170, -0.280, -0.390,
        -0.500, -0.620, -0.740, -0.860, -0.980, -1.080, -1.155, -1.195, -1.213,
    ]
    seam_xs = {0.990, 0.530}

    def cowl_params(x: float) -> tuple[float, float, float, float, float]:
        """Returns (y_front, y_rear, z_front, z_crown, z_under)."""
        # 1. Rear driver-facing brow edge Y(x) — smoothly frames ALL 3 brushed-silver fascia panels!
        if x >= 0.990:
            t = smoothstep(0.990, 1.213, x)
            y_r = -5.252 * (1.0 - t) + (-5.215) * t
            z_c = 1.192 * (1.0 - t) + 1.178 * t   # seals cleanly into driver window sill (Z=1.195)!
            z_u = 1.150 * (1.0 - t) + 1.132 * t   # exposes full top brushed-silver rim of Left Wing!
        elif x >= 0.530:
            # Smoothly arched center instrument binnacle visor hood crowning at Z=1.228 over X=0.760!
            u = (x - 0.760) / 0.230
            arch = max(0.0, 1.0 - u * u)
            y_r = -5.252 + 0.032 * (arch ** 0.85)
            z_c = 1.192 + 0.036 * (arch ** 0.78)   # peaks at Z = 1.228 m!
            z_u = 1.150 + 0.044 * (arch ** 0.75)   # cleanly arches above silver gauge surround!
        elif x >= 0.215:
            # Sweeping right angled brow overhanging the 25-deg right brushed-silver wing
            t = smoothstep(0.530, 0.215, x)
            y_r = -5.252 * (1.0 - t) + (-5.265) * t
            z_c = 1.192 * (1.0 - t) + 1.158 * t
            z_u = 1.150 * (1.0 - t) + 1.116 * t    # exposes full sweeping top silver rim of Right Wing!
        else:
            # Graceful S-curve sweeping forward into passenger front brow (Y <= -5.66 m across curb door!)
            t = smoothstep(0.215, -0.350, x)
            y_r = -5.265 * (1.0 - t) + (-5.665) * t
            z_c = 1.158 * (1.0 - t) + 1.122 * t
            z_u = 1.116 * (1.0 - t) + 1.068 * t

        z_f = 1.138 if x > 0.215 else 1.116
        # Dynamic windshield kiss query (guarantees ZERO exterior poke-through!)
        y_f = ext.safe_front_y(x, z_f, margin=0.018)
        y_f = min(y_f, y_r - 0.16)
        return y_f, y_r, z_f, z_c, z_u

    rings: list[list[Vector]] = []
    vent_flags: list[list[bool]] = []
    n_prof = 14

    for x in xs_raw:
        y_f, y_r, z_f, z_c, z_u = cowl_params(x)
        seam_dip = -0.0022 if x in seam_xs else 0.0
        has_vent = (-0.92 <= x <= 0.96)
        v_dip = -0.0085 if has_vent else 0.0

        # 14-point smooth closed automotive dash cowl airfoil cross-section (CCW in YZ plane!)
        # Front lip -> recessed defroster vent trough -> gentle upper soft-touch crown ->
        # generous 22mm rolled rear brow fillet -> recessed underside brow -> closed inner return!
        dy = y_r - y_f
        prof = [
            (y_f,              z_f - 0.018, False),            # 0: front lower windshield seal lip
            (y_f + 0.008,      z_f + 0.002, False),            # 1: front upper windshield kiss edge
            (y_f + 0.045,      z_f + 0.006 + seam_dip, False), # 2: pre-vent lip
            (y_f + 0.062,      z_f + 0.005 + v_dip, True),     # 3: defroster trough front floor
            (y_f + 0.105,      z_f + 0.007 + v_dip, True),     # 4: defroster trough rear floor
            (y_f + 0.122,      z_f + 0.012 + seam_dip, False), # 5: post-vent deck lip
            (y_f + dy * 0.56,  0.42 * z_f + 0.58 * z_c + seam_dip, False),  # 6: mid upper soft-touch cowl
            (y_r - 0.065,      z_c + seam_dip, False),         # 7: rear brow crown peak
            (y_r - 0.018,      z_c - 0.004 + seam_dip, False), # 8: upper brow roll fillet
            (y_r,              0.5 * (z_c + z_u) + 0.006, False),  # 9: rolled brow nose tip (R ~ 22mm!)
            (y_r - 0.014,      z_u + 0.002, False),            # 10: lower brow roll fillet
            (y_r - 0.055,      z_u - 0.004, False),            # 11: underside visor ceiling
            (y_r - 0.130,      z_u - 0.030, False),            # 12: inner dark underside seal
            (y_f + 0.015,      z_f - 0.055, False),            # 13: front lower underside backing
        ]
        rings.append([Vector((x, py, pz)) for (py, pz, _) in prof])
        vent_flags.append([vf for (_, _, vf) in prof])

    def cowl_mat(i: int, j: int, f: bmesh.types.BMFace) -> int:
        jn = (j + 1) % n_prof
        if vent_flags[i][j] and vent_flags[i][jn] and vent_flags[i + 1][j] and vent_flags[i + 1][jn]:
            return M_TUNNEL
        return M_SOFT

    add_loft(
        bm,
        uv_layer,
        rings,
        mat_idx=M_SOFT,
        closed_u=False,
        cap_start=True,
        cap_end=True,
        face_mat_fn=cowl_mat,
        uv_scale=3.4,
    )


# ---------------------------------------------------------------------------
# ZONE 2 — 3-Panel Raised Beveled Brushed-Silver Wraparound Fascia (ZERO Switches/Gauges!)
# ---------------------------------------------------------------------------
def build_zone2_silver_fascia(bm: bmesh.types.BMesh, uv_layer) -> None:
    # === 2A. Center Gauge Surround & 72 mm Deep Smooth-Arched Empty Gauge Tunnel ===
    # Tilted 16 deg upward toward DriverPOV: center (0.760, -5.365, 1.050)
    tilt_c = math.radians(16.0)
    orig_c = Vector((0.760, -5.365, 1.050))
    ex_c = Vector((-1.0, 0.0, 0.0))  # +u = Driver Right (-X world)
    ey_c = Vector((0.0, -math.sin(tilt_c), math.cos(tilt_c)))  # +v = Up along tilted face
    ez_c = Vector((0.0,  math.cos(tilt_c), math.sin(tilt_c)))  # +n = Out toward DriverPOV!

    def c_pt(u: float, v: float, n: float) -> Vector:
        return orig_c + ex_c * u + ey_c * v + ez_c * n

    # Smooth 44-segment concentric arched ring from outer surround -> recessed 72mm empty gauge tunnel!
    # Outer frame: 440mm W (u in [-0.220, +0.220]), bot v = -0.140, arched top v = +0.105..+0.145
    # Inner tunnel aperture: 385mm W (u in [-0.1925, +0.1925]), bot v = -0.088, arched top v = +0.056..+0.088 (168mm tall!)
    n_rad = 44

    def arch_ring_pts(hw: float, v_bot: float, v_side_top: float, arch_rise: float, r_bot: float) -> list[tuple[float, float]]:
        # Build dense smooth closed arched contour (rounded bottom corners + smooth dome top!)
        dense: list[tuple[float, float]] = []
        # Bottom straight + BR corner arc
        dense.append((-hw + r_bot, v_bot))
        dense.append(( hw - r_bot, v_bot))
        for k in range(1, 9):
            a = -math.pi * 0.5 + (math.pi * 0.5) * (k / 8.0)
            dense.append(((hw - r_bot) + r_bot * math.cos(a), (v_bot + r_bot) + r_bot * math.sin(a)))
        # Right vertical side up to v_side_top
        dense.append((hw, v_side_top))
        # Smooth upper parabolic/elliptical dome arch from +hw to -hw
        for k in range(1, 25):
            t = k / 24.0
            ang = math.pi * t  # 0 -> pi
            u = hw * math.cos(ang)
            v = v_side_top + arch_rise * (math.sin(ang) ** 0.85)
            dense.append((u, v))
        # Left vertical side down + BL corner arc
        for k in range(1, 9):
            a = math.pi + (math.pi * 0.5) * (k / 8.0)
            dense.append(((-hw + r_bot) + r_bot * math.cos(a), (v_bot + r_bot) + r_bot * math.sin(a)))
        dense.append(dense[0])

        # Arc-length resample to exact n_rad stations!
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
            seg = max(1e-9, cum[idx + 1] - cum[idx])
            f = (s - cum[idx]) / seg
            out.append((dense[idx][0] * (1 - f) + dense[idx + 1][0] * f,
                        dense[idx][1] * (1 - f) + dense[idx + 1][1] * f))
        return out

    outer_2d = arch_ring_pts(0.222, -0.142, 0.088, 0.060, 0.018)
    inner_2d = arch_ring_pts(0.1925, -0.084, 0.044, 0.044, 0.026)  # 385 mm W x 172 mm tall arched window!

    # Concentric loft stations:
    # rear housing -> outer brushed-silver surround -> chamfered tunnel bezel -> 72mm deep dark tunnel -> flat backplate!
    # (blend_to_inner, extra_scale, n_depth, mat_following_strip, is_sharp)
    tun_specs = [
        (0.00, 1.00, -0.095, M_SOFT,   False),  # 0: rear solid housing tucked into dash
        (0.00, 1.00,  0.000, M_SILVER, True),   # 1: silver outer rim back
        (0.05, 1.00,  0.010, M_SILVER, False),  # 2: chamfered silver outer bevel crown
        (0.92, 1.00,  0.010, M_SILVER, True),   # 3: flat brushed-silver front surround face
        (1.00, 1.00,  0.002, M_TUNNEL, True),   # 4: crisp 8mm chamfered tunnel entry lip
        (1.00, 0.99, -0.024, M_TUNNEL, False),  # 5: tunnel mid-front
        (1.00, 0.97, -0.052, M_TUNNEL, False),  # 6: tunnel mid-back
        (1.00, 0.95, -0.072, M_TUNNEL, True),   # 7: 72 mm deep tunnel floor perimeter!
        (1.00, 0.50, -0.072, M_TUNNEL, False),  # 8: inner flat empty gauge backplate ring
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
            u = (ou * (1.0 - bl) + iu * bl) * sc
            v = (ov * (1.0 - bl) + iv * bl) * sc
            ring.append(c_pt(u, v, nd))
        tun_rings.append(ring)

    def tun_mat(i: int, j: int, f: bmesh.types.BMFace) -> int:
        return tun_specs[i][3]

    tun_faces = add_loft(
        bm,
        uv_layer,
        tun_rings,
        mat_idx=M_TUNNEL,
        closed_u=False,
        cap_start=True,
        cap_end=True,
        sharp_rings=tun_sharp,
        face_mat_fn=tun_mat,
        silver_horiz_axis=ex_c,
        silver_vert_axis=ey_c,
    )
    # Keep rear cap dark soft-touch, front inner tunnel cap matte tunnel
    for f in tun_faces[-n_rad * 2 : -n_rad]:
        f.material_index = M_SOFT

    # 4 subtle circular corner screw dimples on center brushed-silver surround
    for su, sv in ((-0.205, -0.118), (0.205, -0.118), (-0.198, 0.088), (0.198, 0.088)):
        add_screw_dimple(bm, uv_layer, c_pt(su, sv, 0.0102), ez_c, ex_c, ey_c)

    # Lower Horizontal Stepped Brushed-Silver Lip & Dark Column Clearance Shelf directly below gauges
    # Sits at Z = 0.895 .. 0.935 m, Y = -5.37 .. -5.295 m (keeps >= 35mm clear of Column Shroud & Stalks!)
    lip_c8 = [
        Vector((0.985, -5.375, 0.896)), Vector((0.535, -5.375, 0.896)),
        Vector((0.535, -5.295, 0.896)), Vector((0.985, -5.295, 0.896)),
        Vector((0.985, -5.375, 0.928)), Vector((0.535, -5.375, 0.928)),
        Vector((0.535, -5.298, 0.928)), Vector((0.985, -5.298, 0.928)),
    ]
    add_beveled_box(bm, uv_layer, lip_c8, 0.006, 2, M_SILVER, silver_h=Vector((-1, 0, 0)), silver_v=Vector((0, 0, 1)))

    # === Helper for Left & Right Raised Beveled Brushed-Silver Angled Wings ===
    def build_angled_silver_wing(
        hinge_pos: Vector,
        yaw_deg: float,      # inward yaw around +Z (positive rotates right wing toward +Y, negative left wing toward +Y)
        tilt_up_deg: float,  # upward tilt toward DriverPOV
        direction_sign: float,  # -1 for Left wing (+X world), +1 for Right wing (-X world)
        w_in: float, w_out: float,
        h_bot_in: float, h_bot_out: float,
        h_top_in: float, h_top_out: float,
        rim_width: float,
        rim_proud: float,
        corner_r: float,
    ) -> None:
        # Local frame: +u runs outward along the wing, +v runs up along tilted face, +n points out toward DriverPOV!
        rot_z = Matrix.Rotation(math.radians(yaw_deg), 3, "Z")
        base_u = rot_z @ Vector((-direction_sign, 0.0, 0.0))
        base_n = rot_z @ Vector((0.0, 1.0, 0.0))
        tr = math.radians(tilt_up_deg)
        u_ax = base_u.normalized()
        n_ax = (base_n * math.cos(tr) + Vector((0.0, 0.0, 1.0)) * math.sin(tr)).normalized()
        v_ax = (Vector((0.0, 0.0, 1.0)) * math.cos(tr) - base_n * math.sin(tr)).normalized()

        # Always keep horizontal silver brush axis pointing Driver-Left -> Driver-Right cleanly!
        h_silver = (-u_ax if direction_sign < 0 else u_ax).normalized()

        def wpt(u: float, v: float, n: float) -> Vector:
            return hinge_pos + u_ax * u + v_ax * v + n_ax * n

        # 1. Clean Smooth Empty Recessed Brushed-Silver Faceplate + Deep Dark Backing Housing
        poly_out = rounded_trapezoid_2d(
            w_in, w_out, w_in, w_out,
            h_bot_in, h_bot_out, h_top_in, h_top_out,
            (corner_r, corner_r, corner_r, corner_r),
            arc_steps=4,
        )
        if direction_sign < 0:
            poly_out.reverse()
        cx = sum(p[0] for p in poly_out) / float(len(poly_out))
        cy = sum(p[1] for p in poly_out) / float(len(poly_out))

        # Housing + flat empty recessed silver panel (inset slightly behind proud perimeter rim)
        plate_rings = []
        plate_specs = [
            (0.96, -0.095),  # rear backing buried cleanly inside dash shell
            (1.00, -0.014),  # dark outer side collar
            (0.99,  0.001),  # recessed empty brushed-silver plate perimeter
            (0.65,  0.0015), # smooth empty brushed-silver face mid-ring
        ]
        for sc, nd in plate_specs:
            plate_rings.append([wpt(cx + (pu - cx) * sc, cy + (pv - cy) * sc, nd) for (pu, pv) in poly_out])

        def pl_mat(i: int, j: int, f: bmesh.types.BMFace) -> int:
            return M_SOFT if i == 0 else M_SILVER

        p_faces = add_loft(
            bm,
            uv_layer,
            plate_rings,
            mat_idx=M_SILVER,
            closed_u=False,
            cap_start=True,
            cap_end=True,
            sharp_rings={1, 2},
            face_mat_fn=pl_mat,
            silver_horiz_axis=h_silver,
            silver_vert_axis=v_ax,
        )
        # Keep rear housing cap soft-touch dark
        n_pl = len(poly_out)
        for f in p_faces[-n_pl * 2 : -n_pl]:
            f.material_index = M_SOFT

        # 2. Signature Thick 3D Rounded Brushed-Silver Perimeter Frame Rim!
        # Sweeps a smooth 8-vert convex rounded rim (rim_width wide x rim_proud proud!) around poly_out!
        hw = rim_width * 0.5
        rim_xsec = [
            (-hw,        -0.005),              # inner base recessed cleanly into faceplate
            (-hw,         rim_proud * 0.55),   # inner wall rising proud above faceplate
            (-hw * 0.58,  rim_proud * 0.96),   # inner rounded bevel crown
            ( 0.0,        rim_proud * 1.00),   # top peak highlight ridge
            ( hw * 0.58,  rim_proud * 0.96),   # outer rounded bevel crown
            ( hw,         rim_proud * 0.52),   # outer flank
            ( hw,        -0.008),              # outer base hugging dash housing
            ( 0.0,       -0.010),              # rear core
        ]

        # Inset centerline slightly by hw so outer edge matches poly_out exactly!
        n_p = len(poly_out)
        rim_rings: list[list[Vector]] = []
        for i in range(n_p):
            p_prev = Vector(poly_out[(i - 1) % n_p])
            p_curr = Vector(poly_out[i])
            p_next = Vector(poly_out[(i + 1) % n_p])
            t1 = (p_curr - p_prev).normalized()
            t2 = (p_next - p_curr).normalized()
            tang = (t1 + t2).normalized()
            # Outward 2D normal (pointing away from plate center)
            n_out = Vector((tang.y, -tang.x))
            if n_out.dot(p_curr - Vector((cx, cy))) < 0.0:
                n_out = -n_out
            n_out.normalize()
            # Shift centerline inward by hw so rim wraps flush with plate perimeter
            c2 = p_curr - n_out * hw
            ring = [wpt(c2.x + n_out.x * lx, c2.y + n_out.y * lx, lz) for (lx, lz) in rim_xsec]
            rim_rings.append(ring)

        add_loft(
            bm,
            uv_layer,
            rim_rings,
            mat_idx=M_SILVER,
            closed_u=True,
            silver_horiz_axis=h_silver,
            silver_vert_axis=v_ax,
        )

        # 4 subtle corner screw dimples nestled inside the empty brushed-silver plate
        for su, sv in (
            (w_in + rim_width + 0.014, h_bot_in + rim_width + 0.014),
            (w_out - rim_width - 0.014, h_bot_out + rim_width + 0.014),
            (w_out - rim_width - 0.014, h_top_out - rim_width - 0.014),
            (w_in + rim_width + 0.014, h_top_in - rim_width - 0.014),
        ):
            add_screw_dimple(bm, uv_layer, wpt(su, sv, 0.0016), n_ax, h_silver, v_ax)

    # === 2B. Left Angled Brushed-Silver Wing (X = +0.98 .. +1.205, yaw 22 deg inward, tilt 18 deg up) ===
    build_angled_silver_wing(
        hinge_pos=Vector((0.978, -5.348, 1.032)),
        yaw_deg=-22.0,
        tilt_up_deg=18.0,
        direction_sign=-1.0,
        w_in=0.004, w_out=0.232,
        h_bot_in=-0.114, h_bot_out=-0.104,
        h_top_in=0.108, h_top_out=0.096,
        rim_width=0.016,
        rim_proud=0.014,
        corner_r=0.020,
    )

    # === 2C. Right Angled Brushed-Silver Wing (X = +0.23 .. +0.54, sweeping trapezoid, yaw 25 deg, tilt 22 deg) ===
    build_angled_silver_wing(
        hinge_pos=Vector((0.542, -5.348, 1.028)),
        yaw_deg=25.0,
        tilt_up_deg=22.0,
        direction_sign=1.0,
        w_in=0.004, w_out=0.336,
        h_bot_in=-0.118, h_bot_out=-0.106,
        h_top_in=0.116, h_top_out=0.098,
        rim_width=0.018,
        rim_proud=0.016,
        corner_r=0.026,
    )


# ---------------------------------------------------------------------------
# ZONE 3 — Stepped Lower Matte-Dark Plastic Console Terraces + Light-Gray Trim Bar
# ---------------------------------------------------------------------------
def build_zone3_stepped_terraces(bm: bmesh.types.BMesh, uv_layer) -> None:
    # 3A. Lower-Left Stepped Shelf (X = +0.96 .. +1.210, Z = 0.77 .. 0.92 m, protruding ~65mm rearward!)
    # Angles ~35 deg upward toward DriverPOV and blends smoothly into Zone 4's left side console!
    yaw_l = math.radians(-22.0)
    rot_l = Matrix.Rotation(yaw_l, 3, "Z")
    u_l = rot_l @ Vector((1.0, 0.0, 0.0))   # outward left (+X, +Y)
    f_l = rot_l @ Vector((0.0, 1.0, 0.0))   # toward driver (+Y, -X)
    orig_l = Vector((0.975, -5.330, 0.850))

    def lpt(u: float, fwd: float, z: float) -> Vector:
        p = orig_l + u_l * u + f_l * fwd
        return Vector((min(1.210, p.x), p.y, z))

    left_shelf_c8 = [
        lpt(-0.010, -0.055, 0.775), lpt(0.245, -0.055, 0.775),
        lpt(0.245,  0.070, 0.775), lpt(-0.010,  0.070, 0.775),
        lpt(-0.010, -0.055, 0.916), lpt(0.245, -0.055, 0.922),
        lpt(0.245,  0.032, 0.872), lpt(-0.010,  0.022, 0.862),
    ]
    add_beveled_box(bm, uv_layer, left_shelf_c8, 0.011, 3, M_SOFT, uv_scale=3.4)

    # 3B. Prominent Lower-Right Stepped Console Terrace (X = +0.22 .. +0.54, Z = 0.72 .. 0.90 m)
    # Projects ~85 mm rearward from beneath the right brushed-silver wing, matching its 25-deg inward yaw
    # and angled ~36 deg upward toward DriverPOV!
    yaw_r = math.radians(25.0)
    rot_r = Matrix.Rotation(yaw_r, 3, "Z")
    u_r = rot_r @ Vector((-1.0, 0.0, 0.0))  # outward right (-X, +Y)
    f_r = rot_r @ Vector((0.0, 1.0, 0.0))   # toward driver (+Y, +X)
    orig_r = Vector((0.545, -5.335, 0.820))

    def rpt(u: float, fwd: float, z: float) -> Vector:
        p = orig_r + u_r * u + f_r * fwd
        return Vector((max(0.218, p.x), p.y, z))

    right_terrace_c8 = [
        rpt(-0.010, -0.085, 0.735), rpt(0.358, -0.085, 0.735),
        rpt(0.358,  0.105, 0.742), rpt(-0.010,  0.095, 0.742),
        rpt(-0.010, -0.085, 0.908), rpt(0.358, -0.085, 0.905),
        rpt(0.358,  0.030, 0.848), rpt(-0.010,  0.020, 0.845),
    ]
    add_beveled_box(bm, uv_layer, right_terrace_c8, 0.012, 3, M_SOFT, uv_scale=3.4)

    # Signature light-gray angled horizontal trim bar bordering the bottom of the right stepped terrace!
    trim_bar_c8 = [
        rpt(-0.010, -0.060, 0.706), rpt(0.358, -0.060, 0.706),
        rpt(0.358,  0.106, 0.712), rpt(-0.010,  0.096, 0.712),
        rpt(-0.010, -0.060, 0.742), rpt(0.358, -0.060, 0.742),
        rpt(0.358,  0.108, 0.745), rpt(-0.010,  0.098, 0.745),
    ]
    add_beveled_box(bm, uv_layer, trim_bar_c8, 0.006, 2, M_WALL, uv_scale=2.5)


# ---------------------------------------------------------------------------
# ZONE 4 — Left-Side Driver Console Shell (X = +1.030 .. +1.212, Y = -5.22 .. -4.00 m)
# ---------------------------------------------------------------------------
def build_zone4_left_console(bm: bmesh.types.BMesh, uv_layer) -> None:
    # Continuous loft along Y from Y = -5.22 (front step-up into lower-left dash) back to Y = -3.995 (partition wall!)
    # Top deck (Z = 0.910 m, stepping smoothly up to Z = 0.955 m at Y = -5.22..-4.96 m) in MAT_Dash_LeftConsole_Trim,
    # inner vertical skirt (X = +1.030, Z = 0.540..0.910 m) in MAT_Dash_SoftTouch_Dark!
    ys = [-5.230, -5.180, -5.100, -5.020, -4.950, -4.820, -4.600, -4.300, -4.000]
    x_in = 1.030
    x_out = 1.211

    # 1. Satin Dark-Gunmetal Console Top Deck + Raised Forward Step-Up Cap
    deck_rings: list[list[Vector]] = []
    for y in ys:
        # Smooth S-curve step-up at forward end (Y = -5.22 .. -4.96 m)
        t_step = smoothstep(-4.955, -5.180, y)
        z_top = 0.910 + 0.045 * t_step
        z_bot = z_top - 0.030
        # 8-point smooth beveled deck cross-section (12 mm rounded inner armrest lip!)
        prof = [
            (x_out,        z_bot),
            (x_out,        z_top),
            (x_in + 0.016, z_top),
            (x_in + 0.005, z_top - 0.003),
            (x_in,         z_top - 0.012),
            (x_in,         z_bot + 0.006),
            (x_in + 0.008, z_bot),
            (x_out - 0.010, z_bot),
        ]
        deck_rings.append([Vector((px, y, pz)) for (px, pz) in prof])
    add_loft(bm, uv_layer, deck_rings, mat_idx=M_LCONS, cap_start=True, cap_end=True)

    # 2. Solid Matte-Charcoal Vertical Inner Console Skirt bolted dead-flat on Z = 0.540 m floor!
    skirt_rings: list[list[Vector]] = []
    for y in ys:
        t_step = smoothstep(-4.955, -5.180, y)
        z_top = 0.892 + 0.042 * t_step
        prof = [
            (x_out,        DRIVER_FLOOR_Z),
            (x_out,        z_top),
            (x_in + 0.006, z_top),
            (x_in + 0.006, DRIVER_FLOOR_Z),
        ]
        skirt_rings.append([Vector((px, y, pz)) for (px, pz) in prof])
    add_loft(bm, uv_layer, skirt_rings, mat_idx=M_SOFT, cap_start=True, cap_end=True, sharp_rings={0, len(ys) - 1})

    # 3. Clean Light-Gray Upper Wall Seal Strip (X = +1.211, Z = 0.905 .. 1.195 m window sill!)
    wall_c8 = [
        Vector((1.196, -5.230, 0.905)), Vector((1.212, -5.230, 0.905)),
        Vector((1.212, -4.000, 0.905)), Vector((1.196, -4.000, 0.905)),
        Vector((1.196, -5.230, 1.195)), Vector((1.212, -5.230, 1.195)),
        Vector((1.212, -4.000, 1.195)), Vector((1.196, -4.000, 1.195)),
    ]
    add_beveled_box(bm, uv_layer, wall_c8, 0.003, 1, M_WALL, uv_scale=2.2)


# ---------------------------------------------------------------------------
# ZONE 5 — Right Lower Light-Gray Pedestal, Column-Cleared Knee Bolster & Footwell Firewall
# ---------------------------------------------------------------------------
def build_zone5_pedestals_and_footwell(bm: bmesh.types.BMesh, uv_layer) -> None:
    # 5A. Right Lower Light-Gray Cab Pedestal (Z = 0.540 .. 0.720 m, wraps X=+0.22..+0.55 back to Y=-5.185 half-door!)
    yaw_r = math.radians(25.0)
    rot_r = Matrix.Rotation(yaw_r, 3, "Z")
    u_r = rot_r @ Vector((-1.0, 0.0, 0.0))
    f_r = rot_r @ Vector((0.0, 1.0, 0.0))
    orig_r = Vector((0.545, -5.335, 0.720))

    def rpt(u: float, fwd: float, z: float) -> Vector:
        p = orig_r + u_r * u + f_r * fwd
        return Vector((max(0.218, p.x), p.y, z))

    ped_c8 = [
        rpt(0.000, -0.220, DRIVER_FLOOR_Z), rpt(0.358, -0.220, DRIVER_FLOOR_Z),
        rpt(0.358,  0.072, DRIVER_FLOOR_Z), rpt(0.000,  0.055, DRIVER_FLOOR_Z),
        rpt(0.000, -0.220, 0.718),          rpt(0.358, -0.220, 0.718),
        rpt(0.358,  0.095, 0.718),          rpt(0.000,  0.085, 0.718),
    ]
    add_beveled_box(bm, uv_layer, ped_c8, 0.008, 2, M_WALL, uv_scale=2.2)

    # Seamless aisle-side return panel closing gap below right wing/pedestal & M3_Driver_Partition half-door (Y=-5.185)
    # Stays cleanly BELOW the right brushed-silver wing (Z_top = 0.725 m in front of wing, ZERO white fin clipping!)
    aisle_seal_c8 = [
        Vector((0.214, -5.680, ENTRY_FLOOR_Z)), Vector((0.265, -5.680, ENTRY_FLOOR_Z)),
        Vector((0.265, -5.182, ENTRY_FLOOR_Z)), Vector((0.214, -5.182, ENTRY_FLOOR_Z)),
        Vector((0.214, -5.680, 0.728)),         Vector((0.265, -5.680, 0.728)),
        Vector((0.265, -5.182, 0.722)),         Vector((0.214, -5.182, 0.722)),
    ]
    add_beveled_box(bm, uv_layer, aisle_seal_c8, 0.006, 2, M_WALL, uv_scale=2.2)

    # Dark sculpted side cheek cleanly enclosing the outer-right flank of the right brushed-silver wing housing
    # (sits tucked BEHIND the silver rim at X = 0.214..0.242, Y = -5.65..-5.33, Z = 0.72..1.11 m!)
    wing_cheek_c8 = [
        Vector((0.214, -5.660, 0.722)), Vector((0.248, -5.660, 0.722)),
        Vector((0.248, -5.320, 0.722)), Vector((0.214, -5.320, 0.722)),
        Vector((0.214, -5.660, 1.112)), Vector((0.248, -5.660, 1.112)),
        Vector((0.248, -5.340, 1.112)), Vector((0.214, -5.340, 1.112)),
    ]
    add_beveled_box(bm, uv_layer, wing_cheek_c8, 0.008, 2, M_SOFT, uv_scale=3.2)

    # 5B. Under-Dash Center Knee Bolster (X = +0.52 .. +1.03, Z = 0.78 .. 0.91 m)
    # Sculpted curved arch around steering column (X = +0.76) keeping >= 30 mm clearance behind M4_Column_Shroud!
    kb_xs = [1.035, 0.970, 0.900, 0.855, 0.820, 0.760, 0.700, 0.665, 0.620, 0.540, 0.515]
    kb_rings: list[list[Vector]] = []
    for x in kb_xs:
        # Smooth recessed clearance pocket around steering column center X = 0.760!
        dist_col = abs(x - 0.760)
        notch = 1.0 - smoothstep(0.065, 0.135, dist_col)
        y_face = -5.335 - 0.095 * notch  # steps cleanly forward to Y = -5.430 behind column sleeve (-5.35)!
        z_bot = 0.785 + 0.035 * notch
        prof = [
            (y_face - 0.16, z_bot + 0.02),
            (y_face - 0.16, 0.912),
            (y_face,        0.908),
            (y_face + 0.008, 0.885),
            (y_face + 0.004, z_bot + 0.012),
            (y_face - 0.012, z_bot),
        ]
        kb_rings.append([Vector((x, py, pz)) for (py, pz) in prof])
    add_loft(bm, uv_layer, kb_rings, mat_idx=M_SOFT, cap_start=True, cap_end=True)

    # 5C. Full Enclosed Angled Dark Footwell Firewall (X = +0.25 .. +1.04, Z = 0.540 .. 0.940 m)
    # Slopes cleanly from Y = -5.56 (top) forward-down to Y = -5.78 (floor) — 100% watertight footwell!
    fw_c8 = [
        Vector((1.045, -5.825, DRIVER_FLOOR_Z)), Vector((0.250, -5.825, DRIVER_FLOOR_Z)),
        Vector((0.250, -5.775, DRIVER_FLOOR_Z)), Vector((1.045, -5.775, DRIVER_FLOOR_Z)),
        Vector((1.045, -5.825, 0.945)),          Vector((0.250, -5.825, 0.945)),
        Vector((0.250, -5.555, 0.945)),          Vector((1.045, -5.555, 0.945)),
    ]
    add_beveled_box(bm, uv_layer, fw_c8, 0.006, 2, M_SOFT, uv_scale=3.0)

    # Left & right footwell kick-panel side seals (close underside of lower-left shelf & right pedestal to firewall)
    kick_l = [
        Vector((1.032, -5.800, DRIVER_FLOOR_Z)), Vector((1.210, -5.800, DRIVER_FLOOR_Z)),
        Vector((1.210, -5.215, DRIVER_FLOOR_Z)), Vector((1.032, -5.215, DRIVER_FLOOR_Z)),
        Vector((1.032, -5.800, 0.945)),          Vector((1.210, -5.800, 0.945)),
        Vector((1.210, -5.215, 0.945)),          Vector((1.032, -5.215, 0.945)),
    ]
    add_beveled_box(bm, uv_layer, kick_l, 0.004, 1, M_SOFT, uv_scale=3.0)


# ---------------------------------------------------------------------------
# ZONE 6 — Full-Width Passenger-Side Front Dash Bulkhead (X = +0.22 .. -1.212 m)
# ---------------------------------------------------------------------------
def build_zone6_passenger_bulkhead(bm: bmesh.types.BMesh, uv_layer) -> None:
    # Directly beneath the sweeping dark soft-touch upper brow (Z = 1.116 m) all the way to curb wall (-1.210):
    #   - Upper Dark Charcoal Molded Fascia Band (Z = 0.86 .. 1.070 m, MAT_Dash_SoftTouch_Dark)
    #   - Lower Light-Gray Molded Service Bulkhead (Z = 0.346 .. 0.86 m, MAT_Cabin_Wall_LightGray)
    #     with 2 crisp recessed vertical panel service seam grooves at X = -0.25 & X = -0.78!
    # Strictly stays forward of Y = -5.65 m across the front curb door zone (X < -0.45 m)!
    xs = [
        0.222, 0.160, 0.060, -0.080,
        -0.246, -0.250, -0.254,  # vertical service panel seam 1!
        -0.420, -0.580,
        -0.776, -0.780, -0.784,  # vertical service panel seam 2!
        -0.960, -1.120, -1.210,
    ]
    seam_xs = {-0.250, -0.780}

    # 6A. Upper Dark Charcoal Molded Fascia Band (Z = 0.960 .. 1.095 m, clears Arabic fire extinguisher sign below Z=0.96!)
    up_rings: list[list[Vector]] = []
    for x in xs:
        t_in = smoothstep(-0.220, 0.222, x)
        y_top = -5.745 + 0.355 * (t_in ** 1.45)
        y_bot = -5.785 + 0.325 * (t_in ** 1.45)
        y_back = -5.845
        prof = [
            (y_back, 0.955),
            (y_back, 1.095),
            (y_top,  1.090),
            (y_top + 0.006, 1.050),
            (y_bot + 0.004, 0.968),
            (y_bot - 0.006, 0.955),
        ]
        up_rings.append([Vector((x, py, pz)) for (py, pz) in prof])
    add_loft(bm, uv_layer, up_rings, mat_idx=M_SOFT, cap_start=True, cap_end=True, uv_scale=3.2)

    # 6B. Lower Light-Gray Molded Service Bulkhead (Z = 0.346 .. 0.962 m, tucked cleanly at Y=-5.808 behind fire extinguisher!)
    lo_rings: list[list[Vector]] = []
    for x in xs:
        t_in = smoothstep(-0.200, 0.222, x)
        seam_dip = -0.0028 if x in seam_xs else 0.0
        y_front = -5.808 + 0.320 * (t_in ** 1.65) + seam_dip
        y_back = -5.845
        prof = [
            (y_back,  ENTRY_FLOOR_Z),
            (y_back,  0.962),
            (y_front, 0.962),
            (y_front + 0.004, 0.948),
            (y_front + 0.002, ENTRY_FLOOR_Z + 0.012),
            (y_front - 0.004, ENTRY_FLOOR_Z),
        ]
        lo_rings.append([Vector((x, py, pz)) for (py, pz) in prof])
    add_loft(bm, uv_layer, lo_rings, mat_idx=M_WALL, cap_start=True, cap_end=True, uv_scale=2.2)


# ---------------------------------------------------------------------------
# Automated Clearances & Exterior Poke-Through Verification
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


def verify_dashboard_clearances(dash: bpy.types.Object) -> None:
    print("\n=== AUTOMATED DASHBOARD SHELL CLEARANCE & BOUNDS CHECK ===")
    bpy.context.view_layer.update()
    pts = [dash.matrix_world @ v.co for v in dash.data.vertices]
    z_min_all = min(p.z for p in pts)
    driver_pts = [p for p in pts if p.x >= 0.27]
    z_min_driver = min(p.z for p in driver_pts)
    door_zone_pts = [p for p in pts if p.x < -0.45]
    y_max_door = max(p.y for p in door_zone_pts)
    y_min_all = min(p.y for p in pts)

    print(f"  Z_min (all / passenger): {z_min_all:.4f} m (expected >= {ENTRY_FLOOR_Z:.4f} m)")
    print(f"  Z_min (driver X>=0.27):  {z_min_driver:.4f} m (expected >= {DRIVER_FLOOR_Z:.4f} m)")
    print(f"  Y_max in door zone (X<-0.45): {y_max_door:.4f} m (expected <= -5.620 m)")
    print(f"  Y_min overall: {y_min_all:.4f} m (windshield center at -5.973 m)")

    assert z_min_all >= ENTRY_FLOOR_Z - 0.002, f"Passenger Z_min below floor: {z_min_all}"
    assert z_min_driver >= DRIVER_FLOOR_Z - 0.002, f"Driver Z_min below platform: {z_min_driver}"
    assert y_max_door <= -5.620, f"Dash protrudes into front door zone: {y_max_door}"

    # Verify ZERO vertices protrude forward of windshield glass!
    ws = bpy.data.objects.get("M1_Glass_Windshield")
    if ws:
        ws_ymin = min((ws.matrix_world @ v.co).y for v in ws.data.vertices)
        assert y_min_all > ws_ymin + 0.010, f"Dash pokes near/past windshield: {y_min_all} vs {ws_ymin}"

    # Verify Column Shroud & Full Animated Stalk Throws (>= 15 mm clearance!)
    col_shroud = bpy.data.objects.get("M4_Column_Shroud")
    if col_shroud:
        d_col = min_dist_objects(col_shroud, dash) * 1000.0
        print(f"  M4_Column_Shroud <-> M4_Dashboard_Body min clearance: {d_col:.1f} mm (>=15mm)")
        assert d_col >= 15.0, f"Column shroud too close to dash: {d_col:.1f} mm"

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
            print(f"  Left Stalk [{label:10s}] <-> Dash clearance: {d:.1f} mm (>=15mm)")
            assert d >= 15.0, f"Left stalk clips dash in {label}: {d:.1f} mm"
        left_stalk.rotation_euler = orig_l

    right_stalk = bpy.data.objects.get("M4_Stalk_Right_Retarder")
    if right_stalk:
        orig_r = right_stalk.rotation_euler.copy()
        for label, deg_z in [("Stage 0", 0.0), ("Stage 2", -18.0), ("Stage 4", -36.0)]:
            right_stalk.rotation_euler = (R_COL @ Matrix.Rotation(math.radians(deg_z), 3, "Z")).to_euler("XYZ")
            d = min_dist_objects(right_stalk, dash) * 1000.0
            print(f"  Right Stalk [{label:7s}] <-> Dash clearance: {d:.1f} mm (>=15mm)")
            assert d >= 15.0, f"Right stalk clips dash in {label}: {d:.1f} mm"
        right_stalk.rotation_euler = orig_r
    bpy.context.view_layer.update()
    print("  ALL DASHBOARD CLEARANCES & STALK THROWS PASSED 100%!\n")


def main() -> None:
    col = bpy.data.collections.get("M4_Driver_Cockpit")
    assert col is not None, "M4_Driver_Cockpit missing!"

    mats = create_dash_materials()
    ext = ExteriorBoundary()

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    build_zone1_upper_cowl(bm, uv_layer, ext)
    build_zone2_silver_fascia(bm, uv_layer)
    build_zone3_stepped_terraces(bm, uv_layer)
    build_zone4_left_console(bm, uv_layer)
    build_zone5_pedestals_and_footwell(bm, uv_layer)
    build_zone6_passenger_bulkhead(bm, uv_layer)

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

    # Apply WeightedNormal for silky automotive shading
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
    print(f"Built M4_Dashboard_Body: {tris} tris (target 5000..9200), non_manifold={nm}")
    assert 5000 <= tris <= 9200, f"M4_Dashboard_Body tri count out of range: {tris}"
    assert nm == 0, f"M4_Dashboard_Body has {nm} non-manifold edges!"

    verify_dashboard_clearances(dash)

    # Keep VIEW_3D in MATERIAL preview
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            for sp in area.spaces:
                if sp.type == "VIEW_3D":
                    sp.shading.type = "MATERIAL"

    # Remove temporary inspection camera before saving .blend
    for cname in ("_TMP_INSPECT_CAM", "_TMP_POV_CAM"):
        c = bpy.data.objects.get(cname)
        if c is not None:
            d = c.data
            bpy.data.objects.remove(c, do_unlink=True)
            if d and d.users == 0:
                bpy.data.cameras.remove(d)

    # Pack all textures, save .blend, and export M4_Cockpit.fbx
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
