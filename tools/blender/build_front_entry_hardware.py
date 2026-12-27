"""Build M2.4 Front-Entry Hardware, Cold & Dark Validator/Printer, Entrance Railings & 2x Frosted Glass Panel.

Targets inside M3_Interior_Cabin:
  1. M3_Cabin_Stanchions_And_Rails (idempotently tagged via face int layer 'm24_rail_tag'):
     - Proud curved safety-yellow front-dash entrance rail (R=0.018m) w/ bolted split clamps, hex bolts,
       driver-side post tight against dash pedestal (+0.110, -5.240, 0.346..1.050), horizontal bulkhead rail
       clearing M2_Door_Front_LeafF, and validator mounting arch.
     - 2x Frosted Glass Modesty Panel + top/bottom clamped yellow rails at front edge of front-right
       wheelhouse (Y = -3.840 m, X = -1.160 .. -0.390 m, Z = +0.625 .. +1.380 m, 45 mm clear above Z=0.580 step).
     - Front-right entrance vertical stanchion (X = -0.350, Y = -3.840, Z = 0.346..2.180) w/ foam grip sleeve.
     - Door-side entrance assist grab rail (X = -1.140, Y = -4.280, Z = 0.68..1.85), >=40 mm clear of LeafR.
  2. M3_Amman_Validator_Unit (standalone, Origin=(+0.0200, -5.3400, +1.1850), 45 deg yaw, Cold & Dark Emission=0.0)
  3. M3_Validator_Screen     (standalone 132x98 mm blank SurfaceGui quad, +0.8 mm proud, Emission=0.0)
  4. M3_Sewoo_Printer        (standalone, Origin=(-0.2600, -5.4200, +1.0950), matte-black thermal printer)
  5. M3_Front_Bulkhead_Props (ensure MAT_Decal_Fire_Sign sits +3 mm proud & clearly visible above extinguisher)
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

COL_M3 = "M3_Interior_Cabin"
TEX_VALIDATOR = r"C:\BRT Project\assets\textures\cockpit\validator_front_cold_dark.png"
TAG_LAYER = "m24_rail_tag"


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


def _get_or_add_mat_slot(obj, mat):
    for i, m in enumerate(obj.data.materials):
        if m == mat:
            return i
    obj.data.materials.append(mat)
    return len(obj.data.materials) - 1


def _ensure_materials():
    # Validator housing dark slate polymer (Emission = 0.0)
    m_slate = bpy.data.materials.get("MAT_Validator_Body_Slate") or bpy.data.materials.new("MAT_Validator_Body_Slate")
    m_slate.use_nodes = True
    nt = m_slate.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.065, 0.072, 0.082, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.44
    bsdf.inputs["Specular IOR Level"].default_value = 0.42
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_slate.diffuse_color = (0.08, 0.088, 0.10, 1.0)

    # Validator front glass face (validator_front_cold_dark.png, Emission = 0.0)
    m_vface = bpy.data.materials.get("MAT_Validator_Front_Face") or bpy.data.materials.new("MAT_Validator_Front_Face")
    m_vface.use_nodes = True
    nt = m_vface.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_image_packed(TEX_VALIDATOR)
    tex.image.colorspace_settings.name = "sRGB"
    tex.extension = "CLIP"
    bsdf.inputs["Roughness"].default_value = 0.12
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_vface.diffuse_color = (0.03, 0.035, 0.042, 1.0)

    # Standalone blank powered-off LCD screen (SurfaceGui ready, Emission = 0.0)
    m_vscr = bpy.data.materials.get("MAT_Validator_Screen_Off") or bpy.data.materials.new("MAT_Validator_Screen_Off")
    m_vscr.use_nodes = True
    nt = m_vscr.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.016, 0.020, 0.026, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_vscr.diffuse_color = (0.02, 0.025, 0.032, 1.0)

    # Printer matte black & subtle dark-teal latch (Emission = 0.0)
    m_plastic = bpy.data.materials.get("MAT_Column_Shroud_Plastic")
    m_teal = bpy.data.materials.get("MAT_Printer_Latch_Teal") or bpy.data.materials.new("MAT_Printer_Latch_Teal")
    m_teal.use_nodes = True
    nt = m_teal.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.045, 0.14, 0.16, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.48
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_teal.diffuse_color = (0.06, 0.17, 0.19, 1.0)

    m_yellow = bpy.data.materials["MAT_Safety_Yellow"]
    m_silver = bpy.data.materials["MAT_Trim_Silver_Satin"]
    m_foam   = bpy.data.materials["MAT_Pole_Foam_Gray"]
    m_frost  = bpy.data.materials["MAT_Glass_Frosted_Modesty"]

    return m_slate, m_vface, m_vscr, m_plastic, m_teal, m_yellow, m_silver, m_foam, m_frost


def _add_tube_path(bm, pts, radius, segs, mat_idx, tag_layer=None, tag_val=1, cap_ends=True):
    """Add a closed smooth mitered tubular steel rail along 3D polyline pts."""
    n = len(pts)
    assert n >= 2
    vecs = [Vector(p) for p in pts]
    rings = []
    prev_u = None
    for i in range(n):
        if i == 0:
            tang = (vecs[1] - vecs[0]).normalized()
        elif i == n - 1:
            tang = (vecs[-1] - vecs[-2]).normalized()
        else:
            t0 = (vecs[i] - vecs[i - 1]).normalized()
            t1 = (vecs[i + 1] - vecs[i]).normalized()
            tang = t0 + t1
            tang = tang.normalized() if tang.length > 1e-5 else t0

        if prev_u is None:
            ref = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
            u = tang.cross(ref).normalized()
        else:
            u = prev_u - tang * prev_u.dot(tang)
            if u.length < 1e-5:
                ref = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
                u = tang.cross(ref).normalized()
            else:
                u.normalize()
        v = tang.cross(u).normalized()
        prev_u = u

        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            p = vecs[i] + (u * math.cos(a) + v * math.sin(a)) * radius
            ring.append(bm.verts.new(p))
        rings.append(ring)

    new_faces = []
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx
            f.smooth = True
            new_faces.append(f)

    if cap_ends:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f0.material_index = mat_idx; f0.smooth = False; new_faces.append(f0)
        f1 = bm.faces.new(rings[-1])
        f1.material_index = mat_idx; f1.smooth = False; new_faces.append(f1)

    if tag_layer is not None:
        for f in new_faces:
            f[tag_layer] = tag_val
    return new_faces


def _add_box(bm, center, size, mat_idx, rot_mat=None, tag_layer=None, tag_val=1):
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
    fidxs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    new_f = []
    for fi in fidxs:
        f = bm.faces.new([vs[i] for i in fi])
        f.material_index = mat_idx
        f.smooth = False
        if tag_layer is not None:
            f[tag_layer] = tag_val
        new_f.append(f)
    return new_f


def _add_split_clamp(bm, center, axis_vec, r_pipe, mat_yellow_idx, mat_silver_idx, tag_layer):
    """Realistic cast split clamp collar + twin tiny silver hex bolts."""
    ax = Vector(axis_vec).normalized()
    p0 = Vector(center) - ax * 0.018
    p1 = Vector(center) + ax * 0.018
    _add_tube_path(bm, [p0, p1], r_pipe + 0.006, 12, mat_yellow_idx, tag_layer)
    # Bolted ear lug + silver hex bolt
    ref = Vector((0, 1, 0)) if abs(ax.y) < 0.8 else Vector((0, 0, 1))
    side = ax.cross(ref).normalized()
    ear_c = Vector(center) + side * (r_pipe + 0.010)
    _add_box(bm, ear_c, (0.016, 0.016, 0.022), mat_yellow_idx, tag_layer=tag_layer)
    # Tiny silver bolt head
    b_p0 = ear_c + ax * 0.008
    b_p1 = ear_c + ax * 0.014
    _add_tube_path(bm, [b_p0, b_p1], 0.0038, 6, mat_silver_idx, tag_layer)


def _rounded_bend(p_prev, p_corner, p_next, r_bend, steps=5):
    """Replace sharp corner with smooth circular fillet polyline."""
    a, b, c = Vector(p_prev), Vector(p_corner), Vector(p_next)
    d0 = (a - b).normalized()
    d1 = (c - b).normalized()
    ang = d0.angle(d1)
    t_len = min(r_bend / max(0.2, math.tan(ang * 0.5)), (a - b).length * 0.45, (c - b).length * 0.45)
    p_start = b + d0 * t_len
    p_end = b + d1 * t_len
    pts = []
    for k in range(steps + 1):
        t = k / steps
        # Quadratic Bezier approximation of circular bend
        p = ((1 - t) ** 2) * p_start + 2 * (1 - t) * t * b + (t ** 2) * p_end
        pts.append(p)
    return pts


def build_entrance_rails_and_2x_modesty(m_yellow, m_silver, m_foam, m_frost):
    st_obj = bpy.data.objects["M3_Cabin_Stanchions_And_Rails"]
    idx_y = _get_or_add_mat_slot(st_obj, m_yellow)
    idx_s = _get_or_add_mat_slot(st_obj, m_silver)
    idx_f = _get_or_add_mat_slot(st_obj, m_foam)
    idx_g = _get_or_add_mat_slot(st_obj, m_frost)

    bm = bmesh.new()
    bm.from_mesh(st_obj.data)
    tag = bm.faces.layers.int.get(TAG_LAYER) or bm.faces.layers.int.new(TAG_LAYER)

    # Idempotency: delete previously added M2.4 rail/modesty faces
    old_f = [f for f in bm.faces if f[tag] == 1]
    if old_f:
        bmesh.ops.delete(bm, geom=old_f, context="FACES")

    # Transform helpers (M3_Cabin_Stanchions_And_Rails is at world origin)
    assert st_obj.matrix_world == Matrix.Identity(4), "Expected M3_Cabin_Stanchions_And_Rails at identity"

    # ------------------------------------------------------------------
    # STEP 1A: Proud Curved Safety-Yellow Front-Dash Entrance Rail
    # ------------------------------------------------------------------
    R_RAIL = 0.018
    # Bolted yellow floor flange + 4 tiny silver hex bolts at driver-side post base (+0.110, -5.240, 0.346)
    _add_tube_path(bm, [(0.110, -5.240, 0.346), (0.110, -5.240, 0.362)], 0.044, 14, idx_y, tag)
    for k in range(4):
        a = math.radians(45 + k * 90)
        bx = 0.110 + math.cos(a) * 0.032
        by = -5.240 + math.sin(a) * 0.032
        _add_tube_path(bm, [(bx, by, 0.361), (bx, by, 0.368)], 0.0038, 6, idx_s, tag)

    # ONE continuous smooth curved tube from floor post -> 45 mm elbow -> horizontal bulkhead rail -> A-pillar flange!
    raw_rail = [
        Vector((+0.110, -5.240, 0.346)),
        Vector((+0.110, -5.240, 1.050)),
        Vector((+0.020, -5.420, 1.050)),
        Vector((-0.440, -5.420, 1.050)),
        Vector((-0.560, -5.615, 1.050)),
        Vector((-1.060, -5.615, 1.050)),
        Vector((-1.095, -5.672, 1.050)),
    ]
    smooth_rail = [raw_rail[0]]
    for i in range(1, len(raw_rail) - 1):
        smooth_rail.extend(_rounded_bend(raw_rail[i - 1], raw_rail[i], raw_rail[i + 1], 0.048, steps=5))
    smooth_rail.append(raw_rail[-1])
    _add_tube_path(bm, smooth_rail, R_RAIL, 12, idx_y, tag)

    # Bulkhead flange at (-1.095, -5.672, 1.050)
    _add_tube_path(bm, [(-1.095, -5.676, 1.050), (-1.095, -5.658, 1.050)], 0.036, 12, idx_y, tag)

    # 2 horizontal yellow stand-off brackets cleanly clear of Fire Extinguisher sign (X in [-0.68, -0.36])!
    for sx, sy0 in [(-0.260, -5.420), (-0.760, -5.615)]:
        _add_tube_path(bm, [(sx, sy0, 1.050), (sx, -5.674, 1.050)], 0.014, 10, idx_y, tag)
        _add_tube_path(bm, [(sx, -5.676, 1.050), (sx, -5.660, 1.050)], 0.030, 10, idx_y, tag)
        _add_split_clamp(bm, (sx, sy0, 1.050), (1, 0, 0), R_RAIL, idx_y, idx_s, tag)

    # 3. Validator mounting arch rising from rail (+0.020, -5.420, 1.050) up to (+0.020, -5.360, 1.220)
    arch_pts = [
        Vector((+0.020, -5.420, 1.050)),
        Vector((+0.055, -5.390, 1.110)),
        Vector((+0.068, -5.375, 1.185)),
        Vector((+0.058, -5.382, 1.240)),
    ]
    _add_tube_path(bm, arch_pts, 0.015, 10, idx_y, tag)
    _add_split_clamp(bm, (+0.020, -5.420, 1.050), (0, 1, 0), R_RAIL, idx_y, idx_s, tag)
    _add_split_clamp(bm, (+0.064, -5.378, 1.185), (0, 0, 1), 0.015, idx_y, idx_s, tag)

    # ------------------------------------------------------------------
    # STEP 4A: 2x Frosted Glass Modesty Panel + Clamped Yellow Rails
    #          Front edge of front-right (-X) wheelhouse (Y = -3.878 m, strictly clear of FR wheel arch!)
    # ------------------------------------------------------------------
    Y_MOD = -3.878
    # Top horizontal yellow rail (Z = +1.380 m, X = -1.205 .. -0.350)
    _add_tube_path(bm, [(-1.205, Y_MOD, 1.380), (-0.350, Y_MOD, 1.380)], 0.017, 12, idx_y, tag)
    _add_tube_path(bm, [(-1.212, Y_MOD, 1.380), (-1.194, Y_MOD, 1.380)], 0.032, 10, idx_y, tag)

    # Bottom horizontal yellow rail (Z = +0.625 m, 45 mm clear above Z=0.580 step, X = -1.205 .. -0.350)
    _add_tube_path(bm, [(-1.205, Y_MOD, 0.625), (-0.350, Y_MOD, 0.625)], 0.017, 12, idx_y, tag)
    _add_tube_path(bm, [(-1.212, Y_MOD, 0.625), (-1.194, Y_MOD, 0.625)], 0.032, 10, idx_y, tag)
    # Short vertical stand-off feet onto Z = 0.580 step top
    for fx in (-1.060, -0.520):
        _add_tube_path(bm, [(fx, Y_MOD, 0.578), (fx, Y_MOD, 0.625)], 0.012, 8, idx_y, tag)

    # Frosted glass modesty pane (exact match to Y=-2.65 panel: 8mm thick, X=-1.160..-0.390, Z=0.650..1.355)
    _add_box(bm, (-0.775, Y_MOD, 1.0025), (0.770, 0.008, 0.705), idx_g, tag_layer=tag)

    # 4 Molded yellow + satin-silver glass-clamp brackets gripping pane to top & bottom rails
    for cx in (-1.080, -0.460):
        for cz, rail_z in [(0.656, 0.625), (1.349, 1.380)]:
            _add_box(bm, (cx, Y_MOD, cz), (0.038, 0.026, 0.034), idx_y, tag_layer=tag)
            _add_box(bm, (cx, Y_MOD, 0.5 * (cz + rail_z)), (0.026, 0.022, abs(cz - rail_z) + 0.012), idx_y, tag_layer=tag)
            # Small silver clamp pin
            _add_tube_path(bm, [(cx, Y_MOD - 0.015, cz), (cx, Y_MOD + 0.015, cz)], 0.0045, 8, idx_s, tag)

    # ------------------------------------------------------------------
    # STEP 4B: Front-Right Entrance Vertical Stanchion & Door Assist Rail
    # ------------------------------------------------------------------
    # 1. Front-right entrance vertical stanchion (X=-0.350, Y=-3.840, Z=0.346..2.180)
    _add_tube_path(bm, [(-0.350, Y_MOD, 0.346), (-0.350, Y_MOD, 2.180)], 0.018, 12, idx_y, tag)
    _add_tube_path(bm, [(-0.350, Y_MOD, 0.346), (-0.350, Y_MOD, 0.366)], 0.042, 12, idx_y, tag)
    # Join cleanly to right overhead longitudinal yellow rail (X=-0.480, Z=2.180)
    _add_tube_path(bm, [(-0.480, Y_MOD, 2.180), (-0.350, Y_MOD, 2.180)], 0.017, 10, idx_y, tag)
    _add_split_clamp(bm, (-0.350, Y_MOD, 1.380), (0, 0, 1), 0.018, idx_y, idx_s, tag)
    _add_split_clamp(bm, (-0.350, Y_MOD, 0.625), (0, 0, 1), 0.018, idx_y, idx_s, tag)
    # Dark-gray foam grip sleeve (Z=0.90..1.65)
    _add_tube_path(bm, [(-0.350, Y_MOD, 0.900), (-0.350, Y_MOD, 1.650)], 0.0215, 12, idx_f, tag)

    # 2. Door-side entrance assist grab rail (X=-1.140, aft front-door jamb Y=-4.280, Z=0.68..1.85)
    # Curves cleanly into top & bottom bolted jamb flanges at X=-1.205, >=75 mm aft of LeafR (Y_max=-4.355)!
    assist_raw = [
        Vector((-1.205, -4.280, 0.680)),
        Vector((-1.135, -4.280, 0.720)),
        Vector((-1.135, -4.280, 1.810)),
        Vector((-1.205, -4.280, 1.850)),
    ]
    assist_pts = [assist_raw[0]]
    assist_pts.extend(_rounded_bend(assist_raw[0], assist_raw[1], assist_raw[2], 0.032, steps=4))
    assist_pts.extend(_rounded_bend(assist_raw[1], assist_raw[2], assist_raw[3], 0.032, steps=4))
    assist_pts.append(assist_raw[-1])
    _add_tube_path(bm, assist_pts, 0.016, 12, idx_y, tag)
    for fz in (0.680, 1.850):
        _add_tube_path(bm, [(-1.212, -4.280, fz), (-1.196, -4.280, fz)], 0.030, 10, idx_y, tag)

    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f[tag] == 1])
    nm_new = sum(1 for e in bm.edges if (not e.is_manifold) and any(f[tag] == 1 for f in e.link_faces))
    assert nm_new == 0, f"M3_Cabin_Stanchions_And_Rails new M2.4 geometry non-manifold: {nm_new}"
    bm.to_mesh(st_obj.data)
    bm.free()
    st_obj.data.update()
    tris = sum(len(p.vertices) - 2 for p in st_obj.data.polygons)
    print(f"  Updated M3_Cabin_Stanchions_And_Rails: {tris} tris, new M2.4 non_manifold=0")


def build_validator_and_screen(col, m_slate, m_vface, m_vscr, m_yellow):
    """Build M3_Amman_Validator_Unit + standalone blank M3_Validator_Screen (Cold & Dark, Emission=0.0)."""
    _remove_obj("M3_Amman_Validator_Unit")
    _remove_obj("M3_Validator_Screen")

    # Local frame: +Z = outward normal (-0.7071, +0.7071, 0), +X = horizontal right across face, +Y = world +Z up
    n_val = Vector((-1.0, 1.0, 0.0)).normalized()
    v_val = Vector((0.0, 0.0, 1.0))
    u_val = v_val.cross(n_val).normalized()  # (-0.7071, -0.7071, 0) -> Wait: check det!
    # Wait: u_val x v_val = n_val -> u_val = v_val x n_val? Let's verify:
    # (0,0,1) x (-0.707, +0.707, 0) = (-0.707, -0.707, 0).
    # Then u x v = (-0.707, -0.707, 0) x (0, 0, 1) = (-0.707, +0.707, 0) = n_val! EXACT!
    # And from passenger viewing the front (+n_val facing viewer), +u_val points RIGHT! Let's check:
    # Viewer looking along -n_val = (+0.707, -0.707, 0) with up=(0,0,1):
    # right = look x up = (+0.707, -0.707, 0) x (0,0,1) = (-0.707, -0.707, 0) = +u_val! YES!
    rot_m = Matrix((
        (u_val.x, v_val.x, n_val.x),
        (u_val.y, v_val.y, n_val.y),
        (u_val.z, v_val.z, n_val.z),
    ))
    assert abs(rot_m.determinant() - 1.0) < 1e-4

    origin = Vector((+0.0200, -5.3400, +1.1850))

    # --- 1. M3_Amman_Validator_Unit (168 W x 282 H x 114 D mm) ---
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Rounded-rectangle profile helper in local XY
    def rrect_pts(hw, hh, rad, arc_segs=4):
        pts = []
        corners = [
            (+hw - rad, +hh - rad, 0.0, 90.0),
            (-hw + rad, +hh - rad, 90.0, 180.0),
            (-hw + rad, -hh + rad, 180.0, 270.0),
            (+hw - rad, -hh + rad, 270.0, 360.0),
        ]
        for (cx, cy, a0, a1) in corners:
            for k in range(arc_segs + 1):
                a = math.radians(a0 + (a1 - a0) * k / arc_segs)
                pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
        return pts

    # Loft sculpted 2-piece clamshell along local Z (from rear z=-0.057 to front bezel z=+0.057)
    # Includes crisp 2.0 mm central perimeter parting groove around z = -0.004..+0.002 and 4 mm recessed front pocket!
    stations = [
        # (z, hw, hh, rad)
        (-0.057, 0.068, 0.122, 0.012),  # tapered rear back
        (-0.048, 0.079, 0.136, 0.014),  # rear bevel
        (-0.004, 0.084, 0.141, 0.014),  # rear clamshell lip
        (-0.002, 0.082, 0.139, 0.014),  # central parting groove (2mm inset!)
        (+0.001, 0.082, 0.139, 0.014),  # central parting groove
        (+0.003, 0.084, 0.141, 0.014),  # front clamshell lip
        (+0.050, 0.084, 0.141, 0.014),  # front outer shoulder
        (+0.057, 0.078, 0.135, 0.013),  # front outer chamfer rim
        (+0.057, 0.074, 0.131, 0.010),  # front inner bezel lip
        (+0.053, 0.073, 0.130, 0.010),  # 4 mm recessed glass pocket seat!
    ]
    rings = []
    for (zz, hw, hh, rr) in stations:
        rpts = rrect_pts(hw, hh, rr, arc_segs=4)
        rings.append([bm.verts.new(Vector((x, y, zz))) for (x, y) in rpts])

    n_seg = len(rings[0])
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = 0  # MAT_Validator_Body_Slate
            f.smooth = True
            for lp in f.loops:
                lp[uv_layer].uv = (0.05, 0.05)

    # Rear cap (closed manifold, mat 0)
    f_rear = bm.faces.new(list(reversed(rings[0])))
    f_rear.material_index = 0
    f_rear.smooth = False
    for lp in f_rear.loops:
        lp[uv_layer].uv = (0.05, 0.05)

    # Front glass bezel face inside the 4 mm recessed pocket (mat 1: MAT_Validator_Front_Face)
    f_front = bm.faces.new(rings[-1])
    f_front.material_index = 1
    f_front.smooth = False
    for lp in f_front.loops:
        co = lp.vert.co
        u = max(0.0, min(1.0, co.x / (2.0 * 0.073) + 0.5))
        v = max(0.0, min(1.0, co.y / (2.0 * 0.130) + 0.5))
        lp[uv_layer].uv = (u, v)

    # Tapered rear mounting boss bridging to yellow rail arch clamp (mat 0)
    _add_box(bm, (0.0, 0.0, -0.064), (0.068, 0.092, 0.022), 0)
    # Yellow clamp bridge behind mounting boss (mat 2: MAT_Safety_Yellow)
    _add_box(bm, (0.0, 0.0, -0.078), (0.044, 0.056, 0.016), 2)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    assert nm == 0, f"M3_Amman_Validator_Unit non-manifold: {nm}"
    mesh = bpy.data.meshes.new("M3_Amman_Validator_Unit")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(m_slate)   # 0
    mesh.materials.append(m_vface)   # 1
    mesh.materials.append(m_yellow)  # 2

    v_obj = bpy.data.objects.new("M3_Amman_Validator_Unit", mesh)
    col.objects.link(v_obj)
    v_obj.location = origin
    v_obj.rotation_euler = rot_m.to_euler("XYZ")
    v_tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    # --- 2. M3_Validator_Screen (Standalone 132 x 98 mm blank SurfaceGui quad, +0.8 mm proud) ---
    # Upper display zone in validator_front_cold_dark.png: y_px in [92, 388] out of 768 ->
    # v_center = 1.0 - (240 / 768) = 0.6875 -> local y_c = (0.6875 - 0.5) * 0.260 = +0.0488 m
    scr_w, scr_h = 0.132, 0.098
    bm_s = bmesh.new()
    uv_s = bm_s.loops.layers.uv.new("UVMap")
    hw, hh, hz = scr_w * 0.5, scr_h * 0.5, 0.0005
    pts = [
        Vector((-hw, -hh, -hz)), Vector((+hw, -hh, -hz)),
        Vector((+hw, +hh, -hz)), Vector((-hw, +hh, -hz)),
        Vector((-hw, -hh, +hz)), Vector((+hw, -hh, +hz)),
        Vector((+hw, +hh, +hz)), Vector((-hw, +hh, +hz)),
    ]
    vs = [bm_s.verts.new(p) for p in pts]
    fidxs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    fuvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for fi_i, fi in enumerate(fidxs):
        f = bm_s.faces.new([vs[i] for i in fi])
        f.material_index = 0
        f.smooth = False
        for k, lp in enumerate(f.loops):
            lp[uv_s].uv = fuvs[k] if fi_i == 1 else (0.0, 0.0)
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    smesh = bpy.data.meshes.new("M3_Validator_Screen")
    bm_s.to_mesh(smesh)
    bm_s.free()
    smesh.materials.append(m_vscr)

    s_obj = bpy.data.objects.new("M3_Validator_Screen", smesh)
    col.objects.link(s_obj)
    # Front glass pocket sits at local z = +0.053 -> +0.8 mm proud = +0.0538 + 0.0005 half-thick = +0.0541
    s_obj.location = origin + v_val * 0.0488 + n_val * 0.0541
    s_obj.rotation_euler = rot_m.to_euler("XYZ")
    s_tris = sum(len(p.vertices) - 2 for p in smesh.polygons)
    print(f"  Built M3_Amman_Validator_Unit ({v_tris} tris) + M3_Validator_Screen ({s_tris} tris)")


def build_sewoo_printer(col, m_plastic, m_teal, m_yellow, m_silver):
    """Build compact beveled matte-black M3_Sewoo_Printer on front-dash rail (-0.260, -5.420, +1.095)."""
    name = "M3_Sewoo_Printer"
    _remove_obj(name)

    bm = bmesh.new()
    # Printer body (145 W x 178 D x 112 H mm) centered slightly above Z=0 origin
    # Build beveled main chassis block via bmesh.ops.bevel
    ret = bmesh.ops.create_cube(bm, size=1.0)
    for v in ret["verts"]:
        v.co.x *= 0.145
        v.co.y *= 0.178
        v.co.z = v.co.z * 0.112 + 0.022
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.010, segments=2, affect="EDGES")
    for f in bm.faces:
        f.material_index = 0  # MAT_Column_Shroud_Plastic
        f.smooth = True

    # Recessed top curved paper-exit chute ridge (mat 0)
    _add_box(bm, (0.0, +0.048, +0.078), (0.088, 0.018, 0.010), 0)
    _add_box(bm, (0.0, +0.058, +0.075), (0.078, 0.006, 0.014), 3)  # silver tear bar

    # Subtle dark-teal cover-release latch tab on top-right corner (mat 1: m_teal)
    _add_box(bm, (+0.058, +0.052, +0.072), (0.020, 0.028, 0.012), 1)

    # Small recessed satin-silver SEWOO side nameplate on cabin-facing front (+Y) & right (-X) face (mat 3)
    _add_box(bm, (0.0, +0.089, +0.025), (0.052, 0.003, 0.014), 3)
    # 2 tiny dark status button dots on front top
    _add_box(bm, (-0.042, +0.089, +0.054), (0.010, 0.004, 0.010), 1)
    _add_box(bm, (-0.026, +0.089, +0.054), (0.010, 0.004, 0.010), 0)

    # Bolted yellow rail clamp underneath gripping the Z = +1.050 m horizontal rail (local Z = -0.045)
    _add_box(bm, (0.0, 0.0, -0.036), (0.064, 0.046, 0.014), 2)
    _add_tube_path(bm, [(-0.030, 0.0, -0.045), (+0.030, 0.0, -0.045)], 0.023, 12, 2)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    assert nm == 0, f"{name} non-manifold: {nm}"
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(m_plastic)  # 0
    mesh.materials.append(m_teal)     # 1
    mesh.materials.append(m_yellow)   # 2
    mesh.materials.append(m_silver)   # 3

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = Vector((-0.2600, -5.4200, +1.0950))
    obj.rotation_euler = (0.0, 0.0, 0.0)
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    print(f"  Built {name}: {tris} tris, Origin=(-0.2600, -5.4200, +1.0950), non_manifold=0")


def verify_and_align_fire_extinguisher_sign():
    """Ensure MAT_Decal_Fire_Sign in M3_Front_Bulkhead_Props sits clearly visible proud of the front bulkhead."""
    props = bpy.data.objects.get("M3_Front_Bulkhead_Props")
    if not props:
        return
    fire_idx = None
    for i, m in enumerate(props.data.materials):
        if m and m.name == "MAT_Decal_Fire_Sign":
            fire_idx = i
            break
    if fire_idx is None:
        return

    # Query front passenger bulkhead wall Y around X=-0.52, Z=0.92 across M4_Dashboard_Body & M1_Body_Shell_Base
    dash = bpy.data.objects["M4_Dashboard_Body"]
    dpts = [dash.matrix_world @ v.co for v in dash.data.vertices if -0.75 <= (dash.matrix_world @ v.co).x <= -0.30 and 0.75 <= (dash.matrix_world @ v.co).z <= 1.05]
    target_y = (max(p.y for p in dpts) + 0.005) if dpts else -5.665
    # Also check fire extinguisher cylinder back Y (-5.785..-5.655): wall is behind extinguisher (~ -5.785) or M4 dash apron
    # Raycast from (-0.52, -5.00, 0.90) toward -Y against M4_Dashboard_Body & M3_Cabin_Walls_And_Trim & M1_Body_Shell_Base!
    deps = bpy.context.evaluated_depsgraph_get()
    hit_ys = []
    for oname in ("M4_Dashboard_Body", "M3_Cabin_Walls_And_Trim", "M1_Body_Shell_Base"):
        o = bpy.data.objects.get(oname)
        if not o:
            continue
        inv = o.matrix_world.inverted()
        ro = inv @ Vector((-0.52, -5.00, 0.90))
        rd = (inv.to_3x3() @ Vector((0.0, -1.0, 0.0))).normalized()
        ok, loc, _, _ = o.ray_cast(ro, rd)
        if ok:
            wp = o.matrix_world @ loc
            if wp.y < -5.50:
                hit_ys.append(wp.y)
    if hit_ys:
        target_y = max(hit_ys) + 0.005

    bm = bmesh.new()
    bm.from_mesh(props.data)
    mw = props.matrix_world
    inv = mw.inverted()
    fire_verts = set(v for f in bm.faces if f.material_index == fire_idx for v in f.verts)
    if fire_verts:
        z_max_f = max((mw @ v.co).z for v in fire_verts)
        dz = 0.965 - z_max_f if z_max_f > 0.970 else 0.0
        moved = False
        for v in fire_verts:
            wp = mw @ v.co
            if abs(wp.y - target_y) > 1e-4 or abs(dz) > 1e-4:
                wp.y = target_y
                wp.z += dz
                v.co = inv @ wp
                moved = True
        if moved:
            bm.to_mesh(props.data)
            props.data.update()
            print(f"  Aligned MAT_Decal_Fire_Sign cleanly proud of front bulkhead at Y={target_y:+.4f} m (dz={dz:+.4f})")
    bm.free()


def main():
    col = bpy.data.collections[COL_M3]
    m_slate, m_vface, m_vscr, m_plastic, m_teal, m_yellow, m_silver, m_foam, m_frost = _ensure_materials()
    build_entrance_rails_and_2x_modesty(m_yellow, m_silver, m_foam, m_frost)
    build_validator_and_screen(col, m_slate, m_vface, m_vscr, m_yellow)
    build_sewoo_printer(col, m_plastic, m_teal, m_yellow, m_silver)
    verify_and_align_fire_extinguisher_sign()


if __name__ == "__main__":
    main()
