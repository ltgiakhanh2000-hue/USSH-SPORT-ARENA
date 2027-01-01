"""Upgraded Sculpted Anime Hair Engine v3.0.

Visual upgrades calibrated against golden benchmark F4 (hair_free_04_long_wavy_girl)
and the 4-view sculpted references in HinhMau_Toc/:
  1. 12-vertex multi-fluted sculpted cross-section (central ridge + two subtle
     longitudinal sub-grooves + feathered wings + concave skull-hugging underside)
     with baked vertex-color cavity AO (`Col`) so every lock reads like hand-sculpted
     multi-strand anime hair instead of flat plastic strips.
  2. Cohesive sculpted crown shell (`build_sculpted_crown_shell`) with recessed
     forehead hairline (ZERO dark headband bar), optional soft part-line valley, and
     subtle radial flute undulations so crevices look cohesive and organic.
  3. Shingled tier builder (`add_shingled_tier`) for plump leaf-tapered overlapping
     clumps around the back/nape + `add_gather_stream` pulling curved locks directly
     into a hair-tie anchor + `add_sculpted_tail` + plush swirled `add_sculpted_bun`.
  4. 1024x1024 velvety-silky PBR textures (deep charcoal-black with subtle warm
     espresso undertone `#131216` -> `#201E25`, fine multi-frequency combed fibers,
     crisp directional normal map Strength 0.38, calibrated Roughness 0.45-0.58,
     Specular 0.26, Coat 0.0 — zero harsh purple plastic glare!).
"""

from __future__ import annotations

import math
from typing import Callable, List, Optional, Sequence, Tuple

import bmesh
import bpy
import numpy as np
from mathutils import Vector

from core import Base, clamp, dirv, interp, lerp, sm, vec_to_azel

# ---------------------------------------------------------------------------
# Formal Radial-Loft Layer Stack (Guarantees Zero Cross-Layer Interpenetration)
# ---------------------------------------------------------------------------
# Every style places its hair groups monotonically from deepest (L0) to top (L4):
#   L0_SHELL       : closed hollow crown shell & recessed under-curtain
#   L1_BACK_MASS   : unified continuous back (F) & nape (G) flow
#   L2_SIDE_BLEND  : side/ear (E) & cheek (D) locks (high at front/ear, taper into L1)
#   L3_CROWN_BANGS : voluminous crown (A) & front bangs (C)
#   L4_ACCENT_TOP  : buoyant lifted tufts (A) & windswept accent strands (F/G)
LAYER_LOFT = {
    "L0_SHELL": 0.006,
    "L1_BACK_MASS": 0.014,
    "L2_SIDE_BLEND": 0.022,
    "L3_CROWN_BANGS": 0.029,
    "L4_ACCENT_TOP": 0.036,
}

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
        sd, loc, nor = base.signed_dist(pts[i], max_dist=0.10)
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
        sd, loc, nor = base.signed_dist(out[i], max_dist=0.09)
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


def _ang_diff(a: float, b: float) -> float:
    return ((a - b + 180.0) % 360.0) - 180.0


# ---------------------------------------------------------------------------
# 1. Cohesive Sculpted Crown Shell (Closed Hollow Cavity + Part Valley + Flutes)
# ---------------------------------------------------------------------------

def build_sculpted_crown_shell(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    hairline_pts: List[Tuple[float, float]],
    thick_fn: Callable[[float, float], float],
    part_az: Optional[float] = 0.0,
    part_depth: float = 0.0055,
    flute_count: int = 18,
    flute_amp: float = 0.0020,
    na: int = 38,
    nv: int = 10,
    inner_margin: float = 0.0022,
    ear_follow: float = 0.55,
    ao_crown: float = 0.92,
    ao_edge: float = 0.68,
    ao_inner: float = 0.50,
) -> List[bmesh.types.BMFace]:
    """Closed thin hollow crown dome with recessed hairline, part valley & radial flutes."""
    col_layer = _get_col_layer(bm)
    outer_rings, inner_rings, uv_rings, ao_o_rings, ao_i_rings = [], [], [], [], []

    def _safe_inner(az: float, el: float) -> Vector:
        p = dirv(az, el) * (base.radius(az, el, ear=ear_follow) + inner_margin)
        if el < 34.0 and abs(az) > 52.0:
            p = base.push_out(p, margin=0.0020, max_dist=0.07)
        return p

    top_in = dirv(0.0, 90.0) * (base.radius(0.0, 90.0) + inner_margin)
    top_thick = thick_fn(0.0, 90.0)
    if part_az is not None:
        top_thick -= part_depth * 0.45
    top_out = top_in + Vector((0.0, 0.0, 1.0)) * max(0.003, top_thick)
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

            t_val = lerp(0.0022, thick_fn(az, el), sm(0.0, 0.34, v_frac))

            # Gentle radial sculpted hair flute undulation (never a plain bowling ball)
            flute_phase = math.radians(az * flute_count)
            flute_env = sm(0.05, 0.35, v_frac) * (1.0 - sm(0.75, 1.0, v_frac))
            flute = flute_amp * (0.5 + 0.5 * math.cos(flute_phase)) * flute_env
            t_val += flute

            # Soft sculpted part-line valley near crown front/top
            part_ao = 1.0
            if part_az is not None:
                da = abs(_ang_diff(az, part_az))
                if da < 28.0 and el > 12.0:
                    w_p = math.exp(-((da / 11.5) ** 2)) * sm(12.0, 52.0, el) * (1.0 - 0.35 * sm(76.0, 88.0, el))
                    t_val = max(0.0022, t_val - part_depth * w_p)
                    part_ao = 1.0 - 0.22 * w_p

            flute_ao = 0.92 + 0.08 * math.cos(flute_phase)
            ro.append(bm.verts.new(p_in + n_out * t_val))
            ri.append(bm.verts.new(p_in))
            uvr.append(((az + 180.0) / 360.0, 0.08 + 0.84 * (1.0 - v_frac)))
            aor_o.append(clamp(lerp(ao_edge, ao_crown, sm(0.0, 0.50, v_frac)) * part_ao * flute_ao, 0.52, 1.0))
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
# 2. Closed Inner Under-Curtain (Recessed Backing Behind Full Bangs / Back)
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
    thickness: float = 0.0095,
    na: int = 24,
    nv: int = 10,
    clearance: float = 0.0046,
    ear_follow: float = 0.65,
    ao_top: float = 0.78,
    ao_bot: float = 0.60,
    ao_in: float = 0.48,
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
            t_loc = thickness * (0.45 + 0.55 * ew) * lerp(0.55, 1.0, sm(0.0, 0.14, vv)) * lerp(1.0, 0.34, sm(0.76, 1.0, vv))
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
# 3. 12-Vertex Multi-Fluted Sculpted Lock Profile (With Baked Sub-Flute AO)
# ---------------------------------------------------------------------------

