"""Shared core module for USSH Anime Ribbon Hair Pipeline (v2).

Coordinate Frame (Head Frame):
  - Loaded in default POSE mode (pose_relaxed) so hair_socket is upright & symmetric:
      Male:   O = (0.0, -0.020, 1.576), scale = (1.0, 1.0, 1.0)
      Female: O = (0.0, -0.025, 1.522), scale = (0.9811, 1.0345, 1.0185)
  - Origin O = hair_socket.matrix_world.translation
  - +Z up, -Y front (face), +X character's left.
  - Export transform to hair_socket local space:  X = S.inverted() @ Matrix.Translation(O)
"""

from __future__ import annotations

import math
import os
from typing import Dict, List, Optional, Tuple

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
SCENES = os.path.normpath(os.path.join(HERE, "..", "scenes"))


def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return max(a, min(b, x))


def sm(a: float, b: float, x: float) -> float:
    if abs(b - a) < 1e-9:
        return 1.0 if x >= b else 0.0
    t = clamp((x - a) / (b - a))
    return t * t * (3.0 - 2.0 * t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def interp(x: float, pts: List[Tuple[float, float]]) -> float:
    return float(np.interp(x, [p[0] for p in pts], [p[1] for p in pts]))


def dirv(az_deg: float, el_deg: float) -> Vector:
    """Unit direction vector: az=0 -> -Y (front), az=+90 -> +X (char left), az=180 -> +Y (back)."""
    a, e = math.radians(az_deg), math.radians(el_deg)
    return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))


def vec_to_azel(p: Vector) -> Tuple[float, float]:
    d = p.normalized() if p.length > 1e-8 else Vector((0.0, 0.0, 1.0))
    az = math.degrees(math.atan2(d.x, -d.y))
    el = math.degrees(math.asin(clamp(d.z, -1.0, 1.0)))
    return az, el


