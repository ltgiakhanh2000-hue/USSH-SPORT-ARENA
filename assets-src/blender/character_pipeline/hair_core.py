"""
True Stylized-Sculpting Modular Hair Engine (v2 — FAH-Quality Sculpted Shells).

Replaces thin round tubes on a bald swim cap with 4 cohesive sculpting primitives:
  1. Rich velvety-satin BLACK hair shader (zero gunmetal/chrome glare!).
  2. Double-walled grooved hollow hair shell ("hõm như cái nón đội lên đầu"):
     - Inner cavity wall: 100% smooth concave cranium shell strictly at cranium + 2.6 mm.
     - Outer wall: plush sculpted volume (12-26 mm) with flowing FAH strand grooves carved
       directly into the geometry so ZERO bald swim cap ever shows!
  3. Buttery-smooth flat-leaf sculpted locks (sp_arc + build_leaf_lock):
     - 7+ spherical-hugging control points (ZERO elbow kinks!)
     - Wide flat-backed leaf/petal cross-section rooted cleanly INSIDE the outer shell.
  4. Continuous fluted sculpted mass primitives for tied & long styles:
     - build_fluted_tail, build_fluted_bun, build_draped_curtain.
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import bmesh
import bpy
from mathutils import Matrix, Vector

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


def create_black_hair_materials() -> Tuple[bpy.types.Material, bpy.types.Material]:
    """Rich velvety-satin BLACK hair (zero metallic/gunmetal glare!) + matte slate hairband."""
    mat_hair = bpy.data.materials.get("mat_hair") or bpy.data.materials.new("mat_hair")
    mat_hair.use_nodes = True
    if hasattr(mat_hair, "use_backface_culling"):
        mat_hair.use_backface_culling = False
    nt = mat_hair.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (420, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (120, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-680, 100)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-480, 100)
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-220, 140)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = hex_rgba("#0B0A0C")
    ramp.color_ramp.elements[1].position = 0.58
    ramp.color_ramp.elements[1].color = hex_rgba("#161418")
    e_tip = ramp.color_ramp.elements.new(1.0)
    e_tip.color = hex_rgba("#0E0D10")
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.58
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.24
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    mat_band = bpy.data.materials.get("mat_accent") or bpy.data.materials.new("mat_accent")
    mat_band.use_nodes = True
    ntb = mat_band.node_tree
    ntb.nodes.clear()
    ob = ntb.nodes.new("ShaderNodeOutputMaterial")
    bb = ntb.nodes.new("ShaderNodeBsdfPrincipled")
    ntb.links.new(bb.outputs["BSDF"], ob.inputs["Surface"])
    bb.inputs["Base Color"].default_value = hex_rgba("#232A38")
    bb.inputs["Roughness"].default_value = 0.62
    bb.inputs["Metallic"].default_value = 0.0

    return mat_hair, mat_band


def sp(radii: Vector, theta_deg: float, phi_deg: float, lift: float = 0.010) -> Vector:
    """
    Canonical cranium spherical-ellipsoid surface helper:
      theta_deg: 0 = crown zenith (+Z), 90 = equator, >90 = below equator (nape/cheeks)
      phi_deg:   0 = front (-Y), +90 = wearer's left (+X), 180 = back (+Y), -90 = right (-X)
    """
    th = math.radians(theta_deg)
    ph = math.radians(phi_deg)
    d = Vector((math.sin(th) * math.sin(ph), -math.sin(th) * math.cos(ph), math.cos(th)))
    p = Vector((d.x * radii.x, d.y * radii.y, d.z * radii.z))
    n = Vector((d.x / radii.x, d.y / radii.y, d.z / radii.z)).normalized()
    return p + n * lift


def _wrap_phi_diff(phi0: float, phi1: float) -> float:
    d = (phi1 - phi0 + 180.0) % 360.0 - 180.0
    return d


def sp_arc(
    radii: Vector,
    th0: float,
    ph0: float,
    th1: float,
    ph1: float,
    lift_root: float,
    lift_mid: float,
    lift_tip: float,
    n_pts: int = 7,
    sway_phi: float = 0.0,
    tip_vec: Optional[Vector] = None,
) -> List[Vector]:
    """
    Generates 7+ buttery-smooth curved spherical-hugging control points between
    (th0, ph0) and (th1, ph1) — ZERO angular elbow kinks!
    """
    d_phi = _wrap_phi_diff(ph0, ph1)
    pts: List[Vector] = []
    for i in range(n_pts):
        t = i / max(1, n_pts - 1)
        th = th0 + (th1 - th0) * t
        ph = ph0 + d_phi * t + sway_phi * math.sin(t * math.pi)
        # Smooth quadratic lift curve root -> mid -> tip
        it = 1.0 - t
        lift = it * it * lift_root + 2.0 * it * t * lift_mid + t * t * lift_tip
        pt = sp(radii, th, ph, lift)
        if tip_vec is not None and t > 0.45:
            wt = ((t - 0.45) / 0.55) ** 1.7
            pt = pt + tip_vec * wt
        pts.append(pt)
    return pts


def clamp_outside_cavity(pt: Vector, radii: Vector, min_clear_m: float = 0.0040) -> Vector:
    """Strictly keeps every strand vertex outside the hollow hat cavity ("hõm")."""
    if pt.z < -radii.z * 0.65:
        return pt
    if pt.z < -radii.z * 0.25 and (pt.y > radii.y * 0.72 or abs(pt.x) > radii.x * 0.96):
        return pt
    rx = radii.x + min_clear_m
    ry = radii.y + min_clear_m
    rz = radii.z + min_clear_m
    norm_d = math.sqrt((pt.x / rx) ** 2 + (pt.y / ry) ** 2 + (pt.z / rz) ** 2)
    if norm_d < 1.0:
        if norm_d < 1e-5:
            return Vector((0.0, 0.0, rz))
        sc = 1.0 / norm_d
        return Vector((pt.x * sc, pt.y * sc, pt.z * sc))
    return pt


def _catmull_rom(pts: List[Vector], samples: int) -> List[Vector]:
    if len(pts) < 2:
        return pts[:]
    if len(pts) == 2:
        return [pts[0].lerp(pts[1], i / max(1, samples - 1)) for i in range(samples)]
    ext = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    out: List[Vector] = []
    n_seg = len(pts) - 1
    for i in range(samples):
        u = (i / max(1, samples - 1)) * n_seg
        idx = min(n_seg - 1, int(u))
        t = u - idx
        p0, p1, p2, p3 = ext[idx], ext[idx + 1], ext[idx + 2], ext[idx + 3]
        t2, t3 = t * t, t * t * t
        pos = 0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * t
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
        )
        out.append(pos)
    return out


def build_sculpted_hollow_shell(
    bm: bmesh.types.BMesh,
    uv_l,
    radii: Vector,
    hairline_fn: Callable[[float], float],
    thickness_fn: Optional[Callable[[float, float], float]] = None,
    n_phi: int = 56,
    n_theta: int = 16,
    inner_clear_m: float = 0.0026,
    base_thick_m: float = 0.0155,
    groove_count: int = 18,
    groove_depth_m: float = 0.0036,
    center_part: bool = False,
    mat_idx: int = 0,
) -> None:
    """
    PRIMARY sculpted hair volume with a CLEAN DOUBLE-WALLED HOLLOW CAVITY ("hõm")!
      - Inner cavity wall: 100% smooth concave cranium shell at cranium + 2.6 mm.
      - Outer wall: plush sculpted dome (12-26 mm) with flowing FAH strand grooves
        carved right into the mesh — ZERO bald swim cap ever visible!
    """
    inner_rings: List[List[bmesh.types.BMVert]] = []
    outer_rings: List[List[bmesh.types.BMVert]] = []

    apex_in = bm.verts.new(Vector((0.0, 0.0, radii.z + inner_clear_m)))
    apex_out_lift = inner_clear_m + (thickness_fn(0.0, 0.0) if thickness_fn else base_thick_m) * (0.72 if center_part else 0.92)
    apex_out = bm.verts.new(Vector((0.0, 0.0, radii.z + apex_out_lift)))

    for it in range(1, n_theta + 1):
        tf = it / n_theta
        in_r: List[bmesh.types.BMVert] = []
        out_r: List[bmesh.types.BMVert] = []
        for ip in range(n_phi):
            phi_deg = (ip / n_phi) * 360.0
            phi_sym = phi_deg if phi_deg <= 180.0 else phi_deg - 360.0
            th_max = hairline_fn(phi_sym)
            th_deg = tf * th_max
            th_rad = math.radians(th_deg)
            ph_rad = math.radians(phi_sym)

            thick = thickness_fn(th_deg, phi_sym) if thickness_fn else base_thick_m
            # Soft taper near hairline hem so hat edge blends smoothly & cleanly
            hem_taper = 1.0 - 0.56 * (tf ** 4.0)
            # Flowing carved FAH strand grooves radiating naturally from crown
            phase = ph_rad * groove_count + 0.55 * math.sin(th_rad * 2.2)
            groove = (0.5 + 0.5 * math.cos(phase)) ** 1.35
            groove_fade = math.sin(min(1.0, tf * 1.15) * math.pi * 0.85)
            # Optional crisp center-part crease (for hair_05 / hair_07 / hair_08)
            part_dip = 0.0
            if center_part:
                dist_part = min(abs(phi_sym), abs(180.0 - abs(phi_sym)))
                part_dip = 0.0055 * math.exp(-((dist_part / 9.5) ** 2)) * (1.0 - tf ** 3)

            out_off = inner_clear_m + max(0.0030, thick * hem_taper + (groove - 0.45) * groove_depth_m * groove_fade - part_dip)
            in_r.append(bm.verts.new(sp(radii, th_deg, phi_sym, inner_clear_m)))
            out_r.append(bm.verts.new(sp(radii, th_deg, phi_sym, out_off)))
        inner_rings.append(in_r)
        outer_rings.append(out_r)

    def make_f(verts, uvs):
        f = bm.faces.new(verts)
        f.material_index = mat_idx
        f.smooth = True
        for l, uv in zip(f.loops, uvs):
            l[uv_l].uv = uv
        return f

    for ip in range(n_phi):
        inxt = (ip + 1) % n_phi
        u0, u1 = ip / n_phi, (ip + 1) / n_phi
        make_f((apex_out, outer_rings[0][ip], outer_rings[0][inxt]), ((u0, 0.0), (u0, 0.1), (u1, 0.1)))
        make_f((apex_in, inner_rings[0][inxt], inner_rings[0][ip]), ((u0, 0.0), (u1, 0.1), (u0, 0.1)))

    for it in range(n_theta - 1):
        v0, v1 = (it + 1) / n_theta, (it + 2) / n_theta
        o0, o1 = outer_rings[it], outer_rings[it + 1]
        i0, i1 = inner_rings[it], inner_rings[it + 1]
        for ip in range(n_phi):
            inxt = (ip + 1) % n_phi
            u0, u1 = ip / n_phi, (ip + 1) / n_phi
            make_f((o0[ip], o1[ip], o1[inxt], o0[inxt]), ((u0, v0), (u0, v1), (u1, v1), (u1, v0)))
            make_f((i0[ip], i0[inxt], i1[inxt], i1[ip]), ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))

    o_last, i_last = outer_rings[-1], inner_rings[-1]
    for ip in range(n_phi):
        inxt = (ip + 1) % n_phi
        u0, u1 = ip / n_phi, (ip + 1) / n_phi
        make_f((o_last[ip], i_last[ip], i_last[inxt], o_last[inxt]), ((u0, 0.94), (u0, 1.0), (u1, 1.0), (u1, 0.94)))


def build_leaf_lock(
    bm: bmesh.types.BMesh,
    uv_l,
    ctrl_pts: List[Vector],
    radii: Vector,
    width: float = 0.044,
    thickness: float = 0.015,
    samples: int = 12,
    w_profile: Optional[Callable[[float], float]] = None,
    h_profile: Optional[Callable[[float], float]] = None,
    bank_rad: float = 0.0,
    mat_idx: int = 0,
    cavity_safe: bool = True,
) -> None:
    """
    Wide, buttery-smooth, flat-backed FAH sculpted leaf/petal lock (thickness/width ~ 0.34)
    with a crisp central ridge crest and sleek tapered tip! Zero sausage-tube gaps!
    """
    pts = _catmull_rom(ctrl_pts, samples)
    if w_profile is None:
        w_profile = lambda t: (0.76 + 0.36 * math.sin(min(1.0, t * 1.1) * math.pi * 0.72)) * ((1.0 - t) ** 0.68) if t < 0.99 else 0.0
    if h_profile is None:
        h_profile = lambda t: (0.78 + 0.32 * math.sin(min(1.0, t * 1.15) * math.pi * 0.68)) * ((1.0 - t) ** 0.74) if t < 0.99 else 0.0

    # Wide flat-backed sculpted crescent-diamond cross-section
    prof_pts = [
        (0.00, 0.68),    # crisp central sculpted ridge
        (0.58, 0.36),    # smooth convex flank
        (1.00, -0.10),   # sleek thin blade edge
        (0.00, -0.58),   # tucked deep into outer sculpted hair shell!
        (-1.00, -0.10),  # sleek thin blade edge
        (-0.58, 0.36),   # smooth convex flank
    ]
    prof_u = [0.50, 0.75, 1.00, 0.50, 0.00, 0.25]

    rings: List[List[bmesh.types.BMVert]] = []
    n_p = len(prof_pts)
    prev_out = Vector((0.0, 0.0, 1.0))

    for i in range(samples - 1):
        t = i / max(1, samples - 1)
        p = pts[i]
        tang = (pts[min(samples - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        rad_out = p.copy()
        if rad_out.length < 1e-4:
            rad_out = prev_out
        rad_out.normalize()
        out_n = rad_out - tang * rad_out.dot(tang)
        if out_n.length < 1e-4:
            out_n = prev_out - tang * prev_out.dot(tang)
        if out_n.length < 1e-4:
            out_n = Vector((0.0, 0.0, 1.0))
        out_n.normalize()
        prev_out = out_n
        side_n = tang.cross(out_n).normalized()

        if abs(bank_rad) > 1e-4:
            ang = bank_rad * (0.35 + 0.65 * t)
            ca, sa = math.cos(ang), math.sin(ang)
            side_n, out_n = side_n * ca + out_n * sa, -side_n * sa + out_n * ca

        w = max(0.0006, width * 0.5 * w_profile(t))
        h = max(0.0006, thickness * h_profile(t))
        ring = []
        for sx, oz in prof_pts:
            vp = p + side_n * (sx * w) + out_n * (oz * h)
            if cavity_safe:
                vp = clamp_outside_cavity(vp, radii)
            ring.append(bm.verts.new(vp))
        rings.append(ring)

    tip_pt = clamp_outside_cavity(pts[-1], radii) if cavity_safe else pts[-1]
    tip_v = bm.verts.new(tip_pt)

    for i in range(len(rings) - 1):
        v0, v1 = i / (samples - 1), (i + 1) / (samples - 1)
        a, b = rings[i], rings[i + 1]
        for k in range(n_p):
            kn = (k + 1) % n_p
            f = bm.faces.new((a[k], b[k], b[kn], a[kn]))
            f.material_index = mat_idx
            f.smooth = True
            f.loops[0][uv_l].uv = (prof_u[k], v0)
            f.loops[1][uv_l].uv = (prof_u[k], v1)
            f.loops[2][uv_l].uv = (prof_u[kn], v1)
            f.loops[3][uv_l].uv = (prof_u[kn], v0)

    last_r = rings[-1]
    v_last = (len(rings) - 1) / (samples - 1)
    for k in range(n_p):
        kn = (k + 1) % n_p
        f = bm.faces.new((last_r[k], tip_v, last_r[kn]))
        f.material_index = mat_idx
        f.smooth = True
        f.loops[0][uv_l].uv = (prof_u[k], v_last)
        f.loops[1][uv_l].uv = (0.5, 1.0)
        f.loops[2][uv_l].uv = (prof_u[kn], v_last)


def build_hairband(
    bm: bmesh.types.BMesh,
    uv_l,
    center: Vector,
    axis_dir: Vector,
    major_r: float = 0.022,
    minor_r: float = 0.006,
    seg_major: int = 18,
    seg_minor: int = 8,
    mat_idx: int = 1,
) -> None:
    ax = axis_dir.normalized()
    up = Vector((0.0, 0.0, 1.0))
    if abs(ax.dot(up)) > 0.9:
        up = Vector((1.0, 0.0, 0.0))
    t1 = ax.cross(up).normalized()
    t2 = ax.cross(t1).normalized()

    rings = []
    for i in range(seg_major):
        a = (i / seg_major) * math.tau
        rad_dir = t1 * math.cos(a) + t2 * math.sin(a)
        rc = center + rad_dir * major_r
        ring = []
        for j in range(seg_minor):
            b = (j / seg_minor) * math.tau
            vp = rc + rad_dir * (math.cos(b) * minor_r) + ax * (math.sin(b) * minor_r)
            ring.append(bm.verts.new(vp))
        rings.append(ring)

    for i in range(seg_major):
        inxt = (i + 1) % seg_major
        a, b = rings[i], rings[inxt]
        for j in range(seg_minor):
            jnxt = (j + 1) % seg_minor
            f = bm.faces.new((a[j], b[j], b[jnxt], a[jnxt]))
            f.material_index = mat_idx
            f.smooth = True
            for l in f.loops:
                l[uv_l].uv = (0.5, 0.5)


def build_fluted_tail(
    bm: bmesh.types.BMesh,
    uv_l,
    radii: Vector,
    tie_pos: Vector,
    aim_dir: Vector,
    length: float = 0.145,
    max_r: float = 0.046,
    drop: float = 0.088,
    n_rad: int = 24,
    n_ax: int = 11,
    n_flutes: int = 8,
    tip_count: int = 5,
    seed: int = 7,
) -> None:
    """
    Single continuous plump teardrop/bell sculpted ponytail/twintail with smooth
    longitudinal FAH grooves + soft overlapping outer accent tips! Zero spiky rods!
    """
    rng = random.Random(seed)
    ad = aim_dir.normalized()
    up = Vector((0.0, 0.0, 1.0))
    if abs(ad.dot(up)) > 0.92:
        up = Vector((1.0, 0.0, 0.0))
    side = ad.cross(up).normalized()
    ortho_up = side.cross(ad).normalized()

    # Smooth curved spine from tie_pos downward
    spine = [
        tie_pos + ad * (length * (i / (n_ax - 1))) - Vector((0.0, 0.0, drop * ((i / (n_ax - 1)) ** 1.65)))
        for i in range(n_ax)
    ]

    rings: List[List[bmesh.types.BMVert]] = []
    for i in range(n_ax - 1):
        t = i / (n_ax - 1)
        p = spine[i]
        tang = (spine[min(n_ax - 1, i + 1)] - spine[max(0, i - 1)]).normalized()
        s_n = tang.cross(ortho_up)
        if s_n.length < 1e-4:
            s_n = side
        else:
            s_n.normalize()
        u_n = s_n.cross(tang).normalized()

        # Plump bell silhouette flaring smoothly from tie -> wide mid -> curved tapered point!
        r_env = max_r * (0.38 + 0.85 * math.sin(min(1.0, t * 1.12) * math.pi * 0.76)) * ((1.0 - t) ** 0.56)
        flute_amp = 0.14 * math.sin(t * math.pi * 0.92)
        ring = []
        for j in range(n_rad):
            a = (j / n_rad) * math.tau
            flute = 1.0 + flute_amp * math.cos(n_flutes * a + t * 0.45)
            vp = p + (s_n * math.cos(a) + u_n * math.sin(a)) * (r_env * flute)
            ring.append(bm.verts.new(vp))
        rings.append(ring)

    tip_v = bm.verts.new(spine[-1])
    for i in range(len(rings) - 1):
        v0, v1 = i / (n_ax - 1), (i + 1) / (n_ax - 1)
        a, b = rings[i], rings[i + 1]
        for j in range(n_rad):
            jnxt = (j + 1) % n_rad
            f = bm.faces.new((a[j], b[j], b[jnxt], a[jnxt]))
            f.material_index = 0
            f.smooth = True
            f.loops[0][uv_l].uv = (j / n_rad, v0)
            f.loops[1][uv_l].uv = (j / n_rad, v1)
            f.loops[2][uv_l].uv = ((j + 1) / n_rad, v1)
            f.loops[3][uv_l].uv = ((j + 1) / n_rad, v0)

    for j in range(n_rad):
        jnxt = (j + 1) % n_rad
        f = bm.faces.new((rings[-1][j], tip_v, rings[-1][jnxt]))
        f.material_index = 0
        f.smooth = True
        for l in f.loops:
            l[uv_l].uv = (0.5, 1.0)

    # Soft hugging outer sculpted accent tips blending seamlessly off the tail bell
    for k in range(tip_count):
        ang = (k / tip_count) * math.tau + rng.uniform(-0.18, 0.18)
        r_dir = side * math.cos(ang) + ortho_up * math.sin(ang)
        pts = [
            spine[2] + r_dir * (max_r * 0.55),
            spine[4] + r_dir * (max_r * 0.88),
            spine[6] + r_dir * (max_r * 0.80),
            spine[-1] + r_dir * (max_r * 0.36) + Vector((0.0, 0.0, -0.012)),
        ]
        build_leaf_lock(
            bm, uv_l, pts, radii,
            width=max_r * 0.68, thickness=max_r * 0.28, samples=9, cavity_safe=False,
        )


def build_fluted_bun(
    bm: bmesh.types.BMesh,
    uv_l,
    center: Vector,
    axis_dir: Vector,
    bun_r: float = 0.044,
    n_rad: int = 24,
    n_ax: int = 11,
    n_flutes: int = 10,
) -> None:
    """
    Single continuous plump sculpted FAH hair bun with smooth swirling spiral ridges
    (exact match to Ref 8 1f4f2780.jpg — ZERO spiky artichoke petals!).
    """
    ax = axis_dir.normalized()
    up = Vector((0.0, 0.0, 1.0))
    if abs(ax.dot(up)) > 0.92:
        up = Vector((1.0, 0.0, 0.0))
    side = ax.cross(up).normalized()
    ortho_up = side.cross(ax).normalized()

    p_bot = bm.verts.new(center - ax * (bun_r * 0.82))
    p_top = bm.verts.new(center + ax * (bun_r * 0.82))
    rings: List[List[bmesh.types.BMVert]] = []

    for i in range(1, n_ax):
        tf = i / n_ax
        lat = (tf - 0.5) * math.pi  # -pi/2 .. +pi/2
        z_off = math.sin(lat) * bun_r * 0.84
        r_lat = math.cos(lat) * bun_r
        twist = tf * 1.15
        ring = []
        for j in range(n_rad):
            a = (j / n_rad) * math.tau
            flute = 1.0 + 0.11 * math.cos(n_flutes * a + twist * 2.5) * math.cos(lat)
            vp = center + ax * z_off + (side * math.cos(a) + ortho_up * math.sin(a)) * (r_lat * flute)
            ring.append(bm.verts.new(vp))
        rings.append(ring)

    for j in range(n_rad):
        jnxt = (j + 1) % n_rad
        f0 = bm.faces.new((p_bot, rings[0][jnxt], rings[0][j]))
        f1 = bm.faces.new((p_top, rings[-1][j], rings[-1][jnxt]))
        for f in (f0, f1):
            f.material_index = 0
            f.smooth = True
            for l in f.loops:
                l[uv_l].uv = (0.5, 0.35)

    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        v0, v1 = i / len(rings), (i + 1) / len(rings)
        for j in range(n_rad):
            jnxt = (j + 1) % n_rad
            f = bm.faces.new((a[j], b[j], b[jnxt], a[jnxt]))
            f.material_index = 0
            f.smooth = True
            f.loops[0][uv_l].uv = (j / n_rad, v0)
            f.loops[1][uv_l].uv = (j / n_rad, v1)
            f.loops[2][uv_l].uv = ((j + 1) / n_rad, v1)
            f.loops[3][uv_l].uv = ((j + 1) / n_rad, v0)


def build_draped_curtain(
    bm: bmesh.types.BMesh,
    uv_l,
    radii: Vector,
    top_theta_deg: float = 78.0,
    phi_half_span: float = 88.0,
    drop_len: float = 0.175,
    n_u: int = 34,
    n_v: int = 10,
    n_flutes: int = 9,
    scallop_amp: float = 0.030,
    flare_out: float = 0.052,
) -> None:
    """
    Continuous double-sided sculpted long hair curtain (for hair_09_half_up_long)
    draping smoothly down past neck & shoulders with vertical FAH wave grooves and
    broad scalloped flared leaf tips! ZERO comb-tooth gaps!
    """
    outer_rows: List[List[bmesh.types.BMVert]] = []
    inner_rows: List[List[bmesh.types.BMVert]] = []

    for iv in range(n_v):
        tv = iv / (n_v - 1)
        o_row: List[bmesh.types.BMVert] = []
        i_row: List[bmesh.types.BMVert] = []
        for iu in range(n_u):
            tu = iu / (n_u - 1)  # 0..1 across back from -phi_half_span .. +phi_half_span
            phi_sym = 180.0 + (tu * 2.0 - 1.0) * phi_half_span
            ph_rad = math.radians(phi_sym)
            # Broad scalloped pointed leaf tips along bottom hem!
            tip_wave = abs(math.cos(tu * math.pi * (n_flutes * 0.5))) ** 0.75
            local_len = drop_len + scallop_amp * tip_wave
            # Base anchor follows ellipsoid equator -> drapes straight/flared downward past shoulders
            base_pt = sp(radii, min(110.0, top_theta_deg + tv * 36.0), phi_sym, 0.005 + 0.014 * min(1.0, tv * 3.0))
            x_dir = math.sin(ph_rad)
            y_dir = -math.cos(ph_rad)
            out_xy = Vector((x_dir, y_dir, 0.0)).normalized()
            flute = math.cos(tu * math.tau * (n_flutes * 0.5)) * 0.0095 * math.sin(tv * math.pi * 0.90)
            flare = flare_out * (tv ** 1.45)
            z_drop = local_len * (tv ** 1.08)
            thick = 0.012 * (1.0 - 0.55 * (tv ** 2.0)) * min(1.0, 0.45 + tv * 2.5)

            p_mid = Vector((base_pt.x, base_pt.y, base_pt.z - z_drop)) + out_xy * flare
            o_row.append(bm.verts.new(p_mid + out_xy * (thick * 0.6 + flute)))
            i_row.append(bm.verts.new(p_mid - out_xy * (thick * 0.4)))
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    def make_f(verts, uvs):
        f = bm.faces.new(verts)
        f.material_index = 0
        f.smooth = True
        for l, uv in zip(f.loops, uvs):
            l[uv_l].uv = uv

    for iv in range(n_v - 1):
        v0, v1 = iv / (n_v - 1), (iv + 1) / (n_v - 1)
        for iu in range(n_u - 1):
            u0, u1 = iu / (n_u - 1), (iu + 1) / (n_u - 1)
            make_f((outer_rows[iv][iu], outer_rows[iv + 1][iu], outer_rows[iv + 1][iu + 1], outer_rows[iv][iu + 1]), ((u0, v0), (u0, v1), (u1, v1), (u1, v0)))
            make_f((inner_rows[iv][iu], inner_rows[iv][iu + 1], inner_rows[iv + 1][iu + 1], inner_rows[iv + 1][iu]), ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))

    # Bottom hem & side caps for watertight sculpted curtain
    for iu in range(n_u - 1):
        make_f((outer_rows[-1][iu], inner_rows[-1][iu], inner_rows[-1][iu + 1], outer_rows[-1][iu + 1]), ((0.5, 0.98), (0.5, 1.0), (0.5, 1.0), (0.5, 0.98)))
    for iv in range(n_v - 1):
        make_f((outer_rows[iv][0], inner_rows[iv][0], inner_rows[iv + 1][0], outer_rows[iv + 1][0]), ((0.0, 0.5), (0.0, 0.5), (0.0, 0.6), (0.0, 0.6)))
        make_f((outer_rows[iv][-1], outer_rows[iv + 1][-1], inner_rows[iv + 1][-1], inner_rows[iv][-1]), ((1.0, 0.5), (1.0, 0.6), (1.0, 0.6), (1.0, 0.5)))