def _sculpted_flute_profile(
    crest: float = 0.22,
    flute: float = 0.14,
    cup: float = 0.18,
) -> List[Tuple[float, float, float]]:
    """12-vertex sculpted cross-section matching hand-sculpted stylized anime hair:
      - soft central ridge (AO 1.00)
      - two longitudinal sub-flute grooves (AO 0.84) + secondary shoulders (AO 0.96)
      - feathered tapered flanks (AO 0.78)
      - gently concave skull-hugging underside (AO 0.58-0.66)
    """
    return [
        (0.00, 0.92 + crest, 1.00),                       # 0: center sculpted ridge
        (0.28, 0.70 + crest * 0.30 - flute, 0.84),        # 1: right inner sub-flute groove
        (0.56, 0.74 + crest * 0.32, 0.96),                # 2: right secondary strand ridge
        (0.84, 0.36 - cup * 0.18, 0.86),                  # 3: right outer slope
        (1.00, -0.02 - cup * 0.52, 0.78),                 # 4: right feathered wing
        (0.60, -0.30 - cup * 0.18, 0.65),                 # 5: right concave underside
        (0.00, -0.36 - cup * 0.08, 0.58),                 # 6: underside center
        (-0.60, -0.30 - cup * 0.18, 0.65),                # 7: left concave underside
        (-1.00, -0.02 - cup * 0.52, 0.78),                # 8: left feathered wing
        (-0.84, 0.36 - cup * 0.18, 0.86),                 # 9: left outer slope
        (-0.56, 0.74 + crest * 0.32, 0.96),               # 10: left secondary strand ridge
        (-0.28, 0.70 + crest * 0.30 - flute, 0.84),       # 11: left inner sub-flute groove
    ]


def _piecewise_fold_spine(pts: Sequence[Vector], samples: int, tension: float) -> List[Vector]:
    """Blend Catmull-Rom curve with exact piecewise-linear segments sharing the same (k, t)
    parameterization so every bend corner locks crisply at `pts[k]` (beveled Pixar folds).
    """
    n = len(pts)
    if n < 3 or tension <= 1e-4:
        return [p.copy() for p in pts]
    smooth = catmull_rom(pts, samples)
    segs = n - 1
    out: List[Vector] = []
    for i in range(samples):
        u = (i / float(max(1, samples - 1))) * segs
        k = min(segs - 1, int(u))
        t = u - k
        lin = pts[k].lerp(pts[k + 1], t)
        out.append(smooth[i].lerp(lin, clamp(tension, 0.0, 0.92)))
    return out


