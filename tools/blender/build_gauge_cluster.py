"""Build Cold-and-Dark King Long Instrument Cluster + Blank SurfaceGui LCD + 6 Movable Needles (M2.3j).

Objects created inside M4_Driver_Cockpit:
  - M4_Gauge_Cluster (stationary recessed dial plate + 6 3D bezel rings + LCD surround + 6 round buttons; NO glass)
  - M4_Cluster_LCD   (standalone 124x78 mm blank powered-off dark SurfaceGui LCD, Emission=0.0)
  - M4_Needle_RPM    (Origin at tach spindle,    local +Z sweep 0 -> -220 deg)
  - M4_Needle_Speed  (Origin at speedo spindle,  local +Z sweep 0 -> -220 deg)
  - M4_Needle_Volt   (Origin at volt spindle,    local +Z sweep 0 -> -120 deg)
  - M4_Needle_Air    (Origin at air spindle,     local +Z sweep 0 -> -120 deg)
  - M4_Needle_Temp   (Origin at temp spindle,    local +Z sweep 0 -> -120 deg)
  - M4_Needle_Fuel   (Origin at fuel spindle,    local +Z sweep 0 -> -120 deg)

Also provides verify_all_m23j_assertions(), pack/save .blend, and export M4_Cockpit.fbx.
"""

import math
import os
import time
import bpy
import bmesh
from mathutils import Vector, Matrix

BLEND_PATH = r"C:\BRT Project\assets\blender\KingLong_XMQ6127AGW_M2.blend"
FBX_M4_PATH = r"C:\BRT Project\assets\exports\KingLong_XMQ6127AGW_M4_Cockpit.fbx"
TEX_DIALS_PATH = r"C:\BRT Project\assets\textures\cockpit\cockpit_cluster_dials.png"

COL_NAME = "M4_Driver_Cockpit"

# Exact center panel orthonormal basis (matches M4_Dashboard_Body center gauge tunnel)
ORIG_C = Vector((0.7650, -5.4125, 1.1550))
U_C = Vector((-1.0, 0.0, 0.0))
V_C = Vector((0.0, -0.6401844, 0.7682213)).normalized()
N_C = Vector((0.0, 0.7682213, 0.6401844)).normalized()

# Cluster mounting plane: 56 mm recessed inside the 72 mm tunnel, +8 mm up along V_C
P_CLUSTER = ORIG_C + V_C * 0.0080 + N_C * (-0.0560)
PLATE_W = 0.372
PLATE_H = 0.186

# Exact dial & LCD coordinates in cluster-local (u_m, v_m)
LCD_CENTER = (0.0, 0.019)
LCD_W = 0.124
LCD_H = 0.078

LARGE_DIALS = [
    ("M4_Needle_RPM",   -0.116, 0.022, 0.0440, 0.0468, 200.0, -220.0),
    ("M4_Needle_Speed", +0.116, 0.022, 0.0440, 0.0468, 200.0, -220.0),
]
MINI_DIALS = [
    ("M4_Needle_Volt", -0.140, -0.048, 0.0200, 0.0222, 150.0, -120.0),
    ("M4_Needle_Air",  -0.090, -0.048, 0.0200, 0.0222, 150.0, -120.0),
    ("M4_Needle_Temp", +0.090, -0.048, 0.0200, 0.0222, 150.0, -120.0),
    ("M4_Needle_Fuel", +0.140, -0.048, 0.0200, 0.0222, 150.0, -120.0),
]

BUTTON_US = [-0.040, -0.024, -0.008, +0.008, +0.024, +0.040]
BUTTON_V = -0.039
BUTTON_R = 0.0048


def _rot_matrix_cluster():
    m = Matrix((
        (U_C.x, V_C.x, N_C.x),
        (U_C.y, V_C.y, N_C.y),
        (U_C.z, V_C.z, N_C.z),
    ))
    assert abs(m.determinant() - 1.0) < 1e-4, f"Bad cluster basis det={m.determinant()}"
    return m


