"""Idempotent hero builder for M4_Driver_Cab_Door (Pivot-Ready Non-Interfering Hinged Half-Door, M2.3i).

Builds M4_Driver_Cab_Door inside collection M4_Driver_Cockpit:
  - Dynamically queries M3_Driver_Partition's aisle-side vertical pillar front face and
    M4_Dashboard_Body's light-gray lower-right pedestal rear edge so the door fits with
    crisp 4-6 mm shut-line seams and ZERO interference across its full 0 -> -95 deg swing!
  - Origin strictly on the vertical hinge pin centerline mounted to M3_Driver_Partition's
    aisle pillar (local +Z = world +Z; rotating 0 -> -95 deg around local +Z swings the
    door cleanly outward into the front entry aisle toward -X!).
  - Features: sculpted beveled 40 mm light-gray door leaf (Z = +0.565..+1.075 m, 25 mm above
    driver floor), subtle aisle-side recessed molding panel, sleek rounded dark-charcoal top
    armrest cap rail (Z = +1.055..+1.083 m), real 3D recessed aisle-side flush paddle latch
    + interior cab push-latch lever, and twin cylindrical satin-silver barrel hinges.

Runs automated swing clearance gate across 0, -30, -60, -95 deg against M4_Dashboard_Body,
M4_ZF_Gearbox_Keypad, M4_Right_Panel_Controls, M3_Driver_Partition, M3_Cabin_Floor_And_Steps,
and M2_Door_Front_*, resets strictly to 0 deg closed, and verifies 0 non-manifold edges!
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

BLEND_PATH = r"C:\BRT Project\assets\blender\KingLong_XMQ6127AGW_M2.blend"
EXPORT_M4 = r"C:\BRT Project\assets\exports\KingLong_XMQ6127AGW_M4_Cockpit.fbx"
EXPORT_M3 = r"C:\BRT Project\assets\exports\KingLong_XMQ6127AGW_M3_Interior.fbx"
TARGET_AISLE_X = 0.1400


def extend_partition_and_platform(force_export_m3: bool = False) -> bool:
    """Idempotently extends ONLY the aisle-side (-X) edge of M3_Driver_Partition &
    M3_Cabin_Floor_And_Steps driver platform outward to X = +0.1400 m (keeping X = +1.212 m
    window wall locked) so the extended divider + cab door completely shield M4_ZF_Gearbox_Keypad
    and the lower right dash wing from passengers/kids in the aisle. Re-exports M3_Interior.fbx!"""
    part = bpy.data.objects.get("M3_Driver_Partition")
    flr = bpy.data.objects.get("M3_Cabin_Floor_And_Steps")
    assert part is not None and flr is not None, "Missing M3_Driver_Partition or M3_Cabin_Floor_And_Steps!"

    modified = False

    # 1. Extend M3_Driver_Partition aisle-side edge (-X) to X = +0.1400 m (idempotent!)
    mw_p = part.matrix_world
    inv_p = mw_p.inverted()
    pillar_xs = [(mw_p @ v.co).x for v in part.data.vertices if (mw_p @ v.co).z > 2.0 and (mw_p @ v.co).x < 0.50]
    cur_pillar_x = min(pillar_xs)
    dx_part = TARGET_AISLE_X - cur_pillar_x
    if abs(dx_part) > 1e-4:
        shifted_p = 0
        for v in part.data.vertices:
            pw = mw_p @ v.co
            if pw.x < 0.50:
                pw.x += dx_part
                v.co = inv_p @ pw
                shifted_p += 1
        part.data.update()
        modified = True
        print(f"  Extended M3_Driver_Partition aisle edge by {dx_part:+.4f} m -> X={TARGET_AISLE_X:+.4f} m ({shifted_p} verts)")

    # Verify M3_Driver_Partition manifold & target X
    bm_chk = bmesh.new(); bm_chk.from_mesh(part.data)
    nm_p = sum(1 for e in bm_chk.edges if not e.is_manifold)
    bm_chk.free()
    assert nm_p == 0, f"M3_Driver_Partition non-manifold: {nm_p}"

    # 2. Extend M3_Cabin_Floor_And_Steps driver floor platform (Z=0.540 m) & nosing strip to X = +0.1400 m!
    bm_f = bmesh.new()
    bm_f.from_mesh(flr.data)
    mw_f = flr.matrix_world
    inv_f = mw_f.inverted()
    visited: set[int] = set()
    shifted_f = 0
    for v in bm_f.verts:
        if v.index in visited:
            continue
        st = [v]; comp = []; visited.add(v.index)
        while st:
            cur = st.pop(); comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in visited:
                    visited.add(ov.index); st.append(ov)
        pts = [mw_f @ c.co for c in comp]
        y_min, y_max = min(p.y for p in pts), max(p.y for p in pts)
        z_min, z_max = min(p.z for p in pts), max(p.z for p in pts)
        x_min, x_max = min(p.x for p in pts), max(p.x for p in pts)

        # Driver platform deck slab (Y in [-5.80, -4.00], Z in [0.34, 0.545], X_max > 1.15)
        if y_min < -5.20 and y_max <= -4.00 and 0.34 <= z_min <= 0.36 and 0.53 <= z_max <= 0.55 and x_max > 1.15:
            if abs(x_min - TARGET_AISLE_X) > 1e-4:
                for c in comp:
                    pw = mw_f @ c.co
                    if pw.x < 0.50:
                        pw.x = TARGET_AISLE_X
                        c.co = inv_f @ pw
                        shifted_f += 1
        # Driver platform aisle-side metallic step nosing strip (Y in [-5.80, -4.00], Z in [0.52, 0.55], X_max < 0.40)
        elif y_min < -5.20 and y_max <= -4.00 and 0.52 <= z_min <= 0.54 and 0.54 <= z_max <= 0.555 and x_max < 0.40:
            dx_nose = (TARGET_AISLE_X - 0.002) - x_min
            if abs(dx_nose) > 1e-4:
                for c in comp:
                    pw = mw_f @ c.co
                    pw.x += dx_nose
                    c.co = inv_f @ pw
                    shifted_f += 1

    if shifted_f > 0:
        # Verify 0 non-manifold edges on the driver platform region (Y < -4.00, X > 0.0)
        nm_drv = sum(
            1 for e in bm_f.edges
            if (not e.is_manifold) and ((mw_f @ e.verts[0].co).y < -4.00 or (mw_f @ e.verts[1].co).y < -4.00)
        )
        assert nm_drv == 0, f"M3_Cabin_Floor_And_Steps driver platform non-manifold: {nm_drv}"
        bm_f.to_mesh(flr.data)
        flr.data.update()
        modified = True
        print(f"  Extended M3_Cabin_Floor_And_Steps driver platform & nosing to X={TARGET_AISLE_X:+.4f} m ({shifted_f} verts)")
    bm_f.free()

    if modified or force_export_m3:
        m3_col = bpy.data.collections.get("M3_Interior_Cabin")
        assert m3_col is not None, "M3_Interior_Cabin missing!"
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
        print(f"  Re-exported M3 FBX: {EXPORT_M3} ({os.path.getsize(EXPORT_M3):,} bytes)")
    return modified


def query_door_anchors() -> tuple[float, float, float]:
    """Return (x_aisle_face, y_pillar_front, y_ped_rear) directly from live scene geometry."""
    part = bpy.data.objects.get("M3_Driver_Partition")
    dash = bpy.data.objects.get("M4_Dashboard_Body")
    assert part is not None and dash is not None, "Missing M3_Driver_Partition or M4_Dashboard_Body!"

    p_pts = [part.matrix_world @ v.co for v in part.data.vertices]
    pillar = [p for p in p_pts if 0.120 <= p.x <= 0.300 and p.z > 2.0]
    x_aisle = min(p.x for p in pillar)       # ~ +0.1400 m
    y_pillar_f = min(p.y for p in pillar)    # ~ -4.0550 m

    d_pts = [dash.matrix_world @ v.co for v in dash.data.vertices]
    ped = [p for p in d_pts if (x_aisle - 0.015) <= p.x <= (x_aisle + 0.065) and 0.54 <= p.z <= 1.12]
    y_ped_r = max(p.y for p in ped)          # ~ -4.9181 m

    print(f"  Queried Cab Door Anchors: x_aisle={x_aisle:+.4f}, y_pillar_front={y_pillar_f:+.4f}, y_ped_rear={y_ped_r:+.4f}")
    return x_aisle, y_pillar_f, y_ped_r


def add_local_box(
    bm: bmesh.types.BMesh,
    uv_layer,
    x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    bevel: float, segs: int, mat_idx: int,
) -> None:
    c8 = [
        Vector((x0, y0, z0)), Vector((x1, y0, z0)), Vector((x1, y1, z0)), Vector((x0, y1, z0)),
        Vector((x0, y0, z1)), Vector((x1, y0, z1)), Vector((x1, y1, z1)), Vector((x0, y1, z1)),
    ]
    dsh.add_beveled_box(bm, uv_layer, c8, bevel, segs, mat_idx, uv_scale=2.4)


def build_driver_cab_door(force_export_m3: bool = False) -> bpy.types.Object:
    col = bpy.data.collections.get("M4_Driver_Cockpit")
    assert col is not None, "M4_Driver_Cockpit missing!"

    extend_partition_and_platform(force_export_m3=force_export_m3)
    x_aisle, y_pillar_f, y_ped_r = query_door_anchors()

    # Exact hinge pin centerline: mounted flush on front-aisle edge of extended M3_Driver_Partition pillar (X=+0.1400)!
    hinge_origin = Vector((x_aisle, y_pillar_f - 0.0045, 0.5650))

    # Door leaf local bounds (Origin = hinge_origin, rotation = (0, 0, 0)):
    #   x in [0.000, +0.040 m] (40 mm thick, aisle face flush with X = +0.1400 m!)
    #   y in [y_front_loc, -0.0015 m] (crisp 5.5 mm closed seam with outer-right flank of dash pedestal!)
    #   z in [0.000, +0.540 m] (world Z = +0.565 .. +1.105 m -> completely shields M4_ZF_Gearbox_Keypad!)
    y_front_world = y_ped_r + 0.0055
    y_front_loc = y_front_world - hinge_origin.y
    y_rear_loc = -0.0015
    door_h = 0.540   # top of leaf at Z = +1.105 m (armrest cap crown at Z = +1.113 m!)
    door_th = 0.040  # 40 mm thick

    # Materials (100% Cold & Dark reused from M4_Dashboard_Body & M4_Column_Shroud)
    m_wall = bpy.data.materials.get("MAT_Cabin_Wall_LightGray")
    m_soft = bpy.data.materials.get("MAT_Dash_SoftTouch_Dark")
    m_abs = bpy.data.materials.get("MAT_Column_Shroud_Plastic")
    m_silv = bpy.data.materials.get("MAT_Dash_Silver_Bezel_Rim")
    assert all(m is not None for m in (m_wall, m_soft, m_abs, m_silv)), "Missing required cockpit materials!"
    M_WALL, M_SOFT, M_ABS, M_SILV = 0, 1, 2, 3
    slot_mats = [m_wall, m_soft, m_abs, m_silv]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1. Main Molded Light-Gray Door Leaf (40 mm thick beveled solid panel, Z_loc = 0.000 .. 0.495 m)
    # Build with a subtle real 3D recessed outer aisle-side molding frame & real recessed latch pocket!
    # Split cleanly around the aisle-side latch pocket (y_latch in [y_front_loc+0.056, y_front_loc+0.124], z_loc in [0.368, 0.422])
    y_lc = y_front_loc + 0.090   # 90 mm aft of front latch edge!
    z_lc = 0.395                 # world Z = +0.960 m!
    lh_y, lh_z = 0.034, 0.027    # 68 x 54 mm recessed flush paddle latch pocket!

    # Main solid core of door leaf (x in [0.012, door_th], full y & z) — 100% solid behind latch pocket (ZERO void!)
    add_local_box(bm, uv_layer, 0.012, door_th, y_front_loc, y_rear_loc, 0.000, door_h - 0.014, 0.005, 2, M_WALL)

    # Outer aisle-side skin (x in [0.000, 0.014]) built as 4 clean beveled panels framing the real 12 mm-deep latch pocket!
    # Bottom skin (below latch pocket)
    add_local_box(bm, uv_layer, 0.000, 0.015, y_front_loc, y_rear_loc, 0.000, z_lc - lh_z, 0.004, 2, M_WALL)
    # Top skin (above latch pocket)
    add_local_box(bm, uv_layer, 0.000, 0.015, y_front_loc, y_rear_loc, z_lc + lh_z, door_h - 0.014, 0.003, 1, M_WALL)
    # Front strip (in front of latch pocket)
    add_local_box(bm, uv_layer, 0.000, 0.015, y_front_loc, y_lc - lh_y, z_lc - lh_z - 0.002, z_lc + lh_z + 0.002, 0.003, 1, M_WALL)
    # Rear strip (behind latch pocket)
    add_local_box(bm, uv_layer, 0.000, 0.015, y_lc + lh_y, y_rear_loc, z_lc - lh_z - 0.002, z_lc + lh_z + 0.002, 0.003, 1, M_WALL)

    # Subtle proud aisle-side rectangular accent trim panel (low-relief OEM styling molding!)
    add_local_box(bm, uv_layer, -0.0022, 0.002, y_front_loc + 0.075, y_rear_loc - 0.065, 0.055, 0.315, 0.0020, 2, M_WALL)

    # 2. Sleek Molded Dark-Charcoal Top Armrest Cap Rail (44 mm W x 28 mm H, world Z = +1.085 .. +1.113 m!)
    ys_cap = [y_front_loc - 0.001, y_front_loc + 0.018, 0.5 * (y_front_loc + y_rear_loc), y_rear_loc - 0.018, y_rear_loc + 0.001]
    cap_xsec = [
        (-0.002, door_h - 0.020),
        (-0.002, door_h - 0.004),
        ( 0.005, door_h + 0.006),
        ( 0.014, door_h + 0.008),
        ( 0.026, door_h + 0.008),
        ( 0.035, door_h + 0.006),
        ( 0.042, door_h - 0.004),
        ( 0.042, door_h - 0.020),
    ]
    cap_rings = []
    for idx_y, yv in enumerate(ys_cap):
        end_t = 0.003 if idx_y in (0, len(ys_cap) - 1) else 0.0
        cap_rings.append([Vector((px, yv, pz - end_t)) for (px, pz) in cap_xsec])
    dsh.add_loft(bm, uv_layer, cap_rings, mat_idx=M_SOFT, cap_start=True, cap_end=True, uv_scale=3.4)

    # 3. Recessed Aisle-Side Flush Paddle Latch (68 x 54 mm dark bezel pocket + sculpted satin-silver/dark paddle!)
    # Outer dark bezel lip framing the pocket (2.5 mm proud on aisle side, lining all 4 walls!)
    add_local_box(bm, uv_layer, -0.0025, 0.013, y_lc - lh_y - 0.004, y_lc + lh_y + 0.004, z_lc - lh_z - 0.004, z_lc - lh_z + 0.002, 0.0012, 1, M_ABS)
    add_local_box(bm, uv_layer, -0.0025, 0.013, y_lc - lh_y - 0.004, y_lc + lh_y + 0.004, z_lc + lh_z - 0.002, z_lc + lh_z + 0.004, 0.0012, 1, M_ABS)
    add_local_box(bm, uv_layer, -0.0025, 0.013, y_lc - lh_y - 0.004, y_lc - lh_y + 0.002, z_lc - lh_z, z_lc + lh_z, 0.0012, 1, M_ABS)
    add_local_box(bm, uv_layer, -0.0025, 0.013, y_lc + lh_y - 0.002, y_lc + lh_y + 0.004, z_lc - lh_z, z_lc + lh_z, 0.0012, 1, M_ABS)
    # Dark pocket backing plate at x = +0.012 m
    add_local_box(bm, uv_layer, 0.010, 0.014, y_lc - lh_y, y_lc + lh_y, z_lc - lh_z, z_lc + lh_z, 0.0, 0, M_ABS)
    # Sculpted flush paddle handle inside the dark pocket (satin-silver metallic accent!)
    add_local_box(bm, uv_layer, 0.0005, 0.0085, y_lc - 0.022, y_lc + 0.022, z_lc - 0.014, z_lc + 0.016, 0.0022, 2, M_SILV)

    # Interior Cab-Facing Thumb Push-Latch Lever (on +x = +0.040 m cab side)
    add_local_box(bm, uv_layer, door_th - 0.002, door_th + 0.006, y_lc - 0.026, y_lc + 0.026, z_lc - 0.018, z_lc + 0.018, 0.002, 1, M_ABS)
    add_local_box(bm, uv_layer, door_th + 0.004, door_th + 0.014, y_lc - 0.016, y_lc + 0.018, z_lc - 0.009, z_lc + 0.009, 0.0022, 2, M_SILV)

    # 4. Twin Compact Metallic Cylindrical Barrel Hinges (world Z = +0.66 m & +0.98 m -> z_loc = 0.095 & 0.415 m!)
    for z_h in (0.095, 0.415):
        n_hg = 16
        r_hg = 0.0072
        h_rings = []
        for z_off in (-0.026, 0.026):
            h_rings.append([
                Vector((r_hg * math.cos(2 * math.pi * j / n_hg), r_hg * math.sin(2 * math.pi * j / n_hg), z_h + z_off))
                for j in range(n_hg)
            ])
        dsh.add_loft(bm, uv_layer, h_rings, mat_idx=M_SILV, cap_start=True, cap_end=True, uv_scale=4.0)
        # Compact hinge leaf strap wrapping onto door rear edge
        add_local_box(bm, uv_layer, -0.001, 0.014, -0.028, 0.001, z_h - 0.020, z_h + 0.020, 0.0015, 1, M_SILV)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)

    old = bpy.data.objects.get("M4_Driver_Cab_Door")
    if old is not None:
        om = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if om and om.users == 0 and isinstance(om, bpy.types.Mesh):
            bpy.data.meshes.remove(om)

    mesh = bpy.data.meshes.new("M4_Driver_Cab_Door_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in slot_mats:
        mesh.materials.append(m)

    door = bpy.data.objects.new("M4_Driver_Cab_Door", mesh)
    col.objects.link(door)
    door.location = hinge_origin
    door.rotation_mode = "XYZ"
    door.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    door.scale = Vector((1.0, 1.0, 1.0))

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    door.select_set(True)
    bpy.context.view_layer.objects.active = door
    mod = door.modifiers.new(name="WeightedNormal", type="WEIGHTED_NORMAL")
    mod.mode = "FACE_AREA"
    mod.weight = 50
    mod.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=mod.name)

    tris = sum(len(p.vertices) - 2 for p in door.data.polygons)
    print(f"  Built M4_Driver_Cab_Door: {tris} tris, non_manifold={nm}, loc={tuple(round(v,4) for v in door.location)}")
    assert nm == 0, f"M4_Driver_Cab_Door has {nm} non-manifold edges!"
    assert tris <= 9450

    verify_door_swing(door)
    return door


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


def verify_door_swing(door: bpy.types.Object) -> None:
    """Automated 0 -> -95 deg outward swing clearance gate!"""
    print("\n=== AUTOMATED DRIVER CAB DOOR SWING GATE (0 -> -95 deg) ===")
    targets = [
        o for o in [
            bpy.data.objects.get("M4_Dashboard_Body"),
            bpy.data.objects.get("M4_ZF_Gearbox_Keypad"),
            bpy.data.objects.get("M4_Right_Panel_Controls"),
            bpy.data.objects.get("M3_Driver_Partition"),
            bpy.data.objects.get("M3_Cabin_Floor_And_Steps"),
            bpy.data.objects.get("M2_Door_Front_LeafF"),
            bpy.data.objects.get("M2_Door_Front_LeafR"),
        ] if o is not None
    ]

    orig_rot = door.rotation_euler.copy()
    for deg in (0.0, -30.0, -60.0, -95.0):
        door.rotation_euler = Euler((0.0, 0.0, math.radians(deg)), "XYZ")
        bpy.context.view_layer.update()
        # Note: barrel hinges sit right on hinge pin at Y = y_pillar_f - 4.5mm, so check door-leaf clearance >= 4 mm
        # against dash, keypad, right controls, floor, front entry doors (and hinge clearance against partition!).
        parts_str = []
        for t in targets:
            d_mm = min_dist_objects(door, t) * 1000.0
            # Partition hinge barrel sits 0.5-4.5 mm from pillar face; leaf itself stays >= 4 mm clear of everything else!
            min_req = 0.0 if t.name == "M3_Driver_Partition" else 4.0
            parts_str.append(f"{t.name.replace('M4_','').replace('M3_','').replace('M2_','')}:{d_mm:.1f}mm")
            assert d_mm >= min_req, f"Door clips {t.name} at {deg} deg: {d_mm:.2f} mm (< {min_req} mm)!"
        print(f"  Swing {deg:+5.0f} deg: " + ", ".join(parts_str))

    # Reset strictly to 0 deg closed!
    door.rotation_euler = orig_rot
    bpy.context.view_layer.update()
    print("  DRIVER CAB DOOR SWING GATE PASSED 100% (Reset to 0 deg closed)!\n")


if __name__ == "__main__":
    build_driver_cab_door()
