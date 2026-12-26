"""
Cycles CPU daylight studio renderer & world-to-camera anchor projector
for USSH student character preview sheets (v9).
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def setup_studio(col_studio: bpy.types.Collection, samples: int = 36) -> bpy.types.Object:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast" if hasattr(scene.view_settings, "look") else "None"
    scene.view_settings.exposure = 0.15

    # Clean cool-daylight sky gradient world
    world = bpy.data.worlds.get("USSH_StudioWorld") or bpy.data.worlds.new("USSH_StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.72, 0.77, 0.85, 1.0)
    bg.inputs["Strength"].default_value = 0.85
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Soft circular ground disc at Z = -0.001 (no curved back wall)
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, cap_tris=False, segments=64, radius=4.8)
    me = bpy.data.meshes.new("studio_floor")
    bm.to_mesh(me)
    bm.free()
    floor = bpy.data.objects.new("studio_floor", me)
    floor.location = (0.0, 0.0, -0.001)
    col_studio.objects.link(floor)
    mf = bpy.data.materials.new("mat_studio_floor")
    mf.use_nodes = True
    bsdf = mf.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.82, 0.85, 0.89, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.82
        bsdf.inputs["Specular IOR Level"].default_value = 0.15
    floor.data.materials.append(mf)

    # 4-point balanced daylight setup (soft key, cool sky fill, warm rim, back lift)
    def add_area(name: str, loc: Tuple[float, float, float], target: Tuple[float, float, float], energy: float, color: Tuple[float, float, float], size: float):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        direction = Vector(target) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        col_studio.objects.link(lo)

    add_area("key_light", (2.4, -3.2, 2.8), (0.0, 0.0, 1.0), 190.0, (1.0, 0.96, 0.91), 2.2)
    add_area("fill_light", (-2.8, -2.5, 2.0), (0.0, 0.0, 1.0), 115.0, (0.80, 0.89, 1.0), 2.8)
    add_area("rim_light", (1.6, 2.6, 2.4), (0.0, 0.0, 1.15), 110.0, (1.0, 0.95, 0.88), 1.8)
    add_area("back_fill", (-1.4, 2.8, 1.6), (0.0, 0.0, 0.95), 75.0, (0.84, 0.90, 1.0), 2.4)

    # Camera
    cd = bpy.data.cameras.new("studio_cam")
    cd.lens = 58.0
    cd.clip_start = 0.05
    cd.clip_end = 50.0
    cam = bpy.data.objects.new("studio_cam", cd)
    col_studio.objects.link(cam)
    scene.camera = cam
    return cam


def _aim_camera(cam: bpy.types.Object, loc: Tuple[float, float, float], target: Tuple[float, float, float], lens: float = 58.0) -> None:
    cam.location = loc
    cam.data.lens = lens
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()


def _project_landmarks(cam: bpy.types.Object, landmarks: Dict[str, Tuple[float, float, float]], w: int, h: int) -> Dict[str, List[float]]:
    scene = bpy.context.scene
    out: Dict[str, List[float]] = {}
    for k, pt in landmarks.items():
        co = world_to_camera_view(scene, cam, Vector(pt))
        out[k] = [round(co.x * w, 1), round((1.0 - co.y) * h, 1)]
    return out


def render_view(
    cam: bpy.types.Object,
    out_path: Path,
    loc: Tuple[float, float, float],
    target: Tuple[float, float, float],
    w: int,
    h: int,
    samples: int,
    lens: float = 58.0,
    landmarks: Dict[str, Tuple[float, float, float]] | None = None,
) -> Dict[str, List[float]]:
    scene = bpy.context.scene
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(out_path)
    _aim_camera(cam, loc, target, lens)
    bpy.ops.render.render(write_still=True)
    print(f"[studio] Rendered {out_path.name} ({w}x{h}, {samples} spp)")
    return _project_landmarks(cam, landmarks or {}, w, h)


def render_character_views(
    cam: bpy.types.Object,
    prefix: str,  # "male" | "female"
    height_m: float,
    landmarks: Dict[str, Tuple[float, float, float]],
    out_dir: Path,
    check_only: bool = False,
) -> Dict[str, Dict[str, List[float]]]:
    mid_z = height_m * 0.50
    head_z = landmarks["head_center"][2] - 0.015
    upper_z = landmarks["shirt"][2] + 0.075
    lower_z = height_m * 0.255
    dist = height_m * 2.28

    views = [
        ("front", (0.0, -dist, mid_z), (0.0, 0.0, mid_z), 840, 1120, 32, 58.0),
        ("back", (0.0, dist, mid_z), (0.0, 0.0, mid_z), 840, 1120, 32, 58.0),
        ("closeup_head", (0.50, -0.84, head_z + 0.01), (0.0, -0.02, head_z - 0.03), 900, 900, 44, 72.0),
    ]
    if not check_only:
        views.extend([
            ("three_quarter", (dist * 0.56, -dist * 0.82, mid_z), (0.0, 0.0, mid_z), 840, 1120, 36, 58.0),
            ("side", (dist, -0.05, mid_z), (0.0, 0.0, mid_z), 840, 1120, 32, 58.0),
            ("closeup_upper", (0.28, -1.32, upper_z + 0.04), (0.0, 0.0, upper_z), 900, 900, 38, 66.0),
            ("closeup_lower", (0.42, -1.78, lower_z + 0.02), (0.0, 0.0, lower_z), 900, 900, 38, 62.0),
        ])

    anchors: Dict[str, Dict[str, List[float]]] = {}
    for vname, loc, tgt, w, h, spp, lens in views:
        anchors[f"{prefix}_{vname}"] = render_view(
            cam, out_dir / f"{prefix}_{vname}.png", loc, tgt, w, h, spp, lens, landmarks
        )
    return anchors


def render_duo_overview(
    cam: bpy.types.Object,
    out_path: Path,
    landmarks_m: Dict[str, Tuple[float, float, float]],
    landmarks_f: Dict[str, Tuple[float, float, float]],
    offset_m_x: float = -0.52,
    offset_f_x: float = 0.52,
) -> Dict[str, Dict[str, List[float]]]:
    loc = (0.0, -4.15, 0.92)
    tgt = (0.0, 0.0, 0.88)
    w, h = 1360, 1080
    lm_m_off = {k: (v[0] + offset_m_x, v[1], v[2]) for k, v in landmarks_m.items()}
    lm_f_off = {k: (v[0] + offset_f_x, v[1], v[2]) for k, v in landmarks_f.items()}
    scene = bpy.context.scene
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.cycles.samples = 44
    scene.render.filepath = str(out_path)
    _aim_camera(cam, loc, tgt, 56.0)
    bpy.ops.render.render(write_still=True)
    print(f"[studio] Rendered {out_path.name} ({w}x{h}, 44 spp)")
    return {
        "male": _project_landmarks(cam, lm_m_off, w, h),
        "female": _project_landmarks(cam, lm_f_off, w, h),
    }

