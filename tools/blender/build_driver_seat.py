"""Idempotent hero builder for M4_Driver_Seat (Matte-Leather Air-Ride Driver Seat, M2.3j).

Builds M4_Driver_Seat inside collection M4_Driver_Cockpit:
  - Origin: (+0.7600, -4.4400, +0.5400), rot_xyz = (0, 0, 0) (centered on steering wheel X=+0.760 m!)
  - Strictly NON-GLOSSY matte automotive black leather (MAT_Seat_Leather_Matte: Roughness=0.62,
    Coat Weight=0.0, Specular IOR Level=0.30, Metallic=0.0, Emission Strength=0.0).
  - Hero Multi-Part Commercial Bus Seat Anatomy (~3,200 tris, 0 non-manifold edges):
      1. 5-Pleat Sculpted Matte-Black Rubber Air-Ride Accordion Base (Z=0.540..0.845 m) seated dead-flat
         on Z=+0.540 m + front circular weight-adjustment dial knob + front U-shaped black steel slide
         release bar + compact side air-height/recline adjustment knobs.
      2. Deeply Bolstered Sculpted Seat Cushion (510 mm W x 485 mm D, Z=0.845..0.980 m) w/ waterfall
         front knee roll, flat stitched center insert, raised outer thigh bolsters (+28 mm), and
         recessed French-stitch seam grooves.
      3. Contoured High Lumbar Backrest (Z=0.960..1.545 m, reclined ~11 deg rearward, 500 -> 440 mm
         taper) w/ wrap-around side lumbar bolsters, horizontal mid-back stitched seam, and matte-black
         molded rear shell clearing M3_Driver_Partition by >= 40 mm!
      4. Separate Adjustable Padded Headrest (265x155x105 mm, Z=1.565..1.725 m) mounted 20 mm above
         backrest crown on twin R=6.5 mm vertical chrome steel posts emerging from recessed shoulder grommets!
      5. Right-Hip Seatbelt Buckle Receiver (X~+0.495 m, Z~+0.94 m) w/ webbing stalk & unlit crimson release tab.
"""

from __future__ import annotations

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import build_dashboard_shell as dsh

TEX_DIR = r"C:\BRT Project\assets\textures\cockpit"
SEAT_ORIGIN = Vector((0.7600, -4.4400, 0.5400))


