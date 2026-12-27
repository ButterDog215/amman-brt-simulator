"""Idempotent hero builder for M4_Steering_Wheel (King Long XMQ6127AGW OEM Steering Wheel).

Strictly rebuilds ONLY M4_Steering_Wheel inside collection M4_Driver_Cockpit,
creates/updates the 5 dedicated PBR wheel materials, verifies 1:1 dimensions,
packs textures, saves KingLong_XMQ6127AGW_M2.blend, and exports
KingLong_XMQ6127AGW_M4_Cockpit.fbx.
"""

from __future__ import annotations

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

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
# 1. Materials (5 Physically-Accurate Automotive Materials)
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
        bump_strength=0.22,
        bump_distance=0.0015,
        roughness=0.42,
        coat_weight=0.12,
        coat_roughness=0.35,
        specular_ior=0.52,
        diffuse_rgba=(0.045, 0.048, 0.052, 1.0),
    )
    m_perf = build_textured_pbr_material(
        name="MAT_Wheel_Leather_Perforated",
        albedo_file="wheel_leather_perf_albedo.png",
        bump_file="wheel_leather_perf_bump.png",
        bump_strength=0.55,
        bump_distance=0.0025,
        roughness=0.48,
        coat_weight=0.08,
        coat_roughness=0.38,
        specular_ior=0.48,
        diffuse_rgba=(0.055, 0.058, 0.064, 1.0),
    )
    m_boss = build_textured_pbr_material(
        name="MAT_Wheel_Boss_Poly",
        albedo_file="wheel_boss_grain_albedo.png",
        bump_file="wheel_boss_grain_bump.png",
        bump_strength=0.26,
        bump_distance=0.0012,
        roughness=0.56,
        coat_weight=0.0,
        coat_roughness=0.5,
        specular_ior=0.45,
        diffuse_rgba=(0.095, 0.102, 0.112, 1.0),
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

    # Precompute fillet arcs for each interior (or all, if closed) corner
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
    """Isotropic clean pebble-grain UV in the upper horn-free region (v in [0.50, 0.96])
    of wheel_boss_grain_albedo.png (scaled evenly in meters to avoid any UV streaking)."""
    u = 0.50 + v.x * 3.8
    vv = 0.73 + (v.y * 1.9 + v.z * 1.9)
    def fold(val: float, lo: float, hi: float) -> float:
        span = hi - lo
        t = ((val - lo) % (2.0 * span))
        if t > span:
            t = 2.0 * span - t
        return lo + t
    return (fold(u, 0.05, 0.95), fold(vv, 0.50, 0.95))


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
) -> list[bmesh.types.BMFace]:
    """Loft a list of equal-length vertex rings into clean smooth quads with UVs."""
    bm_rings = [[bm.verts.new(p) for p in ring] for ring in rings]
    n_r = len(bm_rings)
    n_c = len(bm_rings[0])
    faces: list[bmesh.types.BMFace] = []

    u_count = n_r if closed_u else (n_r - 1)
    for i in range(u_count):
        r0 = bm_rings[i]
        r1 = bm_rings[(i + 1) % n_r]
        for j in range(n_c):
            jn = (j + 1) % n_c
            try:
                f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            except ValueError:
                continue
            f.material_index = mat_idx
            f.smooth = True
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
        for j in range(n_c):
            jn = (j + 1) % n_c
            try:
                f = bm.faces.new((vc, bm_rings[0][jn], bm_rings[0][j]))
                f.material_index = mat_idx
                f.smooth = True
                for loop in f.loops:
                    loop[uv_layer].uv = boss_clean_uv(loop.vert.co)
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
                f.smooth = True
                for loop in f.loops:
                    loop[uv_layer].uv = boss_clean_uv(loop.vert.co)
                faces.append(f)
            except ValueError:
                pass

    return faces


