"""Idempotent hero builder for M4_Steering_Wheel (King Long XMQ6127AGW OEM Steering Wheel).

Strictly rebuilds ONLY M4_Steering_Wheel inside collection M4_Driver_Cockpit,
creates/updates the 5 dedicated PBR wheel materials (with isotropic 3-band UVs,
white inner-rim X-stitching, 4-zone radial wrap seams, flared 5/7 & 3/9 spoke-to-rim
concave fillets, and sculpted leather-to-plastic spoke transitions), verifies 1:1
dimensions & <= 9,500 tri budget, audits 0 URL strings, packs textures, saves
KingLong_XMQ6127AGW_M2.blend, and exports KingLong_XMQ6127AGW_M4_Cockpit.fbx.
"""

from __future__ import annotations

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

TEX_DIR = r"C:\BRT Project\assets\textures\cockpit"
BLEND_PATH = r"C:\BRT Project\assets\blender\KingLong_XMQ6127AGW_M2.blend"
EXPORT_PATH = r"C:\BRT Project\assets\exports\KingLong_XMQ6127AGW_M4_Cockpit.fbx"

# Material slot indices on M4_Steering_Wheel
MAT_IDX_SMOOTH = 0
MAT_IDX_PERF = 1
MAT_IDX_BOSS = 2
MAT_IDX_PIANO = 3
MAT_IDX_CHROME = 4


# ---------------------------------------------------------------------------
# 1. Materials (5 Physically-Accurate Cold & Dark Automotive Materials)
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


def get_or_create_material(name: str) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    return mat


def set_bsdf_input(bsdf: bpy.types.Node, name: str, val) -> None:
    inp = bsdf.inputs.get(name)
    if inp is not None:
        inp.default_value = val


