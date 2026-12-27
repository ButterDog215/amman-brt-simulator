"""Idempotent hero builder for King Long XMQ6127AGW Steering Column Assembly (M2.3d).

Builds 4 standalone hero objects inside collection M4_Driver_Cockpit:
  1. M4_Column_Shroud         — Sculpted upper clamshell w/ generous stalk travel pockets,
                                recessed rubber dust baffles, ignition lock boss + chrome ring,
                                mid tapered pedestal sleeve, 6-rib corrugated rubber accordion
                                boot curving to vertical, and floor base bolted flat on Z=0.540m.
  2. M4_Stalk_Left_Signal     — Pivot-ready left combination stalk (turn signals +/-18 deg Z,
                                high beam flash +12 deg Y) with rotary twist collar & white icons.
  3. M4_Stalk_Right_Retarder  — Pivot-ready chunky right retarder lever (Stages 0..4, 0..-36 deg Z)
                                with 5-bar stage wedge + retarder icon & circular end-cap button.
  4. M4_Ignition_Key          — Pivot-ready King Long key bow with amber transponder tab, split
                                steel keyring & 2 gravity-aligned dangling auxiliary keys.

Runs automated animation-throw clearance checks against M4_Steering_Wheel & M4_Column_Shroud,
packs all textures, saves KingLong_XMQ6127AGW_M2.blend, and exports KingLong_XMQ6127AGW_M4_Cockpit.fbx.
"""

from __future__ import annotations

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

TEX_DIR = r"C:\BRT Project\assets\textures\cockpit"
BLEND_PATH = r"C:\BRT Project\assets\blender\KingLong_XMQ6127AGW_M2.blend"
EXPORT_PATH = r"C:\BRT Project\assets\exports\KingLong_XMQ6127AGW_M4_Cockpit.fbx"

# Locked Wheel/Column World Pivot (+0.145 m raised M2.3g) & 30-deg Bus Tilt Basis
P_HUB = Vector((0.760, -5.035, 1.230))
TILT_RAD = math.radians(30.0)
R_COL = Matrix((
    (-1.0,  0.0,                 0.0),
    ( 0.0, -math.cos(TILT_RAD),  math.sin(TILT_RAD)),
    ( 0.0,  math.sin(TILT_RAD),  math.cos(TILT_RAD)),
))
FLOOR_Z = 0.540

# Ignition lock geometry in wheel-local coords (base inside clamshell -> outer chrome face = Key Pivot!)
IGN_ROOT_W = Vector((-0.024, -0.042, -0.180))
IGN_FACE_W = Vector((-0.044, -0.058, -0.204))
IGN_AXIS_W = (IGN_FACE_W - IGN_ROOT_W).normalized()


def w2world(v_w: Vector) -> Vector:
    return P_HUB + (R_COL @ v_w)


def smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# 1. Materials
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


def get_or_create_mat(name: str) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat


def set_bsdf(bsdf: bpy.types.Node, key: str, val) -> None:
    inp = bsdf.inputs.get(key)
    if inp is not None:
        inp.default_value = val


def make_solid_mat(
    name: str,
    base_rgba: tuple[float, float, float, float],
    roughness: float,
    metallic: float = 0.0,
    specular_ior: float = 0.5,
    coat_weight: float = 0.0,
    diffuse_rgba: tuple[float, float, float, float] | None = None,
) -> bpy.types.Material:
    mat = get_or_create_mat(name)
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    set_bsdf(bsdf, "Base Color", base_rgba)
    set_bsdf(bsdf, "Metallic", metallic)
    set_bsdf(bsdf, "Roughness", roughness)
    set_bsdf(bsdf, "Specular IOR Level", specular_ior)
    set_bsdf(bsdf, "Coat Weight", coat_weight)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = diffuse_rgba if diffuse_rgba is not None else base_rgba
    mat.roughness = roughness
    mat.metallic = metallic
    return mat


def make_printed_mat(
    name: str,
    png_name: str,
    roughness: float,
    coat_weight: float = 0.0,
    diffuse_rgba: tuple[float, float, float, float] = (0.035, 0.038, 0.042, 1.0),
) -> bpy.types.Material:
    mat = get_or_create_mat(name)
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (380, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (80, 0)
    set_bsdf(bsdf, "Roughness", roughness)
    set_bsdf(bsdf, "Coat Weight", coat_weight)
    set_bsdf(bsdf, "Specular IOR Level", 0.50)

    uv = nt.nodes.new("ShaderNodeTexCoord")
    uv.location = (-560, 0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-260, 0)
    tex.image = load_image_fresh(os.path.join(TEX_DIR, png_name), "sRGB")
    tex.extension = "CLIP"

    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = diffuse_rgba
    mat.roughness = roughness
    mat.metallic = 0.0
    return mat


def create_column_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}
    mats["shroud"] = make_solid_mat(
        "MAT_Column_Shroud_Plastic",
        base_rgba=(0.026, 0.028, 0.032, 1.0),
        roughness=0.48,
        specular_ior=0.48,
        diffuse_rgba=(0.038, 0.040, 0.045, 1.0),
    )
    mats["rubber"] = make_solid_mat(
        "MAT_Column_Rubber_Boot",
        base_rgba=(0.018, 0.019, 0.022, 1.0),
        roughness=0.78,
        specular_ior=0.35,
        diffuse_rgba=(0.026, 0.028, 0.032, 1.0),
    )
    mats["left_printed"] = make_printed_mat(
        "MAT_Stalk_Left_Printed",
        "stalk_left_signal_icons.png",
        roughness=0.38,
        coat_weight=0.08,
        diffuse_rgba=(0.035, 0.038, 0.042, 1.0),
    )
    mats["right_printed"] = make_printed_mat(
        "MAT_Stalk_Right_Printed",
        "stalk_right_retarder_icons.png",
        roughness=0.38,
        coat_weight=0.08,
        diffuse_rgba=(0.035, 0.038, 0.042, 1.0),
    )
    mats["endcap_printed"] = make_printed_mat(
        "MAT_Stalk_Endcap_Printed",
        "stalk_retarder_endcap.png",
        roughness=0.36,
        coat_weight=0.06,
        diffuse_rgba=(0.035, 0.038, 0.042, 1.0),
    )
    mats["amber_tab"] = make_solid_mat(
        "MAT_Key_Amber_Tab",
        base_rgba=(0.85, 0.38, 0.04, 1.0),
        roughness=0.30,
        diffuse_rgba=(0.85, 0.38, 0.04, 1.0),
    )
    mats["key_steel"] = make_solid_mat(
        "MAT_Key_Steel",
        base_rgba=(0.78, 0.80, 0.83, 1.0),
        roughness=0.22,
        metallic=0.96,
        diffuse_rgba=(0.78, 0.80, 0.83, 1.0),
    )
    # Reuse existing wheel chrome & piano black
    mats["chrome"] = bpy.data.materials.get("MAT_Wheel_Chrome_Trim") or make_solid_mat(
        "MAT_Wheel_Chrome_Trim",
        base_rgba=(0.92, 0.94, 0.96, 1.0),
        roughness=0.09,
        metallic=1.0,
        diffuse_rgba=(0.88, 0.90, 0.93, 1.0),
    )
    mats["piano"] = bpy.data.materials.get("MAT_Wheel_Piano_Black") or make_solid_mat(
        "MAT_Wheel_Piano_Black",
        base_rgba=(0.015, 0.016, 0.019, 1.0),
        roughness=0.14,
        metallic=0.05,
        coat_weight=0.65,
        diffuse_rgba=(0.022, 0.024, 0.028, 1.0),
    )
    return mats


