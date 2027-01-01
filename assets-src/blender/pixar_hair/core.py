"""Shared core module for USSH Sculpted Anime Hair Pipeline (v3).

Coordinate Frame (Head Frame):
  - Loaded in default POSE mode (pose_relaxed) so hair_socket is upright & symmetric:
      Male:   O = (0.0, -0.020, 1.57325), scale = (1.0, 1.0, 1.0)
      Female: O = (0.0, -0.025, 1.522),   scale = (0.9811, 1.0345, 1.0451)
  - Origin O = hair_socket.matrix_world.translation
  - +Z up, -Y front (face), +X character's left.
  - Export transform to hair_socket local space:  X = S.inverted() @ Matrix.Translation(O)
"""

from __future__ import annotations

import math
import os
from typing import Dict, List, Optional, Tuple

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
    EL = np.arange(-78.0, 91.0, 3.0)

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
        for nm in ("body", "collar", "eyes"):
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

        # Separate body-only raycast BVH so cranium map excludes eye offsets if needed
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
        R = 0.5 * (R + R[:, ::-1])
        self.Rraw = R.copy()

        # 7x7 median strips ear spikes to recover clean underlying cranium
        P_ = np.pad(R, 3, mode="edge")
        med = np.array(
            [[np.median(P_[i : i + 7, j : j + 7]) for j in range(R.shape[1])] for i in range(R.shape[0])],
            dtype=np.float64,
        )
        Rs = np.where(np.abs(R - med) > 0.0052, med, R)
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

        # Ear / side bulge protrusion map (dilated & smoothed for clean hugging clearance)
        ex = np.maximum(R - Rs, 0.0)
        ex[:, np.abs(AZ) < 55.0] = 0.0
        ex[EL < -48.0, :] = 0.0
        ex[EL > 34.0, :] = 0.0
        dil = ex.copy()
        for _ in range(5):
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
        y = clamp((el + 78.0) / 3.0, 0.0, len(EL) - 1.001)
        j, i = int(x), int(y)
        u, v = x - j, y - i
        return float(
            (M[i, j] * (1.0 - u) + M[i, j + 1] * u) * (1.0 - v)
            + (M[i + 1, j] * (1.0 - u) + M[i + 1, j + 1] * u) * v
        )

    def radius(self, az: float, el: float, ear: float = 0.0) -> float:
        az_w = ((az + 180.0) % 360.0) - 180.0
        return self._bil(self.Rs, az_w, el) + ear * self._bil(self.Rear, az_w, el)

    def raw_radius(self, az: float, el: float) -> float:
        az_w = ((az + 180.0) % 360.0) - 180.0
        return self._bil(self.Rraw, az_w, el)

    def ear_offset(self, az: float, el: float) -> float:
        az_w = ((az + 180.0) % 360.0) - 180.0
        return self._bil(self.Rear, az_w, el)

    def signed_dist(self, p: Vector, max_dist: float = 0.14) -> Tuple[float, Optional[Vector], Optional[Vector]]:
        """Signed distance to body/collar/eyes BVH (>0 outside, <0 inside)."""
        loc, nor, _, _ = self.bvh.find_nearest(p, max_dist)
        if loc is None:
            return max_dist, None, None
        s = (p - loc).dot(nor)
        return float(s), loc, nor

    def push_out(self, p: Vector, margin: float = 0.0028, max_dist: float = 0.14) -> Vector:
        sd, loc, nor = self.signed_dist(p, max_dist)
        if loc is not None and nor is not None and sd < margin:
            return p + nor * (margin - sd)
        return p.copy()


# ---------------------------------------------------------------------------
# Calibrated Cycles AgX Studio Renderer (Velvety F4 Readability)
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
    samples: int = 28,
    bg: Tuple[float, float, float] = (0.58, 0.62, 0.68),
    bg_strength: float = 0.62,
    exposure: float = 0.08,
    use_denoising: bool = False,
) -> bpy.types.Scene:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = use_denoising
    if use_denoising:
        try:
            sc.cycles.denoiser = "OPENIMAGEDENOISE"
            sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        except Exception:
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
    sc.render.image_settings.color_mode = "RGB"

    if sc.world is None:
        sc.world = bpy.data.worlds.new("StudioWorld")
    sc.world.use_nodes = True
    nt = sc.world.node_tree
    nt.nodes.clear()
    bg_n = nt.nodes.new("ShaderNodeBackground")
    bg_n.inputs["Color"].default_value = (bg[0], bg[1], bg[2], 1.0)
    bg_n.inputs["Strength"].default_value = bg_strength
    out_n = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg_n.outputs["Background"], out_n.inputs["Surface"])

    # Remove previous studio lights/cameras
    for o in list(sc.objects):
        if o.type in ("LIGHT", "CAMERA") and o.name.startswith("qa_"):
            bpy.data.objects.remove(o, do_unlink=True)

    return sc


