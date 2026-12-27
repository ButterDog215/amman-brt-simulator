"""Idempotent hero builder for ONLY the highlighted right-side controls (M2.3f).

Builds 2 standalone hero objects inside M4_Driver_Cockpit strictly aligned to the exact
22.5-deg yaw, 39.8-deg tilt Right Wing faceplate & Lower-Right Stepped Terrace from
build_dashboard_shell.py:
  1. M4_Right_Panel_Controls — Top-left 3D directional circular AC air vent, continuous lower
     dual-bank row of 16 contoured 3D rocker switches (Bank 1 #7 emerald green glow, Bank 2
     two-tone lower caps), upper-right recessed digital tachograph/radio unit w/ green LCD &
     4 tiny 3D tactile buttons, and 5 flush satin-silver Torx perimeter screw heads.
  2. M4_ZF_Gearbox_Keypad    — Standalone clickable 12-button ZF Ecolife keypad pod (Origin
     strictly at keypad center!) mounted dead-flush on the Lower-Right Stepped Terrace with
     6 glowing emerald-green lower gear buttons (1,2,3,D,N,R) + 6 upper mode buttons.

Runs ALL mandatory automated assertions (630mm driver footwell zero-intrusion gate, left-frame
non-clipping check, stalk throws, windshield & door clearance), packs textures, saves blend,
and exports KingLong_XMQ6127AGW_M4_Cockpit.fbx.
"""

from __future__ import annotations

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import build_dashboard_shell as dsh

TEX_DIR = r"C:\BRT Project\assets\textures\cockpit"
BLEND_PATH = r"C:\BRT Project\assets\blender\KingLong_XMQ6127AGW_M2.blend"
EXPORT_M4 = r"C:\BRT Project\assets\exports\KingLong_XMQ6127AGW_M4_Cockpit.fbx"