def _to_world(u, v, n=0.0):
    return P_CLUSTER + U_C * u + V_C * v + N_C * n


def _ensure_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def _remove_obj(name):
    obj = bpy.data.objects.get(name)
    if obj is not None:
        mesh = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh and mesh.users == 0:
            bpy.data.meshes.remove(mesh)


def _load_image_reload(path):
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


def _ensure_cluster_materials():
    # 1. Dial faceplate material (cockpit_cluster_dials.png, Emission = 0.0)
    m_dial = bpy.data.materials.get("MAT_Cluster_Dials") or bpy.data.materials.new("MAT_Cluster_Dials")
    m_dial.use_nodes = True
    nt = m_dial.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_image_reload(TEX_DIALS_PATH)
    tex.image.colorspace_settings.name = "sRGB"
    tex.extension = "CLIP"
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_dial.diffuse_color = (0.045, 0.048, 0.055, 1.0)

    # 2. Satin gunmetal 3D dial bezel rings (Emission = 0.0)
    m_bez = bpy.data.materials.get("MAT_Cluster_Bezel_Gunmetal") or bpy.data.materials.new("MAT_Cluster_Bezel_Gunmetal")
    m_bez.use_nodes = True
    nt = m_bez.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.085, 0.092, 0.105, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.65
    bsdf.inputs["Roughness"].default_value = 0.32
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_bez.diffuse_color = (0.11, 0.12, 0.14, 1.0)

    # 3. Powered-off blank LCD glass (SurfaceGui target, ZERO painted UI, Emission = 0.0)
    m_lcd = bpy.data.materials.get("MAT_Cluster_LCD_Off") or bpy.data.materials.new("MAT_Cluster_LCD_Off")
    m_lcd.use_nodes = True
    nt = m_lcd.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.018, 0.022, 0.028, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["Specular IOR Level"].default_value = 0.55
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_lcd.diffuse_color = (0.022, 0.026, 0.034, 1.0)

    # 4. Existing matte plastic & unlit crimson needle blade
    m_plastic = bpy.data.materials.get("MAT_Column_Shroud_Plastic")
    if m_plastic is None:
        m_plastic = bpy.data.materials.new("MAT_Column_Shroud_Plastic")
        m_plastic.use_nodes = True
        b = m_plastic.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (0.035, 0.038, 0.042, 1.0)
        b.inputs["Roughness"].default_value = 0.55
        b.inputs["Emission Strength"].default_value = 0.0
        m_plastic.diffuse_color = (0.045, 0.048, 0.054, 1.0)

    m_red = bpy.data.materials.get("MAT_Switch_Red_Unlit")
    if m_red is None:
        m_red = bpy.data.materials.new("MAT_Switch_Red_Unlit")
        m_red.use_nodes = True
        b = m_red.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (0.52, 0.045, 0.045, 1.0)
        b.inputs["Roughness"].default_value = 0.40
        b.inputs["Emission Strength"].default_value = 0.0
        m_red.diffuse_color = (0.55, 0.06, 0.06, 1.0)

    return m_dial, m_bez, m_lcd, m_plastic, m_red


def _add_box_local(bm, u0, u1, v0, v1, n0, n1, mat_idx, uv_layer=None):
    pts = [
        _to_world(u0, v0, n0), _to_world(u1, v0, n0),
        _to_world(u1, v1, n0), _to_world(u0, v1, n0),
        _to_world(u0, v0, n1), _to_world(u1, v0, n1),
        _to_world(u1, v1, n1), _to_world(u0, v1, n1),
    ]
    vs = [bm.verts.new(p) for p in pts]
    faces_idx = [
        (0, 3, 2, 1),  # back
        (4, 5, 6, 7),  # front
        (0, 1, 5, 4),  # bottom
        (1, 2, 6, 5),  # right
        (2, 3, 7, 6),  # top
        (3, 0, 4, 7),  # left
    ]
    for fi in faces_idx:
        f = bm.faces.new([vs[i] for i in fi])
        f.material_index = mat_idx
        f.smooth = False
        if uv_layer is not None:
            for lp in f.loops:
                lp[uv_layer].uv = (0.02, 0.02)


