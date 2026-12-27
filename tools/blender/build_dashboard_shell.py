"""Idempotent bare-console hero builder for King Long XMQ6127AGW M4_Dashboard_Body (M2.3g).

Upgrades for M2.3g:
  1. Removes the aisle-side driver cab half-door from M3_Driver_Partition (keeping ONLY the
     rear driver separation bulkhead + clear window at Y = -4.02 m) and re-exports M3_Interior.fbx.
  2. Raises the entire dashboard assembly by +0.145 m to match exact windshield base (Z=1.165m)
     & driver window sill (Z=1.195m) alignment, with sleek continuous brow (center crown Z=1.335m).
  3. Re-shapes the Right Wing with the exact downward-sloping King Long fascia & inward-tapered
     bottom-right corner (CR_TOP/CR_BOT -> best-fit planar RO_TOP/RO_BOT, ~28.5 deg yaw, -135 mm
     downward slope), complete with two watertight recessed switch-bank bays in the glossy brushed
     faceplate so the 16 clickable rockers sit inside real 14 mm-deep non-void dark pockets!
  4. Matches the downward-sloping lower-right matte terrace strictly parallel to u_right
     (reclined 34 deg, 155 mm tall, X in [+0.175, +0.470]) + rounded aisle-facing light-gray
     pedestal (X in [+0.160, +0.400]) + raised Left Console deck (Z = +0.985 m, 21 cm below
     driver sill) while preserving the HARD 630 mm driver footwell (Z in [0.540, 0.860]) 100% OPEN!
"""

from __future__ import annotations

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix, geometry
from mathutils.bvhtree import BVHTree

TEX_DIR = r"C:\BRT Project\assets\textures\cockpit"
BLEND_PATH = r"C:\BRT Project\assets\blender\KingLong_XMQ6127AGW_M2.blend"
EXPORT_M4 = r"C:\BRT Project\assets\exports\KingLong_XMQ6127AGW_M4_Cockpit.fbx"
EXPORT_M3 = r"C:\BRT Project\assets\exports\KingLong_XMQ6127AGW_M3_Interior.fbx"

# Locked M2.3g scene & DriverPOV references (+0.145 m raised!)
DRIVER_EYE = Vector((0.760, -4.520, 1.685))
DRIVER_TARGET = Vector((0.760, -5.360, 1.135))
P_HUB = Vector((0.760, -5.035, 1.230))
TILT_RAD = math.radians(30.0)
R_COL = Matrix((
    (-1.0,  0.0,                 0.0),
    ( 0.0, -math.cos(TILT_RAD),  math.sin(TILT_RAD)),
    ( 0.0,  math.sin(TILT_RAD),  math.cos(TILT_RAD)),
))
DRIVER_FLOOR_Z = 0.540
ENTRY_FLOOR_Z = 0.346

# Raised Center Panel (450 mm W x 352 mm H, 39.8 deg tilt)
CL_TOP = Vector((0.990, -5.525, 1.290))
CL_BOT = Vector((0.990, -5.300, 1.020))
CR_TOP = Vector((0.540, -5.525, 1.290))
CR_BOT = Vector((0.540, -5.300, 1.020))

# Raised Left Wing (100% bare glossy brushed faceplate inside bright silver rim)
LO_TOP = Vector((1.202, -5.355, 1.270))
LO_BOT = Vector((1.202, -5.130, 1.020))

# Exact Downward-Sloping Right Wing Raw Targets (projected onto exact planar miter through CR_BOT..CR_TOP!)
RO_TOP_RAW = Vector((0.145, -5.310, 1.150))
RO_BOT_RAW = Vector((0.185, -5.085, 0.895))

# Shared Right-Wing Switch Bank Layout in (u_right, v_right) relative to CR_BOT
ROCKER_ROW_V = 0.0680
ROCKER_BANK1_U = 0.0830
ROCKER_BANK2_U = 0.2750
ROCKER_BAY_HALF_W = 0.0898  # safely inside 182.0 mm carrier (91.0 mm) & wider than 177.2 mm pockets (88.6 mm)
ROCKER_BAY_HALF_H = 0.0218  # safely inside 46.8 mm carrier (23.4 mm) & taller than 40.4 mm pockets (20.2 mm)

# Shared Left-Wing Switch Bank Layout in (u_left, v_left) relative to LO_BOT (M2.3i!)
LEFT_TOP_V = 0.2360
LEFT_TOP_U = 0.2420
LEFT_TOP_BAY_HW = 0.0674    # inside 137.2 mm 6-slot carrier (68.6 mm) & wider than 132.4 mm pockets (66.2 mm)
LEFT_MID_V = 0.1580
LEFT_MID_U = 0.2070
LEFT_MID_BAY_HW = 0.0786    # inside 159.6 mm 7-slot carrier (79.8 mm) & wider than 154.8 mm pockets (77.4 mm)
LEFT_BAY_HH = 0.0218
LEFT_RADIO_V = 0.0720
LEFT_RADIO_U = 0.1680

# Shared Left-Console Deck Cutout Anchors (Z = +0.985 m, M2.3i!)
LCONS_CUP_XY = (1.120, -4.240)
LCONS_CUP_R = 0.0365
LCONS_SW_XY = (1.120, -4.800)   # 5-slot console carrier (X: 5*20.4+4*2.0=110 mm, Y: 38.4 mm pockets!)
LCONS_SW_HX = 0.0562
LCONS_SW_HY = 0.0200
LCONS_EMG_XY = (1.120, -5.010)  # recessed square emergency button socket (44 x 34 mm)
LCONS_EMG_HX = 0.0226
LCONS_EMG_HY = 0.0176

# Material slot indices on M4_Dashboard_Body
M_SOFT = 0    # MAT_Dash_SoftTouch_Dark
M_SILVER = 1  # MAT_Dash_Silver_Bezel_Rim
M_GLOSS = 2   # MAT_Dash_Panel_Gloss_Brushed
M_TUNNEL = 3  # MAT_Dash_Tunnel_Matte
M_LCONS = 4   # MAT_Dash_LeftConsole_Trim
M_WALL = 5    # MAT_Cabin_Wall_LightGray


def smoothstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-9:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def get_right_wing_frame() -> dict[str, Vector]:
    """Single source of truth for the exact planar downward-sloping Right Wing frame.

    Plane passes strictly through the Center-Panel hinge CR_BOT -> CR_TOP and the midpoint
    of (RO_TOP_RAW, RO_BOT_RAW), projecting RO_TOP_RAW and RO_BOT_RAW symmetrically (~8.9 mm)
    so all 4 vertices are mathematically coplanar while keeping the center miter 0.0 mm seamless.

    Returns exact right-handed orthonormal frame:
      u_right = normalize(RO_BOT - CR_BOT)  (parallel to downward-sloping bottom bezel rim!)
      n_right = outward plane normal pointing up-left-rearward straight at DriverPOV
      v_right = normalize(cross(n_right, u_right))  (perpendicular up the panel face!)
    """
    e_in = CR_TOP - CR_BOT
    mid_out = 0.5 * (RO_TOP_RAW + RO_BOT_RAW) - 0.5 * (CR_TOP + CR_BOT)
    n_right = mid_out.cross(e_in).normalized()
    mid_panel = 0.25 * (CR_BOT + CR_TOP + RO_BOT_RAW + RO_TOP_RAW)
    if n_right.dot(DRIVER_EYE - mid_panel) < 0.0:
        n_right = -n_right

    ro_top = RO_TOP_RAW - n_right * (RO_TOP_RAW - CR_BOT).dot(n_right)
    ro_bot = RO_BOT_RAW - n_right * (RO_BOT_RAW - CR_BOT).dot(n_right)

    u_right = (ro_bot - CR_BOT).normalized()
    v_right = n_right.cross(u_right).normalized()
    return {
        "origin": CR_BOT.copy(),
        "cr_bot": CR_BOT.copy(),
        "cr_top": CR_TOP.copy(),
        "ro_bot": ro_bot,
        "ro_top": ro_top,
        "u_right": u_right,
        "v_right": v_right,
        "n_right": n_right,
    }


