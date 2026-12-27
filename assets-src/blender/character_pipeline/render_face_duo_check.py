"""Renders close-up face views (front / q34 / side) on updated hairless bases
plus side-by-side duo showcase wearing M1 & F1 modular hairs in POSE mode.
"""

from __future__ import annotations

from pathlib import Path

import bpy
from mathutils import Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[3]
SCENES_DIR = REPO_ROOT / "assets-src" / "blender" / "scenes"
HAIRS_DIR = SCENES_DIR / "hairs"
OUT_DIR = REPO_ROOT / "assets-src" / "blender" / "previews" / "hairs" / "raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _setup_studio(bg=(0.68, 0.72, 0.78), res=640, samples=28):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = False
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.08
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.image_settings.file_format = "PNG"

    if sc.world is None:
        sc.world = bpy.data.worlds.new("FaceQAWorld")
    sc.world.use_nodes = True
    nt = sc.world.node_tree
    nt.nodes.clear()
    bg_n = nt.nodes.new("ShaderNodeBackground")
    bg_n.inputs["Color"].default_value = (*bg, 1.0)
    bg_n.inputs["Strength"].default_value = 0.65
    out_n = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg_n.outputs["Background"], out_n.inputs["Surface"])

    def add_area(name, loc, tgt, energy, color, size):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.color, ld.size = energy, color, size
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)

    cd = bpy.data.cameras.new("fc_cam")
    cd.lens = 82.0
    cam = bpy.data.objects.new("fc_cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam, add_area


def _render_closeups(gender: str):
    bpy.ops.wm.open_mainfile(filepath=str(SCENES_DIR / f"char_student_{gender}_hairless.blend"))
    arm = bpy.data.objects.get("arm_student")
    if arm and arm.data:
        arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()
    sock = bpy.data.objects["hair_socket"].matrix_world.translation.copy()
    tgt = Vector((0.0, sock.y - 0.035, sock.z - 0.056))

    sc, cam, add_area = _setup_studio(res=640, samples=28)
    cam.data.lens = 74.0
    add_area("fc_key", (tgt.x + 1.05, tgt.y - 1.85, tgt.z + 0.85), tgt, 128.0, (1.0, 0.96, 0.92), 1.35)
    add_area("fc_fill", (tgt.x - 1.45, tgt.y - 1.35, tgt.z + 0.45), tgt, 72.0, (0.86, 0.92, 1.0), 1.65)
    add_area("fc_rim", (tgt.x + 1.15, tgt.y + 1.65, tgt.z + 0.75), tgt, 88.0, (1.0, 0.95, 0.90), 1.30)

    d = 0.92
    views = [
        ("front", Vector((0.0, -d, 0.01))),
        ("q34", Vector((d * 0.62, -d * 0.78, 0.02))),
        ("side", Vector((d * 1.02, 0.0, 0.0))),
    ]
    for vn, off in views:
        cam.location = tgt + off
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(OUT_DIR / f"face_{gender}_{vn}.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [closeup] face_{gender}_{vn}.png")


def _append_character_with_hair(gender: str, hair_slug: str, x_offset: float):
    blend_path = str(SCENES_DIR / f"char_student_{gender}_hairless.blend")
    with bpy.data.libraries.load(blend_path, link=False) as (df, dt):
        dt.objects = list(df.objects)
    objs = [o for o in dt.objects if o is not None]
    arm = None
    sock = None
    for o in objs:
        bpy.context.scene.collection.objects.link(o)
        if o.type == "ARMATURE":
            arm = o
            arm.data.pose_position = "POSE"
        elif o.name.startswith("hair_socket"):
            sock = o
    if arm:
        arm.location.x += x_offset
    bpy.context.view_layer.update()

    hair_path = str(HAIRS_DIR / f"{hair_slug}.blend")
    with bpy.data.libraries.load(hair_path, link=False) as (df, dt):
        dt.objects = [df.objects[0]]
    ho = dt.objects[0]
    bpy.context.scene.collection.objects.link(ho)
    if sock is not None:
        ho.parent = sock
        ho.matrix_parent_inverse = Matrix.Identity(4)
        ho.location = (0.0, 0.0, 0.0)
        ho.rotation_euler = (0.0, 0.0, 0.0)
        ho.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()


def _render_duo_with_hair():
    bpy.ops.wm.read_homefile(use_empty=True)
    _append_character_with_hair("male", "hair_m01_swept_side_layer", -0.22)
    _append_character_with_hair("female", "hair_f01_side_tucked_silky", 0.22)

    tgt = Vector((0.0, -0.025, 1.485))
    sc, cam, add_area = _setup_studio(res=960, samples=28)
    sc.render.resolution_y = 660
    cam.data.lens = 68.0
    add_area("duo_key", (1.25, -2.15, 2.35), tgt, 145.0, (1.0, 0.96, 0.92), 1.6)
    add_area("duo_fill", (-1.65, -1.75, 1.95), tgt, 78.0, (0.86, 0.92, 1.0), 1.8)
    add_area("duo_rim", (0.95, 2.05, 2.25), tgt, 95.0, (1.0, 0.95, 0.90), 1.5)

    for vn, loc in [
        ("front", Vector((0.0, -1.36, 1.50))),
        ("q34", Vector((0.58, -1.24, 1.52))),
    ]:
        cam.location = loc
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(OUT_DIR / f"duo_with_hair_{vn}.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [duo] duo_with_hair_{vn}.png")


def main():
    _render_closeups("male")
    _render_closeups("female")
    _render_duo_with_hair()


if __name__ == "__main__":
    main()