class Base:
    """Approved hairless student base in POSE mode with BVH + smoothed skull/ear radius maps."""

    AZ = np.arange(-180.0, 181.0, 3.0)
    EL = np.arange(-75.0, 91.0, 3.0)

    def __init__(self, gender: str):
        self.gender = gender
        blend_path = os.path.join(SCENES, f"char_student_{gender}_hairless.blend")
        bpy.ops.wm.open_mainfile(filepath=blend_path)
        arm = bpy.data.objects.get("arm_student")
        if arm and arm.data:
            arm.data.pose_position = "POSE"
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()

        self.S: Matrix = bpy.data.objects["hair_socket"].evaluated_get(dg).matrix_world.copy()
        self.O: Vector = self.S.translation.copy()
        self.X: Matrix = self.S.inverted() @ Matrix.Translation(self.O)

        pre = "char_m_" if gender == "male" else "char_f_"
        V: List[Vector] = []
        F: List[List[int]] = []
        for nm in ("body", "collar"):
            o = bpy.data.objects.get(pre + nm)
            if not o:
                continue
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            b = len(V)
            V.extend([ev.matrix_world @ v.co - self.O for v in me.vertices])
            F.extend([[b + i for i in p.vertices] for p in me.polygons])
            ev.to_mesh_clear()

        self.V = V
        self.F = F
        self.bvh = BVHTree.FromPolygons(V, F)

        # Separate body-only eye bounds for QA reporting
        eye_o = bpy.data.objects.get(pre + "eyes")
        if eye_o:
            ev = eye_o.evaluated_get(dg)
            me = ev.to_mesh()
            ev_pts = [ev.matrix_world @ v.co - self.O for v in me.vertices]
            self.eye_z_min = min(v.z for v in ev_pts)
            self.eye_z_max = max(v.z for v in ev_pts)
            ev.to_mesh_clear()
        else:
            self.eye_z_min, self.eye_z_max = -0.072, 0.012

        self._build_radius_maps()

    def _build_radius_maps(self) -> None:
        AZ, EL = self.AZ, self.EL
        R = np.full((len(EL), len(AZ)), np.nan, dtype=np.float64)
        for i, el in enumerate(EL):
            for j, az in enumerate(AZ):
                h = self.bvh.ray_cast(Vector((0.0, 0.0, 0.0)), dirv(float(az), float(el)))
                if h[0] is not None:
                    R[i, j] = h[3]
        R = np.where(np.isnan(R), np.nanmedian(R), R)
        # Enforce strict left-right symmetry
        R = 0.5 * (R + R[:, ::-1])
        self.Rraw = R.copy()

        # 7x7 median filter strips ear spikes to recover clean underlying cranium
        P_ = np.pad(R, 3, mode="edge")
        med = np.array(
            [[np.median(P_[i : i + 7, j : j + 7]) for j in range(R.shape[1])] for i in range(R.shape[0])],
            dtype=np.float64,
        )
        Rs = np.where(np.abs(R - med) > 0.0055, med, R)
        for _ in range(3):
            P_ = np.pad(Rs, 1, mode="edge")
            Rs = (
                P_[1:-1, 1:-1] * 4.0
                + P_[:-2, 1:-1]
                + P_[2:, 1:-1]
                + P_[1:-1, :-2]
                + P_[1:-1, 2:]
            ) / 8.0
        self.Rs = Rs

        # Ear / side bulge protrusion map (smoothly dilated for clean clearance without bumps)
        ex = np.maximum(R - Rs, 0.0)
        ex[:, np.abs(AZ) < 58.0] = 0.0
        ex[EL < -46.0, :] = 0.0
        ex[EL > 32.0, :] = 0.0
        dil = ex.copy()
        for _ in range(4):
            P_ = np.pad(dil, 1, mode="edge")
            dil = np.maximum.reduce(
                [P_[1:-1, 1:-1], P_[:-2, 1:-1], P_[2:, 1:-1], P_[1:-1, :-2], P_[1:-1, 2:]]
            )
        for _ in range(5):
            P_ = np.pad(dil, 1, mode="edge")
            dil = (
                P_[1:-1, 1:-1] * 4.0
                + P_[:-2, 1:-1]
                + P_[2:, 1:-1]
                + P_[1:-1, :-2]
                + P_[1:-1, 2:]
            ) / 8.0
        self.Rear = dil

    def _bil(self, M: np.ndarray, az: float, el: float) -> float:
        AZ, EL = self.AZ, self.EL
        x = clamp((az + 180.0) / 3.0, 0.0, len(AZ) - 1.001)
        y = clamp((el + 75.0) / 3.0, 0.0, len(EL) - 1.001)
        j, i = int(x), int(y)
        u, v = x - j, y - i
        return float(
            (M[i, j] * (1.0 - u) + M[i, j + 1] * u) * (1.0 - v)
            + (M[i + 1, j] * (1.0 - u) + M[i + 1, j + 1] * u) * v
        )

    def radius(self, az: float, el: float, ear: float = 0.0) -> float:
        az_w = ((az + 180.0) % 360.0) - 180.0
        return self._bil(self.Rs, az_w, el) + ear * self._bil(self.Rear, az_w, el)

    def ear_offset(self, az: float, el: float) -> float:
        az_w = ((az + 180.0) % 360.0) - 180.0
        return self._bil(self.Rear, az_w, el)

    def signed_dist(self, p: Vector, max_dist: float = 0.12) -> Tuple[float, Optional[Vector], Optional[Vector]]:
        """Signed distance to body/collar BVH (>0 outside, <0 inside)."""
        loc, nor, _, dist = self.bvh.find_nearest(p, max_dist)
        if loc is None:
            return max_dist, None, None
        s = (p - loc).dot(nor)
        return float(s), loc, nor

    def push_out(self, p: Vector, margin: float = 0.0025, max_dist: float = 0.12) -> Vector:
        """Keep a point outside body/collar by at least `margin` metres."""
        sd, loc, nor = self.signed_dist(p, max_dist)
        if loc is not None and nor is not None and sd < margin:
            return loc + nor * margin
        return p.copy()


# ---------------------------------------------------------------------------
# Calibrated Cycles Studio Renderer (matches preview_studio.py)
# ---------------------------------------------------------------------------

def _add_area(
    scene: bpy.types.Scene,
    name: str,
    loc: Tuple[float, float, float] | Vector,
    tgt: Tuple[float, float, float] | Vector,
    energy: float,
    color: Tuple[float, float, float],
    size: float,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name=name, type="AREA")
    ld.energy = energy
    ld.color = color
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(lo)
    return lo