def _add_bezel_ring(bm, cu, cv, r_in, r_out, h_proud, segs, mat_idx, uv_layer):
    # Closed beveled ring sitting from n = -0.0008 (tucked into plate) to n = +h_proud
    cham = min(0.0008, (r_out - r_in) * 0.30)
    # Cross-section profile (radius, n) ordered CCW around tube cross-section
    prof = [
        (r_in,           -0.0008),
        (r_out,          -0.0008),
        (r_out,           h_proud - cham),
        (r_out - cham,    h_proud),
        (r_in + cham,     h_proud),
        (r_in,            h_proud - cham),
    ]
    rings = []
    for s in range(segs):
        ang = 2.0 * math.pi * s / segs
        ca, sa = math.cos(ang), math.sin(ang)
        ring_v = []
        for (rad, nn) in prof:
            ring_v.append(bm.verts.new(_to_world(cu + ca * rad, cv + sa * rad, nn)))
        rings.append(ring_v)
    np = len(prof)
    for s in range(segs):
        r0 = rings[s]
        r1 = rings[(s + 1) % segs]
        for k in range(np):
            kn = (k + 1) % np
            f = bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
            f.material_index = mat_idx
            f.smooth = True
            for lp in f.loops:
                lp[uv_layer].uv = (0.02, 0.02)