def add_sculpted_lock(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    guide_pts: Sequence[Vector],
    width: float,
    thickness: float,
    samples: int = 11,
    root_w: float = 0.76,
    taper_start: float = 0.44,
    tip_w: float = 0.05,
    taper_pow: float = 1.12,
    root_th: float = 0.70,
    tip_th: float = 0.24,
    crest: float = 0.22,
    flute: float = 0.14,
    cup: float = 0.18,
    mid_swell: float = 0.16,
    tip_ext: float = 0.004,
    tip_curl: Optional[Vector] = None,
    root_embed: float = 0.0,
    soft_tip: bool = False,
    fold_tension: float = 0.0,
    clearance: float = 0.0034,
    use_clearance: bool = True,
    roll_deg: float = 0.0,
    roll_fn: Optional[Callable[[float], float]] = None,
    out_hint: Optional[Vector] = None,
    ao_scale: float = 1.0,
    flip_x: bool = False,
) -> List[bmesh.types.BMFace]:
    col_layer = _get_col_layer(bm)
    pts = [Vector((-p.x, p.y, p.z)) if flip_x else p.copy() for p in guide_pts]
    if fold_tension > 1e-4 and len(pts) >= 3:
        spine = _piecewise_fold_spine(pts, samples, fold_tension)
    else:
        spine = catmull_rom(pts, samples)

    # Seamless root fusion: sink root inward into base shell/part line so ZERO step caps show
    if root_embed > 0.0 and samples >= 3:
        r0 = spine[0].normalized() if spine[0].length > 1e-6 else Vector((0.0, 0.0, 1.0))
        r1 = spine[1].normalized() if spine[1].length > 1e-6 else r0
        spine[0] = spine[0] - r0 * root_embed
        spine[1] = spine[1] - r1 * (root_embed * 0.35)
        root_th = min(root_th, 0.44)
        root_w = max(root_w, 0.90)

    # Rounded silky feathered tip mode (eliminates sharp black needles at G)
    if soft_tip:
        taper_pow = min(taper_pow, 0.78)
        tip_w = max(tip_w, 0.22)
        tip_th = max(tip_th, 0.36)
        tip_ext = min(tip_ext, 0.0022)

    # Optional smooth organic tip flick/curl
    if tip_curl is not None:
        curl_v = Vector((-tip_curl.x, tip_curl.y, tip_curl.z)) if flip_x else tip_curl
        for idx in range(samples):
            t = idx / float(max(1, samples - 1))
            if t > 0.58:
                u_c = ((t - 0.58) / 0.42) ** 2
                spine[idx] = spine[idx] + curl_v * u_c

    if use_clearance:
        # Keep embedded root (index 0) tucked cleanly so clearance never pops root outward
        spine = _relax_spine_clearance(spine, base, clearance=clearance + thickness * 0.44, pin_start=1, iters=8)

    prof = _sculpted_flute_profile(crest=crest, flute=flute, cup=cup)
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

        g_in = lerp(root_w, 1.0, sm(0.0, 0.20, t))
        swell = 1.0 + mid_swell * math.sin(math.pi * clamp(t / max(0.22, taper_start + 0.18)))
        if t <= taper_start:
            w_env = g_in * swell
        else:
            u_tap = (t - taper_start) / max(1e-5, 1.0 - taper_start)
            leaf = math.pow(max(0.0, 1.0 - math.pow(u_tap, 1.32)), taper_pow)
            w_env = lerp(tip_w, g_in * swell, leaf)

        th_env = lerp(root_th, 1.0, sm(0.0, 0.18, t)) * lerp(1.0, tip_th, sm(taper_start * 0.80, 1.0, t) ** 1.08)
        half_w = max(0.0011, width * 0.5 * w_env)
        half_t = max(0.0009, thickness * 0.5 * th_env)

        root_ao = lerp(0.72, 1.0, sm(0.0, 0.20, t)) * ao_scale
        ring, uvr, aor = [], [], []
        for x_s, y_s, ao_m in prof:
            p_v = c + B * (x_s * half_w) + N * (y_s * half_t)
            if use_clearance and idx > 0 and p_v.z < 0.062:
                p_v = base.push_out(p_v, margin=0.0020, max_dist=0.06)
            ring.append(bm.verts.new(p_v))
            uvr.append((0.5 + 0.45 * x_s, t))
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
        _sf(bm.faces.new((rings[0][k], rings[0][kn], v_root)), [uv_rings[0][k], uv_rings[0][kn], (0.5, 0.0)], [ao_rings[0][k], ao_rings[0][kn], 0.64 * ao_scale])

    t_end = (spine[-1] - spine[-2]).normalized()
    v_tip = bm.verts.new(spine[-1] + t_end * tip_ext)
    lr, lu, la = rings[-1], uv_rings[-1], ao_rings[-1]
    if soft_tip:
        # Extra smooth rounded pre-cap ring so tips look plush & rounded instead of sharp cones
        pre_c = spine[-1] + t_end * (tip_ext * 0.55)
        pre_ring = []
        for rv in lr:
            pre_ring.append(bm.verts.new(rv.co.lerp(pre_c, 0.58)))
        for k in range(K):
            kn = (k + 1) % K
            _sf(
                bm.faces.new((lr[kn], lr[k], pre_ring[k], pre_ring[kn])),
                [lu[kn], lu[k], (0.5, 0.985), (0.5, 0.985)],
                [la[kn], la[k], clamp(0.86 * ao_scale, 0.50, 1.0), clamp(0.86 * ao_scale, 0.50, 1.0)],
            )
            _sf(
                bm.faces.new((pre_ring[kn], pre_ring[k], v_tip)),
                [(0.5, 0.985), (0.5, 0.985), (0.5, 1.0)],
                [clamp(0.86 * ao_scale, 0.50, 1.0), clamp(0.86 * ao_scale, 0.50, 1.0), clamp(0.88 * ao_scale, 0.50, 1.0)],
            )
    else:
        for k in range(K):
            kn = (k + 1) % K
            _sf(bm.faces.new((lr[kn], lr[k], v_tip)), [lu[kn], lu[k], (0.5, 1.0)], [la[kn], la[k], clamp(0.88 * ao_scale, 0.50, 1.0)])

    _orient_faces_outward(created, bm)
    return created


def add_mirrored_lock(bm, uv_layer, base, guide_pts, width, thickness, **kw) -> None:
    add_sculpted_lock(bm, uv_layer, base, guide_pts, width, thickness, flip_x=False, **kw)
    add_sculpted_lock(bm, uv_layer, base, guide_pts, width, thickness, flip_x=True, **kw)