# ---------------------------------------------------------------------------
# Materials (Strictly Non-Glossy Matte Leather + Cold & Dark Zero Emission!)
# ---------------------------------------------------------------------------
def create_seat_materials() -> list[bpy.types.Material]:
    # 0: MAT_Seat_Leather_Matte (STRICTLY NON-GLOSSY: Roughness=0.62, Coat Weight=0.0, Specular=0.30!)
    m_leather = dsh.get_or_create_mat("MAT_Seat_Leather_Matte")
    nt = m_leather.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (440, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (120, 0)
    dsh.set_bsdf(bsdf, "Roughness", 0.62)
    dsh.set_bsdf(bsdf, "Coat Weight", 0.0)
    dsh.set_bsdf(bsdf, "Specular IOR Level", 0.30)
    dsh.set_bsdf(bsdf, "Metallic", 0.0)
    dsh.set_bsdf(bsdf, "Emission Strength", 0.0)
    dsh.set_bsdf(bsdf, "Emission Color", (0.0, 0.0, 0.0, 1.0))

    uv = nt.nodes.new("ShaderNodeTexCoord"); uv.location = (-680, 0)
    tex_c = nt.nodes.new("ShaderNodeTexImage"); tex_c.location = (-360, 160)
    tex_c.image = dsh.load_image_fresh(os.path.join(TEX_DIR, "driver_seat_leather_albedo.png"), "sRGB")
    tex_b = nt.nodes.new("ShaderNodeTexImage"); tex_b.location = (-360, -140)
    tex_b.image = dsh.load_image_fresh(os.path.join(TEX_DIR, "driver_seat_leather_bump.png"), "Non-Color")
    bump = nt.nodes.new("ShaderNodeBump"); bump.location = (-80, -140)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.0012

    nt.links.new(uv.outputs["UV"], tex_c.inputs["Vector"])
    nt.links.new(uv.outputs["UV"], tex_b.inputs["Vector"])
    nt.links.new(tex_c.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_b.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_leather.diffuse_color = (0.045, 0.048, 0.052, 1.0)
    m_leather.roughness = 0.62
    m_leather.metallic = 0.0

    # Reuse existing Cold & Dark cockpit materials
    m_rubber = bpy.data.materials.get("MAT_Column_Rubber_Boot")
    m_steel = bpy.data.materials.get("MAT_Pedal_Steel_Dark")
    m_chrome = bpy.data.materials.get("MAT_Wheel_Chrome_Trim")
    m_plastic = bpy.data.materials.get("MAT_Column_Shroud_Plastic")
    m_red = bpy.data.materials.get("MAT_Switch_Red_Unlit")
    assert all(m is not None for m in (m_rubber, m_steel, m_chrome, m_plastic, m_red)), "Missing reused seat materials!"
    return [m_leather, m_rubber, m_steel, m_chrome, m_plastic, m_red]


def rounded_rect_ring(n_pts: int, hx: float, hy: float, r: float) -> list[tuple[float, float]]:
    r = min(r, hx * 0.90, hy * 0.90)
    sx, sy = hx - r, hy - r
    dense: list[tuple[float, float]] = []
    arc_n = 8
    for q, (cx, cy, a0) in enumerate([
        ( sx,  sy, 0.0),
        (-sx,  sy, math.pi * 0.5),
        (-sx, -sy, math.pi),
        ( sx, -sy, math.pi * 1.5),
    ]):
        for k in range(arc_n + 1):
            a = a0 + (math.pi * 0.5) * (k / float(arc_n))
            dense.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    dense.append(dense[0])
    cum = [0.0]
    for i in range(1, len(dense)):
        cum.append(cum[-1] + math.hypot(dense[i][0] - dense[i - 1][0], dense[i][1] - dense[i - 1][1]))
    total = cum[-1]
    out = []
    for k in range(n_pts):
        target = total * (k / float(n_pts))
        idx = 0
        while idx < len(cum) - 2 and cum[idx + 1] < target:
            idx += 1
        frac = (target - cum[idx]) / max(1e-9, cum[idx + 1] - cum[idx])
        out.append((dense[idx][0] * (1 - frac) + dense[idx + 1][0] * frac,
                    dense[idx][1] * (1 - frac) + dense[idx + 1][1] * frac))
    return out


def add_tube_along(
    bm: bmesh.types.BMesh, uv_layer, pts: list[Vector], rad: float, n_seg: int, mat_idx: int,
) -> None:
    rings = []
    n_p = len(pts)
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n_p - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = ((pts[i] - pts[i - 1]).normalized() + (pts[i + 1] - pts[i]).normalized()).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        ex = t.cross(ref).normalized()
        ey = t.cross(ex).normalized()
        rings.append([
            p + (ex * math.cos(2 * math.pi * j / n_seg) + ey * math.sin(2 * math.pi * j / n_seg)) * rad
            for j in range(n_seg)
        ])
    dsh.add_loft(bm, uv_layer, rings, mat_idx=mat_idx, cap_start=True, cap_end=True, uv_scale=4.0)


def build_driver_seat() -> bpy.types.Object:
    col = bpy.data.collections.get("M4_Driver_Cockpit")
    assert col is not None, "M4_Driver_Cockpit missing!"

    M_LEATH, M_RUB, M_STEEL, M_CHROME, M_PLAST, M_RED = 0, 1, 2, 3, 4, 5
    slot_mats = create_seat_materials()

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Local coords centered at SEAT_ORIGIN=(0.760, -4.440, 0.540):
    #   +X = Driver Left (toward window), -X = Driver Right (toward aisle)
    #   -Y = Forward (toward steering wheel), +Y = Rearward (toward partition)
    #   +Z = Up (0.000 = Z=0.5400 m driver floor!)

    # === 1. 5-PLEAT SCULPTED RUBBER AIR-RIDE ACCORDION BASE (z = 0.000 .. 0.305 m) ===
    # Floor mounting steel plinth (z = 0.000 .. 0.018 m, sits DEAD-FLAT on Z = +0.5400 m!)
    n_base = 28
    plinth_rings = [
        [Vector((px, py + 0.010, z)) for (px, py) in rounded_rect_ring(n_base, hx, hy, cr)]
        for z, hx, hy, cr in (
            (0.0000, 0.190, 0.195, 0.028),
            (0.0140, 0.188, 0.193, 0.028),
            (0.0200, 0.175, 0.182, 0.030),
        )
    ]
    dsh.add_loft(bm, uv_layer, plinth_rings, mat_idx=M_STEEL, cap_start=True, cap_end=True, sharp_rings={0, 1}, uv_scale=3.5)

    # 5-Pleat Sculpted Matte-Black Rubber Suspension Bellows (z = 0.018 .. 0.305 m!)
    n_pleats = 5
    n_u_b = n_pleats * 2 + 3
    bellow_rings = []
    for k in range(n_u_b):
        if k == 0:
            z, sc = 0.018, 0.94
        elif k == n_u_b - 1:
            z, sc = 0.305, 0.95
        else:
            t_k = (k - 1) / float(n_pleats * 2)
            z = 0.028 + t_k * (0.295 - 0.028)
            is_peak = ((k - 1) % 2 == 1)
            # Slight upward taper (180 -> 170 mm) + crisp accordion folds!
            taper = 1.0 - 0.055 * t_k
            sc = taper * (1.035 if is_peak else 0.905)
        pts = rounded_rect_ring(n_base, 0.176 * sc, 0.182 * sc, 0.032 * sc)
        bellow_rings.append([Vector((px, py + 0.010, z)) for (px, py) in pts])
    dsh.add_loft(bm, uv_layer, bellow_rings, mat_idx=M_RUB, cap_start=True, cap_end=True, uv_scale=3.5)

    # Upper suspension pan skirt under seat cushion (z = 0.295 .. 0.335 m)
    pan_rings = [
        [Vector((px, py + 0.005, z)) for (px, py) in rounded_rect_ring(n_base, hx, hy, 0.036)]
        for z, hx, hy in ((0.295, 0.182, 0.186), (0.315, 0.224, 0.215), (0.335, 0.228, 0.218))
    ]
    dsh.add_loft(bm, uv_layer, pan_rings, mat_idx=M_PLAST, cap_start=True, cap_end=True, uv_scale=3.2)

    # Front Circular Weight-Adjustment Dial Knob (R=26 mm, protruding forward at y=-0.186, z=0.225 m!)
    n_kn = 20
    dial_specs = [
        (-0.175, 0.028, M_PLAST),
        (-0.194, 0.027, M_PLAST),
        (-0.206, 0.025, M_PLAST),  # grip rim
        (-0.212, 0.021, M_CHROME), # subtle satin-metallic center bezel ring!
        (-0.210, 0.013, M_PLAST),
    ]
    dial_rings = [
        [Vector((rad * math.cos(2 * math.pi * j / n_kn), yv, 0.225 + rad * math.sin(2 * math.pi * j / n_kn)))
         for j in range(n_kn)]
        for yv, rad, _ in dial_specs
    ]
    dsh.add_loft(bm, uv_layer, dial_rings, mat_idx=M_PLAST, cap_start=True, cap_end=True,
                 sharp_rings={2, 3}, face_mat_fn=lambda i, j, f: dial_specs[i][2])

    # Front U-Shaped Black Tubular Steel Slide Release Bar looping cleanly out beneath front cushion!
    u_bar_pts = [
        Vector((-0.118, -0.155, 0.298)),
        Vector((-0.118, -0.225, 0.286)),
        Vector((-0.105, -0.242, 0.284)),
        Vector((-0.070, -0.246, 0.284)),
        Vector(( 0.070, -0.246, 0.284)),
        Vector(( 0.105, -0.242, 0.284)),
        Vector(( 0.118, -0.225, 0.286)),
        Vector(( 0.118, -0.155, 0.298)),
    ]
    add_tube_along(bm, uv_layer, u_bar_pts, rad=0.0062, n_seg=10, mat_idx=M_STEEL)

    # Compact Side Air-Height & Recline Adjustment Knobs on Left Side (+X = +0.232 m -> World X = +0.992 m < 1.018!)
    for y_k, z_k, r_k in ((-0.055, 0.310, 0.020), (0.045, 0.310, 0.022)):
        kr = [
            [Vector((xv, y_k + rad * math.cos(2 * math.pi * j / 14), z_k + rad * math.sin(2 * math.pi * j / 14)))
             for j in range(14)]
            for xv, rad in ((0.215, r_k * 0.65), (0.238, r_k), (0.246, r_k * 0.85))
        ]
        dsh.add_loft(bm, uv_layer, kr, mat_idx=M_PLAST, cap_start=True, cap_end=True)

    # === 2. DEEPLY BOLSTERED MATTE-LEATHER SEAT CUSHION (510 mm W x 485 mm D, z = 0.315 .. 0.445 m) ===
    # Lofted along Y (from front waterfall knee roll y=-0.265 back to rear y=+0.220) with sculpted thigh bolsters!
    # Cross-section across X has pronounced +28 mm raised left/right outer thigh bolsters + recessed French-stitch seams!
    cush_ys = [-0.265, -0.252, -0.225, -0.165, -0.080, 0.010, 0.105, 0.175, 0.210, 0.222]
    # Normalized X profile around cross-section (top surface left->right, then underside right->left!)
    # Top surface X stations: (-1.00, -0.92, -0.78, -0.58, -0.52 seam, -0.30, 0.0, +0.30, +0.52 seam, +0.58, +0.78, +0.92, +1.00)
    top_x_spec = [
        (-1.00, 0.000),   # outer right edge mid
        (-0.94, 0.020),   # outer bolster lower bevel
        (-0.78, 0.036),   # outer thigh bolster peak (+28 mm above center!)
        (-0.60, 0.028),   # inner bolster roll
        (-0.52, 0.005),   # recessed French-stitch seam groove!
        (-0.34, 0.011),   # center flat insert right
        ( 0.00, 0.010),   # center insert crown (z_top ~ 0.415 m -> World Z=0.955 m!)
        ( 0.34, 0.011),   # center flat insert left
        ( 0.52, 0.005),   # recessed French-stitch seam groove!
        ( 0.60, 0.028),   # inner bolster roll
        ( 0.78, 0.036),   # outer thigh bolster peak!
        ( 0.94, 0.020),   # outer bolster lower bevel
        ( 1.00, 0.000),   # outer left edge mid
    ]
    bot_x_spec = [
        ( 0.92, -0.056),
        ( 0.55, -0.074),
        ( 0.00, -0.078),
        (-0.55, -0.074),
        (-0.92, -0.056),
    ]

    cush_rings = []
    for yv in cush_ys:
        # Front waterfall knee roll drops smoothly at front (y < -0.165) & tapers slightly at rear
        t_front = dsh.smoothstep(-0.160, -0.265, yv)
        t_rear = dsh.smoothstep(0.165, 0.222, yv)
        hw = 0.254 * (1.0 - 0.14 * (t_front ** 1.6) - 0.08 * (t_rear ** 1.6))  # max 508 mm W!
        z_base = 0.402 - 0.052 * (t_front ** 1.7) - 0.010 * t_rear
        bolster_w = (1.0 - 0.78 * t_front) * (1.0 - 0.55 * t_rear)
        depth_w = (1.0 - 0.55 * (t_front ** 1.8)) * (1.0 - 0.55 * (t_rear ** 1.8))

        ring = []
        for nx, dz in top_x_spec:
            ring.append(Vector((nx * hw, yv, z_base + dz * bolster_w)))
        for nx, dz in bot_x_spec:
            ring.append(Vector((nx * hw, yv, z_base + dz * depth_w)))
        cush_rings.append(ring)

    dsh.add_loft(bm, uv_layer, cush_rings, mat_idx=M_LEATH, cap_start=True, cap_end=True, uv_scale=2.8)

    # === 3. CONTOURED HIGH LUMBAR BACKREST (z = 0.420 .. 1.005 m -> World Z = 0.960 .. 1.545 m, 11 deg recline!) ===
    # Tapers cleanly from 500 mm wide at waist -> 440 mm at rounded shoulders, rear shell strictly Y_world <= -4.10 m!
    back_zs = [0.420, 0.445, 0.520, 0.620, 0.720, 0.745, 0.770, 0.870, 0.950, 0.990, 1.005]
    recline_rad = math.radians(11.0)
    # Cross-section in (nx, dy_forward_offset): front bolstered leather face (-Y) + contoured rear matte plastic shell (+Y)
    # Negative dy = forward toward driver's back; positive dy = rearward toward partition!
    bf_spec = [
        (-1.00,  0.005),
        (-0.92, -0.022),
        (-0.76, -0.044),  # wrap-around side lumbar bolster peak!
        (-0.56, -0.032),
        (-0.48, -0.008),  # vertical French-stitch seam groove!
        (-0.26, -0.018),  # contoured ergonomic lumbar center
        ( 0.00, -0.020),
        ( 0.26, -0.018),
        ( 0.48, -0.008),  # vertical French-stitch seam groove!
        ( 0.56, -0.032),
        ( 0.76, -0.044),  # wrap-around side lumbar bolster peak!
        ( 0.92, -0.022),
        ( 1.00,  0.005),
    ]
    br_spec = [
        ( 0.90, 0.068),
        ( 0.52, 0.088),
        ( 0.00, 0.094),
        (-0.52, 0.088),
        (-0.90, 0.068),
    ]
    n_bf = len(bf_spec)
    n_b_tot = n_bf + len(br_spec)

    back_rings = []
    for zb in back_zs:
        t_z = (zb - 0.420) / (1.005 - 0.420)  # 0 at waist -> 1 at top shoulders
        t_bot = dsh.smoothstep(0.455, 0.420, zb)
        t_top = dsh.smoothstep(0.935, 1.005, zb)
        # Taper from 500 mm (hw=0.250) at waist -> 440 mm (hw=0.220) at shoulders, softly rounded top!
        hw = (0.250 * (1.0 - t_z) + 0.220 * t_z) * (1.0 - 0.16 * (t_top ** 1.8) - 0.08 * t_bot)
        # Backrest centerline slopes rearward at 11 deg: y_c from +0.130 at waist to +0.244 at crown
        # Rearmost shell at crown: 0.244 + 0.094 * 0.55 = +0.296 -> World Y = -4.144 m (92 mm clear of partition!)
        y_c = 0.130 + (zb - 0.420) * math.tan(recline_rad)
        # Subtle ergonomic lumbar swell around z=0.58 + horizontal mid-back stitched seam groove at z=0.745!
        lumbar = -0.012 * math.exp(-((zb - 0.575) / 0.11) ** 2)
        h_seam = +0.006 * math.exp(-((zb - 0.745) / 0.014) ** 2)
        bol_w = (1.0 - 0.65 * (t_top ** 1.4)) * (1.0 - 0.40 * t_bot)
        th_w = (1.0 - 0.52 * (t_top ** 1.7)) * (1.0 - 0.40 * t_bot)

        ring = []
        for nx, dy in bf_spec:
            eff_dy = dy * bol_w + (lumbar + h_seam if abs(nx) < 0.55 else 0.0)
            ring.append(Vector((nx * hw, y_c + eff_dy, zb)))
        for nx, dy in br_spec:
            ring.append(Vector((nx * hw, y_c + dy * th_w, zb)))
        back_rings.append(ring)

    def back_mat_fn(i: int, j: int, f: bmesh.types.BMFace) -> int:
        # Rear molded plastic shell (j >= n_bf) vs matte-leather front & bolsters!
        return M_PLAST if (j >= n_bf and 1 <= i <= len(back_zs) - 3) else M_LEATH

    dsh.add_loft(bm, uv_layer, back_rings, mat_idx=M_LEATH, cap_start=True, cap_end=True,
                 face_mat_fn=back_mat_fn, uv_scale=2.8)

    # === 4. SEPARATE ADJUSTABLE PADDED HEADREST (265x155x105 mm, z = 1.025 .. 1.185 m) + TWIN CHROME POSTS! ===
    y_crown = 0.130 + (1.005 - 0.420) * math.tan(recline_rad)  # ~ +0.244 m
    # Twin vertical chrome steel headrest posts (R=6.5 mm, spaced +/-68 mm) + plastic shoulder grommets!
    for sx in (-0.068, 0.068):
        p_bot_post = Vector((sx, y_crown + 0.010, 0.975))
        p_top_post = Vector((sx, y_crown + 0.015, 1.055))
        add_tube_along(bm, uv_layer, [p_bot_post, p_top_post], rad=0.0065, n_seg=14, mat_idx=M_CHROME)
        # Recessed matte-black plastic shoulder grommet collar at z=0.998..1.009
        gr = [
            [Vector((sx + rad * math.cos(2 * math.pi * j / 14), y_crown + 0.011 + rad * math.sin(2 * math.pi * j / 14), z))
             for j in range(14)]
            for z, rad in ((0.994, 0.0135), (1.008, 0.0130), (1.010, 0.0085))
        ]
        dsh.add_loft(bm, uv_layer, gr, mat_idx=M_PLAST, cap_start=True, cap_end=True)

    # Softly rounded matte-leather headrest cushion (265 W x 155 H x 105 D mm, z = 1.025 .. 1.185 m!)
    hr_zs = [1.025, 1.038, 1.068, 1.105, 1.142, 1.170, 1.185]
    n_hr = 24
    hr_rings = []
    for zh in hr_zs:
        t_h = (zh - 1.025) / (1.185 - 1.025)
        bulge = math.sin(max(0.06, min(0.94, t_h)) * math.pi) ** 0.42
        hx = 0.1325 * bulge * (1.0 - 0.08 * t_h)
        hy = 0.0525 * bulge
        yc_h = y_crown + 0.005 + (zh - 1.025) * 0.14  # gentle ergonomic forward-tilted headrest!
        pts = rounded_rect_ring(n_hr, max(0.025, hx), max(0.016, hy), min(0.028, hx * 0.5))
        hr_rings.append([Vector((px, yc_h + py, zh)) for (px, py) in pts])
    dsh.add_loft(bm, uv_layer, hr_rings, mat_idx=M_LEATH, cap_start=True, cap_end=True, uv_scale=3.2)

    # === 5. RIGHT-HIP SEATBELT BUCKLE RECEIVER (x_loc ~ -0.260 -> World X ~ +0.500 m, World Z ~ +0.94 m) ===
    # Flexible black webbing stalk rising from right pan side + molded black buckle head + unlit crimson button!
    stalk_pts = [
        Vector((-0.215, 0.085, 0.315)),
        Vector((-0.252, 0.072, 0.355)),
        Vector((-0.262, 0.048, 0.400)),
    ]
    add_tube_along(bm, uv_layer, stalk_pts, rad=0.0080, n_seg=10, mat_idx=M_PLAST)
    # Molded black buckle housing (22 x 44 x 52 mm angled up-forward at right hip!)
    bc = Vector((-0.262, 0.042, 0.418))
    b_c8 = [
        bc + Vector((-0.012, -0.020, -0.024)), bc + Vector((0.012, -0.020, -0.024)),
        bc + Vector((0.012,  0.022, -0.024)), bc + Vector((-0.012,  0.022, -0.024)),
        bc + Vector((-0.011, -0.028,  0.028)), bc + Vector((0.011, -0.028,  0.028)),
        bc + Vector((0.011,  0.014,  0.028)), bc + Vector((-0.011,  0.014,  0.028)),
    ]
    dsh.add_beveled_box(bm, uv_layer, b_c8, 0.003, 1, M_PLAST, uv_scale=4.0)
    # Unlit crimson push-release button on top of buckle (MAT_Switch_Red_Unlit, Emission = 0.0!)
    rc = bc + Vector((0.0, -0.007, 0.028))
    r_c8 = [
        rc + Vector((-0.008, -0.014, -0.004)), rc + Vector((0.008, -0.014, -0.004)),
        rc + Vector((0.008,  0.014, -0.004)), rc + Vector((-0.008,  0.014, -0.004)),
        rc + Vector((-0.007, -0.013,  0.006)), rc + Vector((0.007, -0.013,  0.006)),
        rc + Vector((0.007,  0.013,  0.006)), rc + Vector((-0.007,  0.013,  0.006)),
    ]
    dsh.add_beveled_box(bm, uv_layer, r_c8, 0.0015, 1, M_RED, uv_scale=4.0)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)

    old = bpy.data.objects.get("M4_Driver_Seat")
    if old is not None:
        om = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if om and om.users == 0 and isinstance(om, bpy.types.Mesh):
            bpy.data.meshes.remove(om)

    mesh = bpy.data.meshes.new("M4_Driver_Seat_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in slot_mats:
        mesh.materials.append(m)

    seat = bpy.data.objects.new("M4_Driver_Seat", mesh)
    col.objects.link(seat)
    seat.location = SEAT_ORIGIN
    seat.rotation_mode = "XYZ"
    seat.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    seat.scale = Vector((1.0, 1.0, 1.0))

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    seat.select_set(True)
    bpy.context.view_layer.objects.active = seat
    mod = seat.modifiers.new(name="WeightedNormal", type="WEIGHTED_NORMAL")
    mod.mode = "FACE_AREA"
    mod.weight = 50
    mod.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=mod.name)

    tris = sum(len(p.vertices) - 2 for p in seat.data.polygons)
    pts_w = [seat.matrix_world @ v.co for v in seat.data.vertices]
    print(f"  Built M4_Driver_Seat: {tris} tris, non_manifold={nm}, loc={tuple(round(v,4) for v in seat.location)}")
    print(f"    Bounds: X=[{min(p.x for p in pts_w):+.4f},{max(p.x for p in pts_w):+.4f}], Y=[{min(p.y for p in pts_w):+.4f},{max(p.y for p in pts_w):+.4f}], Z=[{min(p.z for p in pts_w):+.4f},{max(p.z for p in pts_w):+.4f}]")
    assert nm == 0, f"M4_Driver_Seat has {nm} non-manifold edges!"
    assert tris <= 9450
    return seat


if __name__ == "__main__":
    build_driver_seat()
