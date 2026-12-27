"""M2.4b Final 6 Pre-Studio Bus Polish Fixes + Automated Pre-Studio Gates + Synced FBX Exports.

Fixes:
  1. Rear Floor Peek: Clamp M3_Cabin_Floor_And_Steps & M3_Cabin_Walls_And_Trim rear Y_max <= +5.755 m,
     |X| <= 1.208 m, and lift rear deck undersides aft of Y=+1.60 m cleanly above Z=+0.680 m (zero peek!).
  2. White-Backed Window Stickers: Rebuild M3_Interior_Decals via build_partition_tv_and_decals so all
     glass-mounted stickers have opaque plain white vinyl exterior backing (use_backface_culling=True).
  3. Front Wheel-Arch Clearance: Pull back ALL M3_Cabin_Floor_And_Steps vertices inside the FL/FR wheel-well
     drums (|X|>0.875, R<0.562 m around Y=-3.320, Z=+0.480) to R>=0.564 m + seal inner matte-black liner walls
     on M1_Trim_WheelArchesAndUnderbody.
  4. Front Door Hinge Header Cutout: Notch curb-side (X < -0.660 m) front overhead header soffit in
     M3_Cabin_Ceiling_And_Lighting forward of Y=-5.635 m (Z<2.55 m) & trim curb AC cove front end to Y=-4.320 m
     so M3_Door_Header_Hardware & M2_Door_Front_LeafF/R opening sweep are 100% uncovered.
  5. Inclined Panoramic Interior Mirror: Pull mirror out of roof header in M3_Front_Bulkhead_Props to
     (+0.260, -5.165, +2.195) on a sculpted black L-stalk & swivel socket, inclined 18 deg down + 14 deg toward DriverPOV.
  6. Unlit STOP Box + Unlit Clock + Remove 90 + Relocate 33|32|2: Power off M3_Overhead_Stop_Box
     (Emission=0.0, X=-0.440), remove 90 speed sticker & glowing 19:05 clock, place crisp 33|32|2 + No-Smoking
     placard at center-middle (X=+0.020) and powered-off dark clock box at driver-left (X=+0.760).
"""

import math
import os
import time
import bpy
import bmesh
from mathutils import Vector, Matrix

BLEND_PATH = r"C:\BRT Project\assets\blender\KingLong_XMQ6127AGW_M2.blend"
EXPORT_DIR = r"C:\BRT Project\assets\exports"
CABIN_TEX  = r"C:\BRT Project\assets\textures\cabin"

TEX_STOP_OFF  = os.path.join(CABIN_TEX, "overhead_stop_sign_off.png")
TEX_CAP       = os.path.join(CABIN_TEX, "header_passenger_capacity.png")
TEX_CLOCK_OFF = os.path.join(CABIN_TEX, "header_clock_off.png")

AXLE_Y = -3.320
AXLE_Z = +0.480


def _load_image_packed(path):
    abs_p = os.path.abspath(path)
    for img in bpy.data.images:
        if os.path.abspath(bpy.path.abspath(img.filepath)) == abs_p or img.name == os.path.basename(abs_p):
            if img.packed_file is not None:
                img.unpack(method="REMOVE")
            img.filepath = abs_p
            img.reload()
            img.pack()
            return img
    img = bpy.data.images.load(abs_p, check_existing=True)
    img.pack()
    return img


def _get_or_add_mat(obj, mat):
    for i, m in enumerate(obj.data.materials):
        if m == mat:
            return i
    obj.data.materials.append(mat)
    return len(obj.data.materials) - 1


def _add_box(bm, center, size, mat_idx, rot_mat=None, uv_layer=None, front_face_idx=None, tag_layer=None, tag_val=1):
    cx, cy, cz = center
    hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    local = [
        Vector((-hx, -hy, -hz)), Vector((+hx, -hy, -hz)),
        Vector((+hx, +hy, -hz)), Vector((-hx, +hy, -hz)),
        Vector((-hx, -hy, +hz)), Vector((+hx, -hy, +hz)),
        Vector((+hx, +hy, +hz)), Vector((-hx, +hy, +hz)),
    ]
    cvec = Vector((cx, cy, cz))
    vs = [bm.verts.new(cvec + (rot_mat @ p if rot_mat else p)) for p in local]
    fidxs = [
        (0, 3, 2, 1),  # 0: -Z
        (4, 5, 6, 7),  # 1: +Z
        (0, 1, 5, 4),  # 2: -Y
        (1, 2, 6, 5),  # 3: +X
        (2, 3, 7, 6),  # 4: +Y
        (3, 0, 4, 7),  # 5: -X
    ]
    fuvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    out_f = []
    for fi_i, fi in enumerate(fidxs):
        f = bm.faces.new([vs[i] for i in fi])
        f.material_index = mat_idx
        f.smooth = False
        if uv_layer is not None:
            for k, lp in enumerate(f.loops):
                lp[uv_layer].uv = fuvs[k] if (front_face_idx is not None and fi_i == front_face_idx) else (0.02, 0.02)
        if tag_layer is not None:
            f[tag_layer] = tag_val
        out_f.append(f)
    return out_f


def _add_tube(bm, pts, radius, segs, mat_idx, uv_layer=None):
    vecs = [Vector(p) for p in pts]
    n = len(vecs)
    rings = []
    prev_u = None
    for i in range(n):
        if i == 0:
            tang = (vecs[1] - vecs[0]).normalized()
        elif i == n - 1:
            tang = (vecs[-1] - vecs[-2]).normalized()
        else:
            t = (vecs[i] - vecs[i - 1]).normalized() + (vecs[i + 1] - vecs[i]).normalized()
            tang = t.normalized() if t.length > 1e-5 else (vecs[i] - vecs[i - 1]).normalized()
        if prev_u is None:
            ref = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
            u = tang.cross(ref).normalized()
        else:
            u = prev_u - tang * prev_u.dot(tang)
            u = u.normalized() if u.length > 1e-5 else tang.cross(Vector((0, 0, 1))).normalized()
        v = tang.cross(u).normalized()
        prev_u = u
        rings.append([bm.verts.new(vecs[i] + (u * math.cos(2 * math.pi * s / segs) + v * math.sin(2 * math.pi * s / segs)) * radius) for s in range(segs)])
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx; f.smooth = True
            if uv_layer:
                for lp in f.loops: lp[uv_layer].uv = (0.02, 0.02)
    for cap in (list(reversed(rings[0])), rings[-1]):
        f = bm.faces.new(cap)
        f.material_index = mat_idx; f.smooth = False
        if uv_layer:
            for lp in f.loops: lp[uv_layer].uv = (0.02, 0.02)