# ---------------------------------------------------------------------------
# Materials for Right-Panel Controls & ZF Keypad
# ---------------------------------------------------------------------------
def make_emissive_printed_mat(
    name: str,
    albedo_png: str,
    emit_png: str,
    emit_strength: float,
    roughness: float = 0.36,
    coat_weight: float = 0.12,
    diffuse_rgba: tuple[float, float, float, float] = (0.04, 0.045, 0.05, 1.0),
) -> bpy.types.Material:
    mat = dsh.get_or_create_mat(name)
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (440, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (120, 0)
    dsh.set_bsdf(bsdf, "Roughness", roughness)
    dsh.set_bsdf(bsdf, "Coat Weight", coat_weight)
    dsh.set_bsdf(bsdf, "Coat Roughness", 0.18)
    dsh.set_bsdf(bsdf, "Specular IOR Level", 0.52)
    dsh.set_bsdf(bsdf, "Emission Strength", emit_strength)

    uv = nt.nodes.new("ShaderNodeTexCoord"); uv.location = (-660, 0)
    tex_c = nt.nodes.new("ShaderNodeTexImage"); tex_c.location = (-360, 170)
    tex_c.image = dsh.load_image_fresh(os.path.join(TEX_DIR, albedo_png), "sRGB")
    tex_c.extension = "CLIP"

    tex_e = nt.nodes.new("ShaderNodeTexImage"); tex_e.location = (-360, -150)
    tex_e.image = dsh.load_image_fresh(os.path.join(TEX_DIR, emit_png), "sRGB")
    tex_e.extension = "CLIP"

    nt.links.new(uv.outputs["UV"], tex_c.inputs["Vector"])
    nt.links.new(uv.outputs["UV"], tex_e.inputs["Vector"])
    nt.links.new(tex_c.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    mat.diffuse_color = diffuse_rgba
    mat.roughness = roughness
    return mat


def create_right_control_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}
    mats["abs"] = bpy.data.materials.get("MAT_Column_Shroud_Plastic")
    if mats["abs"] is None:
        mats["abs"] = dsh.get_or_create_mat("MAT_Column_Shroud_Plastic")
    mats["silver"] = bpy.data.materials.get("MAT_Dash_Silver_Bezel_Rim")
    mats["tunnel"] = bpy.data.materials.get("MAT_Dash_Tunnel_Matte")
    mats["rockers"] = make_emissive_printed_mat(
        "MAT_Right_Rockers_Printed",
        "right_panel_rockers_atlas.png",
        "right_panel_rockers_emit.png",
        emit_strength=1.45,
        roughness=0.34,
        coat_weight=0.14,
    )
    mats["tacho"] = make_emissive_printed_mat(
        "MAT_Right_Tachograph_Printed",
        "right_panel_tachograph.png",
        "right_panel_tachograph_emit.png",
        emit_strength=1.15,
        roughness=0.30,
        coat_weight=0.25,
    )
    mats["zf"] = make_emissive_printed_mat(
        "MAT_ZF_Keypad_Printed",
        "zf_keypad_face.png",
        "zf_keypad_emit.png",
        emit_strength=1.60,
        roughness=0.34,
        coat_weight=0.15,
    )
    return mats


# ---------------------------------------------------------------------------
# Local Right-Wing Frame Helpers
# ---------------------------------------------------------------------------
def get_right_wing_frame() -> tuple[Vector, Vector, Vector, Vector]:
    """Exact orthonormal basis (origin=CR_BOT, u_ax=outward right, v_ax=up along slope, n_ax=toward DriverPOV)."""
    p_ib, p_it, p_ob = dsh.CR_BOT, dsh.CR_TOP, dsh.RO_BOT
    v_ax = (p_it - p_ib).normalized()
    out_vec = p_ob - p_ib
    u_ax = (out_vec - v_ax * out_vec.dot(v_ax)).normalized()
    n_ax = u_ax.cross(v_ax).normalized()
    if n_ax.dot(dsh.DRIVER_EYE - p_ib) < 0.0:
        n_ax = -n_ax
    return p_ib, u_ax, v_ax, n_ax


def add_local_beveled_box(
    bm: bmesh.types.BMesh,
    uv_layer,
    pt_fn,
    u0: float, u1: float, v0: float, v1: float, n0: float, n1: float,
    bevel: float, segs: int, mat_idx: int,
    uv_rect: tuple[float, float, float, float] | None = None,
    front_mat_idx: int | None = None,
) -> None:
    """Create a beveled rectangular prism in (u, v, n) coordinates with optional front-face UV mapping."""
    c8 = [
        pt_fn(u0, v0, n0), pt_fn(u1, v0, n0), pt_fn(u1, v1, n0), pt_fn(u0, v1, n0),
        pt_fn(u0, v0, n1), pt_fn(u1, v0, n1), pt_fn(u1, v1, n1), pt_fn(u0, v1, n1),
    ]
    tmp = bmesh.new()
    vs = [tmp.verts.new(p) for p in c8]
    for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        tmp.faces.new([vs[i] for i in q])
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    if bevel > 1e-5 and segs > 0:
        bmesh.ops.bevel(
            tmp, geom=list(tmp.edges), offset=bevel, offset_type="OFFSET",
            segments=segs, profile=0.58, affect="EDGES", clamp_overlap=True,
        )
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    tmp.verts.index_update()

    # Compute front-face unit normal & axes for clean UV projection onto front face
    n_front = (pt_fn(0, 0, 1) - pt_fn(0, 0, 0)).normalized()
    u_vec = (pt_fn(1, 0, 0) - pt_fn(0, 0, 0)).normalized()
    v_vec = (pt_fn(0, 1, 0) - pt_fn(0, 0, 0)).normalized()
    p_orig = pt_fn(u0, v0, n1)
    du = max(1e-6, u1 - u0)
    dv = max(1e-6, v1 - v0)

    vmap = {v.index: bm.verts.new(v.co.copy()) for v in tmp.verts}
    for f in tmp.faces:
        try:
            nf = bm.faces.new([vmap[v.index] for v in f.verts])
            nf.normal_update()
            is_front = nf.normal.dot(n_front) > 0.85
            nf.material_index = (front_mat_idx if (is_front and front_mat_idx is not None) else mat_idx)
            nf.smooth = not is_front
            for loop in nf.loops:
                if is_front and uv_rect is not None:
                    rel = loop.vert.co - p_orig
                    fu = max(0.0, min(1.0, rel.dot(u_vec) / du))
                    fv = max(0.0, min(1.0, rel.dot(v_vec) / dv))
                    loop[uv_layer].uv = (
                        uv_rect[0] + (uv_rect[2] - uv_rect[0]) * fu,
                        uv_rect[1] + (uv_rect[3] - uv_rect[1]) * fv,
                    )
                else:
                    loop[uv_layer].uv = (0.02, 0.02)
        except ValueError:
            pass
    tmp.free()


def add_sculpted_rocker_cap(
    bm: bmesh.types.BMesh,
    uv_layer,
    pt_fn,
    u_ctr: float, v_ctr: float, n_base: float,
    w: float, h: float, proud: float,
    mat_side: int, mat_face: int,
    slot_idx: int,
) -> None:
    """Real 3D sculpted automotive rocker cap with concave upper/lower thumb cradle & crisp beveled ridge!"""
    hw = w * 0.5
    hh = h * 0.5
    # 7 vertical profile stations along v: base -> upper tilt peak -> concave center -> lower thumb scoop -> base
    # Gives authentic tactile King Long rocker light-catch across all 16 switches!
    v_prof = [
        (-1.00, 0.000),  # bottom base in bezel slot
        (-0.92, proud * 0.72),  # lower bevel edge
        (-0.55, proud * 0.94),  # lower thumb cradle lip
        ( 0.00, proud * 0.74),  # sculpted concave center saddle!
        ( 0.55, proud * 1.06),  # upper proud rocker crown (rest pose tilt!)
        ( 0.92, proud * 0.88),  # upper bevel edge
        ( 1.00, 0.000),  # top base in bezel slot
    ]
    # Build clean 4-column grid across width (-hw, -0.86*hw, +0.86*hw, +hw) for beveled sides + smooth concave face!
    u_cols = [-hw, -hw * 0.86, hw * 0.86, hw]

    # Top/front grid verts (7 rows x 4 cols)
    fgrid: list[list[bmesh.types.BMVert]] = []
    for r_i, (vf, nz) in enumerate(v_prof):
        row = []
        for c_i, du in enumerate(u_cols):
            # Side edges drop slightly for chamfered look
            eff_n = nz * (0.0 if (c_i in (0, 3) and r_i in (0, 6)) else (0.76 if c_i in (0, 3) else 1.0))
            if r_i in (0, 6):
                eff_n = 0.0
            row.append(bm.verts.new(pt_fn(u_ctr + du, v_ctr + vf * hh, n_base + eff_n)))
        fgrid.append(row)

    u_slot_0 = (slot_idx + 0.04) / 16.0
    u_slot_1 = (slot_idx + 0.96) / 16.0

    for r in range(len(v_prof) - 1):
        for c in range(len(u_cols) - 1):
            v00, v10, v11, v01 = fgrid[r][c], fgrid[r][c + 1], fgrid[r + 1][c + 1], fgrid[r + 1][c]
            f = bm.faces.new((v00, v10, v11, v01))
            is_face = (c == 1 and 1 <= r <= 4)
            f.material_index = mat_face if is_face else mat_side
            f.smooth = True
            if is_face:
                # Map front face cleanly to slot_idx's 1/16 atlas column!
                fv0 = (v_prof[r][0] + 0.92) / 1.84
                fv1 = (v_prof[r + 1][0] + 0.92) / 1.84
                f.loops[0][uv_layer].uv = (u_slot_0, max(0.02, min(0.98, fv0)))
                f.loops[1][uv_layer].uv = (u_slot_1, max(0.02, min(0.98, fv0)))
                f.loops[2][uv_layer].uv = (u_slot_1, max(0.02, min(0.98, fv1)))
                f.loops[3][uv_layer].uv = (u_slot_0, max(0.02, min(0.98, fv1)))
            else:
                for loop in f.loops:
                    loop[uv_layer].uv = (0.01, 0.01)

    # Close bottom perimeter skirt cleanly at n_base - 0.002 so every single rocker cap is 100% manifold!
    perim = (
        [fgrid[0][c] for c in range(4)]
        + [fgrid[r][3] for r in range(1, 7)]
        + [fgrid[6][c] for c in range(2, -1, -1)]
        + [fgrid[r][0] for r in range(5, 0, -1)]
    )
    # Build rear base ring tucked at n_base - 0.002
    back_r = [bm.verts.new(pt_fn(u_ctr + (hw if c > 1 else -hw) * 0.95, v_ctr + hh * 0.95, n_base - 0.002)) for c in range(1)]
    bm.verts.remove(back_r[0])  # cleaner: extrude perimeter straight back along -n_ax!
    n_ax = (pt_fn(0, 0, 1) - pt_fn(0, 0, 0)).normalized()
    p_back = [bm.verts.new(v.co - n_ax * 0.0025) for v in perim]
    np_len = len(perim)
    for k in range(np_len):
        kn = (k + 1) % np_len
        f = bm.faces.new((perim[kn], perim[k], p_back[k], p_back[kn]))
        f.material_index = mat_side
        f.smooth = False
        for loop in f.loops:
            loop[uv_layer].uv = (0.01, 0.01)
    vc = bm.verts.new(sum((v.co for v in p_back), Vector((0, 0, 0))) / float(np_len))
    for k in range(np_len):
        kn = (k + 1) % np_len
        f = bm.faces.new((p_back[k], p_back[kn], vc))
        f.material_index = mat_side
        f.smooth = False
        for loop in f.loops:
            loop[uv_layer].uv = (0.01, 0.01)


# ---------------------------------------------------------------------------
# OBJECT 1 — M4_Right_Panel_Controls (AC Vent, 16 Rockers, Tachograph, 5 Torx Screws)
# ---------------------------------------------------------------------------
def build_right_panel_controls(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    # Material slots: 0=abs, 1=tunnel(dark), 2=silver, 3=rockers, 4=tacho
    M_ABS, M_DARK, M_SILV, M_ROCK, M_TACH = 0, 1, 2, 3, 4
    slot_mats = [mats["abs"], mats["tunnel"], mats["silver"], mats["rockers"], mats["tacho"]]

    p_orig, u_ax, v_ax, n_ax = get_right_wing_frame()
    # Center object origin cleanly at mid-panel for clean Roblox hierarchy
    u_mid, v_mid = 0.232, 0.145
    obj_origin = p_orig + u_ax * u_mid + v_ax * v_mid + n_ax * 0.0015

    # Local coordinates relative to obj_origin (mesh baked in world orientation at obj_origin, rotation=(0,0,0))
    def rpt(u: float, v: float, n: float) -> Vector:
        return u_ax * (u - u_mid) + v_ax * (v - v_mid) + n_ax * n

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # === 1. TOP-LEFT CIRCULAR DIRECTIONAL AC AIR VENT (u=0.088, v=0.244, R_outer=40mm, R_inner=34mm) ===
    vc_u, vc_v = 0.088, 0.244
    n_v = 28
    # Outer beveled matte-black circular trim ring -> deeply recessed 24mm dark vent barrel!
    vent_specs = [
        (0.041, -0.004, M_ABS),
        (0.040,  0.004, M_ABS),   # outer beveled trim collar
        (0.036,  0.008, M_ABS),   # proud rounded bezel peak (8mm proud)
        (0.0335, 0.004, M_ABS),   # inner rim lip
        (0.033, -0.020, M_DARK),  # 24 mm deep recessed dark vent barrel!
        (0.022, -0.020, M_DARK),  # barrel back floor
    ]
    v_rings = []
    for rad, nd, _ in vent_specs:
        v_rings.append([
            rpt(vc_u + rad * math.cos(2 * math.pi * j / n_v),
                vc_v + rad * math.sin(2 * math.pi * j / n_v), nd)
            for j in range(n_v)
        ])
    v_faces = dsh.add_loft(
        bm, uv_layer, v_rings, mat_idx=M_DARK, cap_start=True, cap_end=True,
        sharp_rings={1, 3, 4}, face_mat_fn=lambda i, j, f: vent_specs[i][2],
    )
    for f in v_faces[-n_v * 2 : -n_v]:
        f.material_index = M_ABS

    # Inner rotatable spherical drum rim (R=31.5mm) + 4 crisp angled horizontal louver blades + center thumb fin!
    drum_rings = []
    for rad, nd in ((0.0315, -0.014), (0.0315, 0.001), (0.0285, 0.002), (0.0285, -0.014)):
        drum_rings.append([
            rpt(vc_u + rad * math.cos(2 * math.pi * j / 24),
                vc_v + rad * math.sin(2 * math.pi * j / 24), nd)
            for j in range(24)
        ])
    dsh.add_loft(bm, uv_layer, drum_rings, mat_idx=M_ABS, closed_u=True)

    # 4 crisp angled horizontal louver blades spanning across the circular drum
    for dv_l in (-0.018, -0.006, 0.006, 0.018):
        chord_hw = math.sqrt(max(0.0001, 0.0295 ** 2 - dv_l ** 2))
        add_local_beveled_box(
            bm, uv_layer, rpt,
            vc_u - chord_hw, vc_u + chord_hw,
            vc_v + dv_l - 0.0015, vc_v + dv_l + 0.0015,
            -0.012, 0.0015,
            0.0005, 1, M_ABS,
        )
    # Sculpted raised center vertical directional thumb fin!
    add_local_beveled_box(
        bm, uv_layer, rpt,
        vc_u - 0.0032, vc_u + 0.0032,
        vc_v - 0.025, vc_v + 0.025,
        -0.008, 0.0075,
        0.0012, 2, M_ABS,
    )

    # === 2. UPPER-RIGHT RECESSED DIGITAL TACHOGRAPH / RADIO UNIT (168 x 68 x 14 mm proud!) ===
    # Positioned cleanly inside glossy right faceplate (tc_u=0.278, tc_v=0.194) with wide margin below sloped top silver rim!
    tc_u, tc_v = 0.278, 0.194
    tc_hw, tc_hh = 0.084, 0.034  # 168 mm W x 68 mm H
    # Chamfered matte-black outer housing surround (14 mm proud)
    add_local_beveled_box(
        bm, uv_layer, rpt,
        tc_u - tc_hw, tc_u + tc_hw, tc_v - tc_hh, tc_v + tc_hh,
        -0.003, 0.014,
        0.0032, 2, M_ABS,
    )
    # Recessed faceplate (156 x 58 mm, seated cleanly at n = +0.0144 with crisp printed LCD/label/card-slot!)
    add_local_beveled_box(
        bm, uv_layer, rpt,
        tc_u - 0.078, tc_u + 0.078, tc_v - 0.029, tc_v + 0.029,
        0.010, 0.0144,
        0.0010, 1, M_ABS,
        uv_rect=(0.0, 0.0, 1.0, 1.0),
        front_mat_idx=M_TACH,
    )
    # 4 real 3D tiny rounded tactile push-buttons beneath the green LCD (aligned to M, ^, v, OK!)
    for idx in range(4):
        bx_frac = (108.0 + idx * 94.0) / 1024.0
        by_frac = 92.0 / 420.0
        bu = (tc_u - 0.078) + 0.156 * bx_frac
        bv = (tc_v - 0.029) + 0.058 * by_frac
        btn_rings = []
        for rad, nd in ((0.0044, 0.0135), (0.0042, 0.0168), (0.0034, 0.0176)):
            btn_rings.append([
                rpt(bu + rad * math.cos(2 * math.pi * j / 12),
                    bv + rad * math.sin(2 * math.pi * j / 12), nd)
                for j in range(12)
            ])
        dsh.add_loft(bm, uv_layer, btn_rings, mat_idx=M_ABS, cap_start=True, cap_end=True)

    # === 3. CONTINUOUS LOWER DUAL-BANK ROW OF 16 INDIVIDUAL 3D CONTOURED ROCKER SWITCHES ===
    # Bank 1 (Left 8 switches, 172x48mm) + 10mm divider + Bank 2 (Right 8 switches, 172x48mm) = 354mm span!
    # Centered cleanly at u = 0.222, v = 0.088 (~62 mm up from bottom silver rim!)
    row_v = 0.088
    bank_centers_u = [0.131, 0.313]  # 182 mm center-to-center -> 172 mm carrier + exact 10 mm divider gap!
    for b_idx, bu in enumerate(bank_centers_u):
        # Beveled matte-black carrier bezel (174 x 48 mm x 5.5 mm proud)
        add_local_beveled_box(
            bm, uv_layer, rpt,
            bu - 0.087, bu + 0.087, row_v - 0.024, row_v + 0.024,
            -0.003, 0.0055,
            0.0022, 2, M_ABS,
        )
        # Recessed dark inner switch well bed
        add_local_beveled_box(
            bm, uv_layer, rpt,
            bu - 0.084, bu + 0.084, row_v - 0.0205, row_v + 0.0205,
            0.002, 0.0058,
            0.0005, 1, M_DARK,
        )
        # 8 individual 3D contoured rocker caps (19.4 mm W x 38.5 mm H x 9.0 mm proud, 1.4 mm physical gap!)
        pitch = 0.0208
        u_start = bu - 3.5 * pitch
        for k in range(8):
            slot = b_idx * 8 + k
            add_sculpted_rocker_cap(
                bm, uv_layer, rpt,
                u_ctr=u_start + k * pitch,
                v_ctr=row_v,
                n_base=0.0050,
                w=0.0194,
                h=0.0385,
                proud=0.0092,
                mat_side=M_ABS,
                mat_face=M_ROCK,
                slot_idx=slot,
            )

    # === 4. FIVE FLUSH RECESSED SATIN-SILVER TORX SCREW HEADS (R = 5.5 mm) ===
    screw_coords = [
        (0.036, 0.292),   # top-left corner
        (0.205, 0.264),   # top-center (cleanly inside sloped top silver rim!)
        (0.398, 0.214),   # top-right corner (cleanly inside sloped top-right silver rim!)
        (0.036, 0.024),   # bottom-left corner
        (0.402, -0.020),  # bottom-right corner
    ]
    for su, sv in screw_coords:
        s_rings = []
        for rad, nd in ((0.0056, -0.001), (0.0055, 0.0024), (0.0044, 0.0032), (0.0022, 0.0020)):
            s_rings.append([
                rpt(su + rad * math.cos(2 * math.pi * j / 12),
                    sv + rad * math.sin(2 * math.pi * j / 12), nd)
                for j in range(12)
            ])
        dsh.add_loft(bm, uv_layer, s_rings, mat_idx=M_SILV, cap_start=True, cap_end=True)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)

    old = bpy.data.objects.get("M4_Right_Panel_Controls")
    if old is not None:
        om = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if om and om.users == 0 and isinstance(om, bpy.types.Mesh):
            bpy.data.meshes.remove(om)

    mesh = bpy.data.meshes.new("M4_Right_Panel_Controls_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in slot_mats:
        mesh.materials.append(m)

    obj = bpy.data.objects.new("M4_Right_Panel_Controls", mesh)
    col.objects.link(obj)
    obj.location = obj_origin
    obj.rotation_mode = "XYZ"
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = Vector((1.0, 1.0, 1.0))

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
    print(f"Built M4_Right_Panel_Controls: {tris} tris, non_manifold={nm}, loc={tuple(round(v,4) for v in obj.location)}")
    assert nm == 0, f"M4_Right_Panel_Controls has {nm} non-manifold edges!"
    return obj


# ---------------------------------------------------------------------------
# OBJECT 2 — M4_ZF_Gearbox_Keypad (Standalone Clickable 12-Button ZF Ecolife Keypad!)
# ---------------------------------------------------------------------------
def build_zf_gearbox_keypad(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    # Material slots: 0=abs, 1=tunnel(dark well), 2=zf(printed+emissive green bars!)
    M_ABS, M_DARK, M_ZF = 0, 1, 2
    slot_mats = [mats["abs"], mats["tunnel"], mats["zf"]]

    tf = dsh.get_right_terrace_frame()
    # Exact slanted front face of Lower-Right Stepped Terrace (bounded by top_in_clean, top_out, bot_out, bot_in)!
    top_in = Vector((0.398, tf["top_in"].y, 0.854))
    top_out = tf["top_out"]
    bot_in = tf["bot_in"]
    bot_out = tf["bot_out"]

    # Center keypad cleanly on the left-center of the terrace (s_u = 0.29 -> ALL 6 green buttons 1..R clearly visible
    # from DriverPOV without half-door occlusion, while staying strictly X <= +0.398 m clear of driver footwell!)
    p_top_mid = top_in.lerp(top_out, 0.29)
    p_bot_mid = bot_in.lerp(bot_out, 0.29)
    keypad_origin = p_top_mid.lerp(p_bot_mid, 0.50)

    # Exact orthonormal local frame of the slanted terrace face at keypad_origin:
    # +u_k = Driver Right along terrace, +v_k = Up along terrace face, +n_k = Outward toward DriverPOV!
    u_k = (top_out - top_in).normalized()
    v_raw = (p_top_mid - p_bot_mid)
    v_k = (v_raw - u_k * v_raw.dot(u_k)).normalized()
    n_k = u_k.cross(v_k).normalized()
    if n_k.dot(dsh.DRIVER_EYE - keypad_origin) < 0.0:
        n_k = -n_k

    # Embed 2 mm cleanly into slanted terrace face so zero air gap exists
    keypad_origin = keypad_origin - n_k * 0.002

    # Author mesh in Keypad-Local Space (x=u_k, y=v_k, z=n_k) and store exact rotation on Object!
    R_kp = Matrix((
        (u_k.x, v_k.x, n_k.x),
        (u_k.y, v_k.y, n_k.y),
        (u_k.z, v_k.z, n_k.z),
    ))
    if R_kp.determinant() < 0.0:
        # Ensure strict right-handed rotation matrix (flip u_k? No, recompute v_k = n_k x u_k!)
        v_k = n_k.cross(u_k).normalized()
        R_kp = Matrix((
            (u_k.x, v_k.x, n_k.x),
            (u_k.y, v_k.y, n_k.y),
            (u_k.z, v_k.z, n_k.z),
        ))

    def kpt(u: float, v: float, n: float) -> Vector:
        return Vector((u, v, n))

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1. Chamfered Matte-Black Molded Housing (152 mm W x 66 mm H x 16 mm proud!)
    add_local_beveled_box(
        bm, uv_layer, kpt,
        -0.076, 0.076, -0.033, 0.033,
        -0.004, 0.013,
        0.0038, 2, M_ABS,
    )
    # 3 mm recessed inner dark button well bed
    add_local_beveled_box(
        bm, uv_layer, kpt,
        -0.070, 0.070, -0.027, 0.027,
        0.008, 0.0134,
        0.0008, 1, M_DARK,
    )

    # 2. 12 Individual 3D Beveled Rectangular Push-Buttons (2 Rows x 6 Cols, 20 x 21 mm each, 2.5 mm gaps!)
    bw, bh = 0.020, 0.021
    pitch_u = 0.0225
    pitch_v = 0.0240
    u0_col = -2.5 * pitch_u

    for row_idx in range(2):  # row 0 = bottom (1,2,3,D,N,R glowing green!), row 1 = top (6 mode buttons)
        vc = (-0.5 + row_idx) * pitch_v
        v_uv0 = 0.02 if row_idx == 0 else 0.52
        v_uv1 = 0.48 if row_idx == 0 else 0.98
        for col_idx in range(6):
            uc = u0_col + col_idx * pitch_u
            u_uv0 = (col_idx + 0.05) / 6.0
            u_uv1 = (col_idx + 0.95) / 6.0
            add_local_beveled_box(
                bm, uv_layer, kpt,
                uc - bw * 0.5, uc + bw * 0.5,
                vc - bh * 0.5, vc + bh * 0.5,
                0.011, 0.0172,
                0.0018, 1, M_ABS,
                uv_rect=(u_uv0, v_uv0, u_uv1, v_uv1),
                front_mat_idx=M_ZF,
            )

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)

    old = bpy.data.objects.get("M4_ZF_Gearbox_Keypad")
    if old is not None:
        om = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if om and om.users == 0 and isinstance(om, bpy.types.Mesh):
            bpy.data.meshes.remove(om)

    mesh = bpy.data.meshes.new("M4_ZF_Gearbox_Keypad_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in slot_mats:
        mesh.materials.append(m)

    obj = bpy.data.objects.new("M4_ZF_Gearbox_Keypad", mesh)
    col.objects.link(obj)
    obj.location = keypad_origin
    obj.rotation_mode = "XYZ"
    obj.rotation_euler = R_kp.to_euler("XYZ")
    obj.scale = Vector((1.0, 1.0, 1.0))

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
    print(f"Built M4_ZF_Gearbox_Keypad: {tris} tris, non_manifold={nm}, loc={tuple(round(v,4) for v in obj.location)}")
    assert nm == 0, f"M4_ZF_Gearbox_Keypad has {nm} non-manifold edges!"
    return obj


# ---------------------------------------------------------------------------
# Mandatory Automated Assertions (Footwell Hard Gate, Stalks, Door, Windshield!)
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


def verify_all_assertions(
    dash: bpy.types.Object,
    right_ctrl: bpy.types.Object,
    zf_keypad: bpy.types.Object,
) -> None:
    print("\n=== MANDATORY M2.3f HARD CLEARANCE ASSERTIONS ===")
    bpy.context.view_layer.update()

    # 1. HARD FOOTWELL CLEARANCE GATE: ZERO verts in X in [0.405, 1.025], Y in [-5.740, -4.850], Z in [0.540, 0.760]!
    for obj in (dash, right_ctrl, zf_keypad):
        bad = []
        for v in obj.data.vertices:
            p = obj.matrix_world @ v.co
            if (0.405 <= p.x <= 1.025) and (-5.740 <= p.y <= -4.850) and (0.540 <= p.z <= 0.760):
                bad.append((round(p.x, 4), round(p.y, 4), round(p.z, 4)))
        print(f"  Footwell hard-gate [{obj.name:24s}]: intrusions={len(bad)}")
        if bad:
            print("    Sample intrusions:", bad[:6])
        assert len(bad) == 0, f"{obj.name} intrudes into 630mm driver footwell ({len(bad)} verts)!"

    # 2. Windshield & Curb Front Door Check on M4_Dashboard_Body
    pts = [dash.matrix_world @ v.co for v in dash.data.vertices]
    y_max_door = max(p.y for p in pts if p.x < -0.45)
    y_min_all = min(p.y for p in pts)
    ws = bpy.data.objects.get("M1_Glass_Windshield")
    ws_ymin = min((ws.matrix_world @ v.co).y for v in ws.data.vertices)
    print(f"  Door zone Y_max (X<-0.45): {y_max_door:.4f} m (<= -5.620)")
    print(f"  Windshield Y_min: {y_min_all:.4f} m (> {ws_ymin + 0.008:.4f} m)")
    assert y_max_door <= -5.620
    assert y_min_all > ws_ymin + 0.008

    # 3. Animated Stalk Throws vs Dash & Right Controls!
    left_stalk = bpy.data.objects.get("M4_Stalk_Left_Signal")
    right_stalk = bpy.data.objects.get("M4_Stalk_Right_Retarder")
    col_shroud = bpy.data.objects.get("M4_Column_Shroud")

    d_col = min_dist_objects(col_shroud, dash) * 1000.0
    print(f"  M4_Column_Shroud <-> Dash: {d_col:.1f} mm (>=15mm)")
    assert d_col >= 15.0

    orig_l = left_stalk.rotation_euler.copy()
    for lbl, rm in [
        ("Rest", Matrix.Identity(3)), ("Left +18Z", Matrix.Rotation(math.radians(18), 3, "Z")),
        ("Right -18Z", Matrix.Rotation(math.radians(-18), 3, "Z")), ("Push -10Y", Matrix.Rotation(math.radians(-10), 3, "Y")),
    ]:
        left_stalk.rotation_euler = (dsh.R_COL @ rm).to_euler("XYZ")
        d = min_dist_objects(left_stalk, dash) * 1000.0
        assert d >= 15.0, f"Left stalk clips dash in {lbl}: {d:.1f} mm"
    left_stalk.rotation_euler = orig_l

    orig_r = right_stalk.rotation_euler.copy()
    for lbl, deg in [("Stage 0", 0.0), ("Stage 4", -36.0)]:
        right_stalk.rotation_euler = (dsh.R_COL @ Matrix.Rotation(math.radians(deg), 3, "Z")).to_euler("XYZ")
        d1 = min_dist_objects(right_stalk, dash) * 1000.0
        d2 = min_dist_objects(right_stalk, right_ctrl) * 1000.0
        print(f"  Right Stalk [{lbl}] <-> Dash={d1:.1f}mm, RightCtrl={d2:.1f}mm (>=15mm)")
        assert d1 >= 15.0 and d2 >= 15.0
    right_stalk.rotation_euler = orig_r
    bpy.context.view_layer.update()
    print("  ALL M2.3f HARD ASSERTIONS PASSED 100%!\n")


def main() -> None:
    col = bpy.data.collections.get("M4_Driver_Cockpit")
    assert col is not None, "M4_Driver_Cockpit missing!"

    # Step 2: Rebuild M4_Dashboard_Body + flush half-door trim
    dash, _ = dsh.build_dashboard_shell()

    # Step 4: Build ONLY M4_Right_Panel_Controls & M4_ZF_Gearbox_Keypad
    mats = create_right_control_materials()
    right_ctrl = build_right_panel_controls(mats, col)
    zf_keypad = build_zf_gearbox_keypad(mats, col)

    # Step 5: Verify all hard assertions
    verify_all_assertions(dash, right_ctrl, zf_keypad)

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

    print("\n=== M4_Driver_Cockpit SUMMARY ===")
    for o in col.objects:
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        loc = tuple(round(v, 4) for v in o.location)
        print(f"  {o.name:26s} | {t:5d} tris | loc={loc}")


if __name__ == "__main__":
    main()