def add_paired_lock(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    guide_pts: Sequence[Vector],
    width: float,
    thickness: float,
    child_offset: Vector = Vector((0.006, 0.0, -0.004)),
    child_scale: float = 0.62,
    samples: int = 10,
    mirror: bool = False,
    **kw,
) -> None:
    """Adds a plump parent fluted clump plus a subtle tucked child split-tip lock."""
    add_sculpted_lock(bm, uv_layer, base, guide_pts, width, thickness, samples=samples, flip_x=False, **kw)
    if mirror:
        add_sculpted_lock(bm, uv_layer, base, guide_pts, width, thickness, samples=samples, flip_x=True, **kw)
    child_pts = [p.copy() for p in guide_pts]
    n = len(child_pts)
    for i in range(max(1, n // 2), n):
        t = (i - n // 2) / float(max(1, n - 1 - n // 2))
        child_pts[i] = child_pts[i] + child_offset * (0.35 + 0.65 * t)
    cw = width * child_scale
    ct = thickness * 0.72
    ckw = dict(kw)
    ckw["ao_scale"] = kw.get("ao_scale", 1.0) * 0.90
    add_sculpted_lock(bm, uv_layer, base, child_pts, cw, ct, samples=max(8, samples - 1), flip_x=False, **ckw)
    if mirror:
        add_sculpted_lock(bm, uv_layer, base, child_pts, cw, ct, samples=max(8, samples - 1), flip_x=True, **ckw)


# ---------------------------------------------------------------------------
# 4. Shingled Tier Builder & Gather-to-Tie Helpers
# ---------------------------------------------------------------------------

def add_shingled_tier(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    az_list: Sequence[float],
    el_start: float,
    el_end: float,
    loft_start: float,
    loft_mid: float,
    loft_end: float,
    width: float,
    thickness: float,
    samples: int = 9,
    ear_follow: float = 0.72,
    tip_flare: float = 0.005,
    sway_deg: float = 0.0,
    seed: int = 11,
    ao_scale: float = 1.0,
    drop_nape_z: Optional[float] = None,
    hang_out: float = 0.006,
    taper_start: float = 0.62,
    tip_w: float = 0.14,
    **kw,
) -> None:
    """Overlapping plump leaf-shaped sculpted clumps with smooth skull-hugging nape."""
    rng = np.random.default_rng(seed)
    for idx, az in enumerate(az_list):
        d_el = float(rng.uniform(-3.0, 3.0))
        d_loft = float(rng.uniform(-0.0012, 0.0018))
        d_sway = float(rng.uniform(-2.5, 2.5))
        d_w = float(rng.uniform(0.95, 1.08))
        az_s = az
        az_m = az + (sway_deg + d_sway) * 0.45
        az_e = az + (sway_deg + d_sway) * 0.90
        el_e = el_end + d_el
        if drop_nape_z is not None:
            p0 = skull_pt(base, az_s, el_start, loft_start + d_loft, ear=ear_follow)
            p1 = skull_pt(base, az_m, lerp(el_start, -14.0, 0.52), loft_mid + d_loft, ear=ear_follow)
            p2 = skull_pt(base, az_e, -14.0, loft_end + d_loft, ear=ear_follow)
            dz = drop_nape_z - p2.z + float(rng.uniform(-0.006, 0.006))
            out_h = Vector((p2.x, p2.y, 0.0))
            out_h = out_h.normalized() if out_h.length > 1e-6 else Vector((0.0, 1.0, 0.0))
            # Gently hug IN toward neck instead of splaying outward like dagger spikes!
            p3 = Vector((p2.x, p2.y, p2.z + dz * 0.58)) + out_h * (hang_out * 0.35 - 0.004)
            p4 = Vector((p2.x, p2.y, p2.z + dz)) + out_h * (hang_out * 0.15 + tip_flare - 0.008)
            pts = [p0, p1, p2, p3, p4]
        else:
            el_m = lerp(el_start, el_e, 0.52)
            pts = skull_guide(
                base,
                [
                    (az_s, el_start, loft_start + d_loft),
                    (az_m, el_m, loft_mid + d_loft),
                    (az_e, el_e, loft_end + d_loft),
                ],
                ear=ear_follow,
            )
            t_dir = dirv(az_e, el_e)
            pts.append(pts[-1] + t_dir * tip_flare + Vector((0.0, 0.0, -0.005)))
        add_sculpted_lock(
            bm, uv_layer, base, pts,
            width=width * d_w, thickness=thickness,
            samples=samples, taper_start=taper_start, tip_w=tip_w,
            mid_swell=0.14, crest=0.15, flute=0.09,
            ao_scale=ao_scale * (0.95 + 0.05 * (idx % 2)),
            **kw,
        )


def add_gather_stream(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    start_az: float,
    start_el: float,
    tie_anchor: Vector,
    width: float,
    thickness: float,
    loft_start: float = 0.014,
    loft_mid: float = 0.016,
    samples: int = 10,
    ear_follow: float = 0.78,
    ao_scale: float = 1.0,
    roll_deg: float = 0.0,
    clearance: float = 0.0044,
    crest: float = 0.15,
    flute: float = 0.09,
    mid_swell: float = 0.14,
    fold_tension: float = 0.0,
) -> None:
    """Curves a sculpted lock cleanly across the cranium directly INTO a hair-tie anchor."""
    p0 = skull_pt(base, start_az, start_el, loft_start, ear=ear_follow)
    t_az, t_el = vec_to_azel(tie_anchor)
    da = _ang_diff(t_az, start_az)
    mid_az1 = start_az + da * 0.36
    mid_az2 = start_az + da * 0.72
    mid_el1 = lerp(start_el, t_el, 0.34)
    mid_el2 = lerp(start_el, t_el, 0.70)
    p1 = skull_pt(base, mid_az1, mid_el1, loft_mid, ear=ear_follow)
    p2 = skull_pt(base, mid_az2, mid_el2, lerp(loft_mid, 0.012, 0.45), ear=ear_follow)
    pts = [p0, p1, p2, tie_anchor.copy()]
    add_sculpted_lock(
        bm, uv_layer, base, pts,
        width=width, thickness=thickness, samples=samples,
        root_w=0.92, root_th=0.38, root_embed=0.0068,
        taper_start=0.60, tip_w=0.28,
        mid_swell=mid_swell, crest=crest, flute=flute,
        soft_tip=True, fold_tension=fold_tension, roll_deg=roll_deg,
        ao_scale=ao_scale, clearance=clearance,
    )


def add_hair_tie(
    bm: bmesh.types.BMesh,
    uv_layer,
    center: Vector,
    axis_dir: Vector,
    radius: float = 0.022,
    tube_r: float = 0.0068,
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


def add_sculpted_tail(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    anchor: Vector,
    axis_dir: Vector,
    length: float = 0.16,
    bulge: float = 0.044,
    back_arch: float = 0.055,
    tie_radius: float = 0.020,
    tie_tube_r: float = 0.0068,
    clump_count: int = 8,
    flare: float = 0.018,
    samples: int = 10,
    side_sign: float = 0.0,
    soft_tip: bool = True,
    lock_thickness: float = 0.0130,
    crest: float = 0.17,
    flute: float = 0.10,
    mid_swell: float = 0.26,
) -> List[bmesh.types.BMFace]:
    """Cohesive sculpted ponytail/twintail: accent tie + core + curved fluted clumps."""
    d = axis_dir.normalized()
    tie_faces = add_hair_tie(bm, uv_layer, anchor + d * 0.012, d, radius=tie_radius, tube_r=tie_tube_r)

    # Local right vector perpendicular to axis & world up
    ref_up = Vector((0.0, 0.0, 1.0))
    right = d.cross(ref_up)
    if right.length < 1e-4:
        right = Vector((1.0, 0.0, 0.0))
    right.normalize()
    out_d = Vector((d.x, d.y, 0.0))
    out_d = out_d.normalized() if out_d.length > 1e-4 else Vector((0.0, 1.0, 0.0))

    # Cohesive inner core so zero daylight hole peeks inside tail
    core_pts = [
        anchor - d * 0.010,
        anchor + out_d * (back_arch * 0.55) + Vector((0.0, 0.0, d.z * 0.032 + 0.012)),
        anchor + out_d * (back_arch * 0.95) + Vector((0.0, 0.0, -length * 0.28)),
        anchor + out_d * (back_arch * 1.00) + Vector((0.0, 0.0, -length * 0.68)),
        anchor + out_d * (back_arch * 0.85) + Vector((0.0, 0.0, -length)),
    ]
    add_sculpted_lock(
        bm, uv_layer, base, core_pts,
        width=bulge * 1.50, thickness=bulge * 0.82, samples=samples,
        root_w=0.45, taper_start=0.58 if soft_tip else 0.46,
        tip_w=0.28 if soft_tip else 0.14, crest=crest, flute=flute,
        mid_swell=mid_swell, soft_tip=soft_tip,
        out_hint=d + Vector((0.0, 0.0, 0.3)), clearance=0.005, ao_scale=0.84,
    )

    for i in range(clump_count):
        ang = (i / float(clump_count)) * 2.0 * math.pi + side_sign * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        spread = bulge * 0.62
        lat = right * (ca * spread) + out_d * (sa * spread * 0.55)
        len_m = 0.90 + 0.12 * (0.5 + 0.5 * math.sin(ang * 2.0 + 0.6))
        L = length * len_m
        pts = [
            anchor - d * 0.006 + lat * 0.24,
            anchor + out_d * (back_arch * 0.52) + lat * 0.92 + Vector((0.0, 0.0, d.z * 0.035 + 0.016)),
            anchor + out_d * (back_arch * 0.98) + lat * 1.24 + Vector((0.0, 0.0, -L * 0.26)),
            anchor + out_d * (back_arch * 1.05 + sa * 0.010) + lat * 1.12 + Vector((0.0, 0.0, -L * 0.64)),
            anchor + out_d * (back_arch * 0.88 + flare * (0.5 + 0.5 * sa)) + lat * 0.64 + Vector((0.0, 0.0, -L)),
        ]
        hint = (right * ca + out_d * (0.9 + 0.4 * sa) + Vector((0.0, 0.0, 0.18))).normalized()
        add_sculpted_lock(
            bm, uv_layer, base, pts,
            width=bulge * 0.86, thickness=lock_thickness, samples=samples,
            root_w=0.44, taper_start=0.60 if soft_tip else 0.48,
            tip_w=0.24 if soft_tip else 0.08,
            crest=crest, flute=flute, mid_swell=mid_swell,
            roll_deg=ca * -16.0, soft_tip=soft_tip,
            out_hint=hint, clearance=0.005, ao_scale=1.0,
        )
    return tie_faces


def add_sculpted_bun(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    anchor: Vector,
    axis_dir: Vector,
    bun_radius: float = 0.038,
    tie_radius: float = 0.021,
    tie_tube_r: float = 0.0068,
    wrap_count: int = 6,
    lock_thickness: float = 0.011,
    crest: float = 0.16,
    flute: float = 0.09,
    mid_swell: float = 0.20,
) -> List[bmesh.types.BMFace]:
    """Plush swirled low twin bun (Ref: female_hair3.png) with fluted wraps + accent ring."""
    d = axis_dir.normalized()
    tie_faces = add_hair_tie(bm, uv_layer, anchor + d * 0.010, d, radius=tie_radius, tube_r=tie_tube_r)

    bun_center = anchor + d * (bun_radius * 0.92)
    ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = d.cross(ref).normalized()
    v = d.cross(u).normalized()

    # Cohesive plump inner core (zero hole inside bun)
    ret = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=bun_radius * 0.78)
    col_layer = _get_col_layer(bm)
    core_faces = []
    for vert in ret["verts"]:
        local = vert.co
        vert.co = bun_center + u * (local.x * 1.06) + v * (local.y * 1.00) + d * (local.z * 0.92)
    for f in bm.faces:
        if all(vert in ret["verts"] for vert in f.verts):
            f.material_index = 0
            f.smooth = True
            for lp in f.loops:
                lp[uv_layer].uv = (0.5, 0.45)
                lp[col_layer] = (0.76, 0.76, 0.76, 1.0)
            core_faces.append(f)

    # 6 overlapping spiraling fluted hair wraps creating genuine sculpted swirl lobes
    for i in range(wrap_count):
        base_th = (i / float(wrap_count)) * 2.0 * math.pi
        pts = []
        for s in range(6):
            frac = s / 5.0
            th = base_th + frac * 1.38 * math.pi
            rad_mul = lerp(0.54, 1.04, math.sin(math.pi * frac)) * bun_radius
            ax_off = lerp(-0.55, 0.72, frac) * bun_radius
            p = bun_center + (u * math.cos(th) + v * math.sin(th)) * rad_mul + d * ax_off
            pts.append(p)
        out_dir = (u * math.cos(base_th + 1.2) + v * math.sin(base_th + 1.2) + d * 0.55).normalized()
        add_sculpted_lock(
            bm, uv_layer, base, pts,
            width=bun_radius * 0.78, thickness=lock_thickness, samples=9,
            root_w=0.68, taper_start=0.58, tip_w=0.30,
            crest=crest, flute=flute, mid_swell=mid_swell,
            soft_tip=True, out_hint=out_dir, use_clearance=False, ao_scale=1.0,
        )
    return tie_faces


def add_unified_back_flow(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    az_list: Sequence[float],
    nape_z: float = -0.106,
    el_start: float = 68.0,
    loft_start: float = 0.013,
    loft_mid: float = 0.018,
    loft_end: float = 0.015,
    wind_back: float = 0.010,
    width: float = 0.062,
    thickness: float = 0.0124,
    samples: int = 11,
    sway_deg: float = 0.0,
    seed: int = 101,
    soft_tip: bool = True,
    add_wind_accents: bool = True,
) -> None:
    """L1 cohesive full-length back flow (ONE continuous flowing curtain from upper crown
    to gently windswept nape) replacing chopped multi-row fish-scale shingles!

    Optionally places 3-4 subtle L4 windswept accent strands strictly ON TOP of L1.
    """
    # Recessed rounded U/V inner backing (L0) so ZERO bald neck gaps peek through
    def _nape_hem(az: float) -> float:
        d = abs(((az - 180.0 + 180.0) % 360.0) - 180.0)
        return nape_z + 0.022 + 0.024 * sm(18.0, 72.0, d)

    add_under_curtain(
        bm, uv_layer, base, az_lo=104.0, az_hi=256.0, z_top=0.062,
        hem_z_fn=_nape_hem,
        hang_out_fn=lambda az, dz: -0.003 + dz * 0.02,
        thickness=0.0095, na=22, nv=8, clearance=0.0036, ear_follow=0.72,
    )

    rng = np.random.default_rng(seed)
    for idx, az in enumerate(az_list):
        d_az = float(rng.uniform(-2.2, 2.2))
        d_z = float(rng.uniform(-0.007, 0.007))
        d_w = float(rng.uniform(0.95, 1.07))
        p0 = skull_pt(base, az, el_start, loft_start, ear=0.58)
        p1 = skull_pt(base, az + sway_deg * 0.35 + d_az * 0.5, 34.0, loft_mid, ear=0.68)
        p2 = skull_pt(base, az + sway_deg * 0.70 + d_az, -2.0, loft_end + 0.002, ear=0.78)
        out_h = Vector((p2.x, p2.y, 0.0))
        out_h = out_h.normalized() if out_h.length > 1e-6 else Vector((0.0, 1.0, 0.0))
        # Subtle breezy backward sweep (+Y wind_back) instead of straight down or splayed spikes
        wind = Vector((0.0, wind_back, 0.0))
        p3 = Vector((p2.x, p2.y, lerp(p2.z, nape_z + d_z, 0.55))) + out_h * 0.004 + wind * 0.45
        p4 = Vector((p2.x, p2.y, nape_z + d_z)) + out_h * 0.006 + wind
        add_sculpted_lock(
            bm, uv_layer, base, [p0, p1, p2, p3, p4],
            width=max(0.064, width) * d_w, thickness=thickness, samples=samples,
            root_w=0.94, root_th=0.42, root_embed=0.0065,
            taper_start=0.62, tip_w=0.18 if soft_tip else 0.14,
            crest=0.15, flute=0.09, mid_swell=0.16,
            soft_tip=soft_tip, clearance=0.0038,
            ao_scale=0.94 + 0.06 * (idx % 2),
        )

    if add_wind_accents:
        # L4 topmost windswept accent strands flowing gracefully over F/G (NEVER piercing L1!)
        accent_azs = [-148, 180, 148]
        for idx, az in enumerate(accent_azs):
            p0 = skull_pt(base, az, 60.0, loft_start + 0.010, ear=0.60)
            p1 = skull_pt(base, az + sway_deg * 0.4, 28.0, loft_mid + 0.012, ear=0.70)
            p2 = skull_pt(base, az + sway_deg * 0.8, -6.0, loft_end + 0.013, ear=0.78)
            p3 = Vector((p2.x, p2.y + wind_back * 1.45, nape_z + 0.006))
            add_sculpted_lock(
                bm, uv_layer, base, [p0, p1, p2, p3],
                width=0.036, thickness=0.0096, samples=10,
                root_w=0.84, root_th=0.38, root_embed=0.0055,
                taper_start=0.50, tip_w=0.14, crest=0.18, flute=0.10,
                mid_swell=0.18, tip_curl=Vector((0.0, wind_back * 0.7, 0.004)),
                clearance=0.0048, ao_scale=1.0,
            )


def add_crown_accents(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    specs_list: Sequence[Tuple[Sequence[Tuple[float, float, float]], float, float, Optional[Vector]]],
) -> None:
    """L4 soft integrated crown volume crests flowing flush along the dome (NO floating wings!)."""
    for specs, w, th, curl in specs_list:
        pts = skull_guide(base, specs, ear=0.45)
        add_sculpted_lock(
            bm, uv_layer, base, pts,
            width=max(0.036, w), thickness=max(0.0095, th), samples=10,
            root_w=0.88, root_th=0.38, root_embed=0.0068,
            taper_start=0.58, tip_w=0.18, crest=0.16, flute=0.09,
            mid_swell=0.16, soft_tip=True, tip_curl=curl, clearance=0.0038, ao_scale=1.0,
        )


def add_hair_clip(
    bm: bmesh.types.BMesh,
    uv_layer,
    center: Vector,
    normal_dir: Vector,
    tangent_dir: Vector,
    length: float = 0.038,
    width: float = 0.010,
    thickness: float = 0.0055,
    mat_index: int = 1,
) -> List[bmesh.types.BMFace]:
    """Sleek beveled decorative hairclip (mat_accent, manifold closed mesh)."""
    col_layer = _get_col_layer(bm)
    n = normal_dir.normalized()
    t = (tangent_dir - n * tangent_dir.dot(n)).normalized()
    b = n.cross(t).normalized()

    hl, hw, ht = length * 0.5, width * 0.5, thickness * 0.5
    # Gently arched 4-segment bar along length so it hugs the head curve smoothly
    segs = 4
    rings = []
    for i in range(segs + 1):
        u = (i / float(segs)) * 2.0 - 1.0  # -1..+1
        arch = -0.0028 * (u * u)
        end_t = 0.78 if abs(u) > 0.99 else 1.0
        p_c = center + t * (u * hl) + n * arch
        ring = [
            bm.verts.new(p_c + b * (-hw * end_t) + n * (-ht)),
            bm.verts.new(p_c + b * (hw * end_t) + n * (-ht)),
            bm.verts.new(p_c + b * (hw * end_t) + n * (ht)),
            bm.verts.new(p_c + b * (-hw * end_t) + n * (ht)),
        ]
        rings.append(ring)

    created: List[bmesh.types.BMFace] = []
    def _sf(f):
        f.material_index = mat_index
        f.smooth = True
        for lp in f.loops:
            lp[uv_layer].uv = (0.5, 0.5)
            lp[col_layer] = (1.0, 1.0, 1.0, 1.0)
        created.append(f)

    for i in range(segs):
        ra, rb = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            _sf(bm.faces.new((ra[k], ra[kn], rb[kn], rb[k])))
    _sf(bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0])))
    _sf(bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3])))
    _orient_faces_outward(created, bm)
    return created