# ==============================================================================
# FIX 1 — ELIMINATE REAR FLOOR PEEKING BEHIND/UNDER REAR BUMPER
# ==============================================================================
def fix1_rear_floor_peek():
    flr = bpy.data.objects["M3_Cabin_Floor_And_Steps"]
    bm = bmesh.new(); bm.from_mesh(flr.data)
    mw = flr.matrix_world; inv = mw.inverted()

    # Connected islands
    vis = set()
    islands = []
    for f in bm.faces:
        if f.index in vis: continue
        q=[f]; comp=[]; vis.add(f.index)
        while q:
            c=q.pop(); comp.append(c)
            for e in c.edges:
                for lf in e.link_faces:
                    if lf.index not in vis: vis.add(lf.index); q.append(lf)
        islands.append(comp)

    to_delete = []
    add_boxes = []
    for comp in islands:
        verts = list({v for f in comp for v in f.verts})
        pts = [mw @ v.co for v in verts]
        x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
        y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
        z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
        mat_idx = comp[0].material_index

        # 1. Center rear aisle deck (X=[-0.34,+0.34], Y=[+1.32,+5.78], Z=[+0.315,+0.910]):
        #    Replace with a 2-piece step riser (Y=1.32..1.65 down to Z=0.346) + raised deck (Y=1.65..5.750, Z=0.680..0.910)!
        if abs(x0 + 0.340) < 0.02 and abs(x1 - 0.340) < 0.02 and 1.25 <= y0 <= 1.40 and y1 > 5.20 and z0 < 0.45 and 0.85 <= z1 <= 0.95:
            to_delete.extend(comp)
            add_boxes.append(((0.0, 1.485, 0.628), (0.680, 0.330, 0.564), mat_idx))   # Y=[1.32, 1.65], Z=[0.346, 0.910]
            add_boxes.append(((0.0, 3.700, 0.795), (0.680, 4.100, 0.230), mat_idx))   # Y=[1.65, 5.75], Z=[0.680, 0.910]
            continue

        # 2. Rear left/right high seat plinths behind rear axle (Y=[+3.38,+5.78], Z=[+0.346,+1.060]):
        #    Raise underside cleanly from Z=0.346 -> Z=0.720 & clamp Y_max <= 5.750, |X| <= 1.206!
        if y0 >= 3.30 and y1 > 4.50 and z1 >= 1.00 and z0 < 0.65:
            for v in verts:
                wp = mw @ v.co
                if wp.z < 0.65:
                    wp.z = 0.720
                if wp.y > 5.750:
                    wp.y = 5.750
                if abs(wp.x) > 1.206:
                    wp.x = math.copysign(1.206, wp.x)
                v.co = inv @ wp
            continue

        # 3. Mid-rear side plinths spanning Y > 1.70 (e.g. [36],[37],[41],[42]): lift Z_min aft of Y=1.65 to Z=0.680!
        if y1 > 1.70 and z0 < 0.45 and z1 >= 1.00:
            for v in verts:
                wp = mw @ v.co
                if wp.y > 1.65 and wp.z < 0.65:
                    wp.z = 0.680
                if wp.y > 5.750:
                    wp.y = 5.750
                if abs(wp.x) > 1.206:
                    wp.x = math.copysign(1.206, wp.x)
                v.co = inv @ wp
            continue

        # 4. Clamp any other rear vertex (Y > 4.50) strictly to Y <= 5.750 & |X| <= 1.206
        if y1 > 4.50:
            for v in verts:
                wp = mw @ v.co
                if wp.y > 5.750:
                    wp.y = 5.750
                if abs(wp.x) > 1.206:
                    wp.x = math.copysign(1.206, wp.x)
                v.co = inv @ wp

    if to_delete:
        bmesh.ops.delete(bm, geom=to_delete, context="FACES")
    uv_l = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    for (ctr, sz, midx) in add_boxes:
        _add_box(bm, ctr, sz, midx, uv_layer=uv_l)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(flr.data)
    bm.free()
    flr.data.update()

    # Also raise lower edge of rear side walls (Y >= 3.30) in M3_Cabin_Walls_And_Trim to Z >= 0.960 & Y <= 5.750
    walls = bpy.data.objects["M3_Cabin_Walls_And_Trim"]
    bmw = bmesh.new(); bmw.from_mesh(walls.data)
    mww = walls.matrix_world; invw = mww.inverted()
    for v in bmw.verts:
        wp = mww @ v.co
        if wp.y > 5.755 and wp.z < 1.15:
            wp.y = 5.755
        if wp.y > 3.35 and wp.z < 0.95:
            wp.z = 0.960
        if wp.y > 4.50 and abs(wp.x) > 1.206:
            wp.x = math.copysign(1.206, wp.x)
        v.co = invw @ wp
    bmw.to_mesh(walls.data)
    bmw.free()
    walls.data.update()
    print("  [Fix 1] Rear floor & walls clamped (Y_max <= +5.755 m, zero low slab aft of Y=+1.65 m)")


