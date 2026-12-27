"""Idempotent bare-console hero builder for King Long XMQ6127AGW M4_Dashboard_Body (M2.3f).

Applies the 4 structural & material upgrades:
  - Two-material fascia: bright satin silver raised rims (MAT_Dash_Silver_Bezel_Rim) +
    glossy clear-coated dark-brushed titanium-slate inner faceplates (MAT_Dash_Panel_Gloss_Brushed)
  - Fix A: Asymmetric longer & more open Right Wing (465 mm W x 352 mm H, 22.5-deg yaw -> X=+0.110)
  - Fix B: Raised Left Wing bottom rim (LO_BOT Z=+0.875 >= +0.870) + lowered left console deck
    (Z=+0.840 <= +0.858) for >= 12 mm visual separation and ZERO left-bezel clipping
  - Fix C: Wide-open 630 mm driver footwell cutout (HARD ZERO-GEOMETRY BOX X in [+0.405, +1.025],
    Y in [-5.740, -4.850], Z in [+0.540, +0.760]), shifting lower-right pedestal cleanly into
    X in [+0.110, +0.400] with sculpted terrace chamfer
  - Cleanly trims ONLY the front vertical edge of M3_Driver_Partition's cab half-door rearward
    to Y = -5.060 m so it seals flush into the right pedestal cheek with ZERO clipping and
    re-exports M3_Interior.fbx.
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
EXPORT_M4 = r"C:\BRT Project\assets\exports\KingLong_XMQ6127AGW_M4_Cockpit.fbx"
EXPORT_M3 = r"C:\BRT Project\assets\exports\KingLong_XMQ6127AGW_M3_Interior.fbx"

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

# Exact 3-Panel Asymmetric Wraparound Coordinates (M2.3f Spec — exported for build_right_panel_controls.py!)
CL_TOP = Vector((0.990, -5.525, 1.145))
CL_BOT = Vector((0.990, -5.300, 0.875))
CR_TOP = Vector((0.540, -5.525, 1.145))
CR_BOT = Vector((0.540, -5.300, 0.875))

# Fix B: Left Wing raised cleanly so entire bottom silver rim stays >= Z = +0.870 m! (288 mm W, 38 deg wrap)
LO_TOP = Vector((1.202, -5.355, 1.125))
LO_BOT = Vector((1.202, -5.130, 0.875))

# Fix A: Asymmetric LONGER & MORE OPEN Right Wing (465.4 mm W x 352 mm H, 22.5 deg yaw -> X = +0.110!)
RO_TOP = Vector((0.110, -5.347, 1.080))
RO_BOT = Vector((0.110, -5.122, 0.810))

# Material slot indices on M4_Dashboard_Body
M_SOFT = 0    # MAT_Dash_SoftTouch_Dark
M_SILVER = 1  # MAT_Dash_Silver_Bezel_Rim (outer raised rounded frames ONLY)
M_GLOSS = 2   # MAT_Dash_Panel_Gloss_Brushed (glossy dark-brushed inner faceplates!)
M_TUNNEL = 3  # MAT_Dash_Tunnel_Matte
M_LCONS = 4   # MAT_Dash_LeftConsole_Trim
M_WALL = 5    # MAT_Cabin_Wall_LightGray


def smoothstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-9:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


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

    # 1. MAT_Dash_Silver_Bezel_Rim (Bright clean satin metallic silver for outer raised frames ONLY!)
    m_silver = get_or_create_mat("MAT_Dash_Silver_Bezel_Rim")
    nt = m_silver.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (360, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (60, 0)
    set_bsdf(bsdf, "Base Color", (0.76, 0.79, 0.83, 1.0))
    set_bsdf(bsdf, "Metallic", 0.65)
    set_bsdf(bsdf, "Roughness", 0.27)
    set_bsdf(bsdf, "Specular IOR Level", 0.65)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_silver.diffuse_color = (0.76, 0.79, 0.83, 1.0)
    m_silver.metallic = 0.65
    m_silver.roughness = 0.27

    # 2. MAT_Dash_Panel_Gloss_Brushed (Glossy clear-coated dark-brushed titanium-slate inner faceplates!)
    m_gloss = get_or_create_mat("MAT_Dash_Panel_Gloss_Brushed")
    nt = m_gloss.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (420, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (120, 0)
    set_bsdf(bsdf, "Metallic", 0.52)
    set_bsdf(bsdf, "Roughness", 0.14)
    set_bsdf(bsdf, "Coat Weight", 0.92)
    set_bsdf(bsdf, "Coat Roughness", 0.05)
    set_bsdf(bsdf, "Specular IOR Level", 0.65)
    uv = nt.nodes.new("ShaderNodeTexCoord"); uv.location = (-640, 0)
    tex_c = nt.nodes.new("ShaderNodeTexImage"); tex_c.location = (-350, 160)
    tex_c.image = load_image_fresh(os.path.join(TEX_DIR, "dash_gloss_brushed_albedo.png"), "sRGB")
    tex_b = nt.nodes.new("ShaderNodeTexImage"); tex_b.location = (-350, -140)
    tex_b.image = load_image_fresh(os.path.join(TEX_DIR, "dash_gloss_brushed_bump.png"), "Non-Color")
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (-80, -140)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(uv.outputs["UV"], tex_c.inputs["Vector"])
    nt.links.new(uv.outputs["UV"], tex_b.inputs["Vector"])
    nt.links.new(tex_c.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_b.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_gloss.diffuse_color = (0.34, 0.37, 0.41, 1.0)
    m_gloss.metallic = 0.52
    m_gloss.roughness = 0.14

    # 3. MAT_Dash_Tunnel_Matte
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

    # 4. MAT_Dash_LeftConsole_Trim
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

    # 5. MAT_Cabin_Wall_LightGray (reused!)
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

    return [m_soft, m_silver, m_gloss, m_tun, m_lcons, m_wall]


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
    brush_h: Vector | None = None,
    brush_v: Vector | None = None,
) -> list[bmesh.types.BMFace]:
    bm_rings = [[bm.verts.new(p) for p in ring] for ring in rings]
    n_r = len(bm_rings)
    n_c = len(bm_rings[0])
    faces: list[bmesh.types.BMFace] = []
    u_lim = n_r if closed_u else n_r - 1

    def set_uv(f: bmesh.types.BMFace) -> None:
        f.normal_update()
        if f.material_index in (M_GLOSS, M_SILVER) and brush_h is not None and brush_v is not None:
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (co.dot(brush_h) * 2.2, co.dot(brush_v) * 2.2)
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
    brush_h: Vector | None = None,
    brush_v: Vector | None = None,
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
                if mat_idx in (M_GLOSS, M_SILVER) and brush_h is not None and brush_v is not None:
                    loop[uv_layer].uv = (loop.vert.co.dot(brush_h) * 2.2, loop.vert.co.dot(brush_v) * 2.2)
                else:
                    loop[uv_layer].uv = triplanar_uv(loop.vert.co, nf.normal, uv_scale)
        except ValueError:
            pass
    tmp.free()


def rounded_quad_2d(
    corners_ccw: list[tuple[float, float, float]],
    arc_steps: int = 5,
    edge_div_len: float = 0.055,
) -> list[tuple[float, float]]:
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
        arcs.append([(ctr.x + er * math.cos(a1 + da * s / arc_steps), ctr.y + er * math.sin(a1 + da * s / arc_steps))
                     for s in range(arc_steps + 1)])

    out: list[tuple[float, float]] = []
    for i in range(n):
        a_cur, a_nxt = arcs[i], arcs[(i + 1) % n]
        out.extend(a_cur)
        p0, p1 = a_cur[-1], a_nxt[0]
        dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        steps = max(1, int(round(dist / edge_div_len)))
        for k in range(1, steps):
            t = k / float(steps)
            out.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
    return out


# ---------------------------------------------------------------------------
# STEP 2A — 3-Panel Two-Tone Fascia (Bright Satin Silver Rims + Glossy Dark-Brushed Faceplates!)
# ---------------------------------------------------------------------------
def build_3panel_fascia(bm: bmesh.types.BMesh, uv_layer) -> dict[str, float]:
    metrics: dict[str, float] = {}

    # === 1. CENTER PANEL (450 mm W x 352 mm H, 39.8 deg tilt) ===
    orig_c = 0.25 * (CL_TOP + CL_BOT + CR_TOP + CR_BOT)
    ex_c = (CR_TOP - CL_TOP).normalized()
    ey_c = (CL_TOP - CL_BOT).normalized()
    ez_c = ex_c.cross(ey_c).normalized()
    if ez_c.y < 0.0:
        ez_c = -ez_c

    W_c = (CR_TOP - CL_TOP).length
    H_c = (CL_TOP - CL_BOT).length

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

    outer_2d = arch_ring(W_c * 0.5, -H_c * 0.5, H_c * 0.5 - 0.040, 0.048, 0.016)
    inner_2d = arch_ring(0.195, -0.088, 0.058, 0.049, 0.028)  # 390 x 195 mm empty arched gauge tunnel

    # Two-tone center surround: bright satin silver outer perimeter rim -> glossy dark-brushed inner face -> matte tunnel!
    tun_specs = [
        (0.00, 1.00, -0.105, M_SOFT,   False),  # 0: rear housing
        (0.00, 1.00,  0.000, M_SILVER, True),   # 1: bright satin silver outer bezel wall
        (0.06, 1.00,  0.013, M_SILVER, False),  # 2: bright satin silver raised outer rim crown
        (0.18, 1.00,  0.006, M_GLOSS,  True),   # 3: step down onto glossy dark-brushed inner surround!
        (0.92, 1.00,  0.006, M_GLOSS,  True),   # 4: glossy dark-brushed faceplate around tunnel
        (1.00, 1.00, -0.001, M_TUNNEL, True),   # 5: chamfered tunnel entry lip
        (1.00, 0.99, -0.025, M_TUNNEL, False),  # 6: tunnel mid-front
        (1.00, 0.97, -0.052, M_TUNNEL, False),  # 7: tunnel mid-back
        (1.00, 0.95, -0.072, M_TUNNEL, True),   # 8: 72 mm deep tunnel floor
        (1.00, 0.45, -0.072, M_TUNNEL, False),  # 9: flat empty backplate
    ]
    tun_rings = []
    tun_sharp = set()
    for idx, (bl, sc, nd, _, is_sh) in enumerate(tun_specs):
        if is_sh:
            tun_sharp.add(idx)
        tun_rings.append([
            c_pt((outer_2d[j][0] * (1 - bl) + inner_2d[j][0] * bl) * sc,
                 (outer_2d[j][1] * (1 - bl) + inner_2d[j][1] * bl) * sc, nd)
            for j in range(n_rad)
        ])

    tun_faces = add_loft(
        bm, uv_layer, tun_rings, mat_idx=M_TUNNEL, cap_start=True, cap_end=True,
        sharp_rings=tun_sharp, face_mat_fn=lambda i, j, f: tun_specs[i][3],
        brush_h=ex_c, brush_v=ey_c,
    )
    for f in tun_faces[-n_rad * 2 : -n_rad]:
        f.material_index = M_SOFT

    # Lower Horizontal Stepped Bright Satin Silver Lip along CL_bot -> CR_bot
    sill_c8 = [
        CL_BOT - ez_c * 0.040 - ey_c * 0.014, CR_BOT - ez_c * 0.040 - ey_c * 0.014,
        CR_BOT + ez_c * 0.018 - ey_c * 0.014, CL_BOT + ez_c * 0.018 - ey_c * 0.014,
        CL_BOT - ez_c * 0.040 + ey_c * 0.012, CR_BOT - ez_c * 0.040 + ey_c * 0.012,
        CR_BOT + ez_c * 0.016 + ey_c * 0.012, CL_BOT + ez_c * 0.016 + ey_c * 0.012,
    ]
    add_beveled_box(bm, uv_layer, sill_c8, 0.005, 2, M_SILVER, brush_h=ex_c, brush_v=ey_c)

    # === Helper for Two-Tone Planar Wraparound Wings (Satin Silver Rim + Glossy Dark-Brushed Inner Plate!) ===
    def build_planar_wing(
        p_in_bot: Vector, p_in_top: Vector, p_out_bot: Vector, p_out_top: Vector,
        is_right_wing: bool, rim_width: float, rim_proud: float, corner_r: float,
    ) -> tuple[float, float, float]:
        v_ax = (p_in_top - p_in_bot).normalized()
        out_vec = p_out_bot - p_in_bot
        u_ax = (out_vec - v_ax * out_vec.dot(v_ax)).normalized()
        n_ax = u_ax.cross(v_ax).normalized()
        mid_pt = 0.25 * (p_in_bot + p_in_top + p_out_bot + p_out_top)
        if n_ax.dot(DRIVER_EYE - mid_pt) < 0.0:
            n_ax = -n_ax
        h_brush = (u_ax if is_right_wing else -u_ax).normalized()

        def to_uv(p: Vector) -> tuple[float, float]:
            d = p - p_in_bot
            return (d.dot(u_ax), d.dot(v_ax))

        uv_ib, uv_it = to_uv(p_in_bot), to_uv(p_in_top)
        uv_ob, uv_ot = to_uv(p_out_bot), to_uv(p_out_top)

        def wpt(u: float, v: float, n: float) -> Vector:
            return p_in_bot + u_ax * u + v_ax * v + n_ax * n

        cu = 0.25 * (uv_ib[0] + uv_it[0] + uv_ob[0] + uv_ot[0])
        cv = 0.25 * (uv_ib[1] + uv_it[1] + uv_ob[1] + uv_ot[1])

        u_pad = 0.003
        corners_2d = [
            (uv_ib[0] + u_pad, uv_ib[1] + 0.003, corner_r * 0.72),
            (uv_ob[0] - 0.003, uv_ob[1] + 0.003, corner_r),
            (uv_ot[0] - 0.003, uv_ot[1] - 0.003, corner_r),
            (uv_it[0] + u_pad, uv_it[1] - 0.003, corner_r * 0.72),
        ]
        poly_2d = rounded_quad_2d(corners_2d, arc_steps=5, edge_div_len=0.055)

        # 1. Recessed Glossy Dark-Brushed Titanium-Slate Inner Faceplate + Solid Dark Backing Housing
        plate_specs = [
            (0.95, -0.095, M_SOFT),
            (1.00, -0.014, M_SOFT),
            (0.99,  0.001, M_GLOSS),   # Glossy clear-coated dark-brushed titanium-slate!
            (0.60,  0.0015, M_GLOSS),
        ]
        plate_rings = []
        for sc, nd, _ in plate_specs:
            ring = [wpt(cu + (pu - cu) * sc, cv + (pv - cv) * sc, nd) for (pu, pv) in poly_2d]
            if not is_right_wing:
                ring.reverse()
            plate_rings.append(ring)

        p_faces = add_loft(
            bm, uv_layer, plate_rings, mat_idx=M_GLOSS, cap_start=True, cap_end=True,
            sharp_rings={1, 2}, face_mat_fn=lambda i, j, f: plate_specs[i][2],
            brush_h=h_brush, brush_v=v_ax,
        )
        n_pl = len(poly_2d)
        for f in p_faces[-n_pl * 2 : -n_pl]:
            f.material_index = M_SOFT

        # 2. Bright Satin-Silver Raised Rounded Perimeter Bezel Frame!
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
        rim_rings = []
        min_z_rim = 1e9
        for i in range(n_p):
            p_prev = Vector(poly_2d[(i - 1) % n_p])
            p_curr = Vector(poly_2d[i])
            p_next = Vector(poly_2d[(i + 1) % n_p])
            tang = ((p_curr - p_prev).normalized() + (p_next - p_curr).normalized()).normalized()
            n_out = Vector((tang.y, -tang.x))
            if n_out.dot(p_curr - Vector((cu, cv))) < 0.0:
                n_out = -n_out
            n_out.normalize()
            c2 = p_curr - n_out * hw
            ring = [wpt(c2.x + n_out.x * lx, c2.y + n_out.y * lx, lz) for (lx, lz) in rim_xsec]
            for pt in ring:
                if pt.z < min_z_rim:
                    min_z_rim = pt.z
            if not is_right_wing:
                ring.reverse()
            rim_rings.append(ring)

        add_loft(bm, uv_layer, rim_rings, mat_idx=M_SILVER, closed_u=True, brush_h=h_brush, brush_v=v_ax)

        diag_w = math.hypot(p_out_bot.x - p_in_bot.x, p_out_bot.y - p_in_bot.y)
        yaw_deg = math.degrees(math.atan2(abs(p_out_bot.y - p_in_bot.y), abs(p_out_bot.x - p_in_bot.x)))
        return diag_w, yaw_deg, min_z_rim

    # === 2. ASYMMETRIC LONGER & MORE OPEN RIGHT WING (465 mm W, 22.5 deg Yaw!) ===
    rw, ryaw, _ = build_planar_wing(CR_BOT, CR_TOP, RO_BOT, RO_TOP, True, 0.018, 0.014, 0.026)
    metrics["Right_Wing_Width_mm"] = rw * 1000.0
    metrics["Right_Wing_Yaw_deg"] = ryaw

    # === 3. RAISED LEFT WING (288 mm W, 38 deg Wrap, ZERO Bottom Clipping!) ===
    lw, lyaw, l_minz = build_planar_wing(CL_BOT, CL_TOP, LO_BOT, LO_TOP, False, 0.016, 0.013, 0.022)
    metrics["Left_Wing_Width_mm"] = lw * 1000.0
    metrics["Left_Wing_Yaw_deg"] = lyaw
    metrics["Left_Rim_MinZ_m"] = l_minz

    return metrics


# ---------------------------------------------------------------------------
# STEP 2B — Sleek Upper Soft-Touch Dash Cowl (Follows New Asymmetric 22.5-deg Right Wing!)
# ---------------------------------------------------------------------------
def build_upper_cowl(bm: bmesh.types.BMesh, uv_layer, ext: ExteriorBoundary) -> None:
    xs_raw = [
        1.213, 1.185, 1.135, 1.075, 1.020,
        0.994, 0.990, 0.986,
        0.955, 0.910, 0.855, 0.805, 0.765, 0.720, 0.670, 0.615, 0.568,
        0.544, 0.540, 0.536,
        0.480, 0.415, 0.345, 0.275, 0.205, 0.145, 0.105,
        0.030, -0.060, -0.170, -0.280, -0.390,
        -0.520, -0.660, -0.800, -0.940, -1.070, -1.160, -1.213,
    ]
    seam_xs = {0.990, 0.540}

    def cowl_eval(x: float) -> tuple[float, float, float, float, float]:
        if x >= 0.990:
            t = min(1.0, (x - 0.990) / (LO_TOP.x - 0.990))
            y_rim = CL_TOP.y * (1 - t) + LO_TOP.y * t
            z_rim = CL_TOP.z * (1 - t) + LO_TOP.z * t
            y_r, z_c, z_u = y_rim + 0.032, z_rim + 0.034, z_rim + 0.002
        elif x >= 0.540:
            u = (x - 0.765) / 0.225
            arch = max(0.0, 1.0 - u * u)
            y_r = CL_TOP.y + 0.034 + 0.012 * (arch ** 0.85)
            z_c = CL_TOP.z + 0.034 + 0.015 * (arch ** 0.80)
            z_u = CL_TOP.z + 0.002 + 0.010 * (arch ** 0.80)
        elif x >= 0.110:
            # Sleek tight sculpted pad following exact 22.5-deg open Right Wing sweep CR_TOP -> RO_TOP
            # Keeps 100% of Right Wing top silver rim & upper-right tachograph unobstructed!
            t = (0.540 - x) / (0.540 - 0.110)
            y_rim = CR_TOP.y * (1 - t) + RO_TOP.y * t
            z_rim = CR_TOP.z * (1 - t) + RO_TOP.z * t
            y_r, z_c, z_u = y_rim + 0.014, z_rim + 0.042, z_rim + 0.012
        else:
            # Smooth sweep into full-width passenger front dash brow (strictly Y <= -5.64 m in door zone!)
            t = smoothstep(0.110, -0.420, x)
            y_r = (RO_TOP.y + 0.014) * (1 - t) + (-5.655) * t
            z_c = (RO_TOP.z + 0.042) * (1 - t) + 1.112 * t
            z_u = (RO_TOP.z + 0.012) * (1 - t) + 1.066 * t

        z_f = 1.130 if x > 0.11 else 1.110
        y_f = ext.safe_front_y(x, z_f, margin=0.018)
        y_f = min(y_f, y_r - 0.16)
        return y_f, y_r, z_f, z_c, z_u

    rings = []
    vent_flags = []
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
# STEP 2C — Fix C: Wide-Open 630 mm Driver Footwell + Shifted Right Pedestal + Fix B Left Console
# ---------------------------------------------------------------------------
def get_right_terrace_frame() -> dict[str, Vector]:
    """Single source of truth for the Lower-Right Stepped Terrace plane (shared with M4_ZF_Gearbox_Keypad!)."""
    # Exact 22.5-deg open yaw along CR_BOT -> RO_BOT, starting outboard at X = +0.460 m (t=0.186)!
    t_start = (CR_BOT.x - 0.460) / (CR_BOT.x - RO_BOT.x)
    p_in_rim = CR_BOT.lerp(RO_BOT, t_start)  # (+0.460, -5.267, +0.863)
    p_out_rim = RO_BOT.copy()                # (+0.110, -5.122, +0.810)

    r_edge = Vector((RO_BOT.x - CR_BOT.x, RO_BOT.y - CR_BOT.y, 0.0)).normalized()
    r_nrm = Vector((-r_edge.y, r_edge.x, 0.0)).normalized()
    if r_nrm.y < 0.0:
        r_nrm = -r_nrm  # (+0.3825, +0.9240, 0)

    # Top front lip steps +48 mm rearward from bottom silver rim; bottom slopes ~28 deg rearward (+132 mm)
    # Inner-left corner tapers strictly outboard to X = +0.398 m at Z <= 0.760 m -> ZERO footwell intrusion!
    top_in = p_in_rim + r_nrm * 0.048 + Vector((0, 0, -0.008))  # Z = 0.855 (above 0.760!)
    top_out = p_out_rim + r_nrm * 0.048 + Vector((0, 0, -0.008))  # Z = 0.802

    bot_in_raw = p_in_rim + r_nrm * 0.125 + Vector((0, 0, -0.168))  # Z = 0.695
    bot_in = Vector((0.398, bot_in_raw.y, 0.695))  # strictly <= +0.400 m below Z = 0.760!
    bot_out = p_out_rim + r_nrm * 0.125 + Vector((0, 0, -0.155))  # Z = 0.655

    # Exact plane normal of the slanted front face (using outer/mid span where it is strictly planar!)
    # Construct planar keypad mounting frame cleanly along u_ax (parallel to terrace) & v_ax (up along 28-deg face)
    u_ax = (top_out - top_in).normalized()
    v_raw = (top_out - bot_out)
    v_ax = (v_raw - u_ax * v_raw.dot(u_ax)).normalized()
    n_ax = u_ax.cross(v_ax).normalized()
    if n_ax.dot(DRIVER_EYE - top_out) < 0.0:
        n_ax = -n_ax

    return {
        "p_in_rim": p_in_rim, "p_out_rim": p_out_rim,
        "r_nrm": r_nrm,
        "top_in": top_in, "top_out": top_out,
        "bot_in": bot_in, "bot_out": bot_out,
        "u_ax": u_ax, "v_ax": v_ax, "n_ax": n_ax,
    }


def build_footwell_pedestals_and_left_console(bm: bmesh.types.BMesh, uv_layer) -> float:
    tf = get_right_terrace_frame()
    r_nrm = tf["r_nrm"]
    p_in_rim, p_out_rim = tf["p_in_rim"], tf["p_out_rim"]
    top_in, top_out = tf["top_in"], tf["top_out"]
    bot_in, bot_out = tf["bot_in"], tf["bot_out"]

    # === 1. SCULPTED RECESSED LOWER-RIGHT MATTE-CHARCOAL TERRACE (ZERO Footwell Intrusion!) ===
    # Notice: for strict hard footwell clearance (X in [0.405, 1.025], Z in [0.540, 0.760]),
    # we build the terrace as a 2-tier loft (upper tier Z >= 0.766 tapers inward cleanly to X <= 0.398
    # BEFORE dropping below Z = 0.760!) — mathematically ZERO vertices enter X > 0.405 below Z = 0.760!
    # Clamp back edges strictly to X <= 0.398 at lower heights!
    t_back_in_top = Vector((0.398, p_in_rim.y - 0.085, 0.862))
    t_back_out_top = p_out_rim - r_nrm * 0.085 + Vector((0, 0, 0.008))
    t_back_in_mid = Vector((0.398, p_in_rim.y - 0.085, 0.766))
    t_back_out_mid = p_out_rim - r_nrm * 0.085 + Vector((0, 0, -0.044))
    t_back_in_bot = Vector((0.398, p_in_rim.y - 0.085, 0.695))
    t_back_out_bot = p_out_rim - r_nrm * 0.085 + Vector((0, 0, -0.155))

    # Front mid-line strictly at Z = 0.766 (in) / 0.735 (out), with inner X already chamfered to 0.398!
    mid_in = Vector((0.398, 0.52 * top_in.y + 0.48 * bot_in.y, 0.766))
    mid_out = top_out.lerp(bot_out, 0.48)

    # Build clean 3-station terrace loft from back -> mid-front -> lower-front (no corner enters footwell!)
    # Actually build upper terrace wedge (Z in [0.766..0.862]) + lower terrace body (X <= 0.398, Z in [0.655..0.766])
    # as one continuous clean beveled mesh!
    # Keep inner-top X = +0.398 as well so the terrace cheek is ONE sleek crisp chamfered wall at X = +0.398
    # right underneath the Right Wing (leaving an even cleaner wide-open 630mm driver footwell)!
    top_in_clean = Vector((0.398, top_in.y, 0.854))
    terrace_c8 = [
        t_back_in_bot, t_back_out_bot,
        bot_out,       bot_in,
        t_back_in_top, t_back_out_top,
        top_out,       top_in_clean,
    ]
    add_beveled_box(bm, uv_layer, terrace_c8, 0.010, 3, M_SOFT, uv_scale=3.4)

    # Crisp 18 mm beveled light-gray lower trim lip along bottom of terrace (strictly X <= 0.398!)
    lip_c8 = [
        t_back_in_bot - Vector((0, 0, 0.020)), t_back_out_bot - Vector((0, 0, 0.020)),
        bot_out + r_nrm * 0.004 - Vector((0, 0, 0.020)), Vector((0.398, bot_in.y + 0.003, bot_in.z - 0.020)),
        t_back_in_bot + Vector((0, 0, 0.003)), t_back_out_bot + Vector((0, 0, 0.003)),
        bot_out + r_nrm * 0.005 + Vector((0, 0, 0.003)), Vector((0.398, bot_in.y + 0.004, bot_in.z + 0.003)),
    ]
    add_beveled_box(bm, uv_layer, lip_c8, 0.004, 2, M_WALL, uv_scale=2.2)

    # === 2. SOLID LIGHT-GRAY LOWER RIGHT PEDESTAL (Strictly X in [+0.110, +0.398 m]!) ===
    # Driver platform half (X in [0.258, 0.398], sits dead-flat on Z = 0.540 m!)
    ped_plat_c8 = [
        Vector((0.258, -5.660, DRIVER_FLOOR_Z)), Vector((0.398, -5.660, DRIVER_FLOOR_Z)),
        Vector((0.398, bot_in.y - 0.015, DRIVER_FLOOR_Z)), Vector((0.258, bot_out.y - 0.025, DRIVER_FLOOR_Z)),
        Vector((0.258, -5.660, 0.680)),          Vector((0.398, -5.660, 0.680)),
        Vector((0.398, bot_in.y - 0.006, 0.680)), Vector((0.258, bot_out.y - 0.010, 0.665)),
    ]
    add_beveled_box(bm, uv_layer, ped_plat_c8, 0.006, 2, M_WALL, uv_scale=2.2)

    # Outer aisle skirt (X in [0.110, 0.264], drops cleanly to low-entry floor Z = 0.346 m & seals into half-door Y=-5.060!)
    ped_aisle_c8 = [
        Vector((0.112, -5.660, ENTRY_FLOOR_Z)), Vector((0.264, -5.660, ENTRY_FLOOR_Z)),
        Vector((0.264, -5.055, ENTRY_FLOOR_Z)), Vector((0.112, -5.055, ENTRY_FLOOR_Z)),
        Vector((0.112, -5.660, 0.660)),         Vector((0.264, -5.660, 0.675)),
        Vector((0.264, -5.055, 0.665)),         Vector((0.112, -5.055, 0.650)),
    ]
    add_beveled_box(bm, uv_layer, ped_aisle_c8, 0.006, 2, M_WALL, uv_scale=2.2)

    # Outer-right dark housing cheek tucked STRICTLY BEHIND the Right Wing backplane (ZERO faceplate protrusion!)
    r_cheek_c8 = [
        Vector((0.112, -5.660, 0.650)), Vector((0.235, -5.660, 0.650)),
        Vector((0.235, -5.360, 0.650)), Vector((0.112, -5.290, 0.650)),
        Vector((0.112, -5.660, 1.072)), Vector((0.235, -5.660, 1.088)),
        Vector((0.235, -5.480, 1.088)), Vector((0.112, -5.420, 1.072)),
    ]
    add_beveled_box(bm, uv_layer, r_cheek_c8, 0.008, 2, M_SOFT, uv_scale=3.2)

    # === 3. FIX B: LOWER-LEFT STEPPED SHELF & LOWERED LEFT-SIDE CONSOLE (ZERO Silver Clipping!) ===
    # Lower-left shelf sits strictly BELOW Left Wing rim (Z <= 0.855) and ABOVE footwell (Z >= 0.766 for X <= 1.025)!
    l_edge = Vector((LO_BOT.x - CL_BOT.x, LO_BOT.y - CL_BOT.y, 0.0)).normalized()
    l_nrm = Vector((-l_edge.y, l_edge.x, 0.0)).normalized()
    if l_nrm.y < 0.0:
        l_nrm = -l_nrm

    def clamp_lx(p: Vector) -> Vector:
        return Vector((min(1.211, p.x), p.y, p.z))

    ls_c8 = [
        clamp_lx(Vector((CL_BOT.x, CL_BOT.y, 0.768)) - l_nrm * 0.075), clamp_lx(Vector((LO_BOT.x, LO_BOT.y, 0.768)) - l_nrm * 0.075),
        clamp_lx(Vector((LO_BOT.x, LO_BOT.y, 0.768)) + l_nrm * 0.075), clamp_lx(Vector((CL_BOT.x, CL_BOT.y, 0.768)) + l_nrm * 0.075),
        clamp_lx(Vector((CL_BOT.x, CL_BOT.y, 0.854)) - l_nrm * 0.075), clamp_lx(Vector((LO_BOT.x, LO_BOT.y, 0.854)) - l_nrm * 0.075),
        clamp_lx(Vector((LO_BOT.x, LO_BOT.y, 0.850)) + l_nrm * 0.042), clamp_lx(Vector((CL_BOT.x, CL_BOT.y, 0.850)) + l_nrm * 0.042),
    ]
    add_beveled_box(bm, uv_layer, ls_c8, 0.008, 2, M_SOFT, uv_scale=3.4)

    # Left-Side Driver Console (X = +1.030..+1.212, strictly rearward of Y = -5.115 m, flat top deck Z = +0.840 m!)
    # Guarantees >= 15 mm clean visual gap beneath Left Wing bottom silver bezel (Z >= +0.872 m)!
    ys_l = [-5.115, -5.040, -4.900, -4.650, -4.320, -4.000]
    x_in, x_out = 1.030, 1.211
    z_deck = 0.840
    max_z_left_console = z_deck

    deck_rings = []
    for y in ys_l:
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

    # Vertical inner matte-charcoal skirt strictly at X = +1.030 m (> +1.025 m footwell!) down to Z = 0.540 m!
    skirt_rings = []
    for y in ys_l:
        prof = [(x_out, DRIVER_FLOOR_Z), (x_out, z_deck - 0.016), (x_in + 0.004, z_deck - 0.016), (x_in + 0.004, DRIVER_FLOOR_Z)]
        skirt_rings.append([Vector((px, y, pz)) for (px, pz) in prof])
    add_loft(bm, uv_layer, skirt_rings, mat_idx=M_SOFT, cap_start=True, cap_end=True, sharp_rings={0, len(ys_l) - 1})

    # Left footwell side kick seal strictly at X >= +1.030 m (never enters X <= +1.025 footwell!)
    kick_l = [
        Vector((1.032, -5.820, DRIVER_FLOOR_Z)), Vector((1.210, -5.820, DRIVER_FLOOR_Z)),
        Vector((1.210, -5.110, DRIVER_FLOOR_Z)), Vector((1.032, -5.110, DRIVER_FLOOR_Z)),
        Vector((1.032, -5.820, 0.854)),          Vector((1.210, -5.820, 0.854)),
        Vector((1.210, -5.110, 0.840)),          Vector((1.032, -5.110, 0.840)),
    ]
    add_beveled_box(bm, uv_layer, kick_l, 0.004, 1, M_SOFT, uv_scale=3.0)

    # Clean light-gray upper wall panel sealing X=+1.212 from Z=0.835 up to driver window sill Z=1.195!
    wall_c8 = [
        Vector((1.198, -5.125, 0.835)), Vector((1.212, -5.125, 0.835)),
        Vector((1.212, -4.000, 0.835)), Vector((1.198, -4.000, 0.835)),
        Vector((1.198, -5.125, 1.195)), Vector((1.212, -5.125, 1.195)),
        Vector((1.212, -4.000, 1.195)), Vector((1.198, -4.000, 1.195)),
    ]
    add_beveled_box(bm, uv_layer, wall_c8, 0.003, 1, M_WALL, uv_scale=2.2)

    # === 4. HIGH UNDER-WHEEL KNEE BOLSTER (Z >= +0.766 m!) & DEEP RECESSED PEDAL FIREWALL (Y <= -5.755 m!) ===
    kb_xs = [1.035, 0.985, 0.910, 0.860, 0.825, 0.760, 0.695, 0.660, 0.580, 0.480, 0.398]
    kb_rings = []
    for x in kb_xs:
        dist_col = abs(x - 0.760)
        notch = 1.0 - smoothstep(0.068, 0.145, dist_col)
        y_top = -5.312 - 0.072 * notch
        y_bot = -5.345 - 0.072 * notch
        z_bot = 0.768 + 0.012 * notch  # strictly ABOVE Z = +0.760 m footwell ceiling!
        prof = [
            (y_bot - 0.18, z_bot),
            (y_top - 0.18, 0.875),
            (y_top,        0.875),
            (y_top + 0.006, 0.858),
            (y_bot + 0.004, z_bot + 0.012),
            (y_bot - 0.010, z_bot),
        ]
        kb_rings.append([Vector((x, py, pz)) for (py, pz) in prof])
    add_loft(bm, uv_layer, kb_rings, mat_idx=M_SOFT, cap_start=True, cap_end=True)

    # Deep recessed angled dark pedal firewall strictly forward of Y = -5.750 m across the entire footwell!
    fw_c8 = [
        Vector((1.035, -5.835, DRIVER_FLOOR_Z)), Vector((0.258, -5.835, DRIVER_FLOOR_Z)),
        Vector((0.258, -5.780, DRIVER_FLOOR_Z)), Vector((1.035, -5.780, DRIVER_FLOOR_Z)),
        Vector((1.035, -5.835, 0.820)),          Vector((0.258, -5.835, 0.820)),
        Vector((0.258, -5.752, 0.820)),          Vector((1.035, -5.752, 0.820)),
    ]
    add_beveled_box(bm, uv_layer, fw_c8, 0.005, 2, M_SOFT, uv_scale=3.0)

    # Upper footwell ceiling shelf bridging knee bolster back to firewall (strictly Z >= +0.766 m!)
    ceil_c8 = [
        Vector((1.035, -5.780, 0.766)), Vector((0.395, -5.780, 0.766)),
        Vector((0.395, -5.360, 0.766)), Vector((1.035, -5.360, 0.766)),
        Vector((1.035, -5.780, 0.815)), Vector((0.395, -5.780, 0.815)),
        Vector((0.395, -5.360, 0.815)), Vector((1.035, -5.360, 0.815)),
    ]
    add_beveled_box(bm, uv_layer, ceil_c8, 0.004, 1, M_SOFT, uv_scale=3.0)

    return max_z_left_console


# ---------------------------------------------------------------------------
# STEP 2D — Passenger-Side Front Dash Bulkhead (X = +0.115 .. -1.212 m)
# ---------------------------------------------------------------------------
def build_passenger_bulkhead(bm: bmesh.types.BMesh, uv_layer) -> None:
    xs = [
        0.116, 0.040, -0.080,
        -0.246, -0.250, -0.254,
        -0.420, -0.600,
        -0.776, -0.780, -0.784,
        -0.960, -1.120, -1.212,
    ]
    seam_xs = {-0.250, -0.780}

    up_rings = []
    for x in xs:
        t_in = smoothstep(-0.260, 0.116, x)
        y_top = -5.735 + 0.340 * (t_in ** 1.45)
        y_bot = -5.775 + 0.310 * (t_in ** 1.45)
        y_back = -5.845
        prof = [
            (y_back, 0.955), (y_back, 1.090), (y_top, 1.086),
            (y_top + 0.006, 1.045), (y_bot + 0.004, 0.968), (y_bot - 0.006, 0.955),
        ]
        up_rings.append([Vector((x, py, pz)) for (py, pz) in prof])
    add_loft(bm, uv_layer, up_rings, mat_idx=M_SOFT, cap_start=True, cap_end=True, uv_scale=3.2)

    lo_rings = []
    for x in xs:
        t_in = smoothstep(-0.240, 0.116, x)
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
# Half-Door Flush Trim (Shift ONLY front vertical edge of M3_Driver_Partition to Y = -5.060 m!)
# ---------------------------------------------------------------------------
def trim_half_door_flush() -> bool:
    part = bpy.data.objects.get("M3_Driver_Partition")
    if part is None:
        return False
    mw_inv = part.matrix_world.inverted()
    moved = 0
    for v in part.data.vertices:
        pw = part.matrix_world @ v.co
        if pw.y < -5.100:
            # Keep top rail cap 5mm proud of door body (-5.065 vs -5.060)
            new_y = -5.065 if pw.z >= 1.154 else -5.060
            pw.y = new_y
            v.co = mw_inv @ pw
            moved += 1
    if moved > 0:
        part.data.update()
        print(f"Trimmed {moved} front-edge verts of M3_Driver_Partition cab half-door flush to Y=-5.060 m")
        # Re-export M3_Interior.fbx so M3 stays synced!
        m3_col = bpy.data.collections.get("M3_Interior_Cabin")
        bpy.ops.object.select_all(action="DESELECT")
        for o in m3_col.objects:
            o.select_set(True)
        bpy.context.view_layer.objects.active = m3_col.objects[0]
        bpy.ops.export_scene.fbx(
            filepath=EXPORT_M3,
            use_selection=True,
            axis_forward="-Y",
            axis_up="Z",
            bake_space_transform=False,
            path_mode="COPY",
            embed_textures=True,
            use_mesh_modifiers=True,
            mesh_smooth_type="FACE",
        )
        print(f"Re-exported M3 FBX: {EXPORT_M3} ({os.path.getsize(EXPORT_M3):,} bytes)")
    return moved > 0


def build_dashboard_shell() -> tuple[bpy.types.Object, dict[str, float]]:
    col = bpy.data.collections.get("M4_Driver_Cockpit")
    assert col is not None, "M4_Driver_Cockpit missing!"

    trim_half_door_flush()

    mats = create_dash_materials()
    ext = ExteriorBoundary()
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    metrics = build_3panel_fascia(bm, uv_layer)
    build_upper_cowl(bm, uv_layer, ext)
    max_z_left_console = build_footwell_pedestals_and_left_console(bm, uv_layer)
    metrics["Left_Console_MaxZ_m"] = max_z_left_console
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
    print(f"Built M4_Dashboard_Body: {tris} tris, non_manifold={nm}")
    print(f"  Asymmetry: Right Wing={metrics['Right_Wing_Width_mm']:.1f}mm ({metrics['Right_Wing_Yaw_deg']:.1f} deg) vs Left Wing={metrics['Left_Wing_Width_mm']:.1f}mm ({metrics['Left_Wing_Yaw_deg']:.1f} deg)")
    print(f"  Left Frame Clearance: Left_Rim_MinZ={metrics['Left_Rim_MinZ_m']:.4f}m (>=0.870) vs Left_Console_MaxZ={metrics['Left_Console_MaxZ_m']:.4f}m (<=0.858)")
    assert nm == 0, f"M4_Dashboard_Body has {nm} non-manifold edges!"
    assert tris <= 9200, f"M4_Dashboard_Body exceeds 9200 tris: {tris}"
    assert metrics["Left_Rim_MinZ_m"] >= 0.870, f"Left rim too low: {metrics['Left_Rim_MinZ_m']}"
    assert metrics["Left_Console_MaxZ_m"] <= 0.858, f"Left console too high: {metrics['Left_Console_MaxZ_m']}"
    return dash, metrics


if __name__ == "__main__":
    build_dashboard_shell()
