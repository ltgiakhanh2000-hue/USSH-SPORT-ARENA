"""Build, Export, Round-Trip Verify & Render USSH Sculpted Anime Hairs v3.

Usage:
  blender --background --python build_hairs_v3.py -- --final
  blender --background --python build_hairs_v3.py -- --only hair_m01_swept_side_layer --fast
  blender --background --python build_hairs_v3.py -- --gender male --final
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Dict, List

import bmesh
import bpy
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from core import Base, render_hair_views
from styles_female import FEMALE_BUILDERS
from styles_male import MALE_BUILDERS

REPO_ROOT = HERE.parents[2]
SCENES_HAIRS = REPO_ROOT / "assets-src" / "blender" / "scenes" / "hairs"
MODELS_HAIRS = REPO_ROOT / "apps" / "web" / "public" / "assets" / "models" / "hairs"
PREV_DIR = HERE / "previews"
META_PATH = PREV_DIR / "hairs_v3_meta.json"

SCENES_HAIRS.mkdir(parents=True, exist_ok=True)
MODELS_HAIRS.mkdir(parents=True, exist_ok=True)
PREV_DIR.mkdir(parents=True, exist_ok=True)


def _export_hair_blend_and_glb(hair_obj: bpy.types.Object, base: Base, slug: str) -> Dict:
    """Transform mesh to hair_socket local space, save clean .blend & export .glb."""
    blend_path = SCENES_HAIRS / f"{slug}.blend"
    glb_path = MODELS_HAIRS / f"{slug}.glb"

    # Work on a standalone copy so the active scene stays intact for rendering
    me_copy = hair_obj.data.copy()
    me_copy.name = f"char_{slug}_exp"
    me_copy.transform(base.X)
    orig_name = hair_obj.name
    hair_obj.name = f"{orig_name}_tmp"
    tmp_obj = bpy.data.objects.new(orig_name, me_copy)
    bpy.context.scene.collection.objects.link(tmp_obj)
    tmp_obj.matrix_world = Matrix.Identity(4)

    # Save clean single-object .blend library
    if blend_path.exists():
        blend_path.unlink()
    bpy.data.libraries.write(str(blend_path), {tmp_obj}, fake_user=True)

    # Export .glb selected
    bpy.ops.object.select_all(action="DESELECT")
    tmp_obj.select_set(True)
    bpy.context.view_layer.objects.active = tmp_obj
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

    bpy.data.objects.remove(tmp_obj, do_unlink=True)
    bpy.data.meshes.remove(me_copy, do_unlink=True)
    hair_obj.name = orig_name

    return {
        "blend_path": str(blend_path),
        "glb_path": str(glb_path),
        "glb_kb": round(glb_path.stat().st_size / 1024.0, 1),
    }


def _roundtrip_verify_glb(glb_path: str) -> Dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    total_tris = 0
    nonmanifold = 0
    open_edges = 0
    has_uv = False
    has_col = False
    mats = set()
    for o in meshes:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.edges.ensure_lookup_table()
        total_tris += sum(max(0, len(f.verts) - 2) for f in bm.faces)
        nonmanifold += sum(1 for e in bm.edges if not e.is_manifold)
        open_edges += sum(1 for e in bm.edges if len(e.link_faces) == 1)
        bm.free()
        if len(o.data.uv_layers) > 0:
            has_uv = True
        if len(o.data.color_attributes) > 0:
            has_col = True
        for m in o.data.materials:
            if m:
                mats.add(m.name)
    tex_count = len(bpy.data.images)
    return {
        "rt_meshes": len(meshes),
        "rt_tris": total_tris,
        "rt_nonmanifold": nonmanifold,
        "rt_open_edges": open_edges,
        "rt_has_uv": has_uv,
        "rt_has_col": has_col,
        "rt_tex_count": tex_count,
        "rt_materials": sorted(mats),
    }


def _parse_args() -> Dict:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    only = None
    gender = "all"
    fast = False
    if "--only" in argv:
        only = set(argv[argv.index("--only") + 1].split(","))
    if "--gender" in argv:
        gender = argv[argv.index("--gender") + 1].lower()
    if "--fast" in argv:
        fast = True
    return {"only": only, "gender": gender, "fast": fast}


def main() -> None:
    args = _parse_args()
    only = args["only"]
    gender_filter = args["gender"]
    fast = args["fast"]

    views = ("front", "q34", "side", "back") if fast else ("front", "q34", "side", "back", "cavity")
    res = 560 if fast else 640
    samples = 18 if fast else 28

    meta_map: Dict[str, Dict] = {}
    if META_PATH.exists():
        try:
            for item in json.loads(META_PATH.read_text(encoding="utf-8")):
                meta_map[item["slug"]] = item
        except Exception:
            meta_map = {}

    jobs: List[tuple] = []
    if gender_filter in ("all", "male"):
        for slug, (code, label, ref, fn) in MALE_BUILDERS.items():
            if only is None or slug in only or code in only:
                jobs.append(("male", slug, code, label, ref, fn))
    if gender_filter in ("all", "female"):
        for slug, (code, label, ref, fn) in FEMALE_BUILDERS.items():
            if only is None or slug in only or code in only:
                jobs.append(("female", slug, code, label, ref, fn))

    print(f"[HAIR_V3] Building {len(jobs)} styles | fast={fast} | res={res} | samples={samples}")

    for gender, slug, code, label, ref, fn in jobs:
        print(f"\n=== [{code}] {slug} ({gender}, ref={ref}) ===")
        base = Base(gender)
        hair_obj, stats = fn(base)
        print(f"  [MESH] tris={stats['tris']} verts={stats['verts']} nm={stats['nonmanifold']} open={stats['open_edges']} min_sd={stats['min_clearance_mm']}mm clips={stats['clipped_verts']} mats={stats['materials']}")

        # Render BEFORE exporting copy so object sits directly at base.O in POSE mode
        tgt_z = -0.052 if slug == "hair_f04_half_up_layered" else -0.024
        dist_mul = 1.12 if slug in ("hair_f02_fluffy_twintails", "hair_f04_half_up_layered") else 1.0
        render_hair_views(
            base, hair_obj, str(PREV_DIR), slug,
            views=views, res=res, samples=samples,
            use_denoising=False, tgt_z_off=tgt_z, dist_mul=dist_mul,
        )

        # Save .blend and export .glb in hair_socket local space
        exp = _export_hair_blend_and_glb(hair_obj, base, slug)
        rt = _roundtrip_verify_glb(exp["glb_path"])
        print(f"  [GLB RT] {exp['glb_kb']} KB | tris={rt['rt_tris']} nm={rt['rt_nonmanifold']} open={rt['rt_open_edges']} uv={rt['rt_has_uv']} col={rt['rt_has_col']} tex={rt['rt_tex_count']} mats={rt['rt_materials']}")

        meta_map[slug] = {
            "code": code,
            "slug": slug,
            "gender": gender,
            "label": label,
            "ref": ref,
            "tris": stats["tris"],
            "glb_kb": exp["glb_kb"],
            "nonmanifold": stats["nonmanifold"],
            "open_edges": stats["open_edges"],
            "min_clearance_mm": stats["min_clearance_mm"],
            "clipped_verts": stats["clipped_verts"],
            "materials": stats["materials"],
            **rt,
        }

    # Keep stable ordering M1..M4 then F1..F4
    order = list(MALE_BUILDERS.keys()) + list(FEMALE_BUILDERS.keys())
    ordered = [meta_map[k] for k in order if k in meta_map]
    META_PATH.write_text(json.dumps(ordered, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[DONE] Wrote {META_PATH} ({len(ordered)} items)")


if __name__ == "__main__":
    main()