# ---------------------------------------------------------------------------
# Mesh & Loft Utilities
# ---------------------------------------------------------------------------
def add_loft(
    bm: bmesh.types.BMesh,
    uv_layer,
    rings: list[list[Vector]],
    mat_idx: int = 0,
    closed_u: bool = False,
    cap_start: bool = False,
    cap_end: bool = False,
    sharp_rings: set[int] | None = None,
    face_mat_fn=None,
) -> list[bmesh.types.BMFace]:
    bm_rings = [[bm.verts.new(p) for p in ring] for ring in rings]
    n_r = len(bm_rings)
    n_c = len(bm_rings[0])
    faces: list[bmesh.types.BMFace] = []
    u_lim = n_r if closed_u else n_r - 1

    for i in range(u_lim):
        r0 = bm_rings[i]
        r1 = bm_rings[(i + 1) % n_r]
        for j in range(n_c):
            jn = (j + 1) % n_c
            try:
                f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            except ValueError:
                continue
            f.material_index = face_mat_fn(i, j, f) if face_mat_fn else mat_idx
            f.smooth = True
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (0.5 + co.x * 2.0, 0.5 + co.y * 2.0)
            faces.append(f)

    if sharp_rings:
        for idx in sharp_rings:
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
                f.smooth = False
                for loop in f.loops:
                    loop[uv_layer].uv = (0.5, 0.5)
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
                f.smooth = False
                for loop in f.loops:
                    loop[uv_layer].uv = (0.5, 0.5)
                faces.append(f)
            except ValueError:
                pass
    return faces


def rounded_rect_ring(n_pts: int, hx: float, hy: float, r: float) -> list[tuple[float, float]]:
    """Evenly angle-distributed rounded rectangle (squircle-like exact circular fillet)."""
    r = min(r, hx * 0.92, hy * 0.92)
    pts: list[tuple[float, float]] = []
    # Exact rounded rectangle sampled smoothly around perimeter by arc length
    # 4 quarter arcs + 4 straight edges -> uniform perimeter distribution!
    sx = hx - r
    sy = hy - r
    # Build dense polyline around perimeter CCW starting at (+hx, 0)
    dense: list[tuple[float, float]] = []
    arc_n = 12
    # Right edge (0 -> +sy), TR arc, Top edge (+sx -> -sx), TL arc, Left edge (+sy -> -sy), BL arc, Bot edge, BR arc, Right edge (-sy -> 0)
    for k in range(arc_n + 1):
        a = (math.pi * 0.5) * (k / float(arc_n))
        dense.append((sx + r * math.cos(a), sy + r * math.sin(a)))
    for k in range(arc_n + 1):
        a = math.pi * 0.5 + (math.pi * 0.5) * (k / float(arc_n))
        dense.append((-sx + r * math.cos(a), sy + r * math.sin(a)))
    for k in range(arc_n + 1):
        a = math.pi + (math.pi * 0.5) * (k / float(arc_n))
        dense.append((-sx + r * math.cos(a), -sy + r * math.sin(a)))
    for k in range(arc_n + 1):
        a = math.pi * 1.5 + (math.pi * 0.5) * (k / float(arc_n))
        dense.append((sx + r * math.cos(a), -sy + r * math.sin(a)))
    dense.append(dense[0])

    cum = [0.0]
    for i in range(1, len(dense)):
        cum.append(cum[-1] + math.hypot(dense[i][0] - dense[i - 1][0], dense[i][1] - dense[i - 1][1]))
    total = cum[-1]

    for k in range(n_pts):
        target = total * (k / float(n_pts))
        idx = 0
        while idx < len(cum) - 2 and cum[idx + 1] < target:
            idx += 1
        seg = max(1e-9, cum[idx + 1] - cum[idx])
        frac = (target - cum[idx]) / seg
        x = dense[idx][0] * (1.0 - frac) + dense[idx + 1][0] * frac
        y = dense[idx][1] * (1.0 - frac) + dense[idx + 1][1] * frac
        pts.append((x, y))
    return pts


def finalize_object(
    name: str,
    bm: bmesh.types.BMesh,
    mats: list[bpy.types.Material],
    col: bpy.types.Collection,
    location: Vector,
    rot_matrix_3x3: Matrix,
    apply_weighted_normal: bool = True,
) -> bpy.types.Object:
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)

    old = bpy.data.objects.get(name)
    if old is not None:
        om = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if om and om.users == 0 and isinstance(om, bpy.types.Mesh):
            bpy.data.meshes.remove(om)

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    for m in mats:
        mesh.materials.append(m)

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = location
    obj.rotation_mode = "XYZ"
    obj.rotation_euler = rot_matrix_3x3.to_euler("XYZ")
    obj.scale = Vector((1.0, 1.0, 1.0))

    if apply_weighted_normal:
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
    print(f"  Built {name}: {tris} tris, non_manifold={nm}, loc={tuple(round(v,4) for v in obj.location)}")
    assert nm == 0, f"{name} has {nm} non-manifold edges!"
    return obj


