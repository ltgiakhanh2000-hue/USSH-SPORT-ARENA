"""
Master build, GLB export, CONTRACT.md audit, and preview render script (v9).

Usage:
  blender --background --python build_characters.py            # full 15 views + duo
  blender --background --python build_characters.py -- --check # fast 6 check views
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import bpy
from mathutils import Vector

PIPELINE_DIR = Path(__file__).resolve().parent
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

from config import FEMALE_SPEC, MALE_SPEC, CharacterSpec
from preview_studio import render_character_views, render_duo_overview, setup_studio
from stylized_onmodel_builder import build_stylized_onmodel_student

REPO_ROOT = PIPELINE_DIR.parents[2]
SCENES_DIR = REPO_ROOT / "assets-src" / "blender" / "scenes"
MODELS_DIR = REPO_ROOT / "apps" / "web" / "public" / "assets" / "models"
PREVIEWS_RAW_DIR = REPO_ROOT / "assets-src" / "blender" / "previews" / "characters" / "raw"

SCENES_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)
PREVIEWS_RAW_DIR.mkdir(parents=True, exist_ok=True)


def _reset_scene() -> None:
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def _collect_audit(
    spec: CharacterSpec,
    arm: bpy.types.Object,
    meshes: List[bpy.types.Object],
    max_infl: int,
    blend_path: Path,
    glb_path: Path,
) -> Dict:
    all_vs = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
    min_z = min(v.z for v in all_vs)
    max_z = max(v.z for v in all_vs)
    height_m = max_z - min_z
    head_b = arm.data.bones["head"]
    head_h = (head_b.tail_local - head_b.head_local).length
    tris = sum(sum(max(0, len(p.vertices) - 2) for p in o.data.polygons) for o in meshes)
    mats = sorted({m.name for o in meshes for m in o.data.materials if m is not None})
    shape_keys = []
    for o in meshes:
        if o.data.shape_keys:
            for kb in o.data.shape_keys.key_blocks:
                if kb.name != "Basis":
                    shape_keys.append(f"{o.name}:{kb.name}={round(kb.value, 3)}")

    return {
        "slug": spec.slug,
        "gender": spec.gender,
        "height_m": round(height_m, 3),
        "head_height_m": round(head_h, 3),
        "head_ratio": round(height_m / max(1e-4, head_h), 2),
        "min_z": round(min_z, 4),
        "tris": tris,
        "glb_mb": round(glb_path.stat().st_size / (1024 * 1024), 3),
        "materials": mats,
        "material_count": len(mats),
        "armature": arm.name,
        "bone_count": len(arm.data.bones),
        "max_bone_influences": max_infl,
        "shape_keys": shape_keys,
        "mesh_count": len(meshes),
        "mesh_names": sorted(o.name for o in meshes),
        "blend_path": str(blend_path),
        "glb_path": str(glb_path),
    }


def _export_glb(arm: bpy.types.Object, meshes: List[bpy.types.Object], glb_path: Path) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="JPEG",
        export_image_quality=88,
        export_skins=True,
        export_morph=True,
        export_morph_normal=True,
        export_animations=True,
        export_nla_strips=True,
    )


def _build_and_render_one(
    spec: CharacterSpec,
    check_only: bool,
) -> Tuple[Dict, Dict[str, Dict[str, List[float]]], Dict[str, Tuple[float, float, float]]]:
    _reset_scene()
    col_char = bpy.data.collections.new(spec.slug)
    bpy.context.scene.collection.children.link(col_char)
    arm, meshes, landmarks, max_infl = build_stylized_onmodel_student(spec, col_char)

    blend_path = SCENES_DIR / f"{spec.slug}.blend"
    glb_path = MODELS_DIR / f"{spec.slug}.glb"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    _export_glb(arm, meshes, glb_path)

    col_studio = bpy.data.collections.new("Studio")
    bpy.context.scene.collection.children.link(col_studio)
    cam = setup_studio(col_studio)
    audit = _collect_audit(spec, arm, meshes, max_infl, blend_path, glb_path)
    anchors = render_character_views(cam, spec.gender, audit["height_m"], landmarks, PREVIEWS_RAW_DIR, check_only=check_only)

    print("\n================ CONTRACT.MD AUDIT (v9 ON-MODEL) ================")
    print(json.dumps(audit, indent=2))
    print("=================================================================\n")
    return audit, anchors, landmarks


def _render_duo(lm_m: Dict[str, Tuple[float, float, float]], lm_f: Dict[str, Tuple[float, float, float]]) -> Dict:
    _reset_scene()
    offsets = {"char_student_male": -0.52, "char_student_female": 0.52}
    for slug, ox in offsets.items():
        bp = SCENES_DIR / f"{slug}.blend"
        with bpy.data.libraries.load(str(bp), link=False) as (df, dt):
            dt.collections = [c for c in df.collections if c == slug]
        for c in dt.collections:
            if c is None:
                continue
            bpy.context.scene.collection.children.link(c)
            for o in c.objects:
                if o.parent is None:
                    o.location.x += ox
    col_studio = bpy.data.collections.new("Studio")
    bpy.context.scene.collection.children.link(col_studio)
    cam = setup_studio(col_studio)
    return render_duo_overview(cam, PREVIEWS_RAW_DIR / "duo_overview.png", lm_m, lm_f)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    check_only = "--check" in argv
    print(f"[USSH Character Pipeline v9] Blender {bpy.app.version_string} | check_only={check_only}")

    audit_m, anchors_m, lm_m = _build_and_render_one(MALE_SPEC, check_only)
    audit_f, anchors_f, lm_f = _build_and_render_one(FEMALE_SPEC, check_only)

    if check_only:
        print("[USSH Character Pipeline v9] CHECK renders ready.")
        return

    duo_anchors = _render_duo(lm_m, lm_f)
    all_anchors = {}
    all_anchors.update(anchors_m)
    all_anchors.update(anchors_f)
    all_anchors["duo_overview"] = duo_anchors

    (PREVIEWS_RAW_DIR / "audit.json").write_text(
        json.dumps({"male": audit_m, "female": audit_f}, indent=2), encoding="utf-8"
    )
    (PREVIEWS_RAW_DIR / "anchors.json").write_text(json.dumps(all_anchors, indent=2), encoding="utf-8")
    print("[USSH Character Pipeline v9] DONE — both characters built, exported, and rendered.")


if __name__ == "__main__":
    main()

