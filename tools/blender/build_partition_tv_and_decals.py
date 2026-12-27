"""Build M2.4 Solid Driver Partition, Relocated Destination TV, Bilingual Interior Stickers & Full Verification Suite.

Targets:
  - Step 3A: Make M3_Driver_Partition 100% solid MAT_Cabin_Wall_LightGray (remove glass + black frame & glass slots,
             keep aisle pillar X=+0.140 m & yellow vertical grab handle intact).
  - Step 3B: Relocate M3_Kentkart_Overhead_LCD onto upper passenger-facing (+Y) solid face of M3_Driver_Partition
             (Origin = (+0.6800, -3.9350, +1.9600), -4 deg tilt, VESA wall mount, Cold & Dark Emission = 0.0).
  - Step 5:  Build M3_Interior_Decals (closed manifold 1.2 mm plaques snapped +2 mm proud of host walls/glass/floor,
             Emission = 0.0) for wheelchair wall x2, wheelchair floor, 4x priority seating, 4x emergency exits,
             6x safety hammer decals, and 2x cabin rules strips.
  - Step 6:  Run all M2.4 automated gates, pack all textures, save .blend, and export M1_Shell, M2_Movables, M3_Interior FBXs.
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

COL_M3 = "M3_Interior_Cabin"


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


def _remove_obj(name):
    o = bpy.data.objects.get(name)
    if o:
        m = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if m and m.users == 0:
            bpy.data.meshes.remove(m)


def _add_box(bm, center, size, mat_idx, rot_mat=None, uv_layer=None, front_face_idx=None):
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
    for fi_i, fi in enumerate(fidxs):
        f = bm.faces.new([vs[i] for i in fi])
        f.material_index = mat_idx
        f.smooth = False
        if uv_layer is not None:
            for k, lp in enumerate(f.loops):
                lp[uv_layer].uv = fuvs[k] if (front_face_idx is not None and fi_i == front_face_idx) else (0.02, 0.02)


# ==============================================================================
# STEP 3A — SOLIDIFY M3_Driver_Partition (100% Solid Light-Gray Bulkhead)
# ==============================================================================
def solidify_driver_partition():
    part = bpy.data.objects["M3_Driver_Partition"]
    bm = bmesh.new()
    bm.from_mesh(part.data)
    mw = part.matrix_world
    inv = mw.inverted()

    # Keep ONLY aisle vertical pillar (X in [0.13, 0.255], Z=[0.34, 2.49]) & yellow grab handle (MAT_Safety_Yellow)
    # Delete lower wall, top header, window post, black frame, and clear glass, then build ONE continuous solid wall!
    keep_mats = {"MAT_Safety_Yellow", "MAT_Seat_Trim_DarkGray", "MAT_Trim_Silver_Satin"}
    vis = set()
    to_delete = []
    for f in bm.faces:
        if f.index in vis:
            continue
        q = [f]; comp = []; vis.add(f.index)
        while q:
            c = q.pop(); comp.append(c)
            for e in c.edges:
                for lf in e.link_faces:
                    if lf.index not in vis:
                        vis.add(lf.index); q.append(lf)
        mats = set(part.data.materials[c.material_index].name for c in comp if c.material_index < len(part.data.materials) and part.data.materials[c.material_index])
        pts = [mw @ v.co for c in comp for v in c.verts]
        bx0, bx1 = min(p.x for p in pts), max(p.x for p in pts)
        bz0, bz1 = min(p.z for p in pts), max(p.z for p in pts)

        # Keep aisle pillar (X ~ [0.140, 0.245], full height 0.346..2.480) & aisle grab handle (X < 0.139)
        if mats & keep_mats or bx0 < 0.139:
            continue
        if bx0 <= 0.155 and bx1 <= 0.265 and bz0 <= 0.36 and bz1 >= 2.45 and "MAT_Cabin_Wall_LightGray" in mats:
            continue
        to_delete.extend(comp)

    if to_delete:
        bmesh.ops.delete(bm, geom=to_delete, context="FACES")

    # Find MAT_Cabin_Wall_LightGray slot index
    wall_mat = bpy.data.materials["MAT_Cabin_Wall_LightGray"]
    wall_idx = None
    for i, m in enumerate(part.data.materials):
        if m == wall_mat:
            wall_idx = i
            break
    if wall_idx is None:
        part.data.materials.append(wall_mat)
        wall_idx = len(part.data.materials) - 1

    # Add ONE continuous, flush, watertight solid bulkhead panel:
    # X = [+0.245, +1.212] (meets aisle pillar seamlessly), Y = [-4.052, -3.988], Z = [+0.346, +2.480]
    uv_l = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    _add_box(bm, (0.7285, -4.0200, 1.4130), (0.9670, 0.0640, 2.1340), wall_idx, uv_layer=uv_l)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    assert nm == 0, f"M3_Driver_Partition non-manifold: {nm}"
    bm.to_mesh(part.data)
    bm.free()

    # Restore MAT_Safety_Yellow on aisle vertical grab handle (X < 0.145, Z in [1.20, 1.85]) & strip unused slots safely!
    # NOTE: Must append new_mats BEFORE assigning polygon material_index because materials.clear() resets indices to 0!
    yel_mat = bpy.data.materials["MAT_Safety_Yellow"]
    part.data.materials.clear()
    part.data.materials.append(wall_mat)  # 0
    part.data.materials.append(yel_mat)   # 1
    for p in part.data.polygons:
        c_w = mw @ p.center
        if c_w.x < 0.139 or (c_w.x < 0.144 and 1.22 <= c_w.z <= 1.83):
            p.material_index = 1
        else:
            p.material_index = 0
    part.data.update()

    tris = sum(len(p.vertices) - 2 for p in part.data.polygons)
    print(f"  Solidified M3_Driver_Partition: {tris} tris, mats={[m.name for m in part.data.materials]}, non_manifold=0")


# ==============================================================================
# STEP 3B — RELOCATE M3_Kentkart_Overhead_LCD ONTO SOLID DRIVER PARTITION (+Y)
# ==============================================================================
def relocate_kentkart_tv():
    col = bpy.data.collections[COL_M3]
    name = "M3_Kentkart_Overhead_LCD"
    _remove_obj(name)

    # Cold & Dark powered-off reflective LCD screen material (SurfaceGui ready, Emission = 0.0)
    m_scr = bpy.data.materials.get("MAT_Screen_Kentkart_LCD") or bpy.data.materials.new("MAT_Screen_Kentkart_LCD")
    m_scr.use_nodes = True
    nt = m_scr.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.016, 0.020, 0.026, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_scr.diffuse_color = (0.020, 0.025, 0.032, 1.0)

    m_bezel = bpy.data.materials.get("MAT_Column_Shroud_Plastic") or bpy.data.materials["MAT_Trim_Dark_Rubber"]

    # Local axes: +Z = screen normal pointing +Y (rearward down cabin aisle, tilted -4 deg downward!),
    # +X = left-to-right for passengers looking forward (-Y) -> world -X!
    # +Y = up along screen face -> tilts slightly +Y at top
    tilt = math.radians(-4.0)
    # Normal pointing rearward (+Y) and slightly downward (-Z)
    n_tv = Vector((0.0, math.cos(tilt), math.sin(tilt))).normalized()
    u_tv = Vector((-1.0, 0.0, 0.0))  # passenger looking forward (-Y) sees +u_tv on their RIGHT
    v_tv = n_tv.cross(u_tv).normalized()
    # Wait: check u_tv x v_tv == n_tv!
    # (-1,0,0) x (0, -sin, cos) = (0, cos, sin) = n_tv! Wait: (-1,0,0) x (0, -s, c):
    # x = 0; y = -( -1*c - 0 ) = +c; z = (-1)*(-s) = +s -> (0, cos, sin) = n_tv! EXACT!
    rot_m = Matrix((
        (u_tv.x, v_tv.x, n_tv.x),
        (u_tv.y, v_tv.y, n_tv.y),
        (u_tv.z, v_tv.z, n_tv.z),
    ))
    assert abs(rot_m.determinant() - 1.0) < 1e-4

    # Origin = (+0.6800, -3.9350, +1.9600)
    # Housing: 0.68 W x 0.39 H x 0.038 D (local Z in [-0.019, +0.019])
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")

    W, H, D = 0.680, 0.390, 0.038
    hw, hh, hd = W * 0.5, H * 0.5, D * 0.5
    bw = 0.022  # 22 mm slim bezel border around LCD

    # Main rear housing slab (mat 0: matte-black bezel)
    _add_box(bm, (0.0, 0.0, -0.002), (W, H, D - 0.004), 0, uv_layer=uv_l)
    # 4 slim front bezel frame rails proud by +4 mm around active LCD recess (mat 0)
    _add_box(bm, (0.0, +hh - bw * 0.5, +hd - 0.001), (W, bw, 0.008), 0, uv_layer=uv_l)  # top
    _add_box(bm, (0.0, -hh + bw * 0.5, +hd - 0.001), (W, bw, 0.008), 0, uv_layer=uv_l)  # bottom
    _add_box(bm, (-hw + bw * 0.5, 0.0, +hd - 0.001), (bw, H - 2 * bw, 0.008), 0, uv_layer=uv_l)  # left
    _add_box(bm, (+hw - bw * 0.5, 0.0, +hd - 0.001), (bw, H - 2 * bw, 0.008), 0, uv_layer=uv_l)  # right

    # Clean 0..1 UV powered-off LCD screen slab seated inside bezel (mat 1: MAT_Screen_Kentkart_LCD)
    _add_box(bm, (0.0, 0.0, +hd - 0.0025), (W - 2 * bw - 0.002, H - 2 * bw - 0.002, 0.003), 1, uv_layer=uv_l, front_face_idx=1)

    # Compact matte-black rear VESA wall-mount bracket anchoring flush into M3_Driver_Partition (Y = -3.988 m)
    # Origin Y = -3.935 -> distance to Y = -3.988 is 53 mm along -Y (-Z local)
    _add_box(bm, (0.0, 0.0, -0.038), (0.240, 0.160, 0.044), 0, uv_layer=uv_l)
    _add_box(bm, (0.0, 0.0, -0.056), (0.280, 0.200, 0.010), 0, uv_layer=uv_l)  # wall plate flush at Y=-3.991

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    assert nm == 0, f"{name} non-manifold: {nm}"
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(m_bezel)  # 0
    mesh.materials.append(m_scr)    # 1

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = Vector((+0.6800, -3.9350, +1.9600))
    obj.rotation_euler = rot_m.to_euler("XYZ")
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    print(f"  Relocated {name}: {tris} tris, Origin=(+0.6800, -3.9350, +1.9600), rot_deg={tuple(round(math.degrees(v),2) for v in obj.rotation_euler)}, non_manifold=0")


# ==============================================================================
# STEP 5 — AUTHENTIC BILINGUAL AMMAN BRT INTERIOR STICKERS (M3_Interior_Decals)
# ==============================================================================
def _make_sticker_mat(mat_name, png_name, backface_cull=False):
    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_image_packed(os.path.join(CABIN_TEX, png_name))
    tex.image.colorspace_settings.name = "sRGB"
    tex.extension = "CLIP"
    bsdf.inputs["Roughness"].default_value = 0.32
    bsdf.inputs["Specular IOR Level"].default_value = 0.40
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.8, 0.8, 0.85, 1.0)
    mat.use_backface_culling = backface_cull
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    return mat


def _make_white_backing_mat():
    mat = bpy.data.materials.get("MAT_Sticker_White_Backing") or bpy.data.materials.new("MAT_Sticker_White_Backing")
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.92, 0.93, 0.94, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.45
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (0.92, 0.93, 0.94, 1.0)
    mat.use_backface_culling = True
    return mat


def _ray_surface(obj_names, origin_pt, ray_dir, fallback_pt):
    """Raycast from inside cabin outward to snap decal flush +2.0 mm proud of actual host wall/glass."""
    best_dist = 1e9
    best_pt = None
    rd_w = Vector(ray_dir).normalized()
    ro_w = Vector(origin_pt)
    for oname in obj_names:
        o = bpy.data.objects.get(oname)
        if not o:
            continue
        inv = o.matrix_world.inverted()
        ok, loc, _, _ = o.ray_cast(inv @ ro_w, (inv.to_3x3() @ rd_w).normalized())
        if ok:
            wp = o.matrix_world @ loc
            d = (wp - ro_w).length
            if 0.01 < d < best_dist:
                best_dist = d
                best_pt = wp
    if best_pt is not None:
        return best_pt - rd_w * 0.0022  # 2.2 mm proud inward toward cabin!
    return Vector(fallback_pt)


def _add_decal_plaque(bm, uv_l, center, right_vec, up_vec, normal_vec, w, h, mat_idx, thick=0.0012, back_mat_idx=None):
    """Add a closed manifold decal plaque; when back_mat_idx is set (glass decals), outer/rim faces are opaque white."""
    u = Vector(right_vec).normalized()
    v = Vector(up_vec).normalized()
    n = Vector(normal_vec).normalized()
    if u.cross(v).dot(n) < 0:
        u = -u
    rot = Matrix(((u.x, v.x, n.x), (u.y, v.y, n.y), (u.z, v.z, n.z)))
    c = Vector(center) + n * (thick * 0.5)
    hx, hy, hz = w * 0.5, h * 0.5, thick * 0.5
    local = [
        Vector((-hx, -hy, -hz)), Vector((+hx, -hy, -hz)),
        Vector((+hx, +hy, -hz)), Vector((-hx, +hy, -hz)),
        Vector((-hx, -hy, +hz)), Vector((+hx, -hy, +hz)),
        Vector((+hx, +hy, +hz)), Vector((-hx, +hy, +hz)),
    ]
    vs = [bm.verts.new(c + (rot @ p)) for p in local]
    fidxs = [
        (0, 3, 2, 1),  # 0: -Z (exterior-facing outer backing!)
        (4, 5, 6, 7),  # 1: +Z (cabin-facing readable front!)
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    fuvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for fi_i, fi in enumerate(fidxs):
        f = bm.faces.new([vs[i] for i in fi])
        f.material_index = mat_idx if (fi_i == 1 or back_mat_idx is None) else back_mat_idx
        f.smooth = False
        for k, lp in enumerate(f.loops):
            lp[uv_l].uv = fuvs[k] if fi_i == 1 else (0.02, 0.02)


def build_interior_decals():
    col = bpy.data.collections[COL_M3]
    name = "M3_Interior_Decals"
    _remove_obj(name)

    mats = [
        _make_sticker_mat("MAT_Sticker_Wheelchair_Bay",   "sticker_wheelchair_bay.png",   backface_cull=True),  # 0
        _make_sticker_mat("MAT_Sticker_Wheelchair_Floor", "sticker_wheelchair_floor.png", backface_cull=False), # 1
        _make_sticker_mat("MAT_Sticker_Priority_Seat",    "sticker_priority_seat.png",    backface_cull=False), # 2
        _make_sticker_mat("MAT_Sticker_Emergency_Exit",   "sticker_emergency_exit.png",   backface_cull=True),  # 3
        _make_sticker_mat("MAT_Sticker_Safety_Hammer",    "sticker_safety_hammer.png",    backface_cull=True),  # 4
        _make_sticker_mat("MAT_Sticker_Cabin_Rules",      "sticker_cabin_rules.png",      backface_cull=False), # 5
        _make_white_backing_mat(),                                                                              # 6
    ]
    WHITE_BACK = 6

    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")

    # 1. Wheelchair & Stroller Space Wall Placards (bare wall Y=+0.68 & white-backed window sticker Y=-0.15!)
    p_wc1 = _ray_surface(["M3_Cabin_Walls_And_Trim", "M1_Body_Shell_Base"], (0.5, +0.68, 0.96), (1, 0, 0), (1.202, +0.68, 0.96))
    _add_decal_plaque(bm, uv_l, p_wc1, (0, -1, 0), (0, 0, 1), (-1, 0, 0), 0.26, 0.26, 0, thick=0.0012)

    p_wc2 = _ray_surface(["M1_Glass_Side"], (0.5, -0.15, 1.56), (1, 0, 0), (1.240, -0.15, 1.56))
    _add_decal_plaque(bm, uv_l, p_wc2, (0, -1, 0), (0, 0, 1), (-1, 0, 0), 0.22, 0.22, 0, thick=0.0006, back_mat_idx=WHITE_BACK)

    # 2. Wheelchair Bay Floor Marking (flat on Z = 0.346 m floor, +2.5 mm proud, facing +Z)
    _add_decal_plaque(bm, uv_l, (0.74, -0.15, 0.3485), (0, -1, 0), (-1, 0, 0), (0, 0, 1), 0.52, 0.52, 1)

    # 3. Four Blue Circular Priority / Elderly Seating Stickers on both lower side walls
    for (sx, sy, sz) in [(-1, -2.18, 0.92), (+1, -2.18, 0.92), (-1, -1.38, 0.92), (+1, -1.38, 0.92)]:
        p = _ray_surface(["M3_Cabin_Walls_And_Trim", "M1_Body_Shell_Base"], (0.0, sy, sz), (sx, 0, 0), (sx * 1.202, sy, sz))
        right_v = (0, 1, 0) if sx < 0 else (0, -1, 0)
        _add_decal_plaque(bm, uv_l, p, right_v, (0, 0, 1), (-sx, 0, 0), 0.14, 0.14, 2)

    # 4. Four Bilingual Emergency Exit Window Stickers (opaque plain white exterior vinyl backing, 0.6 mm thick!)
    for (sx, sy, sz) in [(-1, -2.35, 1.58), (+1, -2.35, 1.58), (-1, +0.85, 1.58), (+1, +0.85, 1.58)]:
        p = _ray_surface(["M1_Glass_Side"], (0.0, sy, sz), (sx, 0, 0), (sx * 1.240, sy, sz))
        right_v = (0, 1, 0) if sx < 0 else (0, -1, 0)
        _add_decal_plaque(bm, uv_l, p, right_v, (0, 0, 1), (-sx, 0, 0), 0.28, 0.14, 3, thick=0.0006, back_mat_idx=WHITE_BACK)

    # 5. Six Compact Blue Safety Hammer Decals right next to all 6 red hammers (white exterior backing if glass!)
    for sx in (-1, +1):
        for hy in (-2.60, +0.62, +3.40):
            p = _ray_surface(["M3_Cabin_Walls_And_Trim", "M1_Side_Pillars_Curb", "M1_Side_Pillars_Driver", "M1_Glass_Side"], (0.0, hy, 2.02), (sx, 0, 0), (sx * 1.202, hy, 2.02))
            right_v = (0, 1, 0) if sx < 0 else (0, -1, 0)
            _add_decal_plaque(bm, uv_l, p, right_v, (0, 0, 1), (-sx, 0, 0), 0.10, 0.055, 4, thick=0.0006, back_mat_idx=WHITE_BACK)

    # 6. Bilingual Cabin Rules Prohibitory Strip on solid M3_Driver_Partition directly below relocated TV!
    _add_decal_plaque(bm, uv_l, (0.680, -3.986, 1.620), (-1, 0, 0), (0, 0, 1), (0, 1, 0), 0.42, 0.155, 5)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    assert nm == 0, f"{name} non-manifold: {nm}"
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    print(f"  Built {name}: 18 bilingual decals (all window stickers white-backed!), {tris} tris, non_manifold=0")


# ==============================================================================
# STEP 6 — AUTOMATED M2.4 VERIFICATION GATES, PACK, SAVE & 3 FBX EXPORTS
# ==============================================================================
def _obj_world_bbox(obj):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    return (
        min(p.x for p in pts), max(p.x for p in pts),
        min(p.y for p in pts), max(p.y for p in pts),
        min(p.z for p in pts), max(p.z for p in pts),
    )


def _min_dist_pointcloud(obj_a, obj_b, filter_b=None):
    pa = [obj_a.matrix_world @ v.co for v in obj_a.data.vertices]
    pb = [obj_b.matrix_world @ v.co for v in obj_b.data.vertices]
    if filter_b:
        pb = [p for p in pb if filter_b(p)]
    if not pa or not pb:
        return 999.0
    # Fast bbox check + vertex distance
    min_d = 999.0
    for a in pa:
        for b in pb:
            d = (a - b).length
            if d < min_d:
                min_d = d
    return min_d


def verify_all_m24_assertions():
    print("=== M2.4 AUTOMATED VERIFICATION GATES ===")

    # 1. Cold & Dark Gate (Emission == 0.0 & 0 emission links) on M2.4 screens/machines + ALL M4_*
    cold_objs = [
        bpy.data.objects["M3_Amman_Validator_Unit"],
        bpy.data.objects["M3_Validator_Screen"],
        bpy.data.objects["M3_Sewoo_Printer"],
        bpy.data.objects["M3_Kentkart_Overhead_LCD"],
        bpy.data.objects["M1_Window_Frit_Dots"],
        bpy.data.objects["M3_Interior_Decals"],
    ] + [o for o in bpy.data.collections["M4_Driver_Cockpit"].objects if o.type == "MESH"]

    checked_mats = set()
    for o in cold_objs:
        for m in o.data.materials:
            if not m or m.name in checked_mats:
                continue
            checked_mats.add(m.name)
            if m.use_nodes and m.node_tree:
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        es = n.inputs["Emission Strength"].default_value
                        assert es == 0.0, f"COLD/DARK FAIL: {m.name} Emission={es}"
                        assert not n.inputs["Emission Color"].is_linked, f"EMISSION LINK FAIL: {m.name}"
                        assert not n.inputs["Emission Strength"].is_linked, f"EMISSION STR LINK FAIL: {m.name}"
    print(f"[PASS] Cold & Dark Gate: {len(checked_mats)} materials across M2.4 + M4 verified Emission=0.0")

    # 2. Driver Cab Door Swing Gate (0 -> -95 deg) vs new front-dash rail, validator post & M3_Amman_Validator_Unit
    door = bpy.data.objects["M4_Driver_Cab_Door"]
    val  = bpy.data.objects["M3_Amman_Validator_Unit"]
    st   = bpy.data.objects["M3_Cabin_Stanchions_And_Rails"]
    orig_e = door.rotation_euler.copy()
    for deg in (0, -30, -60, -95):
        door.rotation_euler = (0.0, 0.0, math.radians(deg))
        bpy.context.view_layer.update()
        d_val = _min_dist_pointcloud(door, val)
        # Filter stanchions to front-dash rail & validator post (Y < -5.15)
        d_rail = _min_dist_pointcloud(door, st, filter_b=lambda p: p.y < -5.15)
        assert d_val >= 0.010, f"Door @ {deg}deg clips validator: {d_val*1000:.1f}mm"
        assert d_rail >= 0.010, f"Door @ {deg}deg clips front-dash rail: {d_rail*1000:.1f}mm"
    door.rotation_euler = orig_e
    bpy.context.view_layer.update()
    print("[PASS] Driver Cab Door Swing Gate (0 -> -95 deg): clear of validator & front-dash yellow rail")

    # 3. Front Door LeafF / LeafR Clearance Gate vs front-dash rail, printer, assist rail & 2x frosted glass
    lf = bpy.data.objects["M2_Door_Front_LeafF"]
    lr = bpy.data.objects["M2_Door_Front_LeafR"]
    pr = bpy.data.objects["M3_Sewoo_Printer"]
    d_lf_pr = _min_dist_pointcloud(lf, pr)
    d_lf_rail = _min_dist_pointcloud(lf, st, filter_b=lambda p: p.y < -5.15 and p.z < 1.30)
    d_lr_assist = _min_dist_pointcloud(lr, st, filter_b=lambda p: -4.34 < p.y < -4.22 and p.x < -1.05)
    d_lr_mod = _min_dist_pointcloud(lr, st, filter_b=lambda p: -3.90 < p.y < -3.78)
    assert d_lf_pr >= 0.15, f"LeafF too close to printer: {d_lf_pr*1000:.1f}mm"
    assert d_lf_rail >= 0.012, f"LeafF clips front-dash rail: {d_lf_rail*1000:.1f}mm"
    assert d_lr_assist >= 0.040, f"LeafR too close to assist rail: {d_lr_assist*1000:.1f}mm (<40mm)"
    assert d_lr_mod >= 0.40, f"LeafR too close to 2x modesty panel: {d_lr_mod*1000:.1f}mm"
    print(f"[PASS] Front Door Clearance Gate: LeafF->Printer={d_lf_pr*1000:.0f}mm, LeafF->Rail={d_lf_rail*1000:.1f}mm, LeafR->Assist={d_lr_assist*1000:.1f}mm, LeafR->2xModesty={d_lr_mod*1000:.0f}mm")

    # 4. Solid Partition Gate (ZERO glass material slots on M3_Driver_Partition)
    part = bpy.data.objects["M3_Driver_Partition"]
    for m in part.data.materials:
        assert m is not None and "Glass" not in m.name and "Mask" not in m.name, f"Partition still has glass/mask mat: {m}"
    print(f"[PASS] Solid Partition Gate: M3_Driver_Partition mats={[m.name for m in part.data.materials]} (0 glass)")

    # 5. Manifold & <= 9,450 Tri Gate across ALL M1/M2/M3/M4 objects
    must_be_manifold = [
        "M1_Window_Frit_Dots",
        "M3_Driver_Partition", "M3_Kentkart_Overhead_LCD",
        "M3_Amman_Validator_Unit", "M3_Validator_Screen", "M3_Sewoo_Printer", "M3_Interior_Decals",
    ]
    for oname in must_be_manifold:
        o = bpy.data.objects[oname]
        bm = bmesh.new(); bm.from_mesh(o.data)
        nm = sum(1 for e in bm.edges if not e.is_manifold)
        bm.free()
        assert nm == 0, f"MANIFOLD FAIL: {oname} has {nm} non-manifold edges"
    # Verify 0 non-manifold edges on M2.4 added rails & M2 door frit faces
    st_bm = bmesh.new(); st_bm.from_mesh(bpy.data.objects["M3_Cabin_Stanchions_And_Rails"].data)
    tl = st_bm.faces.layers.int.get("m24_rail_tag")
    assert tl is not None
    nm_st_new = sum(1 for e in st_bm.edges if (not e.is_manifold) and any(f[tl] == 1 for f in e.link_faces))
    st_bm.free()
    assert nm_st_new == 0, f"M3_Cabin_Stanchions_And_Rails M2.4 rail non-manifold: {nm_st_new}"
    for dname in ("M2_Door_Front_LeafF", "M2_Door_Front_LeafR", "M2_Door_Mid_LeafF", "M2_Door_Mid_LeafR"):
        do = bpy.data.objects[dname]
        fidx = next(i for i, m in enumerate(do.data.materials) if m and m.name == "MAT_Window_Frit_Dots")
        dbm = bmesh.new(); dbm.from_mesh(do.data)
        nm_df = sum(1 for e in dbm.edges if (not e.is_manifold) and any(f.material_index == fidx for f in e.link_faces))
        dbm.free()
        assert nm_df == 0, f"{dname} frit non-manifold: {nm_df}"

    for cname in ("M1_Exterior_Shell", "M2_Movable_Exterior", "M3_Interior_Cabin", "M4_Driver_Cockpit"):
        col = bpy.data.collections[cname]
        for o in col.objects:
            if o.type != "MESH":
                continue
            tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
            assert tris <= 9450, f"POLY CAP FAIL: {cname}/{o.name} has {tris} tris > 9450"
    print("[PASS] Manifold & Poly Gate: all M2.4 modified/new objects 0 non-manifold & ALL M1/M2/M3/M4 <= 9,450 tris")


def _export_collection_fbx(col_name, fbx_name):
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
    solidify_driver_partition()
    relocate_kentkart_tv()
    build_interior_decals()

    bpy.context.view_layer.update()
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            for sp in area.spaces:
                if sp.type == "VIEW_3D":
                    sp.shading.type = "MATERIAL"

    verify_all_m24_assertions()

    if save_and_export:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
        _export_collection_fbx("M1_Exterior_Shell",   "KingLong_XMQ6127AGW_M1_Shell.fbx")
        _export_collection_fbx("M2_Movable_Exterior", "KingLong_XMQ6127AGW_M2_Movables.fbx")
        _export_collection_fbx("M3_Interior_Cabin",   "KingLong_XMQ6127AGW_M3_Interior.fbx")
        print("Saved .blend & exported M1_Shell, M2_Movables, M3_Interior FBXs OK (M4 untouched!)")


if __name__ == "__main__":
    main(save_and_export=True)