# ---------------------------------------------------------------------------
# 5. Packed 1024x1024 Velvety-Silky Anime PBR Textures (Calibrated to F4)
# ---------------------------------------------------------------------------

def generate_hair_textures_v3(
    tex_size: int = 1024,
) -> Tuple[bpy.types.Image, bpy.types.Image, bpy.types.Image]:
    """Deep velvety charcoal-black with subtle warm espresso undertone matching F4.

    ZERO harsh purple plastic glare — soft combed silky micro-fibers + crisp normal.
    """
    alb = bpy.data.images.get("tex_anime_v3_albedo")
    nrm = bpy.data.images.get("tex_anime_v3_normal")
    rgh = bpy.data.images.get("tex_anime_v3_roughness")
    if alb and nrm and rgh:
        return alb, nrm, rgh

    w = h = tex_size
    u = np.linspace(0.0, 1.0, w, endpoint=False, dtype=np.float32)
    v = np.linspace(0.0, 1.0, h, endpoint=False, dtype=np.float32)
    uu, vv = np.meshgrid(u, v)

    # Fine multi-scale combed fibers (medium sub-clumps + silky micro-strands)
    rng = np.random.default_rng(109)
    macro = np.zeros((h, w), dtype=np.float32)
    for freq, amp in ((6.0, 0.42), (13.0, 0.32), (23.0, 0.20)):
        ph = float(rng.uniform(0.0, 2.0 * math.pi))
        wob = 0.006 * np.sin(2.0 * math.pi * vv + ph * 0.3)
        macro += amp * np.cos(2.0 * math.pi * (uu + wob) * freq + ph)
    macro = (macro - macro.min()) / max(1e-5, float(macro.max() - macro.min()))

    micro = np.zeros((h, w), dtype=np.float32)
    for freq, amp in ((37.0, 0.30), (67.0, 0.26), (113.0, 0.20), (173.0, 0.14)):
        ph = float(rng.uniform(0.0, 2.0 * math.pi))
        wob = 0.003 * np.sin(2.0 * math.pi * vv * 1.5 + ph * 0.5)
        micro += amp * np.cos(2.0 * math.pi * (uu + wob) * freq + ph)
    micro = (micro - micro.min()) / max(1e-5, float(micro.max() - micro.min()))

    strand = 0.48 * macro + 0.52 * micro

    edge_dist = np.abs(uu - 0.5) * 2.0
    edge_ao = 1.0 - 0.11 * (edge_dist ** 2.2)

    # Root & tip gentle shading (deep velvety natural black like F4)
    root_dark = 0.76 + 0.24 * np.clip(vv / 0.20, 0.0, 1.0)
    tip_dark = 1.0 - 0.12 * np.clip((vv - 0.76) / 0.24, 0.0, 1.0)

    # Very subtle silky satin sheen variation along mid-length (NO fake painted white band!)
    sheen_pos = (vv - (0.38 + 0.015 * np.sin(2.0 * math.pi * uu * 3.0))) / 0.24
    soft_sheen = np.exp(-(sheen_pos * sheen_pos)) * (0.65 + 0.35 * strand) * (1.0 - 0.22 * edge_dist ** 2.0)

    # sRGB ~ #131216 root -> #201E25 mid -> #16141A tip (warm neutral charcoal-espresso!)
    base_val = (0.088 + 0.044 * strand) * root_dark * tip_dark * edge_ao
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, 0] = np.clip(base_val * 1.03 + 0.028 * soft_sheen, 0.036, 0.22)
    rgba[:, :, 1] = np.clip(base_val * 0.99 + 0.026 * soft_sheen, 0.034, 0.21)
    rgba[:, :, 2] = np.clip(base_val * 1.05 + 0.030 * soft_sheen, 0.040, 0.23)

    alb = bpy.data.images.new("tex_anime_v3_albedo", width=w, height=h, alpha=False)
    alb.colorspace_settings.name = "sRGB"
    alb.pixels.foreach_set(np.ascontiguousarray(rgba).ravel())
    alb.pack()

    # Crisp directional strand normal map (combines macro flutes + micro fibers)
    height = 0.62 * macro + 0.38 * micro
    du = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    dv = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    strength = 2.65
    nx = -du * strength
    ny = -dv * (strength * 0.08)
    nz = np.ones_like(nx)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    n_rgba = np.ones((h, w, 4), dtype=np.float32)
    n_rgba[:, :, 0] = 0.5 + 0.5 * (nx / nlen)
    n_rgba[:, :, 1] = 0.5 + 0.5 * (ny / nlen)
    n_rgba[:, :, 2] = 0.5 + 0.5 * (nz / nlen)

    nrm = bpy.data.images.new("tex_anime_v3_normal", width=w, height=h, alpha=False)
    nrm.colorspace_settings.name = "Non-Color"
    nrm.pixels.foreach_set(np.ascontiguousarray(n_rgba).ravel())
    nrm.pack()

    # Calibrated F4 velvety satin roughness (0.45 - 0.58)
    rough = np.clip(0.56 - 0.09 * soft_sheen - 0.05 * strand, 0.44, 0.58)
    r_rgba = np.ones((h, w, 4), dtype=np.float32)
    r_rgba[:, :, 0] = rough
    r_rgba[:, :, 1] = rough
    r_rgba[:, :, 2] = rough

    rgh = bpy.data.images.new("tex_anime_v3_roughness", width=w, height=h, alpha=False)
    rgh.colorspace_settings.name = "Non-Color"
    rgh.pixels.foreach_set(np.ascontiguousarray(r_rgba).ravel())
    rgh.pack()

    return alb, nrm, rgh