# ---------------------------------------------------------------------------
# Component A — Sculpted 4-Zone Ergonomic Leather Rim (~3,744 tris)
# ---------------------------------------------------------------------------
def build_component_a_rim(bm: bmesh.types.BMesh, uv_layer) -> None:
    # Build 104 exact symmetric angular stations (degrees CCW from +x_w = 3 o'clock)
    seams = [48.0, 132.0, 230.0, 310.0]
    seam_eps = 0.85

    def zone_stations(a0: float, a1: float, n_interior: int, symmetric: bool = True) -> list[float]:
        # Smooth non-uniform cosine-blended or uniform interior stations
        pts = [a0, a0 + seam_eps]
        span = (a1 - seam_eps) - (a0 + seam_eps)
        for k in range(1, n_interior + 1):
            t = k / float(n_interior + 1)
            pts.append(a0 + seam_eps + span * t)
        pts.append(a1 - seam_eps)
        return pts

    # Zone 1: Top Smooth [48, 132] (21 interior -> 24 stations incl start seam)
    z1 = zone_stations(48.0, 132.0, 21)
    # Zone 2: Left Perf [132, 230] (25 interior -> 28 stations)
    z2 = zone_stations(132.0, 230.0, 25)
    # Zone 3: Bottom Smooth [230, 310] (21 interior -> 24 stations)
    z3 = zone_stations(230.0, 310.0, 21)
    # Zone 4: Right Perf [310, 408] (25 interior -> 28 stations, exact mirror of Zone 2!)
    z4 = zone_stations(310.0, 408.0, 25)

    theta_degs = [a % 360.0 for a in (z1 + z2 + z3 + z4)]
    assert len(theta_degs) == 104, f"Expected 104 rim stations, got {len(theta_degs)}"

    seam_set = {0, len(z1), len(z1) + len(z2), len(z1) + len(z2) + len(z3)}

    R0 = 0.2115   # 211.5 mm centerline radius -> 460.0 mm OD with a_r = 18.5 mm!
    z0 = 0.0100   # +10 mm rim center plane
    a_r = 0.0185  # 37.0 mm radial thickness
    b_z = 0.0200  # 40.0 mm axial thickness
    n_phi = 18

    bm_rings: list[list[bmesh.types.BMVert]] = []

    for i, th_deg in enumerate(theta_degs):
        th = math.radians(th_deg)
        ct, st = math.cos(th), math.sin(th)
        is_seam = i in seam_set
        seam_scale = 0.915 if is_seam else 1.0

        # Sculpted bolster & pocket weights (strictly symmetric across x_w = 0!)
        bolster = (
            math.exp(-0.5 * (ang_dist_deg(th_deg, 34.0) / 10.0) ** 2)
            + math.exp(-0.5 * (ang_dist_deg(th_deg, 146.0) / 10.0) ** 2)
        )
        pocket = (
            math.exp(-0.5 * (ang_dist_deg(th_deg, 14.0) / 7.0) ** 2)
            + math.exp(-0.5 * (ang_dist_deg(th_deg, 166.0) / 7.0) ** 2)
        )
        low_swell = (
            math.exp(-0.5 * (ang_dist_deg(th_deg, 318.0) / 9.0) ** 2)
            + math.exp(-0.5 * (ang_dist_deg(th_deg, 222.0) / 9.0) ** 2)
        )

        # Subtle rear ergonomic finger-grip wave along 10:00-11:15 & 12:45-2:00
        rear_env = (
            math.exp(-0.5 * (ang_dist_deg(th_deg, 49.0) / 16.0) ** 2)
            + math.exp(-0.5 * (ang_dist_deg(th_deg, 131.0) / 16.0) ** 2)
        )
        # Symmetric wave in cos(th)
        rear_wave = 0.0008 * rear_env * math.sin(math.radians(th_deg) * 18.0)

        ring: list[bmesh.types.BMVert] = []
        for j in range(n_phi):
            phi = 2.0 * math.pi * (j / float(n_phi))
            cp = math.cos(phi)
            sp = math.sin(phi)

            # Base egg/oval grip profile
            dr = a_r * cp
            dz = b_z * sp

            # Subtle 8% flattening on rear-outer face (sin phi < 0)
            if sp < 0.0:
                dz *= 1.0 - 0.08 * (-sp)
                dz += rear_wave * (-sp)

            # Inner-half ergonomic thumb bolsters & rest pockets
            w_in = max(0.0, -cp) ** 1.3
            dr += (-0.0085 * bolster + 0.0025 * pocket - 0.0025 * low_swell) * w_in
            dz += 0.0030 * bolster * (w_in * 0.72 + max(0.0, sp) * 0.28)

            # Apply crisp 3D recessed leather seam pinch at the 4 wrap boundaries
            dr *= seam_scale
            dz *= seam_scale

            r = R0 + dr
            x = r * ct
            y = r * st
            z = z0 + dz
            ring.append(bm.verts.new(Vector((x, y, z))))
        bm_rings.append(ring)

    # Create quad faces with continuous 360-degree UVs & 4-zone material assignment
    n_th = len(theta_degs)
    for i in range(n_th):
        inext = (i + 1) % n_th
        th0 = theta_degs[i]
        th1 = theta_degs[inext]
        # Handle 360 wrap cleanly
        dth = (th1 - th0) % 360.0
        th_mid = (th0 + 0.5 * dth) % 360.0

        # Smooth leather on Top [48, 132] & Bottom [230, 310]; Perforated on Right & Left grips
        is_smooth = (48.0 <= th_mid <= 132.0) or (230.0 <= th_mid <= 310.0)
        mat_idx = MAT_IDX_SMOOTH if is_smooth else MAT_IDX_PERF

        u0 = 6.0 * (th0 / 360.0)
        u1 = 6.0 * ((th0 + dth) / 360.0)

        r0 = bm_rings[i]
        r1 = bm_rings[inext]
        for j in range(n_phi):
            jn = (j + 1) % n_phi
            v0 = j / float(n_phi)
            v1 = (j + 1) / float(n_phi)
            # Outward winding: +theta x +phi points outward from tube
            f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            f.material_index = mat_idx
            f.smooth = True
            loops = f.loops
            loops[0][uv_layer].uv = (u0, v0)
            loops[1][uv_layer].uv = (u1, v0)
            loops[2][uv_layer].uv = (u1, v1)
            loops[3][uv_layer].uv = (u0, v1)


