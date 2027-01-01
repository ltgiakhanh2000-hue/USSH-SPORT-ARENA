"""Unified CLI Builder for USSH Stylized Pixar Sculpted Velvet Hair (`pixar_hair`).

Builds, exports to `hair_socket` local space, round-trip verifies GLB, renders
multi-angle preview shots, and updates metadata for ALL 11 production hairs:
  - Male (7): P1-P3 (promoted) + M1-M4 (new from HinhMau_Toc/male_hair_1..4.png)
  - Female (4): F1-F4 (unified Pixar v4, cobalt-navy mat_accent clip/ties)

Production outputs:
  - .blend  : assets-src/blender/scenes/hairs/<slug>.blend
  - .glb    : apps/web/public/assets/models/hairs/<slug>.glb
  - renders : assets-src/blender/pixar_hair/previews/
  - meta    : previews/pixar_male_meta.json, previews/pixar_female_meta.json

Usage:
  blender --background --python assets-src/blender/pixar_hair/build_pixar_hairs.py
  blender --background --python assets-src/blender/pixar_hair/build_pixar_hairs.py -- --gender female --fast
  blender --background --python assets-src/blender/pixar_hair/build_pixar_hairs.py -- --gender male --group m --fast
  blender --background --python assets-src/blender/pixar_hair/build_pixar_hairs.py -- --only M1,F4 --fast
"""

from __future__ import annotations

import json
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
from styles_male import ALL_MALE_BUILDERS, MALE_NEW_BUILDERS, MALE_PROMOTED_BUILDERS

REPO_ROOT = HERE.parents[2]
SCENES_HAIRS = REPO_ROOT / "assets-src" / "blender" / "scenes" / "hairs"
MODELS_HAIRS = REPO_ROOT / "apps" / "web" / "public" / "assets" / "models" / "hairs"
PREV_DIR = HERE / "previews"
MALE_META_PATH = PREV_DIR / "pixar_male_meta.json"
FEMALE_META_PATH = PREV_DIR / "pixar_female_meta.json"

SCENES_HAIRS.mkdir(parents=True, exist_ok=True)
MODELS_HAIRS.mkdir(parents=True, exist_ok=True)
PREV_DIR.mkdir(parents=True, exist_ok=True)


def _export_blend_and_glb(hair_obj: bpy.types.Object, base: Base, slug: str) -> Dict:
    """Transform mesh into `hair_socket` local space, save clean .blend & export .glb."""
    blend_path = SCENES_HAIRS / f"{slug}.blend"
    glb_path = MODELS_HAIRS / f"{slug}.glb"

    me_copy = hair_obj.data.copy()
    me_copy.name = f"char_{slug}_exp"
    me_copy.transform(base.X)
    orig_name = hair_obj.name
    hair_obj.name = f"{orig_name}_tmp"
    tmp_obj = bpy.data.objects.new(orig_name, me_copy)
    bpy.context.scene.collection.objects.link(tmp_obj)
    tmp_obj.matrix_world = Matrix.Identity(4)

    if blend_path.exists():
        blend_path.unlink()
    bpy.data.libraries.write(str(blend_path), {tmp_obj}, fake_user=True)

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
    return {
        "rt_meshes": len(meshes),
        "rt_tris": total_tris,
        "rt_nonmanifold": nonmanifold,
        "rt_open_edges": open_edges,
        "rt_has_uv": has_uv,
        "rt_has_col": has_col,
        "rt_tex_count": len(bpy.data.images),
        "rt_materials": sorted(mats),
    }


def _load_meta_map(path: Path) -> Dict[str, Dict]:
    meta_map: Dict[str, Dict] = {}
    if path.exists():
        try:
            for item in json.loads(path.read_text(encoding="utf-8")):
                meta_map[item["slug"]] = item
        except Exception:
            meta_map = {}
    return meta_map


def _parse_args() -> Dict:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    only = None
    gender = "all"
    group = "all"
    fast = False
    if "--only" in argv:
        only = set(argv[argv.index("--only") + 1].split(","))
    if "--gender" in argv:
        gender = argv[argv.index("--gender") + 1].lower()
    if "--group" in argv:
        group = argv[argv.index("--group") + 1].lower()
    if "--fast" in argv:
        fast = True
    return {"only": only, "gender": gender, "group": group, "fast": fast}


