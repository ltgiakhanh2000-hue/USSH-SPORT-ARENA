"""Build, export, round-trip verify, and render all 4 USSH Anime Ribbon hairstyles.

Usage:
  blender -b --python build_anime_hairs.py
  blender -b --python build_anime_hairs.py -- anime_m01_soft_curtain
  blender -b --python build_anime_hairs.py -- --noview
"""

from __future__ import annotations

import json
import os
import sys
import time
from typing import Dict, List

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import core
import ribbon_engine as RE
import styles

OUT_DIR = os.path.join(HERE, "out")
PREV_DIR = os.path.join(HERE, "previews")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(PREV_DIR, exist_ok=True)


def _export_hair_in_socket_space(obj: bpy.types.Object, base: core.Base, slug: str) -> Dict[str, float]:
    """Transform mesh from Head Frame -> hair_socket local space, save .blend and .glb."""
    me = obj.data
    me.transform(base.X)
    me.update()
    obj.matrix_world = Matrix.Identity(4)

    blend_path = os.path.join(OUT_DIR, f"hair_{slug}.blend")
    glb_path = os.path.join(OUT_DIR, f"hair_{slug}.glb")

    bpy.data.libraries.write(blend_path, {obj}, compress=True)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_attributes=True,
        export_materials="EXPORT",
    )
    return {
        "blend_path": blend_path,
        "glb_path": glb_path,
        "glb_kb": round(os.path.getsize(glb_path) / 1024.0, 1),
        "blend_kb": round(os.path.getsize(blend_path) / 1024.0, 1),
    }


def _roundtrip_verify_and_render(st: Dict, glb_path: str, noview: bool = False) -> Dict:
    """Re-open approved hairless base in POSE, import exported GLB, attach to hair_socket, and render."""
    gender = st["gender"]
    slug = st["slug"]
    base_blend = os.path.join(core.SCENES, f"char_student_{gender}_hairless.blend")
    bpy.ops.wm.open_mainfile(filepath=base_blend)

    arm = bpy.data.objects.get("arm_student")
    if arm and arm.data:
        arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    sock = bpy.data.objects["hair_socket"]
    head_origin = sock.evaluated_get(dg).matrix_world.translation.copy()

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    imported = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    if not imported:
        raise RuntimeError(f"GLB round-trip import returned no mesh for {slug}")
    h_obj = imported[0]

    # Attach directly to hair_socket with zero local offset (exact runtime contract!)
    h_obj.parent = sock
    h_obj.matrix_parent_inverse = Matrix.Identity(4)
    h_obj.location = (0.0, 0.0, 0.0)
    h_obj.rotation_euler = (0.0, 0.0, 0.0)
    h_obj.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()

    # Check exported GLB attributes & textures on round-trip
    me = h_obj.data
    has_uv = len(me.uv_layers) > 0
    has_col = len(me.color_attributes) > 0
    mat = me.materials[0] if me.materials else None
    tex_nodes = []
    if mat and mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image is not None:
                tex_nodes.append(n.image.name)

    if not noview:
        views = [
            ("front", 0.0, 4.0),
            ("q34", -36.0, 8.0),
            ("side", -90.0, 4.0),
            ("back", 180.0, 5.0),
        ]
        core.shoot_views(
            head_origin,
            slug,
            views,
            PREV_DIR,
            target_offset=st["target_offset"],
            dist=st["dist"],
            lens=68.0,
            res=600,
            samples=22,
        )
        cav_target = (0.0, 0.01, -0.02 if gender == "male" else -0.04)
        cav_loc = (0.36, -0.44, -0.46) if st["gender"] == "male" else (0.50, -0.58, -0.58)
        core.shoot_cavity(
            h_obj,
            os.path.join(PREV_DIR, f"{slug}_cavity.png"),
            target=cav_target,
            cam_loc=cav_loc,
            res=600,
            samples=20,
        )

    return {
        "rt_mesh_name": h_obj.name,
        "rt_has_uv": has_uv,
        "rt_has_col": has_col,
        "rt_tex_count": len(tex_nodes),
        "rt_mat_name": mat.name if mat else None,
        "rt_head_origin": [round(c, 4) for c in head_origin],
    }


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    noview = "--noview" in argv
    only = [a for a in argv if not a.startswith("--")]
    selected = [s for s in styles.STYLES if (not only or s["slug"] in only)]

    meta_path = os.path.join(PREV_DIR, "anime_hairs_meta.json")
    existing: Dict[str, Dict] = {}
    if os.path.exists(meta_path):
        try:
            for item in json.loads(open(meta_path, "r", encoding="utf-8").read()):
                existing[item["slug"]] = item
        except Exception:
            pass

    for st in selected:
        t0 = time.time()
        slug = st["slug"]
        base = core.Base(st["gender"])
        bm, _ = st["build"](base)
        obj, stats = RE.finalize_ribbon_mesh(f"char_hair_{slug}", bm, base, mat_name="mat_hair")
        exp = _export_hair_in_socket_space(obj, base, slug)
        rt = _roundtrip_verify_and_render(st, exp["glb_path"], noview=noview)

        rec = {
            "code": st["code"],
            "slug": slug,
            "label": st["label"],
            "gender": st["gender"],
            **stats,
            **exp,
            **rt,
            "build_sec": round(time.time() - t0, 1),
        }
        existing[slug] = rec
        # Boosted gentle warm-daylight showcase metadata
        print(
            f"STAT {st['code']} {slug} tris={rec['tris']} nm={rec['nonmanifold']} open={rec['open_edges']} "
            f"min_sd={rec['min_clearance_mm']}mm clip={rec['clipped_verts']} glb={rec['glb_kb']}KB "
            f"mats={len(rec.get('materials', []))} uv={rec['rt_has_uv']} col={rec['rt_has_col']} tex={rec['rt_tex_count']} sec={rec['build_sec']}"
        )

    ordered = [existing[s["slug"]] for s in styles.STYLES if s["slug"] in existing]
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(ordered, f, indent=2, ensure_ascii=False)
    print(f"DONE saved metadata -> {meta_path}")


if __name__ == "__main__":
    main()