def _ensure_cam(scene: bpy.types.Scene, lens: float = 68.0) -> bpy.types.Object:
    cam = bpy.data.objects.get("qa_cam")
    if cam is None:
        cd = bpy.data.cameras.new("qa_cam")
        cam = bpy.data.objects.new("qa_cam", cd)
        scene.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.clip_start = 0.05
    cam.data.clip_end = 50.0
    scene.camera = cam
    return cam


def _add_dark_dummy(base: Base) -> bpy.types.Object:
    old = bpy.data.objects.get("_qa_dummy")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
    rx = base.radius(90.0, 0.0, ear=0.0) * 0.96
    ry = base.radius(180.0, 0.0, ear=0.0) * 0.96
    rz = base.radius(0.0, 90.0, ear=0.0) * 0.96
    for v in bm.verts:
        v.co = Vector((v.co.x * rx, v.co.y * ry, v.co.z * rz)) + base.O
    me = bpy.data.meshes.new("_qa_dummy")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    mat = bpy.data.materials.get("_qa_dummy_mat") or bpy.data.materials.new("_qa_dummy_mat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.015, 0.015, 0.018, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.95
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.0
    me.materials.append(mat)
    obj = bpy.data.objects.new("_qa_dummy", me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def render_hair_views(
    base: Base,
    hair_obj: bpy.types.Object,
    out_dir: str,
    slug: str,
    views: Tuple[str, ...] = ("front", "q34", "side", "back", "cavity"),
    res: int = 640,
    samples: int = 32,
    use_denoising: bool = False,
    tgt_z_off: float = -0.025,
    dist_mul: float = 1.0,
) -> Dict[str, str]:
    """Render hair fitted on the POSE-mode character + underside cavity view."""
    os.makedirs(out_dir, exist_ok=True)
    sc = setup_studio(res=res, samples=samples, use_denoising=use_denoising)
    cam = _ensure_cam(sc, lens=68.0)

    O = base.O
    tgt = Vector((O.x, O.y, O.z + tgt_z_off))
    base_dist = 0.90 * dist_mul

    # Soft 3-point + subtle back-fill lights at 2.3–2.6 m (prevents blown highlights & void blacks)
    _add_area(sc, "qa_key", (tgt.x + 1.15, tgt.y - 1.95, tgt.z + 1.05), tgt, 135.0, (1.00, 0.96, 0.92), 1.35)
    _add_area(sc, "qa_fill", (tgt.x - 1.55, tgt.y - 1.45, tgt.z + 0.55), tgt, 72.0, (0.86, 0.92, 1.00), 1.60)
    _add_area(sc, "qa_rim_l", (tgt.x - 1.35, tgt.y + 1.75, tgt.z + 0.85), tgt, 92.0, (0.94, 0.97, 1.00), 1.35)
    _add_area(sc, "qa_rim_r", (tgt.x + 1.35, tgt.y + 1.75, tgt.z + 0.85), tgt, 88.0, (1.00, 0.95, 0.90), 1.35)
    _add_area(sc, "qa_back_fill", (tgt.x, tgt.y + 2.25, tgt.z + 0.35), tgt, 60.0, (0.92, 0.95, 1.00), 1.75)

    view_defs = {
        "front": (Vector((0.0, -base_dist, 0.03)), tgt, 68.0),
        "q34": (Vector((base_dist * 0.62, -base_dist * 0.78, 0.05)), tgt, 68.0),
        "side": (Vector((base_dist * 1.04, 0.0, 0.02)), tgt, 68.0),
        "back": (Vector((0.0, base_dist * 1.04, 0.04)), tgt, 68.0),
    }

    paths: Dict[str, str] = {}
    for vn in views:
        if vn == "cavity":
            continue
        off, t, lens = view_defs[vn]
        cam.data.lens = lens
        cam.location = t + off
        cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(out_dir, f"{slug}_{vn}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths[vn] = p

    if "cavity" in views:
        # Hide body/eyes/collar/shoes and show underside hollow cavity against dark dummy
        hidden = []
        for o in sc.objects:
            if o.type == "MESH" and o is not hair_obj and not o.hide_render:
                o.hide_render = True
                hidden.append(o)
        dummy = _add_dark_dummy(base)
        cav_tgt = Vector((O.x, O.y, O.z + tgt_z_off * 0.5))
        _add_area(sc, "qa_bot", (cav_tgt.x, cav_tgt.y - 0.85, cav_tgt.z - 1.35), cav_tgt, 65.0, (0.95, 0.97, 1.00), 1.25)
        cam.data.lens = 58.0
        cd = 0.68 * dist_mul
        cam.location = cav_tgt + Vector((cd * 0.50, -cd * 0.62, -cd * 0.70))
        cam.rotation_euler = (cav_tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(out_dir, f"{slug}_cavity.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths["cavity"] = p
        bpy.data.objects.remove(dummy, do_unlink=True)
        for o in hidden:
            o.hide_render = False

    return paths