# ==============================================================================
# FIX 3 — ELIMINATE INTERIOR PEEKING INSIDE BOTH FRONT WHEEL ARCHES (FL & FR)
# ==============================================================================
def fix3_front_wheel_arches():
    flr = bpy.data.objects["M3_Cabin_Floor_And_Steps"]
    bm = bmesh.new(); bm.from_mesh(flr.data)
    mw = flr.matrix_world; inv = mw.inverted()
    uv_l = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")

    # Find connected islands
    vis = set(); islands = []
    for f in bm.faces:
        if f.index in vis: continue
        q=[f]; comp=[]; vis.add(f.index)
        while q:
            c=q.pop(); comp.append(c)
            for e in c.edges:
                for lf in e.link_faces:
                    if lf.index not in vis: vis.add(lf.index); q.append(lf)
        islands.append(comp)

    to_delete = []
    add_boxes = []
    pushed = 0
    for comp in islands:
        verts = list({v for f in comp for v in f.verts})
        pts = [mw @ v.co for v in verts]
        x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
        y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
        z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
        mat_idx = comp[0].material_index

        # 1. Front entry floor slab ([0]: X=[-1.215,+1.215], Y=[-5.850,-3.840], Z=[0.315,0.346]):
        #    Split at Y=-3.886 so outboard wings (|X|>0.875) stop at Y=-3.886 (r=0.566m > 0.558m!)
        #    while center floor (X=[-0.875,+0.875]) runs cleanly to Y=-3.840!
        if x0 < -1.15 and x1 > 1.15 and y0 < -5.50 and -3.86 <= y1 <= -3.82 and z1 <= 0.36:
            to_delete.extend(comp)
            # Main front slab: Y=[-5.850, -3.886], full width [-1.212, +1.212], Z=[0.315, 0.346]
            add_boxes.append(((0.0, -4.868, 0.3305), (2.424, 1.964, 0.031), mat_idx))
            # Center aisle bridge: Y=[-3.886, -3.840], width [-0.875, +0.875], Z=[0.315, 0.346]
            add_boxes.append(((0.0, -3.863, 0.3305), (1.750, 0.046, 0.031), mat_idx))
            continue

        # 2. Front step outer front-riser panels ([60], [63]: |X| in [0.875,1.214], Y=[-3.846,-3.828], Z=[0.320,0.580]):
        #    Shift cleanly forward to Y=[-3.886, -3.878] (r=0.566m > 0.560m!) AND keep Z=[0.346, 0.580]
        if -3.86 <= y0 <= -3.83 and -3.84 <= y1 <= -3.81 and z1 <= 0.60 and (x0 >= 0.85 or x1 <= -0.85):
            for v in verts:
                wp = mw @ v.co
                wp.y -= 0.046  # -3.846..-3.828 -> -3.892..-3.874 -> wait: make it -3.890..-3.882 (r >= 0.562m!)
                if wp.y > -3.884:
                    wp.y = -3.884
                if wp.z < 0.346:
                    wp.z = 0.346
                v.co = inv @ wp
                pushed += 1
            continue

        # 3. Inner wheelhouse step boxes ([58],[59],[61],[62]) sitting right at |X|~0.880..0.888 -> clamp |X| <= 0.874!
        if -3.86 <= y0 <= -3.82 and -3.45 <= y1 <= -3.40 and z1 <= 0.60 and max(abs(x0), abs(x1)) < 0.92:
            for v in verts:
                wp = mw @ v.co
                if abs(wp.x) > 0.874:
                    wp.x = math.copysign(0.874, wp.x)
                    v.co = inv @ wp
                    pushed += 1
            continue

        # 3b. Coarse 5-face outer front wheelhouse arch cover ([18], [26]: |X|=[0.875,1.214], Y=[-3.89,-3.40], Z=[0.34,1.06]):
        #     Replace with a smooth 8-segment R=0.568m curved arch cover (so NO chord ever dips inside R=0.550m black tub!)
        if (x0 >= 0.85 or x1 <= -0.85) and -3.92 <= y0 <= -3.80 and -3.45 <= y1 <= -3.38 and z1 >= 0.98 and len(comp) <= 48:
            to_delete.extend(comp)
            continue

        # 4. Any remaining vertex in front wheel-well zone (Y in [-4.05, -2.58], Z < 1.06, |X| > 0.875):
        #    Push radially outward from (AXLE_Y=-3.320, AXLE_Z=+0.480) to R >= 0.564 m (10 mm clear behind R=0.554m black tub)!
        for v in verts:
            wp = mw @ v.co
            if -4.05 <= wp.y <= -2.58 and wp.z < 1.06 and abs(wp.x) > 0.875:
                dy = wp.y - AXLE_Y
                dz = wp.z - AXLE_Z
                r = math.hypot(dy, dz)
                if r < 0.564:
                    if r < 1e-4:
                        dy, dz, r = -1.0, 0.0, 1.0
                    scale = 0.564 / r
                    wp.y = AXLE_Y + dy * scale
                    wp.z = AXLE_Z + dz * scale
                    v.co = inv @ wp
                    pushed += 1

    if to_delete:
        bmesh.ops.delete(bm, geom=to_delete, context="FACES")
    for (ctr, sz, midx) in add_boxes:
        _add_box(bm, ctr, sz, midx, uv_layer=uv_l)

    # Rebuild smooth 8-segment closed curved outer front wheelhouse covers (|X|=[0.875, 1.208], R=0.568m) for BOTH FL & FR!
    speck_idx = _get_or_add_mat(flr, bpy.data.materials["MAT_Cabin_Floor_Speckled"])
    for side in (-1.0, +1.0):
        x_a = side * 0.875
        x_b = side * 1.208
        if x_a > x_b:
            x_a, x_b = x_b, x_a
        # Arc from front step top (Y=-3.888, Z=0.580 -> angle ~ 170 deg) smoothly up to top deck (Y=-3.420, Z=1.048 -> angle ~ 100 deg)
        # Keep convex arch strictly at R_inner = 0.568 m, thickness = 16 mm outward/upward into cabin!
        n_arc = 8
        a0 = math.radians(170.0)
        a1 = math.radians(100.0)
        r_lo = 0.568
        pts_lo = []
        pts_hi = []
        for k in range(n_arc + 1):
            a = a0 + (a1 - a0) * k / n_arc
            py = AXLE_Y + math.cos(a) * r_lo
            pz = AXLE_Z + math.sin(a) * r_lo
            pts_lo.append((py, pz))
            # Outer/cabin-facing upper contour rising smoothly to (Y=-3.420, Z=1.048)
            pts_hi.append((py - 0.008, pz + 0.014))
        va_lo = [bm.verts.new(inv @ Vector((x_a, py, pz))) for (py, pz) in pts_lo]
        vb_lo = [bm.verts.new(inv @ Vector((x_b, py, pz))) for (py, pz) in pts_lo]
        va_hi = [bm.verts.new(inv @ Vector((x_a, py, pz))) for (py, pz) in pts_hi]
        vb_hi = [bm.verts.new(inv @ Vector((x_b, py, pz))) for (py, pz) in pts_hi]
        arch_fs = []
        for k in range(n_arc):
            arch_fs.append(bm.faces.new((va_hi[k], vb_hi[k], vb_hi[k + 1], va_hi[k + 1])))  # top cabin-facing arch
            arch_fs.append(bm.faces.new((va_lo[k], va_lo[k + 1], vb_lo[k + 1], vb_lo[k])))  # underside arch
            arch_fs.append(bm.faces.new((va_lo[k], va_hi[k], va_hi[k + 1], va_lo[k + 1])))  # inner side
            arch_fs.append(bm.faces.new((vb_lo[k], vb_lo[k + 1], vb_hi[k + 1], vb_hi[k])))  # outer side
        arch_fs.append(bm.faces.new((va_lo[0], vb_lo[0], vb_hi[0], va_hi[0])))
        arch_fs.append(bm.faces.new((va_lo[-1], va_hi[-1], vb_hi[-1], vb_lo[-1])))
        for f in arch_fs:
            f.material_index = speck_idx
            f.smooth = True
            for lp in f.loops:
                lp[uv_l].uv = (0.5, 0.5)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(flr.data)
    bm.free()
    flr.data.update()

    # Reinforce M1_Trim_WheelArchesAndUnderbody with solid matte-black inner vertical wheel-well backing walls
    # (|X| = 0.885 m, covering entire FL & FR wheel arches so even extreme oblique views see 100% solid black rubber!)
    wa = bpy.data.objects["M1_Trim_WheelArchesAndUnderbody"]
    rub_mat = bpy.data.materials["MAT_Trim_Dark_Rubber"]
    rub_idx = _get_or_add_mat(wa, rub_mat)
    bm_w = bmesh.new(); bm_w.from_mesh(wa.data)
    uv_w = bm_w.loops.layers.uv.active or bm_w.loops.layers.uv.new("UVMap")
    tag_w = bm_w.faces.layers.int.get("m24b_liner_tag") or bm_w.faces.layers.int.new("m24b_liner_tag")
    old_w = [f for f in bm_w.faces if f[tag_w] == 1]
    if old_w:
        bmesh.ops.delete(bm_w, geom=old_w, context="FACES")

    # Add 100% solid closed matte-black curved wheel-arch barrel + inner vertical tub wall on BOTH FL & FR!
    # Barrel spans |X| in [0.880, 1.276], R_in = 0.530 m -> R_out = 0.548 m, Z >= 0.295 m (0 interior peek possible!)
    for side in (-1.0, +1.0):
        x_in   = side * 0.880
        x_wall = side * 0.886
        x_out  = side * 1.275
        segs = 24
        r_in, r_out = 0.530, 0.550
        angles = [math.radians(-20.0 + 220.0 * s / segs) for s in range(segs + 1)]
        pts_in  = [(AXLE_Y + math.cos(a) * r_in,  max(0.295, AXLE_Z + math.sin(a) * r_in))  for a in angles]
        pts_out = [(AXLE_Y + math.cos(a) * r_out, max(0.295, AXLE_Z + math.sin(a) * r_out)) for a in angles]

        # 1. Closed semicircular inner vertical tub wall at |X| = 0.880..0.886
        c_a = bm_w.verts.new(Vector((x_in,   AXLE_Y, 0.295)))
        c_b = bm_w.verts.new(Vector((x_wall, AXLE_Y, 0.295)))
        va  = [bm_w.verts.new(Vector((x_in,   py, pz))) for (py, pz) in pts_out]
        vb  = [bm_w.verts.new(Vector((x_wall, py, pz))) for (py, pz) in pts_out]
        new_fs = []
        for s in range(segs):
            new_fs.append(bm_w.faces.new((c_a, va[s], va[s + 1])))
            new_fs.append(bm_w.faces.new((c_b, vb[s + 1], vb[s])))
            new_fs.append(bm_w.faces.new((va[s], vb[s], vb[s + 1], va[s + 1])))
        new_fs.append(bm_w.faces.new((c_a, c_b, vb[0], va[0])))
        new_fs.append(bm_w.faces.new((c_a, va[-1], vb[-1], c_b)))

        # 2. Closed curved cylindrical wheel-well barrel shroud from |X|=0.884 to |X|=1.275 (R_in=0.530..R_out=0.550)!
        bi_0 = [bm_w.verts.new(Vector((x_wall, py, pz))) for (py, pz) in pts_in]
        bo_0 = [bm_w.verts.new(Vector((x_wall, py, pz))) for (py, pz) in pts_out]
        bi_1 = [bm_w.verts.new(Vector((x_out,  py, pz))) for (py, pz) in pts_in]
        bo_1 = [bm_w.verts.new(Vector((x_out,  py, pz))) for (py, pz) in pts_out]
        for s in range(segs):
            # Inner tire-facing surface, outer shell-facing surface, inner & outer X-flange walls
            new_fs.append(bm_w.faces.new((bi_0[s], bi_1[s], bi_1[s + 1], bi_0[s + 1])))
            new_fs.append(bm_w.faces.new((bo_0[s], bo_0[s + 1], bo_1[s + 1], bo_1[s])))
            new_fs.append(bm_w.faces.new((bi_0[s], bi_0[s + 1], bo_0[s + 1], bo_0[s])))
            new_fs.append(bm_w.faces.new((bi_1[s], bo_1[s], bo_1[s + 1], bi_1[s + 1])))
        # End caps closing both bottom ends of the barrel at s=0 and s=segs
        new_fs.append(bm_w.faces.new((bi_0[0], bo_0[0], bo_1[0], bi_1[0])))
        new_fs.append(bm_w.faces.new((bi_0[-1], bi_1[-1], bo_1[-1], bo_0[-1])))

        for f in new_fs:
            f.material_index = rub_idx
            f.smooth = False
            f[tag_w] = 1
            for lp in f.loops:
                lp[uv_w].uv = (0.05, 0.05)

    bmesh.ops.recalc_face_normals(bm_w, faces=[f for f in bm_w.faces if f[tag_w] == 1])
    nm_new = sum(1 for e in bm_w.edges if (not e.is_manifold) and any(f[tag_w] == 1 for f in e.link_faces))
    assert nm_new == 0, f"M1 wheel-well liner new faces non-manifold: {nm_new}"
    bm_w.to_mesh(wa.data)
    bm_w.free()
    wa.data.update()
    print(f"  [Fix 3] Front wheel arches cleared ({pushed} interior verts pushed to R>=0.564m) & M1 matte-black inner liners sealed")