# ---------------------------------------------------------------------------
# Object 1 — M4_Column_Shroud (Stationary World-Baked Shroud, Sleeve, Boot & Floor Base)
# ---------------------------------------------------------------------------
def build_column_shroud(mats_dict: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    # Material slots: 0=shroud, 1=rubber, 2=chrome, 3=piano
    M_SHROUD, M_RUBBER, M_CHROME, M_PIANO = 0, 1, 2, 3
    slot_mats = [mats_dict["shroud"], mats_dict["rubber"], mats_dict["chrome"], mats_dict["piano"]]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # --- PART 1: Upper Clamshell Switch Shroud (z_w = -0.095 .. -0.242 m) ---
    # 44 perimeter vertices x 19 axial stations -> crisp recessed left & right stalk travel pockets
    # + molded clamshell parting seam + concentric 3mm mating lip behind wheel hub!
    n_c = 44
    # Stations: (z_w, hx, hy, corner_r, pocket_depth_factor, seam_pinch)
    # pocket_depth_factor = 1.0 across z_w in [-0.151, -0.113] (38 mm deep stalk slots!)
    clam_stations = [
        (-0.106, 0.050, 0.050, 0.048, 0.0, 0.0),  # 0: concentric mating collar recess inner wall
        (-0.095, 0.050, 0.050, 0.048, 0.0, 0.0),  # 1: front concentric mating rim inner edge (3mm behind wheel!)
        (-0.095, 0.062, 0.060, 0.030, 0.0, 0.0),  # 2: front bevel shoulder
        (-0.100, 0.070, 0.065, 0.017, 0.0, 0.0),  # 3: front rounded crown
        (-0.109, 0.071, 0.066, 0.016, 0.0, 0.0),  # 4: approach to stalk pocket
        (-0.112, 0.071, 0.066, 0.016, 0.25, 0.0), # 5: pocket front bevel
        (-0.114, 0.071, 0.066, 0.016, 1.0, 0.0),  # 6: pocket front wall (-114 mm)
        (-0.132, 0.071, 0.066, 0.016, 1.0, 0.0),  # 7: pocket centerline (-132 mm, exact stalk pivot Z!)
        (-0.150, 0.071, 0.066, 0.016, 1.0, 0.0),  # 8: pocket rear wall (-150 mm)
        (-0.152, 0.071, 0.066, 0.016, 0.25, 0.0), # 9: pocket rear bevel
        (-0.156, 0.071, 0.066, 0.016, 0.0, 0.0),  # 10: solid clamshell behind stalks
        (-0.175, 0.070, 0.065, 0.016, 0.0, 0.0),  # 11: upper-to-lower sculpted step shoulder
        (-0.194, 0.065, 0.062, 0.015, 0.0, 0.0),  # 12: sculpted side-cheek taper mid
        (-0.218, 0.060, 0.058, 0.014, 0.0, 0.0),  # 13: lower taper
        (-0.238, 0.057, 0.056, 0.014, 0.0, 0.0),  # 14: clamshell base rim (114 x 112 mm)
        (-0.242, 0.054, 0.053, 0.014, 0.0, 0.0),  # 15: chamfered base step-in
    ]

    # Pre-flag which (station, j) vertices sit inside the recessed Left or Right stalk dust pockets
    clam_rings: list[list[Vector]] = []
    in_pocket_flag: list[list[bool]] = []

    for z_w, hx, hy, cr, p_fac, _ in clam_stations:
        pts_2d = rounded_rect_ring(n_c, hx, hy, cr)
        ring: list[Vector] = []
        pflags: list[bool] = []
        for x, y in pts_2d:
            # Subtle automotive top crown (+3mm dome on +y_w)
            if y > 0.0:
                y += 0.003 * (1.0 - (x / max(0.01, hx)) ** 2) * smoothstep(0.055, 0.070, hx)

            # Molded clamshell side parting seam groove along y_w = -0.022 (below stalk pockets)
            if abs(y + 0.022) < 0.0025 and abs(x) > hx * 0.78 and z_w < -0.104 and z_w > -0.236:
                x *= 0.972

            # Generous Left & Right Stalk Travel Pockets (recessed 19 mm inward to |x_w| = 0.052 m!)
            # Left pocket (x < 0): y in [-0.014, +0.042] (56 mm tall!)
            # Right pocket (x > 0): y in [-0.019, +0.051] (70 mm tall!)
            is_p = False
            if p_fac > 0.0:
                if x < -0.050 and -0.015 <= y <= 0.043:
                    # Smooth 3 mm top/bottom bevel transition at pocket edges
                    edge_w = min(smoothstep(-0.015, -0.010, y), smoothstep(0.043, 0.038, y))
                    depth = 0.019 * p_fac * edge_w
                    x = x + depth  # push inward toward +X (0.052 m!)
                    if p_fac > 0.5 and edge_w > 0.4:
                        is_p = True
                elif x > 0.050 and -0.020 <= y <= 0.052:
                    edge_w = min(smoothstep(-0.020, -0.015, y), smoothstep(0.052, 0.047, y))
                    depth = 0.019 * p_fac * edge_w
                    x = x - depth  # push inward toward -X (0.052 m!)
                    if p_fac > 0.5 and edge_w > 0.4:
                        is_p = True

            ring.append(w2world(Vector((x, y, z_w))))
            pflags.append(is_p)
        clam_rings.append(ring)
        in_pocket_flag.append(pflags)

    def clam_mat_fn(i: int, j: int, f: bmesh.types.BMFace) -> int:
        jn = (j + 1) % n_c
        # Matte-black rubber dust baffle inside recessed stalk pockets
        if in_pocket_flag[i][j] and in_pocket_flag[i][jn] and in_pocket_flag[i + 1][j] and in_pocket_flag[i + 1][jn]:
            return M_RUBBER
        return M_SHROUD

    add_loft(
        bm,
        uv_layer,
        clam_rings,
        mat_idx=M_SHROUD,
        closed_u=False,
        cap_start=True,
        cap_end=True,
        sharp_rings={1, 2, 15},
        face_mat_fn=clam_mat_fn,
    )

    # --- PART 2: Integrated Molded Ignition Lock Boss + Brushed-Chrome Lock Bezel ---
    # Extrudes cleanly from inside clamshell (IGN_ROOT_W) out to exact chrome face (IGN_FACE_W)
    n_ign = 24
    # Build orthonormal frame around IGN_AXIS_W
    up_ref = Vector((0.0, 1.0, 0.0))
    u_ign = up_ref.cross(IGN_AXIS_W).normalized()
    v_ign = IGN_AXIS_W.cross(u_ign).normalized()
    total_len = (IGN_FACE_W - IGN_ROOT_W).length

    # Stations along IGN_AXIS_W: (dist_from_root, radius, mat_for_following_strip)
    ign_specs = [
        (0.000,           0.0215, M_SHROUD),  # embedded cleanly inside clamshell corner
        (total_len - 0.012, 0.0195, M_SHROUD), # protruding molded ABS lock barrel (R=19mm)
        (total_len - 0.004, 0.0188, M_SHROUD), # outer shoulder of ABS housing
        (total_len - 0.002, 0.0155, M_CHROME), # stepped bevel onto chrome ring
        (total_len + 0.000, 0.0145, M_CHROME), # outer face of brushed-chrome lock bezel (R=14.5mm)
        (total_len + 0.000, 0.0108, M_CHROME), # inner chamfered chrome rim
        (total_len - 0.0025, 0.0095, M_PIANO), # recessed dark keyhole face
    ]
    ign_rings: list[list[Vector]] = []
    for dist, rad, _ in ign_specs:
        c_w = IGN_ROOT_W + IGN_AXIS_W * dist
        ring = []
        for j in range(n_ign):
            a = 2.0 * math.pi * (j / float(n_ign))
            pt_w = c_w + (u_ign * math.cos(a) + v_ign * math.sin(a)) * rad
            ring.append(w2world(pt_w))
        ign_rings.append(ring)

    def ign_mat_fn(i: int, j: int, f: bmesh.types.BMFace) -> int:
        return ign_specs[i][2]

    ign_faces = add_loft(
        bm,
        uv_layer,
        ign_rings,
        mat_idx=M_PIANO,
        closed_u=False,
        cap_start=True,
        cap_end=True,
        sharp_rings={3, 4, 5},
        face_mat_fn=ign_mat_fn,
    )
    # Assign dark piano keyhole color to the recessed front cap only (keep rear cap shroud)
    for f in ign_faces[-n_ign:]:
        f.material_index = M_PIANO

    # --- PART 3: Mid Tapered Column Pedestal Sleeve (z_w = -0.240 .. -0.649 m, +0.167 m M2.3g extension!) ---
    # Beveled collar trim ring stepping smoothly into a sleek tapered molded matte-black sleeve!
    n_slv = 28
    sleeve_stations = [
        (-0.240, 0.052, 0.053, 0.018),  # tucked 2mm inside clamshell base
        (-0.246, 0.051, 0.052, 0.018),  # beveled trim collar top (102 x 104 mm)
        (-0.278, 0.050, 0.051, 0.020),  # collar lower edge
        (-0.286, 0.044, 0.046, 0.024),  # crisp molded step-in onto main column sleeve
        (-0.360, 0.043, 0.045, 0.026),  # upper tapered sleeve (86 x 90 mm)
        (-0.455, 0.0415, 0.043, 0.028), # mid-upper tapered sleeve
        (-0.550, 0.040, 0.0415, 0.029), # mid-lower tapered sleeve
        (-0.637, 0.039, 0.040, 0.030),  # lower sleeve (78 x 80 mm)
        (-0.649, 0.040, 0.040, 0.038),  # boot mating lip tucked inside accordion top cuff!
    ]
    slv_rings: list[list[Vector]] = []
    for z_w, hx, hy, cr in sleeve_stations:
        pts_2d = rounded_rect_ring(n_slv, hx, hy, cr)
        ring = []
        for x, y in pts_2d:
            # Subtle rear vertical seam groove along x_w = 0, y_w < 0
            if abs(x) < 0.004 and y < -0.025 and -0.632 < z_w < -0.290:
                y += 0.0012
            ring.append(w2world(Vector((x, y, z_w))))
        slv_rings.append(ring)

    add_loft(
        bm,
        uv_layer,
        slv_rings,
        mat_idx=M_SHROUD,
        closed_u=False,
        cap_start=True,
        cap_end=True,
        sharp_rings={2, 3},
    )

    # --- PART 4: 6-Rib Corrugated Black Rubber Accordion Boot (Curves 30 deg -> 0 deg Vertical!) ---
    # Smooth cubic Hermite centerline from extended sleeve end (z_w = -0.641) down into vertical pedestal top!
    p0 = w2world(Vector((0.0, 0.0, -0.641)))  # World (0.760, -5.3555, 0.6749)
    t0 = (R_COL @ Vector((0.0, 0.0, -1.0))).normalized()  # (0, -0.500, -0.866)
    ped_x, ped_y = 0.760, -5.416
    p1 = Vector((ped_x, ped_y, 0.606))
    t1 = Vector((0.0, 0.0, -1.0))  # exact vertical!
    chord = (p1 - p0).length

    def hermite_pos_tan(u: float) -> tuple[Vector, Vector]:
        u2 = u * u
        u3 = u2 * u
        h00 = 2 * u3 - 3 * u2 + 1
        h10 = u3 - 2 * u2 + u
        h01 = -2 * u3 + 3 * u2
        h11 = u3 - u2
        pos = p0 * h00 + (t0 * chord) * h10 + p1 * h01 + (t1 * chord) * h11

        dh00 = 6 * u2 - 6 * u
        dh10 = 3 * u2 - 4 * u + 1
        dh01 = -6 * u2 + 6 * u
        dh11 = 3 * u2 - 2 * u
        tan = (p0 * dh00 + (t0 * chord) * dh10 + p1 * dh01 + (t1 * chord) * dh11).normalized()
        return pos, tan

    n_boot_seg = 32
    n_ribs = 6
    # 4 rings per pleat (valley -> rising flank -> rounded peak -> falling flank) + top/bot cuffs
    n_u = n_ribs * 4 + 3
    boot_rings: list[list[Vector]] = []
    for k in range(n_u):
        if k == 0:
            u = 0.0
            rad = 0.0415  # tight upper cuff hugging sleeve
        elif k == 1:
            u = 0.04
            rad = 0.0430
        elif k == n_u - 1:
            u = 1.0
            rad = 0.0485  # lower cuff seating cleanly onto R=47mm pedestal!
        else:
            phase_t = (k - 2) / float(n_ribs * 4)  # 0 .. 1 across exact 6 pleats!
            u = 0.06 + 0.90 * phase_t
            # Crisp rounded accordion pleat profile: peak R = 51 mm, valley R = 41 mm!
            wave = 0.5 - 0.5 * math.cos(2.0 * math.pi * n_ribs * phase_t)  # 0 at valley, 1 at peak
            # Slight broadening from top (41..51) toward lower pedestal (43..52)
            rad = (0.041 + 0.002 * phase_t) + 0.0102 * (wave ** 0.78)

        pos, tan = hermite_pos_tan(u)
        # Orthonormal frame: local +X is World +X (constant perpendicular to YZ bending plane!)
        ex = Vector((1.0, 0.0, 0.0))
        ey = tan.cross(ex).normalized()
        ring = [pos + (ex * math.cos(2.0 * math.pi * j / n_boot_seg) + ey * math.sin(2.0 * math.pi * j / n_boot_seg)) * rad
                for j in range(n_boot_seg)]
        boot_rings.append(ring)

    add_loft(
        bm,
        uv_layer,
        boot_rings,
        mat_idx=M_RUBBER,
        closed_u=False,
        cap_start=True,
        cap_end=True,
    )

    # --- PART 5: Lower Cylindrical Floor Base Pedestal (Bolted Dead-Flat on Z = 0.540 m!) ---
    n_ped = 32
    ped_specs = [
        (0.612, 0.045),  # tucked 6mm up inside accordion lower cuff (zero seam gap!)
        (0.606, 0.047),  # top pedestal rim (R=47mm)
        (0.556, 0.0475), # vertical heavy-duty pedestal cylinder
        (0.551, 0.0535), # beveled floor mounting flange top
        (0.547, 0.0555), # flange outer rim (R=55.5mm)
        (FLOOR_Z, 0.0555),  # dead-flat on Z = +0.5400 m driver platform floor!
    ]
    ped_rings: list[list[Vector]] = []
    for z, rad in ped_specs:
        ring = [
            Vector((ped_x + rad * math.cos(2.0 * math.pi * j / n_ped),
                    ped_y + rad * math.sin(2.0 * math.pi * j / n_ped), z))
            for j in range(n_ped)
        ]
        ped_rings.append(ring)

    add_loft(
        bm,
        uv_layer,
        ped_rings,
        mat_idx=M_SHROUD,
        closed_u=False,
        cap_start=True,
        cap_end=True,
        sharp_rings={3, 4, 5},
    )

    return finalize_object(
        "M4_Column_Shroud",
        bm,
        slot_mats,
        col,
        location=Vector((0.0, 0.0, 0.0)),
        rot_matrix_3x3=Matrix.Identity(3),
    )


# ---------------------------------------------------------------------------
# Object 2 — M4_Stalk_Left_Signal (Pivot-Ready Turn Signal + High Beam + Wiper)
# ---------------------------------------------------------------------------
def build_left_signal_stalk(mats_dict: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    # Material slots: 0=shroud(ABS black), 1=rubber(pivot collar), 2=left_printed
    M_ABS, M_RUB, M_PRINT = 0, 1, 2
    slot_mats = [mats_dict["shroud"], mats_dict["rubber"], mats_dict["left_printed"]]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Authored in Stalk-Local Space (x_s, y_s, z_s) starting at gimbal pivot (0, 0, 0)
    # extending toward -x_s at +11 deg upward angle & gently curving +z_s toward driver!
    # Total reach: L = 0.194 m from pivot (-0.048, +0.014, -0.132) -> tip at x_w = -0.240, y_w = +0.051
    # (peeks cleanly ~15mm past 9:30 wheel rim while staying >= 27mm clear even at +12 deg high-beam pull!)
    ang_up = math.radians(11.0)
    ca, sa = math.cos(ang_up), math.sin(ang_up)

    def stalk_pt(s: float) -> tuple[Vector, Vector, Vector, Vector]:
        """Centerline point & orthonormal frame at distance s (m) along left stalk."""
        # Smooth ergonomic Z curve from 0 at pivot -> +0.044 m at outer paddle tip
        t = min(1.0, s / 0.194)
        z = 0.044 * (t * t * (3.0 - 2.0 * t)) * 0.85 + 0.044 * t * 0.15
        # Derivative dz/ds
        dt = 1.0 / 0.194
        dz = 0.044 * ((6 * t - 6 * t * t) * 0.85 + 0.15) * dt
        pos = Vector((-s * ca, s * sa, z))
        tang = Vector((-ca, sa, dz)).normalized()
        # Local vertical perpendicular roughly along +y_s
        v_up = Vector((sa, ca, 0.0)).normalized()
        v_fwd = tang.cross(v_up).normalized()
        if v_fwd.z < 0.0:
            v_fwd = -v_fwd
        v_up = v_fwd.cross(tang).normalized()
        return pos, tang, v_up, v_fwd

    # 1. Base Rubberized Gimbal Collar (s = 0 .. 0.032 m)
    n_c = 16
    boot_specs = [
        (0.000, 0.0115, 0.0115),
        (0.006, 0.0135, 0.0135),  # rounded gimbal ball tucked inside shroud pocket
        (0.018, 0.0120, 0.0115),
        (0.028, 0.0095, 0.0085),
        (0.032, 0.0082, 0.0072),
    ]
    boot_rings = []
    for s, ry, rz in boot_specs:
        pos, _, v_up, v_fwd = stalk_pt(s)
        ring = [pos + v_up * (ry * math.cos(2 * math.pi * j / n_c)) + v_fwd * (rz * math.sin(2 * math.pi * j / n_c))
                for j in range(n_c)]
        boot_rings.append(ring)
    add_loft(bm, uv_layer, boot_rings, mat_idx=M_RUB, cap_start=True, cap_end=True)

    # 2. Contoured Swept Stalk Arm + Rotary Wiper/Headlight Twist Collar + Flared Outer Paddle Tip
    # (s = 0.028 .. 0.194 m), 20-vert smooth rounded-pill cross-section
    n_p = 20
    # Stations: (s, half_height_y, half_depth_z, corner_r, knurl_amp, ring_sharp)
    arm_specs = [
        (0.028, 0.0072, 0.0056, 0.0052, 0.0, False),  # arm root inside rubber collar
        (0.055, 0.0076, 0.0060, 0.0054, 0.0, False),
        (0.085, 0.0088, 0.0070, 0.0062, 0.0, False),
        (0.106, 0.0102, 0.0082, 0.0074, 0.0, True),   # pre-collar shoulder
        (0.108, 0.0094, 0.0076, 0.0070, 0.0, True),   # recessed collar seam groove
        (0.111, 0.0116, 0.0114, 0.0110, 0.0005, True),# rotary twist collar start (R=11.6mm, subtle flutes!)
        (0.123, 0.0118, 0.0116, 0.0112, 0.0005, False),# rotary collar mid
        (0.135, 0.0116, 0.0114, 0.0110, 0.0005, True),# rotary collar end
        (0.138, 0.0096, 0.0078, 0.0072, 0.0, True),   # recessed seam groove behind outer paddle
        (0.141, 0.0114, 0.0084, 0.0064, 0.0, False),  # flared sculpted outer paddle start
        (0.156, 0.0120, 0.0086, 0.0062, 0.0, False),  # paddle mid (24 mm tall x 17 mm thick!)
        (0.174, 0.0122, 0.0086, 0.0060, 0.0, False),  # paddle wide graphic zone
        (0.186, 0.0114, 0.0080, 0.0060, 0.0, False),  # paddle rounded outer end
        (0.191, 0.0086, 0.0064, 0.0056, 0.0, True),   # washer end-cap bezel lip
        (0.192, 0.0064, 0.0056, 0.0052, 0.0, True),   # recessed washer push button collar
        (0.195, 0.0060, 0.0052, 0.0048, 0.0, True),   # proud circular washer push button tip!
    ]

    arm_rings = []
    sharp_set = set()
    for idx, (s, hy, hz, cr, knurl, is_sh) in enumerate(arm_specs):
        if is_sh:
            sharp_set.add(idx)
        pos, _, v_up, v_fwd = stalk_pt(s)
        pts_2d = rounded_rect_ring(n_p, hy, hz, cr)
        ring = []
        for j, (py, pz) in enumerate(pts_2d):
            if knurl > 0.0:
                scale = 1.0 + (knurl / max(0.005, hy)) * (1.0 if j % 2 == 0 else -1.0)
                py *= scale
                pz *= scale
            ring.append(pos + v_up * py + v_fwd * pz)
        arm_rings.append(ring)

    add_loft(bm, uv_layer, arm_rings, mat_idx=M_ABS, cap_start=True, cap_end=True, sharp_rings=sharp_set)

    # 3. Crisp Driver-Facing Printed Graphic Faceplate on Outer Paddle (s in [0.141, 0.186])
    # Slightly proud (+0.35 mm) contoured quad patch UV-mapped cleanly 0..1 -> MAT_Stalk_Left_Printed!
    # u=0 at outer tip (s=0.185) -> u=1 at inner paddle edge (s=0.142) so looking at front face, u runs left->right!
    nu_s = [0.185, 0.174, 0.163, 0.152, 0.142]
    nv_t = [-0.72, -0.36, 0.0, 0.36, 0.72]
    pgrid: list[list[bmesh.types.BMVert]] = []
    for iv, vt in enumerate(nv_t):
        row = []
        for iu, s in enumerate(nu_s):
            pos, _, v_up, v_fwd = stalk_pt(s)
            # Match paddle half-height ~11.8mm, half-depth ~8.6mm + 0.35mm proud micro-plate
            py = vt * 0.0102
            pz = 0.00875 + 0.0003 * (1.0 - vt * vt)
            row.append(bm.verts.new(pos + v_up * py + v_fwd * pz))
        pgrid.append(row)

    # Closed tiny bevel skirt on printed faceplate so it stays 100% manifold!
    for iv in range(len(nv_t) - 1):
        for iu in range(len(nu_s) - 1):
            v00 = pgrid[iv][iu]
            v10 = pgrid[iv][iu + 1]
            v11 = pgrid[iv + 1][iu + 1]
            v01 = pgrid[iv + 1][iu]
            f = bm.faces.new((v00, v10, v11, v01))
            f.material_index = M_PRINT
            f.smooth = True
            u0 = iu / float(len(nu_s) - 1)
            u1 = (iu + 1) / float(len(nu_s) - 1)
            # Map icon strip cleanly onto v in [0.30, 0.70] where icons live!
            v0 = 0.28 + 0.44 * (iv / float(len(nv_t) - 1))
            v1 = 0.28 + 0.44 * ((iv + 1) / float(len(nv_t) - 1))
            f.loops[0][uv_layer].uv = (u0, v0)
            f.loops[1][uv_layer].uv = (u1, v0)
            f.loops[2][uv_layer].uv = (u1, v1)
            f.loops[3][uv_layer].uv = (u0, v1)

    # Back-extrude printed patch 1.2mm into paddle body so ZERO open boundary edges exist!
    perim = (
        [pgrid[0][i] for i in range(len(nu_s))]
        + [pgrid[j][-1] for j in range(1, len(nv_t))]
        + [pgrid[-1][i] for i in range(len(nu_s) - 2, -1, -1)]
        + [pgrid[j][0] for j in range(len(nv_t) - 2, 0, -1)]
    )
    _, _, _, v_fwd_mid = stalk_pt(0.163)
    perim_back = [bm.verts.new(v.co - v_fwd_mid * 0.0014) for v in perim]
    n_pr = len(perim)
    for k in range(n_pr):
        kn = (k + 1) % n_pr
        f = bm.faces.new((perim[kn], perim[k], perim_back[k], perim_back[kn]))
        f.material_index = M_ABS
        f.smooth = True
    vc_b = bm.verts.new(sum((v.co for v in perim_back), Vector((0, 0, 0))) / float(n_pr))
    for k in range(n_pr):
        kn = (k + 1) % n_pr
        f = bm.faces.new((perim_back[k], perim_back[kn], vc_b))
        f.material_index = M_ABS
        f.smooth = False

    pivot_world = w2world(Vector((-0.048, 0.014, -0.132)))
    return finalize_object(
        "M4_Stalk_Left_Signal",
        bm,
        slot_mats,
        col,
        location=pivot_world,
        rot_matrix_3x3=R_COL,
    )


# ---------------------------------------------------------------------------
# Object 3 — M4_Stalk_Right_Retarder (Pivot-Ready Chunky Retarder Paddle)
# ---------------------------------------------------------------------------
def build_right_retarder_stalk(mats_dict: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    # Material slots: 0=shroud(ABS), 1=rubber(pivot cuff), 2=right_printed, 3=endcap_printed
    M_ABS, M_RUB, M_PRINT, M_ENDCAP = 0, 1, 2, 3
    slot_mats = [mats_dict["shroud"], mats_dict["rubber"], mats_dict["right_printed"], mats_dict["endcap_printed"]]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Authored in Stalk-Local Space starting at (0, 0, 0) extending along +26 deg toward 2:00 (+x_s, +y_s)!
    # Total reach L = 0.198 m -> peeks unmistakably behind 2:00-2:30 wheel arc while staying >= 42mm clear of rim!
    ang_up = math.radians(26.0)
    ca, sa = math.cos(ang_up), math.sin(ang_up)

    def ret_pt(s: float) -> tuple[Vector, Vector, Vector, Vector]:
        t = min(1.0, s / 0.198)
        # Gently angles +62 mm forward toward driver (+z_s) for natural fingertip reach behind wheel!
        z = 0.062 * (t * t * (3.0 - 2.0 * t)) * 0.72 + 0.062 * t * 0.28
        dt = 1.0 / 0.198
        dz = 0.062 * ((6 * t - 6 * t * t) * 0.72 + 0.28) * dt
        pos = Vector((s * ca, s * sa, z))
        tang = Vector((ca, sa, dz)).normalized()
        # Local width axis (perpendicular to stalk in XY, pointing toward ~11 o'clock / up-left)
        v_up = Vector((-sa, ca, 0.0)).normalized()
        v_fwd = tang.cross(v_up).normalized()
        if v_fwd.z < 0.0:
            v_fwd = -v_fwd
        v_up = v_fwd.cross(tang).normalized()
        return pos, tang, v_up, v_fwd

    # 1. Heavy-Duty Matte-Black Rubber Pivot Bellows Cuff (s = 0 .. 0.036 m)
    n_b = 18
    bellow_specs = [
        (0.000, 0.0155, 0.0145),
        (0.008, 0.0165, 0.0155),
        (0.016, 0.0135, 0.0128),  # bellows pleat valley
        (0.024, 0.0152, 0.0142),  # bellows pleat peak
        (0.032, 0.0125, 0.0115),
        (0.037, 0.0110, 0.0098),
    ]
    b_rings = []
    for s, ry, rz in bellow_specs:
        pos, _, v_up, v_fwd = ret_pt(s)
        ring = [pos + v_up * (ry * math.cos(2 * math.pi * j / n_b)) + v_fwd * (rz * math.sin(2 * math.pi * j / n_b))
                for j in range(n_b)]
        b_rings.append(ring)
    add_loft(bm, uv_layer, b_rings, mat_idx=M_RUB, cap_start=True, cap_end=True)

    # 2. Heavy Commercial Retarder Neck + Chunky Sculpted Paddle Handle (s = 0.032 .. 0.194 m)
    # 20-vert smooth rounded-rectangular cross-section with ergonomic rear finger scallop!
    n_p = 20
    # (s, half_w_y, half_d_z, corner_r, rear_scallop, sharp_flag)
    paddle_specs = [
        (0.032, 0.0085, 0.0070, 0.0045, 0.0000, False),  # sturdy neck root inside bellows
        (0.056, 0.0092, 0.0074, 0.0048, 0.0000, False),  # mid neck (18.4 x 14.8 mm)
        (0.082, 0.0108, 0.0086, 0.0052, 0.0000, False),  # flared transition to paddle
        (0.094, 0.0132, 0.0108, 0.0058, 0.0008, False),  # chunky grip shoulder start
        (0.114, 0.0144, 0.0118, 0.0060, 0.0018, False),  # ergonomic grip body (28.8 x 23.6 mm!)
        (0.142, 0.0146, 0.0120, 0.0060, 0.0020, False),  # mid-grip widest crown
        (0.170, 0.0142, 0.0116, 0.0060, 0.0012, False),  # outer grip body
        (0.186, 0.0132, 0.0110, 0.0062, 0.0000, False),  # tapered tip collar
        (0.192, 0.0114, 0.0106, 0.0085, 0.0000, True),   # circular end-cap bezel shoulder
        (0.194, 0.0098, 0.0098, 0.0092, 0.0000, True),   # recessed end-cap button well lip
    ]
    p_rings = []
    sh_set = set()
    for idx, (s, hy, hz, cr, scal, is_sh) in enumerate(paddle_specs):
        if is_sh:
            sh_set.add(idx)
        pos, _, v_up, v_fwd = ret_pt(s)
        pts_2d = rounded_rect_ring(n_p, hy, hz, cr)
        ring = []
        for py, pz in pts_2d:
            # Subtle ergonomic finger recess on rear face (pz < 0)
            if pz < 0.0 and scal > 0.0:
                pz += scal * (1.0 - (py / max(0.005, hy)) ** 2) * (-pz / max(0.005, hz))
            ring.append(pos + v_up * py + v_fwd * pz)
        p_rings.append(ring)

    add_loft(bm, uv_layer, p_rings, mat_idx=M_ABS, cap_start=True, cap_end=True, sharp_rings=sh_set)

    # 3. Circular End-Cap Auxiliary Push-Button (s = 0.193 .. 0.1985 m, R = 9.4 mm)
    n_cap = 24
    cap_specs = [
        (0.1925, 0.0094),
        (0.1965, 0.0094),
        (0.1982, 0.0084),  # smooth 1mm chamfered push-button crown
    ]
    cap_rings = []
    for s, rad in cap_specs:
        pos, _, v_up, v_fwd = ret_pt(s)
        ring = [pos + (v_up * math.cos(2 * math.pi * j / n_cap) + v_fwd * math.sin(2 * math.pi * j / n_cap)) * rad
                for j in range(n_cap)]
        cap_rings.append(ring)
    cap_faces = add_loft(bm, uv_layer, cap_rings, mat_idx=M_ABS, cap_start=True, cap_end=True, sharp_rings={1, 2})
    # Planar UV-map the front circular button face (last n_cap tris!) cleanly to MAT_Stalk_Endcap_Printed!
    pos_tip, _, v_up_t, v_fwd_t = ret_pt(0.1982)
    for f in cap_faces[-n_cap:]:
        f.material_index = M_ENDCAP
        f.smooth = False
        for loop in f.loops:
            rel = loop.vert.co - pos_tip
            u = 0.5 + (rel.dot(v_fwd_t) / 0.0185)
            v = 0.5 + (rel.dot(v_up_t) / 0.0185)
            loop[uv_layer].uv = (max(0.01, min(0.99, u)), max(0.01, min(0.99, v)))

    # 4. Crisp Driver-Facing Printed Graphic Faceplate on Retarder Paddle (s in [0.100, 0.184])
    # Cleanly displays progressive 5-bar white stage wedge + (B) retarder icon!
    nu_s = [0.102, 0.122, 0.143, 0.164, 0.183]
    nv_t = [-0.74, -0.37, 0.0, 0.37, 0.74]
    pgrid: list[list[bmesh.types.BMVert]] = []
    for iv, vt in enumerate(nv_t):
        row = []
        for iu, s in enumerate(nu_s):
            pos, _, v_up, v_fwd = ret_pt(s)
            py = vt * 0.0124
            pz = 0.01215 + 0.00035 * (1.0 - vt * vt)
            row.append(bm.verts.new(pos + v_up * py + v_fwd * pz))
        pgrid.append(row)

    for iv in range(len(nv_t) - 1):
        for iu in range(len(nu_s) - 1):
            v00 = pgrid[iv][iu]
            v10 = pgrid[iv][iu + 1]
            v11 = pgrid[iv + 1][iu + 1]
            v01 = pgrid[iv + 1][iu]
            f = bm.faces.new((v00, v10, v11, v01))
            f.material_index = M_PRINT
            f.smooth = True
            u0 = 0.06 + 0.88 * (iu / float(len(nu_s) - 1))
            u1 = 0.06 + 0.88 * ((iu + 1) / float(len(nu_s) - 1))
            v0 = 0.24 + 0.54 * (iv / float(len(nv_t) - 1))
            v1 = 0.24 + 0.54 * ((iv + 1) / float(len(nv_t) - 1))
            f.loops[0][uv_layer].uv = (u0, v0)
            f.loops[1][uv_layer].uv = (u1, v0)
            f.loops[2][uv_layer].uv = (u1, v1)
            f.loops[3][uv_layer].uv = (u0, v1)

    # Close backing skirt so faceplate is 100% manifold
    perim = (
        [pgrid[0][i] for i in range(len(nu_s))]
        + [pgrid[j][-1] for j in range(1, len(nv_t))]
        + [pgrid[-1][i] for i in range(len(nu_s) - 2, -1, -1)]
        + [pgrid[j][0] for j in range(len(nv_t) - 2, 0, -1)]
    )
    _, _, _, v_fwd_m = ret_pt(0.143)
    perim_back = [bm.verts.new(v.co - v_fwd_m * 0.0018) for v in perim]
    n_pr = len(perim)
    for k in range(n_pr):
        kn = (k + 1) % n_pr
        f = bm.faces.new((perim[kn], perim[k], perim_back[k], perim_back[kn]))
        f.material_index = M_ABS
        f.smooth = True
    vc_b = bm.verts.new(sum((v.co for v in perim_back), Vector((0, 0, 0))) / float(n_pr))
    for k in range(n_pr):
        kn = (k + 1) % n_pr
        f = bm.faces.new((perim_back[k], perim_back[kn], vc_b))
        f.material_index = M_ABS
        f.smooth = False

    pivot_world = w2world(Vector((0.048, 0.016, -0.132)))
    return finalize_object(
        "M4_Stalk_Right_Retarder",
        bm,
        slot_mats,
        col,
        location=pivot_world,
        rot_matrix_3x3=R_COL,
    )


# ---------------------------------------------------------------------------
# Object 4 — M4_Ignition_Key (Pivot-Ready Key Bow + Amber Tab + Dangling Keyring)
# ---------------------------------------------------------------------------
def build_ignition_key(mats_dict: dict[str, bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    # Material slots: 0=shroud(black key bow), 1=amber_tab, 2=key_steel
    M_BOW, M_AMBER, M_STEEL = 0, 1, 2
    slot_mats = [mats_dict["shroud"], mats_dict["amber_tab"], mats_dict["key_steel"]]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Build orthonormal twist frame R_key where local +Z = outward lock cylinder axis in World Space!
    axis_world = (R_COL @ IGN_AXIS_W).normalized()
    # Keep local +Y pointing cleanly upward in the vertical plane containing axis_world
    world_up = Vector((0.0, 0.0, 1.0))
    ex_k = world_up.cross(axis_world).normalized()
    ey_k = axis_world.cross(ex_k).normalized()
    R_key = Matrix((
        (ex_k.x, ey_k.x, axis_world.x),
        (ex_k.y, ey_k.y, axis_world.y),
        (ex_k.z, ey_k.z, axis_world.z),
    ))
    R_key_inv = R_key.transposed()

    # Gravity-down vector expressed in key-local space so keyring & auxiliary keys hang straight down!
    g_down = (R_key_inv @ Vector((0.0, 0.0, -1.0))).normalized()
    g_right = (R_key_inv @ Vector((1.0, 0.0, 0.0))).normalized()
    g_fwd = g_down.cross(g_right).normalized()
    g_right = g_fwd.cross(g_down).normalized()

    # 1. Steel Key Blade Neck seated inside keyhole (z_k = -0.008 .. +0.007 m)
    n_bl = 12
    blade_specs = [
        (-0.008, 0.0016, 0.0042, 0.0004),
        ( 0.007, 0.0018, 0.0046, 0.0005),
    ]
    bl_rings = []
    for z, hx, hy, cr in blade_specs:
        pts = rounded_rect_ring(n_bl, hx, hy, cr)
        bl_rings.append([Vector((x, y, z)) for x, y in pts])
    add_loft(bm, uv_layer, bl_rings, mat_idx=M_STEEL, cap_start=True, cap_end=True)

    # 2. Molded Black King Long Key Bow (36 mm long x 26 mm wide x 8 mm thick, z_k = +0.005 .. +0.041 m)
    n_bow = 16
    bow_specs = [
        (0.005, 0.0038, 0.0068, 0.0022),  # collar around steel blade
        (0.011, 0.0042, 0.0108, 0.0032),  # flared trapezoidal body start
        (0.022, 0.0044, 0.0130, 0.0036),  # widest grip body (26 mm wide x 8.8 mm thick)
        (0.034, 0.0040, 0.0124, 0.0036),  # outer shoulder
        (0.040, 0.0032, 0.0098, 0.0030),  # rounded rear bow tip
        (0.0415, 0.0020, 0.0072, 0.0020), # bevel crown
    ]
    bow_rings = []
    for z, hx, hy, cr in bow_specs:
        pts = rounded_rect_ring(n_bow, hx, hy, cr)
        ring = []
        for x, y in pts:
            # Subtle raised ergonomic center grip rib along x flanks
            if abs(y) < 0.0045 and 0.013 < z < 0.036:
                x *= 1.12
            ring.append(Vector((x, y, z)))
        bow_rings.append(ring)
    add_loft(bm, uv_layer, bow_rings, mat_idx=M_BOW, cap_start=True, cap_end=True)

    # 3. Signature Inset Amber/Orange Transponder Chip Tab on Key Bow Flank
    n_tab = 12
    tab_specs = [
        (0.014, 0.0034, 0.0032, 0.0010),
        (0.0155, 0.0046, 0.0036, 0.0012),
        (0.0215, 0.0046, 0.0036, 0.0012),
        (0.023, 0.0034, 0.0032, 0.0010),
    ]
    tab_rings = []
    for z, hx, hy, cr in tab_specs:
        pts = rounded_rect_ring(n_tab, hx, hy, cr)
        # Positioned neatly on the upper-visible flank (+y = +0.0085) of the black bow!
        tab_rings.append([Vector((x, y + 0.0082, z)) for x, y in pts])
    add_loft(bm, uv_layer, tab_rings, mat_idx=M_AMBER, cap_start=True, cap_end=True)

    # 4. Split Steel Keyring (R = 12 mm) hanging straight down along g_down from bow tip!
    eye_pt = Vector((0.0, -0.004, 0.038))
    ring_r = 0.012
    wire_r = 0.0013
    ring_ctr = eye_pt + g_down * (ring_r - 0.0015)
    n_tor_u, n_tor_v = 24, 8
    tor_rings = []
    for i in range(n_tor_u):
        a = 2.0 * math.pi * (i / float(n_tor_u))
        rad_dir = (-g_down) * math.cos(a) + g_fwd * math.sin(a)
        pt_c = ring_ctr + rad_dir * ring_r
        ring = []
        for j in range(n_tor_v):
            b = 2.0 * math.pi * (j / float(n_tor_v))
            ring.append(pt_c + rad_dir * (wire_r * math.cos(b)) + g_right * (wire_r * math.sin(b)))
        tor_rings.append(ring)
    add_loft(bm, uv_layer, tor_rings, mat_idx=M_STEEL, closed_u=True)

    # 5. Two Dangling Auxiliary Metal Keys hanging straight down with gravity from bottom of keyring!
    ring_bot = ring_ctr + g_down * ring_r
    for k_idx, (yaw_deg, lat_off, key_len) in enumerate([(-16.0, -0.0028, 0.044), (18.0, 0.0028, 0.039)]):
        ya = math.radians(yaw_deg)
        # Key axis hangs straight down along g_down with slight natural splay
        k_axis = (g_down + g_fwd * (0.08 * (1 if k_idx == 0 else -1))).normalized()
        k_flat = (g_right * math.cos(ya) + g_fwd * math.sin(ya)).normalized()
        k_wide = k_axis.cross(k_flat).normalized()
        k_flat = k_wide.cross(k_axis).normalized()
        k_orig = ring_bot + g_right * lat_off - g_down * 0.001

        k_specs = [
            (0.000, 0.0010, 0.0072),  # top bow loop
            (0.007, 0.0011, 0.0096),  # wide metal key head
            (0.015, 0.0011, 0.0086),  # head taper
            (0.018, 0.0010, 0.0036),  # blade neck
            (key_len - 0.005, 0.0009, 0.0034),  # notched blade
            (key_len, 0.0007, 0.0022),  # key tip
        ]
        k_rings = []
        for d_k, th, hw in k_specs:
            pts = rounded_rect_ring(10, th, hw, th * 0.7)
            c = k_orig + k_axis * d_k
            k_rings.append([c + k_flat * px + k_wide * py for px, py in pts])
        add_loft(bm, uv_layer, k_rings, mat_idx=M_STEEL, cap_start=True, cap_end=True)

    pivot_world = w2world(IGN_FACE_W)
    return finalize_object(
        "M4_Ignition_Key",
        bm,
        slot_mats,
        col,
        location=pivot_world,
        rot_matrix_3x3=R_key,
    )


# ---------------------------------------------------------------------------
# Mandatory Python Clearance & Animation Throw Simulation
# ---------------------------------------------------------------------------
def min_dist_between_objects(obj_a: bpy.types.Object, obj_b: bpy.types.Object) -> float:
    """Exact minimum world-space distance between vertex cloud of obj_a and BVH surface of obj_b."""
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    bvh_b = BVHTree.FromObject(obj_b, deps)
    mw_a = obj_a.matrix_world
    mw_b_inv = obj_b.matrix_world.inverted()
    min_d = 1e9
    for v in obj_a.data.vertices:
        p_w = mw_a @ v.co
        p_b = mw_b_inv @ p_w
        loc, _, _, dist = bvh_b.find_nearest(p_b)
        if loc is not None and dist < min_d:
            min_d = dist
    return min_d


def verify_animation_throws(
    wheel: bpy.types.Object,
    shroud: bpy.types.Object,
    left_stalk: bpy.types.Object,
    right_stalk: bpy.types.Object,
) -> None:
    print("\n=== AUTOMATED ANIMATION THROW & CLEARANCE VERIFICATION ===")

    # 1. Verify Shroud Floor Contact & Wheel Hub Gap
    shroud_world_zs = [(shroud.matrix_world @ v.co).z for v in shroud.data.vertices]
    z_min = min(shroud_world_zs)
    print(f"  M4_Column_Shroud Z_min = {z_min:.4f} m (expected {FLOOR_Z:.4f} m +/- 0.002 m)")
    assert abs(z_min - FLOOR_Z) <= 0.002, f"Shroud floor mismatch: {z_min:.4f}"

    # Check axial clearance between wheel rear hub (z_w = -0.092) and shroud front rim (z_w = -0.095)
    wheel_local_zmin = min(v.co.z for v in wheel.data.vertices)
    shroud_w_pts = [R_COL.transposed() @ ((shroud.matrix_world @ v.co) - P_HUB) for v in shroud.data.vertices]
    shroud_zmax_w = max(p.z for p in shroud_w_pts)
    hub_gap_mm = (wheel_local_zmin - shroud_zmax_w) * 1000.0
    print(f"  Wheel-to-Shroud hub axial gap = {hub_gap_mm:.2f} mm (expected ~3.0 mm)")
    assert 2.0 <= hub_gap_mm <= 4.5, f"Hub gap out of spec: {hub_gap_mm:.2f} mm"

    # 2. Simulate Left Signal Stalk Throws (+18 deg Z, -18 deg Z, +12 deg Y)
    orig_l_rot = left_stalk.rotation_euler.copy()
    for label, local_rot in [
        ("Rest (0 deg)", Matrix.Identity(3)),
        ("Left Signal (+18 deg Z)", Matrix.Rotation(math.radians(18.0), 3, "Z")),
        ("Right Signal (-18 deg Z)", Matrix.Rotation(math.radians(-18.0), 3, "Z")),
        ("High-Beam Pull (+12 deg Y)", Matrix.Rotation(math.radians(12.0), 3, "Y")),
    ]:
        left_stalk.rotation_euler = (R_COL @ local_rot).to_euler("XYZ")
        d_wheel = min_dist_between_objects(left_stalk, wheel) * 1000.0
        # Verify stalk outer-wall exit point stays strictly inside left shroud pocket bounds!
        # Sample centerline point at x_s = -0.023 (exact outer clamshell wall x_w = -0.071)
        p_exit_w = Vector((-0.048, 0.014, -0.132)) + (local_rot @ Vector((-0.023, 0.0045, 0.002)))
        in_y = -0.014 <= p_exit_w.y <= 0.042
        in_z = -0.151 <= p_exit_w.z <= -0.113
        print(f"  Left Stalk [{label}]: wheel_clear={d_wheel:.1f} mm (>=22mm), slot_exit=({p_exit_w.y*1000:+.1f}y, {p_exit_w.z*1000:+.1f}z mm) OK={in_y and in_z}")
        assert d_wheel >= 22.0, f"Left stalk too close to wheel in {label}: {d_wheel:.1f} mm"
        assert in_y and in_z, f"Left stalk clips shroud slot in {label}: {p_exit_w}"
    left_stalk.rotation_euler = orig_l_rot

    # 3. Simulate Right Retarder Throws (0 deg Stage 0 -> -36 deg Z Stage 4)
    orig_r_rot = right_stalk.rotation_euler.copy()
    for label, deg_z in [
        ("Stage 0 Rest (0 deg)", 0.0),
        ("Stage 2 (-18 deg Z)", -18.0),
        ("Stage 4 Max (-36 deg Z)", -36.0),
    ]:
        local_rot = Matrix.Rotation(math.radians(deg_z), 3, "Z")
        right_stalk.rotation_euler = (R_COL @ local_rot).to_euler("XYZ")
        d_wheel = min_dist_between_objects(right_stalk, wheel) * 1000.0
        ang_r = math.radians(26.0)
        p_exit_w = Vector((0.048, 0.016, -0.132)) + (local_rot @ Vector((0.025 * math.cos(ang_r), 0.025 * math.sin(ang_r), 0.002)))
        in_y = -0.019 <= p_exit_w.y <= 0.051
        in_z = -0.151 <= p_exit_w.z <= -0.113
        print(f"  Right Retarder [{label}]: wheel_clear={d_wheel:.1f} mm (>=22mm), slot_exit=({p_exit_w.y*1000:+.1f}y, {p_exit_w.z*1000:+.1f}z mm) OK={in_y and in_z}")
        assert d_wheel >= 22.0, f"Right retarder too close to wheel in {label}: {d_wheel:.1f} mm"
        assert in_y and in_z, f"Right retarder clips shroud slot in {label}: {p_exit_w}"
    right_stalk.rotation_euler = orig_r_rot
    bpy.context.view_layer.update()
    print("  ALL ANIMATION THROWS & CLEARANCES PASSED 100%!\n")


def main() -> None:
    col = bpy.data.collections.get("M4_Driver_Cockpit")
    assert col is not None, "M4_Driver_Cockpit collection missing!"
    wheel = bpy.data.objects.get("M4_Steering_Wheel")
    assert wheel is not None, "M4_Steering_Wheel missing!"

    mats = create_column_materials()
    shroud = build_column_shroud(mats, col)
    left_stalk = build_left_signal_stalk(mats, col)
    right_stalk = build_right_retarder_stalk(mats, col)
    ign_key = build_ignition_key(mats, col)

    # Check individual triangle budgets
    for obj, cap in [
        (wheel, 9450),
        (shroud, 7200),
        (left_stalk, 2500),
        (right_stalk, 2500),
        (ign_key, 1500),
    ]:
        t = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        assert t <= cap, f"{obj.name} exceeded tri cap: {t} > {cap}"

    verify_animation_throws(wheel, shroud, left_stalk, right_stalk)

    # Keep VIEW_3D in MATERIAL preview
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            for sp in area.spaces:
                if sp.type == "VIEW_3D":
                    sp.shading.type = "MATERIAL"

    # Remove any temporary inspection cameras before saving
    for cname in ("_TMP_INSPECT_CAM", "_TMP_POV_CAM"):
        c = bpy.data.objects.get(cname)
        if c is not None:
            d = c.data
            bpy.data.objects.remove(c, do_unlink=True)
            if d and d.users == 0:
                bpy.data.cameras.remove(d)

    # Pack all textures, save .blend, and export all M4_Driver_Cockpit objects to FBX
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"Saved blend: {BLEND_PATH}")

    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = wheel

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
    print(f"Exported M4 FBX: {EXPORT_PATH} ({os.path.getsize(EXPORT_PATH):,} bytes)")

    # Summary Table
    print("\n=== M4_Driver_Cockpit HERO ASSEMBLY SUMMARY ===")
    for o in col.objects:
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        rot_d = tuple(round(math.degrees(v), 2) for v in o.rotation_euler)
        loc_r = tuple(round(v, 4) for v in o.location)
        print(f"  {o.name:24s} | {t:5d} tris | loc={loc_r} | rot_xyz_deg={rot_d}")


if __name__ == "__main__":
    main()
