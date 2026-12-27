"""M2.4c — Strip `www.king-long.com` sunshade texture (`sunshade_kinglong.png`), convert
the front windshield sunshade blind on `M3_Front_Bulkhead_Props` to plain unbranded
matte-black, audit all packed/linked textures across `M1_Branding_Layer`, `M1_Exterior_Shell`,
and `M3_Interior_Cabin` for leftover URLs, pack/save `.blend`, and re-export
`KingLong_XMQ6127AGW_M1_Branding.fbx` & `KingLong_XMQ6127AGW_M3_Interior.fbx`.
"""

from __future__ import annotations

import os
import time
import bpy

BLEND_PATH = r"C:\BRT Project\assets\blender\KingLong_XMQ6127AGW_M2.blend"
EXPORT_DIR = r"C:\BRT Project\assets\exports"


def make_plain_sunshade_mat() -> bpy.types.Material:
    name = "MAT_Sunshade_Plain_Black"
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    bsdf.inputs["Base Color"].default_value = (0.022, 0.024, 0.027, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.35
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    mat.diffuse_color = (0.035, 0.038, 0.043, 1.0)
    mat.roughness = 0.68
    mat.metallic = 0.0
    mat.use_backface_culling = False
    return mat


def strip_sunshade_url() -> None:
    plain_mat = make_plain_sunshade_mat()
    replaced_slots = 0

    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        for idx, slot in enumerate(obj.material_slots):
            m = slot.material
            if m and (m.name == "MAT_Sunshade_KingLong" or "sunshade_kinglong" in m.name.lower()):
                obj.material_slots[idx].material = plain_mat
                replaced_slots += 1
                print(f"  Replaced {m.name} -> {plain_mat.name} on {obj.name} slot [{idx}]")

    # Purge MAT_Sunshade_KingLong material datablock(s)
    for m in list(bpy.data.materials):
        if m.name == "MAT_Sunshade_KingLong" or "sunshade_kinglong" in m.name.lower():
            print(f"  Purging material datablock: {m.name}")
            bpy.data.materials.remove(m, do_unlink=True)

    # Purge sunshade_kinglong.png image datablock(s)
    for img in list(bpy.data.images):
        fp = (img.filepath or "").lower()
        if "sunshade_kinglong" in img.name.lower() or "sunshade_kinglong" in fp:
            print(f"  Purging image datablock: {img.name} ({img.filepath})")
            bpy.data.images.remove(img, do_unlink=True)

    print(f"  Sunshade URL strip complete (slots updated: {replaced_slots})")


def audit_textures_and_Verify() -> None:
    forbidden = ("king-long.com", "www.", "http://", "https://", "sunshade_kinglong")
    for img in bpy.data.images:
        label = f"{img.name} | {img.filepath}".lower()
        for bad in forbidden:
            assert bad not in label, f"FORBIDDEN IMAGE REMAINS: {img.name} ({img.filepath})"

    for mat in bpy.data.materials:
        assert "sunshade_kinglong" not in mat.name.lower(), f"FORBIDDEN MATERIAL REMAINS: {mat.name}"

    print("  Texture & Material URL Gate: PASSED (0 forbidden URLs or sunshade_kinglong references)")


def export_collection_fbx(col_name: str, fbx_name: str) -> int:
    col = bpy.data.collections[col_name]
    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
        if o.type == "MESH":
            o.select_set(True)
    out_p = os.path.join(EXPORT_DIR, fbx_name)
    time.sleep(0.25)
    bpy.ops.export_scene.fbx(
        filepath=out_p,
        use_selection=True,
        axis_forward="-Y",
        axis_up="Z",
        bake_space_transform=False,
        path_mode="COPY",
        embed_textures=True,
    )
    sz = os.path.getsize(out_p)
    print(f"  Exported {fbx_name}: {sz:,} bytes")
    return sz


def main() -> None:
    cur = os.path.abspath(bpy.data.filepath) if bpy.data.filepath else ""
    if os.path.normcase(cur) != os.path.normcase(BLEND_PATH):
        bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)

    strip_sunshade_url()
    audit_textures_and_Verify()

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"  Saved packed blend: {BLEND_PATH}")

    sz_brand = export_collection_fbx("M1_Branding_Layer", "KingLong_XMQ6127AGW_M1_Branding.fbx")
    sz_int = export_collection_fbx("M3_Interior_Cabin", "KingLong_XMQ6127AGW_M3_Interior.fbx")
    sz_shell = os.path.getsize(os.path.join(EXPORT_DIR, "KingLong_XMQ6127AGW_M1_Shell.fbx"))
    print(f"SUMMARY: M1_Branding.fbx={sz_brand} B, M3_Interior.fbx={sz_int} B, M1_Shell.fbx={sz_shell} B (untouched)")


if __name__ == "__main__":
    main()
