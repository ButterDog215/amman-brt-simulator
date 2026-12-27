"""Build ceramic frit dot-matrix borders ("heat escape dots") on ALL bus windows (M2.4).

Targets:
  - M1_Window_Frit_Dots inside M1_Exterior_Shell:
      * M1_Glass_Windshield (52 mm ribbon)
      * M1_Glass_Rear       (52 mm ribbon)
      * M1_Glass_Side       (36 mm ribbon across all 42 side windows, driver window & transoms)
  - M2_Door_Front_LeafF/R & M2_Door_Mid_LeafF/R inside M2_Movable_Exterior:
      * 36 mm ribbon attached cleanly inside each door leaf (preserving exact Origins & transforms)

Every frit ribbon is a 100% closed manifold thin shell (0.6 mm thick, offset +1.8 mm inward from glass)
with constant real-world dot pitch (~12 mm per dot column -> 16 dots per 192 mm UV repeat) and
v=0 at outer frame edge -> v=1 fading cleanly into transparent glass. Zero Z-fighting, 0 non-manifold edges!
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

TEX_FRIT = r"C:\BRT Project\assets\textures\exterior\window_frit_dots.png"
MAT_FRIT_NAME = "MAT_Window_Frit_Dots"
BUS_CENTER = Vector((0.0, 0.0, 1.65))

# 16 dots across 1024 px at ~12 mm dot pitch => 0.192 m per 1.0 U repeat
UV_TILE_METERS = 0.192
INWARD_OFFSET = 0.0018   # +1.8 mm inward toward cabin (clear of glass & M1_Glass_FritMask)
RIBBON_THICK  = 0.0006   # 0.6 mm closed manifold shell (visible both inside & outside)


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


def ensure_frit_material():
    mat = bpy.data.materials.get(MAT_FRIT_NAME) or bpy.data.materials.new(MAT_FRIT_NAME)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_image_packed(TEX_FRIT)
    tex.image.colorspace_settings.name = "sRGB"
    tex.extension = "REPEAT"

    bsdf.inputs["Roughness"].default_value = 0.35
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    bsdf.inputs["Emission Strength"].default_value = 0.0

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    mat.diffuse_color = (0.03, 0.03, 0.035, 1.0)
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    return mat


def _extract_island_boundary_loops(src_obj, mat_name_filter=None):
    """Return list of (ordered_world_pts, avg_inward_normal) for each glass pane island."""
    bm = bmesh.new()
    bm.from_mesh(src_obj.data)
    bm.faces.ensure_lookup_table()
    mw = src_obj.matrix_world
    nmat = mw.to_3x3().inverted().transposed()

    valid_faces = set()
    for f in bm.faces:
        if mat_name_filter is None:
            valid_faces.add(f.index)
        else:
            m = src_obj.data.materials[f.material_index] if f.material_index < len(src_obj.data.materials) else None
            if m and mat_name_filter in m.name:
                valid_faces.add(f.index)

    vis = set()
    results = []
    for f in bm.faces:
        if f.index not in valid_faces or f.index in vis:
            continue
        # BFS connected island inside valid_faces
        q = [f]
        comp = []
        vis.add(f.index)
        while q:
            cur = q.pop()
            comp.append(cur)
            for e in cur.edges:
                for lf in e.link_faces:
                    if lf.index in valid_faces and lf.index not in vis:
                        vis.add(lf.index)
                        q.append(lf)

        comp_set = set(c.index for c in comp)
        # Collect directed boundary half-edges (edges with exactly 1 face in comp_set)
        adj = {}
        for c in comp:
            for lp in c.loops:
                e = lp.edge
                cnt = sum(1 for lf in e.link_faces if lf.index in comp_set)
                if cnt == 1:
                    v0 = lp.vert
                    v1 = lp.link_loop_next.vert
                    adj.setdefault(v0.index, []).append((v1.index, v0.co.copy(), v1.co.copy()))

        if not adj:
            continue

        # Walk boundary cycle(s)
        used_starts = set()
        for start_idx in list(adj.keys()):
            if start_idx in used_starts:
                continue
            loop_pts = []
            cur_idx = start_idx
            guard = 0
            while cur_idx not in used_starts and guard < 500:
                used_starts.add(cur_idx)
                nxts = adj.get(cur_idx, [])
                if not nxts:
                    break
                nxt_idx, p0, _ = nxts[0]
                loop_pts.append(mw @ p0)
                cur_idx = nxt_idx
                guard += 1
            if len(loop_pts) < 3:
                continue

            # Compute inward (cabin-facing) normal for each vertex along loop
            centroid = sum(loop_pts, Vector((0, 0, 0))) / len(loop_pts)
            avg_n = sum(((nmat @ c.normal).normalized() for c in comp), Vector((0.0, 0.0, 0.0)))
            if avg_n.length < 1e-6:
                avg_n = (BUS_CENTER - centroid).normalized()
            else:
                avg_n.normalize()
            # Ensure avg_n points INWARD toward bus cabin center
            to_in = BUS_CENTER - centroid
            # For windshield/rear, primarily +/-Y; for side windows, +/-X
            if abs(avg_n.x) > 0.5:
                if avg_n.x * (-centroid.x) < 0:
                    avg_n = -avg_n
            elif abs(avg_n.y) > 0.5:
                if avg_n.y * (-centroid.y) < 0:
                    avg_n = -avg_n
            else:
                if avg_n.dot(to_in) < 0:
                    avg_n = -avg_n

            # Ensure loop winding is CCW when viewed from +avg_n (inside cabin)
            # Compute signed area along avg_n
            s_area = 0.0
            for i in range(len(loop_pts)):
                a = loop_pts[i] - centroid
                b = loop_pts[(i + 1) % len(loop_pts)] - centroid
                s_area += a.cross(b).dot(avg_n)
            if s_area < 0:
                loop_pts.reverse()

            results.append((loop_pts, avg_n))

    bm.free()
    return results


def _add_closed_frit_ribbon(bm, uv_layer, loop_pts, inward_n, width, mat_idx, inv_mat=None):
    """Build a 100% closed manifold thin ribbon (outer ring -> inner mitered ring, 2 faces + edge rims)."""
    n_pts = len(loop_pts)
    if n_pts < 3:
        return

    # Deduplicate consecutive near-identical points
    clean = []
    for p in loop_pts:
        if not clean or (p - clean[-1]).length > 1e-4:
            clean.append(p)
    if len(clean) >= 2 and (clean[0] - clean[-1]).length <= 1e-4:
        clean.pop()
    n_pts = len(clean)
    if n_pts < 3:
        return

    # Clamp width safely to 35% of smallest span so tiny panes never self-intersect
    centroid = sum(clean, Vector((0, 0, 0))) / n_pts
    min_dist_c = min((p - centroid).length for p in clean)
    eff_w = min(width, min_dist_c * 0.42)

    # Compute clean mitered inner points in the pane's surface plane
    # Since loop is CCW around inward_n, inward perpendicular to edge (p1-p0) is inward_n.cross(dir)
    inner_pts = []
    for i in range(n_pts):
        p_prev = clean[(i - 1) % n_pts]
        p_curr = clean[i]
        p_next = clean[(i + 1) % n_pts]

        d0 = (p_curr - p_prev)
        d0 = d0 - inward_n * d0.dot(inward_n)
        d1 = (p_next - p_curr)
        d1 = d1 - inward_n * d1.dot(inward_n)

        if d0.length < 1e-5 or d1.length < 1e-5:
            in_dir = (centroid - p_curr).normalized()
            inner_pts.append(p_curr + in_dir * eff_w)
            continue
        d0.normalize()
        d1.normalize()

        in0 = inward_n.cross(d0).normalized()
        in1 = inward_n.cross(d1).normalized()
        bis = in0 + in1
        if bis.length < 1e-4:
            inner_pts.append(p_curr + in0 * eff_w)
        else:
            bis.normalize()
            denom = max(0.45, bis.dot(in0))
            miter_len = min(eff_w / denom, eff_w * 1.8)
            inner_pts.append(p_curr + bis * miter_len)

    # Two layers offset inward from glass: front (closest to cabin) and back (closest to glass)
    off_back  = inward_n * INWARD_OFFSET
    off_front = inward_n * (INWARD_OFFSET + RIBBON_THICK)

    def xform(p):
        return (inv_mat @ p) if inv_mat is not None else p

    out_f = [bm.verts.new(xform(p + off_front)) for p in clean]
    in_f  = [bm.verts.new(xform(p + off_front)) for p in inner_pts]
    out_b = [bm.verts.new(xform(p + off_back))  for p in clean]
    in_b  = [bm.verts.new(xform(p + off_back))  for p in inner_pts]

    # Build per-segment quads with constant-scale UVs (U runs along edge length, V=0 outer -> V=1 inner)
    u_acc = 0.0
    for i in range(n_pts):
        j = (i + 1) % n_pts
        seg_len = (clean[j] - clean[i]).length
        u0 = u_acc / UV_TILE_METERS
        u1 = (u_acc + seg_len) / UV_TILE_METERS
        u_acc += seg_len

        # Cabin-facing front quad (+inward_n)
        ff = bm.faces.new((out_f[i], out_f[j], in_f[j], in_f[i]))
        ff.material_index = mat_idx
        ff.smooth = False
        uvs_f = [(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)]
        for k, lp in enumerate(ff.loops):
            lp[uv_layer].uv = uvs_f[k]

        # Exterior-facing back quad (-inward_n) -> visible through glass from outside!
        fb = bm.faces.new((out_b[j], out_b[i], in_b[i], in_b[j]))
        fb.material_index = mat_idx
        fb.smooth = False
        uvs_b = [(u1, 0.0), (u0, 0.0), (u0, 1.0), (u1, 1.0)]
        for k, lp in enumerate(fb.loops):
            lp[uv_layer].uv = uvs_b[k]

        # Outer edge cap (solid black v=0.05)
        fo = bm.faces.new((out_b[i], out_b[j], out_f[j], out_f[i]))
        fo.material_index = mat_idx
        fo.smooth = False
        for lp in fo.loops:
            lp[uv_layer].uv = (0.0, 0.05)

        # Inner edge cap (100% transparent v=0.98)
        fi = bm.faces.new((in_f[i], in_f[j], in_b[j], in_b[i]))
        fi.material_index = mat_idx
        fi.smooth = False
        for lp in fi.loops:
            lp[uv_layer].uv = (0.0, 0.98)


def build_m1_window_frit(mat_frit):
    col = bpy.data.collections["M1_Exterior_Shell"]
    name = "M1_Window_Frit_Dots"
    old = bpy.data.objects.get(name)
    if old:
        m = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if m and m.users == 0:
            bpy.data.meshes.remove(m)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    specs = [
        ("M1_Glass_Windshield", 0.052),
        ("M1_Glass_Rear",       0.052),
        ("M1_Glass_Side",       0.036),
    ]
    total_panes = 0
    for gname, width in specs:
        gobj = bpy.data.objects[gname]
        loops = _extract_island_boundary_loops(gobj)
        for (pts, inv_n) in loops:
            _add_closed_frit_ribbon(bm, uv_layer, pts, inv_n, width, 0, inv_mat=None)
            total_panes += 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    assert nm == 0, f"M1_Window_Frit_Dots non-manifold: {nm}"

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_frit)

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)

    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    print(f"  Built {name}: {total_panes} window panes, {tris} tris, non_manifold=0")
    return obj


def build_m2_door_frits(mat_frit):
    door_names = [
        "M2_Door_Front_LeafF",
        "M2_Door_Front_LeafR",
        "M2_Door_Mid_LeafF",
        "M2_Door_Mid_LeafR",
    ]
    for dname in door_names:
        dobj = bpy.data.objects[dname]
        # Ensure MAT_Window_Frit_Dots slot exists
        mat_idx = None
        for i, m in enumerate(dobj.data.materials):
            if m and m.name == MAT_FRIT_NAME:
                mat_idx = i
                break
        if mat_idx is None:
            dobj.data.materials.append(mat_frit)
            mat_idx = len(dobj.data.materials) - 1

        # Remove any existing frit faces for idempotency
        bm = bmesh.new()
        bm.from_mesh(dobj.data)
        uv_layer = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
        old_faces = [f for f in bm.faces if f.material_index == mat_idx]
        if old_faces:
            bmesh.ops.delete(bm, geom=old_faces, context="FACES")

        # Extract door glass boundary loop(s) in world space, then transform into door-local space
        loops = _extract_island_boundary_loops(dobj, mat_name_filter="MAT_Glass_Passenger")
        inv_mw = dobj.matrix_world.inverted()
        for (pts, inv_n) in loops:
            _add_closed_frit_ribbon(bm, uv_layer, pts, inv_n, 0.036, mat_idx, inv_mat=inv_mw)

        nm_frit = sum(1 for e in bm.edges if (not e.is_manifold) and any(f.material_index == mat_idx for f in e.link_faces))
        assert nm_frit == 0, f"{dname} frit non-manifold: {nm_frit}"
        bm.to_mesh(dobj.data)
        bm.free()
        dobj.data.update()
        tris = sum(len(p.vertices) - 2 for p in dobj.data.polygons)
        print(f"  Updated {dname}: {len(loops)} glass pane(s) fritted, {tris} tris, frit non_manifold=0")


def main():
    mat_frit = ensure_frit_material()
    build_m1_window_frit(mat_frit)
    build_m2_door_frits(mat_frit)


if __name__ == "__main__":
    main()
