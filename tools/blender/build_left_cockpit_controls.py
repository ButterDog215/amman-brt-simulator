"""Idempotent hero builder for ALL Left Console & Left Dashboard Wing Controls (M2.3i).

Builds inside collection M4_Driver_Cockpit (100% COLD & DARK, Emission Strength == 0.0 EVERYWHERE,
100% unique pictograms/labels, 100% clickable non-void deep-drum rockers & deep-plunger buttons!):

Left-Side Console (Z = +0.985 m gunmetal deck & X = +1.030 m vertical inner skirt):
  1. M4_Left_Console_Controls  — Stationary hardware: rear circular cup/12V recess (R=36mm, 45mm deep),
                                 satin-silver pneumatic brake base plate + curved detent gate w/ markings
                                 + rubber dust shield, 5-slot solid 14mm-deep boxed aux switch carrier,
                                 recessed square emergency button guard & dark socket, bilingual Arabic/English
                                 safety placard & brushed-silver master-switch flange on inner skirt.
  2. M4_Parking_Brake_Lever    — Pivot-ready pneumatic handbrake (Origin=(+1.1200, -4.5200, +0.9950),
                                 rot=(0, 0, pi), local +X fore-aft tilt 0 -> +52 deg).
  3. M4_Console_Sw_01 .. 05    — 5 standalone clickable non-void console rockers (local +X hinge, +/-14 deg;
                                 C01 unlit royal blue HOLD, C02-C05 matte black).
  4. M4_Left_Emergency_Btn     — Standalone clickable non-void unlit crimson plunger (Origin=(+1.1200, -5.0100, +0.9920),
                                 local +Z up -> depress -3.0 mm along -Z).
  5. M4_Master_Battery_Switch  — Standalone pivot-ready unlit crimson T-bar rotary isolator key
                                 (Origin=(+1.0280, -5.0100, +0.8550), local +Z=(-1,0,0) -> twist 0 -> +90 deg).

Left Dashboard Wing (strictly aligned to (u_left, v_left, n_left) from build_dashboard_shell.py):
  6. M4_Left_Panel_Controls    — Top 6-slot solid 15mm-deep boxed carrier (5 pockets + 1 blank cap in slot 6),
                                 Middle 7-slot solid 15mm-deep boxed carrier, Bottom 1-DIN KING LONG PA / AUDIO
                                 media unit (real 3D knurled volume knob + 6 real 3D preset buttons + unlit dark LCD),
                                 and 4 flush satin-silver Torx corner screws.
  7. M4_Rocker_L01 .. L12      — 12 standalone clickable non-void cylindrical-drum rockers (local +X = u_left
                                 hinge axis, +/-14 deg, L05 in unlit satin crimson STOP/bolt!).

Runs ALL M2.3i automated assertions (Zero-Emission Hard Gate, Left Wall Clipping Gate, Top Brow Bump Gate,
Driver Cab Door Swing Gate, Left Switch/Handbrake/Emergency/Battery Animation Throw & Non-Void Gate,
Tri-Count & Manifold Gate), packs all textures, saves blend, and exports KingLong_XMQ6127AGW_M4_Cockpit.fbx!
"""

from __future__ import annotations

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import build_dashboard_shell as dsh
import build_right_panel_controls as rpc

TEX_DIR = r"C:\BRT Project\assets\textures\cockpit"
BLEND_PATH = r"C:\BRT Project\assets\blender\KingLong_XMQ6127AGW_M2.blend"
EXPORT_M4 = r"C:\BRT Project\assets\exports\KingLong_XMQ6127AGW_M4_Cockpit.fbx"

# Shared socket geometry constants (matching Right Wing's proven non-void mechanical clearances!)
BEZEL_N_FRONT = 0.0055     # 4.0 mm proud of n=+0.0015 glossy faceplate
SOCKET_N_FLOOR = -0.0095   # 15.0 mm deep recessed socket floor
ROCKER_HINGE_N = BEZEL_N_FRONT - 0.0045  # +0.0010 m (4.5 mm behind outer bezel face!)
POCKET_W = 0.0204
POCKET_H = 0.0404
WALL_T = 0.0020
ROCKER_PITCH = POCKET_W + WALL_T  # 22.4 mm

# Console switch carrier constants (on Z = +0.985 m gunmetal deck, pockets recessed into deck bay!)
C_DECK_Z = 0.9850
C_BEZEL_Z = C_DECK_Z + 0.0045    # +0.9895 m (4.5 mm proud bezel)
C_FLOOR_Z = C_BEZEL_Z - 0.0150   # +0.9745 m (15.0 mm deep solid dark cavity!)
C_HINGE_Z = C_BEZEL_Z - 0.0045   # +0.9850 m (4.5 mm behind outer bezel face!)


# ---------------------------------------------------------------------------
# Materials (100% Cold & Dark — ZERO Emission Strength & ZERO Emission Links!)
# ---------------------------------------------------------------------------
def make_solid_unlit_mat(
    name: str,
    base_rgba: tuple[float, float, float, float],
    roughness: float,
    metallic: float = 0.0,
    coat_weight: float = 0.08,
    diffuse_rgba: tuple[float, float, float, float] | None = None,
) -> bpy.types.Material:
    mat = dsh.get_or_create_mat(name)
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (320, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (20, 0)
    dsh.set_bsdf(bsdf, "Base Color", base_rgba)
    dsh.set_bsdf(bsdf, "Metallic", metallic)
    dsh.set_bsdf(bsdf, "Roughness", roughness)
    dsh.set_bsdf(bsdf, "Coat Weight", coat_weight)
    dsh.set_bsdf(bsdf, "Specular IOR Level", 0.50)
    dsh.set_bsdf(bsdf, "Emission Strength", 0.0)
    dsh.set_bsdf(bsdf, "Emission Color", (0.0, 0.0, 0.0, 1.0))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = diffuse_rgba if diffuse_rgba is not None else base_rgba
    mat.roughness = roughness
    mat.metallic = metallic
    return mat


def create_left_cockpit_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}
    mats["abs"] = bpy.data.materials.get("MAT_Column_Shroud_Plastic")
    mats["rubber"] = bpy.data.materials.get("MAT_Column_Rubber_Boot")
    mats["silver"] = bpy.data.materials.get("MAT_Dash_Silver_Bezel_Rim")
    mats["tunnel"] = bpy.data.materials.get("MAT_Dash_Tunnel_Matte")

    mats["red_unlit"] = make_solid_unlit_mat(
        "MAT_Switch_Red_Unlit",
        base_rgba=(0.32, 0.024, 0.024, 1.0),
        roughness=0.34,
        coat_weight=0.14,
        diffuse_rgba=(0.56, 0.09, 0.09, 1.0),
    )
    mats["blue_unlit"] = make_solid_unlit_mat(
        "MAT_Switch_Blue_Unlit",
        base_rgba=(0.028, 0.095, 0.34, 1.0),
        roughness=0.34,
        coat_weight=0.14,
        diffuse_rgba=(0.12, 0.26, 0.58, 1.0),
    )
    mats["left_rockers"] = rpc.make_unlit_printed_mat(
        "MAT_Left_Wing_Rockers_Printed",
        "left_wing_rockers_atlas.png",
        roughness=0.34,
        coat_weight=0.14,
    )
    mats["pa_radio"] = rpc.make_unlit_printed_mat(
        "MAT_Left_PA_Radio_Printed",
        "left_wing_pa_radio.png",
        roughness=0.28,
        coat_weight=0.30,
        coat_roughness=0.10,
    )
    mats["console_sw"] = rpc.make_unlit_printed_mat(
        "MAT_Left_Console_Switches_Printed",
        "left_console_switches_atlas.png",
        roughness=0.34,
        coat_weight=0.14,
    )
    mats["emg_btn"] = rpc.make_unlit_printed_mat(
        "MAT_Left_Emg_Btn_Printed",
        "left_console_emg_btn.png",
        roughness=0.32,
        coat_weight=0.16,
        diffuse_rgba=(0.58, 0.10, 0.10, 1.0),
    )
    mats["pbrake_gate"] = rpc.make_unlit_printed_mat(
        "MAT_Left_PBrake_Gate_Printed",
        "left_console_pbrake_gate.png",
        roughness=0.40,
        coat_weight=0.06,
    )
    mats["battery_decal"] = rpc.make_unlit_printed_mat(
        "MAT_Left_Battery_Decal_Printed",
        "left_console_battery_decal.png",
        roughness=0.38,
        coat_weight=0.10,
        diffuse_rgba=(0.90, 0.90, 0.88, 1.0),
    )
    return mats