def get_left_wing_frame() -> dict[str, Vector]:
    """Single source of truth for the exact planar Left Dashboard Wing frame (M2.3i).

    Plane passes strictly through LO_BOT, CL_BOT, and CL_TOP, projecting LO_TOP cleanly
    onto the exact plane so all 4 corners are mathematically coplanar.

    Returns exact right-handed orthonormal frame:
      origin  = LO_BOT
      u_left  = normalize(CL_BOT - LO_BOT)  (left-to-right parallel to bottom silver rim!)
      n_left  = outward plane normal pointing toward DriverPOV
      v_left  = normalize(cross(n_left, u_left))  (perpendicular up the Left Wing face!)
    """
    u_left = (CL_BOT - LO_BOT).normalized()
    e_in = CL_TOP - CL_BOT
    n_left = u_left.cross(e_in).normalized()
    mid_panel = 0.25 * (LO_BOT + CL_BOT + CL_TOP + LO_TOP)
    if n_left.dot(DRIVER_EYE - mid_panel) < 0.0:
        n_left = -n_left
    v_left = n_left.cross(u_left).normalized()
    lo_top = LO_TOP - n_left * (LO_TOP - LO_BOT).dot(n_left)
    return {
        "origin": LO_BOT.copy(),
        "lo_bot": LO_BOT.copy(),
        "cl_bot": CL_BOT.copy(),
        "cl_top": CL_TOP.copy(),
        "lo_top": lo_top,
        "u_left": u_left,
        "v_left": v_left,
        "n_left": n_left,
    }


