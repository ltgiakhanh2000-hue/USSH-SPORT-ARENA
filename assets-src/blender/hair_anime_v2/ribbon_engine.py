"""Parametric Anime Hair Ribbon Engine v3.0 (Reference-Matched Silky Blade Ribbons + Hair Tie).

Upgrades inspired by the user's 3 Blender 3D Anime Hair reference sheets:
  - Thin, wide, feather-edged anime ribbon profile (width:thickness ~ 5:1-6:1, flat-concave
    underside) -> silky layered locks, ZERO sausage-tube ribbing.
  - 1024x1024 fine combed-strand anime texture in rich dark charcoal-plum (#1A1722 -> #2D273A
    sheen highlight, #110E17 roots) so every curved layer reads clearly.
  - Smooth `add_hair_tie()` helper using material slot `mat_accent` (navy #1D2F52) for ponytails.
  - Clean multi-material support (`mat_hair` + optional `mat_accent`) in `finalize_ribbon_mesh`.
"""

from __future__ import annotations

import math
from typing import Callable, List, Optional, Sequence, Tuple

import bmesh
import bpy
import numpy as np
from mathutils import Vector

from core import Base, clamp, dirv, interp, lerp, sm

# ---------------------------------------------------------------------------
# Spline & Guide Helpers
# ---------------------------------------------------------------------------

def catmull_rom(pts: Sequence[Vector], samples: int) -> List[Vector]:
    n = len(pts)
    if n < 2:
        return [p.copy() for p in pts]
    if n == 2:
        return [pts[0].lerp(pts[1], i / float(max(1, samples - 1))) for i in range(samples)]
    ext = [pts[0] * 2.0 - pts[1]] + [p.copy() for p in pts] + [pts[-1] * 2.0 - pts[-2]]
    out: List[Vector] = []
    segs = n - 1
    for i in range(samples):
        u = (i / float(max(1, samples - 1))) * segs
        k = min(segs - 1, int(u))
        t = u - k
        p0, p1, p2, p3 = ext[k], ext[k + 1], ext[k + 2], ext[k + 3]
        t2, t3 = t * t, t * t * t
        out.append(
            0.5
            * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
        )
    return out


def skull_pt(base: Base, az: float, el: float, loft: float, ear: float = 0.0) -> Vector:
    r = base.radius(az, el, ear=ear)
    return dirv(az, el) * (r + loft)


def skull_guide(
    base: Base,
    specs: Sequence[Tuple[float, float, float]],
    ear: float = 0.0,
) -> List[Vector]:
    return [skull_pt(base, az, el, loft, ear=ear) for az, el, loft in specs]


def mixed_guide(
    base: Base,
    skull_specs: Sequence[Tuple[float, float, float]],
    hang_pts: Sequence[Tuple[float, float, float]],
    ear: float = 0.0,
) -> List[Vector]:
    pts = skull_guide(base, skull_specs, ear=ear)
    pts.extend(Vector(p) for p in hang_pts)
    return pts


def _relax_spine_clearance(
    pts: List[Vector],
    base: Base,
    clearance: float,
    pin_start: int = 1,
    iters: int = 8,
) -> List[Vector]:
    n = len(pts)
    if n < 3:
        return pts
    deltas = [Vector((0.0, 0.0, 0.0)) for _ in range(n)]
    for i in range(pin_start, n):
        sd, loc, nor = base.signed_dist(pts[i], max_dist=0.09)
        if loc is not None and nor is not None and sd < clearance:
            deltas[i] = nor * (clearance - sd)

    for _ in range(iters):
        nd = [d.copy() for d in deltas]
        for i in range(pin_start, n):
            lo = max(0, i - 1)
            hi = min(n - 1, i + 1)
            nd[i] = deltas[lo] * 0.28 + deltas[i] * 0.44 + deltas[hi] * 0.28
        deltas = nd

    out = [pts[i] + deltas[i] for i in range(n)]
    for _ in range(2):
        sm_out = [p.copy() for p in out]
        for i in range(max(2, pin_start + 1), n - 1):
            sm_out[i] = out[i - 1] * 0.20 + out[i] * 0.60 + out[i + 1] * 0.20
        out = sm_out

    for i in range(pin_start, n):
        sd, loc, nor = base.signed_dist(out[i], max_dist=0.08)
        if loc is not None and nor is not None and sd < clearance * 0.94:
            out[i] = loc + nor * (clearance * 0.94)
    return out


# ---------------------------------------------------------------------------
# Color Attribute & Normal Helpers
# ---------------------------------------------------------------------------

def _get_col_layer(bm: bmesh.types.BMesh):
    layer = bm.loops.layers.color.get("Col")
    if layer is None:
        layer = bm.loops.layers.color.new("Col")
    return layer


