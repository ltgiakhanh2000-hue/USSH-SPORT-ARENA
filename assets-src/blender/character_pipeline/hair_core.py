"""
Modular Stylized Hair Engine — v6 Style-Driven Strand-Flow & Gravity-Drape (F4 Benchmark).

Upgrades from v5:
  - Adds vectorized NumPy `apply_strand_flow_sculpt()` tracing each hairstyle's REAL
    comb / drape guide curves -> organic subtle lock ripples (1.2-2.2 mm) on ONE
    continuous components=1 clay mass (ZERO radial pumpkin ribs!).
  - Supports fine voxel_size=0.0032 m for crisp 5-9 mm barbershop side fades,
    undercut disconnects, feathered C-curved bangs, and S-curved Mullet nape tails.
  - Preserves full compatibility for approved female styles H6-H9.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

PIPELINE_DIR = Path(__file__).resolve().parent


def load_canonical_cranium() -> Tuple[Vector, Dict]:
    data = json.loads((PIPELINE_DIR / "cranium_fit.json").read_text(encoding="utf-8"))
    r = data["male"]["radii"]
    return Vector((r[0], r[1], r[2])), data


def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(hex_str: str) -> Tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    return (
        _srgb_to_linear(int(h[0:2], 16) / 255.0),
        _srgb_to_linear(int(h[2:4], 16) / 255.0),
        _srgb_to_linear(int(h[4:6], 16) / 255.0),
        1.0,
    )


def _generate_strand_textures() -> Tuple[bpy.types.Image, bpy.types.Image]:
    """Silky 512x512 velvety-black strand albedo + subtle normal map (packed into GLB)."""
    alb = bpy.data.images.get("tex_hair_black_strand")
    nrm = bpy.data.images.get("tex_hair_strand_normal")
    if alb and nrm:
        return alb, nrm

    w, h = 512, 512
    xs = np.linspace(0.0, 1.0, w, endpoint=False, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, h, endpoint=False, dtype=np.float32)
    uu, vv = np.meshgrid(xs, ys)

    rng = np.random.default_rng(77)
    height = np.zeros((h, w), dtype=np.float32)
    for freq, amp in ((10.0, 0.42), (20.0, 0.28), (37.0, 0.14), (61.0, 0.05)):
        ph1 = float(rng.uniform(0.0, 2.0 * math.pi))
        ph2 = float(rng.uniform(0.0, 2.0 * math.pi))
        wobble = 0.004 * np.sin(2.0 * math.pi * vv + ph2)
        height += amp * np.sin(2.0 * math.pi * (uu + wobble) * freq + ph1)
    height = (height - height.min()) / max(1e-5, float(height.max() - height.min()))

    root_tip = (
        0.044
        + 0.044 * np.exp(-(((vv - 0.34) / 0.32) ** 2))
        + 0.018 * np.exp(-(((vv - 0.68) / 0.20) ** 2))
    )
    strand_mod = 0.86 + 0.24 * height
    val = np.clip(root_tip * strand_mod, 0.032, 0.132)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, 0] = val * 0.96
    rgba[:, :, 1] = val * 0.95
    rgba[:, :, 2] = val * 1.04

    alb = bpy.data.images.new("tex_hair_black_strand", width=w, height=h, alpha=False)
    alb.colorspace_settings.name = "sRGB"
    alb.pixels.foreach_set(rgba.reshape(-1))
    alb.pack()

    du = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    dv = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    strength = 1.25
    nx = -du * strength
    ny = -dv * (strength * 0.14)
    nz = np.ones_like(nx)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    n_rgba = np.ones((h, w, 4), dtype=np.float32)
    n_rgba[:, :, 0] = 0.5 + 0.5 * (nx / nlen)
    n_rgba[:, :, 1] = 0.5 + 0.5 * (ny / nlen)
    n_rgba[:, :, 2] = 0.5 + 0.5 * (nz / nlen)

    nrm = bpy.data.images.new("tex_hair_strand_normal", width=w, height=h, alpha=False)
    nrm.colorspace_settings.name = "Non-Color"
    nrm.pixels.foreach_set(n_rgba.reshape(-1))
    nrm.pack()
    return alb, nrm


def create_black_hair_materials() -> Tuple[bpy.types.Material, bpy.types.Material]:
    """Velvety-satin black PBR matched precisely to F4 (R=0.54, Spec=0.25, Coat=0.0, nrm=0.24)."""
    mat_hair = bpy.data.materials.get("mat_hair") or bpy.data.materials.new("mat_hair")
    if hasattr(mat_hair, "use_backface_culling"):
        mat_hair.use_backface_culling = False
    nt = mat_hair.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (440, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (120, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    alb_img, nrm_img = _generate_strand_textures()
    t_alb = nt.nodes.new("ShaderNodeTexImage")
    t_alb.image = alb_img
    t_alb.location = (-320, 160)
    nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])

    t_nrm = nt.nodes.new("ShaderNodeTexImage")
    t_nrm.image = nrm_img
    t_nrm.location = (-440, -160)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.24
    nm.location = (-160, -160)
    nt.links.new(t_nrm.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Roughness"].default_value = 0.54
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    mat_band = bpy.data.materials.get("mat_accent") or bpy.data.materials.new("mat_accent")
    ntb = mat_band.node_tree
    ntb.nodes.clear()
    ob = ntb.nodes.new("ShaderNodeOutputMaterial")
    bb = ntb.nodes.new("ShaderNodeBsdfPrincipled")
    ntb.links.new(bb.outputs["BSDF"], ob.inputs["Surface"])
    bb.inputs["Base Color"].default_value = hex_rgba("#242B3B")
    bb.inputs["Roughness"].default_value = 0.58
    bb.inputs["Metallic"].default_value = 0.0
    return mat_hair, mat_band


def sp(radii: Vector, theta_deg: float, phi_deg: float, lift: float = 0.015) -> Vector:
    """Point on canonical cranium ellipsoid offset outward by lift (m). phi=0 Front (-Y)."""
    th = math.radians(theta_deg)
    ph = math.radians(phi_deg)
    d = Vector((math.sin(th) * math.sin(ph), -math.sin(th) * math.cos(ph), math.cos(th)))
    p = Vector((d.x * radii.x, d.y * radii.y, d.z * radii.z))
    n = Vector((d.x / radii.x, d.y / radii.y, d.z / radii.z)).normalized()
    return p + n * lift


def _wrap_phi_diff(phi0: float, phi1: float) -> float:
    return (phi1 - phi0 + 180.0) % 360.0 - 180.0


def sp_arc(
    radii: Vector,
    th0: float, ph0: float,
    th1: float, ph1: float,
    lift_start: float = 0.014,
    lift_mid: float = 0.022,
    lift_end: float = 0.014,
    n_pts: int = 8,
    sway_phi: float = 0.0,
    tip_vec: Optional[Vector] = None,
) -> List[Vector]:
    dphi = _wrap_phi_diff(ph0, ph1)
    pts: List[Vector] = []
    for i in range(n_pts):
        t = i / float(max(1, n_pts - 1))
        th = th0 + (th1 - th0) * t
        ph = ph0 + dphi * t + sway_phi * math.sin(t * math.pi)
        lift = ((1.0 - t) ** 2) * lift_start + 2.0 * (1.0 - t) * t * lift_mid + (t ** 2) * lift_end
        p = sp(radii, th, ph, lift)
        if tip_vec is not None:
            p = p + tip_vec * (t ** 1.9)
        pts.append(p)
    return pts


def _catmull_rom(pts: List[Vector], samples: int) -> List[Vector]:
    if len(pts) < 2:
        return pts
    if len(pts) == 2:
        return [pts[0].lerp(pts[1], i / float(max(1, samples - 1))) for i in range(samples)]
    ext = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    out: List[Vector] = []
    segs = len(pts) - 1
    for i in range(samples):
        u = (i / float(max(1, samples - 1))) * segs
        k = min(segs - 1, int(u))
        t = u - k
        p0, p1, p2, p3 = ext[k], ext[k + 1], ext[k + 2], ext[k + 3]
        t2, t3 = t * t, t * t * t
        out.append(0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * t
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
        ))
    return out


def _radial_out(p: Vector, r: Vector) -> Vector:
    n = Vector((p.x / (r.x * r.x), p.y / (r.y * r.y), p.z / (r.z * r.z)))
    return n.normalized() if n.length > 1e-6 else Vector((0.0, 0.0, 1.0))


# ---------------------------------------------------------------------------
# Watertight Clay Assembly Primitives
# ---------------------------------------------------------------------------

def add_clay_dome(
    bm: bmesh.types.BMesh,
    r: Vector,
    rim_theta_fn: Callable[[float], float],
    loft_fn: Callable[[float, float], float],
    inner_depth: float = -0.016,
    n_phi: int = 72,
    n_th: int = 20,
) -> None:
    """Watertight plush cranial dome extending inside skull for clean voxel + boolean fade walls."""
    v_top_out = bm.verts.new(sp(r, 0.0, 0.0, loft_fn(0.0, 0.0)))
    v_top_in = bm.verts.new(sp(r, 0.0, 0.0, inner_depth))
    outer_rings: List[List[bmesh.types.BMVert]] = []
    inner_rings: List[List[bmesh.types.BMVert]] = []
    for ri in range(1, n_th + 1):
        u = ri / float(n_th)
        ring_o: List[bmesh.types.BMVert] = []
        ring_i: List[bmesh.types.BMVert] = []
        for si in range(n_phi):
            phi = (si / float(n_phi)) * 360.0 - 180.0
            th = u * rim_theta_fn(phi)
            loft = loft_fn(th, phi)
            if ri == n_th:
                loft = loft * 0.55
            ring_o.append(bm.verts.new(sp(r, th, phi, loft)))
            ring_i.append(bm.verts.new(sp(r, th, phi, inner_depth)))
        outer_rings.append(ring_o)
        inner_rings.append(ring_i)

    for si in range(n_phi):
        sn = (si + 1) % n_phi
        bm.faces.new((v_top_out, outer_rings[0][si], outer_rings[0][sn]))
        bm.faces.new((v_top_in, inner_rings[0][sn], inner_rings[0][si]))
    for ri in range(n_th - 1):
        for si in range(n_phi):
            sn = (si + 1) % n_phi
            bm.faces.new((outer_rings[ri][si], outer_rings[ri + 1][si], outer_rings[ri + 1][sn], outer_rings[ri][sn]))
            bm.faces.new((inner_rings[ri][si], inner_rings[ri][sn], inner_rings[ri + 1][sn], inner_rings[ri + 1][si]))
    ro, ri_last = outer_rings[-1], inner_rings[-1]
    for si in range(n_phi):
        sn = (si + 1) % n_phi
        bm.faces.new((ro[si], ri_last[si], ri_last[sn], ro[sn]))


def add_clay_lobe(
    bm: bmesh.types.BMesh,
    pts: List[Vector],
    cranium_r: Vector,
    width: float = 0.048,
    thickness: float = 0.022,
    samples: int = 16,
    tip_roundness: float = 0.55,
    root_scale: float = 0.90,
    width_fn: Optional[Callable[[float], float]] = None,
    thick_fn: Optional[Callable[[float], float]] = None,
    out_hint: Optional[Vector] = None,
) -> None:
    """Watertight rounded clay ribbon with smooth hemispherical root & tip caps (zero needle points!)."""
    spine = _catmull_rom(pts, samples)
    n_p = 14
    prof = [(math.sin(k * 2.0 * math.pi / n_p), math.cos(k * 2.0 * math.pi / n_p)) for k in range(n_p)]
    rings: List[List[bmesh.types.BMVert]] = []
    prev_up: Optional[Vector] = None
    for i, p in enumerate(spine):
        t = i / float(max(1, samples - 1))
        tan = (spine[min(i + 1, len(spine) - 1)] - spine[max(i - 1, 0)]).normalized()
        up_ref = out_hint.normalized() if out_hint is not None else _radial_out(p, cranium_r)
        if prev_up is not None:
            up_ref = (up_ref * 0.55 + prev_up * 0.45).normalized()
        side = tan.cross(up_ref)
        if side.length < 1e-5:
            side = tan.cross(Vector((0.0, 0.0, 1.0)))
        if side.length < 1e-5:
            side = Vector((1.0, 0.0, 0.0))
        side.normalize()
        up = side.cross(tan).normalized()
        if up.dot(up_ref) < 0.0:
            up = -up
            side = -side
        prev_up = up

        if width_fn is not None:
            w_env = max(0.08, width_fn(t))
        elif t < 0.22:
            w_env = root_scale + (1.0 - root_scale) * math.sin((t / 0.22) * math.pi * 0.5)
        else:
            u = (t - 0.22) / 0.78
            p_exp = 0.52 + (1.0 - tip_roundness) * 0.72
            w_env = max(0.18 * tip_roundness + 0.10, math.pow(max(0.0, math.cos(u * math.pi * 0.48)), p_exp))

        if thick_fn is not None:
            th_env = max(0.12, thick_fn(t))
        else:
            th_env = 0.72 + 0.28 * math.sin(min(1.0, t * 1.15) * math.pi * 0.78)
            if t > 0.74:
                u = (t - 0.74) / 0.26
                th_env *= max(0.32, math.cos(u * math.pi * 0.44))

        w_cur = max(0.004, width * 0.5 * w_env)
        th_cur = max(0.0045, thickness * 0.5 * th_env)
        rings.append([
            bm.verts.new(p + side * (sx * w_cur) + up * (sy * (1.0 if sy >= 0.0 else 0.78) * th_cur))
            for sx, sy in prof
        ])

    t0 = (spine[1] - spine[0]).normalized()
    v_root = bm.verts.new(spine[0] - t0 * min(0.010, thickness * 0.32))
    for k in range(n_p):
        bm.faces.new((v_root, rings[0][(k + 1) % n_p], rings[0][k]))
    for i in range(len(rings) - 1):
        ra, rb = rings[i], rings[i + 1]
        for k in range(n_p):
            kn = (k + 1) % n_p
            bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
    t_end = (spine[-1] - spine[-2]).normalized()
    v_tip = bm.verts.new(spine[-1] + t_end * min(0.012, max(0.004, width * 0.14 * (0.5 + tip_roundness))))
    rl = rings[-1]
    for k in range(n_p):
        bm.faces.new((rl[k], rl[(k + 1) % n_p], v_tip))


def add_clay_drape_sheet(
    bm: bmesh.types.BMesh,
    u_count: int,
    v_count: int,
    surf_fn: Callable[[float, float], Tuple[Vector, Vector, float]],
    min_half_t: float = 0.0085,
) -> None:
    """Continuous watertight sculpted drape sheet with solid rounded hems."""
    outer: List[List[bmesh.types.BMVert]] = []
    inner: List[List[bmesh.types.BMVert]] = []
    for iv in range(v_count):
        v = iv / float(max(1, v_count - 1))
        ev_top = min(1.0, v / 0.10)
        ev_bot = 1.0 if v < 0.72 else max(0.0, math.cos(((v - 0.72) / 0.28) * math.pi * 0.46))
        v_hem = (0.55 + 0.45 * ev_top) * (0.34 + 0.66 * ev_bot)
        row_o, row_i = [], []
        for iu in range(u_count):
            u = iu / float(max(1, u_count - 1))
            eu = math.sin(min(1.0, max(0.0, u)) * math.pi)
            u_hem = 0.56 + 0.44 * (eu ** 0.35)
            pos, nrm, thk = surf_fn(u, v)
            n = nrm.normalized() if nrm.length > 1e-6 else Vector((0.0, 1.0, 0.0))
            half_t = max(min_half_t, thk * 0.5 * u_hem * v_hem)
            row_o.append(bm.verts.new(pos + n * half_t))
            row_i.append(bm.verts.new(pos - n * half_t))
        outer.append(row_o)
        inner.append(row_i)

    for iv in range(v_count - 1):
        for iu in range(u_count - 1):
            bm.faces.new((outer[iv][iu], outer[iv][iu + 1], outer[iv + 1][iu + 1], outer[iv + 1][iu]))
            bm.faces.new((inner[iv][iu], inner[iv + 1][iu], inner[iv + 1][iu + 1], inner[iv][iu + 1]))
    for iu in range(u_count - 1):
        bm.faces.new((outer[0][iu], inner[0][iu], inner[0][iu + 1], outer[0][iu + 1]))
        bm.faces.new((outer[-1][iu], outer[-1][iu + 1], inner[-1][iu + 1], inner[-1][iu]))
    for iv in range(v_count - 1):
        bm.faces.new((outer[iv][0], outer[iv + 1][0], inner[iv + 1][0], inner[iv][0]))
        bm.faces.new((outer[iv][-1], inner[iv][-1], inner[iv + 1][-1], outer[iv + 1][-1]))


def add_clay_ovoid(
    bm: bmesh.types.BMesh,
    center: Vector,
    radii: Tuple[float, float, float],
    rot_euler: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    u_seg: int = 24,
    v_seg: int = 16,
) -> None:
    ret = bmesh.ops.create_uvsphere(bm, u_segments=u_seg, v_segments=v_seg, radius=1.0)
    rot_m = Euler(rot_euler, "XYZ").to_matrix()
    rx, ry, rz = radii
    for v in ret["verts"]:
        v.co = center + rot_m @ Vector((v.co.x * rx, v.co.y * ry, v.co.z * rz))


def add_clay_tail_mass(
    bm: bmesh.types.BMesh,
    anchor: Vector,
    main_dir: Vector,
    cranium_r: Vector,
    length: float = 0.145,
    base_radius: float = 0.024,
    bulge_radius: float = 0.046,
    droop: float = 0.095,
    flute_count: int = 6,
    flute_amp: float = 0.0055,
) -> None:
    d = main_dir.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.85 else Vector((1.0, 0.0, 0.0))
    right = d.cross(ref).normalized()
    up = right.cross(d).normalized()
    if up.z < 0.0:
        up = -up
        right = -right
    pts = [
        anchor - d * 0.014,
        anchor + d * (length * 0.24) + up * 0.016,
        anchor + d * (length * 0.58) + up * (0.004 - droop * 0.36),
        anchor + d * (length * 0.86) + up * (-droop * 0.84),
        anchor + d * (length * 1.02) + up * (-droop * 1.12),
    ]
    spine = _catmull_rom(pts, 18)
    n_p = 24
    rings: List[List[bmesh.types.BMVert]] = []
    for i, p in enumerate(spine):
        t = i / float(len(spine) - 1)
        tan = (spine[min(i + 1, len(spine) - 1)] - spine[max(i - 1, 0)]).normalized()
        sd = tan.cross(up)
        sd = right if sd.length < 1e-5 else sd.normalized()
        u_loc = sd.cross(tan).normalized()
        if t < 0.14:
            rad = base_radius * (0.85 + 0.15 * (t / 0.14))
        elif t < 0.48:
            rad = base_radius + (bulge_radius - base_radius) * math.sin(((t - 0.14) / 0.34) * math.pi * 0.5)
        else:
            rad = bulge_radius * max(0.18, math.pow(math.cos(((t - 0.48) / 0.52) * math.pi * 0.48), 0.72))
        flute_env = math.sin(t * math.pi)
        rings.append([
            bm.verts.new(p + sd * (math.cos(k * 2.0 * math.pi / n_p) * max(0.004, rad + flute_amp * flute_env * math.cos(flute_count * k * 2.0 * math.pi / n_p + t * 1.4)) * 0.94)
                         + u_loc * (math.sin(k * 2.0 * math.pi / n_p) * max(0.004, rad + flute_amp * flute_env * math.cos(flute_count * k * 2.0 * math.pi / n_p + t * 1.4)) * 1.06))
            for k in range(n_p)
        ])
    v_root = bm.verts.new(spine[0] - (spine[1] - spine[0]).normalized() * 0.010)
    for k in range(n_p):
        bm.faces.new((v_root, rings[0][(k + 1) % n_p], rings[0][k]))
    for i in range(len(rings) - 1):
        ra, rb = rings[i], rings[i + 1]
        for k in range(n_p):
            kn = (k + 1) % n_p
            bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
    v_tip = bm.verts.new(spine[-1] + (spine[-1] - spine[-2]).normalized() * 0.012)
    rl = rings[-1]
    for k in range(n_p):
        bm.faces.new((rl[k], rl[(k + 1) % n_p], v_tip))


def add_hairband_object(
    name: str, center: Vector, axis_dir: Vector, mat_band: bpy.types.Material,
    radius: float = 0.023, tube_r: float = 0.0068, segs_maj: int = 24, segs_min: int = 10,
) -> bpy.types.Object:
    bm = bmesh.new()
    ax = axis_dir.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(ax.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = ax.cross(ref).normalized()
    v = ax.cross(u).normalized()
    rings = []
    for i in range(segs_maj):
        th = (i / float(segs_maj)) * 2.0 * math.pi
        rc = center + (u * math.cos(th) + v * math.sin(th)) * radius
        rad = (rc - center).normalized()
        rings.append([
            bm.verts.new(rc + (rad * math.cos(j * 2.0 * math.pi / segs_min) + ax * math.sin(j * 2.0 * math.pi / segs_min)) * tube_r)
            for j in range(segs_min)
        ])
    uv_l = bm.loops.layers.uv.new("UVMap")
    for i in range(segs_maj):
        in_ = (i + 1) % segs_maj
        for j in range(segs_min):
            jn = (j + 1) % segs_min
            f = bm.faces.new((rings[i][j], rings[in_][j], rings[in_][jn], rings[i][jn]))
            f.smooth = True
            for lp in f.loops:
                lp[uv_l].uv = (i / segs_maj, j / segs_min)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.data.materials.append(mat_band)
    for p in obj.data.polygons:
        p.use_smooth = True
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# v6 Style-Driven Strand-Flow Sculpting (ZERO radial pumpkin stripes!)
# ---------------------------------------------------------------------------

def apply_strand_flow_sculpt(
    obj: bpy.types.Object,
    radii: Vector,
    strand_curves: List[List[Vector]],
    groove_depth: float = 0.0022,
    ridge_lift: float = 0.0012,
    seam_width: float = 0.011,
    influence_radius: float = 0.048,
    samples_per_curve: int = 16,
    part_phi_deg: Optional[float] = None,
    part_depth: float = 0.0038,
    part_width_deg: float = 11.0,
    part_theta_range: Tuple[float, float] = (8.0, 68.0),
) -> None:
    """
    Vectorized NumPy strand-flow carving aligned to REAL comb/drape guide curves:
      - Between 2 adjacent guide curves (d1 ~ d2): carves a soft organic lock valley (-groove_depth).
      - Along the spine of a guide curve (d1 << d2): lifts a gentle silky cushion (+ridge_lift).
      - Optionally carves a crisp-yet-soft parting line valley along `part_phi_deg`.
    """
    me = obj.data
    n = len(me.vertices)
    if n == 0 or not strand_curves:
        return

    g_pts, g_cid, g_t = [], [], []
    for cid, raw in enumerate(strand_curves):
        sm = _catmull_rom(raw, samples_per_curve)
        denom = float(max(1, len(sm) - 1))
        for j, pt in enumerate(sm):
            g_pts.append((pt.x, pt.y, pt.z))
            g_cid.append(cid)
            g_t.append(j / denom)
    gp = np.asarray(g_pts, dtype=np.float32)          # (M, 3)
    gc = np.asarray(g_cid, dtype=np.int32)            # (M,)
    gt = np.asarray(g_t, dtype=np.float32)            # (M,)
    n_curves = len(strand_curves)

    co = np.empty(n * 3, dtype=np.float32)
    nrm = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", nrm)
    co = co.reshape((n, 3))
    nrm = nrm.reshape((n, 3))

    rx, ry, rz = radii.x, radii.y, radii.z
    d_ell = np.sqrt((co[:, 0] / rx) ** 2 + (co[:, 1] / ry) ** 2 + (co[:, 2] / rz) ** 2)
    outer_mask = np.clip((d_ell - 1.03) / 0.08, 0.0, 1.0)

    disp = np.zeros(n, dtype=np.float32)
    chunk = 2048
    big = np.float32(1e6)
    for start in range(0, n, chunk):
        end = min(n, start + chunk)
        vc = co[start:end]                            # (B, 3)
        # Squared distance to every sampled guide point: (B, M)
        diff = vc[:, None, :] - gp[None, :, :]
        dist2 = np.sum(diff * diff, axis=2)

        # Min distance per curve ID -> (B, C)
        B = end - start
        c_dist = np.full((B, n_curves), big, dtype=np.float32)
        c_t = np.zeros((B, n_curves), dtype=np.float32)
        for cid in range(n_curves):
            mask = gc == cid
            sub = dist2[:, mask]
            arg = np.argmin(sub, axis=1)
            c_dist[:, cid] = np.sqrt(sub[np.arange(B), arg])
            c_t[:, cid] = gt[mask][arg]

        # Nearest 2 DISTINCT curves (d1 <= d2)
        idx2 = np.argpartition(c_dist, kth=min(1, n_curves - 1), axis=1)[:, :2]
        rows = np.arange(B)[:, None]
        d_pair = c_dist[rows, idx2]
        t_pair = c_t[rows, idx2]
        swap = d_pair[:, 1] < d_pair[:, 0]
        d1 = np.where(swap, d_pair[:, 1], d_pair[:, 0])
        d2 = np.where(swap, d_pair[:, 0], d_pair[:, 1])
        t1 = np.where(swap, t_pair[:, 1], t_pair[:, 0])

        gap = d2 - d1
        # Smooth influence fade away from guide paths + fade softly at root & very tip
        reach = np.clip(1.0 - d1 / influence_radius, 0.0, 1.0)
        reach = reach * reach * (3.0 - 2.0 * reach)
        arc_fade = np.maximum(0.0, np.sin(np.clip(t1, 0.0, 1.0) * math.pi)) ** 0.45

        valley = np.exp(-((gap / seam_width) ** 2))
        belly = np.clip((gap - seam_width * 0.55) / (seam_width * 1.6), 0.0, 1.0)
        disp[start:end] = (-groove_depth * valley + ridge_lift * belly) * reach * arc_fade

    # Optional crisp-yet-soft parting line valley along top-front crown
    if part_phi_deg is not None and part_depth > 0.0:
        phi = np.degrees(np.arctan2(co[:, 0], -co[:, 1]))
        horiz = np.sqrt(co[:, 0] ** 2 + co[:, 1] ** 2)
        theta = np.degrees(np.arctan2(horiz, np.maximum(1e-4, co[:, 2])))
        dphi = ((phi - part_phi_deg + 180.0) % 360.0) - 180.0
        th_mid = 0.5 * (part_theta_range[0] + part_theta_range[1])
        th_hw = max(8.0, 0.5 * (part_theta_range[1] - part_theta_range[0]))
        th_mask = np.exp(-(((theta - th_mid) / th_hw) ** 2))
        y_mask = np.clip((0.058 - co[:, 1]) / 0.08, 0.0, 1.0)
        pv = np.exp(-((dphi / part_width_deg) ** 2))
        cush = 0.30 * np.exp(-(((np.abs(dphi) - part_width_deg * 1.45) / (part_width_deg * 0.85)) ** 2))
        disp += (-part_depth * pv + part_depth * cush) * th_mask * y_mask

    disp = np.nan_to_num(disp, nan=0.0, posinf=0.0, neginf=0.0)
    co_new = co + nrm * (disp * outer_mask)[:, None]
    co_new = np.nan_to_num(co_new, nan=0.0, posinf=0.0, neginf=0.0)
    me.vertices.foreach_set("co", co_new.reshape(-1))
    me.update()


def _apply_flow_sculpt_radial_legacy(
    obj: bpy.types.Object,
    radii: Vector,
    wave_freq: float = 11.0,
    wave_amp: float = 0.0024,
    secondary_freq: float = 20.0,
    secondary_amp: float = 0.0009,
    swirl_twist: float = 0.35,
    part_phi_deg: Optional[float] = None,
    part_depth: float = 0.0040,
    part_width_deg: float = 13.0,
) -> None:
    """Legacy flow helper retained strictly for already-approved female H6-H9."""
    me = obj.data
    n = len(me.vertices)
    if n == 0:
        return
    co = np.empty(n * 3, dtype=np.float32)
    nrm = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", nrm)
    co = co.reshape((n, 3)); nrm = nrm.reshape((n, 3))
    d_ell = np.sqrt((co[:, 0] / radii.x) ** 2 + (co[:, 1] / radii.y) ** 2 + (co[:, 2] / radii.z) ** 2)
    phi = np.degrees(np.arctan2(co[:, 0], -co[:, 1]))
    horiz = np.sqrt(co[:, 0] ** 2 + co[:, 1] ** 2)
    theta = np.degrees(np.arctan2(horiz, np.maximum(1e-4, co[:, 2])))
    crown_fade = np.clip((theta - 8.0) / 18.0, 0.0, 1.0)
    outer_mask = np.clip((d_ell - 1.08) / 0.14, 0.0, 1.0)
    ph_rad = np.radians(phi) + swirl_twist * np.clip((0.10 - co[:, 2]) * 2.2, -0.35, 0.95) * np.sign(co[:, 0] + 1e-5)
    w1 = np.sin(ph_rad * wave_freq)
    disp = (np.sign(w1) * (np.abs(w1) ** 0.78) * wave_amp + np.sin(ph_rad * secondary_freq + 1.3 + co[:, 2] * 9.0) * secondary_amp) * crown_fade * outer_mask
    if part_phi_deg is not None and part_depth > 0.0:
        dphi = ((phi - part_phi_deg + 180.0) % 360.0) - 180.0
        th_mask = np.exp(-(((theta - 32.0) / 28.0) ** 2))
        y_mask = np.clip((0.055 - co[:, 1]) / 0.08, 0.0, 1.0)
        disp += (-part_depth * np.exp(-((dphi / part_width_deg) ** 2)) + 0.28 * part_depth * np.exp(-(((np.abs(dphi) - part_width_deg * 1.45) / (part_width_deg * 0.9)) ** 2))) * th_mask * y_mask * outer_mask
    me.vertices.foreach_set("co", (co + nrm * disp[:, None]).reshape(-1))
    me.update()


# ---------------------------------------------------------------------------
# Hollow Hat Cavity Cutter & Finalizer
# ---------------------------------------------------------------------------

def _build_cavity_cutter(radii: Vector, ear_clearance: bool = True, female_ear_safe: bool = False) -> bpy.types.Object:
    bm = bmesh.new()

    def _add_ellip(cx, cy, cz, rx, ry, rz, us=36, vs=24):
        ret = bmesh.ops.create_uvsphere(bm, u_segments=us, v_segments=vs, radius=1.0)
        for v in ret["verts"]:
            v.co = Vector((cx + v.co.x * rx, cy + v.co.y * ry, cz + v.co.z * rz))

    # 1. Exact canonical cranium (+2.6 mm clearance)
    _add_ellip(0.0, 0.0, 0.0, radii.x + 0.0026, radii.y + 0.0026, radii.z + 0.0026, us=44, vs=28)
    # 2. Open front face / eyes / nose / cheeks / chin clearance
    _add_ellip(0.0, -0.056, -0.072, 0.098, 0.112, 0.116, us=36, vs=22)
    # 3. Neck clearance cylinder stays strictly forward of nape (max y ~ +0.052) so Mullet tails stay 100% intact!
    _add_ellip(0.0, -0.032, -0.155, 0.086, 0.084, 0.105, us=30, vs=18)
    # 4. Ear pockets (kept tight so side fade walls NEVER get punched through!)
    if ear_clearance:
        ex = 0.106 if not female_ear_safe else 0.120
        erx = 0.015 if not female_ear_safe else 0.036
        ery = 0.022 if not female_ear_safe else 0.044
        erz = 0.028 if not female_ear_safe else 0.054
        for s in (-1.0, 1.0):
            _add_ellip(s * ex, 0.006, -0.028, erx, ery, erz, us=20, vs=14)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("_tmp_cavity_cutter")
    bm.to_mesh(me); bm.free()
    cutter = bpy.data.objects.new("_tmp_cavity_cutter", me)
    bpy.context.scene.collection.objects.link(cutter)

    bpy.ops.object.select_all(action="DESELECT")
    cutter.select_set(True)
    bpy.context.view_layer.objects.active = cutter
    rem = cutter.modifiers.new("cut_remesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = 0.0052
    rem.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=rem.name)
    return cutter


def _keep_largest_component(obj: bpy.types.Object) -> Tuple[int, int]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    visited = set()
    comps = []
    for v in bm.verts:
        if v.index in visited:
            continue
        stack, comp = [v], []
        while stack:
            cur = stack.pop()
            if cur.index in visited:
                continue
            visited.add(cur.index); comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in visited:
                    stack.append(ov)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    if len(comps) > 1:
        max_len = len(comps[0])
        to_del = [v for c in comps[1:] if len(c) < max_len * 0.04 for v in c]
        if to_del:
            bmesh.ops.delete(bm, geom=to_del, context="VERTS")
    b_edges = [e for e in bm.edges if e.is_boundary]
    if b_edges:
        try:
            bmesh.ops.holes_fill(bm, edges=b_edges, sides=0)
        except Exception:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data); obj.data.update()

    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    visited.clear()
    comp_cnt = 0
    for v in bm.verts:
        if v.index in visited:
            continue
        comp_cnt += 1
        st = [v]
        while st:
            cur = st.pop()
            if cur.index in visited:
                continue
            visited.add(cur.index)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in visited:
                    st.append(ov)
    open_edges = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    bm.free()
    return comp_cnt, open_edges


def _assign_flow_uvs(obj: bpy.types.Object) -> None:
    me = obj.data
    uv_layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    uv_layer.active = True
    zs = [v.co.z for v in me.vertices]
    z_max = max(zs) if zs else 0.14
    z_span = max(0.08, z_max - (min(zs) if zs else -0.14))
    for poly in me.polygons:
        us, raw_loops = [], []
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            u = (math.atan2(co.x, -co.y) + math.pi) / (2.0 * math.pi)
            v = (z_max - co.z) / z_span
            us.append(u); raw_loops.append((li, u, v))
        if max(us) - min(us) > 0.55:
            for li, u, v in raw_loops:
                uv_layer.data[li].uv = (u + 1.0 if u < 0.5 else u, v)
        else:
            for li, u, v in raw_loops:
                uv_layer.data[li].uv = (u, v)


def finalize_sculpted_hair(
    obj_name: str,
    clay_bm: bmesh.types.BMesh,
    radii: Vector,
    mat_hair: bpy.types.Material,
    voxel_size: float = 0.0034,
    smooth_iters: int = 8,
    corrective_iters: int = 5,
    flow_cfg: Optional[Dict] = None,
    strand_cfg: Optional[Dict] = None,
    ear_clearance: bool = True,
    female_ear_safe: bool = False,
    target_tris: int = 9200,
    bands: Optional[List[bpy.types.Object]] = None,
) -> Tuple[bpy.types.Object, Dict]:
    """5-stage sculpted fusion pipeline supporting both v6 strand_cfg and legacy flow_cfg."""
    bmesh.ops.recalc_face_normals(clay_bm, faces=clay_bm.faces)
    me = bpy.data.meshes.new(obj_name)
    clay_bm.to_mesh(me); clay_bm.free()
    obj = bpy.data.objects.new(obj_name, me)
    bpy.context.scene.collection.objects.link(obj)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    # Stage 1: Voxel Remesh Fusion
    m_rem = obj.modifiers.new("s1_voxel", "REMESH")
    m_rem.mode = "VOXEL"
    m_rem.voxel_size = voxel_size
    m_rem.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=m_rem.name)

    # Stage 2: Multi-pass Smooth + Corrective Smooth
    m_sm = obj.modifiers.new("s2_smooth", "SMOOTH")
    m_sm.factor = 0.50; m_sm.iterations = smooth_iters
    bpy.ops.object.modifier_apply(modifier=m_sm.name)

    if corrective_iters > 0:
        m_cs = obj.modifiers.new("s2_corrective", "CORRECTIVE_SMOOTH")
        m_cs.factor = 0.58; m_cs.iterations = corrective_iters
        m_cs.smooth_type = "LENGTH_WEIGHTED"; m_cs.use_only_smooth = True
        bpy.ops.object.modifier_apply(modifier=m_cs.name)

    # Stage 3: Style-Driven Strand-Flow Sculpting (v6) OR legacy radial flow (H6-H9)
    if strand_cfg:
        apply_strand_flow_sculpt(obj, radii, **strand_cfg)
        m_pol = obj.modifiers.new("s3_polish", "SMOOTH")
        m_pol.factor = 0.38; m_pol.iterations = 2
        bpy.ops.object.modifier_apply(modifier=m_pol.name)
    elif flow_cfg:
        _apply_flow_sculpt_radial_legacy(obj, radii, **flow_cfg)
        m_pol = obj.modifiers.new("s3_polish", "SMOOTH")
        m_pol.factor = 0.42; m_pol.iterations = 2
        bpy.ops.object.modifier_apply(modifier=m_pol.name)

    # Stage 4: Precision Hollow Hat Cavity Boolean Carve (with clean backup per solver)
    cutter = _build_cavity_cutter(radii, ear_clearance=ear_clearance, female_ear_safe=female_ear_safe)
    backup_me = obj.data.copy()
    applied_ok = False
    for solver in ("MANIFOLD", "FLOAT", "EXACT"):
        try:
            obj.modifiers.clear()
            old_me = obj.data
            obj.data = backup_me.copy()
            bpy.data.meshes.remove(old_me)
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            m_b = obj.modifiers.new("s4_cavity", "BOOLEAN")
            m_b.operation = "DIFFERENCE"; m_b.object = cutter; m_b.solver = solver
            bpy.ops.object.modifier_apply(modifier=m_b.name)
            if len(obj.data.polygons) > 200:
                applied_ok = True
                break
        except Exception as exc:
            print(f"  [warn] boolean solver={solver} failed: {exc}")
    bpy.data.meshes.remove(backup_me)
    bpy.data.objects.remove(cutter, do_unlink=True)
    if not applied_ok:
        raise RuntimeError(f"Hollow cavity boolean failed on {obj_name}")

    m_rim = obj.modifiers.new("s4_rim_soft", "SMOOTH")
    m_rim.factor = 0.32; m_rim.iterations = 2
    bpy.ops.object.modifier_apply(modifier=m_rim.name)
    _keep_largest_component(obj)

    # Stage 5: Clean Decimate + Repair + Flow UVs + Velvety Black Material
    cur_tris = sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
    if cur_tris > target_tris:
        m_dec = obj.modifiers.new("s5_decimate", "DECIMATE")
        m_dec.decimate_type = "COLLAPSE"
        m_dec.ratio = max(0.05, min(0.99, float(target_tris) / float(cur_tris)))
        m_dec.use_collapse_triangulate = False
        bpy.ops.object.modifier_apply(modifier=m_dec.name)

    bm_fix = bmesh.new()
    bm_fix.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm_fix, verts=bm_fix.verts, dist=0.0004)
    b_edges = [e for e in bm_fix.edges if e.is_boundary]
    if b_edges:
        try:
            bmesh.ops.holes_fill(bm_fix, edges=b_edges, sides=0)
        except Exception:
            pass
    bmesh.ops.recalc_face_normals(bm_fix, faces=bm_fix.faces)
    bm_fix.to_mesh(obj.data); bm_fix.free(); obj.data.update()

    comps, open_edges = _keep_largest_component(obj)
    obj.name = obj.data.name = obj_name
    for p in obj.data.polygons:
        p.use_smooth = True
    _assign_flow_uvs(obj)

    obj.data.materials.clear()
    obj.data.materials.append(mat_hair)

    zs = [v.co.z for v in obj.data.vertices]
    crown_loft_cm = (max(zs) - radii.z) * 100.0 if zs else 0.0

    if bands:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        for b in bands:
            b.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.join()

    total_tris = sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
    qa = {"components": comps, "open_edges": open_edges, "total_tris": total_tris, "crown_loft_cm": round(crown_loft_cm, 2)}
    print(f"  [v6-qa] {obj_name}: comps={comps} open={open_edges} tris={total_tris} crown_loft=+{crown_loft_cm:.2f}cm")
    return obj, qa