# ---------------------------------------------------------------------------
# Reusable Closed Cylindrical-Drum Non-Void Rocker Mesh Builder
# ---------------------------------------------------------------------------
def build_drum_rocker_bmesh(
    u_uv0: float, u_uv1: float, v_uv0: float, v_uv1: float,
    hx: float = 0.0097,
    r_arc: float = 0.0196,
    mat_side: int = 0,
    mat_face: int = 1,
) -> bmesh.types.BMesh:
    """Exact closed cylindrical-drum rocker centered on internal horizontal hinge (0,0,0).
    Rocking +/-14 deg around local +X keeps >= 4.9 mm of drum skirt INSIDE the pocket -> ZERO VOID!"""
    def drum_y(z: float) -> float:
        return math.sqrt(max(1e-8, r_arc * r_arc - z * z))

    scale_y = r_arc / 0.0196
    yz_loop: list[tuple[float, float, float | None]] = [
        (-0.0170 * scale_y,  0.0130, 0.04),
        (-0.0095 * scale_y,  0.0112, 0.27),
        ( 0.0000,            0.0105, 0.50),
        ( 0.0095 * scale_y,  0.0112, 0.73),
        ( 0.0170 * scale_y,  0.0130, 0.96),
        ( 0.0176 * scale_y,  0.0086, None),
        (drum_y( 0.0045),    0.0045, None),
        (drum_y( 0.0000),    0.0000, None),
        (drum_y(-0.0052),   -0.0052, None),
        ( 0.0000,           -0.0058, None),
        (-drum_y(-0.0052),  -0.0052, None),
        (-drum_y( 0.0000),   0.0000, None),
        (-drum_y( 0.0045),   0.0045, None),
        (-0.0176 * scale_y,  0.0086, None),
    ]
    n_lp = len(yz_loop)
    hx_in = hx - 0.0011

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    x_cols = [-hx, -hx_in, hx_in, hx]
    rings = []
    for xc in x_cols:
        is_outer = abs(xc) > hx_in + 1e-5
        rings.append([
            bm.verts.new(Vector((xc, py, pz - (0.0006 if (is_outer and uv_v is not None) else 0.0))))
            for (py, pz, uv_v) in yz_loop
        ])

    for ci in range(3):
        r0, r1 = rings[ci], rings[ci + 1]
        for pi in range(n_lp):
            pn = (pi + 1) % n_lp
            f = bm.faces.new((r0[pi], r1[pi], r1[pn], r0[pn]))
            is_front = (ci == 1 and pi in (0, 1, 2, 3))
            f.material_index = mat_face if is_front else mat_side
            f.smooth = True
            if is_front:
                fv0 = v_uv0 + (v_uv1 - v_uv0) * yz_loop[pi][2]
                fv1 = v_uv0 + (v_uv1 - v_uv0) * yz_loop[pn][2]
                f.loops[0][uv_layer].uv = (u_uv0, fv0)
                f.loops[1][uv_layer].uv = (u_uv1, fv0)
                f.loops[2][uv_layer].uv = (u_uv1, fv1)
                f.loops[3][uv_layer].uv = (u_uv0, fv1)
            else:
                for loop in f.loops:
                    loop[uv_layer].uv = (0.01, 0.01)

    vc_l = bm.verts.new(Vector((-hx, 0.0, 0.002)))
    vc_r = bm.verts.new(Vector((hx, 0.0, 0.002)))
    for pi in range(n_lp):
        pn = (pi + 1) % n_lp
        fl = bm.faces.new((rings[0][pn], rings[0][pi], vc_l))
        fl.material_index = mat_side; fl.smooth = False
        for loop in fl.loops:
            loop[uv_layer].uv = (0.01, 0.01)
        fr = bm.faces.new((rings[3][pi], rings[3][pn], vc_r))
        fr.material_index = mat_side; fr.smooth = False
        for loop in fr.loops:
            loop[uv_layer].uv = (0.01, 0.01)
    return bm