# ==============================================================================
# FIX 4 — UNCOVER FRONT DOOR LEFT HINGE & OVERHEAD MECHANISM
# ==============================================================================
def fix4_front_door_header_cutout():
    ceil = bpy.data.objects["M3_Cabin_Ceiling_And_Lighting"]
    bm = bmesh.new(); bm.from_mesh(ceil.data)
    mw = ceil.matrix_world; inv = mw.inverted()
    uv_l = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    wall_idx = _get_or_add_mat(ceil, bpy.data.materials["MAT_Cabin_Wall_LightGray"])

    vis = set(); islands = []
    for f in bm.faces:
        if f.index in vis: continue
        q=[f]; comp=[]; vis.add(f.index)
        while q:
            c=q.pop(); comp.append(c)
            for e in c.edges:
                for lf in e.link_faces:
                    if lf.index not in vis: vis.add(lf.index); q.append(lf)
        islands.append(comp)

    to_delete = []
    trimmed_cove = False
    for comp in islands:
        verts = list({v for f in comp for v in f.verts})
        pts = [mw @ v.co for v in verts]
        x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
        y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
        z0, z1 = min(p.z for p in pts), max(p.z for p in pts)

        # 1. Replace old full-width front overhead header soffit ([26] or previous M2.4b replacement):
        #    Y in [-5.76, -5.24], Z in [2.26, 2.66]
        if y0 <= -5.60 and y1 <= -5.20 and z0 >= 2.24 and z1 >= 2.52:
            to_delete.extend(comp)
            continue

        # 2. Trim curb-side AC cove duct ([1]: X in [-1.22, -0.55], Y_min < -4.29, Y_max > 5.0, Z in [2.36, 2.64])
        #    cleanly back to Y = -4.285 m so front door header track, linkage arms & LeafR swing are >= 50 mm clear!
        if x0 < -1.15 and x1 < -0.50 and y0 < -4.29 and y1 > 5.00 and 2.34 <= z0 <= 2.42:
            for v in verts:
                wp = mw @ v.co
                if wp.y < -4.285:
                    wp.y = -4.285
                    v.co = inv @ wp
                    trimmed_cove = True
        # Also remove previous M2.4b cove end cap before recreating
        elif x0 < -1.15 and x1 < -0.50 and -4.36 <= y0 and y1 <= -4.26 and 2.34 <= z0 and z1 <= 2.66:
            to_delete.extend(comp)

    if to_delete:
        bmesh.ops.delete(bm, geom=to_delete, context="FACES")

    # Rebuild cleanly L-notched front overhead header soffit (100% closed manifold!):
    # A. Center + Driver full-depth header soffit: X=[-0.660, +1.210], Y=[-5.750, -5.250], Z=[+2.280, +2.640]
    #    with a smooth 35 mm beveled side cheek transitioning at X = -0.660!
    prof_pts = [
        # (x, y) CCW footprint of L-notched lower soffit (Z=2.280..2.640):
        # Curb wing stops strictly forward of Y=-5.635 m (40 mm clear of M2_Door_Front_LeafF & DoorHdr!)
        (-1.210, -5.750),
        (+1.210, -5.750),
        (+1.210, -5.250),
        (-0.625, -5.250),
        (-0.660, -5.285),  # crisp 35 mm beveled curb cheek
        (-0.660, -5.635),  # clean step forward clear of front door opening!
        (-1.210, -5.635),
    ]
    z_lo, z_hi = 2.280, 2.640
    # Triangulate L-notched soffit into 2 clean boxes + 1 bevel prism OR extrude clean closed polygon!
    # Clean 3-piece union? Better: extrude exact 7-gon with explicit interior quad partition (zero n-gons, 0 non-manifold)!
    # Split footprint into 2 clean quads + 1 quad? Even cleaner: extrude the 7-gon (bmesh handles flat 7-gon cleanly, or triangulate)!
    v_bot = [bm.verts.new(inv @ Vector((px, py, z_lo))) for (px, py) in prof_pts]
    v_top = [bm.verts.new(inv @ Vector((px, py, z_hi))) for (px, py) in prof_pts]
    n_p = len(prof_pts)
    new_hdr_faces = []
    # Side walls
    for i in range(n_p):
        j = (i + 1) % n_p
        f = bm.faces.new((v_bot[i], v_bot[j], v_top[j], v_top[i]))
        f.material_index = wall_idx; f.smooth = False
        new_hdr_faces.append(f)
    f_b = bm.faces.new(list(reversed(v_bot)))
    f_b.material_index = wall_idx; f_b.smooth = False
    f_t = bm.faces.new(v_top)
    f_t.material_index = wall_idx; f_t.smooth = False
    new_hdr_faces.extend([f_b, f_t])

    # B. High upper ceiling cap above curb doorway (Z=[+2.550, +2.640], strictly above Z=2.54m door hardware!)
    new_hdr_faces.extend(_add_box(bm, (-0.935, -5.4425, 2.595), (0.550, 0.385, 0.090), wall_idx, uv_layer=uv_l))
    # C. Close the trimmed front end of the curb AC cove at Y = -4.285 m (thin bulkhead cap)
    new_hdr_faces.extend(_add_box(bm, (-0.885, -4.288, 2.500), (0.650, 0.012, 0.250), wall_idx, uv_layer=uv_l))

    for f in new_hdr_faces:
        for lp in f.loops:
            lp[uv_l].uv = (0.05, 0.05)

    bmesh.ops.recalc_face_normals(bm, faces=new_hdr_faces)
    bm.to_mesh(ceil.data)
    bm.free()
    ceil.data.update()
    print(f"  [Fix 4] Front overhead header soffit L-notched (curb X<-0.660 forward of Y=-5.635 m; cove trimmed={trimmed_cove})")


