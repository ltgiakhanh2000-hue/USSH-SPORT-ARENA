"""
Optimizes the 11 Pixar modular hair GLBs for fast web game loading WITHOUT
overwriting any source .blend file or touching hair_free_04_long_wavy_girl.glb!

Sources (READ-ONLY):
  - assets-src/blender/scenes/hairs/hair_*.blend (11 pixar_hair files)

Outputs (web-optimized GLBs):
  - apps/web/public/assets/models/hairs/hair_*.glb
  - assets-src/blender/previews/rig_qa/hair_optimize_audit.json

Target per hair GLB:
  - <= 14,500 tris (decimated only if higher, preserving UVMap, Col, smooth shading & material slots)
  - Packed images downscaled to web sizes (albedo 512px, normal 512px, roughness 512px)
  - Exported as JPEG-embedded GLB (quality=88) -> ~350-650 KB each (down from ~5 MB!)
"""

from __future__ import annotations

import json
import struct
from pathlib import Path
from typing import Dict, List

import bpy

REPO_ROOT = Path(__file__).resolve().parents[3]
SCENES_HAIRS = REPO_ROOT / "assets-src" / "blender" / "scenes" / "hairs"
MODELS_HAIRS = REPO_ROOT / "apps" / "web" / "public" / "assets" / "models" / "hairs"
AUDIT_PATH = REPO_ROOT / "assets-src" / "blender" / "previews" / "rig_qa" / "hair_optimize_audit.json"

TARGET_SLUGS = [
    # Male (7)
    "hair_p01_dinsai_quiff",
    "hair_p02_pixar_hero_part",
    "hair_p03_wavy_tousled",
    "hair_m01_crop_textured",
    "hair_m02_wavy_comma_perm",
    "hair_m03_swept_pompadour",
    "hair_m04_middle_part_comma",
    # Female (4) — hair_free_04_long_wavy_girl is intentionally EXCLUDED (untouched!)
    "hair_f01_side_tucked_silky",
    "hair_f02_fluffy_twintails",
    "hair_f03_low_twin_buns",
    "hair_f04_half_up_layered",
]

TARGET_MAX_TRIS = 12800


def _count_tris(obj: bpy.types.Object) -> int:
    return sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)


def _inspect_glb(glb_path: Path) -> Dict:
    with open(glb_path, "rb") as f:
        magic, ver, _ = struct.unpack("<4sII", f.read(12))
        assert magic == b"glTF" and ver == 2
        jlen, _ = struct.unpack("<II", f.read(8))
        j = json.loads(f.read(jlen).decode("utf-8"))
    tris = 0
    attrs = set()
    for m in j.get("meshes", []):
        for p in m.get("primitives", []):
            if "indices" in p:
                tris += j["accessors"][p["indices"]]["count"] // 3
            attrs.update(p.get("attributes", {}).keys())
    mats = [m.get("name") for m in j.get("materials", [])]
    imgs = [
        {
            "name": im.get("name"),
            "mime": im.get("mimeType"),
            "kb": round(j["bufferViews"][im["bufferView"]]["byteLength"] / 1024.0, 1)
            if "bufferView" in im else 0,
        }
        for im in j.get("images", [])
    ]
    return {
        "glb_kb": round(glb_path.stat().st_size / 1024.0, 1),
        "tris": tris,
        "attrs": sorted(attrs),
        "materials": mats,
        "images": imgs,
    }


def _optimize_one(slug: str) -> Dict:
    src_blend = SCENES_HAIRS / f"{slug}.blend"
    out_glb = MODELS_HAIRS / f"{slug}.glb"
    assert src_blend.exists(), f"Missing source blend: {src_blend}"

    before_kb = round(out_glb.stat().st_size / 1024.0, 1) if out_glb.exists() else 0.0

    bpy.ops.wm.read_homefile(use_empty=True)
    with bpy.data.libraries.load(str(src_blend), link=False) as (df, dt):
        dt.objects = list(df.objects)
    for o in dt.objects:
        if o is None:
            continue
        bpy.context.scene.collection.objects.link(o)

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    assert meshes, f"No mesh found in {src_blend}"
    hair_obj = meshes[0]
    src_tris = _count_tris(hair_obj)

    # Decimate smoothly in memory ONLY if above target budget
    if src_tris > TARGET_MAX_TRIS:
        ratio = max(0.10, min(0.95, TARGET_MAX_TRIS / src_tris))
        bpy.ops.object.select_all(action="DESELECT")
        hair_obj.select_set(True)
        bpy.context.view_layer.objects.active = hair_obj
        mod = hair_obj.modifiers.new("WebDecimate", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.delimit = {"MATERIAL", "UV", "SEAM"}
        bpy.ops.object.modifier_apply(modifier=mod.name)
        for p in hair_obj.data.polygons:
            p.use_smooth = True

    dec_tris = _count_tris(hair_obj)

    # Downscale packed textures to 512px for fast web lobby loading (keeps velvety look!)
    for img in bpy.data.images:
        if img.size[0] > 512 or img.size[1] > 512:
            img.scale(min(512, img.size[0]), min(512, img.size[1]))

    bpy.ops.object.select_all(action="DESELECT")
    hair_obj.select_set(True)
    bpy.context.view_layer.objects.active = hair_obj

    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="JPEG",
        export_image_quality=88,
    )

    info = _inspect_glb(out_glb)
    print(
        f"  [{slug:30s}] tris: {src_tris:6d} -> {info['tris']:5d} | "
        f"size: {before_kb:6.1f} KB -> {info['glb_kb']:5.1f} KB | "
        f"mats={info['materials']} attrs={info['attrs']}"
    )
    return {
        "slug": slug,
        "before_kb": before_kb,
        "src_tris": src_tris,
        "dec_tris": dec_tris,
        **info,
    }


def main() -> None:
    print(f"[HAIR_OPT] Optimizing {len(TARGET_SLUGS)} modular hairs (max_tris={TARGET_MAX_TRIS})")
    AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
    results: List[Dict] = []
    for slug in TARGET_SLUGS:
        results.append(_optimize_one(slug))
    total_before = sum(r["before_kb"] for r in results) / 1024.0
    total_after = sum(r["glb_kb"] for r in results) / 1024.0
    AUDIT_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\n[DONE] Total hair pack size: {total_before:.2f} MB -> {total_after:.2f} MB | audit -> {AUDIT_PATH}")


if __name__ == "__main__":
    main()