def build_textured_pbr_material(
    name: str,
    albedo_file: str,
    bump_file: str,
    bump_strength: float,
    bump_distance: float,
    roughness: float,
    coat_weight: float,
    coat_roughness: float,
    specular_ior: float,
    diffuse_rgba: tuple[float, float, float, float],
) -> bpy.types.Material:
    mat = get_or_create_material(name)
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (420, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (120, 0)
    set_bsdf_input(bsdf, "Roughness", roughness)
    set_bsdf_input(bsdf, "Coat Weight", coat_weight)
    set_bsdf_input(bsdf, "Coat Roughness", coat_roughness)
    set_bsdf_input(bsdf, "Specular IOR Level", specular_ior)
    set_bsdf_input(bsdf, "Metallic", 0.0)
    set_bsdf_input(bsdf, "Emission Strength", 0.0)
    set_bsdf_input(bsdf, "Emission Color", (0.0, 0.0, 0.0, 1.0))

    uv_node = nodes.new("ShaderNodeTexCoord")
    uv_node.location = (-680, 0)

    tex_col = nodes.new("ShaderNodeTexImage")
    tex_col.location = (-360, 180)
    tex_col.image = load_image_fresh(os.path.join(TEX_DIR, albedo_file), "sRGB")

    tex_bump = nodes.new("ShaderNodeTexImage")
    tex_bump.location = (-360, -140)
    tex_bump.image = load_image_fresh(os.path.join(TEX_DIR, bump_file), "Non-Color")

    bump = nodes.new("ShaderNodeBump")
    bump.location = (-80, -140)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = bump_distance

    links.new(uv_node.outputs["UV"], tex_col.inputs["Vector"])
    links.new(uv_node.outputs["UV"], tex_bump.inputs["Vector"])
    links.new(tex_col.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(tex_bump.outputs["Color"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    mat.diffuse_color = diffuse_rgba
    mat.roughness = roughness
    mat.metallic = 0.0
    return mat


def build_solid_pbr_material(
    name: str,
    base_rgba: tuple[float, float, float, float],
    metallic: float,
    roughness: float,
    coat_weight: float,
    coat_roughness: float,
    diffuse_rgba: tuple[float, float, float, float],
) -> bpy.types.Material:
    mat = get_or_create_material(name)
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (320, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (20, 0)
    set_bsdf_input(bsdf, "Base Color", base_rgba)
    set_bsdf_input(bsdf, "Metallic", metallic)
    set_bsdf_input(bsdf, "Roughness", roughness)
    set_bsdf_input(bsdf, "Coat Weight", coat_weight)
    set_bsdf_input(bsdf, "Coat Roughness", coat_roughness)
    set_bsdf_input(bsdf, "Emission Strength", 0.0)
    set_bsdf_input(bsdf, "Emission Color", (0.0, 0.0, 0.0, 1.0))
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    mat.diffuse_color = diffuse_rgba
    mat.metallic = metallic
    mat.roughness = roughness
    return mat


def create_wheel_materials() -> list[bpy.types.Material]:
    m_smooth = build_textured_pbr_material(
        name="MAT_Wheel_Leather_Smooth",
        albedo_file="wheel_leather_smooth_albedo.png",
        bump_file="wheel_leather_smooth_bump.png",
        bump_strength=0.28,
        bump_distance=0.0016,
        roughness=0.39,
        coat_weight=0.14,
        coat_roughness=0.34,
        specular_ior=0.52,
        diffuse_rgba=(0.040, 0.043, 0.048, 1.0),
    )
    m_perf = build_textured_pbr_material(
        name="MAT_Wheel_Leather_Perforated",
        albedo_file="wheel_leather_perf_albedo.png",
        bump_file="wheel_leather_perf_bump.png",
        bump_strength=0.52,
        bump_distance=0.0022,
        roughness=0.47,
        coat_weight=0.08,
        coat_roughness=0.38,
        specular_ior=0.48,
        diffuse_rgba=(0.048, 0.052, 0.058, 1.0),
    )
    m_boss = build_textured_pbr_material(
        name="MAT_Wheel_Boss_Poly",
        albedo_file="wheel_boss_grain_albedo.png",
        bump_file="wheel_boss_grain_bump.png",
        bump_strength=0.28,
        bump_distance=0.0013,
        roughness=0.58,
        coat_weight=0.0,
        coat_roughness=0.52,
        specular_ior=0.44,
        diffuse_rgba=(0.105, 0.114, 0.126, 1.0),
    )
    m_piano = build_solid_pbr_material(
        name="MAT_Wheel_Piano_Black",
        base_rgba=(0.015, 0.016, 0.019, 1.0),
        metallic=0.05,
        roughness=0.14,
        coat_weight=0.65,
        coat_roughness=0.08,
        diffuse_rgba=(0.022, 0.024, 0.028, 1.0),
    )
    m_chrome = build_solid_pbr_material(
        name="MAT_Wheel_Chrome_Trim",
        base_rgba=(0.92, 0.94, 0.96, 1.0),
        metallic=1.0,
        roughness=0.09,
        coat_weight=0.0,
        coat_roughness=0.1,
        diffuse_rgba=(0.88, 0.90, 0.93, 1.0),
    )
    return [m_smooth, m_perf, m_boss, m_piano, m_chrome]


# ---------------------------------------------------------------------------
# Math & Loft Helpers
# ---------------------------------------------------------------------------
def ang_dist_deg(a: float, b: float) -> float:
    d = (a - b + 180.0) % 360.0 - 180.0
    return abs(d)


def smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def catmull_rom_closed(pts: list[tuple[float, float]], samples_per_seg: int) -> list[tuple[float, float]]:
    n = len(pts)
    out: list[tuple[float, float]] = []
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n]
        for s in range(samples_per_seg):
            t = s / float(samples_per_seg)
            t2 = t * t
            t3 = t2 * t
            x = 0.5 * (
                (2.0 * p1[0])
                + (-p0[0] + p2[0]) * t
                + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3
            )
            y = 0.5 * (
                (2.0 * p1[1])
                + (-p0[1] + p2[1]) * t
                + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3
            )
            out.append((x, y))
    return out


def rounded_polyline(
    corners: list[tuple[float, float, float]],
    closed: bool = False,
    arc_steps: int = 5,
    seg_div_len: float = 0.018,
) -> list[tuple[float, float]]:
    """Build a smooth 2D polyline with exact circular corner fillets (x, y, radius)."""
    n = len(corners)
    pts: list[tuple[float, float]] = []

    def add_subdiv(p_a: tuple[float, float], p_b: tuple[float, float]) -> None:
        dx = p_b[0] - p_a[0]
        dy = p_b[1] - p_a[1]
        dist = math.hypot(dx, dy)
        if dist < 1e-6:
            return
        steps = max(1, int(round(dist / seg_div_len)))
        for k in range(1, steps + 1):
            t = k / float(steps)
            pts.append((p_a[0] + dx * t, p_a[1] + dy * t))

    arc_data: list[list[tuple[float, float]]] = []
    for i in range(n):
        x, y, r = corners[i]
        if (not closed and (i == 0 or i == n - 1)) or r <= 1e-5:
            arc_data.append([(x, y)])
            continue
        px, py, _ = corners[(i - 1) % n]
        nx, ny, _ = corners[(i + 1) % n]
        v1 = Vector((px - x, py - y))
        v2 = Vector((nx - x, ny - y))
        l1 = v1.length
        l2 = v2.length
        if l1 < 1e-6 or l2 < 1e-6:
            arc_data.append([(x, y)])
            continue
        u1 = v1 / l1
        u2 = v2 / l2
        dot = max(-0.9999, min(0.9999, u1.dot(u2)))
        angle = math.acos(dot)
        half_ang = angle * 0.5
        if math.sin(half_ang) < 1e-4 or math.cos(half_ang) < 1e-4:
            arc_data.append([(x, y)])
            continue
        tan_dist = min(r / math.tan(half_ang), l1 * 0.45, l2 * 0.45)
        eff_r = tan_dist * math.tan(half_ang)
        t1 = Vector((x, y)) + u1 * tan_dist
        t2 = Vector((x, y)) + u2 * tan_dist
        bis = (u1 + u2).normalized()
        center = Vector((x, y)) + bis * (eff_r / math.sin(half_ang))

        a1 = math.atan2(t1.y - center.y, t1.x - center.x)
        a2 = math.atan2(t2.y - center.y, t2.x - center.x)
        da = (a2 - a1 + math.pi) % (2.0 * math.pi) - math.pi
        arc_pts = []
        for s in range(arc_steps + 1):
            ang = a1 + da * (s / float(arc_steps))
            arc_pts.append((center.x + eff_r * math.cos(ang), center.y + eff_r * math.sin(ang)))
        arc_data.append(arc_pts)

    pts.append(arc_data[0][0])
    for p in arc_data[0][1:]:
        pts.append(p)
    for i in range(1, n):
        add_subdiv(pts[-1], arc_data[i][0])
        for p in arc_data[i][1:]:
            pts.append(p)
    if closed:
        add_subdiv(pts[-1], pts[0])
        pts.pop()
    return pts


def boss_clean_uv(v: Vector) -> tuple[float, float]:
    """Isotropic clean pebble-grain UV in the clean band (v in [0.52, 0.87])
    of wheel_boss_grain_albedo.png (clear of lower horn icon & upper seam groove)."""
    u = 0.50 + v.x * 3.8
    vv = 0.70 + (v.y * 1.9 + v.z * 1.9)

    def fold(val: float, lo: float, hi: float) -> float:
        span = hi - lo
        t = (val - lo) % (2.0 * span)
        if t > span:
            t = 2.0 * span - t
        return lo + t

    return (fold(u, 0.05, 0.95), fold(vv, 0.52, 0.87))


def airbag_planar_uv(x: float, y: float) -> tuple[float, float]:
    """Exact planar UV mapping for airbag pad: x in [-0.085, 0.085] -> u in [0,1],
    y in [-0.085, 0.065] -> v in [0,1], centering horn icon at (0, -0.049)."""
    u = (x + 0.085) / 0.170
    v = (y + 0.085) / 0.150
    return (max(0.002, min(0.998, u)), max(0.002, min(0.998, v)))


def add_loft_tube(
    bm: bmesh.types.BMesh,
    uv_layer,
    rings: list[list[Vector]],
    mat_idx: int,
    closed_u: bool = False,
    cap_start: bool = False,
    cap_end: bool = False,
    uv_mode: str = "boss_clean",
    sharp_ring_indices: set[int] | None = None,
    strip_mats: list[int] | None = None,
    ring_uvs: list[list[tuple[float, float]]] | None = None,
    strip_ring_uvs: list[tuple[list[tuple[float, float]], list[tuple[float, float]]]] | None = None,
) -> list[bmesh.types.BMFace]:
    """Loft a list of equal-length vertex rings into clean smooth quads with UVs."""
    bm_rings = [[bm.verts.new(p) for p in ring] for ring in rings]
    n_r = len(bm_rings)
    n_c = len(bm_rings[0])
    faces: list[bmesh.types.BMFace] = []

    u_count = n_r if closed_u else (n_r - 1)
    for i in range(u_count):
        i_next = (i + 1) % n_r
        r0 = bm_rings[i]
        r1 = bm_rings[i_next]
        cur_mat = strip_mats[i] if strip_mats is not None else mat_idx
        for j in range(n_c):
            jn = (j + 1) % n_c
            try:
                f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            except ValueError:
                continue
            f.material_index = cur_mat
            f.smooth = True
            if strip_ring_uvs is not None:
                uvs0, uvs1 = strip_ring_uvs[i]
                f.loops[0][uv_layer].uv = uvs0[j]
                f.loops[1][uv_layer].uv = uvs1[j]
                f.loops[2][uv_layer].uv = uvs1[jn]
                f.loops[3][uv_layer].uv = uvs0[jn]
            elif ring_uvs is not None:
                f.loops[0][uv_layer].uv = ring_uvs[i][j]
                f.loops[1][uv_layer].uv = ring_uvs[i_next][j]
                f.loops[2][uv_layer].uv = ring_uvs[i_next][jn]
                f.loops[3][uv_layer].uv = ring_uvs[i][jn]
            else:
                for loop in f.loops:
                    if uv_mode == "boss_clean":
                        loop[uv_layer].uv = boss_clean_uv(loop.vert.co)
                    else:
                        co = loop.vert.co
                        loop[uv_layer].uv = (0.5 + co.x * 2.5, 0.5 + co.y * 2.5)
            faces.append(f)

    if sharp_ring_indices:
        for idx in sharp_ring_indices:
            ring = bm_rings[idx % n_r]
            for j in range(n_c):
                e = bm.edges.get((ring[j], ring[(j + 1) % n_c]))
                if e is not None:
                    e.smooth = False

    if cap_start:
        ctr = sum((v.co for v in bm_rings[0]), Vector((0, 0, 0))) / float(n_c)
        vc = bm.verts.new(ctr)
        cap_mat = strip_mats[0] if strip_mats is not None else mat_idx
        for j in range(n_c):
            jn = (j + 1) % n_c
            try:
                f = bm.faces.new((vc, bm_rings[0][jn], bm_rings[0][j]))
                f.material_index = cap_mat
                f.smooth = True
                for loop in f.loops:
                    loop[uv_layer].uv = boss_clean_uv(loop.vert.co)
                faces.append(f)
            except ValueError:
                pass

    if cap_end:
        ctr = sum((v.co for v in bm_rings[-1]), Vector((0, 0, 0))) / float(n_c)
        vc = bm.verts.new(ctr)
        cap_mat = strip_mats[-1] if strip_mats is not None else mat_idx
        for j in range(n_c):
            jn = (j + 1) % n_c
            try:
                f = bm.faces.new((vc, bm_rings[-1][j], bm_rings[-1][jn]))
                f.material_index = cap_mat
                f.smooth = True
                for loop in f.loops:
                    loop[uv_layer].uv = boss_clean_uv(loop.vert.co)
                faces.append(f)
            except ValueError:
                pass

    return faces


# ---------------------------------------------------------------------------
# Shared Exact Rim Surface Evaluator (for G1-tangent spoke-to-rim fillets)
# ---------------------------------------------------------------------------
RIM_R0 = 0.2115
RIM_Z0 = 0.0100
RIM_AR = 0.0185
RIM_BZ = 0.0200


def eval_rim_rz(th_deg: float, phi: float, seam_scale: float = 1.0) -> tuple[float, float]:
    """Exact (r, z) surface coordinates on the 4-zone ergonomic leather rim at (th_deg, phi)."""
    th_m = th_deg % 360.0
    cp = math.cos(phi)
    sp = math.sin(phi)

    bolster = (
        math.exp(-0.5 * (ang_dist_deg(th_m, 33.5) / 9.5) ** 2)
        + math.exp(-0.5 * (ang_dist_deg(th_m, 146.5) / 9.5) ** 2)
    )
    pocket = (
        math.exp(-0.5 * (ang_dist_deg(th_m, 14.5) / 6.8) ** 2)
        + math.exp(-0.5 * (ang_dist_deg(th_m, 165.5) / 6.8) ** 2)
    )
    h_spoke_root = (
        math.exp(-0.5 * (ang_dist_deg(th_m, 357.0) / 7.8) ** 2)
        + math.exp(-0.5 * (ang_dist_deg(th_m, 183.0) / 7.8) ** 2)
    )
    low_spoke_root = (
        math.exp(-0.5 * (ang_dist_deg(th_m, 292.5) / 9.2) ** 2)
        + math.exp(-0.5 * (ang_dist_deg(th_m, 247.5) / 9.2) ** 2)
    )
    rear_env = (
        math.exp(-0.5 * (ang_dist_deg(th_m, 62.0) / 15.0) ** 2)
        + math.exp(-0.5 * (ang_dist_deg(th_m, 118.0) / 15.0) ** 2)
    )
    rear_wave = 0.00075 * rear_env * math.sin(math.radians(th_m) * 18.0)

    dr = RIM_AR * cp
    dz = RIM_BZ * sp
    if sp < 0.0:
        dz *= 1.0 - 0.08 * (-sp)
        dz += rear_wave * (-sp)

    w_in = max(0.0, -cp) ** 1.3
    dr += (
        -0.0085 * bolster
        + 0.0024 * pocket
        - 0.0026 * h_spoke_root
        - 0.0036 * low_spoke_root
    ) * w_in
    dz += 0.0030 * bolster * (w_in * 0.72 + max(0.0, sp) * 0.28)

    dr *= seam_scale
    dz *= seam_scale
    return (RIM_R0 + dr, RIM_Z0 + dz)


# ---------------------------------------------------------------------------
# Component A — Sculpted 4-Zone Ergonomic Leather Rim (~3,312 tris)
# ---------------------------------------------------------------------------
def build_component_a_rim(bm: bmesh.types.BMesh, uv_layer) -> None:
    # 4 exact radial leather wrap joints: ~1:30 (46 deg), ~10:30 (134 deg), ~7:30 (225 deg), ~4:30 (315 deg)
    seam_eps = 0.95

    def zone_stations(a0: float, a1: float, n_interior: int) -> list[float]:
        pts = [a0, a0 + seam_eps]
        span = (a1 - seam_eps) - (a0 + seam_eps)
        for k in range(1, n_interior + 1):
            t = k / float(n_interior + 1)
            pts.append(a0 + seam_eps + span * t)
        pts.append(a1 - seam_eps)
        return pts

    z1 = zone_stations(46.0, 134.0, 20)
    z2 = zone_stations(134.0, 225.0, 20)
    z3 = zone_stations(225.0, 315.0, 20)
    z4 = zone_stations(315.0, 406.0, 20)

    theta_unwrapped = z1 + z2 + z3 + z4
    theta_degs = [a % 360.0 for a in theta_unwrapped]
    assert len(theta_degs) == 92, f"Expected 92 rim stations, got {len(theta_degs)}"

    i_s0 = 0
    i_s1 = len(z1)
    i_s2 = len(z1) + len(z2)
    i_s3 = len(z1) + len(z2) + len(z3)
    seam_set = {i_s0, i_s1, i_s2, i_s3}

    n_phi = 18
    bm_rings: list[list[bmesh.types.BMVert]] = []

    for i, th_deg in enumerate(theta_degs):
        th = math.radians(th_deg)
        ct, st = math.cos(th), math.sin(th)
        seam_scale = 0.938 if (i in seam_set) else 1.0

        ring: list[bmesh.types.BMVert] = []
        for j in range(n_phi):
            phi = 2.0 * math.pi * (j / float(n_phi))
            r, z = eval_rim_rz(th_deg, phi, seam_scale)
            ring.append(bm.verts.new(Vector((r * ct, r * st, z))))
        bm_rings.append(ring)

    n_th = len(theta_degs)
    for i in range(n_th):
        inext = (i + 1) % n_th
        th0 = theta_degs[i]
        dth = (theta_degs[inext] - th0) % 360.0
        th_mid = (th0 + 0.5 * dth) % 360.0

        is_bottom_arch = False
        if 46.0 <= th_mid < 134.0:
            mat_idx = MAT_IDX_SMOOTH
            z_start, z_span = 46.0, 88.0
            v_lo, v_span = 0.625, 0.375
        elif 134.0 <= th_mid < 225.0:
            mat_idx = MAT_IDX_PERF
            z_start, z_span = 134.0, 91.0
            v_lo, v_span = 0.625, 0.375
        elif 225.0 <= th_mid < 315.0:
            mat_idx = MAT_IDX_SMOOTH
            z_start, z_span = 225.0, 90.0
            v_lo, v_span = 0.250, 0.375
            is_bottom_arch = True
        else:
            mat_idx = MAT_IDX_PERF
            z_start, z_span = 315.0, 91.0
            v_lo, v_span = 0.250, 0.375

        rel0 = (th0 - z_start) % 360.0
        if rel0 > 300.0:
            rel0 = 0.0
        rel1 = rel0 + dth
        u0 = max(0.001, min(0.999, rel0 / z_span))
        u1 = max(0.001, min(0.999, rel1 / z_span))

        # On the bottom arch (225..315 deg), smoothly rotate tube stitch phase +18 deg toward
        # inner-front driver face at 6 o'clock (returning to 0 at 7:30 and 4:30 seams!) so the
        # bottom inner X-stitching reads crisply from seated DriverPOV!
        ph_shift0 = (0.052 * math.sin(math.pi * u0)) if is_bottom_arch else 0.0
        ph_shift1 = (0.052 * math.sin(math.pi * u1)) if is_bottom_arch else 0.0

        r0 = bm_rings[i]
        r1 = bm_rings[inext]
        for j in range(n_phi):
            jn = (j + 1) % n_phi
            t_j0 = j / float(n_phi)
            t_j1 = (j + 1) / float(n_phi)
            # Localize phase shift around the inner hemisphere (t_j in [0.15, 0.85]) so outer seam stays pinned in band
            w_in0 = math.sin(math.pi * t_j0) ** 2
            w_in1 = math.sin(math.pi * t_j1) ** 2
            v00 = v_lo + v_span * (t_j0 + ph_shift0 * w_in0)
            v10 = v_lo + v_span * (t_j0 + ph_shift1 * w_in0)
            v11 = v_lo + v_span * (t_j1 + ph_shift1 * w_in1)
            v01 = v_lo + v_span * (t_j1 + ph_shift0 * w_in1)

            f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.material_index = mat_idx
            f.smooth = True
            loops = f.loops
            loops[0][uv_layer].uv = (u0, v00)
            loops[1][uv_layer].uv = (u1, v10)
            loops[2][uv_layer].uv = (u1, v11)
            loops[3][uv_layer].uv = (u0, v01)

    for s_idx in seam_set:
        ring = bm_rings[s_idx]
        for j in range(n_phi):
            e = bm.edges.get((ring[j], ring[(j + 1) % n_phi]))
            if e is not None:
                e.smooth = False


# ---------------------------------------------------------------------------
# Component B — Rear Hub, Flared 9/3 Spokes & Flared/Stepped 5/7 Lower Spokes
# ---------------------------------------------------------------------------
def shield_contour_samples(n_samples: int) -> list[tuple[float, float]]:
    """Evenly arc-length-sampled, strictly X-symmetric smooth rounded shield contour
    ordered CCW starting from top-center (0, +0.058)."""
    ctrl_full = [
        ( 0.083,  0.018),
        ( 0.078,  0.040),
        ( 0.055,  0.054),
        ( 0.000,  0.058),
        (-0.055,  0.054),
        (-0.078,  0.040),
        (-0.083,  0.018),
        (-0.077, -0.018),
        (-0.062, -0.058),
        (-0.044, -0.078),
        ( 0.000, -0.082),
        ( 0.044, -0.078),
        ( 0.062, -0.058),
        ( 0.077, -0.018),
    ]
    dense = catmull_rom_closed(ctrl_full, 24)
    top_idx = min(range(len(dense)), key=lambda i: dense[i][0] ** 2 + (dense[i][1] - 0.058) ** 2)
    dense = dense[top_idx:] + dense[:top_idx]

    half_n = n_samples // 2
    bot_idx = min(range(len(dense)), key=lambda i: dense[i][0] ** 2 + (dense[i][1] + 0.082) ** 2)
    left_chain = dense[: bot_idx + 1]
    cum = [0.0]
    for i in range(1, len(left_chain)):
        dx = left_chain[i][0] - left_chain[i - 1][0]
        dy = left_chain[i][1] - left_chain[i - 1][1]
        cum.append(cum[-1] + math.hypot(dx, dy))
    total_l = cum[-1]

    left_pts: list[tuple[float, float]] = []
    for k in range(half_n + 1):
        target_s = total_l * (k / float(half_n))
        idx = 0
        while idx < len(cum) - 2 and cum[idx + 1] < target_s:
            idx += 1
        seg_l = max(1e-9, cum[idx + 1] - cum[idx])
        frac = max(0.0, min(1.0, (target_s - cum[idx]) / seg_l))
        x = left_chain[idx][0] * (1.0 - frac) + left_chain[idx + 1][0] * frac
        y = left_chain[idx][1] * (1.0 - frac) + left_chain[idx + 1][1] * frac
        if k == 0 or k == half_n:
            x = 0.0
        left_pts.append((x, y))

    full = list(left_pts)
    for k in range(half_n - 1, 0, -1):
        lx, ly = left_pts[k]
        full.append((-lx, ly))
    return full


def build_component_b_chassis(bm: bmesh.types.BMesh, uv_layer) -> None:
    # 1. Tapered Rear Hub Housing & Column Collar (z_w = -0.092 .. +0.016 m)
    n_seg = 28
    shield_pts = shield_contour_samples(n_seg)

    hub_stations = [
        (-0.082, 0.036, 0.00, 1.00, 1.00,  0.000),
        (-0.092, 0.038, 0.00, 1.00, 1.00,  0.000),
        (-0.092, 0.048, 0.00, 1.00, 1.00,  0.000),
        (-0.078, 0.051, 0.00, 1.00, 1.00,  0.000),
        (-0.062, 0.056, 0.05, 0.90, 0.90, -0.001),
        (-0.045, 0.062, 0.22, 0.94, 0.94, -0.002),
        (-0.032, 0.068, 0.50, 0.99, 0.99, -0.003),
        (-0.020, 0.076, 0.82, 1.05, 1.06, -0.003),
        (-0.010, 0.082, 1.00, 1.11, 1.12, -0.004),
        ( 0.006, 0.083, 1.00, 1.13, 1.14, -0.004),
        ( 0.0145, 0.082, 1.00, 1.11, 1.12, -0.004),
        ( 0.0135, 0.072, 1.00, 0.86, 0.86, -0.002),
    ]

    hub_rings: list[list[Vector]] = []
    for z, rad, blend, sx, sy, y_off in hub_stations:
        ring = []
        for j in range(n_seg):
            px, py = shield_pts[j]
            t_top = smoothstep(0.010, 0.028, py)
            eff_sx = sx * (1.0 - t_top) + 0.985 * t_top
            eff_sy = sy * (1.0 - t_top) + 0.985 * t_top
            ang = math.atan2(py + 0.010, px)
            cx = rad * math.cos(ang)
            cy = rad * math.sin(ang) + y_off
            x = cx * (1.0 - blend) + (px * eff_sx) * blend
            y = cy * (1.0 - blend) + (py * eff_sy) * blend
            ring.append(Vector((x, y, z)))
        hub_rings.append(ring)

    hub_faces = add_loft_tube(
        bm,
        uv_layer,
        hub_rings,
        mat_idx=MAT_IDX_BOSS,
        closed_u=False,
        cap_start=True,
        cap_end=True,
        uv_mode="boss_clean",
        sharp_ring_indices={1, 2},
    )
    n_inner_recess_faces = n_seg * 2
    for f in hub_faces[-n_inner_recess_faces:]:
        f.material_index = MAT_IDX_PIANO

    # 2. Swept Horizontal Left (9 o'clock) & Right (3 o'clock) Spokes
    #    with Sculpted Spoke-Edge Leather Seam + Rim-Conforming Concave Root Fillets!
    spoke_profile = [
        ( 1.00,  0.55),  # 0: top-front fillet
        ( 0.88,  0.96),  # 1: top-front shelf edge
        ( 0.40,  1.00),  # 2: front shelf upper
        (-0.40,  1.00),  # 3: front shelf lower
        (-0.88,  0.96),  # 4: bot-front shelf edge
        (-1.00,  0.55),  # 5: bot-front fillet
        (-0.98,  0.00),  # 6: bot flank
        (-0.84, -0.58),  # 7: bot-rear curve
        (-0.48, -0.92),  # 8: bot-rear belly
        ( 0.00, -1.00),  # 9: rear spine peak
        ( 0.48, -0.92),  # 10: top-rear belly
        ( 0.84, -0.58),  # 11: top-rear curve
        ( 0.98,  0.00),  # 12: top flank
    ]
    n_hp = len(spoke_profile)
    # Fractional perimeter coordinate around spoke_profile (front center ~ 0.50, bot/top flanks ~ 0.25/0.75)
    h_u_coords = [
        0.70, 0.62, 0.55, 0.45, 0.38, 0.30, 0.25,
        0.16, 0.08, 0.02, 0.92, 0.84, 0.75,
    ]

    # Stations: (r_ax, y_top, y_bot, z_front, z_rear, surf_blend, inset_m, curve_bow, v_role)
    # Chrome wing bezel ends at |x| = 0.1783 m; sculpted spoke-edge seam sits cleanly at r_ax ~ 0.1806 m,
    # beyond which perforated grip leather flares tangentially onto the exact 3D rim surface!
    h_stations = [
        (0.0660,  0.0340, -0.0350, 0.0155, -0.0220, 0.00,  0.0000, 0.0000, "boss"),
        (0.0920,  0.0300, -0.0365, 0.0148, -0.0214, 0.00,  0.0000, 0.0000, "boss"),
        (0.1250,  0.0245, -0.0388, 0.0140, -0.0205, 0.00,  0.0000, 0.0000, "boss"),
        (0.1580,  0.0202, -0.0408, 0.0134, -0.0194, 0.00,  0.0000, 0.0000, "boss"),
        (0.1765,  0.0196, -0.0418, 0.0136, -0.0184, 0.00,  0.0000, 0.0008, "boss"),
        (0.1796,  0.0202, -0.0425, 0.0138, -0.0180, 0.00,  0.0000, 0.0014, "boss_lip"),
        (0.1807,  0.0196, -0.0419, 0.0132, -0.0174, 0.02,  0.0000, 0.0015, "seam_groove"),
        (0.1819,  0.0216, -0.0440, 0.0150, -0.0180, 0.08,  0.0000, 0.0015, "perf_lip"),
        (0.1862,  0.0270, -0.0500, 0.0192, -0.0158, 0.34,  0.0000, 0.0007, "perf_1"),
        (0.1902,  0.0360, -0.0595, 0.0242, -0.0124, 0.68,  0.0000, 0.0000, "perf_2"),
        (0.1930,  0.0485, -0.0725, 0.0285, -0.0092, 0.96, -0.0001, 0.0000, "perf_3"),
        (0.1960,  0.0505, -0.0745, 0.0285, -0.0092, 1.00, -0.0014, 0.0000, "perf_core"),
    ]
    h_perf_v = {
        "seam_groove": 0.232,
        "perf_lip": 0.220,
        "perf_1": 0.165,
        "perf_2": 0.105,
        "perf_3": 0.048,
        "perf_core": 0.018,
    }

    for side in (-1.0, 1.0):
        rings: list[list[Vector]] = []
        role_list: list[str] = []
        for r_ax, yt, yb, zf, zr, s_blend, inset_m, bow, role in h_stations:
            yc = 0.5 * (yt + yb)
            hy = 0.5 * (yt - yb)
            zc = 0.5 * (zf + zr)
            hz = 0.5 * (zf - zr)
            ring: list[Vector] = []
            for ny, nz in spoke_profile:
                y_val = yc + ny * hy
                z_shaft = zc + nz * hz
                r_shaft = r_ax + bow * (1.0 - ny * ny)
                px_shaft = side * r_shaft
                py_shaft = y_val

                # Exact target point on 3D rim torus surface (front crown, inner equator & rear crown!)
                ang = y_val / 0.1930
                th_deg = math.degrees(math.atan2(math.sin(ang), side * math.cos(ang))) % 360.0
                phi_t = math.pi - (0.44 * math.pi) * nz
                r_rim, z_rim = eval_rim_rz(th_deg, phi_t)
                # Offset slightly inward into rim tube only on buried core ring (inset_m < 0)
                r_t = r_rim + inset_m * math.cos(phi_t)
                z_t = z_rim + inset_m * math.sin(phi_t)
                px_rim = side * r_t * math.cos(ang)
                py_rim = r_t * math.sin(ang)

                px = px_shaft * (1.0 - s_blend) + px_rim * s_blend
                py = py_shaft * (1.0 - s_blend) + py_rim * s_blend
                pz = z_shaft * (1.0 - s_blend) + z_t * s_blend
                ring.append(Vector((px, py, pz)))
            if side < 0.0:
                ring.reverse()
            rings.append(ring)
            role_list.append(role)

        u_order = list(reversed(h_u_coords)) if side < 0.0 else list(h_u_coords)
        strip_mats: list[int] = []
        strip_uvs: list[tuple[list[tuple[float, float]], list[tuple[float, float]]]] = []
        for idx in range(len(h_stations) - 1):
            rA = role_list[idx]
            rB = role_list[idx + 1]
            if idx < 6:
                strip_mats.append(MAT_IDX_BOSS)
                uv0 = [
                    (0.5 + rings[idx][k].y * 4.5, 0.952) if rA == "boss_lip" else boss_clean_uv(rings[idx][k])
                    for k in range(n_hp)
                ]
                uv1 = [
                    (0.5 + rings[idx + 1][k].y * 4.5, 0.966)
                    if rB == "seam_groove"
                    else (0.5 + rings[idx + 1][k].y * 4.5, 0.952)
                    if rB == "boss_lip"
                    else boss_clean_uv(rings[idx + 1][k])
                    for k in range(n_hp)
                ]
            else:
                strip_mats.append(MAT_IDX_PERF)
                vA = h_perf_v[rA]
                vB = h_perf_v[rB]
                uv0 = [(u_order[k], vA) for k in range(n_hp)]
                uv1 = [(u_order[k], vB) for k in range(n_hp)]
            strip_uvs.append((uv0, uv1))

        add_loft_tube(
            bm,
            uv_layer,
            rings,
            mat_idx=MAT_IDX_BOSS,
            closed_u=False,
            cap_start=True,
            cap_end=True,
            sharp_ring_indices={6},
            strip_mats=strip_mats,
            strip_ring_uvs=strip_uvs,
        )

    # 3. Sculpted Split Lower Spokes (5 & 7 O'Clock Legs)
    #    with Curved Lower-Third Leather-to-Plastic Transition Step + Wide Concave Rim Fillets!
    n_leg = 14
    leg_profile: list[tuple[float, float]] = []
    leg_u_coords: list[float] = []
    for k in range(n_leg):
        ang = 2.0 * math.pi * (k / float(n_leg))
        nx = math.cos(ang)  # +1 outer flank, -1 inner (6 o'clock) flank
        nz = math.sin(ang)  # +1 front crown, -1 rear spine
        if nz > 0.0:
            nz_shaped = nz ** 0.80
        else:
            nz_shaped = -((-nz) ** 0.92)
        leg_profile.append((nx, nz_shaped))
        # Map front crown (ang = pi/2) -> u = 0.50; flanks (ang = 0, pi) -> u = 0.25, 0.75
        u_p = ((ang - 0.5 * math.pi) / (2.0 * math.pi) + 0.5) % 1.0
        leg_u_coords.append(max(0.02, min(0.98, u_p)))

    # Lower spoke centerline blends smoothly from upper cradle socket (|x|=0.044, y=-0.064)
    # onto exact radial 5 & 7 o'clock spoke rays (theta_R = 292.5 deg, theta_L = 247.5 deg)
    th_leg_rad = math.radians(292.5)
    cos_leg = math.cos(th_leg_rad)  # +0.382683
    sin_leg = math.sin(th_leg_rad)  # -0.923880

    # Stations: (r_spoke, x_override_or_None, y_override_or_None, z_c, width_m, depth_m, surf_blend, inset_m, seam_smile, role)
    # Visible spoke spans r ~ 0.112 m (below PU cradle) to r = 0.193 m (inner rim).
    # Lower-third curved leather-to-plastic transition step sits cleanly at r ~ 0.163 m,
    # and the smooth leather boot flares tangentially onto the exact 3D bottom rim surface!
    leg_stations = [
        (0.0776, 0.0440, -0.0640, -0.0020, 0.0420, 0.0290, 0.00,  0.0000, 0.0000, "boss"),
        (0.0972, 0.0490, -0.0840, -0.0005, 0.0400, 0.0290, 0.00,  0.0000, 0.0000, "boss"),
        (0.1170, 0.0540, -0.1038, -0.0006, 0.0358, 0.0268, 0.00,  0.0000, 0.0000, "boss"),
        (0.1355, 0.0586, -0.1222,  0.0002, 0.0338, 0.0252, 0.00,  0.0000, 0.0000, "boss"),
        (0.1510, None,   None,     0.0018, 0.0362, 0.0256, 0.00,  0.0000, 0.0015, "boss"),
        (0.1612, None,   None,     0.0034, 0.0404, 0.0266, 0.00,  0.0000, 0.0036, "boss_lip"),
        (0.1626, None,   None,     0.0036, 0.0392, 0.0254, 0.02,  0.0000, 0.0038, "seam_groove"),
        (0.1640, None,   None,     0.0044, 0.0432, 0.0282, 0.06,  0.0000, 0.0038, "smooth_lip"),
        (0.1708, None,   None,     0.0062, 0.0500, 0.0300, 0.22,  0.0000, 0.0022, "smooth_1"),
        (0.1778, None,   None,     0.0080, 0.0615, 0.0324, 0.46,  0.0000, 0.0008, "smooth_2"),
        (0.1845, None,   None,     0.0094, 0.0775, 0.0352, 0.74,  0.0000, 0.0000, "smooth_3"),
        (0.1895, None,   None,     0.0100, 0.0965, 0.0378, 0.94, -0.0001, 0.0000, "smooth_4"),
        (0.1915, None,   None,     0.0100, 0.1060, 0.0385, 0.99, -0.0002, 0.0000, "smooth_5"),
        (0.1945, None,   None,     0.0100, 0.1080, 0.0385, 1.00, -0.0016, 0.0000, "smooth_core"),
    ]
    leg_smooth_v = {
        "seam_groove": 0.232,
        "smooth_lip": 0.220,
        "smooth_1": 0.182,
        "smooth_2": 0.138,
        "smooth_3": 0.096,
        "smooth_4": 0.058,
        "smooth_5": 0.032,
        "smooth_core": 0.014,
    }

    for side in (-1.0, 1.0):
        base_centers: list[Vector] = []
        for r_sp, x_ov, y_ov, zc, *_ in leg_stations:
            if x_ov is not None and y_ov is not None:
                base_centers.append(Vector((side * x_ov, y_ov, zc)))
            else:
                base_centers.append(Vector((side * r_sp * cos_leg, r_sp * sin_leg, zc)))

        rings = []
        leg_roles: list[str] = []
        for idx, (r_sp, x_ov, y_ov, zc, w, d, s_blend, inset_m, smile, role) in enumerate(leg_stations):
            if idx == 0:
                tang = (base_centers[1] - base_centers[0]).normalized()
            elif idx == len(leg_stations) - 1:
                tang = (base_centers[-1] - base_centers[-2]).normalized()
            else:
                tang = (base_centers[idx + 1] - base_centers[idx - 1]).normalized()

            t_xy = Vector((tang.x, tang.y, 0.0)).normalized()
            perp = Vector((-t_xy.y, t_xy.x, 0.0)).normalized()
            if perp.x * side < 0.0:
                perp = -perp

            ctr_xy = Vector((base_centers[idx].x, base_centers[idx].y, 0.0))
            base_th = math.atan2(ctr_xy.y, ctr_xy.x)

            ring = []
            for nx, nz in leg_profile:
                # Curved smile contour across spoke width (dips toward rim at center nx=0, wraps higher on spoke flanks)
                dr_smile = smile * (1.0 - nx * nx)

                # Cartesian spoke-shaft position
                pt_shaft = ctr_xy + t_xy * dr_smile + perp * (nx * w * 0.5)
                pz_shaft = zc + nz * (d * 0.5)

                # Exact target point on 3D bottom rim torus surface (front crown, inner equator & rear crown!)
                d_theta = side * (nx * w * 0.5) / 0.1930
                th_pol = base_th + d_theta
                th_deg = math.degrees(th_pol) % 360.0
                phi_t = math.pi - (0.44 * math.pi) * nz
                r_rim, z_rim = eval_rim_rz(th_deg, phi_t)
                r_t = r_rim + inset_m * math.cos(phi_t)
                z_t = z_rim + inset_m * math.sin(phi_t)
                px_rim = r_t * math.cos(th_pol)
                py_rim = r_t * math.sin(th_pol)

                px = pt_shaft.x * (1.0 - s_blend) + px_rim * s_blend
                py = pt_shaft.y * (1.0 - s_blend) + py_rim * s_blend
                pz = pz_shaft * (1.0 - s_blend) + z_t * s_blend
                ring.append(Vector((px, py, pz)))

            if side < 0.0:
                ring.reverse()
            rings.append(ring)
            leg_roles.append(role)

        u_order = list(reversed(leg_u_coords)) if side < 0.0 else list(leg_u_coords)
        strip_mats = []
        strip_uvs = []
        for idx in range(len(leg_stations) - 1):
            rA = leg_roles[idx]
            rB = leg_roles[idx + 1]
            if idx < 6:
                strip_mats.append(MAT_IDX_BOSS)
                uv0 = [
                    (u_order[k], 0.952) if rA == "boss_lip" else boss_clean_uv(rings[idx][k])
                    for k in range(n_leg)
                ]
                uv1 = [
                    (u_order[k], 0.966)
                    if rB == "seam_groove"
                    else (u_order[k], 0.952)
                    if rB == "boss_lip"
                    else boss_clean_uv(rings[idx + 1][k])
                    for k in range(n_leg)
                ]
            else:
                strip_mats.append(MAT_IDX_SMOOTH)
                vA = leg_smooth_v[rA]
                vB = leg_smooth_v[rB]
                uv0 = [(u_order[k], vA) for k in range(n_leg)]
                uv1 = [(u_order[k], vB) for k in range(n_leg)]
            strip_uvs.append((uv0, uv1))

        add_loft_tube(
            bm,
            uv_layer,
            rings,
            mat_idx=MAT_IDX_BOSS,
            closed_u=False,
            cap_start=True,
            cap_end=True,
            sharp_ring_indices={6},
            strip_mats=strip_mats,
            strip_ring_uvs=strip_uvs,
        )

    # 4. Sculpted Lower Polyurethane Cradle Flange under & around Chrome U-Trim
    cradle_corners = [
        (-0.174, -0.0355, 0.008),
        (-0.090, -0.0315, 0.015),
        (-0.072, -0.0685, 0.018),
        (-0.051, -0.0915, 0.022),
        ( 0.051, -0.0915, 0.022),
        ( 0.072, -0.0685, 0.018),
        ( 0.090, -0.0315, 0.015),
        ( 0.174, -0.0355, 0.008),
    ]
    cradle_2d = rounded_polyline(cradle_corners, closed=False, arc_steps=3, seg_div_len=0.024)

    cradle_3d: list[Vector] = []
    for x, y in cradle_2d:
        ax = abs(x)
        if y < -0.084 and ax < 0.052:
            y = y - 0.0020 * (1.0 - (ax / 0.052) ** 2)
        t_out = smoothstep(0.082, 0.175, ax)
        z_seat = 0.0165 * (1.0 - t_out) + 0.0135 * t_out
        cradle_3d.append(Vector((x, y, z_seat)))

    cradle_xsec = [
        (-0.0165, -0.0025),
        ( 0.0025,  0.0002),
        ( 0.0072,  0.0006),
        ( 0.0108, -0.0032),
        ( 0.0102, -0.0110),
        ( 0.0055, -0.0210),
        (-0.0055, -0.0275),
        (-0.0165, -0.0185),
    ]

    n_cr = len(cradle_3d)
    cradle_rings: list[list[Vector]] = []
    for i in range(n_cr):
        p_curr = cradle_3d[i]
        if i == 0:
            t_vec = cradle_3d[1] - cradle_3d[0]
        elif i == n_cr - 1:
            t_vec = cradle_3d[-1] - cradle_3d[-2]
        else:
            t_vec = cradle_3d[i + 1] - cradle_3d[i - 1]
        t_xy = Vector((t_vec.x, t_vec.y, 0.0)).normalized()
        n_out = Vector((t_xy.y, -t_xy.x, 0.0)).normalized()

        t_tip = smoothstep(0.155, 0.175, abs(p_curr.x))
        w_sc = 1.0 - 0.45 * t_tip

        ring = []
        for ox, oz in cradle_xsec:
            eff_ox = ox * (w_sc if ox > 0.0 else 1.0)
            ring.append(p_curr + n_out * eff_ox + Vector((0.0, 0.0, oz)))
        cradle_rings.append(ring)

    add_loft_tube(
        bm,
        uv_layer,
        cradle_rings,
        mat_idx=MAT_IDX_BOSS,
        closed_u=False,
        cap_start=True,
        cap_end=True,
        uv_mode="boss_clean",
    )


# ---------------------------------------------------------------------------
# Component C — Signature Continuous One-Piece 3D Beveled Chrome Wing & U-Frame
# ---------------------------------------------------------------------------
def build_component_c_chrome_bezel(bm: bmesh.types.BMesh, uv_layer) -> None:
    waypoints = [
        ( 0.000,  0.024, 0.018),
        (-0.072,  0.025, 0.008),
        (-0.085,  0.026, 0.006),
        (-0.172,  0.013, 0.011),
        (-0.176, -0.034, 0.011),
        (-0.088, -0.028, 0.014),
        (-0.068, -0.066, 0.018),
        (-0.048, -0.086, 0.020),
        ( 0.048, -0.086, 0.020),
        ( 0.068, -0.066, 0.018),
        ( 0.088, -0.028, 0.014),
        ( 0.176, -0.034, 0.011),
        ( 0.172,  0.013, 0.011),
        ( 0.085,  0.026, 0.006),
        ( 0.072,  0.025, 0.008),
    ]

    path_2d = rounded_polyline(waypoints, closed=True, arc_steps=5, seg_div_len=0.019)

    path_3d: list[Vector] = []
    for x, y in path_2d:
        ax = abs(x)
        if y < -0.078 and ax < 0.048:
            arch = -0.0018 * (1.0 - (ax / 0.048) ** 2)
            y = y + arch
        t_outer = smoothstep(0.082, 0.175, ax)
        z_vis = 0.0202 * (1.0 - t_outer) + 0.0168 * t_outer
        if y < -0.030:
            z_vis += 0.0006 * smoothstep(-0.030, -0.086, y)
        if y > 0.020 and ax < 0.082:
            t_hide = smoothstep(0.082, 0.071, ax)
            z_vis = z_vis * (1.0 - t_hide) + 0.0105 * t_hide
        path_3d.append(Vector((x, y, z_vis)))

    hw = 0.0023
    hd = 0.0020
    xsec = [
        (-hw,        -hd * 1.15),
        (-hw,         hd * 0.25),
        (-hw * 0.58,  hd * 0.96),
        ( hw * 0.58,  hd * 0.96),
        ( hw,         hd * 0.25),
        ( hw,        -hd * 1.15),
    ]

    n_p = len(path_3d)
    rings: list[list[Vector]] = []
    for i in range(n_p):
        p_prev = path_3d[(i - 1) % n_p]
        p_curr = path_3d[i]
        p_next = path_3d[(i + 1) % n_p]
        t1 = Vector((p_curr.x - p_prev.x, p_curr.y - p_prev.y, 0.0))
        t2 = Vector((p_next.x - p_curr.x, p_next.y - p_curr.y, 0.0))
        if t1.length > 1e-6:
            t1.normalize()
        if t2.length > 1e-6:
            t2.normalize()
        tang = t1 + t2
        if tang.length < 1e-6:
            tang = Vector((1.0, 0.0, 0.0))
        else:
            tang.normalize()
        norm = Vector((tang.y, -tang.x, 0.0)).normalized()
        n1 = Vector((t1.y, -t1.x, 0.0))
        denom = max(0.65, norm.dot(n1)) if n1.length > 1e-6 else 1.0
        miter = min(1.35, 1.0 / denom)

        ring = []
        for lx, lz in xsec:
            ring.append(p_curr + norm * (lx * miter) + Vector((0.0, 0.0, lz)))
        rings.append(ring)

    add_loft_tube(
        bm,
        uv_layer,
        rings,
        mat_idx=MAT_IDX_CHROME,
        closed_u=True,
        cap_start=False,
        cap_end=False,
        uv_mode="chrome",
    )


# ---------------------------------------------------------------------------
# Component D — Twin Gloss-Black Trapezoidal Spoke Inlay Plates
# ---------------------------------------------------------------------------
def build_component_d_inlay_plates(bm: bmesh.types.BMesh, uv_layer) -> None:
    def dish_z(x: float) -> float:
        t = smoothstep(0.082, 0.175, abs(x))
        return 0.0190 * (1.0 - t) + 0.0156 * t

    def trap_xy(side: float, u: float, v: float) -> tuple[float, float]:
        r_inf = max(abs(u), abs(v))
        if r_inf > 1e-6:
            p = 7.0
            r_p = (abs(u) ** p + abs(v) ** p) ** (1.0 / p)
            sc = r_inf / r_p
            ru = u * sc
            rv = v * sc
        else:
            ru, rv = 0.0, 0.0
        su = 0.5 * (ru + 1.0)
        ax = 0.0888 * (1.0 - su) + 0.1704 * su
        y_top = 0.0220 * (1.0 - su) + 0.0102 * su
        y_bot = -0.0244 * (1.0 - su) + (-0.0308) * su
        yc = 0.5 * (y_top + y_bot)
        hy = 0.5 * (y_top - y_bot)
        return (side * ax, yc + rv * hy)

    nu = [-1.0, -0.84, -0.45, 0.0, 0.45, 0.84, 1.0]
    nv = [-1.0, -0.78,  0.0,  0.78, 1.0]

    for side in (-1.0, 1.0):
        grid_v: list[list[bmesh.types.BMVert]] = []
        for j, v in enumerate(nv):
            row: list[bmesh.types.BMVert] = []
            for i, u in enumerate(nu):
                x, y = trap_xy(side, u, v)
                dome = 0.0017 * (1.0 - 0.65 * u * u) * (1.0 - 0.65 * v * v)
                is_border = (i == 0 or i == len(nu) - 1 or j == 0 or j == len(nv) - 1)
                z = dish_z(x) + (0.0005 if is_border else 0.0014) + dome
                row.append(bm.verts.new(Vector((x, y, z))))
            grid_v.append(row)

        for j in range(len(nv) - 1):
            for i in range(len(nu) - 1):
                v00 = grid_v[j][i]
                v10 = grid_v[j][i + 1]
                v11 = grid_v[j + 1][i + 1]
                v01 = grid_v[j + 1][i]
                verts = (v00, v10, v11, v01) if side > 0.0 else (v00, v01, v11, v10)
                f = bm.faces.new(verts)
                f.material_index = MAT_IDX_PIANO
                f.smooth = True
                for loop in f.loops:
                    loop[uv_layer].uv = (0.5 + loop.vert.co.x * 2.5, 0.5 + loop.vert.co.y * 2.5)

        perim_top: list[bmesh.types.BMVert] = []
        for i in range(len(nu)):
            perim_top.append(grid_v[0][i])
        for j in range(1, len(nv)):
            perim_top.append(grid_v[j][-1])
        for i in range(len(nu) - 2, -1, -1):
            perim_top.append(grid_v[-1][i])
        for j in range(len(nv) - 2, 0, -1):
            perim_top.append(grid_v[j][0])
        if side < 0.0:
            perim_top.reverse()

        cx = sum(v.co.x for v in perim_top) / float(len(perim_top))
        cy = sum(v.co.y for v in perim_top) / float(len(perim_top))

        perim_mid = [
            bm.verts.new(Vector((
                cx + (v.co.x - cx) * 1.015,
                cy + (v.co.y - cy) * 1.015,
                v.co.z - 0.0014,
            )))
            for v in perim_top
        ]
        perim_bot = [
            bm.verts.new(Vector((v.co.x, v.co.y, dish_z(v.co.x) - 0.0038)))
            for v in perim_mid
        ]

        n_p = len(perim_top)
        for ring_a, ring_b in ((perim_top, perim_mid), (perim_mid, perim_bot)):
            for k in range(n_p):
                kn = (k + 1) % n_p
                f = bm.faces.new((ring_a[k], ring_b[k], ring_b[kn], ring_a[kn]))
                f.material_index = MAT_IDX_PIANO
                f.smooth = True
                for loop in f.loops:
                    loop[uv_layer].uv = (0.5 + loop.vert.co.x * 2.5, 0.5 + loop.vert.co.y * 2.5)

        vc_back = bm.verts.new(Vector((cx, cy, dish_z(cx) - 0.0038)))
        for k in range(n_p):
            kn = (k + 1) % n_p
            f = bm.faces.new((perim_bot[kn], perim_bot[k], vc_back))
            f.material_index = MAT_IDX_PIANO
            f.smooth = False
            for loop in f.loops:
                loop[uv_layer].uv = (0.5, 0.5)


# ---------------------------------------------------------------------------
# Component E — Pillowed Shield Airbag Horn Pad + Seamless Emblem Cavity
# ---------------------------------------------------------------------------
def build_component_e_airbag(bm: bmesh.types.BMesh, uv_layer) -> None:
    emblem_cx, emblem_cy = 0.0, 0.014
    emblem_a = 0.0290
    emblem_b = 0.0190

    n_rad = 44
    outer_pts = shield_contour_samples(n_rad)
    inner_pts: list[tuple[float, float]] = []
    for ox, oy in outer_pts:
        ang = math.atan2(oy - emblem_cy, ox - emblem_cx)
        inner_pts.append((emblem_cx + emblem_a * math.cos(ang), emblem_cy + emblem_b * math.sin(ang)))

    def dome_height(x: float, y: float) -> float:
        rn = math.hypot(x / 0.084, (y + 0.010) / 0.074)
        inflate = 0.0052 * max(0.0, 1.0 - rn * rn)
        return 0.0338 + inflate

    rings: list[list[bmesh.types.BMVert]] = []
    ring_mats: list[int] = []

    specs = [
        (0.000, 1.00, "abs",  0.0110, MAT_IDX_BOSS),
        (0.006, 1.00, "abs",  0.0195, MAT_IDX_BOSS),
        (0.045, 1.00, "abs",  0.0268, MAT_IDX_BOSS),
        (0.115, 1.00, "abs",  0.0318, MAT_IDX_BOSS),
        (0.240, 1.00, "dome", -0.0006, MAT_IDX_BOSS),
        (0.550, 1.00, "dome",  0.0000, MAT_IDX_BOSS),
        (0.860, 1.00, "dome",  0.0002, MAT_IDX_BOSS),
        (1.000, 1.04, "abs",  0.0383, MAT_IDX_BOSS),
        (1.000, 1.00, "abs",  0.0372, MAT_IDX_PIANO),
        (1.000, 0.96, "abs",  0.0345, MAT_IDX_PIANO),
        (1.000, 0.55, "abs",  0.0345, MAT_IDX_PIANO),
    ]

    for t, esc, zmode, zval, next_mat in specs:
        ring: list[bmesh.types.BMVert] = []
        for j in range(n_rad):
            ox, oy = outer_pts[j]
            ix, iy = inner_pts[j]
            if t < 1.0:
                x = ox * (1.0 - t) + ix * t
                y = oy * (1.0 - t) + iy * t
            else:
                x = emblem_cx + (ix - emblem_cx) * esc
                y = emblem_cy + (iy - emblem_cy) * esc

            if zmode == "abs":
                z = zval
            else:
                z = dome_height(x, y) + zval
            ring.append(bm.verts.new(Vector((x, y, z))))
        rings.append(ring)
        ring_mats.append(next_mat)

    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        mat_idx = ring_mats[i]
        for j in range(n_rad):
            jn = (j + 1) % n_rad
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = mat_idx
            f.smooth = True
            for loop in f.loops:
                co = loop.vert.co
                if mat_idx == MAT_IDX_BOSS:
                    loop[uv_layer].uv = airbag_planar_uv(co.x, co.y)
                else:
                    loop[uv_layer].uv = (0.5 + co.x * 5.0, 0.5 + co.y * 5.0)

    for idx in (7, 8, 9):
        ring = rings[idx]
        for j in range(n_rad):
            e = bm.edges.get((ring[j], ring[(j + 1) % n_rad]))
            if e is not None:
                e.smooth = False

    vc = bm.verts.new(Vector((emblem_cx, emblem_cy, 0.0345)))
    inner_r = rings[-1]
    for j in range(n_rad):
        jn = (j + 1) % n_rad
        f = bm.faces.new((inner_r[j], inner_r[jn], vc))
        f.material_index = MAT_IDX_PIANO
        f.smooth = True
        for loop in f.loops:
            loop[uv_layer].uv = (0.5, 0.5)

    vc_back = bm.verts.new(Vector((0.0, -0.010, 0.0110)))
    outer_r = rings[0]
    for j in range(n_rad):
        jn = (j + 1) % n_rad
        f = bm.faces.new((outer_r[jn], outer_r[j], vc_back))
        f.material_index = MAT_IDX_BOSS
        f.smooth = False
        for loop in f.loops:
            loop[uv_layer].uv = boss_clean_uv(loop.vert.co)


# ---------------------------------------------------------------------------
# Component F — Hero 3D Beveled Chrome King Long Emblem
# ---------------------------------------------------------------------------
def build_component_f_kinglong_emblem(bm: bmesh.types.BMesh, uv_layer) -> None:
    cx, cy = 0.0, 0.014
    z_well = 0.0345

    a_c = 0.0245
    b_c = 0.0145
    hw = 0.0020
    n_oval = 44

    oval_xsec = [
        (-hw,        z_well - 0.0005),
        (-hw,        z_well + 0.0018),
        (-hw * 0.52, z_well + 0.0033),
        ( hw * 0.52, z_well + 0.0033),
        ( hw,        z_well + 0.0018),
        ( hw,        z_well - 0.0005),
    ]

    oval_rings: list[list[Vector]] = []
    for i in range(n_oval):
        ang = 2.0 * math.pi * (i / float(n_oval))
        px = cx + a_c * math.cos(ang)
        py = cy + b_c * math.sin(ang)
        nx = math.cos(ang) / a_c
        ny = math.sin(ang) / b_c
        nlen = math.hypot(nx, ny)
        nx /= nlen
        ny /= nlen

        ring = [Vector((px + nx * ro, py + ny * ro, za)) for (ro, za) in oval_xsec]
        oval_rings.append(ring)

    add_loft_tube(
        bm,
        uv_layer,
        oval_rings,
        mat_idx=MAT_IDX_CHROME,
        closed_u=True,
        cap_start=False,
        cap_end=False,
        uv_mode="chrome",
    )

    wing_pts_rel = [
        (-0.0040,  0.0092),
        (-0.0076,  0.0066),
        (-0.0118,  0.0030),
        (-0.0172, -0.0010),
        (-0.0152, -0.0018),
        (-0.0098, -0.0012),
        (-0.0040, -0.0016),
        ( 0.0005, -0.0032),
        ( 0.0052, -0.0062),
        ( 0.0092, -0.0096),
        ( 0.0124, -0.0126),
        ( 0.0178, -0.0086),
        ( 0.0132, -0.0046),
        ( 0.0076, -0.0006),
        ( 0.0006,  0.0022),
        ( 0.0042,  0.0048),
        ( 0.0070,  0.0082),
        ( 0.0056,  0.0093),
        ( 0.0006,  0.0093),
    ]

    bm_wing = bmesh.new()
    z_bot = z_well - 0.0005
    z_top = z_well + 0.0032

    bot_verts = [bm_wing.verts.new(Vector((cx + rx, cy + ry, z_bot))) for (rx, ry) in wing_pts_rel]
    top_verts = [bm_wing.verts.new(Vector((cx + rx, cy + ry, z_top))) for (rx, ry) in wing_pts_rel]

    n_w = len(wing_pts_rel)
    for i in range(n_w):
        inext = (i + 1) % n_w
        f_side = bm_wing.faces.new((bot_verts[i], bot_verts[inext], top_verts[inext], top_verts[i]))
        f_side.smooth = True
    f_bot = bm_wing.faces.new(list(reversed(bot_verts)))
    f_top = bm_wing.faces.new(top_verts)
    f_bot.smooth = False
    f_top.smooth = False

    bm_wing.edges.ensure_lookup_table()
    top_edges = list(f_top.edges)

    bmesh.ops.bevel(
        bm_wing,
        geom=top_edges,
        offset=0.00070,
        offset_type="OFFSET",
        segments=2,
        profile=0.58,
        affect="EDGES",
        clamp_overlap=True,
    )
    ngons = [f for f in bm_wing.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm_wing, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")

    bmesh.ops.recalc_face_normals(bm_wing, faces=bm_wing.faces)
    bm_wing.verts.index_update()

    vert_map = {}
    for v in bm_wing.verts:
        vert_map[v.index] = bm.verts.new(v.co.copy())
    for f in bm_wing.faces:
        try:
            nf = bm.faces.new([vert_map[v.index] for v in f.verts])
            nf.material_index = MAT_IDX_CHROME
            nf.smooth = (abs(f.normal.z) < 0.995)
            for loop in nf.loops:
                loop[uv_layer].uv = (0.5 + loop.vert.co.x * 10.0, 0.5 + loop.vert.co.y * 10.0)
        except ValueError:
            pass
    bm_wing.free()


# ---------------------------------------------------------------------------
# Main Assembly, Transform, WeightedNormal, URL Gate & Verification
# ---------------------------------------------------------------------------
def audit_zero_urls() -> None:
    forbidden = ("king-long.com", "www.", "http://", "https://")
    for img in bpy.data.images:
        label = f"{img.name} | {img.filepath}".lower()
        for bad in forbidden:
            assert bad not in label, f"FORBIDDEN URL IN IMAGE: {img.name} ({img.filepath})"
    for mat in bpy.data.materials:
        for bad in forbidden:
            assert bad not in mat.name.lower(), f"FORBIDDEN URL IN MATERIAL: {mat.name}"


def build_steering_wheel() -> bpy.types.Object:
    cur = os.path.abspath(bpy.data.filepath) if bpy.data.filepath else ""
    if os.path.normcase(cur) != os.path.normcase(BLEND_PATH):
        bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)

    mats = create_wheel_materials()

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    build_component_a_rim(bm, uv_layer)
    build_component_b_chassis(bm, uv_layer)
    build_component_c_chrome_bezel(bm, uv_layer)
    build_component_d_inlay_plates(bm, uv_layer)
    build_component_e_airbag(bm, uv_layer)
    build_component_f_kinglong_emblem(bm, uv_layer)

    # Clean up & enforce strictly outward normals across all components
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    non_manifold = [e for e in bm.edges if not e.is_manifold]
    print(f"Total non-manifold edges before export: {len(non_manifold)}")

    # Replace ONLY M4_Steering_Wheel inside M4_Driver_Cockpit (strict scope lock!)
    col = bpy.data.collections.get("M4_Driver_Cockpit")
    assert col is not None, "Collection M4_Driver_Cockpit not found!"

    old_obj = bpy.data.objects.get("M4_Steering_Wheel")
    if old_obj is not None:
        old_mesh = old_obj.data
        bpy.data.objects.remove(old_obj, do_unlink=True)
        if old_mesh and old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)

    mesh = bpy.data.meshes.new("M4_Steering_Wheel_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    for m in mats:
        mesh.materials.append(m)

    obj = bpy.data.objects.new("M4_Steering_Wheel", mesh)
    col.objects.link(obj)

    # Apply exact 1:1 world-space hub pivot (+0.145 m raised M2.3g) & authentic 30-deg city-bus tilt
    obj.location = Vector((0.760, -5.035, 1.230))
    obj.rotation_mode = "XYZ"
    basis = Matrix((
        (-1.0,  0.0,               0.0),
        ( 0.0, -math.cos(math.radians(30.0)),  math.sin(math.radians(30.0))),
        ( 0.0,  math.sin(math.radians(30.0)),  math.cos(math.radians(30.0))),
    ))
    obj.rotation_euler = basis.to_euler("XYZ")
    obj.scale = Vector((1.0, 1.0, 1.0))

    # Apply clean WeightedNormal modifier so smooth automotive highlights bake cleanly
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    mod = obj.modifiers.new(name="WeightedNormal", type="WEIGHTED_NORMAL")
    mod.mode = "FACE_AREA"
    mod.weight = 50
    mod.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=mod.name)

    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            for sp in area.spaces:
                if sp.type == "VIEW_3D":
                    sp.shading.type = "MATERIAL"

    # --- Mandatory Python Geometry, Rig & Moderation Assertions ---
    bpy.context.view_layer.update()
    tri_count = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    x_span = max(xs) - min(xs)
    y_span = max(ys) - min(ys)
    z_span = max(zs) - min(zs)

    mw3 = obj.matrix_world.to_3x3()
    det = mw3.determinant()
    col_x = mw3.col[0]
    col_y = mw3.col[1]
    col_z = mw3.col[2]

    print("M4_Steering_Wheel VERIFY:")
    print(f"  Tris: {tri_count} (cap <= 9500)")
    print(f"  Local X span: {x_span:.4f} m [{min(xs):.4f}, {max(xs):.4f}]")
    print(f"  Local Y span: {y_span:.4f} m [{min(ys):.4f}, {max(ys):.4f}]")
    print(f"  Local Z span: {z_span:.4f} m [{min(zs):.4f}, {max(zs):.4f}]")
    print(f"  Location: {tuple(round(v, 4) for v in obj.location)}")
    print(f"  Rotation XYZ deg: {tuple(round(math.degrees(v), 2) for v in obj.rotation_euler)}")
    print(f"  det(M3x3) = {det:.6f}")
    print(f"  Local +X world = ({col_x.x:.4f}, {col_x.y:.4f}, {col_x.z:.4f})")
    print(f"  Local +Y world = ({col_y.x:.4f}, {col_y.y:.4f}, {col_y.z:.4f})")
    print(f"  Local +Z world = ({col_z.x:.4f}, {col_z.y:.4f}, {col_z.z:.4f})")

    assert 5500 <= tri_count <= 9500, f"Tri count out of range: {tri_count}"
    assert abs(x_span - 0.460) <= 0.004, f"X outer diameter mismatch: {x_span:.4f} m"
    assert abs(y_span - 0.460) <= 0.004, f"Y outer diameter mismatch: {y_span:.4f} m"
    assert det > 0.999, f"Matrix determinant invalid: {det}"
    assert abs(col_z.y - 0.500) < 0.002 and abs(col_z.z - 0.866) < 0.002, f"Tilt axis wrong: {col_z}"
    assert len(non_manifold) == 0, f"Found {len(non_manifold)} non-manifold edges!"
    audit_zero_urls()

    tmp_cam = bpy.data.objects.get("_TMP_INSPECT_CAM")
    if tmp_cam is not None:
        cam_d = tmp_cam.data
        bpy.data.objects.remove(tmp_cam, do_unlink=True)
        if cam_d and cam_d.users == 0:
            bpy.data.cameras.remove(cam_d)

    # Pack all textures, save .blend, and re-export M4_Cockpit FBX
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"Saved blend: {BLEND_PATH}")

    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
        if o.type == "MESH":
            o.select_set(True)
    bpy.context.view_layer.objects.active = obj

    os.makedirs(os.path.dirname(EXPORT_PATH), exist_ok=True)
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
    print(f"Exported FBX: {EXPORT_PATH} ({os.path.getsize(EXPORT_PATH):,} bytes)")
    return obj


if __name__ == "__main__":
    build_steering_wheel()