def _orient_faces_outward(faces: List[bmesh.types.BMFace], bm: bmesh.types.BMesh) -> None:
    if faces:
        bmesh.ops.recalc_face_normals(bm, faces=faces)


# ---------------------------------------------------------------------------
# 1. Closed Hollow Scalp Cap
# ---------------------------------------------------------------------------

def build_scalp_cap(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    hairline_pts: List[Tuple[float, float]],
    thick_fn: Callable[[float, float], float],
    na: int = 44,
    nv: int = 12,
    inner_margin: float = 0.0022,
    ear_follow: float = 0.45,
    ao_crown: float = 0.90,
    ao_edge: float = 0.68,
    ao_inner: float = 0.50,
) -> List[bmesh.types.BMFace]:
    col_layer = _get_col_layer(bm)
    outer_rings, inner_rings, uv_rings, ao_o_rings, ao_i_rings = [], [], [], [], []

    def _safe_inner(az: float, el: float) -> Vector:
        p = dirv(az, el) * (base.radius(az, el, ear=ear_follow) + inner_margin)
        if el < 30.0 and abs(az) > 58.0:
            p = base.push_out(p, margin=0.0018, max_dist=0.06)
        return p

    top_in = dirv(0.0, 90.0) * (base.radius(0.0, 90.0) + inner_margin)
    top_out = top_in + Vector((0.0, 0.0, 1.0)) * thick_fn(0.0, 90.0)
    v_top_out = bm.verts.new(top_out)
    v_top_in = bm.verts.new(top_in)

    for j in range(nv):
        v_frac = j / float(nv)
        ro, ri, uvr, aor_o, aor_i = [], [], [], [], []
        for i in range(na):
            az = -180.0 + 360.0 * (i / float(na))
            zl = interp(abs(az), hairline_pts)
            r_est = max(0.095, base.radius(az, 0.0, ear=0.0))
            el_min = math.degrees(math.asin(clamp(zl / r_est, -0.82, 0.85)))
            el = lerp(el_min, 86.0, v_frac)
            p_in = _safe_inner(az, el)
            n_out = p_in.normalized()
            t_val = lerp(0.0020, thick_fn(az, el), sm(0.0, 0.30, v_frac))
            ro.append(bm.verts.new(p_in + n_out * t_val))
            ri.append(bm.verts.new(p_in))
            uvr.append(((az + 180.0) / 360.0, 0.06 + 0.88 * (1.0 - v_frac)))
            aor_o.append(lerp(ao_edge, ao_crown, sm(0.0, 0.50, v_frac)))
            aor_i.append(ao_inner)
        outer_rings.append(ro)
        inner_rings.append(ri)
        uv_rings.append(uvr)
        ao_o_rings.append(aor_o)
        ao_i_rings.append(aor_i)

    created: List[bmesh.types.BMFace] = []

    def _sf(f, uvs, aos):
        f.material_index = 0
        for lp, uv, ao in zip(f.loops, uvs, aos):
            lp[uv_layer].uv = uv
            lp[col_layer] = (ao, ao, ao, 1.0)
        f.smooth = True
        created.append(f)

    for j in range(nv - 1):
        for i in range(na):
            inext = (i + 1) % na
            u0, u1 = i / float(na), (i + 1) / float(na)
            v0, v1 = uv_rings[j][i][1], uv_rings[j + 1][i][1]
            _sf(
                bm.faces.new((outer_rings[j][i], outer_rings[j][inext], outer_rings[j + 1][inext], outer_rings[j + 1][i])),
                [(u0, v0), (u1, v0), (u1, v1), (u0, v1)],
                [ao_o_rings[j][i], ao_o_rings[j][inext], ao_o_rings[j + 1][inext], ao_o_rings[j + 1][i]],
            )
            _sf(
                bm.faces.new((inner_rings[j][inext], inner_rings[j][i], inner_rings[j + 1][i], inner_rings[j + 1][inext])),
                [(u1, v0), (u0, v0), (u0, v1), (u1, v1)],
                [ao_i_rings[j][inext], ao_i_rings[j][i], ao_i_rings[j + 1][i], ao_i_rings[j + 1][inext]],
            )

    for i in range(na):
        inext = (i + 1) % na
        u0, u1 = i / float(na), (i + 1) / float(na)
        _sf(
            bm.faces.new((outer_rings[0][inext], outer_rings[0][i], inner_rings[0][i], inner_rings[0][inext])),
            [(u1, 0.04), (u0, 0.04), (u0, 0.02), (u1, 0.02)],
            [ao_edge, ao_edge, ao_inner, ao_inner],
        )
        v_last = uv_rings[-1][i][1]
        _sf(
            bm.faces.new((outer_rings[-1][i], outer_rings[-1][inext], v_top_out)),
            [(u0, v_last), (u1, v_last), (0.5 * (u0 + u1), 0.04)],
            [ao_crown, ao_crown, ao_crown],
        )
        _sf(
            bm.faces.new((inner_rings[-1][inext], inner_rings[-1][i], v_top_in)),
            [(u1, v_last), (u0, v_last), (0.5 * (u0 + u1), 0.04)],
            [ao_inner, ao_inner, ao_inner],
        )

    _orient_faces_outward(created, bm)
    return created