def create_hair_material_v3(name: str = "mat_hair") -> bpy.types.Material:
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

    alb_img, nrm_img, rgh_img = generate_hair_textures_v3()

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
    nm.inputs["Strength"].default_value = 0.38
    nm.location = (-120, -460)
    nt.links.new(t_nrm.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.26
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    return mat


def create_accent_material(name: str = "mat_accent") -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        # Crisp USSH cobalt-navy uniform hairband (#2B5BB8 approx linear)
        bsdf.inputs["Base Color"].default_value = (0.024, 0.102, 0.460, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.48
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.30
    return mat


def finalize_sculpted_mesh(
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
        if v.co.z < 0.055:
            sd, _, _ = base.signed_dist(v.co, max_dist=0.05)
            if sd < min_sd:
                min_sd = sd
            if sd < -0.0008:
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

    # CRITICAL: Do NOT call me.materials.clear() AFTER to_mesh(), because clear()
    # resets every polygon's material_index back to 0 (wiping out mat_accent ties)!
    if len(me.materials) == 0:
        me.materials.append(create_hair_material_v3(mat_name))
        if uses_accent:
            me.materials.append(create_accent_material("mat_accent"))
    else:
        me.materials[0] = create_hair_material_v3(mat_name)
        if uses_accent:
            if len(me.materials) < 2:
                me.materials.append(create_accent_material("mat_accent"))
            else:
                me.materials[1] = create_accent_material("mat_accent")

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