def _add_round_button(bm, cu, cv, rad, h_proud, segs, mat_idx, uv_layer):
    # Closed chamfered cylindrical push-button tucked 1mm into backplate
    cham = 0.0009
    z_rings = [
        (-0.0010, rad + 0.0006),
        (0.0006,  rad + 0.0006),
        (0.0008,  rad),
        (h_proud - cham, rad),
        (h_proud, rad - cham),
    ]
    v_rings = []
    for (nn, rr) in z_rings:
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            ring.append(bm.verts.new(_to_world(cu + math.cos(ang) * rr, cv + math.sin(ang) * rr, nn)))
        v_rings.append(ring)
    for k in range(len(v_rings) - 1):
        r0, r1 = v_rings[k], v_rings[k + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx
            f.smooth = True
            for lp in f.loops:
                lp[uv_layer].uv = (0.02, 0.02)
    # Bottom cap (outward normal = -N_C)
    f_bot = bm.faces.new(list(reversed(v_rings[0])))
    f_bot.material_index = mat_idx
    f_bot.smooth = False
    for lp in f_bot.loops:
        lp[uv_layer].uv = (0.02, 0.02)
    # Top cap (outward normal = +N_C)
    f_top = bm.faces.new(v_rings[-1])
    f_top.material_index = mat_idx
    f_top.smooth = False
    for lp in f_top.loops:
        lp[uv_layer].uv = (0.02, 0.02)


def build_gauge_cluster_body(col, m_dial, m_bez, m_plastic):
    name = "M4_Gauge_Cluster"
    _remove_obj(name)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1. Arched dial backplate (closed slab from n = -0.006 to n = 0.000, oversized 2mm into tunnel walls)
    n_u = 28
    u_vals = [-0.188 + (0.376 * i / n_u) for i in range(n_u + 1)]
    v_bot = -0.092

    def v_top(u):
        # Smooth arch matching tunnel ceiling (+0.096 at center -> +0.064 at |u|=0.188)
        t = u / 0.188
        return 0.096 - 0.032 * (t * t)

    # Build perimeter loop (bottom left->right, then top right->left)
    perim_uv = []
    for u in u_vals:
        perim_uv.append((u, v_bot))
    for u in reversed(u_vals):
        perim_uv.append((u, v_top(u)))

    # Front & back vertices along the perimeter (make a clean quad strip grid instead of an n-gon!)
    front_bot = [bm.verts.new(_to_world(u, v_bot, 0.0)) for u in u_vals]
    front_top = [bm.verts.new(_to_world(u, v_top(u), 0.0)) for u in u_vals]
    back_bot  = [bm.verts.new(_to_world(u, v_bot, -0.006)) for u in u_vals]
    back_top  = [bm.verts.new(_to_world(u, v_top(u), -0.006)) for u in u_vals]

    def set_dial_uv(face):
        for lp in face.loops:
            rel = lp.vert.co - P_CLUSTER
            u_m = rel.dot(U_C)
            v_m = rel.dot(V_C)
            U = max(0.001, min(0.999, u_m / PLATE_W + 0.5))
            V = max(0.001, min(0.999, v_m / PLATE_H + 0.5))
            lp[uv_layer].uv = (U, V)

    for i in range(n_u):
        # Front face (+N_C): mat 0 (MAT_Cluster_Dials)
        ff = bm.faces.new((front_bot[i], front_bot[i + 1], front_top[i + 1], front_top[i]))
        ff.material_index = 0
        ff.smooth = False
        set_dial_uv(ff)

        # Back face (-N_C): mat 2 (MAT_Column_Shroud_Plastic)
        fb = bm.faces.new((back_bot[i + 1], back_bot[i], back_top[i], back_top[i + 1]))
        fb.material_index = 2
        fb.smooth = False
        for lp in fb.loops:
            lp[uv_layer].uv = (0.02, 0.02)

        # Bottom rim
        f_btm = bm.faces.new((back_bot[i], back_bot[i + 1], front_bot[i + 1], front_bot[i]))
        f_btm.material_index = 2
        f_btm.smooth = False
        for lp in f_btm.loops:
            lp[uv_layer].uv = (0.02, 0.02)

        # Top arch rim
        f_tp = bm.faces.new((front_top[i], front_top[i + 1], back_top[i + 1], back_top[i]))
        f_tp.material_index = 2
        f_tp.smooth = False
        for lp in f_tp.loops:
            lp[uv_layer].uv = (0.02, 0.02)

    # Left & Right end caps of backplate
    f_l = bm.faces.new((back_bot[0], front_bot[0], front_top[0], back_top[0]))
    f_l.material_index = 2
    f_l.smooth = False
    for lp in f_l.loops:
        lp[uv_layer].uv = (0.02, 0.02)

    f_r = bm.faces.new((front_bot[-1], back_bot[-1], back_top[-1], front_top[-1]))
    f_r.material_index = 2
    f_r.smooth = False
    for lp in f_r.loops:
        lp[uv_layer].uv = (0.02, 0.02)

    # 2. Six 3D dial bezel rings (mat 1: MAT_Cluster_Bezel_Gunmetal)
    for (_, cu, cv, r_in, r_out, _, _) in LARGE_DIALS:
        _add_bezel_ring(bm, cu, cv, r_in, r_out, 0.0036, 48, 1, uv_layer)
    for (_, cu, cv, r_in, r_out, _, _) in MINI_DIALS:
        _add_bezel_ring(bm, cu, cv, r_in, r_out, 0.0030, 32, 1, uv_layer)

    # 3. Center LCD recessed shadow surround (128 x 82 mm outer, 124 x 78 mm inner, 4 mm proud, mat 2)
    lu0, lu1 = LCD_CENTER[0] - LCD_W * 0.5, LCD_CENTER[0] + LCD_W * 0.5
    lv0, lv1 = LCD_CENTER[1] - LCD_H * 0.5, LCD_CENTER[1] + LCD_H * 0.5
    fw = 0.0028  # 2.8 mm frame rail width
    fh = 0.0042  # 4.2 mm proud
    _add_box_local(bm, lu0 - fw, lu1 + fw, lv1, lv1 + fw, -0.0008, fh, 2, uv_layer)  # top rail
    _add_box_local(bm, lu0 - fw, lu1 + fw, lv0 - fw, lv0, -0.0008, fh, 2, uv_layer)  # bottom rail
    _add_box_local(bm, lu0 - fw, lu0, lv0, lv1, -0.0008, fh, 2, uv_layer)            # left rail
    _add_box_local(bm, lu1, lu1 + fw, lv0, lv1, -0.0008, fh, 2, uv_layer)            # right rail

    # 4. Six small round physical push-buttons below center LCD (mat 2)
    for bu in BUTTON_US:
        _add_round_button(bm, bu, BUTTON_V, BUTTON_R, 0.0060, 16, 2, uv_layer)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    mesh.materials.append(m_dial)     # 0
    mesh.materials.append(m_bez)      # 1
    mesh.materials.append(m_plastic)  # 2

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    return obj


def build_cluster_lcd(col, m_lcd):
    name = "M4_Cluster_LCD"
    _remove_obj(name)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw, hh = LCD_W * 0.5, LCD_H * 0.5
    hz = 0.0006
    pts = [
        Vector((-hw, -hh, -hz)), Vector((+hw, -hh, -hz)),
        Vector((+hw, +hh, -hz)), Vector((-hw, +hh, -hz)),
        Vector((-hw, -hh, +hz)), Vector((+hw, -hh, +hz)),
        Vector((+hw, +hh, +hz)), Vector((-hw, +hh, +hz)),
    ]
    vs = [bm.verts.new(p) for p in pts]
    faces_idx = [
        (0, 3, 2, 1),  # back
        (4, 5, 6, 7),  # front (+Z = N_C, SurfaceGui Front face)
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    front_uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for fi_idx, fi in enumerate(faces_idx):
        f = bm.faces.new([vs[i] for i in fi])
        f.material_index = 0
        f.smooth = False
        for k, lp in enumerate(f.loops):
            lp[uv_layer].uv = front_uvs[k] if fi_idx == 1 else (0.0, 0.0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(m_lcd)

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    # Origin at LCD center, +1.0 mm proud of dial plate (+0.4..+1.6 mm above dial plate, safely inside 4.2 mm frame)
    obj.location = _to_world(LCD_CENTER[0], LCD_CENTER[1], 0.0010)
    obj.rotation_euler = _rot_matrix_cluster().to_euler("XYZ")
    return obj


def _build_single_needle(col, name, cu, cv, n_off, cap_r, blade_len, tail_len, w_base, w_tip, deg_rest, m_plastic, m_red):
    _remove_obj(name)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 1. Matte-black beveled circular center spindle cap (mat 0: m_plastic)
    segs = 20
    cap_z = [
        (-0.0018, cap_r),
        (0.0008,  cap_r),
        (0.0016,  cap_r * 0.72),
    ]
    rings = []
    for (zz, rr) in cap_z:
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ring.append(bm.verts.new(Vector((math.cos(a) * rr, math.sin(a) * rr, zz))))
        rings.append(ring)
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = 0
            f.smooth = True
    f_cb = bm.faces.new(list(reversed(rings[0])))
    f_cb.material_index = 0
    f_cb.smooth = False
    f_ct = bm.faces.new(rings[-1])
    f_ct.material_index = 0
    f_ct.smooth = False

    # 2. Slim tapered unlit crimson pointer blade oriented at rest angle deg_rest (mat 1: m_red)
    rad = math.radians(deg_rest)
    fwd = Vector((math.cos(rad), math.sin(rad), 0.0))
    lat = Vector((-math.sin(rad), math.cos(rad), 0.0))

    # Build a crisp closed 3D tapered prism with slight ridge on top
    # Stations along fwd: -tail_len, 0, blade_len
    z_bot = -0.0004
    z_mid = +0.0005
    z_top = +0.0009
    pts_s = [
        (-tail_len, w_base * 0.65),
        (0.0,       w_base * 0.50),
        (blade_len, w_tip  * 0.50),
    ]
    sec_rings = []
    for (s_pos, hw) in pts_s:
        c = fwd * s_pos
        p0 = c - lat * hw + Vector((0.0, 0.0, z_bot))
        p1 = c + lat * hw + Vector((0.0, 0.0, z_bot))
        p2 = c + lat * (hw * 0.72) + Vector((0.0, 0.0, z_mid))
        p3 = c + Vector((0.0, 0.0, z_top))
        p4 = c - lat * (hw * 0.72) + Vector((0.0, 0.0, z_mid))
        sec_rings.append([bm.verts.new(p) for p in (p0, p1, p2, p3, p4)])

    for k in range(len(sec_rings) - 1):
        r0, r1 = sec_rings[k], sec_rings[k + 1]
        for j in range(5):
            jn = (j + 1) % 5
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = 1
            f.smooth = False
    # Tail & tip caps
    f_tail = bm.faces.new(list(reversed(sec_rings[0])))
    f_tail.material_index = 1
    f_tip = bm.faces.new(sec_rings[-1])
    f_tip.material_index = 1

    for f in bm.faces:
        for lp in f.loops:
            lp[uv_layer].uv = (0.5, 0.5)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(m_plastic)  # 0
    mesh.materials.append(m_red)      # 1

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = _to_world(cu, cv, n_off)
    # Keep rotation unapplied on object so Roblox rotates cleanly around local +Z!
    obj.rotation_euler = _rot_matrix_cluster().to_euler("XYZ")
    return obj


def build_all_needles(col, m_plastic, m_red):
    needles = []
    for (name, cu, cv, _, _, deg_rest, _) in LARGE_DIALS:
        needles.append(_build_single_needle(
            col, name, cu, cv, 0.0028,
            cap_r=0.0062, blade_len=0.0385, tail_len=0.0075,
            w_base=0.0026, w_tip=0.0011, deg_rest=deg_rest,
            m_plastic=m_plastic, m_red=m_red,
        ))
    for (name, cu, cv, _, _, deg_rest, _) in MINI_DIALS:
        needles.append(_build_single_needle(
            col, name, cu, cv, 0.0025,
            cap_r=0.0038, blade_len=0.0160, tail_len=0.0035,
            w_base=0.0018, w_tip=0.0008, deg_rest=deg_rest,
            m_plastic=m_plastic, m_red=m_red,
        ))
    return needles


def _count_non_manifold(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return nm


def _count_tris(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def verify_all_m23j_assertions():
    col = bpy.data.collections.get(COL_NAME)
    assert col is not None, f"Missing collection {COL_NAME}"
    deps = bpy.context.evaluated_depsgraph_get()

    print("=== M2.3j AUTOMATED VERIFICATION GATES ===")

    # 1. ZERO-EMISSION HARD GATE across 100% of materials in M4_Driver_Cockpit
    checked_mats = set()
    for obj in col.objects:
        if obj.type != "MESH":
            continue
        for mat in obj.data.materials:
            if mat is None or mat.name in checked_mats:
                continue
            checked_mats.add(mat.name)
            if mat.use_nodes and mat.node_tree:
                for node in mat.node_tree.nodes:
                    if node.type == "BSDF_PRINCIPLED":
                        es = node.inputs["Emission Strength"].default_value
                        assert es == 0.0, f"EMISSION GATE FAIL: {mat.name} Emission Strength={es}"
                        if "Emission Color" in node.inputs:
                            assert not node.inputs["Emission Color"].is_linked, f"EMISSION LINK FAIL: {mat.name}"
                        if "Emission Strength" in node.inputs:
                            assert not node.inputs["Emission Strength"].is_linked, f"EMISSION STR LINK FAIL: {mat.name}"
    print(f"[PASS] Zero-Emission Hard Gate: {len(checked_mats)} materials verified Emission=0.0 & 0 links")

    # 2. Seat Non-Glossy & Ergonomic Fit Gate
    seat = bpy.data.objects.get("M4_Driver_Seat")
    assert seat is not None, "Missing M4_Driver_Seat"
    mat_leather = bpy.data.materials.get("MAT_Seat_Leather_Matte")
    assert mat_leather is not None, "Missing MAT_Seat_Leather_Matte"
    bsdf_l = next(n for n in mat_leather.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    rough = bsdf_l.inputs["Roughness"].default_value
    coat = bsdf_l.inputs["Coat Weight"].default_value if "Coat Weight" in bsdf_l.inputs else 0.0
    assert rough >= 0.58 and coat == 0.0, f"SEAT GLOSS FAIL: Roughness={rough}, Coat={coat}"
    s_pts = [seat.matrix_world @ v.co for v in seat.data.vertices]
    s_zmin = min(p.z for p in s_pts)
    s_ymax = max(p.y for p in s_pts)
    s_xmax = max(p.x for p in s_pts)
    # Cushion top near center front for thigh clearance under wheel bottom rim (Z=1.115)
    cush_top = max(p.z for p in s_pts if p.y < -4.40 and abs(p.x - 0.760) < 0.14)
    wheel = bpy.data.objects["M4_Steering_Wheel"]
    w_zmin = min((wheel.matrix_world @ v.co).z for v in wheel.data.vertices)
    thigh_clear = w_zmin - cush_top
    assert abs(s_zmin - 0.5400) <= 0.002, f"Seat Z_min={s_zmin:.4f}"
    assert s_ymax <= -4.050, f"Seat Y_max={s_ymax:.4f} too close to partition"
    assert s_xmax <= 1.018, f"Seat X_max={s_xmax:.4f} too close to left console"
    assert thigh_clear >= 0.110, f"Thigh clearance {thigh_clear*1000:.1f}mm < 110mm"
    print(f"[PASS] Seat Gate: Rough={rough:.2f}, Coat={coat:.1f}, Z_min={s_zmin:.4f}, Y_max={s_ymax:.4f}, X_max={s_xmax:.4f}, thigh_clear={thigh_clear*1000:.1f}mm")

    # 3. Left-Console Switch Orientation Gate (facing North -Y)
    for i in range(1, 6):
        sw = bpy.data.objects[f"M4_Console_Sw_0{i}"]
        loc_y = sw.matrix_world.to_3x3() @ Vector((0.0, 1.0, 0.0))
        assert loc_y.dot(Vector((0.0, -1.0, 0.0))) > 0.999, f"{sw.name} not facing north (-Y): {loc_y}"
    print("[PASS] Left-Console Switch Orientation Gate: M4_Console_Sw_01..05 face North (-Y)")

    # 4. Extended Partition & Door Shield Gate
    part = bpy.data.objects["M3_Driver_Partition"]
    part_pillar_x = min((part.matrix_world @ v.co).x for v in part.data.vertices if (part.matrix_world @ v.co).z < 0.60)
    door = bpy.data.objects["M4_Driver_Cab_Door"]
    d_pts = [door.matrix_world @ v.co for v in door.data.vertices]
    d_zmax = max(p.z for p in d_pts)
    assert abs(part_pillar_x - 0.1400) <= 0.015, f"Partition pillar X={part_pillar_x:.4f}"
    assert abs(door.location.x - 0.1400) <= 0.010, f"Door Origin X={door.location.x:.4f}"
    assert d_zmax >= 1.100, f"Door Z_max={d_zmax:.4f} < 1.100"
    print(f"[PASS] Partition & Door Gate: pillar_X={part_pillar_x:.4f}, door_Origin={tuple(round(v,4) for v in door.location)}, door_Z_max={d_zmax:.4f}")

    # 5. Needle Sweep Simulation Gate (then reset strictly to 0 deg rest!)
    base_rot = _rot_matrix_cluster()
    all_specs = LARGE_DIALS + MINI_DIALS
    for (nname, cu, cv, r_in, _, _, sweep_deg) in all_specs:
        nobj = bpy.data.objects[nname]
        orig_euler = nobj.rotation_euler.copy()
        test_angles = [0.0, sweep_deg * 0.5, sweep_deg]
        for deg in test_angles:
            rot_m = base_rot @ Matrix.Rotation(math.radians(deg), 3, "Z")
            nobj.rotation_euler = rot_m.to_euler("XYZ")
            bpy.context.view_layer.update()
            # Verify every needle vertex stays strictly in front of dial plate (n > +0.0005) and inside bezel r_in
            mw = nobj.matrix_world
            for v in nobj.data.vertices:
                wp = mw @ v.co
                rel = wp - P_CLUSTER
                n_val = rel.dot(N_C)
                du = rel.dot(U_C) - cu
                dv = rel.dot(V_C) - cv
                rad = math.hypot(du, dv)
                assert n_val > 0.0004, f"{nname} @ {deg}deg clips dial plate: n={n_val:.5f}"
                assert rad < r_in - 0.0020, f"{nname} @ {deg}deg clips bezel: r={rad:.4f} vs r_in={r_in:.4f}"
        # Reset strictly to 0 deg rest
        nobj.rotation_euler = orig_euler
    bpy.context.view_layer.update()
    print("[PASS] Needle Sweep Gate: All 6 needles tested across 0% / 50% / 100% sweep & reset to 0 deg rest")

    # 6. Manifold & Poly Gate across ALL M4_Driver_Cockpit objects + M3_Driver_Partition
    check_objs = [o for o in col.objects if o.type == "MESH"] + [
        bpy.data.objects["M3_Driver_Partition"],
    ]
    for obj in check_objs:
        nm = _count_non_manifold(obj)
        tris = _count_tris(obj)
        assert nm == 0, f"NON-MANIFOLD FAIL: {obj.name} has {nm} non-manifold edges"
        if obj.name.startswith("M4_"):
            assert tris <= 9450, f"POLY CAP FAIL: {obj.name} has {tris} tris > 9450"
    # Verify 0 non-manifold edges on the modified driver platform region of M3_Cabin_Floor_And_Steps
    flr = bpy.data.objects["M3_Cabin_Floor_And_Steps"]
    bm_fl = bmesh.new(); bm_fl.from_mesh(flr.data)
    mw_fl = flr.matrix_world
    nm_fl_drv = sum(1 for e in bm_fl.edges if (not e.is_manifold) and ((mw_fl @ e.verts[0].co).y < -4.00 or (mw_fl @ e.verts[1].co).y < -4.00))
    bm_fl.free()
    assert nm_fl_drv == 0, f"M3_Cabin_Floor_And_Steps driver platform non-manifold: {nm_fl_drv}"
    print(f"[PASS] Manifold & Poly Gate: {len(check_objs)} meshes + driver platform verified 0 non-manifold & M4 <= 9,450 tris")


def _export_m4_fbx():
    col = bpy.data.collections.get(COL_NAME)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in col.objects:
        if obj.type == "MESH":
            obj.select_set(True)
    os.makedirs(os.path.dirname(FBX_M4_PATH), exist_ok=True)
    time.sleep(0.35)
    bpy.ops.export_scene.fbx(
        filepath=FBX_M4_PATH,
        use_selection=True,
        axis_forward="-Y",
        axis_up="Z",
        bake_space_transform=False,
        path_mode="COPY",
        embed_textures=True,
    )
    print(f"Exported M4 FBX: {FBX_M4_PATH} ({os.path.getsize(FBX_M4_PATH)} bytes)")


def main(save_and_export=True):
    col = _ensure_collection(COL_NAME)
    m_dial, m_bez, m_lcd, m_plastic, m_red = _ensure_cluster_materials()

    cluster = build_gauge_cluster_body(col, m_dial, m_bez, m_plastic)
    lcd = build_cluster_lcd(col, m_lcd)
    needles = build_all_needles(col, m_plastic, m_red)

    bpy.context.view_layer.update()

    # Keep VIEW_3D in MATERIAL preview
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            for sp in area.spaces:
                if sp.type == "VIEW_3D":
                    sp.shading.type = "MATERIAL"

    verify_all_m23j_assertions()

    # Summary print
    for o in [cluster, lcd] + needles:
        loc = tuple(round(v, 4) for v in o.location)
        rot = tuple(round(math.degrees(v), 2) for v in o.rotation_euler)
        print(f"  {o.name:18s} | tris={_count_tris(o):4d} | Origin={loc} | rot_deg={rot}")

    if save_and_export:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
        _export_m4_fbx()
        print("Saved .blend & exported M4_Cockpit.fbx OK")


if __name__ == "__main__":
    main(save_and_export=True)