def main() -> None:
    args = _parse_args()
    only = args["only"]
    gender_filter = args["gender"]
    group = args["group"]
    fast = args["fast"]

    male_meta = _load_meta_map(MALE_META_PATH)
    female_meta = _load_meta_map(FEMALE_META_PATH)

    jobs: List[tuple] = []
    if gender_filter in ("all", "male"):
        male_map = ALL_MALE_BUILDERS
        if group == "p":
            male_map = MALE_PROMOTED_BUILDERS
        elif group == "m":
            male_map = MALE_NEW_BUILDERS
        for slug, (code, label, ref, fn) in male_map.items():
            if only is None or slug in only or code in only:
                grp_tag = "promoted" if code.startswith("P") else "new"
                jobs.append(("male", slug, code, grp_tag, label, ref, fn))

    if gender_filter in ("all", "female"):
        for slug, (code, label, ref, fn) in FEMALE_BUILDERS.items():
            if only is None or slug in only or code in only:
                jobs.append(("female", slug, code, "female", label, ref, fn))

    print(f"[PIXAR_HAIR] Building {len(jobs)} styles | gender={gender_filter} | group={group} | fast={fast}")

    ran_male = False
    ran_female = False
    for gender, slug, code, grp_tag, label, ref, fn in jobs:
        print(f"\n=== [{code}] {slug} ({gender}, group={grp_tag}, ref={ref}) ===")
        base = Base(gender)
        hair_obj, stats = fn(base)
        print(
            f"  [MESH] tris={stats['tris']} verts={stats['verts']} nm={stats['nonmanifold']} "
            f"open={stats['open_edges']} min_sd={stats['min_clearance_mm']}mm "
            f"clips={stats['clipped_verts']} mats={stats['materials']}"
        )

        if gender == "male":
            views = ("front", "q34", "side", "back", "cavity")
            res = 520 if fast else 640
            samples = 16 if fast else 28
            tgt_z = -0.014
            dist_mul = 1.07
            ran_male = True
        else:
            views = ("front", "q34", "side", "back") if fast else ("front", "q34", "side", "back", "cavity")
            res = 560 if fast else 640
            samples = 18 if fast else 28
            tgt_z = -0.052 if slug == "hair_f04_half_up_layered" else -0.024
            dist_mul = 1.12 if slug in ("hair_f02_fluffy_twintails", "hair_f04_half_up_layered") else 1.0
            ran_female = True

        render_hair_views(
            base, hair_obj, str(PREV_DIR), slug,
            views=views, res=res, samples=samples,
            use_denoising=False, tgt_z_off=tgt_z, dist_mul=dist_mul,
        )

        exp = _export_blend_and_glb(hair_obj, base, slug)
        rt = _roundtrip_verify_glb(exp["glb_path"])
        print(
            f"  [GLB RT] {exp['glb_kb']} KB | tris={rt['rt_tris']} nm={rt['rt_nonmanifold']} "
            f"open={rt['rt_open_edges']} uv={rt['rt_has_uv']} col={rt['rt_has_col']} "
            f"tex={rt['rt_tex_count']} mats={rt['rt_materials']}"
        )

        record = {
            "code": code,
            "slug": slug,
            "group": grp_tag,
            "gender": gender,
            "label": label,
            "ref": ref,
            **stats,
            "glb_kb": exp["glb_kb"],
            **rt,
        }
        if gender == "male":
            male_meta[slug] = record
        else:
            female_meta[slug] = record

    if ran_male:
        ordered_m = [male_meta[k] for k in ALL_MALE_BUILDERS.keys() if k in male_meta]
        MALE_META_PATH.write_text(json.dumps(ordered_m, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\n[DONE] Wrote {MALE_META_PATH} ({len(ordered_m)} styles)")

    if ran_female:
        ordered_f = [female_meta[k] for k in FEMALE_BUILDERS.keys() if k in female_meta]
        FEMALE_META_PATH.write_text(json.dumps(ordered_f, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\n[DONE] Wrote {FEMALE_META_PATH} ({len(ordered_f)} styles)")


if __name__ == "__main__":
    main()