# ---------------------------------------------------------------------------
# 2. Closed Inner Under-Curtain (Back/Side & Bang Backing)
# ---------------------------------------------------------------------------

def add_under_curtain(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    az_lo: float,
    az_hi: float,
    z_top: float,
    hem_z_fn: Callable[[float], float],
    hang_out_fn: Callable[[float, float], float],
    thickness: float = 0.010,
    na: int = 28,
    nv: int = 12,
    clearance: float = 0.0045,
    ear_follow: float = 0.65,
    ao_top: float = 0.80,
    ao_bot: float = 0.64,
    ao_in: float = 0.50,
    loft_bump: float = 0.0,
) -> List[bmesh.types.BMFace]:
    col_layer = _get_col_layer(bm)
    cols_pts, cols_nrm = [], []

    for ia in range(na):
        ua = ia / float(max(1, na - 1))
        az = lerp(az_lo, az_hi, ua)
        az_w = ((az + 180.0) % 360.0) - 180.0
        zh = hem_z_fn(az_w)
        r_est = base.radius(az_w, 0.0, ear=ear_follow)
        el_top = math.degrees(math.asin(clamp(z_top / max(0.095, r_est), -0.75, 0.85)))
        el_attach = -12.0 if abs(az_w) > 105.0 else (-4.0 if abs(az_w) > 55.0 else 4.0)
        z_attach = base.radius(az_w, el_attach, ear=ear_follow) * math.sin(math.radians(el_attach))

        raw_pts: List[Vector] = []
        if zh >= z_attach:
            el_hem = math.degrees(math.asin(clamp(zh / max(0.095, r_est), -0.70, 0.82)))
            for k in range(nv):
                tk = k / float(max(1, nv - 1))
                el = lerp(el_top, el_hem, tk)
                r = base.radius(az_w, el, ear=ear_follow) + clearance + thickness * 0.55 + loft_bump * math.sin(math.pi * tk)
                raw_pts.append(dirv(az_w, el) * r)
            pts = raw_pts
        else:
            n_skull = max(4, nv // 2)
            for k in range(n_skull):
                tk = k / float(max(1, n_skull - 1))
                el = lerp(el_top, el_attach, tk)
                r = base.radius(az_w, el, ear=ear_follow) + clearance + thickness * 0.55
                raw_pts.append(dirv(az_w, el) * r)
            p_att = raw_pts[-1]
            out_h = Vector((p_att.x, p_att.y, 0.0))
            out_h = out_h.normalized() if out_h.length > 1e-6 else Vector((0.0, 1.0, 0.0))
            n_hang = 6
            for k in range(1, n_hang + 1):
                tk = k / float(n_hang)
                zz = lerp(z_attach, zh, tk)
                dz = max(0.0, z_attach - zz)
                raw_pts.append(Vector((p_att.x, p_att.y, zz)) + out_h * hang_out_fn(az_w, dz))
            pts = _relax_spine_clearance(catmull_rom(raw_pts, nv), base, clearance=clearance + thickness * 0.55, pin_start=1, iters=7)

        nrms: List[Vector] = []
        for k, p in enumerate(pts):
            tg = (pts[min(nv - 1, k + 1)] - pts[max(0, k - 1)]).normalized()
            radial = p.normalized() if p.z > -0.04 else Vector((p.x, p.y, 0.0)).normalized()
            radial = radial - tg * radial.dot(tg)
            nrms.append(radial.normalized() if radial.length > 1e-6 else Vector((0.0, 1.0, 0.0)))
        cols_pts.append(pts)
        cols_nrm.append(nrms)

    for _ in range(2):
        new_cols = [[p.copy() for p in col] for col in cols_pts]
        for ia in range(1, na - 1):
            for k in range(1, nv):
                avg = (cols_pts[ia - 1][k] + cols_pts[ia + 1][k] + cols_pts[ia][k]) / 3.0
                new_cols[ia][k] = base.push_out(cols_pts[ia][k].lerp(avg, 0.35), margin=clearance + thickness * 0.52)
        cols_pts = new_cols

    outer, inner, uvs, ao_o_grid = [], [], [], []
    for ia in range(na):
        ua = ia / float(max(1, na - 1))
        ew = sm(0.0, 0.09, min(ua, 1.0 - ua))
        ro, ri, uvr, aor = [], [], [], []
        for k in range(nv):
            vv = k / float(max(1, nv - 1))
            t_loc = thickness * (0.45 + 0.55 * ew) * lerp(0.55, 1.0, sm(0.0, 0.14, vv)) * lerp(1.0, 0.35, sm(0.76, 1.0, vv))
            p, n = cols_pts[ia][k], cols_nrm[ia][k]
            ro.append(bm.verts.new(p + n * (t_loc * 0.5)))
            ri.append(bm.verts.new(p - n * (t_loc * 0.5)))
            uvr.append((ua, vv))
            aor.append(lerp(ao_top, ao_bot, vv))
        outer.append(ro)
        inner.append(ri)
        uvs.append(uvr)
        ao_o_grid.append(aor)

    created: List[bmesh.types.BMFace] = []

    def _sf(f, fuvs, faos):
        f.material_index = 0
        for lp, uv, ao in zip(f.loops, fuvs, faos):
            lp[uv_layer].uv = uv
            lp[col_layer] = (ao, ao, ao, 1.0)
        f.smooth = True
        created.append(f)

    for ia in range(na - 1):
        for k in range(nv - 1):
            _sf(
                bm.faces.new((outer[ia][k], outer[ia + 1][k], outer[ia + 1][k + 1], outer[ia][k + 1])),
                [uvs[ia][k], uvs[ia + 1][k], uvs[ia + 1][k + 1], uvs[ia][k + 1]],
                [ao_o_grid[ia][k], ao_o_grid[ia + 1][k], ao_o_grid[ia + 1][k + 1], ao_o_grid[ia][k + 1]],
            )
            _sf(
                bm.faces.new((inner[ia + 1][k], inner[ia][k], inner[ia][k + 1], inner[ia + 1][k + 1])),
                [uvs[ia + 1][k], uvs[ia][k], uvs[ia][k + 1], uvs[ia + 1][k + 1]],
                [ao_in] * 4,
            )
    for ia in range(na - 1):
        _sf(bm.faces.new((outer[ia + 1][0], outer[ia][0], inner[ia][0], inner[ia + 1][0])), [uvs[ia + 1][0], uvs[ia][0], uvs[ia][0], uvs[ia + 1][0]], [ao_top, ao_top, ao_in, ao_in])
        _sf(bm.faces.new((outer[ia][-1], outer[ia + 1][-1], inner[ia + 1][-1], inner[ia][-1])), [uvs[ia][-1], uvs[ia + 1][-1], uvs[ia + 1][-1], uvs[ia][-1]], [ao_bot, ao_bot, ao_in, ao_in])
    for k in range(nv - 1):
        _sf(bm.faces.new((outer[0][k + 1], outer[0][k], inner[0][k], inner[0][k + 1])), [uvs[0][k + 1], uvs[0][k], uvs[0][k], uvs[0][k + 1]], [ao_bot, ao_bot, ao_in, ao_in])
        _sf(bm.faces.new((outer[-1][k], outer[-1][k + 1], inner[-1][k + 1], inner[-1][k])), [uvs[-1][k], uvs[-1][k + 1], uvs[-1][k + 1], uvs[-1][k]], [ao_bot, ao_bot, ao_in, ao_in])

    _orient_faces_outward(created, bm)
    return created


# ---------------------------------------------------------------------------
# 3. Thin Flat-Curved Silky Anime Ribbon Blade (8-vert crescent, 5:1-6:1 aspect)
# ---------------------------------------------------------------------------

def _crescent_profile(crest: float = 0.14, cup: float = 0.16) -> List[Tuple[float, float, float]]:
    """Sleek blade-like anime lock profile: feathered side wings + flat-concave underside."""
    return [
        (0.00, 0.90 + crest, 1.00),                     # 0: clean top anime ridge crest
        (0.56, 0.50 - cup * 0.20, 0.96),                # 1: right silky slope
        (1.00, -0.04 - cup * 0.55, 0.84),               # 2: right feathered edge wing
        (0.54, -0.32 - cup * 0.15, 0.68),               # 3: right concave underside
        (0.00, -0.36, 0.64),                            # 4: bottom center
        (-0.54, -0.32 - cup * 0.15, 0.68),              # 5: left concave underside
        (-1.00, -0.04 - cup * 0.55, 0.84),              # 6: left feathered edge wing
        (-0.56, 0.50 - cup * 0.20, 0.96),               # 7: left silky slope
    ]


def add_anime_ribbon(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    guide_pts: Sequence[Vector],
    width: float,
    thickness: float,
    samples: int = 16,
    root_w: float = 0.78,
    taper_start: float = 0.48,
    tip_w: float = 0.05,
    taper_pow: float = 1.15,
    root_th: float = 0.72,
    tip_th: float = 0.22,
    crest: float = 0.14,
    cup: float = 0.16,
    mid_swell: float = 0.08,
    tip_ext: float = 0.005,
    clearance: float = 0.0032,
    use_clearance: bool = True,
    roll_deg: float = 0.0,
    roll_fn: Optional[Callable[[float], float]] = None,
    out_hint: Optional[Vector] = None,
    ao_scale: float = 1.0,
    flip_x: bool = False,
) -> List[bmesh.types.BMFace]:
    col_layer = _get_col_layer(bm)
    pts = [Vector((-p.x, p.y, p.z)) if flip_x else p.copy() for p in guide_pts]
    spine = catmull_rom(pts, samples)

    if use_clearance:
        spine = _relax_spine_clearance(spine, base, clearance=clearance + thickness * 0.42, pin_start=1, iters=8)

    prof = _crescent_profile(crest=crest, cup=cup)
    K = len(prof)
    rings, uv_rings, ao_rings = [], [], []

    prev_N: Optional[Vector] = None
    prev_B: Optional[Vector] = None

    for idx, c in enumerate(spine):
        t = idx / float(max(1, samples - 1))
        tg = (spine[min(samples - 1, idx + 1)] - spine[max(0, idx - 1)]).normalized()
        if tg.length < 1e-6:
            tg = Vector((0.0, 0.0, -1.0))

        if out_hint is not None:
            n_ref = out_hint.normalized()
        else:
            if c.z > -0.05:
                n_ref = c.normalized() if c.length > 1e-6 else Vector((0.0, -1.0, 0.0))
            else:
                h_ref = Vector((c.x, c.y, 0.0))
                h_ref = h_ref.normalized() if h_ref.length > 1e-6 else Vector((0.0, 1.0, 0.0))
                n_ref = c.normalized().lerp(h_ref, sm(-0.05, -0.14, c.z)).normalized()

        N = n_ref - tg * n_ref.dot(tg)
        if N.length < 1e-5:
            N = prev_N if prev_N is not None else Vector((0.0, -1.0, 0.0))
        N.normalize()
        if prev_N is not None:
            bl = prev_N * 0.50 + N * 0.50
            bl -= tg * bl.dot(tg)
            if bl.length > 1e-5:
                N = bl.normalized()

        B = tg.cross(N).normalized()
        if prev_B is not None and B.dot(prev_B) < 0.0:
            B = -B
        prev_N, prev_B = N, B

        ang_deg = roll_fn(t) if roll_fn is not None else (roll_deg * sm(0.0, 1.0, t))
        if flip_x:
            ang_deg = -ang_deg
        if abs(ang_deg) > 1e-4:
            rad = math.radians(ang_deg)
            ca, sa = math.cos(rad), math.sin(rad)
            B, N = B * ca + N * sa, -B * sa + N * ca

        g_in = lerp(root_w, 1.0, sm(0.0, 0.16, t))
        swell = 1.0 + mid_swell * math.sin(math.pi * clamp(t / max(0.2, taper_start + 0.15)))
        if t <= taper_start:
            w_env = g_in * swell
        else:
            u_tap = (t - taper_start) / max(1e-5, 1.0 - taper_start)
            leaf = math.pow(max(0.0, 1.0 - math.pow(u_tap, 1.38)), taper_pow)
            w_env = lerp(tip_w, g_in * swell, leaf)

        th_env = lerp(root_th, 1.0, sm(0.0, 0.18, t)) * lerp(1.0, tip_th, sm(taper_start * 0.85, 1.0, t) ** 1.1)
        half_w = max(0.0010, width * 0.5 * w_env)
        half_t = max(0.0008, thickness * 0.5 * th_env)

        root_ao = lerp(0.76, 1.0, sm(0.0, 0.18, t)) * ao_scale
        ring, uvr, aor = [], [], []
        for x_s, y_s, ao_m in prof:
            p_v = c + B * (x_s * half_w) + N * (y_s * half_t)
            if use_clearance and idx > 0 and p_v.z < 0.055:
                p_v = base.push_out(p_v, margin=0.0016, max_dist=0.05)
            ring.append(bm.verts.new(p_v))
            uvr.append((0.5 + 0.44 * x_s, t))
            aor.append(clamp(ao_m * root_ao, 0.48, 1.0))
        rings.append(ring)
        uv_rings.append(uvr)
        ao_rings.append(aor)

    created: List[bmesh.types.BMFace] = []

    def _sf(f, fuvs, faos):
        f.material_index = 0
        for lp, uv, ao in zip(f.loops, fuvs, faos):
            lp[uv_layer].uv = uv
            lp[col_layer] = (ao, ao, ao, 1.0)
        f.smooth = True
        created.append(f)

    for i in range(samples - 1):
        ra, rb = rings[i], rings[i + 1]
        ua, ub = uv_rings[i], uv_rings[i + 1]
        aa, ab = ao_rings[i], ao_rings[i + 1]
        for k in range(K):
            kn = (k + 1) % K
            _sf(bm.faces.new((ra[kn], ra[k], rb[k], rb[kn])), [ua[kn], ua[k], ub[k], ub[kn]], [aa[kn], aa[k], ab[k], ab[kn]])

    t_root = (spine[1] - spine[0]).normalized()
    v_root = bm.verts.new(spine[0] - t_root * min(0.003, thickness * 0.30))
    for k in range(K):
        kn = (k + 1) % K
        _sf(bm.faces.new((rings[0][k], rings[0][kn], v_root)), [uv_rings[0][k], uv_rings[0][kn], (0.5, 0.0)], [ao_rings[0][k], ao_rings[0][kn], 0.68 * ao_scale])

    t_end = (spine[-1] - spine[-2]).normalized()
    v_tip = bm.verts.new(spine[-1] + t_end * tip_ext)
    lr, lu, la = rings[-1], uv_rings[-1], ao_rings[-1]
    for k in range(K):
        kn = (k + 1) % K
        _sf(bm.faces.new((lr[kn], lr[k], v_tip)), [lu[kn], lu[k], (0.5, 1.0)], [la[kn], la[k], clamp(0.90 * ao_scale, 0.50, 1.0)])

    _orient_faces_outward(created, bm)
    return created


def add_mirrored_ribbon(bm, uv_layer, base, guide_pts, width, thickness, **kw) -> None:
    add_anime_ribbon(bm, uv_layer, base, guide_pts, width, thickness, flip_x=False, **kw)
    add_anime_ribbon(bm, uv_layer, base, guide_pts, width, thickness, flip_x=True, **kw)


# ---------------------------------------------------------------------------
# 4. Hair Tie (mat_accent, material_index=1) & Ponytail Bundle Helper
# ---------------------------------------------------------------------------

def add_hair_tie(
    bm: bmesh.types.BMesh,
    uv_layer,
    center: Vector,
    axis_dir: Vector,
    radius: float = 0.025,
    tube_r: float = 0.0072,
    segs_maj: int = 20,
    segs_min: int = 8,
    mat_index: int = 1,
) -> List[bmesh.types.BMFace]:
    col_layer = _get_col_layer(bm)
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
    created: List[bmesh.types.BMFace] = []
    for i in range(segs_maj):
        in_ = (i + 1) % segs_maj
        for j in range(segs_min):
            jn = (j + 1) % segs_min
            f = bm.faces.new((rings[i][j], rings[in_][j], rings[in_][jn], rings[i][jn]))
            f.material_index = mat_index
            f.smooth = True
            for lp in f.loops:
                lp[uv_layer].uv = (i / float(segs_maj), j / float(segs_min))
                lp[col_layer] = (1.0, 1.0, 1.0, 1.0)
            created.append(f)
    _orient_faces_outward(created, bm)
    return created


def add_ponytail_bundle(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    anchor: Vector,
    axis_dir: Vector,
    length: float = 0.29,
    bulge: float = 0.044,
    back_arch: float = 0.095,
    tie_radius: float = 0.024,
) -> List[bmesh.types.BMFace]:
    """Sculpted high ponytail matching Ref Image 3: smooth core + 7 layered ribbons + accent tie."""
    d = axis_dir.normalized()
    # 1. Hair tie wrapping ponytail base
    tie_faces = add_hair_tie(bm, uv_layer, anchor + d * 0.008, d, radius=tie_radius, tube_r=0.0075)

    # 2. Inner cohesive volume core (zero daylight gap inside ponytail)
    core_pts = [
        anchor - d * 0.012,
        anchor + Vector((0.0, back_arch * 0.45, 0.024)),
        anchor + Vector((0.0, back_arch * 0.90, -length * 0.20)),
        anchor + Vector((0.0, back_arch * 0.95, -length * 0.56)),
        anchor + Vector((0.0, back_arch * 0.80, -length * 0.90)),
        anchor + Vector((0.0, back_arch * 0.62, -length)),
    ]
    add_anime_ribbon(
        bm, uv_layer, base, core_pts,
        width=bulge * 1.45, thickness=bulge * 0.72, samples=16,
        root_w=0.45, taper_start=0.52, tip_w=0.14, crest=0.16, cup=0.08,
        mid_swell=0.22, out_hint=Vector((0.0, 1.0, 0.2)), clearance=0.005, ao_scale=0.86,
    )

    # 3. 7 silky overlapping curved outer ribbons fanning smoothly around the core
    offsets = [
        # (x_spread, y_back_add, len_scale, width, roll_deg, z_arc)
        (0.000, 0.022, 1.03, 0.050, 0.0, 0.036),
        (0.024, 0.015, 0.99, 0.048, -16.0, 0.030),
        (-0.024, 0.015, 0.99, 0.048, 16.0, 0.030),
        (0.042, 0.000, 0.92, 0.044, -30.0, 0.022),
        (-0.042, 0.000, 0.92, 0.044, 30.0, 0.022),
        (0.018, -0.014, 0.86, 0.042, -10.0, 0.018),
        (-0.018, -0.014, 0.86, 0.042, 10.0, 0.018),
    ]
    for xs, yb, ls, w, rl, za in offsets:
        L = length * ls
        pts = [
            anchor - d * 0.008 + Vector((xs * 0.22, 0.0, 0.0)),
            anchor + Vector((xs * 0.78, back_arch * 0.50 + yb * 0.65, za)),
            anchor + Vector((xs * 1.18, back_arch * 0.96 + yb, -L * 0.18)),
            anchor + Vector((xs * 1.22, back_arch * 1.05 + yb * 0.85, -L * 0.54)),
            anchor + Vector((xs * 0.96, back_arch * 0.84 + yb * 0.55, -L * 0.86)),
            anchor + Vector((xs * 0.62, back_arch * 0.66 + yb * 0.40, -L)),
        ]
        add_anime_ribbon(
            bm, uv_layer, base, pts,
            width=w, thickness=0.010, samples=16,
            root_w=0.46, taper_start=0.58, tip_w=0.14, crest=0.09, cup=0.10,
            mid_swell=0.22, roll_deg=rl, out_hint=Vector((xs * 4.0, 1.0, 0.15)),
            clearance=0.0055, ao_scale=1.0,
        )
    return tie_faces


# ---------------------------------------------------------------------------
# 5. Packed 1024x1024 Silky Combed-Strand Anime Textures & Materials
# ---------------------------------------------------------------------------

def generate_anime_hair_textures(
    tex_size: int = 1024,
) -> Tuple[bpy.types.Image, bpy.types.Image, bpy.types.Image]:
    """Fine combed silky anime hair textures inspired by the 3 reference sheets.

    Rich dark charcoal-plum (#1A1722 -> #2D273A sheen) so layered locks read sharply!
    """
    alb = bpy.data.images.get("tex_anime_hair_albedo")
    nrm = bpy.data.images.get("tex_anime_hair_normal")
    rgh = bpy.data.images.get("tex_anime_hair_roughness")
    if alb and nrm and rgh:
        return alb, nrm, rgh

    w = h = tex_size
    u = np.linspace(0.0, 1.0, w, endpoint=False, dtype=np.float32)
    v = np.linspace(0.0, 1.0, h, endpoint=False, dtype=np.float32)
    uu, vv = np.meshgrid(u, v)

    # Multi-scale silky combed lines along V (crisp yet clean, ZERO noisy fuzz)
    rng = np.random.default_rng(73)
    strand = np.zeros((h, w), dtype=np.float32)
    for freq, amp in ((9.0, 0.28), (19.0, 0.26), (33.0, 0.18), (57.0, 0.11), (89.0, 0.06)):
        ph = float(rng.uniform(0.0, 2.0 * math.pi))
        wob = 0.008 * np.sin(2.0 * math.pi * vv + ph * 0.4)
        strand += amp * np.cos(2.0 * math.pi * (uu + wob) * freq + ph)
    strand = (strand - strand.min()) / max(1e-5, float(strand.max() - strand.min()))

    # Subtle edge darkening across ribbon width to separate overlapping curved locks cleanly
    edge_dist = np.abs(uu - 0.5) * 2.0
    edge_ao = 1.0 - 0.09 * (edge_dist ** 2.3)

    # Rich dark charcoal-plum base (#14121B root -> #221E2D mid -> #17141F tip)
    root_dark = 0.72 + 0.28 * np.clip(vv / 0.18, 0.0, 1.0)
    tip_dark = 1.0 - 0.14 * np.clip((vv - 0.74) / 0.26, 0.0, 1.0)

    # Silky broad anime highlight sheen band around v = 0.36 (cool soft lavender-charcoal)
    ring_wave = 0.012 * np.sin(2.0 * math.pi * uu * 4.0)
    ring_pos = (vv - (0.36 + ring_wave)) / 0.15
    sheen_band = np.exp(-(ring_pos * ring_pos)) * (0.68 + 0.32 * strand) * (1.0 - 0.24 * edge_dist ** 1.9)

    base_val = (0.095 + 0.036 * strand) * root_dark * tip_dark * edge_ao
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, 0] = np.clip(base_val * 0.98 + 0.068 * sheen_band, 0.035, 0.28)
    rgba[:, :, 1] = np.clip(base_val * 0.88 + 0.058 * sheen_band, 0.030, 0.26)
    rgba[:, :, 2] = np.clip(base_val * 1.18 + 0.092 * sheen_band, 0.044, 0.34)

    alb = bpy.data.images.new("tex_anime_hair_albedo", width=w, height=h, alpha=False)
    alb.colorspace_settings.name = "sRGB"
    alb.pixels.foreach_set(np.ascontiguousarray(rgba).ravel())
    alb.pack()

    # Crisp silky longitudinal strand normal map
    du = np.roll(strand, -1, axis=1) - np.roll(strand, 1, axis=1)
    dv = np.roll(strand, -1, axis=0) - np.roll(strand, 1, axis=0)
    strength = 1.90
    nx = -du * strength
    ny = -dv * (strength * 0.10)
    nz = np.ones_like(nx)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    n_rgba = np.ones((h, w, 4), dtype=np.float32)
    n_rgba[:, :, 0] = 0.5 + 0.5 * (nx / nlen)
    n_rgba[:, :, 1] = 0.5 + 0.5 * (ny / nlen)
    n_rgba[:, :, 2] = 0.5 + 0.5 * (nz / nlen)

    nrm = bpy.data.images.new("tex_anime_hair_normal", width=w, height=h, alpha=False)
    nrm.colorspace_settings.name = "Non-Color"
    nrm.pixels.foreach_set(np.ascontiguousarray(n_rgba).ravel())
    nrm.pack()

    rough = np.clip(0.49 - 0.14 * sheen_band - 0.05 * strand, 0.32, 0.56)
    r_rgba = np.ones((h, w, 4), dtype=np.float32)
    r_rgba[:, :, 0] = rough
    r_rgba[:, :, 1] = rough
    r_rgba[:, :, 2] = rough

    rgh = bpy.data.images.new("tex_anime_hair_roughness", width=w, height=h, alpha=False)
    rgh.colorspace_settings.name = "Non-Color"
    rgh.pixels.foreach_set(np.ascontiguousarray(r_rgba).ravel())
    rgh.pack()

    return alb, nrm, rgh