def setup_studio(
    res: int = 600,
    samples: int = 24,
    bg: Tuple[float, float, float] = (0.52, 0.56, 0.62),
    bg_strength: float = 0.55,
    exposure: float = 0.05,
) -> bpy.types.Scene:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        sc.view_settings.look = "None"
    sc.view_settings.exposure = exposure

    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.get("USSH_AnimeHairWorld") or bpy.data.worlds.new("USSH_AnimeHairWorld")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg_n = nt.nodes.new("ShaderNodeBackground")
    bg_n.inputs["Color"].default_value = (*bg, 1.0)
    bg_n.inputs["Strength"].default_value = bg_strength
    out_n = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg_n.outputs["Background"], out_n.inputs["Surface"])

    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)
    return sc


def shoot_views(
    head_origin: Vector,
    slug: str,
    views: List[Tuple[str, float, float]],
    out_dir: str,
    target_offset: Tuple[float, float, float] = (0.0, 0.0, -0.04),
    dist: float = 0.72,
    lens: float = 68.0,
    res: int = 600,
    samples: int = 24,
) -> List[str]:
    """Render turnaround views orbiting around head_origin + target_offset."""
    sc = setup_studio(res=res, samples=samples)
    tw = head_origin + Vector(target_offset)

    cam_obj = bpy.data.objects.get("_qa_cam")
    if not cam_obj:
        cd = bpy.data.cameras.new("_qa_cam")
        cd.clip_start = 0.05
        cd.clip_end = 50.0
        cam_obj = bpy.data.objects.new("_qa_cam", cd)
        sc.collection.objects.link(cam_obj)
    cam_obj.data.lens = lens
    sc.camera = cam_obj

    paths: List[str] = []
    for label, az, el in views:
        for obj in list(bpy.data.objects):
            if obj.type == "LIGHT":
                bpy.data.objects.remove(obj, do_unlink=True)

        # 3-point calibrated rig positioned 2.2-2.6 m from head center (matches preview_studio.py)
        _add_area(sc, "key", tw + dirv(az + 36.0, el + 28.0) * 2.35, tw, 140.0, (1.0, 0.96, 0.91), 1.65)
        _add_area(sc, "fill", tw + dirv(az - 52.0, el + 8.0) * 2.55, tw, 65.0, (0.84, 0.91, 1.0), 2.1)
        _add_area(sc, "rim", tw + dirv(az + 148.0, el + 32.0) * 2.25, tw, 95.0, (0.95, 0.97, 1.0), 1.45)

        cam_obj.location = tw + dirv(az, el) * dist
        cam_obj.rotation_euler = (tw - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(out_dir, f"{slug}_{label}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths.append(p)
    return paths


def shoot_cavity(
    hair_obj: bpy.types.Object,
    out_path: str,
    target: Tuple[float, float, float] = (0.0, 0.01, 0.02),
    cam_loc: Tuple[float, float, float] = (0.34, -0.40, -0.44),
    res: int = 600,
    samples: int = 24,
) -> str:
    """Render standalone hollow underside cavity view of the hair object."""
    sc = setup_studio(res=res, samples=samples, bg=(0.30, 0.34, 0.39), bg_strength=0.65, exposure=0.10)
    hidden = []
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj is not hair_obj:
            hidden.append((obj, obj.hide_render))
            obj.hide_render = True

    # Shift hair temporarily to world origin for clean cavity framing if parented
    tgt_w = hair_obj.matrix_world @ Vector(target)
    loc_w = hair_obj.matrix_world @ Vector(cam_loc)
    _add_area(sc, "ckey", loc_w + Vector((0.4, -0.6, -0.3)) * 2.0, tgt_w, 120.0, (1.0, 0.97, 0.93), 1.5)
    _add_area(sc, "cfill", loc_w + Vector((-0.8, 0.3, -0.4)) * 2.0, tgt_w, 75.0, (0.85, 0.91, 1.0), 1.8)
    _add_area(sc, "crim", tgt_w + Vector((0.0, 1.6, 1.2)), tgt_w, 80.0, (0.95, 0.97, 1.0), 1.4)

    cam_obj = bpy.data.objects.get("_qa_cam")
    if not cam_obj:
        cd = bpy.data.cameras.new("_qa_cam")
        cd.clip_start = 0.05
        cd.clip_end = 50.0
        cam_obj = bpy.data.objects.new("_qa_cam", cd)
        sc.collection.objects.link(cam_obj)
    cam_obj.data.lens = 58.0
    cam_obj.location = loc_w
    cam_obj.rotation_euler = (tgt_w - loc_w).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam_obj

    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)

    for obj, prev in hidden:
        obj.hide_render = prev
    return out_path
