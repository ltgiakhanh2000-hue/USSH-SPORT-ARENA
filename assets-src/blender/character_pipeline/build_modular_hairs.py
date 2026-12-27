"""
Builds, exports (.blend + .glb), and renders multi-angle previews for all 9 modular
black FAH-reference hairstyles, including:
  - 4 turnaround views on dark silhouette head (Front, Right, Back, Left — matching FAH!)
  - 1 bottom-3/4 underside cavity view ("hõm") proving clean hollow hat interior!
  - 1 fitted verification shot attached to hair_socket on the smooth hairless base!

Usage:
  blender --background --python build_modular_hairs.py
  blender --background --python build_modular_hairs.py -- --styles hair_01_spiky_quiff,hair_02_slicked_back
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List

import bmesh
import bpy
from mathutils import Matrix, Vector

PIPELINE_DIR = Path(__file__).resolve().parent
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

from hair_core import create_black_hair_materials, load_canonical_cranium
from hair_styles import HAIR_STYLES

REPO_ROOT = PIPELINE_DIR.parents[2]
SCENES_DIR = REPO_ROOT / "assets-src" / "blender" / "scenes"
HAIRS_BLEND_DIR = SCENES_DIR / "hairs"
HAIRS_GLB_DIR = REPO_ROOT / "apps" / "web" / "public" / "assets" / "models" / "hairs"
PREV_RAW_DIR = REPO_ROOT / "assets-src" / "blender" / "previews" / "hairs" / "raw"

HAIRS_BLEND_DIR.mkdir(parents=True, exist_ok=True)
HAIRS_GLB_DIR.mkdir(parents=True, exist_ok=True)
PREV_RAW_DIR.mkdir(parents=True, exist_ok=True)


def _reset_scene() -> None:
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def _setup_hair_studio(bg_color=(0.30, 0.33, 0.37, 1.0), samples=24) -> bpy.types.Object:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.10

    world = bpy.data.worlds.new("HairStudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = bg_color
    bg.inputs["Strength"].default_value = 0.72
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    def add_area(name, loc, tgt, energy, color, size):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.color, ld.size = energy, color, size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)

    # Balanced soft lighting so sculpted ridges read cleanly in rich velvety BLACK (not silver!)
    add_area("hk_key", (0.55, -0.78, 0.55), (0.0, 0.0, 0.0), 9.0, (1.0, 0.96, 0.92), 0.78)
    add_area("hk_fill", (-0.68, -0.45, 0.35), (0.0, 0.0, 0.0), 5.5, (0.82, 0.90, 1.0), 0.90)
    add_area("hk_rim_l", (-0.62, 0.68, 0.42), (0.0, 0.0, 0.0), 7.5, (0.94, 0.97, 1.0), 0.72)
    add_area("hk_rim_r", (0.62, 0.68, 0.42), (0.0, 0.0, 0.0), 7.5, (1.0, 0.94, 0.88), 0.72)
    add_area("hk_bot", (0.0, -0.45, -0.58), (0.0, 0.0, 0.0), 6.0, (0.88, 0.93, 1.0), 0.75)

    cd = bpy.data.cameras.new("hk_cam")
    cd.lens = 58.0
    cam = bpy.data.objects.new("hk_cam", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def _add_dark_silhouette_dummy(radii: Vector) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
    for v in bm.verts:
        v.co.x *= radii.x * 0.985
        v.co.y *= radii.y * 0.985
        v.co.z *= radii.z * 0.985
    me = bpy.data.meshes.new("_dummy_head")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("_dummy_head", me)
    for p in obj.data.polygons:
        p.use_smooth = True
    mat = bpy.data.materials.new("_mat_dummy_black")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.005, 0.005, 0.006, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.98
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.0
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _build_one_hair(style: Dict, radii: Vector, fitted_only: bool = False) -> Dict:
    slug = style["slug"]
    blend_path = HAIRS_BLEND_DIR / f"{slug}.blend"
    glb_path = HAIRS_GLB_DIR / f"{slug}.glb"
    if fitted_only and blend_path.exists() and glb_path.exists():
        # Fast path: only re-render *_fitted.png mounted on updated hairless bases!
        target_gender = style["target"]
        base_blend = SCENES_DIR / f"char_student_{target_gender}_hairless.blend"
        bpy.ops.wm.open_mainfile(filepath=str(base_blend))
        with bpy.data.libraries.load(str(blend_path), link=False) as (df, dt):
            dt.objects = [f"char_{slug}"]
        h_obj = dt.objects[0]
        tris = sum(max(0, len(p.vertices) - 2) for p in h_obj.data.polygons)
        mats_used = [m.name for m in h_obj.data.materials]
        glb_kb = glb_path.stat().st_size / 1024.0
        bpy.context.scene.collection.objects.link(h_obj)
        sock = bpy.data.objects["hair_socket"]
        h_obj.parent = sock
        h_obj.matrix_parent_inverse = Matrix.Identity(4)
        h_obj.location = (0.0, 0.0, 0.0)
        h_obj.rotation_euler = (0.0, 0.0, 0.0)
        h_obj.scale = (1.0, 1.0, 1.0)
        bpy.context.view_layer.update()

        cam = _setup_hair_studio(bg_color=(0.72, 0.77, 0.85, 1.0), samples=16)
        sw = sock.matrix_world.translation
        for o in bpy.data.objects:
            if o.type == "LIGHT":
                o.data.energy *= 8.0
        scene = bpy.context.scene
        scene.render.resolution_x = 540
        scene.render.resolution_y = 540
        scene.render.image_settings.file_format = "PNG"
        ftgt = Vector((0.0, sw.y, sw.z - (0.09 if slug == "hair_09_half_up_long" else 0.025)))
        cam.location = (0.48 if slug == "hair_09_half_up_long" else 0.42, sw.y - (0.76 if slug == "hair_09_half_up_long" else 0.64), sw.z + 0.03)
        cam.rotation_euler = (ftgt - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(PREV_RAW_DIR / f"{slug}_fitted.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [fitted-only] {slug}_fitted.png")
        return {
            "code": style["code"], "slug": slug, "label": style["label"],
            "target": target_gender, "tris": tris, "glb_kb": round(glb_kb, 1),
            "materials": mats_used, "blend_path": str(blend_path), "glb_path": str(glb_path),
        }
    print(f"\n=== Building modular hair (v5 sculpted): {slug} ===")
    _reset_scene()
    mat_hair, mat_band = create_black_hair_materials()

    obj, qa = style["fn"](radii, mat_hair, mat_band)

    tris = qa["total_tris"]
    mats_used = [m.name for m in obj.data.materials]

    blend_path = HAIRS_BLEND_DIR / f"{slug}.blend"
    glb_path = HAIRS_GLB_DIR / f"{slug}.glb"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    glb_kb = glb_path.stat().st_size / 1024.0
    print(f"  [export] {blend_path.name} | {glb_path.name} ({tris} tris, {glb_kb:.1f} KB, mats={mats_used})")

    # Render 4 turnaround angles on dark silhouette head (FAH-style!) + 1 bottom cavity ("hõm") view!
    cam = _setup_hair_studio(bg_color=(0.32, 0.35, 0.39, 1.0), samples=14)
    scene = bpy.context.scene
    scene.render.resolution_x = 500
    scene.render.resolution_y = 500
    scene.render.image_settings.file_format = "PNG"

    dummy = _add_dark_silhouette_dummy(radii)
    tgt = Vector((0.0, 0.015 if slug in ("hair_06_low_ponytail_short", "hair_07_high_twintails", "hair_08_low_twin_buns", "hair_09_half_up_long") else 0.0, -0.06 if slug == "hair_09_half_up_long" else 0.01))
    dist = 0.88 if slug == "hair_09_half_up_long" else 0.72
    turnaround = [
        ("front", (0.0, -dist, 0.02)),
        ("right", (-dist, 0.0, 0.02)),
        ("back", (0.0, dist, 0.02)),
        ("left", (dist, 0.0, 0.02)),
    ]
    for vn, loc in turnaround:
        cam.location = loc
        cam.rotation_euler = (tgt - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        out_p = PREV_RAW_DIR / f"{slug}_{vn}.png"
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)

    # Hide dummy to clearly show the REAL HOLLOW INTERIOR CAVITY ("hõm như cái nón")!
    dummy.hide_render = True
    cam.location = (0.34, -0.40, -0.44)
    cam.rotation_euler = (Vector((0.0, 0.01, 0.03)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(PREV_RAW_DIR / f"{slug}_cavity.png")
    bpy.ops.render.render(write_still=True)

    # Now render FITTED shot mounted at hair_socket on the smooth hairless base!
    target_gender = style["target"]
    base_blend = SCENES_DIR / f"char_student_{target_gender}_hairless.blend"
    bpy.ops.wm.open_mainfile(filepath=str(base_blend))
    with bpy.data.libraries.load(str(blend_path), link=False) as (df, dt):
        dt.objects = [f"char_{slug}"]
    h_obj = dt.objects[0]
    bpy.context.scene.collection.objects.link(h_obj)
    sock = bpy.data.objects["hair_socket"]
    h_obj.parent = sock
    h_obj.matrix_parent_inverse = Matrix.Identity(4)
    h_obj.location = (0.0, 0.0, 0.0)
    h_obj.rotation_euler = (0.0, 0.0, 0.0)
    h_obj.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()

    cam = _setup_hair_studio(bg_color=(0.72, 0.77, 0.85, 1.0), samples=24)
    sw = sock.matrix_world.translation
    # Boost lights gently for daylight character backdrop
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.data.energy *= 8.0
    scene = bpy.context.scene
    scene.render.resolution_x = 540
    scene.render.resolution_y = 540
    scene.render.image_settings.file_format = "PNG"
    is_long = slug == "hair_09_half_up_long"
    is_wide = slug == "hair_07_high_twintails"
    is_mullet = slug == "hair_m05_mullet"
    ftgt = Vector((0.0, sw.y, sw.z - (0.145 if is_long else (0.055 if is_mullet else 0.030))))
    cam.location = (
        0.56 if is_long else (0.50 if is_wide else (0.48 if is_mullet else 0.44)),
        sw.y - (0.94 if is_long else (0.80 if is_wide else (0.72 if is_mullet else 0.66))),
        sw.z + 0.04,
    )
    cam.rotation_euler = (ftgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(PREV_RAW_DIR / f"{slug}_fitted.png")
    bpy.ops.render.render(write_still=True)

    # Strict 90° side profile fitted shot for all male cuts (verifies fade, quiff, bangs drape, mullet tail!)
    if target_gender == "male":
        cam.location = (-0.74 if not is_mullet else -0.82, sw.y + 0.02, sw.z + (0.0 if not is_mullet else -0.02))
        stgt = Vector((0.0, sw.y + 0.02, sw.z - (0.055 if is_mullet else 0.020)))
        cam.rotation_euler = (stgt - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(PREV_RAW_DIR / f"{slug}_fitted_side.png")
        bpy.ops.render.render(write_still=True)

    return {
        "code": style["code"],
        "slug": slug,
        "label": style["label"],
        "target": target_gender,
        "tris": tris,
        "glb_kb": round(glb_kb, 1),
        "components": qa["components"],
        "open_edges": qa["open_edges"],
        "crown_loft_cm": qa["crown_loft_cm"],
        "materials": mats_used,
        "blend_path": str(blend_path),
        "glb_path": str(glb_path),
    }


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only_slugs = None
    if "--styles" in argv:
        idx = argv.index("--styles")
        only_slugs = set(argv[idx + 1].split(","))
    fitted_only = "--fitted-only" in argv

    radii, _ = load_canonical_cranium()
    print(f"[HAIR BUILDER] Canonical cranium radii={tuple(round(x, 4) for x in radii)}")

    selected = [s for s in HAIR_STYLES if only_slugs is None or s["slug"] in only_slugs]
    meta_path = PREV_RAW_DIR / "hairs_meta.json"
    existing: Dict[str, Dict] = {}
    if meta_path.exists():
        try:
            for item in json.loads(meta_path.read_text(encoding="utf-8")):
                existing[item["slug"]] = item
        except Exception:
            pass

    for st in selected:
        info = _build_one_hair(st, radii, fitted_only=fitted_only)
        existing[info["slug"]] = info

    ordered = [existing[s["slug"]] for s in HAIR_STYLES if s["slug"] in existing]
    meta_path.write_text(json.dumps(ordered, indent=2), encoding="utf-8")
    print(f"\n[DONE] Built {len(selected)} hairstyles; saved {meta_path}")


if __name__ == "__main__":
    main()