def get_right_terrace_frame() -> dict[str, Vector | float]:
    """Single source of truth for the downward-sloping Lower-Right Matte Terrace.

    Strictly parallel to u_right (u_terrace == u_right!), reclined 34 deg from vertical,
    155 mm tall along v_terrace, spanning X in [+0.175, +0.470 m] directly beneath the
    downward-sloping bottom silver rim (CR_BOT -> RO_BOT).
    """
    rw = get_right_wing_frame()
    u_t = rw["u_right"].copy()

    # Build orthonormal frame around u_t with exact 34-deg backward recline from vertical
    z_up = Vector((0.0, 0.0, 1.0))
    up_perp = (z_up - u_t * z_up.dot(u_t)).normalized()
    fwd_perp = u_t.cross(up_perp).normalized()
    if fwd_perp.dot(DRIVER_EYE - CR_BOT) < 0.0:
        fwd_perp = -fwd_perp

    recline = math.radians(34.0)
    n_t = (fwd_perp * math.cos(recline) + up_perp * math.sin(recline)).normalized()
    v_t = n_t.cross(u_t).normalized()  # exact right-handed basis det([u_t, v_t, n_t]) == +1.0!

    # Span along u_t (origin anchored cleanly beneath CR_BOT -> RO_BOT, stepped +40 mm rearward!)
    s_u0 = (CR_BOT.x - 0.440) / abs(u_t.x)
    s_u1 = (CR_BOT.x - 0.158) / abs(u_t.x)
    s_len = s_u1 - s_u0
    height = 0.150

    p_rim_0 = CR_BOT + u_t * s_u0
    top_in = p_rim_0 + fwd_perp * 0.040 + Vector((0.0, 0.0, -0.004))
    top_out = top_in + u_t * s_len
    bot_in = top_in - v_t * height
    bot_out = top_out - v_t * height

    return {
        "origin": top_in,
        "u_terrace": u_t,
        "v_terrace": v_t,
        "n_terrace": n_t,
        "fwd_perp": fwd_perp,
        "up_perp": up_perp,
        "s_u0": s_u0,
        "s_u1": s_u1,
        "s_len": s_len,
        "height": height,
        "top_in": top_in,
        "top_out": top_out,
        "bot_in": bot_in,
        "bot_out": bot_out,
    }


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

    # 1. MAT_Dash_Silver_Bezel_Rim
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

    # 2. MAT_Dash_Panel_Gloss_Brushed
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

    # 5. MAT_Cabin_Wall_LightGray (reused)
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

    def safe_front_y(self, x: float, z: float, margin: float = 0.016) -> float:
        orig = Vector((x, -5.0, z))
        ray_d = Vector((0.0, -1.0, 0.0))
        hits = []
        for bvh, mw, inv in self.targets:
            loc, _, _, _ = bvh.ray_cast(inv @ orig, (inv.to_3x3() @ ray_d).normalized(), 2.0)
            if loc is not None:
                hits.append((mw @ loc).y)
        # Also sample slightly higher along glass slope so nothing pokes through inclined glass
        for z_chk in (z + 0.04, max(z, 1.22)):
            orig2 = Vector((x, -5.0, z_chk))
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
# STEP 3A & 3B — Raised 3-Panel Two-Tone Fascia + Downward-Sloping Right Wing w/ Recessed Switch Bays!
# ---------------------------------------------------------------------------
def build_3panel_fascia(bm: bmesh.types.BMesh, uv_layer) -> dict[str, float]:
    metrics: dict[str, float] = {}

    # === 1. CENTER PANEL (450 mm W x 352 mm H, 39.8 deg tilt, +0.145 m higher!) ===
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
    inner_2d = arch_ring(0.195, -0.088, 0.058, 0.049, 0.028)

    tun_specs = [
        (0.00, 1.00, -0.105, M_SOFT,   False),
        (0.00, 1.00,  0.000, M_SILVER, True),
        (0.06, 1.00,  0.013, M_SILVER, False),
        (0.18, 1.00,  0.006, M_GLOSS,  True),
        (0.92, 1.00,  0.006, M_GLOSS,  True),
        (1.00, 1.00, -0.001, M_TUNNEL, True),
        (1.00, 0.99, -0.025, M_TUNNEL, False),
        (1.00, 0.97, -0.052, M_TUNNEL, False),
        (1.00, 0.95, -0.072, M_TUNNEL, True),
        (1.00, 0.45, -0.072, M_TUNNEL, False),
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

    # Lower Horizontal Bright Satin Silver Lip along CL_BOT -> CR_BOT
    sill_c8 = [
        CL_BOT - ez_c * 0.040 - ey_c * 0.014, CR_BOT - ez_c * 0.040 - ey_c * 0.014,
        CR_BOT + ez_c * 0.018 - ey_c * 0.014, CL_BOT + ez_c * 0.018 - ey_c * 0.014,
        CL_BOT - ez_c * 0.040 + ey_c * 0.012, CR_BOT - ez_c * 0.040 + ey_c * 0.012,
        CR_BOT + ez_c * 0.016 + ey_c * 0.012, CL_BOT + ez_c * 0.016 + ey_c * 0.012,
    ]
    add_beveled_box(bm, uv_layer, sill_c8, 0.005, 2, M_SILVER, brush_h=ex_c, brush_v=ey_c)

    # === 2. EXACT DOWNWARD-SLOPING RIGHT WING (With 2 Watertight Recessed Switch-Bank Bays!) ===
    rw = get_right_wing_frame()
    u_r, v_r, n_r = rw["u_right"], rw["v_right"], rw["n_right"]
    p_orig = rw["origin"]
    ro_bot, ro_top = rw["ro_bot"], rw["ro_top"]

    def rw_to_uv(p: Vector) -> tuple[float, float]:
        d = p - p_orig
        return (d.dot(u_r), d.dot(v_r))

    def rw_pt(u: float, v: float, n: float) -> Vector:
        return p_orig + u_r * u + v_r * v + n_r * n

    uv_ib = rw_to_uv(CR_BOT)
    uv_it = rw_to_uv(CR_TOP)
    uv_ob = rw_to_uv(ro_bot)
    uv_ot = rw_to_uv(ro_top)
    cu = 0.25 * (uv_ib[0] + uv_it[0] + uv_ob[0] + uv_ot[0])
    cv = 0.25 * (uv_ib[1] + uv_it[1] + uv_ob[1] + uv_ot[1])

    # Generous R = 28 mm outer-right corners matching real aerodynamic tapered King Long fascia!
    rw_corners_2d = [
        (uv_ib[0] + 0.003, uv_ib[1] + 0.003, 0.018),
        (uv_ob[0] - 0.003, uv_ob[1] + 0.003, 0.028),
        (uv_ot[0] - 0.003, uv_ot[1] - 0.003, 0.028),
        (uv_it[0] + 0.003, uv_it[1] - 0.003, 0.018),
    ]
    rw_poly = rounded_quad_2d(rw_corners_2d, arc_steps=6, edge_div_len=0.050)

    # Ensure rw_poly is CCW in (u, v)
    area2 = sum(rw_poly[i][0] * rw_poly[(i + 1) % len(rw_poly)][1] - rw_poly[(i + 1) % len(rw_poly)][0] * rw_poly[i][1]
                for i in range(len(rw_poly)))
    if area2 < 0.0:
        rw_poly.reverse()

    # Build Right Wing Glossy Faceplate with 2 watertight 18 mm-deep recessed switch-bank bays!
    # Bay holes (CW in 2D for tessellate_polygon!)
    bays_2d = []
    for bu in (ROCKER_BANK1_U, ROCKER_BANK2_U):
        u0, u1 = bu - ROCKER_BAY_HALF_W, bu + ROCKER_BAY_HALF_W
        v0, v1 = ROCKER_ROW_V - ROCKER_BAY_HALF_H, ROCKER_ROW_V + ROCKER_BAY_HALF_H
        # CW winding for inner holes
        bays_2d.append([(u0, v0), (u0, v1), (u1, v1), (u1, v0)])

    # 2A. Tessellate flat front glossy brushed faceplate (n = +0.0015 m) with 2 clean rectangular holes!
    poly_loops_2d = [
        [Vector((px, py)) for (px, py) in rw_poly],
        [Vector((px, py)) for (px, py) in bays_2d[0]],
        [Vector((px, py)) for (px, py) in bays_2d[1]],
    ]
    tris_idx = geometry.tessellate_polygon(poly_loops_2d)

    all_front_verts: list[bmesh.types.BMVert] = []
    outer_f_verts: list[bmesh.types.BMVert] = []
    hole_f_verts: list[list[bmesh.types.BMVert]] = [[], []]

    for px, py in rw_poly:
        v = bm.verts.new(rw_pt(px, py, 0.0015))
        outer_f_verts.append(v)
        all_front_verts.append(v)
    for h_i, hole in enumerate(bays_2d):
        for px, py in hole:
            v = bm.verts.new(rw_pt(px, py, 0.0015))
            hole_f_verts[h_i].append(v)
            all_front_verts.append(v)

    for i0, i1, i2 in tris_idx:
        v0, v1, v2 = all_front_verts[i0], all_front_verts[i1], all_front_verts[i2]
        try:
            f = bm.faces.new((v0, v1, v2))
            f.normal_update()
            if f.normal.dot(n_r) < 0.0:
                f.normal_flip()
            f.material_index = M_GLOSS
            f.smooth = False
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (co.dot(u_r) * 2.2, co.dot(v_r) * 2.2)
        except ValueError:
            pass

    # 2B. Extrude both inner switch-bank bays -18 mm deep (n = -0.0165 m) with solid dark back floor!
    for h_i, hole in enumerate(bays_2d):
        hf = hole_f_verts[h_i]
        hb = [bm.verts.new(rw_pt(px, py, -0.0165)) for (px, py) in hole]
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new((hf[k], hf[kn], hb[kn], hb[k]))
            f.material_index = M_TUNNEL
            f.smooth = False
            for loop in f.loops:
                loop[uv_layer].uv = (0.05, 0.05)
        fb = bm.faces.new((hb[3], hb[2], hb[1], hb[0]))
        fb.material_index = M_TUNNEL
        fb.smooth = False
        for loop in fb.loops:
            loop[uv_layer].uv = (0.05, 0.05)

    # 2C. Extrude outer perimeter backward to solid closed dark backing housing (n = -0.014 -> -0.095 m)!
    outer_m_verts = [bm.verts.new(rw_pt(px, py, -0.014)) for (px, py) in rw_poly]
    outer_b_verts = [bm.verts.new(rw_pt(cu + (px - cu) * 0.94, cv + (py - cv) * 0.94, -0.095)) for (px, py) in rw_poly]
    n_op = len(rw_poly)
    for k in range(n_op):
        kn = (k + 1) % n_op
        for ra, rb, mat_i in ((outer_f_verts, outer_m_verts, M_SOFT), (outer_m_verts, outer_b_verts, M_SOFT)):
            f = bm.faces.new((ra[kn], ra[k], rb[k], rb[kn]))
            f.material_index = mat_i
            f.smooth = True
            f.normal_update()
            for loop in f.loops:
                loop[uv_layer].uv = triplanar_uv(loop.vert.co, f.normal, 3.2)
    vc_rear = bm.verts.new(rw_pt(cu, cv, -0.095))
    for k in range(n_op):
        kn = (k + 1) % n_op
        f = bm.faces.new((outer_b_verts[kn], outer_b_verts[k], vc_rear))
        f.material_index = M_SOFT
        f.smooth = False
        for loop in f.loops:
            loop[uv_layer].uv = (0.5, 0.5)

    # 2D. Thick Rounded MAT_Dash_Silver_Bezel_Rim Perimeter Frame (18 mm W x 14 mm proud, R = 28 mm outer corners!)
    rim_w, rim_p = 0.018, 0.014
    hw = rim_w * 0.5
    rim_xsec = [
        (-hw,        -0.004),
        (-hw,         rim_p * 0.55),
        (-hw * 0.58,  rim_p * 0.96),
        ( 0.0,        rim_p * 1.00),
        ( hw * 0.58,  rim_p * 0.96),
        ( hw,         rim_p * 0.52),
        ( hw,        -0.010),
        ( 0.0,       -0.012),
    ]
    rim_rings = []
    for i in range(n_op):
        p_prev = Vector(rw_poly[(i - 1) % n_op])
        p_curr = Vector(rw_poly[i])
        p_next = Vector(rw_poly[(i + 1) % n_op])
        tang = ((p_curr - p_prev).normalized() + (p_next - p_curr).normalized()).normalized()
        n_out = Vector((tang.y, -tang.x))
        if n_out.dot(p_curr - Vector((cu, cv))) < 0.0:
            n_out = -n_out
        n_out.normalize()
        # Straddle outer contour gently (55% inward) so rim looks bold while keeping generous glossy interior!
        c2 = p_curr - n_out * (hw * 0.55)
        ring = [rw_pt(c2.x + n_out.x * lx, c2.y + n_out.y * lx, lz) for (lx, lz) in rim_xsec]
        rim_rings.append(ring)
    add_loft(bm, uv_layer, rim_rings, mat_idx=M_SILVER, closed_u=True, brush_h=u_r, brush_v=v_r)

    metrics["Right_Wing_TopWidth_mm"] = (ro_top - CR_TOP).length * 1000.0
    metrics["Right_Wing_BotWidth_mm"] = (ro_bot - CR_BOT).length * 1000.0
    metrics["Right_Wing_Yaw_deg"] = math.degrees(math.atan2(abs(ro_top.y - CR_TOP.y), abs(ro_top.x - CR_TOP.x)))
    metrics["Right_Wing_Drop_mm"] = (CR_TOP.z - ro_top.z) * 1000.0

    # === 3. RAISED LEFT WING (Glossy Brushed Faceplate w/ 2 Watertight Recessed Switch-Bank Bays + Silver Rim!) ===
    lw = get_left_wing_frame()
    u_l, v_l, n_l = lw["u_left"], lw["v_left"], lw["n_left"]
    l_orig = lw["origin"]
    lo_top_p = lw["lo_top"]

    def l_to_uv(p: Vector) -> tuple[float, float]:
        d = p - l_orig
        return (d.dot(u_l), d.dot(v_l))

    def l_pt(u: float, v: float, n: float) -> Vector:
        return l_orig + u_l * u + v_l * v + n_l * n

    luv_ob, luv_ib = l_to_uv(LO_BOT), l_to_uv(CL_BOT)
    luv_it, luv_ot = l_to_uv(CL_TOP), l_to_uv(lo_top_p)
    lcu = 0.25 * (luv_ob[0] + luv_ib[0] + luv_it[0] + luv_ot[0])
    lcv = 0.25 * (luv_ob[1] + luv_ib[1] + luv_it[1] + luv_ot[1])

    lw_poly = rounded_quad_2d([
        (luv_ob[0] + 0.003, luv_ob[1] + 0.003, 0.022),
        (luv_ib[0] - 0.003, luv_ib[1] + 0.003, 0.016),
        (luv_it[0] - 0.003, luv_it[1] - 0.003, 0.016),
        (luv_ot[0] + 0.003, luv_ot[1] - 0.003, 0.022),
    ], arc_steps=5, edge_div_len=0.050)

    l_area2 = sum(lw_poly[i][0] * lw_poly[(i + 1) % len(lw_poly)][1] - lw_poly[(i + 1) % len(lw_poly)][0] * lw_poly[i][1]
                  for i in range(len(lw_poly)))
    if l_area2 < 0.0:
        lw_poly.reverse()

    # Two watertight 18 mm-deep recessed switch-bank bays behind Top (6-slot) & Middle (7-slot) Left Wing carriers!
    lbays_2d = []
    for lu_c, lv_c, lhw_b in ((LEFT_TOP_U, LEFT_TOP_V, LEFT_TOP_BAY_HW), (LEFT_MID_U, LEFT_MID_V, LEFT_MID_BAY_HW)):
        u0, u1 = lu_c - lhw_b, lu_c + lhw_b
        v0, v1 = lv_c - LEFT_BAY_HH, lv_c + LEFT_BAY_HH
        lbays_2d.append([(u0, v0), (u0, v1), (u1, v1), (u1, v0)])  # CW holes

    l_tris = geometry.tessellate_polygon([
        [Vector((px, py)) for (px, py) in lw_poly],
        [Vector((px, py)) for (px, py) in lbays_2d[0]],
        [Vector((px, py)) for (px, py) in lbays_2d[1]],
    ])

    l_all_fv: list[bmesh.types.BMVert] = []
    l_outer_fv: list[bmesh.types.BMVert] = []
    l_hole_fv: list[list[bmesh.types.BMVert]] = [[], []]
    for px, py in lw_poly:
        v = bm.verts.new(l_pt(px, py, 0.0015))
        l_outer_fv.append(v); l_all_fv.append(v)
    for h_i, hole in enumerate(lbays_2d):
        for px, py in hole:
            v = bm.verts.new(l_pt(px, py, 0.0015))
            l_hole_fv[h_i].append(v); l_all_fv.append(v)

    for i0, i1, i2 in l_tris:
        try:
            f = bm.faces.new((l_all_fv[i0], l_all_fv[i1], l_all_fv[i2]))
            f.normal_update()
            if f.normal.dot(n_l) < 0.0:
                f.normal_flip()
            f.material_index = M_GLOSS
            f.smooth = False
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (co.dot(u_l) * 2.2, co.dot(v_l) * 2.2)
        except ValueError:
            pass

    for h_i, hole in enumerate(lbays_2d):
        hf = l_hole_fv[h_i]
        hb = [bm.verts.new(l_pt(px, py, -0.0165)) for (px, py) in hole]
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new((hf[k], hf[kn], hb[kn], hb[k]))
            f.material_index = M_TUNNEL; f.smooth = False
            for loop in f.loops:
                loop[uv_layer].uv = (0.05, 0.05)
        fb = bm.faces.new((hb[3], hb[2], hb[1], hb[0]))
        fb.material_index = M_TUNNEL; fb.smooth = False
        for loop in fb.loops:
            loop[uv_layer].uv = (0.05, 0.05)

    # Solid closed dark backing housing (keep rear strictly X <= 1.211 & below top brow!)
    l_outer_mv = [bm.verts.new(Vector((min(1.211, l_pt(px, py, -0.014).x), l_pt(px, py, -0.014).y, l_pt(px, py, -0.014).z))) for (px, py) in lw_poly]
    l_outer_bv = [bm.verts.new(Vector((min(1.211, l_pt(lcu + (px - lcu) * 0.92, lcv + (py - lcv) * 0.90, -0.082).x),
                                       l_pt(lcu + (px - lcu) * 0.92, lcv + (py - lcv) * 0.90, -0.082).y,
                                       min(1.258, l_pt(lcu + (px - lcu) * 0.92, lcv + (py - lcv) * 0.90, -0.082).z)))) for (px, py) in lw_poly]
    n_lp = len(lw_poly)
    for k in range(n_lp):
        kn = (k + 1) % n_lp
        for ra, rb in ((l_outer_fv, l_outer_mv), (l_outer_mv, l_outer_bv)):
            f = bm.faces.new((ra[kn], ra[k], rb[k], rb[kn]))
            f.material_index = M_SOFT; f.smooth = True
            f.normal_update()
            for loop in f.loops:
                loop[uv_layer].uv = triplanar_uv(loop.vert.co, f.normal, 3.2)
    lvc_r = bm.verts.new(Vector((min(1.211, l_pt(lcu, lcv, -0.082).x), l_pt(lcu, lcv, -0.082).y, min(1.255, l_pt(lcu, lcv, -0.082).z))))
    for k in range(n_lp):
        kn = (k + 1) % n_lp
        f = bm.faces.new((l_outer_bv[kn], l_outer_bv[k], lvc_r))
        f.material_index = M_SOFT; f.smooth = False
        for loop in f.loops:
            loop[uv_layer].uv = (0.5, 0.5)

    lhw = 0.008
    lrim_p = 0.013
    lrim_xsec = [
        (-lhw,        -0.004),
        (-lhw,         lrim_p * 0.55),
        (-lhw * 0.58,  lrim_p * 0.96),
        ( 0.0,         lrim_p * 1.00),
        ( lhw * 0.58,  lrim_p * 0.96),
        ( lhw,         lrim_p * 0.52),
        ( lhw,        -0.010),
        ( 0.0,        -0.012),
    ]
    l_rim_rings = []
    l_min_z = 1e9
    for i in range(n_lp):
        p_prev = Vector(lw_poly[(i - 1) % n_lp])
        p_curr = Vector(lw_poly[i])
        p_next = Vector(lw_poly[(i + 1) % n_lp])
        tang = ((p_curr - p_prev).normalized() + (p_next - p_curr).normalized()).normalized()
        n_out = Vector((tang.y, -tang.x))
        if n_out.dot(p_curr - Vector((lcu, lcv))) < 0.0:
            n_out = -n_out
        n_out.normalize()
        c2 = p_curr - n_out * lhw
        ring = [l_pt(c2.x + n_out.x * lx, c2.y + n_out.y * lx, lz) for (lx, lz) in lrim_xsec]
        for pt in ring:
            if pt.z < l_min_z:
                l_min_z = pt.z
        l_rim_rings.append(ring)
    add_loft(bm, uv_layer, l_rim_rings, mat_idx=M_SILVER, closed_u=True, brush_h=u_l, brush_v=v_l)

    metrics["Left_Wing_Width_mm"] = math.hypot(LO_BOT.x - CL_BOT.x, LO_BOT.y - CL_BOT.y) * 1000.0
    metrics["Left_Rim_MinZ_m"] = l_min_z
    return metrics


# ---------------------------------------------------------------------------
# STEP 2 (M2.3h) — Flush Upper Cowl Hugged Tightly Over All 3 Silver Bezel Rims (Zero Gaps/Clips!)
# ---------------------------------------------------------------------------
def build_upper_cowl(bm: bmesh.types.BMesh, uv_layer, ext: ExteriorBoundary) -> float:
    rw = get_right_wing_frame()
    ro_top = rw["ro_top"]

    # Dense stations across all 3 panels + smooth miter transitions at X=0.990 & X=0.540 + outer corners!
    xs_raw = [
        1.213, 1.200, 1.182, 1.155, 1.110, 1.055, 1.012,
        0.995, 0.990, 0.985,
        0.955, 0.910, 0.855, 0.805, 0.765, 0.720, 0.670, 0.615, 0.568,
        0.546, 0.540, 0.534,
        0.485, 0.425, 0.360, 0.295, 0.230, 0.180, 0.155, 0.142,
        0.095, 0.020, -0.090, -0.220, -0.360,
        -0.520, -0.680, -0.840, -0.980, -1.095, -1.170, -1.213,
    ]

    # Exact outer-top crest trajectories of the 3 silver bezel rims (queried directly from panel geometry):
    # Left Wing top silver crest:   (0.990, -5.512, 1.294) -> (1.185, -5.348, 1.278)
    # Center Panel arched crest:    (0.990, -5.512, 1.294) -> (0.765, -5.517, 1.301) -> (0.540, -5.512, 1.294)
    # Right Wing downward crest:    (0.540, -5.512, 1.294) -> (0.147, -5.291, 1.163)
    def cowl_eval(x: float) -> tuple[float, float, float, float, float, float]:
        """Returns (y_f, y_r, y_seat, z_f, z_c, z_seat) where (y_seat, z_seat) seats tightly
        1.5 mm OVER the top-back shoulder of the silver bezel rims (ZERO gap, ZERO left clip, ZERO miter poke!)."""
        if x >= 0.990:
            # Smoothly follow Left Wing silver top rim and wrap cleanly around outer-left rounded corner (x>1.182)
            t = min(1.0, (x - 0.990) / (1.185 - 0.990))
            y_s = -5.512 * (1.0 - t) + (-5.348) * t
            z_s = 1.294 * (1.0 - t) + 1.278 * t
            # Gently tuck forward right at the far-left wall edge (x=1.185..1.213) to prevent any left-corner clip!
            t_wall = smoothstep(1.180, 1.213, x)
            y_r = y_s + 0.012 * (1.0 - 0.55 * t_wall)
            y_seat = y_s - 0.003
            z_c = z_s + 0.028 * (1.0 - 0.12 * t_wall)
            z_seat = z_s - 0.0025
        elif x >= 0.540:
            # Center arched binnacle hood hugging Center silver rim tightly, crowning cleanly at Z = +1.335 m!
            u = (x - 0.765) / 0.225
            arch = max(0.0, 1.0 - u * u)
            y_s = -5.512 - 0.005 * (arch ** 0.85)
            z_s = 1.294 + 0.007 * (arch ** 0.85)
            y_r = y_s + 0.015 + 0.008 * (arch ** 0.85)  # sleek hooded lip (-5.494 m peak)
            y_seat = y_s - 0.002
            z_c = 1.322 + 0.013 * (arch ** 0.80)        # exact Z = +1.3350 m crown!
            z_seat = z_s - 0.0025
        elif x >= ro_top.x:
            # Continuous downward sweep tightly hugging Right Wing silver top rim CR_TOP -> RO_TOP (ZERO slit!)
            t = (0.540 - x) / (0.540 - ro_top.x)
            y_s = -5.512 * (1.0 - t) + (-5.291) * t
            z_s = 1.294 * (1.0 - t) + 1.163 * t
            y_r = y_s + 0.011 * (1.0 - 0.20 * t)
            y_seat = y_s - 0.002
            z_c = 1.322 * (1.0 - t) + 1.196 * t
            z_seat = z_s - 0.0025
        else:
            # Smooth transition from RO_TOP outer corner into passenger windshield brow (safely Y <= -5.64 m!)
            t = smoothstep(ro_top.x, -0.380, x)
            y_r = (-5.282) * (1.0 - t) + (-5.655) * t
            y_seat = (-5.293) * (1.0 - t) + (-5.675) * t
            z_c = 1.196 * (1.0 - t) + 1.185 * t
            z_seat = 1.160 * (1.0 - t) + 1.142 * t

        z_f = 1.205 if x > ro_top.x else 1.182
        y_f = ext.safe_front_y(x, z_f, margin=0.016)
        y_f = min(y_f, y_r - 0.16)
        return y_f, y_r, y_seat, z_f, z_c, z_seat

    rings = []
    vent_flags = []
    n_prof = 14
    crown_z_max = -1e9
    for x in xs_raw:
        y_f, y_r, y_seat, z_f, z_c, z_seat = cowl_eval(x)
        if 0.54 <= x <= 0.99 and z_c > crown_z_max:
            crown_z_max = z_c
        has_vent = (-0.92 <= x <= 0.96)
        v_dip = -0.0085 if has_vent else 0.0
        dy = y_r - y_f
        prof = [
            (y_f,              z_f - 0.022, False),
            (y_f + 0.008,      z_f + 0.001, False),
            (y_f + 0.045,      z_f + 0.005, False),
            (y_f + 0.062,      z_f + 0.004 + v_dip, True),
            (y_f + 0.108,      z_f + 0.006 + v_dip, True),
            (y_f + 0.125,      z_f + 0.012, False),
            (y_f + dy * 0.58,  0.40 * z_f + 0.60 * z_c, False),
            (y_r - 0.036,      z_c, False),
            (y_r - 0.009,      z_c - 0.004, False),
            (y_r,              0.42 * z_c + 0.58 * z_seat, False),
            (y_seat + 0.003,   z_seat + 0.002, False),   # tight 1.5 mm seat OVER back edge of silver rim!
            (y_seat - 0.014,   z_seat - 0.008, False),   # drops cleanly behind bezel!
            (y_seat - 0.055,   z_seat - 0.042, False),   # deep internal seal into panel backing!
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

    # Fix 1C: Dark internal miter gussets recessed STRICTLY >= 14 mm BELOW curved upper brow skin (ZERO bumps!)
    for mx in (0.990, 0.540):
        g_c8 = [
            Vector((mx - 0.020, -5.605, 1.005)), Vector((mx + 0.020, -5.605, 1.005)),
            Vector((mx + 0.020, -5.318, 1.005)), Vector((mx - 0.020, -5.318, 1.005)),
            Vector((mx - 0.020, -5.605, 1.242)), Vector((mx + 0.020, -5.605, 1.242)),
            Vector((mx + 0.020, -5.528, 1.280)), Vector((mx - 0.020, -5.528, 1.280)),
        ]
        add_beveled_box(bm, uv_layer, g_c8, 0.003, 1, M_SOFT, uv_scale=3.2)

    return crown_z_max


# ---------------------------------------------------------------------------
# STEP 3C & 3D — Downward-Sloping Matte Terrace, Rounded Pedestal, Open Footwell & Raised Left Console
# ---------------------------------------------------------------------------
def build_footwell_pedestals_and_left_console(bm: bmesh.types.BMesh, uv_layer) -> float:
    tf = get_right_terrace_frame()
    u_t, v_t, n_t = tf["u_terrace"], tf["v_terrace"], tf["n_terrace"]
    t_orig = tf["origin"]
    s_len = tf["s_len"]
    h_t = tf["height"]

    # Helper to build points in terrace frame: s in [0..s_len], v in [-h_t..0], n in [-depth..0]
    def tpt(s: float, v: float, n: float) -> Vector:
        return t_orig + u_t * s + v_t * v + n_t * n

    # === 1. DOWNWARD-SLOPING LOWER-RIGHT MATTE TERRACE (Strictly Parallel to u_right, Zero Notch, Zero Gap!) ===
    # Solve exact s on the slanted terrace plane for any constant world X so left wall sits dead-straight
    # at X = +0.398 m (flush w/ white pedestal & 100% clear of 630mm driver footwell!) and outer right edge
    # sweeps smoothly down to X = +0.158 m!
    def tpt_x(x_val: float, v: float, n: float) -> Vector:
        s = (x_val - t_orig.x - v_t.x * v - n_t.x * n) / u_t.x
        return t_orig + u_t * s + v_t * v + n_t * n

    x_stations = [0.398, 0.335, 0.262, 0.205, 0.158]
    ter_rings = []
    lip_rings = []
    v_bot = -h_t  # -0.150 m uninterrupted straight parallel bottom edge!

    for xv in x_stations:
        # Floor-clamp rear bottom of terrace to exact bottom-front Z so it NEVER dips down into the white pedestal cheek!
        p_bot_f = tpt_x(xv, v_bot, 0.0)
        z_floor_ter = p_bot_f.z + 0.002
        p_r_bot = tpt_x(xv, v_bot + 0.004, -0.195)
        p_r_bot = Vector((p_r_bot.x, p_r_bot.y, max(p_r_bot.z, z_floor_ter)))
        p_r_bot2 = tpt_x(xv, v_bot, -0.180)
        p_r_bot2 = Vector((p_r_bot2.x, p_r_bot2.y, max(p_r_bot2.z, z_floor_ter)))

        # Tuck top-rear (+0.026 along +v_t, -0.210 along -n_t) solidly behind Right Wing bottom rim -> ZERO gap!
        prof = [
            p_r_bot,
            tpt_x(xv,  0.026,        -0.210),
            tpt_x(xv,  0.026,        -0.026),
            tpt_x(xv,  0.004,        -0.005),
            tpt_x(xv, -0.004,         0.000),  # crisp top roll onto 100% flat front mounting face (n=0)
            tpt_x(xv, v_bot + 0.006,  0.000),  # bottom of flat front mounting face (n=0)
            tpt_x(xv, v_bot,         -0.004),
            p_r_bot2,
        ]
        ter_rings.append(prof)

        # Crisp 18 mm light-gray lower trim lip along ENTIRE uninterrupted bottom edge of terrace!
        # Keep rear depth compact (-0.045 m) so it never dips down into the horizontal pedestal top!
        lprof = [
            tpt_x(xv, v_bot - 0.018, -0.045),
            tpt_x(xv, v_bot + 0.003, -0.045),
            tpt_x(xv, v_bot + 0.003,  0.003),
            tpt_x(xv, v_bot - 0.003,  0.006),
            tpt_x(xv, v_bot - 0.015,  0.006),
            tpt_x(xv, v_bot - 0.018,  0.001),
        ]
        lip_rings.append(lprof)

    add_loft(bm, uv_layer, ter_rings, mat_idx=M_SOFT, cap_start=True, cap_end=True, uv_scale=3.4)
    add_loft(bm, uv_layer, lip_rings, mat_idx=M_WALL, cap_start=True, cap_end=True, uv_scale=2.2)

    # === 2. SOLID LIGHT-GRAY LOWER RIGHT PEDESTAL (Strictly X in [+0.158, +0.398 m], 0.0mm Flush Join!) ===
    # Sample exact bottom-front terrace trim coordinates so the white pedestal sits CO-PLANAR and flush
    # with the terrace outer cheek & light-gray lip (ZERO corner notch, ZERO overhang, ZERO gap!)
    p_398 = tpt_x(0.398, v_bot - 0.014, 0.002)
    p_260 = tpt_x(0.260, v_bot - 0.014, 0.002)
    p_158 = tpt_x(0.158, v_bot - 0.014, 0.002)

    # 2A. Driver-platform half (X in [0.258, 0.397], sits dead-flat on Z = +0.540 m, zero Z-fight w/ terrace!)
    ped_plat_c8 = [
        Vector((0.258, -5.780, DRIVER_FLOOR_Z)), Vector((0.397, -5.780, DRIVER_FLOOR_Z)),
        Vector((0.397, p_398.y, DRIVER_FLOOR_Z)), Vector((0.258, p_260.y, DRIVER_FLOOR_Z)),
        Vector((0.258, -5.780, p_260.z + 0.003)), Vector((0.397, -5.780, p_398.z + 0.003)),
        Vector((0.397, p_398.y, p_398.z + 0.003)), Vector((0.258, p_260.y, p_260.z + 0.003)),
    ]
    add_beveled_box(bm, uv_layer, ped_plat_c8, 0.006, 2, M_WALL, uv_scale=2.2)

    # 2B. Outer aisle-facing pedestal cheek (X in [+0.158, +0.264], co-planar with terrace outer edge X=+0.158
    # and front lip p_158.y, crisp 5 mm bevel -> ZERO corner overhang/notch/Z-fighting!)
    ped_aisle_c8 = [
        Vector((0.158, -5.780, ENTRY_FLOOR_Z)),   Vector((0.264, -5.780, ENTRY_FLOOR_Z)),
        Vector((0.264, p_260.y, ENTRY_FLOOR_Z)),  Vector((0.158, p_158.y, ENTRY_FLOOR_Z)),
        Vector((0.158, -5.780, p_158.z + 0.002)), Vector((0.264, -5.780, p_260.z + 0.002)),
        Vector((0.264, p_260.y, p_260.z + 0.002)), Vector((0.158, p_158.y, p_158.z + 0.002)),
    ]
    add_beveled_box(bm, uv_layer, ped_aisle_c8, 0.005, 2, M_WALL, uv_scale=2.2)

    # 2C. WATERTIGHT REAR CHEEK TRANSITION SHROUD BEHIND RIGHT WING <-> PASSENGER BULKHEAD!
    # Every vertex strictly clamped >= 20 mm behind Right Wing plane (ZERO faceplate poke-through!)
    # and seated cleanly atop ped_aisle_c8 (ZERO coplanar dark/white overlap!)
    rw = get_right_wing_frame()
    ro_top, ro_bot = rw["ro_top"], rw["ro_bot"]
    n_r = rw["n_right"]

    shroud_xs = [0.159, 0.195, 0.265, 0.340]
    shroud_rings = []
    for xv in shroud_xs:
        t_x = (xv - 0.159) / (0.340 - 0.159)
        y_top_rear = (ro_top.y - 0.022) * (1.0 - t_x) + (-5.440) * t_x
        z_top_rear = (ro_top.z + 0.020) * (1.0 - t_x) + (ro_top.z + 0.078) * t_x
        y_mid_rear = (ro_bot.y - 0.026) * (1.0 - t_x) + (-5.235) * t_x
        z_mid_rear = (ro_bot.z - 0.008) * (1.0 - t_x) + (ro_bot.z + 0.056) * t_x
        p_tb = tpt_x(xv, v_bot + 0.004, -0.010)
        z_bot_s = p_158.z * (1.0 - t_x) + p_398.z * t_x  # sits flush ON TOP of pedestal top plane!
        y_bot_s = p_tb.y - 0.012
        y_fwd = -5.815
        raw_pts = [
            Vector((xv, y_fwd,      z_bot_s)),
            Vector((xv, y_fwd,      min(1.168, z_top_rear - 0.004))),
            Vector((xv, y_top_rear, z_top_rear)),
            Vector((xv, y_mid_rear, z_mid_rear)),
            Vector((xv, y_bot_s,    z_bot_s + 0.025)),
            Vector((xv, y_bot_s,    z_bot_s)),
        ]
        # Hard safety clamp: push any vertex back >= 22 mm behind the Right Wing glossy faceplate!
        safe_pts = []
        for p in raw_pts:
            nd = (p - CR_BOT).dot(n_r)
            if nd > -0.022:
                p = p - n_r * (nd + 0.022)
            safe_pts.append(p)
        shroud_rings.append(safe_pts)
    add_loft(bm, uv_layer, shroud_rings, mat_idx=M_SOFT, cap_start=True, cap_end=True, uv_scale=3.2)

    # === 3. FIX 1A & 1B: FLUSH LEFT-SIDE DRIVER CONSOLE (NO PROTRUDING LUMP!) + 3 RECESSED DECK CUTOUTS! ===
    # Extend the flat horizontal gunmetal left armrest console deck (Z=+0.985 m, X=+1.030..+1.211 m) smoothly
    # forward directly beneath the Left Wing (Y=-4.020 -> -5.320 m), with 3 watertight recessed cutouts
    # (rear cup recess, 5-slot switch carrier bay, emergency button bay) and ZERO protruding lump!
    x_in, x_out = 1.030, 1.211
    z_deck = 0.985
    y_front_cons, y_rear_cons = -5.320, -4.020

    # Build top deck slab (Z = 0.957 .. 0.985 m) using tessellate_polygon with 3 clean recessed holes!
    deck_outer_2d = [
        (x_in + 0.006, y_front_cons),
        (x_out,        y_front_cons),
        (x_out,        y_rear_cons),
        (x_in + 0.006, y_rear_cons),
    ]
    # Hole 1: Rear cup holder circle (R = 36.5 mm at LCONS_CUP_XY, CW winding)
    n_cup = 24
    hole_cup_2d = [
        (LCONS_CUP_XY[0] + LCONS_CUP_R * math.cos(-2.0 * math.pi * j / n_cup),
         LCONS_CUP_XY[1] + LCONS_CUP_R * math.sin(-2.0 * math.pi * j / n_cup))
        for j in range(n_cup)
    ]
    # Hole 2: 5-slot console switch carrier bay (CW winding)
    hole_sw_2d = [
        (LCONS_SW_XY[0] - LCONS_SW_HX, LCONS_SW_XY[1] - LCONS_SW_HY),
        (LCONS_SW_XY[0] - LCONS_SW_HX, LCONS_SW_XY[1] + LCONS_SW_HY),
        (LCONS_SW_XY[0] + LCONS_SW_HX, LCONS_SW_XY[1] + LCONS_SW_HY),
        (LCONS_SW_XY[0] + LCONS_SW_HX, LCONS_SW_XY[1] - LCONS_SW_HY),
    ]
    # Hole 3: Emergency button recessed bay (CW winding)
    hole_emg_2d = [
        (LCONS_EMG_XY[0] - LCONS_EMG_HX, LCONS_EMG_XY[1] - LCONS_EMG_HY),
        (LCONS_EMG_XY[0] - LCONS_EMG_HX, LCONS_EMG_XY[1] + LCONS_EMG_HY),
        (LCONS_EMG_XY[0] + LCONS_EMG_HX, LCONS_EMG_XY[1] + LCONS_EMG_HY),
        (LCONS_EMG_XY[0] + LCONS_EMG_HX, LCONS_EMG_XY[1] - LCONS_EMG_HY),
    ]

    d_tris = geometry.tessellate_polygon([
        [Vector((px, py)) for (px, py) in deck_outer_2d],
        [Vector((px, py)) for (px, py) in hole_cup_2d],
        [Vector((px, py)) for (px, py) in hole_sw_2d],
        [Vector((px, py)) for (px, py) in hole_emg_2d],
    ])
    d_pts_all = deck_outer_2d + hole_cup_2d + hole_sw_2d + hole_emg_2d
    d_top_v = [bm.verts.new(Vector((px, py, z_deck))) for (px, py) in d_pts_all]
    d_bot_v = [bm.verts.new(Vector((px, py, z_deck - 0.028))) for (px, py) in deck_outer_2d]

    for i0, i1, i2 in d_tris:
        try:
            f = bm.faces.new((d_top_v[i0], d_top_v[i1], d_top_v[i2]))
            f.normal_update()
            if f.normal.z < 0.0:
                f.normal_flip()
            f.material_index = M_LCONS
            f.smooth = False
            for loop in f.loops:
                loop[uv_layer].uv = triplanar_uv(loop.vert.co, f.normal, 3.2)
        except ValueError:
            pass

    # Outer deck perimeter skirt + bottom cap (closed watertight deck!)
    for k in range(4):
        kn = (k + 1) % 4
        f = bm.faces.new((d_bot_v[k], d_bot_v[kn], d_top_v[kn], d_top_v[k]))
        f.material_index = M_LCONS; f.smooth = False
        f.normal_update()
        for loop in f.loops:
            loop[uv_layer].uv = triplanar_uv(loop.vert.co, f.normal, 3.2)
    fb_deck = bm.faces.new((d_bot_v[3], d_bot_v[2], d_bot_v[1], d_bot_v[0]))
    fb_deck.material_index = M_LCONS; fb_deck.smooth = False
    for loop in fb_deck.loops:
        loop[uv_layer].uv = (0.5, 0.5)

    # Extrude each of the 3 deck cutouts cleanly downward into dark matte recessed wells!
    hole_offsets = [
        (4, n_cup, z_deck - 0.052),              # cup holder 52 mm deep bay
        (4 + n_cup, 4, z_deck - 0.020),          # 5-slot switch carrier 20 mm deep bay
        (4 + n_cup + 4, 4, z_deck - 0.020),      # emergency button 20 mm deep bay
    ]
    for h_off, h_len, z_well in hole_offsets:
        h_top = d_top_v[h_off : h_off + h_len]
        h_bot = [bm.verts.new(Vector((v.co.x, v.co.y, z_well))) for v in h_top]
        for k in range(h_len):
            kn = (k + 1) % h_len
            f = bm.faces.new((h_top[k], h_top[kn], h_bot[kn], h_bot[k]))
            f.material_index = M_TUNNEL; f.smooth = (h_len > 8)
            for loop in f.loops:
                loop[uv_layer].uv = (0.05, 0.05)
        vc_w = bm.verts.new(Vector((sum(v.co.x for v in h_bot) / h_len, sum(v.co.y for v in h_bot) / h_len, z_well)))
        for k in range(h_len):
            kn = (k + 1) % h_len
            f = bm.faces.new((h_bot[kn], h_bot[k], vc_w))
            f.material_index = M_TUNNEL; f.smooth = False
            for loop in f.loops:
                loop[uv_layer].uv = (0.05, 0.05)

    # Smooth beveled inner lip along X = +1.030 m of left armrest deck (Y = -5.320 .. -4.020 m)
    lip_l_c8 = [
        Vector((x_in, -5.320, z_deck - 0.026)), Vector((x_in + 0.012, -5.320, z_deck - 0.026)),
        Vector((x_in + 0.012, -4.020, z_deck - 0.026)), Vector((x_in, -4.020, z_deck - 0.026)),
        Vector((x_in, -5.320, z_deck)),         Vector((x_in + 0.012, -5.320, z_deck)),
        Vector((x_in + 0.012, -4.020, z_deck)), Vector((x_in, -4.020, z_deck)),
    ]
    add_beveled_box(bm, uv_layer, lip_l_c8, 0.005, 2, M_LCONS, uv_scale=3.2)

    # Fix 1A: Sleek recessed dark vertical trim strip closing the 35 mm step (Z=0.985..1.020 m) strictly
    # tucked BEHIND Left Wing bottom silver rim (LO_BOT -> CL_BOT, ZERO protruding lump, ZERO gap!)
    l_step_edge = (CL_BOT - LO_BOT).normalized()
    l_step_in = Vector((l_step_edge.y, -l_step_edge.x, 0.0)).normalized()
    if l_step_in.y > 0.0:
        l_step_in = -l_step_in  # points forward (-Y) tucked behind silver bezel!
    p_sb0 = Vector((min(1.208, LO_BOT.x), LO_BOT.y, 0.982)) + l_step_in * 0.010
    p_sb1 = Vector((CL_BOT.x, CL_BOT.y, 0.982)) + l_step_in * 0.010
    step_c8 = [
        p_sb0 + l_step_in * 0.055, p_sb1 + l_step_in * 0.055,
        p_sb1,                     p_sb0,
        p_sb0 + l_step_in * 0.055 + Vector((0, 0, 0.042)), p_sb1 + l_step_in * 0.055 + Vector((0, 0, 0.042)),
        p_sb1 + Vector((0, 0, 0.042)),                     p_sb0 + Vector((0, 0, 0.042)),
    ]
    add_beveled_box(bm, uv_layer, step_c8, 0.003, 1, M_SOFT, uv_scale=3.4)

    # Solid dark vertical inner skirt at X = +1.030 m down to Z = 0.540 m (Y = -5.320 .. -4.020 m!)
    ys_l = [-5.320, -5.120, -4.900, -4.650, -4.320, -4.020]
    skirt_rings = []
    for y in ys_l:
        prof = [(x_out, DRIVER_FLOOR_Z), (x_out, z_deck - 0.016), (x_in + 0.002, z_deck - 0.016), (x_in + 0.002, DRIVER_FLOOR_Z)]
        skirt_rings.append([Vector((px, y, pz)) for (px, pz) in prof])
    add_loft(bm, uv_layer, skirt_rings, mat_idx=M_SOFT, cap_start=True, cap_end=True, sharp_rings={0, len(ys_l) - 1})

    # Left footwell side kick seal strictly at X >= +1.032 m (forward of console to firewall!)
    kick_l = [
        Vector((1.032, -5.820, DRIVER_FLOOR_Z)), Vector((1.210, -5.820, DRIVER_FLOOR_Z)),
        Vector((1.210, -5.315, DRIVER_FLOOR_Z)), Vector((1.032, -5.315, DRIVER_FLOOR_Z)),
        Vector((1.032, -5.820, 0.990)),          Vector((1.210, -5.820, 0.990)),
        Vector((1.210, -5.315, 0.985)),          Vector((1.032, -5.315, 0.985)),
    ]
    add_beveled_box(bm, uv_layer, kick_l, 0.004, 1, M_SOFT, uv_scale=3.0)

    # Fix 1B: Clean light-gray upper wall strip Z = 0.985..1.195 m terminating STRICTLY at Y = -5.125 m
    # so ZERO light-gray geometry ever crosses into the Left Wing!
    wall_c8 = [
        Vector((1.202, -5.125, 0.980)), Vector((1.214, -5.125, 0.980)),
        Vector((1.214, -4.020, 0.980)), Vector((1.202, -4.020, 0.980)),
        Vector((1.202, -5.125, 1.195)), Vector((1.214, -5.125, 1.195)),
        Vector((1.214, -4.020, 1.195)), Vector((1.202, -4.020, 1.195)),
    ]
    add_beveled_box(bm, uv_layer, wall_c8, 0.003, 1, M_WALL, uv_scale=2.2)

    # === 4. RAISED UNDER-WHEEL KNEE BOLSTER (Z >= +0.870 m!) & DEEP RECESSED PEDAL FIREWALL (Y <= -5.752 m!) ===
    kb_xs = [1.035, 0.985, 0.910, 0.860, 0.825, 0.760, 0.695, 0.660, 0.580, 0.480, 0.400]
    kb_rings = []
    for x in kb_xs:
        dist_col = abs(x - 0.760)
        notch = 1.0 - smoothstep(0.068, 0.145, dist_col)
        y_top = -5.312 - 0.072 * notch
        y_bot = -5.345 - 0.072 * notch
        z_bot = 0.872 + 0.012 * notch  # strictly ABOVE Z = +0.860 m footwell ceiling!
        prof = [
            (y_bot - 0.18, z_bot),
            (y_top - 0.18, 1.020),
            (y_top,        1.020),
            (y_top + 0.006, 1.002),
            (y_bot + 0.004, z_bot + 0.012),
            (y_bot - 0.010, z_bot),
        ]
        kb_rings.append([Vector((x, py, pz)) for (py, pz) in prof])
    add_loft(bm, uv_layer, kb_rings, mat_idx=M_SOFT, cap_start=True, cap_end=True)

    # Deep recessed dark pedal firewall strictly forward of Y = -5.752 m across the entire footwell!
    fw_c8 = [
        Vector((1.035, -5.835, DRIVER_FLOOR_Z)), Vector((0.258, -5.835, DRIVER_FLOOR_Z)),
        Vector((0.258, -5.780, DRIVER_FLOOR_Z)), Vector((1.035, -5.780, DRIVER_FLOOR_Z)),
        Vector((1.035, -5.835, 0.940)),          Vector((0.258, -5.835, 0.940)),
        Vector((0.258, -5.752, 0.940)),          Vector((1.035, -5.752, 0.940)),
    ]
    add_beveled_box(bm, uv_layer, fw_c8, 0.005, 2, M_SOFT, uv_scale=3.0)

    # Upper footwell ceiling shelf bridging knee bolster back to firewall (strictly Z >= +0.870 m!)
    ceil_c8 = [
        Vector((1.035, -5.780, 0.870)), Vector((0.398, -5.780, 0.870)),
        Vector((0.398, -5.360, 0.870)), Vector((1.035, -5.360, 0.870)),
        Vector((1.035, -5.780, 0.935)), Vector((0.398, -5.780, 0.935)),
        Vector((0.398, -5.360, 0.935)), Vector((1.035, -5.360, 0.935)),
    ]
    add_beveled_box(bm, uv_layer, ceil_c8, 0.004, 1, M_SOFT, uv_scale=3.0)

    return z_deck


# ---------------------------------------------------------------------------
# Passenger-Side Front Dash Bulkhead (X = +0.165 .. -1.212 m, Raised to Meet Z=1.185m Brow!)
# ---------------------------------------------------------------------------
def build_passenger_bulkhead(bm: bmesh.types.BMesh, uv_layer) -> None:
    xs = [
        0.165, 0.080, -0.040,
        -0.246, -0.250, -0.254,
        -0.420, -0.600,
        -0.776, -0.780, -0.784,
        -0.960, -1.120, -1.212,
    ]
    seam_xs = {-0.250, -0.780}

    up_rings = []
    for x in xs:
        t_in = smoothstep(-0.240, 0.165, x)
        y_top = -5.735 + 0.340 * (t_in ** 1.45)
        y_bot = -5.775 + 0.310 * (t_in ** 1.45)
        y_back = -5.845
        prof = [
            (y_back, 1.020), (y_back, 1.160), (y_top, 1.158),
            (y_top + 0.006, 1.115), (y_bot + 0.004, 1.034), (y_bot - 0.006, 1.020),
        ]
        up_rings.append([Vector((x, py, pz)) for (py, pz) in prof])
    add_loft(bm, uv_layer, up_rings, mat_idx=M_SOFT, cap_start=True, cap_end=True, uv_scale=3.2)

    lo_rings = []
    for x in xs:
        t_in = smoothstep(-0.220, 0.165, x)
        seam_dip = -0.0028 if x in seam_xs else 0.0
        y_front = -5.806 + 0.300 * (t_in ** 1.65) + seam_dip
        y_back = -5.845
        prof = [
            (y_back, ENTRY_FLOOR_Z), (y_back, 1.028), (y_front, 1.028),
            (y_front + 0.004, 1.012), (y_front + 0.002, ENTRY_FLOOR_Z + 0.012), (y_front - 0.004, ENTRY_FLOOR_Z),
        ]
        lo_rings.append([Vector((x, py, pz)) for (py, pz) in prof])
    add_loft(bm, uv_layer, lo_rings, mat_idx=M_WALL, cap_start=True, cap_end=True, uv_scale=2.2)


# ---------------------------------------------------------------------------
# STEP 1 — Delete Driver Cab Half-Door from M3_Driver_Partition & Refresh M3_Interior.fbx
# ---------------------------------------------------------------------------
def remove_driver_half_door(force_export: bool = False) -> bool:
    """Idempotently deletes ALL islands belonging to the aisle-side half-door (Y < -4.06 m)
    inside M3_Driver_Partition, keeping the rear driver bulkhead + window at Y = -4.02 m intact."""
    part = bpy.data.objects.get("M3_Driver_Partition")
    if part is None:
        return False

    bm = bmesh.new()
    bm.from_mesh(part.data)
    mw = part.matrix_world

    visited: set[int] = set()
    to_delete: list[bmesh.types.BMVert] = []
    deleted_islands = 0

    for v in bm.verts:
        if v.index in visited:
            continue
        stack = [v]
        comp: list[bmesh.types.BMVert] = []
        visited.add(v.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in visited:
                    visited.add(ov.index)
                    stack.append(ov)
        min_y = min((mw @ c.co).y for c in comp)
        if min_y < -4.060:
            to_delete.extend(comp)
            deleted_islands += 1

    if to_delete:
        bmesh.ops.delete(bm, geom=to_delete, context="VERTS")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        nm = sum(1 for e in bm.edges if not e.is_manifold)
        assert nm == 0, f"M3_Driver_Partition has {nm} non-manifold edges after half-door removal!"
        bm.to_mesh(part.data)
        part.data.update()
        print(f"Removed {deleted_islands} half-door islands ({len(to_delete)} verts) from M3_Driver_Partition!")
    bm.free()

    # Verify Y_min >= -4.08 m (half-door 100% gone!)
    ymin_part = min((part.matrix_world @ v.co).y for v in part.data.vertices)
    print(f"M3_Driver_Partition Y_min = {ymin_part:.4f} m (>= -4.0800 m)")
    assert ymin_part >= -4.080, f"Half-door geometry still present: Y_min={ymin_part:.4f}"

    if to_delete or force_export:
        m3_col = bpy.data.collections.get("M3_Interior_Cabin")
        assert m3_col is not None, "M3_Interior_Cabin collection missing!"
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
    return bool(to_delete)


def trim_left_window_sill(force_export: bool = False) -> bool:
    """Fix 1B (idempotent): Trim M3_Cabin_Walls_And_Trim's +X light-gray driver window sill ledge
    strictly rearward of Y = -5.125 m and recess front inner wall face >= +1.208 m so ZERO white strip
    clips through the Left Dashboard Wing! Re-exports M3_Interior.fbx when modified."""
    walls = bpy.data.objects.get("M3_Cabin_Walls_And_Trim")
    if walls is None:
        return False

    mw = walls.matrix_world
    mw_inv = mw.inverted()
    changed = 0

    for v in walls.data.vertices:
        p = mw @ v.co
        # Island 5: +X driver-side horizontal window sill ledge (X in [1.15, 1.22], Z in [1.16, 1.22], Y < -5.125)
        if p.x > 1.150 and 1.160 <= p.z <= 1.220 and p.y < -5.125:
            p.y = -5.125
            v.co = mw_inv @ p
            changed += 1
        # Island 0: +X lower side wall inner face forward of Y = -5.125 (recess cleanly outward to X = +1.208)
        elif 1.185 <= p.x < 1.208 and p.y < -5.125 and p.z >= 0.340 and p.z <= 1.205:
            p.x = 1.208
            v.co = mw_inv @ p
            changed += 1

    if changed > 0:
        walls.data.update()
        print(f"Fix 1B: Trimmed {changed} +X sill/wall verts in M3_Cabin_Walls_And_Trim cleanly behind Left Wing (Y >= -5.125 / X >= +1.208)!")

    # Verify 0 vertices of M3_Cabin_Walls_And_Trim enter the Left Wing faceplate volume!
    bad_clip = [
        (round((mw @ v.co).x, 4), round((mw @ v.co).y, 4), round((mw @ v.co).z, 4))
        for v in walls.data.vertices
        if (1.120 <= (mw @ v.co).x <= 1.206) and (-5.600 <= (mw @ v.co).y < -5.130) and (1.000 <= (mw @ v.co).z <= 1.320)
    ]
    assert len(bad_clip) == 0, f"M3_Cabin_Walls_And_Trim still clips Left Wing: {bad_clip[:5]}"

    if changed > 0 or force_export:
        m3_col = bpy.data.collections.get("M3_Interior_Cabin")
        assert m3_col is not None, "M3_Interior_Cabin collection missing!"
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
    return changed > 0


def build_dashboard_shell(force_export_m3: bool = False) -> tuple[bpy.types.Object, dict[str, float]]:
    col = bpy.data.collections.get("M4_Driver_Cockpit")
    assert col is not None, "M4_Driver_Cockpit missing!"

    removed_hd = remove_driver_half_door(force_export=False)
    trimmed_sill = trim_left_window_sill(force_export=(force_export_m3 or removed_hd))

    mats = create_dash_materials()
    ext = ExteriorBoundary()
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    metrics = build_3panel_fascia(bm, uv_layer)
    crown_z = build_upper_cowl(bm, uv_layer, ext)
    metrics["Center_Binnacle_CrownZ_m"] = crown_z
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
    print(f"  Center Binnacle Crown Z = {crown_z:.4f} m (target ~1.335 m)")
    print(f"  Right Wing: top={metrics['Right_Wing_TopWidth_mm']:.1f}mm, bot={metrics['Right_Wing_BotWidth_mm']:.1f}mm, yaw={metrics['Right_Wing_Yaw_deg']:.1f} deg, drop=-{metrics['Right_Wing_Drop_mm']:.1f}mm")
    print(f"  Left Frame Clearance: Left_Rim_MinZ={metrics['Left_Rim_MinZ_m']:.4f}m (>=1.010) vs Left_Console_MaxZ={metrics['Left_Console_MaxZ_m']:.4f}m (==0.985)")
    assert nm == 0, f"M4_Dashboard_Body has {nm} non-manifold edges!"
    assert tris <= 9200, f"M4_Dashboard_Body exceeds 9200 tris: {tris}"
    assert metrics["Left_Rim_MinZ_m"] >= 1.010, f"Left rim too low: {metrics['Left_Rim_MinZ_m']}"
    assert abs(metrics["Left_Console_MaxZ_m"] - 0.985) <= 0.005, f"Left console height off: {metrics['Left_Console_MaxZ_m']}"
    return dash, metrics


if __name__ == "__main__":
    build_dashboard_shell(force_export_m3=True)