def create_anime_hair_material(name: str = "mat_hair") -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    if hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = False

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    alb_img, nrm_img, rgh_img = generate_anime_hair_textures()

    t_alb = nt.nodes.new("ShaderNodeTexImage")
    t_alb.image = alb_img
    t_alb.location = (-380, 220)

    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Col"
    vcol.location = (-380, 0)

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.location = (-80, 160)
    nt.links.new(t_alb.outputs["Color"], mix.inputs[6])
    nt.links.new(vcol.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

    t_rgh = nt.nodes.new("ShaderNodeTexImage")
    t_rgh.image = rgh_img
    t_rgh.location = (-380, -220)
    nt.links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    t_nrm = nt.nodes.new("ShaderNodeTexImage")
    t_nrm.image = nrm_img
    t_nrm.location = (-440, -460)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.24
    nm.location = (-120, -460)
    nt.links.new(t_nrm.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.28
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    return mat


def create_accent_material(name: str = "mat_accent") -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        # Clean USSH navy hairband (#1D2F52 linear approx)
        bsdf.inputs["Base Color"].default_value = (0.015, 0.036, 0.115, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.56
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.24
    return mat


def finalize_ribbon_mesh(
    obj_name: str,
    bm: bmesh.types.BMesh,
    base: Base,
    mat_name: str = "mat_hair",
) -> Tuple[bpy.types.Object, dict]:
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.edges.ensure_lookup_table()
    bm.verts.ensure_lookup_table()

    uses_accent = any(f.material_index == 1 for f in bm.faces)
    nonmanifold = sum(1 for e in bm.edges if not e.is_manifold)
    open_edges = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    tris = sum(max(0, len(f.verts) - 2) for f in bm.faces)

    min_sd = 999.0
    clip_count = 0
    for v in bm.verts:
        if v.co.z < 0.04:
            sd, _, _ = base.signed_dist(v.co, max_dist=0.05)
            if sd < min_sd:
                min_sd = sd
            if sd < -0.0005:
                clip_count += 1

    me = bpy.data.meshes.new(obj_name)
    bm.to_mesh(me)
    bm.free()

    for p in me.polygons:
        p.use_smooth = True

    if "UVMap" in me.uv_layers:
        me.uv_layers["UVMap"].active = True
        me.uv_layers["UVMap"].active_render = True
    if "Col" in me.color_attributes:
        me.color_attributes.active_color_name = "Col"
        me.color_attributes.render_color_index = list(me.color_attributes.keys()).index("Col")

    me.materials.clear()
    me.materials.append(create_anime_hair_material(mat_name))
    if uses_accent:
        me.materials.append(create_accent_material("mat_accent"))

    obj = bpy.data.objects.new(obj_name, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.matrix_world.translation = base.O.copy()

    stats = {
        "tris": tris,
        "verts": len(me.vertices),
        "nonmanifold": nonmanifold,
        "open_edges": open_edges,
        "min_clearance_mm": round(min_sd * 1000.0, 2) if min_sd < 900 else 999.0,
        "clipped_verts": clip_count,
        "materials": [m.name for m in me.materials],
    }
    return obj, stats