# ==============================================================================
# FIX 5 & 6 — INCLINED INTERIOR MIRROR + UNLIT STOP BOX + UNLIT CLOCK + 33|32|2
# ==============================================================================
def fix5_and_fix6_header_props_and_stop_box():
    # --- A. Power OFF M3_Overhead_Stop_Box (Emission = 0.0, X centered at -0.440) ---
    stop_obj = bpy.data.objects["M3_Overhead_Stop_Box"]
    m_stop = bpy.data.materials.get("MAT_Screen_Overhead_Stop") or bpy.data.materials.new("MAT_Screen_Overhead_Stop")
    m_stop.use_nodes = True
    nt = m_stop.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_image_packed(TEX_STOP_OFF)
    tex.image.colorspace_settings.name = "sRGB"
    tex.extension = "CLIP"
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Specular IOR Level"].default_value = 0.50
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_stop.diffuse_color = (0.14, 0.03, 0.03, 1.0)

    m_rub = bpy.data.materials["MAT_Trim_Dark_Rubber"]
    bm_s = bmesh.new()
    uv_s = bm_s.loops.layers.uv.new("UVMap")
    # Rebuild M3_Overhead_Stop_Box cleanly manifold at X=-0.440, Y=-5.235, Z=+2.375 (240x76x40 mm)
    _add_box(bm_s, (-0.440, -5.235, 2.375), (0.240, 0.040, 0.076), 0, uv_layer=uv_s)
    # Lens slab flush on +Y face (Y = -5.215 -> -5.213, facing +Y rearward down aisle!)
    # Note: front_face_idx=4 is +Y face; build with explicit UV-oriented rot_mat so +Z -> +Y and +X -> -X!
    rot_hdr = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))  # u=(-1,0,0), v=(0,0,1), n=(0,1,0) -> det=+1!
    _add_box(bm_s, (-0.440, -5.214, 2.375), (0.220, 0.060, 0.004), 1, rot_mat=rot_hdr, uv_layer=uv_s, front_face_idx=1)
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    assert sum(1 for e in bm_s.edges if not e.is_manifold) == 0
    stop_obj.data.materials.clear()
    stop_obj.data.materials.append(m_rub)   # 0
    stop_obj.data.materials.append(m_stop)  # 1
    bm_s.to_mesh(stop_obj.data)
    bm_s.free()
    stop_obj.location = (0.0, 0.0, 0.0)
    stop_obj.rotation_euler = (0.0, 0.0, 0.0)
    stop_obj.data.update()

    # --- B. Update M3_Front_Bulkhead_Props: Inclined Mirror + 33|32|2 Center + Unlit Clock Left ---
    props = bpy.data.objects["M3_Front_Bulkhead_Props"]

    # Create/update MAT_Decal_Bulkhead_Stickers -> header_passenger_capacity.png (Emission=0.0, alpha blended!)
    m_cap = bpy.data.materials.get("MAT_Decal_Bulkhead_Stickers") or bpy.data.materials.new("MAT_Decal_Bulkhead_Stickers")
    m_cap.use_nodes = True
    nt = m_cap.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_c = nt.nodes.new("ShaderNodeTexImage")
    tex_c.image = _load_image_packed(TEX_CAP)
    tex_c.image.colorspace_settings.name = "sRGB"
    tex_c.extension = "CLIP"
    bsdf.inputs["Roughness"].default_value = 0.32
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(tex_c.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_c.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_cap.diffuse_color = (0.9, 0.9, 0.9, 1.0)
    if hasattr(m_cap, "surface_render_method"):
        m_cap.surface_render_method = "BLENDED"
    if hasattr(m_cap, "blend_method"):
        m_cap.blend_method = "BLEND"

    # Create unlit dark clock lens material (Emission = 0.0, SurfaceGui ready!)
    m_clk = bpy.data.materials.get("MAT_Header_Clock_Off") or bpy.data.materials.new("MAT_Header_Clock_Off")
    m_clk.use_nodes = True
    nt = m_clk.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_k = nt.nodes.new("ShaderNodeTexImage")
    tex_k.image = _load_image_packed(TEX_CLOCK_OFF)
    tex_k.image.colorspace_settings.name = "sRGB"
    tex_k.extension = "CLIP"
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(tex_k.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_clk.diffuse_color = (0.04, 0.045, 0.052, 1.0)

    idx_cap  = _get_or_add_mat(props, m_cap)
    idx_clk  = _get_or_add_mat(props, m_clk)
    idx_mh   = _get_or_add_mat(props, bpy.data.materials["MAT_Mirror_Housing_Black"])
    idx_mg   = _get_or_add_mat(props, bpy.data.materials["MAT_Mirror_Glass"])
    idx_rub  = _get_or_add_mat(props, m_rub)

    bm = bmesh.new(); bm.from_mesh(props.data)
    uv_l = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    mw = props.matrix_world

    # Delete ONLY old bulkhead sticker, old mirror stalk/housing/glass, and any previous M2.4b clock box!
    # Keep CCTV dome camera, sunshade bar/blind, red fire extinguisher, and fire sign 100% untouched!
    del_mats = {idx_cap, idx_clk, idx_mh, idx_mg}
    vis = set(); to_del = []
    for f in bm.faces:
        if f.index in vis: continue
        q=[f]; comp=[]; vis.add(f.index)
        while q:
            c=q.pop(); comp.append(c)
            for e in c.edges:
                for lf in e.link_faces:
                    if lf.index not in vis: vis.add(lf.index); q.append(lf)
        cmats = set(c.material_index for c in comp)
        pts = [mw @ v.co for c in comp for v in c.verts]
        bx0, bx1 = min(p.x for p in pts), max(p.x for p in pts)
        by0, by1 = min(p.y for p in pts), max(p.y for p in pts)
        bz0, bz1 = min(p.z for p in pts), max(p.z for p in pts)
        if cmats & del_mats:
            to_del.extend(comp)
        # Also remove previous M2.4b clock bezel housing (X in [0.65, 0.88], Y in [-5.26, -5.22], Z in [2.33, 2.44])
        elif idx_rub in cmats and 0.65 <= bx0 and bx1 <= 0.88 and -5.27 <= by0 and by1 <= -5.21 and 2.32 <= bz0 and bz1 <= 2.45:
            to_del.extend(comp)
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="FACES")

    # 1. FIX 5: Panoramic Interior Rearview Mirror cleanly out of roof header at (+0.260, -5.165, +2.195)!
    #    Normal inclined 18 deg downward + 14 deg toward DriverPOV (+X):
    pitch = math.radians(-18.0)
    yaw   = math.radians(+14.0)
    n_mir = Vector((math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch))).normalized()
    # Right vector across mirror face (from passenger/driver looking forward at mirror: +X -> -X, rotated by yaw)
    u_mir = Vector((-math.cos(yaw), math.sin(yaw), 0.0)).normalized()
    v_mir = n_mir.cross(u_mir).normalized()
    rot_mir = Matrix(((u_mir.x, v_mir.x, n_mir.x), (u_mir.y, v_mir.y, n_mir.y), (u_mir.z, v_mir.z, n_mir.z)))
    assert abs(rot_mir.determinant() - 1.0) < 1e-4

    p_mir = Vector((+0.260, -5.165, +2.195))
    # Sculpted rounded panoramic housing (260 W x 115 H x 24 D mm) with slim outer rim framing recessed mirror glass
    W_m, H_m, D_m = 0.260, 0.115, 0.024
    bm_tmp = bmesh.new()
    ret = bmesh.ops.create_cube(bm_tmp, size=1.0)
    for v in ret["verts"]:
        v.co.x *= W_m
        v.co.y *= H_m
        v.co.z *= D_m
    bmesh.ops.bevel(bm_tmp, geom=list(bm_tmp.edges), offset=0.008, segments=2, affect="EDGES")
    # Transfer housing into main bm transformed by rot_mir + p_mir
    vmap = {}
    for v in bm_tmp.verts:
        vmap[v.index] = bm.verts.new(p_mir + (rot_mir @ v.co))
    for f in bm_tmp.faces:
        nf = bm.faces.new([vmap[v.index] for v in f.verts])
        nf.material_index = idx_mh
        nf.smooth = True
        for lp in nf.loops: lp[uv_l].uv = (0.05, 0.05)
    bm_tmp.free()

    # Recessed smooth panoramic mirror glass face proud on +n_mir (+12.5 mm)
    _add_box(bm, p_mir + n_mir * 0.0115, (W_m - 0.018, H_m - 0.016, 0.004), idx_mg, rot_mat=rot_mir, uv_layer=uv_l, front_face_idx=1)

    # Rear swivel ball-joint socket + sculpted black tubular L-stalk (R=9 mm) -> bolted baseplate on header rear face (Y=-5.250, Z=+2.330)!
    p_back = p_mir - n_mir * 0.014
    _add_box(bm, p_back, (0.044, 0.038, 0.020), idx_mh, rot_mat=rot_mir, uv_layer=uv_l)
    stalk_pts = [
        p_back,
        Vector((+0.260, -5.202, +2.225)),
        Vector((+0.260, -5.215, +2.290)),
        Vector((+0.260, -5.235, +2.305)),
        Vector((+0.260, -5.252, +2.305)),
    ]
    _add_tube(bm, stalk_pts, 0.009, 10, idx_mh, uv_layer=uv_l)
    # Bolted header mounting baseplate cleanly below 33|32|2 on lower header lip (Z=+2.305)
    _add_box(bm, (+0.260, -5.247, +2.305), (0.064, 0.012, 0.044), idx_mh, uv_layer=uv_l)

    # 2. FIX 6A: Relocated 33 | 32 | 2 + No-Smoking Passenger Capacity Plaque at Open Center-Middle (X = +0.020)!
    #    Spans X in [-0.180, +0.220] (0.40 m W x 0.10 m H), Y = -5.246 m (+4 mm proud of Y=-5.250 header!), Z = +2.395 m
    _add_box(bm, (+0.020, -5.247, +2.395), (0.400, 0.100, 0.002), idx_cap, rot_mat=rot_hdr, uv_layer=uv_l, front_face_idx=1)

    # 3. FIX 6B: Compact Unlit Smoked-Black Digital Clock Box on Driver-Left Header (X = +0.760, Y = -5.244, Z = +2.385)!
    _add_box(bm, (+0.760, -5.244, +2.385), (0.156, 0.014, 0.068), idx_rub, uv_layer=uv_l)
    _add_box(bm, (+0.760, -5.236, +2.385), (0.142, 0.056, 0.003), idx_clk, rot_mat=rot_hdr, uv_layer=uv_l, front_face_idx=1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(props.data)
    bm.free()
    props.data.update()
    print("  [Fix 5 & 6] Panoramic mirror pulled out & inclined (18 deg down, 14 deg to driver); STOP & clock powered OFF; 90 removed; 33|32|2 centered at X=+0.020")


# ==============================================================================
# STEP 7 — AUTOMATED PRE-STUDIO VERIFICATION GATES + PACK + SAVE + FBX EXPORTS
# ==============================================================================
def verify_all_m24b_gates():
    print("=== M2.4b AUTOMATED PRE-STUDIO VERIFICATION GATES ===")

    # 1. Cold & Dark Gate (Emission == 0.0 & 0 emission links)
    cold_objs = [
        bpy.data.objects["M3_Overhead_Stop_Box"],
        bpy.data.objects["M3_Front_Bulkhead_Props"],
        bpy.data.objects["M3_Interior_Decals"],
        bpy.data.objects["M3_Amman_Validator_Unit"],
        bpy.data.objects["M3_Validator_Screen"],
        bpy.data.objects["M3_Kentkart_Overhead_LCD"],
    ] + [o for o in bpy.data.collections["M4_Driver_Cockpit"].objects if o.type == "MESH"]
    checked = set()
    for o in cold_objs:
        for m in o.data.materials:
            if not m or m.name in checked: continue
            checked.add(m.name)
            if m.use_nodes and m.node_tree:
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        es = n.inputs["Emission Strength"].default_value
                        assert es == 0.0, f"COLD/DARK FAIL: {m.name} Emission={es}"
                        assert not n.inputs["Emission Color"].is_linked, f"EMISSION LINK FAIL: {m.name}"
                        assert not n.inputs["Emission Strength"].is_linked, f"EMISSION STR LINK FAIL: {m.name}"
    print(f"[PASS] Cold & Dark Gate: {len(checked)} materials verified Emission=0.0 & 0 links")

    # 2. Rear Floor & Front Wheel-Arch Clearance Gate
    flr = bpy.data.objects["M3_Cabin_Floor_And_Steps"]
    fpts = [flr.matrix_world @ v.co for v in flr.data.vertices]
    y_max = max(p.y for p in fpts)
    low_rear = [p for p in fpts if p.y > 1.70 and p.z < 0.45]
    assert y_max <= 5.760, f"Rear floor Y_max={y_max:.4f} > 5.760"
    assert len(low_rear) == 0, f"Rear low slab verts aft of Y=1.70: {len(low_rear)}"

    ww_bad = []
    for oname in ("M3_Cabin_Floor_And_Steps", "M3_Cabin_Walls_And_Trim"):
        o = bpy.data.objects[oname]
        mw_o = o.matrix_world
        for v in o.data.vertices:
            p = mw_o @ v.co
            if -4.05 <= p.y <= -2.58 and p.z < 1.05 and abs(p.x) > 0.875:
                r = math.hypot(p.y - AXLE_Y, p.z - AXLE_Z)
                if r < 0.555:
                    ww_bad.append((oname, "vert", p.x, p.y, p.z, r))
        # Also verify face centroids so no coarse triangle chord ever dips inside the R=0.550m black liner barrel!
        for poly in o.data.polygons:
            p = mw_o @ poly.center
            if -4.05 <= p.y <= -2.58 and p.z < 1.05 and abs(p.x) > 0.880:
                r = math.hypot(p.y - AXLE_Y, p.z - AXLE_Z)
                if r < 0.552:
                    ww_bad.append((oname, "face", p.x, p.y, p.z, r))
    assert len(ww_bad) == 0, f"Front wheel-arch intrusion: {len(ww_bad)} elems, min_r={min(b[5] for b in ww_bad):.4f}"
    print(f"[PASS] Rear Floor & Front Wheel-Arch Gate: rear Y_max={y_max:.4f}m, 0 low-rear verts, 0 wheel-arch intrusions")

    # 3. Front Door Opening Clearance Gate (0 -> 90 deg inward vs trimmed front overhead header soffit)
    ceil = bpy.data.objects["M3_Cabin_Ceiling_And_Lighting"]
    # Collect header soffit vertices below Z=2.54 m in front doorway zone (Y < -4.25, X < -0.50)
    hdr_pts = [ceil.matrix_world @ v.co for v in ceil.data.vertices
               if (ceil.matrix_world @ v.co).y < -4.25 and (ceil.matrix_world @ v.co).x < -0.50 and (ceil.matrix_world @ v.co).z < 2.54]
    for dname, sign in [("M2_Door_Front_LeafF", +1.0), ("M2_Door_Front_LeafR", -1.0)]:
        d = bpy.data.objects[dname]
        orig_e = d.rotation_euler.copy()
        min_clr = 999.0
        for deg in (0, 30, 60, 90):
            d.rotation_euler = (0.0, 0.0, math.radians(sign * deg))
            bpy.context.view_layer.update()
            dpts = [d.matrix_world @ v.co for v in d.data.vertices if (d.matrix_world @ v.co).z > 2.15]
            for dp in dpts:
                for hp in hdr_pts:
                    dist = (dp - hp).length
                    if dist < min_clr:
                        min_clr = dist
        d.rotation_euler = orig_e
        assert min_clr >= 0.025, f"{dname} clips trimmed header soffit: min_clr={min_clr*1000:.1f}mm < 25mm"
        print(f"  {dname} 0..90 deg inward swing min clearance to trimmed header soffit: {min_clr*1000:.1f} mm (>= 25 mm)")
    bpy.context.view_layer.update()
    print("[PASS] Front Door Opening Clearance Gate: both front door leaves >= 25 mm clear of header soffit")

    # 4. Manifold & Poly Gate across ALL M1/M2/M3/M4 objects
    for oname in ("M3_Interior_Decals", "M3_Overhead_Stop_Box"):
        o = bpy.data.objects[oname]
        bm = bmesh.new(); bm.from_mesh(o.data)
        nm = sum(1 for e in bm.edges if not e.is_manifold)
        bm.free()
        assert nm == 0, f"MANIFOLD FAIL: {oname} has {nm}"

    for cname in ("M1_Exterior_Shell", "M2_Movable_Exterior", "M3_Interior_Cabin", "M4_Driver_Cockpit"):
        for o in bpy.data.collections[cname].objects:
            if o.type != "MESH": continue
            tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
            assert tris <= 9450, f"POLY CAP FAIL: {cname}/{o.name} has {tris} tris > 9450"
    print("[PASS] Manifold & Poly Gate: ALL M1/M2/M3/M4 objects <= 9,450 tris & modified decals/boxes 0 non-manifold")


def _export_fbx(col_name, fbx_name):
    col = bpy.data.collections[col_name]
    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
        if o.type == "MESH":
            o.select_set(True)
    out_p = os.path.join(EXPORT_DIR, fbx_name)
    time.sleep(0.35)
    bpy.ops.export_scene.fbx(
        filepath=out_p,
        use_selection=True,
        axis_forward="-Y",
        axis_up="Z",
        bake_space_transform=False,
        path_mode="COPY",
        embed_textures=True,
    )
    print(f"  Exported {fbx_name} ({os.path.getsize(out_p):,} bytes)")


def main(save_and_export=True):
    import sys, importlib
    sys.path.insert(0, r"C:\BRT Project\tools\blender")
    import build_partition_tv_and_decals as bptd
    importlib.reload(bptd)

    fix1_rear_floor_peek()
    bptd.build_interior_decals()  # Fix 2: White-backed window stickers + remove curb-header rules sticker
    fix3_front_wheel_arches()
    fix4_front_door_header_cutout()
    fix5_and_fix6_header_props_and_stop_box()

    bpy.context.view_layer.update()
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            for sp in area.spaces:
                if sp.type == "VIEW_3D":
                    sp.shading.type = "MATERIAL"

    verify_all_m24b_gates()

    if save_and_export:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
        _export_fbx("M1_Exterior_Shell", "KingLong_XMQ6127AGW_M1_Shell.fbx")
        _export_fbx("M3_Interior_Cabin", "KingLong_XMQ6127AGW_M3_Interior.fbx")
        print("Saved .blend & exported refreshed M1_Shell.fbx & M3_Interior.fbx OK")


if __name__ == "__main__":
    main(save_and_export=True)