# ---------------------------------------------------------------------------
# Component B — Rear Hub Shroud, Swept 9/3 Spokes & Split 5:30/6:30 Legs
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

    # Stations: (z, circle_radius, shield_blend, shield_scale_x, shield_scale_y, y_offset)
    # Lower half (py <= 0.015) expands cleanly to seal 100% watertight behind chrome U-trim & lower cradle!
    hub_stations = [
        (-0.082, 0.036, 0.00, 1.00, 1.00,  0.000),  # inner column shaft recess floor
        (-0.092, 0.038, 0.00, 1.00, 1.00,  0.000),  # rear lip inner
        (-0.092, 0.048, 0.00, 1.00, 1.00,  0.000),  # rear column mating ring (R=48mm)
        (-0.078, 0.051, 0.00, 1.00, 1.00,  0.000),
        (-0.062, 0.056, 0.05, 0.90, 0.90, -0.001),
        (-0.045, 0.062, 0.22, 0.94, 0.94, -0.002),
        (-0.032, 0.068, 0.50, 0.99, 0.99, -0.003),
        (-0.020, 0.076, 0.82, 1.05, 1.06, -0.003),
        (-0.010, 0.082, 1.00, 1.11, 1.12, -0.004),  # full rear hub bowl bridging into lower cradle!
        ( 0.006, 0.083, 1.00, 1.13, 1.14, -0.004),  # solid outer collar backing chrome U-trim & cradle
        ( 0.0145, 0.082, 1.00, 1.11, 1.12, -0.004), # watertight front shadow-well rim behind horn gap!
        ( 0.0135, 0.072, 1.00, 0.86, 0.86, -0.002), # deep dark recessed inner horn-well floor
    ]

    hub_rings: list[list[Vector]] = []
    for z, rad, blend, sx, sy, y_off in hub_stations:
        ring = []
        for j in range(n_seg):
            px, py = shield_pts[j]
            # Keep top arch (py > 0.015) neatly tucked behind airbag cushion, while lower U-flanks
            # extend solidly behind the chrome U-trim & lower polyurethane cradle (ZERO see-through gap!)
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
    # Assign dark piano-black shadow recess material to the inner recessed backing ledge & cap (last ring strip + cap)
    n_inner_recess_faces = n_seg * 2  # last quad strip + end cap tris
    for f in hub_faces[-n_inner_recess_faces:]:
        f.material_index = MAT_IDX_PIANO

    # 2. Swept Horizontal Left (9 o'clock) & Right (3 o'clock) Spoke Bodies
    # 14-vert rounded-D cross-section with crisp recessed front shelf + rounded rear belly
    # Parameterized in normalized (ny in [-1, 1], nz in [-1, 1]):
    # +nz = front shelf (+z_w), -nz = rounded rear belly (-z_w)
    spoke_profile = [
        ( 1.00,  0.55),  # top-front fillet
        ( 0.88,  0.96),  # top-front shelf edge
        ( 0.40,  1.00),  # front shelf upper
        (-0.40,  1.00),  # front shelf lower
        (-0.88,  0.96),  # bot-front shelf edge
        (-1.00,  0.55),  # bot-front fillet
        (-0.98,  0.00),  # bot flank
        (-0.84, -0.58),  # bot-rear curve
        (-0.48, -0.92),  # bot-rear belly
        ( 0.00, -1.00),  # rear spine peak
        ( 0.48, -0.92),  # top-rear belly
        ( 0.84, -0.58),  # top-rear curve
        ( 0.98,  0.00),  # top flank
    ]

    # Stations along |x_w| from inside hub out to organic flared rim wraparound
    # (|x|, y_top, y_bot, z_front, z_rear)
    h_stations = [
        (0.066,  0.034, -0.035, 0.0155, -0.0220),
        (0.086,  0.031, -0.036, 0.0150, -0.0215),
        (0.112,  0.026, -0.038, 0.0142, -0.0208),
        (0.142,  0.021, -0.040, 0.0135, -0.0200),
        (0.168,  0.019, -0.041, 0.0132, -0.0190),
        (0.184,  0.020, -0.043, 0.0138, -0.0175),
        (0.196,  0.023, -0.046, 0.0150, -0.0150),
        (0.205,  0.025, -0.048, 0.0155, -0.0110),
        (0.210,  0.024, -0.046, 0.0130, -0.0060),  # tucked cleanly inside rim core (r <= 0.215)
    ]

    for side in (-1.0, 1.0):
        rings: list[list[Vector]] = []
        for ax, yt, yb, zf, zr in h_stations:
            yc = 0.5 * (yt + yb)
            hy = 0.5 * (yt - yb)
            zc = 0.5 * (zf + zr)
            hz = 0.5 * (zf - zr)
            ring = []
            for ny, nz in spoke_profile:
                ring.append(Vector((side * ax, yc + ny * hy, zc + nz * hz)))
            if side < 0.0:
                ring.reverse()
            rings.append(ring)
        add_loft_tube(
            bm,
            uv_layer,
            rings,
            mat_idx=MAT_IDX_BOSS,
            closed_u=False,
            cap_start=True,
            cap_end=True,
            uv_mode="boss_clean",
        )

    # 3. Chunky Sculpted Split Lower Spokes (5:30 & 6:30 Legs)
    # 12-vert smooth rounded-D cross-section
    leg_profile = []
    n_leg = 12
    for k in range(n_leg):
        ang = 2.0 * math.pi * (k / float(n_leg))
        # Slightly flatter broad front crown (+z) and smooth fuller rear spine (-z)
        nx = math.cos(ang)
        nz = math.sin(ang)
        if nz > 0.0:
            nz = nz ** 0.82
        leg_profile.append((nx, nz))

    # Path stations: (|x|, y, z_center, width_m, depth_m)
    # Angles outward-downward at ~20 deg; upper shoulders flare smoothly into the lower polyurethane cradle!
    leg_stations = [
        (0.044, -0.064, -0.0020, 0.042, 0.029),
        (0.049, -0.084, -0.0005, 0.040, 0.029),  # seamless fillet merge into lower PU cradle!
        (0.055, -0.104, -0.0008, 0.036, 0.027),
        (0.061, -0.128, -0.0002, 0.033, 0.025),
        (0.066, -0.150,  0.0010, 0.034, 0.025),
        (0.071, -0.170,  0.0026, 0.037, 0.026),
        (0.075, -0.186,  0.0044, 0.042, 0.027),
        (0.077, -0.197,  0.0060, 0.044, 0.025),  # organic wraparound collar at bottom rim
        (0.078, -0.201,  0.0075, 0.038, 0.020),  # buried cleanly inside rim core (r=0.2156 < 0.230)
    ]

    for side in (-1.0, 1.0):
        # Compute 2D tangent along path for perpendicular width alignment
        centers = [Vector((side * s[0], s[1], s[2])) for s in leg_stations]
        rings = []
        for idx, (ax, y, zc, w, d) in enumerate(leg_stations):
            if idx == 0:
                tang = (centers[1] - centers[0]).normalized()
            elif idx == len(leg_stations) - 1:
                tang = (centers[-1] - centers[-2]).normalized()
            else:
                tang = (centers[idx + 1] - centers[idx - 1]).normalized()
            # In-plane perpendicular (roughly +X for right leg)
            perp = Vector((-tang.y, tang.x, 0.0)).normalized()
            if perp.x * side < 0.0:
                perp = -perp
            z_axis = Vector((0.0, 0.0, 1.0))

            ring = []
            for nx, nz in leg_profile:
                pt = centers[idx] + perp * (nx * w * 0.5) + z_axis * (nz * d * 0.5)
                ring.append(pt)
            if side < 0.0:
                ring.reverse()
            rings.append(ring)

        add_loft_tube(
            bm,
            uv_layer,
            rings,
            mat_idx=MAT_IDX_BOSS,
            closed_u=False,
            cap_start=True,
            cap_end=True,
            uv_mode="boss_clean",
        )

    # 4. Sculpted Lower Polyurethane Cradle Flange under & around Chrome U-Trim
    # Follows continuous lower path from left 9 o'clock spoke wing -> left diagonal ->
    # bottom U-crown (reaching y_w = -0.103 m, 13 mm beyond chrome outer edge!) ->
    # right diagonal -> right 3 o'clock spoke wing. Cradles chrome without hiding front face!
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

    # Compute smooth centerline points & outward normal in XY (pointing downward/outward away from hub)
    cradle_3d: list[Vector] = []
    for x, y in cradle_2d:
        ax = abs(x)
        # Gentle downward arch across bottom U-crown so outer lip reaches y = -0.103 m
        if y < -0.084 and ax < 0.052:
            y = y - 0.0020 * (1.0 - (ax / 0.052) ** 2)
        t_out = smoothstep(0.082, 0.175, ax)
        z_seat = 0.0165 * (1.0 - t_out) + 0.0135 * t_out
        cradle_3d.append(Vector((x, y, z_seat)))

    # 8-vert sculpted rounded polyurethane cradle cross-section:
    # (outward_offset_from_path, z_offset_from_z_seat)
    # Inner seat (-0.006) tucks under chrome bezel; outer beveled lip extends +0.0105 beyond path
    # (which is ~13 mm outside chrome outer edge, reaching y = -0.103 m at bottom center!)
    # Front-outer rounded crown sits at z_seat + 0.0005 (~+0.0165 m) — strictly BELOW chrome front (+0.022 m)!
    cradle_xsec = [
        (-0.0165, -0.0025),  # 0: deep watertight inner floor tucking solidly beneath airbag skirt & chrome!
        ( 0.0025,  0.0002),  # 1: stepped outer chrome cradle shoulder
        ( 0.0072,  0.0006),  # 2: rounded 4mm front-outer polyurethane lip crown (z ~ +0.0165 m!)
        ( 0.0108, -0.0032),  # 3: outer perimeter outer-most bevel (reaches y ~ -0.103 m!)
        ( 0.0102, -0.0110),  # 4: outer flank curving rearward
        ( 0.0055, -0.0210),  # 5: rounded rear-outer shoulder
        (-0.0055, -0.0275),  # 6: full rear polyurethane belly blending solidly into hub bowl/spokes
        (-0.0165, -0.0185),  # 7: deep inner rear overlap sealing underside completely!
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
        # Path runs left (-X) to right (+X) along bottom -> right-hand normal (t.y, -t.x) points OUTWARD/DOWNWARD!
        n_out = Vector((t_xy.y, -t_xy.x, 0.0)).normalized()

        # Subtle width taper right at the very outer spoke wing tips (|x| > 0.155) to blend flush into spoke flanks
        t_tip = smoothstep(0.155, 0.175, abs(p_curr.x))
        w_sc = 1.0 - 0.45 * t_tip

        ring = []
        for ox, oz in cradle_xsec:
            # Only scale outward lip at very tips so inner seat stays solid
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
    # Exact continuous centerline path (x, y, corner_radius_m) tracing smoothly
    # left-to-right across left wing, left airbag flank, bottom U-bar (flat/gently arched
    # with ZERO center kink!), right airbag flank, right wing, and tucking smoothly into
    # the airbag upper shoulders!
    waypoints = [
        # Hidden return inside hub behind airbag pad
        ( 0.000,  0.024, 0.018),
        (-0.072,  0.025, 0.008),
        # 1. Left Top Chrome Bar emerging cleanly from inside airbag shoulder
        (-0.085,  0.026, 0.006),
        (-0.172,  0.013, 0.011),
        # 2. Left Outer Rounded Corner & Edge
        (-0.176, -0.034, 0.011),
        # 3. Left Bottom Chrome Bar
        (-0.088, -0.028, 0.014),
        # 4. Left Airbag Diagonal Sweep (hugging 2.5mm outside airbag flank!)
        (-0.068, -0.066, 0.018),
        (-0.048, -0.086, 0.020),
        # 5. Lower Center U-Bar (clean flat-arched bottom, ZERO center V-kink!)
        ( 0.048, -0.086, 0.020),
        # 6. Right Airbag Diagonal Sweep
        ( 0.068, -0.066, 0.018),
        # 7. Right Bottom Chrome Bar
        ( 0.088, -0.028, 0.014),
        # 8. Right Outer Rounded Corner & Edge
        ( 0.176, -0.034, 0.011),
        ( 0.172,  0.013, 0.011),
        # 9. Right Top Chrome Bar tucking cleanly inside airbag shoulder
        ( 0.085,  0.026, 0.006),
        ( 0.072,  0.025, 0.008),
    ]

    path_2d = rounded_polyline(waypoints, closed=True, arc_steps=5, seg_div_len=0.015)

    # Apply subtle smooth downward arch (-1.8 mm at x=0) along the bottom U-bar + dish Z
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

    # 6-vert chamfered convex chrome cross-section (4.6 mm wide x 4.0 mm deep)
    # Local coords: (lateral_offset, z_offset)
    hw = 0.0023  # 4.6 mm total width
    hd = 0.0020  # 4.0 mm total depth
    xsec = [
        (-hw,        -hd * 1.15),  # left base tucked into spoke/hub
        (-hw,         hd * 0.25),  # left lower flank
        (-hw * 0.58,  hd * 0.96),  # left chamfer crown
        ( hw * 0.58,  hd * 0.96),  # right chamfer crown
        ( hw,         hd * 0.25),  # right lower flank
        ( hw,        -hd * 1.15),  # right base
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
        # Miter normal in XY plane (pointing outward-right of tangent)
        norm = Vector((tang.y, -tang.x, 0.0)).normalized()
        # Miter scale clamped to prevent spikes on tight curves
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
# Component D — Twin Gloss-Black Trapezoidal Spoke Inlay Plates (Silky Smooth Quad Grid!)
# ---------------------------------------------------------------------------
def build_component_d_inlay_plates(bm: bmesh.types.BMesh, uv_layer) -> None:
    """Build liquid-smooth piano-black rounded-trapezoid inlay plates using a clean
    parametric grid + chamfered perimeter skirt (ZERO radial triangle pinching!)."""
    def dish_z(x: float) -> float:
        t = smoothstep(0.082, 0.175, abs(x))
        return 0.0190 * (1.0 - t) + 0.0156 * t

    def trap_xy(side: float, u: float, v: float) -> tuple[float, float]:
        r_inf = max(abs(u), abs(v))
        if r_inf > 1e-6:
            p = 7.0  # crisp automotive rounded corners (R ~ 6.5 mm)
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

    # Grid resolution: 7 x 5 smooth quad surface on front face + 2 perimeter bevel/skirt rings
    nu = [-1.0, -0.84, -0.45, 0.0, 0.45, 0.84, 1.0]
    nv = [-1.0, -0.78,  0.0,  0.78, 1.0]

    for side in (-1.0, 1.0):
        grid_v: list[list[bmesh.types.BMVert]] = []
        for j, v in enumerate(nv):
            row: list[bmesh.types.BMVert] = []
            for i, u in enumerate(nu):
                x, y = trap_xy(side, u, v)
                # Gentle smooth automotive pillow dome (+1.7 mm at center, smooth edge roll)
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
# Component E — Pillowed Shield Airbag Horn Pad + Seamless Emblem Cavity (~960 tris)
# ---------------------------------------------------------------------------
def build_component_e_airbag(bm: bmesh.types.BMesh, uv_layer) -> None:
    # Evenly arc-length-sampled 48-point X-symmetric rounded shield contour (ZERO corner faceting!)
    emblem_cx, emblem_cy = 0.0, 0.014
    emblem_a = 0.0290  # 58 mm W -> semi-axis 29 mm
    emblem_b = 0.0190  # 38 mm H -> semi-axis 19 mm

    n_rad = 48
    outer_pts = shield_contour_samples(n_rad)
    inner_pts: list[tuple[float, float]] = []
    for ox, oy in outer_pts:
        ang = math.atan2(oy - emblem_cy, ox - emblem_cx)
        inner_pts.append((emblem_cx + emblem_a * math.cos(ang), emblem_cy + emblem_b * math.sin(ang)))

    # Sculpted cushion profile from outer tucked skirt -> 11mm rolled pillow bevel ->
    # gently inflated airbag dome (crown ~ +0.0390 m) -> recessed 3.5mm gloss-black emblem well (+0.0345 m)!
    # Each spec: (t_morph_to_emblem, z_offset_override_or_None, z_base, well_flag)
    def dome_height(x: float, y: float, t: float) -> float:
        # Smoothly inflated cushion dome peaking at +0.0390 m near (0, 0)
        rn = math.hypot(x / 0.084, (y + 0.010) / 0.074)
        inflate = 0.0052 * max(0.0, 1.0 - rn * rn)
        return 0.0338 + inflate

    # Concentric rings from outer skirt inward to center of recessed emblem cavity
    rings: list[list[bmesh.types.BMVert]] = []
    ring_mats: list[int] = []  # material for quad strip starting at ring i

    # Ring specs: (interp_t, rad_scale_emblem, z_mode, z_val, mat_of_following_strip)
    # z_mode: 'abs' (exact z), 'dome' (dome_height + z_val)
    specs = [
        (0.000, 1.00, "abs",  0.0110, MAT_IDX_BOSS),   # 0: outer skirt tucked inside hub gap
        (0.006, 1.00, "abs",  0.0195, MAT_IDX_BOSS),   # 1: vertical flank rising from gap
        (0.045, 1.00, "abs",  0.0268, MAT_IDX_BOSS),   # 2: lower rolled pillow bevel
        (0.115, 1.00, "abs",  0.0318, MAT_IDX_BOSS),   # 3: upper rolled pillow bevel (R ~ 11mm)
        (0.240, 1.00, "dome", -0.0006, MAT_IDX_BOSS),  # 4: outer pad face
        (0.550, 1.00, "dome",  0.0000, MAT_IDX_BOSS),  # 5: mid pad face (across horn icon!)
        (0.860, 1.00, "dome",  0.0002, MAT_IDX_BOSS),  # 6: approach to emblem cavity lip
        (1.000, 1.04, "abs",  0.0383, MAT_IDX_BOSS),   # 7: crisp outer lip of emblem pocket
        (1.000, 1.00, "abs",  0.0372, MAT_IDX_PIANO),  # 8: 1.2mm chamfered bezel lip into pocket
        (1.000, 0.96, "abs",  0.0345, MAT_IDX_PIANO),  # 9: pocket wall floor (3.5mm deep!)
        (1.000, 0.55, "abs",  0.0345, MAT_IDX_PIANO),  # 10: inner pocket floor ring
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
                z = dome_height(x, y, t) + zval
            ring.append(bm.verts.new(Vector((x, y, z))))
        rings.append(ring)
        ring_mats.append(next_mat)

    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        mat_idx = ring_mats[i]
        for j in range(n_rad):
            jn = (j + 1) % n_rad
            # Winding: r0 is outer, r1 is inner, j increases CCW -> (r0[j], r0[jn], r1[jn], r1[j]) faces +Z!
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = mat_idx
            f.smooth = True
            for loop in f.loops:
                co = loop.vert.co
                if mat_idx == MAT_IDX_BOSS:
                    loop[uv_layer].uv = airbag_planar_uv(co.x, co.y)
                else:
                    loop[uv_layer].uv = (0.5 + co.x * 5.0, 0.5 + co.y * 5.0)

    # Mark crisp crease edges at the emblem cavity rim lip (ring 7 & 8) for ultra-clean reflection break
    for idx in (7, 8, 9):
        ring = rings[idx]
        for j in range(n_rad):
            e = bm.edges.get((ring[j], ring[(j + 1) % n_rad]))
            if e is not None:
                e.smooth = False

    # Cap center of gloss-black emblem well (front) and rear skirt (closed manifold)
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
# Component F — Hero 3D Beveled Chrome King Long Emblem (~770 tris)
# ---------------------------------------------------------------------------
def build_component_f_kinglong_emblem(bm: bmesh.types.BMesh, uv_layer) -> None:
    cx, cy = 0.0, 0.014
    z_well = 0.0345

    # 1. 3D Crowned Chrome Outer Oval Ring (53 mm W x 33 mm H, 4.0 mm wide, 3.2 mm proud)
    # Centerline semi-axes: a = 24.5 mm, b = 14.5 mm; half-width = 2.0 mm -> outer 53 x 33 mm, inner 45 x 25 mm
    a_c = 0.0245
    b_c = 0.0145
    hw = 0.0020
    n_oval = 44

    # 6-vert convex crowned oval ribbon cross-section (radial_offset, z_abs)
    oval_xsec = [
        (-hw,        z_well - 0.0005),  # inner base seated in well
        (-hw,        z_well + 0.0018),  # inner wall
        (-hw * 0.52, z_well + 0.0033),  # inner crown bevel
        ( hw * 0.52, z_well + 0.0033),  # outer crown bevel
        ( hw,        z_well + 0.0018),  # outer wall
        ( hw,        z_well - 0.0005),  # outer base seated in well
    ]

    oval_rings: list[list[Vector]] = []
    for i in range(n_oval):
        ang = 2.0 * math.pi * (i / float(n_oval))
        px = cx + a_c * math.cos(ang)
        py = cy + b_c * math.sin(ang)
        # True outward ellipse normal
        nx = math.cos(ang) / a_c
        ny = math.sin(ang) / b_c
        nlen = math.hypot(nx, ny)
        nx /= nlen
        ny /= nlen

        ring = [Vector((px + nx * ro, py + ny * ro, za)) for (ro, za) in oval_xsec]
        oval_rings.append(ring)

    # Winding check: ang increases CCW, so tangent is CCW and outward normal is to the right ->
    # reverse ring or keep outward normals cleanly fixed via recalc_face_normals later.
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

    # 2. 3D Beveled Chrome Swept-Wing "人" King Long Mark (Exact Authentic Silhouette!)
    # Coordinates relative to badge center (cx, cy) in meters (ordered CCW!)
    wing_pts_rel = [
        (-0.0040,  0.0092),  # 0: top-left of flat upper head
        (-0.0076,  0.0066),  # 1: upper-left crest
        (-0.0118,  0.0030),  # 2: upper-left aerodynamic sweep
        (-0.0172, -0.0010),  # 3: sharp swept left beak tip!
        (-0.0152, -0.0018),  # 4: under-beak return
        (-0.0098, -0.0012),  # 5: left under-arch rise
        (-0.0040, -0.0016),  # 6: center throat arch
        ( 0.0005, -0.0032),  # 7: transition into lower-right wing leg
        ( 0.0052, -0.0062),  # 8: inner arc of sweeping right wing leg
        ( 0.0092, -0.0096),  # 9: lower inner arc
        ( 0.0124, -0.0126),  # 10: merges cleanly into bottom-right inner oval ring!
        ( 0.0178, -0.0086),  # 11: outer merge into bottom-right inner oval ring!
        ( 0.0132, -0.0046),  # 12: outer arc of sweeping right wing leg
        ( 0.0076, -0.0006),  # 13: upper outer arc of leg
        ( 0.0006,  0.0022),  # 14: crisp acute V-notch tucked under right head!
        ( 0.0042,  0.0048),  # 15: underside of head rising right
        ( 0.0070,  0.0082),  # 16: sharp right tip of flat upper head
        ( 0.0056,  0.0093),  # 17: top-right of flat upper head
        ( 0.0006,  0.0093),  # 18: top-center of flat upper head
    ]

    # Build extruded 3D beveled solid directly in a temporary bmesh, apply clean top bevel,
    # keeping top mirror-flat face crisp (smooth=False) and 2-segment bevels gleaming smooth!
    bm_wing = bmesh.new()
    z_bot = z_well - 0.0005
    z_top = z_well + 0.0032  # 3.2 mm proud above well floor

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

    # Crisp 0.70 mm 2-segment bevel on the top edges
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

    # Copy bm_wing into main bm, preserving flat mirror-chrome top & smooth curved bevels!
    vert_map = {}
    for v in bm_wing.verts:
        vert_map[v.index] = bm.verts.new(v.co.copy())
    for f in bm_wing.faces:
        try:
            nf = bm.faces.new([vert_map[v.index] for v in f.verts])
            nf.material_index = MAT_IDX_CHROME
            # Strictly planar top/bottom caps stay flat-normal (no bent triangle reflection creases!)
            nf.smooth = (abs(f.normal.z) < 0.995)
            for loop in nf.loops:
                loop[uv_layer].uv = (0.5 + loop.vert.co.x * 10.0, 0.5 + loop.vert.co.y * 10.0)
        except ValueError:
            pass
    bm_wing.free()


# ---------------------------------------------------------------------------
# Main Assembly, Transform, WeightedNormal & Verification
# ---------------------------------------------------------------------------
def build_steering_wheel() -> bpy.types.Object:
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

    # Check rim non-manifold count (first 104*18*2? Check whole mesh non-manifold edges)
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
    # Local +X = (-1, 0, 0), Local +Y = (0, -0.8660254, +0.5), Local +Z = (0, +0.5, +0.8660254)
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

    # Keep VIEW_3D in MATERIAL preview mode
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            for sp in area.spaces:
                if sp.type == "VIEW_3D":
                    sp.shading.type = "MATERIAL"

    # --- Mandatory Python Geometry & Placement Assertions ---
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

    print(f"M4_Steering_Wheel VERIFY:")
    print(f"  Tris: {tri_count} (target 6800..8800, max <= 9400)")
    print(f"  Local X span: {x_span:.4f} m [{min(xs):.4f}, {max(xs):.4f}]")
    print(f"  Local Y span: {y_span:.4f} m [{min(ys):.4f}, {max(ys):.4f}]")
    print(f"  Local Z span: {z_span:.4f} m [{min(zs):.4f}, {max(zs):.4f}]")
    print(f"  Location: {tuple(round(v, 4) for v in obj.location)}")
    print(f"  Rotation XYZ deg: {tuple(round(math.degrees(v), 2) for v in obj.rotation_euler)}")
    print(f"  det(M3x3) = {det:.6f}")
    print(f"  Local +X world = ({col_x.x:.4f}, {col_x.y:.4f}, {col_x.z:.4f})")
    print(f"  Local +Y world = ({col_y.x:.4f}, {col_y.y:.4f}, {col_y.z:.4f})")
    print(f"  Local +Z world = ({col_z.x:.4f}, {col_z.y:.4f}, {col_z.z:.4f})")

    assert 5500 <= tri_count <= 9450, f"Tri count out of range: {tri_count}"
    assert abs(x_span - 0.460) <= 0.004, f"X outer diameter mismatch: {x_span:.4f} m"
    assert abs(y_span - 0.460) <= 0.004, f"Y outer diameter mismatch: {y_span:.4f} m"
    assert det > 0.999, f"Matrix determinant invalid: {det}"
    assert abs(col_z.y - 0.500) < 0.002 and abs(col_z.z - 0.866) < 0.002, f"Tilt axis wrong: {col_z}"
    assert len(non_manifold) == 0, f"Found {len(non_manifold)} non-manifold edges!"

    # Remove any temporary inspection camera before saving .blend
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

    # Export ONLY M4_Driver_Cockpit objects to KingLong_XMQ6127AGW_M4_Cockpit.fbx
    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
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