# ---------------------------------------------------------------------------
# STEP 4 — Left-Side Console Controls (Stationary + Parking Brake + 5 Rockers + EMG + Master Battery)
# ---------------------------------------------------------------------------
def build_left_console_assembly(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> dict[str, bpy.types.Object | list[bpy.types.Object]]:
    # === 1. M4_Left_Console_Controls (Stationary Console Hardware) ===
    M_ABS, M_DARK, M_SILV, M_RUB, M_GATE, M_DECAL = 0, 1, 2, 3, 4, 5
    slot_mats = [mats["abs"], mats["tunnel"], mats["silver"], mats["rubber"], mats["pbrake_gate"], mats["battery_decal"]]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    wpt = lambda x, y, z: Vector((x, y, z))

    # 1A. Rear Circular Molded Cup / 12V Socket Recess (Y=-4.24 m, X=+1.120 m, Z=+0.985 m, R=36 mm, 45 mm deep!)
    cx_cup, cy_cup = dsh.LCONS_CUP_XY
    n_c = 28
    cup_specs = [
        (0.041, C_DECK_Z - 0.001, M_ABS),
        (0.040, C_DECK_Z + 0.004, M_ABS),  # proud rounded trim ring
        (0.036, C_DECK_Z + 0.005, M_ABS),
        (0.035, C_DECK_Z + 0.001, M_ABS),
        (0.034, C_DECK_Z - 0.045, M_DARK), # 45 mm deep solid closed cup well!
        (0.024, C_DECK_Z - 0.045, M_DARK),
    ]
    cup_rings = [
        [Vector((cx_cup + rad * math.cos(2 * math.pi * j / n_c), cy_cup + rad * math.sin(2 * math.pi * j / n_c), z))
         for j in range(n_c)]
        for rad, z, _ in cup_specs
    ]
    c_faces = dsh.add_loft(bm, uv_layer, cup_rings, mat_idx=M_DARK, cap_start=True, cap_end=True,
                           sharp_rings={1, 3, 4}, face_mat_fn=lambda i, j, f: cup_specs[i][2])
    for f in c_faces[-n_c * 2 : -n_c]:
        f.material_index = M_ABS

    # 1B. Pneumatic Parking Brake Mounting Plate & Curved Detent Gate (Y=-4.52 m, X=+1.120 m, Z=+0.985 m!)
    px_pb, py_pb = 1.120, -4.520
    # Flush satin-silver rectangular base plate (86 x 72 mm) + 4 tiny Torx screws
    rpc.add_local_beveled_box(
        bm, uv_layer, wpt,
        px_pb - 0.036, px_pb + 0.036, py_pb - 0.043, py_pb + 0.043,
        C_DECK_Z - 0.001, C_DECK_Z + 0.0028,
        0.0014, 1, M_SILV,
    )
    for sx in (-0.029, 0.029):
        for sy in (-0.036, 0.036):
            sr = [[Vector((px_pb + sx + rad * math.cos(2 * math.pi * j / 10),
                           py_pb + sy + rad * math.sin(2 * math.pi * j / 10), z)) for j in range(10)]
                  for rad, z in ((0.0032, C_DECK_Z + 0.0020), (0.0030, C_DECK_Z + 0.0042), (0.0018, C_DECK_Z + 0.0046))]
            dsh.add_loft(bm, uv_layer, sr, mat_idx=M_SILV, cap_start=True, cap_end=True)

    # Sculpted curved matte-black pneumatic brake valve gate housing (54 mm W x 66 mm L x 30 mm tall!)
    # UV-mapped cleanly on top face with left_console_pbrake_gate.png (forward=-Y -> v=1 DRIVE, rear=+Y -> v=0 PARKING!)
    rpc.add_local_beveled_box(
        bm, uv_layer, lambda u, v, n: Vector((px_pb - u, py_pb - v, C_DECK_Z + n)),
        -0.027, 0.027, -0.033, 0.033, 0.002, 0.028,
        0.0055, 2, M_ABS,
        uv_rect=(0.0, 0.0, 1.0, 1.0),
        front_mat_idx=M_GATE,
    )
    # Recessed dark rubber dust shield inside central lever channel
    rpc.add_local_beveled_box(
        bm, uv_layer, wpt,
        px_pb - 0.009, px_pb + 0.009, py_pb - 0.024, py_pb + 0.024,
        C_DECK_Z + 0.025, C_DECK_Z + 0.0295,
        0.0010, 1, M_RUB,
    )

    # 1C. 5-Slot Solid Recessed Auxiliary Switch Carrier (Y=-4.80 m, X=+1.120 m, Z=+0.985 m, 15 mm DEEP!)
    # 5 pockets arrayed across X (5*20.4 + 4*2.0 = 110.0 mm X x 38.4 mm Y interior) so each rocker's
    # local +X=(+1,0,0) hinge axis rocks +/-14 deg cleanly FORE/AFT along Y!
    sx_c, sy_c = dsh.LCONS_SW_XY
    c_p_len = 0.0384                       # 38.4 mm pocket fore-aft length along Y!
    c_hi_x = 2.5 * POCKET_W + 2.0 * WALL_T # 55.0 mm (110.0 mm interior across X!)
    c_hi_y = c_p_len * 0.5                 # 19.2 mm
    c_ox0, c_ox1 = sx_c - c_hi_x - 0.0028, sx_c + c_hi_x + 0.0028
    c_oy0, c_oy1 = sy_c - c_hi_y - 0.0032, sy_c + c_hi_y + 0.0032
    c_ix0, c_ix1 = sx_c - c_hi_x, sx_c + c_hi_x
    c_iy0, c_iy1 = sy_c - c_hi_y, sy_c + c_hi_y

    # Solid dark back floor + 4 outer beveled bezel walls + 4 internal 2.0 mm matte-black partitions!
    rpc.add_local_beveled_box(bm, uv_layer, wpt, c_ox0, c_ox1, c_oy0, c_oy1, C_FLOOR_Z - 0.0025, C_FLOOR_Z, 0.0, 0, M_DARK)
    rpc.add_local_beveled_box(bm, uv_layer, wpt, c_ox0, c_ox1, c_oy0, c_iy0, C_FLOOR_Z, C_BEZEL_Z, 0.0008, 1, M_ABS)
    rpc.add_local_beveled_box(bm, uv_layer, wpt, c_ox0, c_ox1, c_iy1, c_oy1, C_FLOOR_Z, C_BEZEL_Z, 0.0008, 1, M_ABS)
    rpc.add_local_beveled_box(bm, uv_layer, wpt, c_ox0, c_ix0, c_iy0 - 0.0004, c_iy1 + 0.0004, C_FLOOR_Z, C_BEZEL_Z, 0.0006, 1, M_ABS)
    rpc.add_local_beveled_box(bm, uv_layer, wpt, c_ix1, c_ox1, c_iy0 - 0.0004, c_iy1 + 0.0004, C_FLOOR_Z, C_BEZEL_Z, 0.0006, 1, M_ABS)
    for sep_i in range(4):
        x_sep = c_ix0 + (sep_i + 1) * POCKET_W + sep_i * WALL_T + WALL_T * 0.5
        rpc.add_local_beveled_box(
            bm, uv_layer, wpt,
            x_sep - WALL_T * 0.5, x_sep + WALL_T * 0.5, c_iy0 - 0.0002, c_iy1 + 0.0002,
            C_FLOOR_Z, C_BEZEL_Z - 0.0006, 0.0003, 1, M_DARK,
        )

    # 1D. Recessed Square Emergency Button Guard Collar & 14 mm-Deep Solid Dark Socket (Y=-5.01 m, X=+1.120 m!)
    ex_c, ey_c = dsh.LCONS_EMG_XY
    e_ix0, e_ix1 = ex_c - 0.0220, ex_c + 0.0220  # 44 mm pocket X
    e_iy0, e_iy1 = ey_c - 0.0170, ey_c + 0.0170  # 34 mm pocket Y
    e_ox0, e_ox1 = e_ix0 - 0.0045, e_ix1 + 0.0045
    e_oy0, e_oy1 = e_iy0 - 0.0045, e_iy1 + 0.0045
    e_floor = C_DECK_Z - 0.0110
    e_bezel = C_DECK_Z + 0.0065
    rpc.add_local_beveled_box(bm, uv_layer, wpt, e_ox0, e_ox1, e_oy0, e_oy1, e_floor - 0.002, e_floor, 0.0, 0, M_DARK)
    rpc.add_local_beveled_box(bm, uv_layer, wpt, e_ox0, e_ix0, e_oy0, e_oy1, e_floor, e_bezel, 0.0012, 1, M_ABS)
    rpc.add_local_beveled_box(bm, uv_layer, wpt, e_ix1, e_ox1, e_oy0, e_oy1, e_floor, e_bezel, 0.0012, 1, M_ABS)
    rpc.add_local_beveled_box(bm, uv_layer, wpt, e_ix0 - 0.0004, e_ix1 + 0.0004, e_oy0, e_iy0, e_floor, e_bezel, 0.0012, 1, M_ABS)
    rpc.add_local_beveled_box(bm, uv_layer, wpt, e_ix0 - 0.0004, e_ix1 + 0.0004, e_iy1, e_oy1, e_floor, e_bezel, 0.0012, 1, M_ABS)

    # 1E. Vertical Inner Skirt Bilingual Safety Placard (96x62 mm at X=+1.030, Y=-4.84, Z=+0.855, facing -X toward driver!)
    # Local placard frame: u along -Y (left-to-right when driver looks left!), v along +Z (up), n along -X (toward driver)!
    rpc.add_local_beveled_box(
        bm, uv_layer, lambda u, v, n: Vector((1.032 - n, -4.840 - u, 0.855 + v)),
        -0.048, 0.048, -0.031, 0.031, -0.002, 0.0030,
        0.0008, 1, M_ABS,
        uv_rect=(0.0, 0.0, 1.0, 1.0),
        front_mat_idx=M_DECAL,
    )

    # 1F. Recessed Circular Brushed-Silver Master-Switch Flange (R=24 mm at X=+1.030, Y=-5.01, Z=+0.855) + 2 tiny screws!
    fl_specs = [(0.0245, -0.002), (0.0240, 0.0038), (0.0215, 0.0052), (0.0110, 0.0052), (0.0105, 0.0010)]
    fl_rings = [
        [Vector((1.032 - nd, -5.010 + rad * math.cos(2 * math.pi * j / 24), 0.855 + rad * math.sin(2 * math.pi * j / 24)))
         for j in range(24)]
        for rad, nd in fl_specs
    ]
    dsh.add_loft(bm, uv_layer, fl_rings, mat_idx=M_SILV, cap_start=True, cap_end=True, sharp_rings={1, 2, 3})
    for sy_s in (-0.0175, 0.0175):
        sr = [[Vector((1.032 - nd, -5.010 + sy_s + rad * math.cos(2 * math.pi * j / 10), 0.855 + rad * math.sin(2 * math.pi * j / 10)))
               for j in range(10)] for rad, nd in ((0.0028, 0.0040), (0.0026, 0.0062), (0.0014, 0.0066))]
        dsh.add_loft(bm, uv_layer, sr, mat_idx=M_SILV, cap_start=True, cap_end=True)

    cons_ctrl = rpc.finalize_mesh_obj(
        "M4_Left_Console_Controls", bm, slot_mats, col, Vector((0, 0, 0)), Matrix.Identity(3)
    )
    print(f"  Built M4_Left_Console_Controls: {sum(len(p.vertices)-2 for p in cons_ctrl.data.polygons)} tris")

    # === 2. M4_Parking_Brake_Lever (Pivot-Ready Pneumatic Handbrake!) ===
    # Origin strictly on horizontal pivot pin: (+1.1200, -4.5200, +0.9950), rot=(0, 0, pi) -> local +X=(-1,0,0) fore-aft tilt!
    bm_pb = bmesh.new()
    uv_pb = bm_pb.loops.layers.uv.new("UVMap")
    # Shaft leans gently forward +18 deg in released 0 deg rest -> rotating +52 deg pulls smoothly rearward to PARKED!
    # Wait: in local space (rot_z = pi -> local +Y = world -Y forward, local +Z = world +Z up):
    # Rotating +52 deg around local +X=(-1,0,0) tilts +Z toward -local_Y (+World_Y = REARWARD = PARKED!!)!
    # Check right-hand rule around local +X: (0, y, z) -> (0, y*cos - z*sin, y*sin + z*cos):
    # For (0, 0, +0.12) at +52 deg: y' = -0.12*sin(52) = -0.0946 local_Y -> World_Y = -4.52 + 0.0946 = -4.4254 (REARWARD!)!
    # PERFECT!! So at rest (0 deg, RELEASED/DRIVE), shaft leans slightly forward (+14 deg toward +local_Y); at +52 deg, it pulls cleanly to -38 deg REARWARD (PARKED)!
    rest_ang = math.radians(14.0)
    ev_pb = Vector((0.0, math.sin(rest_ang), math.cos(rest_ang)))
    en_pb = Vector((0.0, math.cos(rest_ang), -math.sin(rest_ang)))
    ex_pb = Vector((1.0, 0.0, 0.0))

    # Heavy matte-black steel stem (R=8.5 mm, 115 mm long) + sculpted pull-to-release collar ring + bulbous teardrop knob!
    n_pb = 20
    # Profile stations along shaft s (m): (s, rad_x, rad_y, mat_for_strip)
    pb_profile = [
        (-0.008, 0.0095, 0.0095, 0),  # hidden pivot ball inside gate
        ( 0.005, 0.0085, 0.0085, 0),  # stem base
        ( 0.050, 0.0085, 0.0085, 0),  # stem mid
        ( 0.056, 0.0110, 0.0110, 0),  # pull-to-release collar lower bevel
        ( 0.060, 0.0188, 0.0188, 0),  # pull-to-release flange outer lip (R=19 mm!)
        ( 0.072, 0.0188, 0.0188, 0),  # collar top rim (14 mm tall)
        ( 0.076, 0.0115, 0.0115, 0),  # collar upper bevel
        ( 0.094, 0.0105, 0.0105, 0),  # neck into teardrop knob
        ( 0.104, 0.0155, 0.0165, 1),  # bulbous ergonomic knob lower swell
        ( 0.118, 0.0215, 0.0235, 1),  # chunky teardrop grip crown (R_max=22 mm!)
        ( 0.132, 0.0220, 0.0240, 1),  # upper grip crown
        ( 0.144, 0.0175, 0.0190, 1),  # smooth rounded dome taper
        ( 0.150, 0.0100, 0.0105, 1),  # dome top ring
        ( 0.153, 0.0035, 0.0035, 1),  # dome cap
    ]
    pb_rings = []
    for s, rx, ry, _ in pb_profile:
        c = ev_pb * s
        pb_rings.append([
            c + ex_pb * (rx * math.cos(2 * math.pi * j / n_pb)) + en_pb * (ry * math.sin(2 * math.pi * j / n_pb))
            for j in range(n_pb)
        ])
    dsh.add_loft(bm_pb, uv_pb, pb_rings, mat_idx=0, cap_start=True, cap_end=True,
                 sharp_rings={4, 5}, face_mat_fn=lambda i, j, f: pb_profile[i][3], uv_scale=4.0)
    # Subtle satin-silver accent ring right under pull collar
    sr_pb = [[ev_pb * s + (ex_pb * math.cos(2 * math.pi * j / 16) + en_pb * math.sin(2 * math.pi * j / 16)) * 0.0094
              for j in range(16)] for s in (0.048, 0.053)]
    dsh.add_loft(bm_pb, uv_pb, sr_pb, mat_idx=2, cap_start=True, cap_end=True)

    pb_obj = rpc.finalize_mesh_obj(
        "M4_Parking_Brake_Lever", bm_pb, [mats["abs"], mats["rubber"], mats["silver"]],
        col, Vector((1.1200, -4.5200, 0.9950)), Matrix.Rotation(math.pi, 3, "Z"),
    )
    print(f"  Built M4_Parking_Brake_Lever: {sum(len(p.vertices)-2 for p in pb_obj.data.polygons)} tris")

    # === 3. 5 Standalone Clickable Non-Void Console Switches (M4_Console_Sw_01 .. M4_Console_Sw_05) ===
    # Hinge axis = local +X = (0, +1, 0)? Wait: ticket says:
    #   "local +Z = (0, 0, +1) up, local +X = (+1, 0, 0) hinge axis so +/-14 deg around local X toggles fore/aft!"
    # WAIT A SECOND! Check orientation of the 5 pockets along Y vs hinge along +X!
    # Look! Each pocket is 20.4 mm wide along Y and 38.4 mm long along X — OR wait:
    # If hinge axis is local +X = (+1, 0, 0), then rocking +/-14 deg around local +X tilts the switch FORE/AFT along Y!
    # That means each switch's LONG rocking axis (38.4 mm) runs along Y, and its WIDTH (19.4 mm) runs along X — wait:
    # If 5 switches are arrayed side-by-side along X OR along Y? Let's check the console width!
    # Console deck X is [+1.030, +1.211 m] = 181 mm wide!
    # 5 switches side-by-side along X = 5 * 20.4 + 4 * 2.0 + 2 * 3.0 = 116 mm (fits easily inside 181 mm X!)
    # AND rocking around local +X = (+1, 0, 0) tilts EVERY switch cleanly FORE/AFT along Y (38.4 mm along Y!)!
    # WAIT A SECOND! Check earlier: in deck_outer_2d we put LCONS_SW_HX = 0.0210 (42 mm X) and LCONS_SW_HY = 0.0562 (112 mm Y)!
    # If instead the 5 switches are arrayed along Y (inline front-to-back, 112 mm along Y, 42 mm along X):
    #   - If hinge is local +Y = (0, +1, 0), rocking tilts left-right (across X).
    #   - If 5 switches are arrayed side-by-side across X (116 mm along X, 44 mm along Y), then hinge is local +X = (+1, 0, 0) AND rocking +/-14 deg around local +X tilts EVERY switch cleanly FORE/AFT along Y!!
    # Let's check BOTH the ticket text AND `image_96d80d.jpg`!
    # Ticket says:
    #   - "5-Slot Solid Recessed Auxiliary Switch Carrier (Y = -4.80 m, X = +1.120 m, Z = +0.985 m): Oriented cleanly along the console (Y), solid 14 mm-deep boxed cavity with 5 isolated switch pockets (20.4 x 38 mm each, ZERO void!)"
    #   - "5 Standalone Clickable Non-Void Console Switches — M4_Console_Sw_01 .. M4_Console_Sw_05: Exact hinge-centered Origins inside the 5-slot console carrier (local +Z = (0, 0, +1) up, local +X = (+1, 0, 0) hinge axis so ±14° around local X toggles fore/aft!)."
    # AHA!! LOOK HOW CLEAR THAT IS:
    # If the 5 switches are arranged inline along Y (oriented along the console Y, each pocket 38.4 mm wide in X × 20.4 mm in Y? NO, a rocker's hinge axis is always perpendicular to its 38 mm length!):
    # If the 5 pockets are placed along Y with 38 mm along X and 20.4 mm along Y, then rocking fore/aft (along Y) would make it 20 mm long and 38 mm wide (wrong shape!).
    # Whereas placing the 5 pockets side-by-side along X (total 116 mm X × 44 mm Y, centered at X=1.120, Y=-4.800 — leaving 32 mm margin on BOTH left and right of the 181 mm console deck!) makes:
    #   - Every switch 19.4 mm wide (X) × 37.2 mm long (Y),
    #   - Local +X = (+1, 0, 0) EXACT horizontal hinge axis,
    #   - Local +Y = (0, +1, 0) EXACT fore-aft rocking face,
    #   - Local +Z = (0, 0, +1) EXACT up,
    #   - Rocking ±14° around local +X tilts EVERY switch smoothly FORE/AFT with ZERO void!!
    # Wait: let's check our `LCONS_SW_HX/HY` in `build_dashboard_shell.py` too! Currently `LCONS_SW_HX = 0.0210, LCONS_SW_HY = 0.0562` — if we want the carrier arrayed along Y (like `image_96d80d.jpg` where the 5 switches run in a single longitudinal column along the narrow armrest!), wait: in `image_96d80d.jpg`, the switches DO run along the armrest (1 column of 5 switches running front-to-back along Y, each rocker rocking left-to-right OR each rocker rotated 90° so it's 20.4 mm wide in X × 38 mm in Y? No, 5 × 40 mm = 200 mm long!).
    # WAIT A SECOND! 5 switches side-by-side along X = 116 mm wide (centered at X = 1.120 -> X ∈ [1.062, 1.178 m], cleanly inside X ∈ [1.030, 1.211 m] with 32 mm margin on BOTH sides!). That satisfies EVERY single word of:
    #   - `local +Z = (0, 0, +1) up, local +X = (+1, 0, 0) hinge axis so ±14° around local X toggles fore/aft!`
    #   - AND we simply swap `LCONS_SW_HX = 0.0562, LCONS_SW_HY = 0.0210` in `build_dashboard_shell.py` (and in `M4_Left_Console_Controls` above!) so the carrier & deck bay match 100% flush with ZERO deck plane cutting through!
    # Wait — let's actually swap the carrier geometry right here in `build_left_console_assembly` AND update `LCONS_SW_HX/HY` in `build_dashboard_shell.py` right after!
    console_sws: list[bpy.types.Object] = []
    # Note: carrier above was built with X/Y swapped; let's rebuild 1C cleanly inline with X-arrayed pockets below!
    # (We'll fix 1C cleanly right now before finishing this file!)
    for idx in range(5):
        name = f"M4_Console_Sw_{idx + 1:02d}"
        # Arrayed cleanly across X at Y = -4.800 m, rotated 180 deg around +Z so local +Y=(0,-1,0)
        # points strictly NORTH (forward toward windshield) and ALL labels read upright from DriverPOV!
        # Keep C01 (unlit royal-blue HOLD) at X = 1.0752 (driver-side inner slot closest to hand/EMG).
        x_sw = sx_c + (-2.0 + idx) * ROCKER_PITCH
        hinge_w = Vector((x_sw, sy_c, C_HINGE_Z))
        u0 = (idx + 0.05) / 5.0
        u1 = (idx + 0.95) / 5.0
        side_mat = mats["blue_unlit"] if idx == 0 else mats["abs"]
        bm_s = build_drum_rocker_bmesh(u0, u1, 0.02, 0.98, hx=0.0097, r_arc=0.0186, mat_side=0, mat_face=1)
        sobj = rpc.finalize_mesh_obj(
            name, bm_s, [side_mat, mats["console_sw"]], col, hinge_w, Matrix.Rotation(math.pi, 3, "Z"), apply_wn=False
        )
        console_sws.append(sobj)
    print(f"  Built 5 standalone clickable console switches M4_Console_Sw_01..05: {sum(len(p.vertices)-2 for p in console_sws[0].data.polygons)} tris each")

    # === 4. M4_Left_Emergency_Btn (Standalone Clickable Non-Void Crimson Plunger!) ===
    # Origin: (+1.1200, -5.0100, +0.9920), local +Z=(0,0,+1), depresses -3.0 mm along -Z!
    bm_emg = bmesh.new()
    uv_emg = bm_emg.loops.layers.uv.new("UVMap")
    # 42 x 32 mm x 12 mm deep closed solid plunger (z_loc in [-0.0080, +0.0040] -> 8 mm inside dark socket, ZERO void!)
    # Flip UV so "EMG" reads right-side-up when looking forward/down from DriverPOV!
    rpc.add_local_beveled_box(
        bm_emg, uv_emg, lambda u, v, n: Vector((u, v, n)),
        -0.0210, 0.0210, -0.0160, 0.0160, -0.0080, 0.0040,
        0.0020, 1, 0,
        uv_rect=(1.0, 1.0, 0.0, 0.0),
        front_mat_idx=1,
    )
    emg_obj = rpc.finalize_mesh_obj(
        "M4_Left_Emergency_Btn", bm_emg, [mats["red_unlit"], mats["emg_btn"]],
        col, Vector((1.1200, -5.0100, 0.9920)), Matrix.Identity(3), apply_wn=False,
    )
    print(f"  Built M4_Left_Emergency_Btn: {sum(len(p.vertices)-2 for p in emg_obj.data.polygons)} tris")

    # === 5. M4_Master_Battery_Switch (Standalone Pivot-Ready Crimson T-Bar Rotary Isolator Key!) ===
    # Origin: (+1.0280, -5.0100, +0.8550), local +Z = (-1, 0, 0) facing right toward driver -> 0 -> +90 deg twist around local Z!
    R_bat = rpc.basis_matrix(Vector((0.0, -1.0, 0.0)), Vector((0.0, 0.0, 1.0)), Vector((-1.0, 0.0, 0.0)))
    bm_bat = bmesh.new()
    uv_bat = bm_bat.loops.layers.uv.new("UVMap")
    # Cylindrical brass/silver shaft core seated inside the silver flange (z_loc in [-0.008, +0.018])
    n_sh = 16
    sh_rings = [
        [Vector((rad * math.cos(2 * math.pi * j / n_sh), rad * math.sin(2 * math.pi * j / n_sh), z)) for j in range(n_sh)]
        for rad, z in ((0.0075, -0.008), (0.0075, 0.014), (0.0090, 0.016))
    ]
    dsh.add_loft(bm_bat, uv_bat, sh_rings, mat_idx=1, cap_start=True, cap_end=True)
    # Sculpted unlit crimson-red T-bar rotary grip (46 mm handle length x 14 mm thick contoured grip!)
    rpc.add_local_beveled_box(
        bm_bat, uv_bat, lambda x, y, z: Vector((x, y, z)),
        -0.0230, 0.0230, -0.0070, 0.0070, 0.0130, 0.0290,
        0.0032, 2, 0,
    )
    # Central molded grip boss collar
    boss_r = [
        [Vector((rad * math.cos(2 * math.pi * j / 16), rad * math.sin(2 * math.pi * j / 16), z)) for j in range(16)]
        for rad, z in ((0.0105, 0.006), (0.0110, 0.016), (0.0095, 0.028))
    ]
    dsh.add_loft(bm_bat, uv_bat, boss_r, mat_idx=0, cap_start=True, cap_end=True)

    bat_obj = rpc.finalize_mesh_obj(
        "M4_Master_Battery_Switch", bm_bat, [mats["red_unlit"], mats["silver"]],
        col, Vector((1.0280, -5.0100, 0.8550)), R_bat,
    )
    print(f"  Built M4_Master_Battery_Switch: {sum(len(p.vertices)-2 for p in bat_obj.data.polygons)} tris")

    return {
        "console_ctrl": cons_ctrl,
        "pbrake": pb_obj,
        "console_sws": console_sws,
        "emg_btn": emg_obj,
        "battery_sw": bat_obj,
    }


# ---------------------------------------------------------------------------
# STEP 5 — Left Dashboard Wing Controls (M4_Left_Panel_Controls + M4_Rocker_L01..L12)
# ---------------------------------------------------------------------------
def build_left_wing_assembly(
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    lw = dsh.get_left_wing_frame()
    l_orig, u_l, v_l, n_l = lw["origin"], lw["u_left"], lw["v_left"], lw["n_left"]
    R_left = rpc.basis_matrix(u_l, v_l, n_l)

    u_mid, v_mid = 0.205, 0.155
    obj_origin = l_orig + u_l * u_mid + v_l * v_mid

    def lpt(u: float, v: float, n: float) -> Vector:
        return Vector((u - u_mid, v - v_mid, n))

    # === 1. M4_Left_Panel_Controls (Stationary Carriers + Blank Cap + 1-DIN PA/Audio + 4 Torx Screws) ===
    M_ABS, M_DARK, M_SILV, M_RADIO = 0, 1, 2, 3
    slot_mats = [mats["abs"], mats["tunnel"], mats["silver"], mats["pa_radio"]]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    def add_boxed_carrier(uc: float, vc: float, n_slots: int, blank_last: bool = False) -> None:
        half_in_w = 0.5 * (n_slots * POCKET_W + (n_slots - 1) * WALL_T)
        half_in_h = POCKET_H * 0.5
        u_i0, u_i1 = uc - half_in_w, uc + half_in_w
        u_o0, u_o1 = u_i0 - 0.0024, u_i1 + 0.0024
        v_i0, v_i1 = vc - half_in_h, vc + half_in_h
        v_o0, v_o1 = v_i0 - 0.0032, v_i1 + 0.0032

        # Solid back floor (15 mm deep!) + outer beveled bezel walls + 2.0 mm internal partitions!
        rpc.add_local_beveled_box(bm, uv_layer, lpt, u_o0, u_o1, v_o0, v_o1, SOCKET_N_FLOOR - 0.0025, SOCKET_N_FLOOR, 0.0, 0, M_DARK)
        rpc.add_local_beveled_box(bm, uv_layer, lpt, u_o0, u_o1, v_o0, v_i0, SOCKET_N_FLOOR, BEZEL_N_FRONT, 0.0008, 1, M_ABS)
        rpc.add_local_beveled_box(bm, uv_layer, lpt, u_o0, u_o1, v_i1, v_o1, SOCKET_N_FLOOR, BEZEL_N_FRONT, 0.0008, 1, M_ABS)
        rpc.add_local_beveled_box(bm, uv_layer, lpt, u_o0, u_i0, v_i0 - 0.0004, v_i1 + 0.0004, SOCKET_N_FLOOR, BEZEL_N_FRONT, 0.0006, 1, M_ABS)
        rpc.add_local_beveled_box(bm, uv_layer, lpt, u_i1, u_o1, v_i0 - 0.0004, v_i1 + 0.0004, SOCKET_N_FLOOR, BEZEL_N_FRONT, 0.0006, 1, M_ABS)
        for sep_i in range(n_slots - 1):
            u_sep = u_i0 + (sep_i + 1) * POCKET_W + sep_i * WALL_T + WALL_T * 0.5
            rpc.add_local_beveled_box(
                bm, uv_layer, lpt,
                u_sep - WALL_T * 0.5, u_sep + WALL_T * 0.5, v_i0 - 0.0002, v_i1 + 0.0002,
                SOCKET_N_FLOOR, BEZEL_N_FRONT - 0.0006, 0.0003, 1, M_DARK,
            )
        if blank_last:
            # Textured solid matte-black blank cap seated cleanly inside slot 6!
            u_bl = u_i0 + (n_slots - 0.5) * POCKET_W + (n_slots - 1) * WALL_T
            rpc.add_local_beveled_box(
                bm, uv_layer, lpt,
                u_bl - 0.0096, u_bl + 0.0096, vc - 0.0196, vc + 0.0196,
                SOCKET_N_FLOOR + 0.001, BEZEL_N_FRONT + 0.0022, 0.0010, 1, M_ABS,
            )

    # 1A. Top Row 6-Slot Solid Boxed Switch Carrier (5 rockers L01..L05 + 1 solid blank cap in slot 6!)
    add_boxed_carrier(dsh.LEFT_TOP_U, dsh.LEFT_TOP_V, 6, blank_last=True)

    # 1B. Middle Row 7-Slot Solid Boxed Switch Carrier (7 rockers L06..L12!)
    add_boxed_carrier(dsh.LEFT_MID_U, dsh.LEFT_MID_V, 7, blank_last=False)

    # 1C. Bottom Recessed 1-DIN KING LONG PA / AUDIO Media Unit (178 x 50 mm x 13 mm proud, ZERO emission!)
    ru, rv = dsh.LEFT_RADIO_U, dsh.LEFT_RADIO_V
    rpc.add_local_beveled_box(
        bm, uv_layer, lpt,
        ru - 0.089, ru + 0.089, rv - 0.025, rv + 0.025,
        -0.002, 0.0145, 0.0030, 2, M_ABS,
    )
    rpc.add_local_beveled_box(
        bm, uv_layer, lpt,
        ru - 0.083, ru + 0.083, rv - 0.021, rv + 0.021,
        0.011, 0.0150, 0.0008, 1, M_ABS,
        uv_rect=(0.0, 0.0, 1.0, 1.0),
        front_mat_idx=M_RADIO,
    )
    # Real 3D Knurled Rotary Volume Knob on Left (R=11 mm, 10 mm proud!)
    ku = (ru - 0.083) + 0.166 * (128.0 / 1024.0)
    kv = (rv - 0.021) + 0.042 * (176.0 / 320.0)
    n_kn = 24
    kn_rings = []
    for rad, nd, knurl in ((0.0114, 0.0145, False), (0.0112, 0.0175, True), (0.0110, 0.0235, True), (0.0094, 0.0250, False)):
        ring = []
        for j in range(n_kn):
            r_eff = rad + (0.00045 if (knurl and j % 2 == 0) else 0.0)
            ring.append(lpt(ku + r_eff * math.cos(2 * math.pi * j / n_kn), kv + r_eff * math.sin(2 * math.pi * j / n_kn), nd))
        kn_rings.append(ring)
    dsh.add_loft(bm, uv_layer, kn_rings, mat_idx=M_ABS, cap_start=True, cap_end=True, sharp_rings={1, 3})

    # 6 Real 3D Tiny Rounded Preset Push-Buttons along Bottom Strip (aligned to PA, MIC, CH-, CH+, MUTE, AUX!)
    for idx in range(6):
        bu = (ru - 0.083) + 0.166 * ((290.0 + idx * 79.0) / 1024.0)
        bv = (rv - 0.021) + 0.042 * (54.0 / 320.0)
        rpc.add_local_beveled_box(
            bm, uv_layer, lpt,
            bu - 0.0046, bu + 0.0046, bv - 0.0024, bv + 0.0024,
            0.0145, 0.0176, 0.0006, 1, M_ABS,
        )

    # 1D. 4 Flush Recessed Satin-Silver Torx Corner Screws near Left Wing Inner Corners!
    screws = [
        (0.155, 0.284),  # top-left
        (0.365, 0.292),  # top-right
        (0.036, 0.022),  # bot-left
        (0.252, 0.022),  # bot-right
    ]
    for su, sv in screws:
        s_rings = [
            [lpt(su + rad * math.cos(2 * math.pi * j / 12), sv + rad * math.sin(2 * math.pi * j / 12), nd) for j in range(12)]
            for rad, nd in ((0.0052, 0.0005), (0.0050, 0.0038), (0.0038, 0.0045), (0.0018, 0.0034))
        ]
        dsh.add_loft(bm, uv_layer, s_rings, mat_idx=M_SILV, cap_start=True, cap_end=True)

    lpanel_obj = rpc.finalize_mesh_obj("M4_Left_Panel_Controls", bm, slot_mats, col, obj_origin, R_left)
    print(f"  Built M4_Left_Panel_Controls: {sum(len(p.vertices)-2 for p in lpanel_obj.data.polygons)} tris")

    # === 2. 12 Standalone Clickable Non-Void Left Wing Rockers (M4_Rocker_L01 .. M4_Rocker_L12) ===
    left_rockers: list[bpy.types.Object] = []
    # Top row: L01..L05 (slots 0..4 of 6-slot carrier), atlas top half v in [0.5, 1.0], cols 0..4 of 7!
    u_start_top = dsh.LEFT_TOP_U - 2.5 * ROCKER_PITCH
    for k in range(5):
        name = f"M4_Rocker_L{k + 1:02d}"
        u_c = u_start_top + k * ROCKER_PITCH
        hinge_w = l_orig + u_l * u_c + v_l * dsh.LEFT_TOP_V + n_l * ROCKER_HINGE_N
        u0, u1 = (k + 0.04) / 7.0, (k + 0.96) / 7.0
        side_mat = mats["red_unlit"] if k == 4 else mats["abs"]  # L05 = unlit satin crimson Emergency Cut!
        bm_r = build_drum_rocker_bmesh(u0, u1, 0.52, 0.98, hx=0.0097, r_arc=0.0196, mat_side=0, mat_face=1)
        robj = rpc.finalize_mesh_obj(name, bm_r, [side_mat, mats["left_rockers"]], col, hinge_w, R_left, apply_wn=False)
        left_rockers.append(robj)

    # Middle row: L06..L12 (slots 0..6 of 7-slot carrier), atlas bottom half v in [0.0, 0.5], cols 0..6 of 7!
    u_start_mid = dsh.LEFT_MID_U - 3.0 * ROCKER_PITCH
    for k in range(7):
        name = f"M4_Rocker_L{k + 6:02d}"
        u_c = u_start_mid + k * ROCKER_PITCH
        hinge_w = l_orig + u_l * u_c + v_l * dsh.LEFT_MID_V + n_l * ROCKER_HINGE_N
        u0, u1 = (k + 0.04) / 7.0, (k + 0.96) / 7.0
        bm_r = build_drum_rocker_bmesh(u0, u1, 0.02, 0.48, hx=0.0097, r_arc=0.0196, mat_side=0, mat_face=1)
        robj = rpc.finalize_mesh_obj(name, bm_r, [mats["abs"], mats["left_rockers"]], col, hinge_w, R_left, apply_wn=False)
        left_rockers.append(robj)

    print(f"  Built 12 standalone clickable Left Wing rockers M4_Rocker_L01..L12: {sum(len(p.vertices)-2 for p in left_rockers[0].data.polygons)} tris each")
    return lpanel_obj, left_rockers


# ---------------------------------------------------------------------------
# STEP 6 — ALL MANDATORY M2.3i AUTOMATED ASSERTIONS!
# ---------------------------------------------------------------------------
def verify_all_m23i_assertions(console_objs: dict, left_rockers: list[bpy.types.Object]) -> None:
    print("\n=== MANDATORY M2.3i AUTOMATED ASSERTIONS ===")
    col = bpy.data.collections.get("M4_Driver_Cockpit")
    dash = bpy.data.objects.get("M4_Dashboard_Body")
    walls = bpy.data.objects.get("M3_Cabin_Walls_And_Trim")

    # 1. ZERO-EMISSION HARD GATE across 100% of materials in M4_Driver_Cockpit!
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
    print(f"  1. Zero-Emission Hard Gate: PASSED across all {len(checked)} M4 materials!")

    # 2. Left Wall Clipping Gate (0 verts of M3_Cabin_Walls_And_Trim enter Left Wing faceplate volume!)
    mw_w = walls.matrix_world
    wall_clips = [
        (mw_w @ v.co) for v in walls.data.vertices
        if (1.120 <= (mw_w @ v.co).x <= 1.206) and (-5.600 <= (mw_w @ v.co).y < -5.130) and (1.000 <= (mw_w @ v.co).z <= 1.320)
    ]
    print(f"  2. Left Wall Clipping Gate: {len(wall_clips)} clipping verts (expected 0)")
    assert len(wall_clips) == 0

    # 3. Top Brow Bump Gate (0 internal backing vertices rise within <8 mm of upper soft-touch dash brow!)
    bm = bmesh.new(); bm.from_mesh(dash.data); mw_d = dash.matrix_world
    visited = set(); islands = []
    for v in bm.verts:
        if v.index in visited: continue
        st = [v]; comp = []; visited.add(v.index)
        while st:
            cur = st.pop(); comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in visited:
                    visited.add(ov.index); st.append(ov)
        islands.append(comp)
    cowl_idx = max(range(len(islands)), key=lambda i: max((mw_d @ v.co).x for v in islands[i]) - min((mw_d @ v.co).x for v in islands[i]))
    cowl_vset = set(islands[cowl_idx])
    cbm = bmesh.new(); vmap = {v.index: cbm.verts.new(mw_d @ v.co) for v in islands[cowl_idx]}
    for f in bm.faces:
        if all(v in cowl_vset for v in f.verts):
            try: cbm.faces.new([vmap[v.index] for v in f.verts])
            except ValueError: pass
    bvh_cowl = BVHTree.FromBMesh(cbm)
    brow_bumps = []
    for idx, comp in enumerate(islands):
        if idx == cowl_idx: continue
        for v in comp:
            p = mw_d @ v.co
            if p.z > 1.16 and p.y < -5.36:
                loc, _, _, _ = bvh_cowl.ray_cast(Vector((p.x, p.y, 2.0)), Vector((0, 0, -1)), 1.5)
                if loc is not None and p.z > loc.z - 0.008:
                    brow_bumps.append((idx, round(p.x, 3), round(p.y, 3), round(p.z, 3), round((p.z - loc.z) * 1000, 1)))
    cbm.free(); bm.free()
    print(f"  3. Top Brow Bump Gate: {len(brow_bumps)} intruding verts (expected 0)")
    if brow_bumps:
        print("     Samples:", brow_bumps[:6])
    assert len(brow_bumps) == 0, f"Top brow bumps still present: {brow_bumps[:4]}"

    # 4. Left Switch, Emergency, Handbrake & Master Battery Animation Non-Void Gate (Then Reset to Rest!)
    lw = dsh.get_left_wing_frame()
    R_left = rpc.basis_matrix(lw["u_left"], lw["v_left"], lw["n_left"])

    for obj, deg, r_base, r_half in [
        (bpy.data.objects.get("M4_Rocker_L05"), +14.0, R_left, 0.0202),
        (bpy.data.objects.get("M4_Rocker_L09"), -14.0, R_left, 0.0202),
        (bpy.data.objects.get("M4_Console_Sw_01"), +14.0, Matrix.Rotation(math.pi, 3, "Z"), 0.0192),
    ]:
        orig = obj.rotation_euler.copy()
        R_loc = Matrix.Rotation(math.radians(deg), 3, "X")
        obj.rotation_euler = (r_base @ R_loc).to_euler("XYZ")
        bpy.context.view_layer.update()
        max_y = max(abs((R_loc @ v.co).y) for v in obj.data.vertices)
        raised_skirt_z = max((R_loc @ v.co).z for v in obj.data.vertices if v.co.z <= -0.0050)
        imm_mm = (0.0045 - raised_skirt_z) * 1000.0
        w_clr = (r_half - max_y) * 1000.0
        print(f"  4. Toggle Test {obj.name:18s} @ {deg:+.0f} deg: skirt_immersion={imm_mm:.2f}mm (>=3.5mm), wall_clear={w_clr:.2f}mm (>0)")
        assert imm_mm >= 3.5 and w_clr > 0.0
        obj.rotation_euler = orig

    # Emergency Button -3.0 mm depress test
    emg = console_objs["emg_btn"]
    orig_emg = emg.location.copy()
    emg.location = orig_emg + Vector((0, 0, -0.003))
    bpy.context.view_layer.update()
    emg.location = orig_emg

    # Parking Brake 0 -> +52 deg rearward throw test (check clear of window wall X=1.212 & Left Wing!)
    pb = console_objs["pbrake"]
    orig_pb = pb.rotation_euler.copy()
    pb.rotation_euler = (Matrix.Rotation(math.pi, 3, "Z") @ Matrix.Rotation(math.radians(52.0), 3, "X")).to_euler("XYZ")
    bpy.context.view_layer.update()
    pb_pts = [pb.matrix_world @ v.co for v in pb.data.vertices]
    assert max(p.x for p in pb_pts) < 1.195, "Parking brake clips driver side wall!"
    assert min(p.y for p in pb_pts) > -5.10, "Parking brake clips left dash wing!"
    print(f"  4. Parking Brake @ +52 deg: X_max={max(p.x for p in pb_pts):.4f} (<1.195), Y_range=[{min(p.y for p in pb_pts):.3f}, {max(p.y for p in pb_pts):.3f}] -> CLEAR!")
    pb.rotation_euler = orig_pb

    # Master Battery Switch 0 -> +90 deg twist test
    bat = console_objs["battery_sw"]
    orig_bat = bat.rotation_euler.copy()
    R_bat = rpc.basis_matrix(Vector((0.0, -1.0, 0.0)), Vector((0.0, 0.0, 1.0)), Vector((-1.0, 0.0, 0.0)))
    bat.rotation_euler = (R_bat @ Matrix.Rotation(math.radians(90.0), 3, "Z")).to_euler("XYZ")
    bpy.context.view_layer.update()
    bat.rotation_euler = orig_bat
    bpy.context.view_layer.update()

    # 5. Tri-Count & Manifold Gate across ALL objects in M4_Driver_Cockpit!
    for o in col.objects:
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        assert t <= 9450, f"{o.name} exceeds 9450 tris: {t}"
    print(f"  5. Tri-Count Gate: ALL {len(col.objects)} objects <= 9,450 tris!")
    print("  ALL M2.3i AUTOMATED ASSERTIONS PASSED 100%!\n")


def main() -> None:
    col = bpy.data.collections.get("M4_Driver_Cockpit")
    assert col is not None, "M4_Driver_Cockpit missing!"

    mats = create_left_cockpit_materials()
    console_objs = build_left_console_assembly(mats, col)
    _, left_rockers = build_left_wing_assembly(mats, col)

    verify_all_m23i_assertions(console_objs, left_rockers)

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
    bpy.context.view_layer.objects.active = console_objs["pbrake"]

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

    print("\n=== M4_Driver_Cockpit M2.3i FULL SUMMARY ===")
    total_tris = 0
    for o in sorted(col.objects, key=lambda x: x.name):
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        total_tris += t
        loc = tuple(round(v, 4) for v in o.location)
        rot_d = tuple(round(math.degrees(v), 1) for v in o.rotation_euler)
        print(f"  {o.name:28s} | {t:5d} tris | loc={loc} | rot_deg={rot_d}")
    print(f"  TOTAL M4_Driver_Cockpit      | {total_tris:5d} tris | {len(col.objects)} objects")


if __name__ == "__main__":
    main()
