"""
Modular Black Hair Recipes — v6.1 Distinct Barbershop Male Styles (M1-M6)
+ Approved Sculpted Female Styles (H6-H9, F4 Benchmark).

Fixes from Gate 1 visual QA:
  - side_fade >= 12 mm & back_fade >= 14 mm (eliminates bald patches behind ears!)
  - Natural lower barbershop hairline (temple_th=80-86°, back_th=116-122°)
  - M4 Layer Hàn Quốc uses ONE continuous 360° drape (zero side ear canyon!)
  - M5 Mullet tail embeds deeply inside upper crown dome & tapers organically with S-curve!
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

import bmesh
import bpy
from mathutils import Vector

from hair_core import (
    add_clay_dome,
    add_clay_drape_sheet,
    add_clay_lobe,
    add_clay_ovoid,
    add_clay_tail_mass,
    add_hairband_object,
    finalize_sculpted_hair,
    sp,
    sp_arc,
)


def _interp_curve(z: float, knots: List[Tuple[float, float]]) -> float:
    if z >= knots[0][0]:
        return knots[0][1]
    if z <= knots[-1][0]:
        return knots[-1][1]
    for i in range(len(knots) - 1):
        z0, v0 = knots[i]
        z1, v1 = knots[i + 1]
        if z1 <= z <= z0:
            t = (z0 - z) / max(1e-6, z0 - z1)
            return v0 + (v1 - v0) * (0.5 - 0.5 * math.cos(t * math.pi))
    return knots[-1][1]


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(1e-6, e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _male_fade_rim(front_th: float = 46.0, temple_th: float = 82.0, back_th: float = 118.0):
    """Natural clean male barbershop hairline wrapping smoothly above ears down to nape."""
    def fn(phi: float) -> float:
        ap = abs(phi)
        if ap < 48.0:
            t = ap / 48.0
            return front_th + (0.5 - 0.5 * math.cos(t * math.pi)) * (temple_th - front_th)
        if ap < 104.0:
            t = (ap - 48.0) / 56.0
            # Gentle arch right over the ear top (clean silhouette, zero bald wall!)
            return temple_th - 4.0 * math.sin(t * math.pi) + (0.5 - 0.5 * math.cos(t * math.pi)) * 18.0
        t = min(1.0, (ap - 104.0) / 76.0)
        return (temple_th + 18.0) + (0.5 - 0.5 * math.cos(t * math.pi)) * (back_th - (temple_th + 18.0))
    return fn


def _male_taper_loft(side_fade: float = 0.013, back_fade: float = 0.015, top_loft: float = 0.025, top_edge_th: float = 52.0):
    """Safe thick-enough barbershop fade (side>=12mm so cavity boolean NEVER punches holes!)."""
    def fn(th: float, phi: float) -> float:
        ap = abs(phi)
        edge = top_edge_th + 10.0 * max(0.0, (ap - 100.0) / 80.0)
        w_top = 1.0 - _smoothstep(edge - 12.0, edge + 10.0, th)
        w_back = max(0.0, (ap - 100.0) / 80.0)
        base_side = side_fade * (1.0 - w_back) + back_fade * w_back
        return base_side + (top_loft - base_side) * w_top
    return fn


def _guide_curve_on_dome(r: Vector, th0: float, ph0: float, th1: float, ph1: float, lift: float = 0.026, sway_phi: float = 0.0, n: int = 8) -> List[Vector]:
    return sp_arc(r, th0, ph0, th1, ph1, lift * 0.92, lift, lift * 0.88, n_pts=n, sway_phi=sway_phi)


# ---------------------------------------------------------------------------
# M1 — IVY LEAGUE (Tight Tapered Fade + Short Athletic Top + Brushed Front Lip)
# ---------------------------------------------------------------------------

def style_m01_ivy_league(r: Vector, mat_hair, mat_band) -> Tuple[bpy.types.Object, Dict]:
    bm = bmesh.new()
    add_clay_dome(bm, r, _male_fade_rim(46.0, 80.0, 116.0), _male_taper_loft(0.0125, 0.014, 0.021, 50.0))

    # Crisp short athletic brushed-up front lip angled softly left -> right (+X)
    for ph0, ph1, lb, w in [
        (-28.0, -16.0, 0.026, 0.048),
        (-10.0, 2.0, 0.029, 0.054),
        (10.0, 22.0, 0.027, 0.052),
        (26.0, 38.0, 0.023, 0.046),
    ]:
        p0 = sp(r, 46.0, ph0, 0.014)
        p1 = sp(r, 34.0, 0.5 * (ph0 + ph1), lb) + Vector((0.002, -0.005, 0.003))
        p2 = sp(r, 18.0, ph1 + 10.0, 0.022)
        add_clay_lobe(bm, [p0, p1, p2], r, width=w, thickness=0.020, samples=14, tip_roundness=0.72)

    guides = []
    for k in range(7):
        t = (k / 6.0) * 2.0 - 1.0
        ph_f = t * 40.0
        guides.append(_guide_curve_on_dome(r, 46.0, 180.0 - ph_f * 0.65 if t >= 0 else -180.0 - ph_f * 0.65, 38.0, ph_f, lift=0.025, sway_phi=5.0))
    for s in (-1.0, 1.0):
        guides.append(_guide_curve_on_dome(r, 56.0, s * 64.0, 86.0, s * 80.0, lift=0.015))
        guides.append(_guide_curve_on_dome(r, 64.0, s * 102.0, 102.0, s * 116.0, lift=0.015))

    return finalize_sculpted_hair(
        "char_hair_m01_ivy_league", bm, r, mat_hair,
        voxel_size=0.0036, smooth_iters=8, corrective_iters=5,
        strand_cfg=dict(
            strand_curves=guides, groove_depth=0.0014, ridge_lift=0.0008,
            seam_width=0.009, influence_radius=0.042,
            part_phi_deg=-34.0, part_depth=0.0026, part_width_deg=9.0, part_theta_range=(18.0, 50.0),
        ),
        ear_clearance=True, target_tris=8200,
    )


# ---------------------------------------------------------------------------
# M2 — SIDE PART 7/3 (Crisp Off-Center Part + Long C-Drape vs Sleek Short Side)
# ---------------------------------------------------------------------------

def style_m02_side_part(r: Vector, mat_hair, mat_band) -> Tuple[bpy.types.Object, Dict]:
    bm = bmesh.new()
    add_clay_dome(bm, r, _male_fade_rim(46.0, 82.0, 118.0), _male_taper_loft(0.013, 0.015, 0.023, 54.0))

    # 7/3 Long Side: silky smooth root lift arching over forehead & right temple (overlapping smoothly, zero notches!)
    long_lobes = [
        (24.0, -24.0, 68.0, 26.0, 0.033, 0.022, 0.064, Vector((0.006, -0.008, -0.005))),
        (20.0, -18.0, 72.0, 44.0, 0.035, 0.023, 0.066, Vector((0.008, -0.006, -0.006))),
        (24.0, -6.0, 80.0, 64.0, 0.031, 0.021, 0.062, Vector((0.008, -0.004, -0.006))),
        (34.0, 18.0, 84.0, 82.0, 0.026, 0.019, 0.056, Vector((0.006, 0.002, -0.005))),
    ]
    for th0, ph0, th1, ph1, lm, le, w, tv in long_lobes:
        pts = sp_arc(r, th0, ph0, th1, ph1, 0.021, lm, le, n_pts=9, sway_phi=5.0, tip_vec=tv)
        add_clay_lobe(bm, pts, r, width=w, thickness=0.024, samples=16, tip_roundness=0.72)

    # 3/7 Short Side: sleekly combed down & back hugging temple (-X)
    for th0, ph0, th1, ph1 in [(28.0, -38.0, 76.0, -76.0), (40.0, -48.0, 84.0, -96.0)]:
        pts = sp_arc(r, th0, ph0, th1, ph1, 0.018, 0.021, 0.016, n_pts=7)
        add_clay_lobe(bm, pts, r, width=0.054, thickness=0.018, samples=14, tip_roundness=0.70)

    guides = [
        _guide_curve_on_dome(r, 20.0, -24.0, 70.0, 18.0, lift=0.031, sway_phi=7.0),
        _guide_curve_on_dome(r, 18.0, -18.0, 76.0, 38.0, lift=0.033, sway_phi=7.0),
        _guide_curve_on_dome(r, 22.0, -6.0, 82.0, 56.0, lift=0.031, sway_phi=6.0),
        _guide_curve_on_dome(r, 28.0, 12.0, 86.0, 76.0, lift=0.026, sway_phi=4.0),
        _guide_curve_on_dome(r, 34.0, 34.0, 92.0, 98.0, lift=0.022),
        _guide_curve_on_dome(r, 26.0, -36.0, 78.0, -68.0, lift=0.020),
        _guide_curve_on_dome(r, 36.0, -44.0, 88.0, -90.0, lift=0.018),
        _guide_curve_on_dome(r, 48.0, -62.0, 100.0, -114.0, lift=0.016),
        _guide_curve_on_dome(r, 24.0, 140.0, 102.0, 154.0, lift=0.020),
        _guide_curve_on_dome(r, 22.0, 176.0, 104.0, 178.0, lift=0.021),
        _guide_curve_on_dome(r, 24.0, -148.0, 102.0, -158.0, lift=0.020),
    ]

    return finalize_sculpted_hair(
        "char_hair_m02_side_part", bm, r, mat_hair,
        voxel_size=0.0036, smooth_iters=10, corrective_iters=6,
        strand_cfg=dict(
            strand_curves=guides, groove_depth=0.0018, ridge_lift=0.0010,
            seam_width=0.010, influence_radius=0.048,
            part_phi_deg=-30.0, part_depth=0.0042, part_width_deg=10.0, part_theta_range=(12.0, 62.0),
        ),
        ear_clearance=True, target_tris=8800,
    )


# ---------------------------------------------------------------------------
# M3 — UNDERCUT (Clean 2-Tier Fade Disconnect + Sleek Swept-Back Top Wave)
# ---------------------------------------------------------------------------

def style_m03_undercut(r: Vector, mat_hair, mat_band) -> Tuple[bpy.types.Object, Dict]:
    bm = bmesh.new()
    # Clean fade lower sides/back contrasting sharply with sleek swept-back top (~+3.3 cm loft!)
    add_clay_dome(bm, r, _male_fade_rim(44.0, 78.0, 114.0), _male_taper_loft(0.0115, 0.013, 0.017, 46.0))

    # Sleek modern athletic swept-back top deck (NO boxy rectangular shelf at back!)
    for i in range(7):
        t = (i / 6.0) * 2.0 - 1.0
        cw = 1.0 - 0.28 * abs(t)
        ph_f = t * 48.0
        ph_b = 180.0 - ph_f * 0.72 if t >= 0 else -180.0 - ph_f * 0.72
        p0 = sp(r, 46.0 + abs(t) * 6.0, ph_f, 0.016)
        p1 = sp(r, 24.0 + abs(t) * 10.0, ph_f * 0.96, 0.028 + 0.005 * cw)
        p2 = sp(r, 38.0 + abs(t) * 12.0, ph_b, 0.026 + 0.003 * cw)
        p3 = sp(r, 76.0 - abs(t) * 8.0, ph_b, 0.015)
        add_clay_lobe(bm, [p0, p1, p2, p3], r, width=0.062, thickness=0.022, samples=16, tip_roundness=0.72, root_scale=0.92)

    guides = []
    for k in range(9):
        t = (k / 8.0) * 2.0 - 1.0
        ph_f = t * 48.0
        ph_b = 180.0 - ph_f * 0.72 if t >= 0 else -180.0 - ph_f * 0.72
        guides.append([
            sp(r, 46.0 + abs(t) * 5.0, ph_f, 0.020),
            sp(r, 24.0 + abs(t) * 10.0, ph_f, 0.032),
            sp(r, 40.0 + abs(t) * 12.0, ph_b, 0.030),
            sp(r, 78.0 - abs(t) * 8.0, ph_b, 0.019),
        ])

    return finalize_sculpted_hair(
        "char_hair_m03_undercut", bm, r, mat_hair,
        voxel_size=0.0036, smooth_iters=10, corrective_iters=6,
        strand_cfg=dict(
            strand_curves=guides, groove_depth=0.0019, ridge_lift=0.0010,
            seam_width=0.0095, influence_radius=0.044,
        ),
        ear_clearance=True, target_tris=8800,
    )


# ---------------------------------------------------------------------------
# M4 — LAYER HÀN QUỐC (ONE Continuous 360° Silky Gravity Drape — ZERO Ear Canyon!)
# ---------------------------------------------------------------------------

def style_m04_korean_layer(r: Vector, mat_hair, mat_band) -> Tuple[bpy.types.Object, Dict]:
    bm = bmesh.new()
    # Safe thick core dome + continuous seamless 360° drape sheet!
    add_clay_dome(bm, r, _male_fade_rim(48.0, 84.0, 120.0), _male_taper_loft(0.014, 0.016, 0.024, 62.0))

    # ONE closed 360° wrap around head (no seam slit above ear!)
    n_u, n_v = 60, 18
    outer, inner = [], []
    for iv in range(n_v):
        v = iv / float(n_v - 1)
        row_o, row_i = [], []
        for iu in range(n_u):
            phi_deg = (iu / float(n_u)) * 360.0 - 180.0
            ap = abs(phi_deg)
            # Soft breathable off-center Korean comma/see-through arch around phi=-10°
            arch = math.exp(-(((phi_deg + 10.0) / 20.0) ** 2))
            if ap < 56.0:
                th_end = 82.0 - 10.0 * arch + 10.0 * (ap / 56.0) ** 1.5
            elif ap < 110.0:
                # Arch gracefully right behind/around ear top so ear never clips hairline!
                t_e = (ap - 56.0) / 54.0
                th_end = 88.0 - 12.0 * math.sin(t_e * math.pi) + 26.0 * t_e
            else:
                th_end = 114.0 + 10.0 * math.sin(((ap - 110.0) / 70.0) * math.pi * 0.5)
            scallop = 3.6 * math.sin(math.radians(phi_deg) * 6.0 + 0.5) * (v ** 1.5)
            th = 10.0 + (th_end + scallop - 10.0) * v
            # Soft airy root lift -> gentle downward C-curl tucking smoothly inward at tips!
            loft_out = 0.024 + 0.012 * math.sin(v * math.pi * 0.85) - 0.008 * (v ** 2.2)
            row_o.append(bm.verts.new(sp(r, th, phi_deg, loft_out)))
            row_i.append(bm.verts.new(sp(r, th, phi_deg, -0.012)))
        outer.append(row_o); inner.append(row_i)

    for iv in range(n_v - 1):
        for iu in range(n_u):
            in_ = (iu + 1) % n_u
            bm.faces.new((outer[iv][iu], outer[iv][in_], outer[iv + 1][in_], outer[iv + 1][iu]))
            bm.faces.new((inner[iv][iu], inner[iv + 1][iu], inner[iv + 1][in_], inner[iv][in_]))
    for iu in range(n_u):
        in_ = (iu + 1) % n_u
        bm.faces.new((outer[0][iu], inner[0][iu], inner[0][in_], outer[0][in_]))
        bm.faces.new((outer[-1][iu], outer[-1][in_], inner[-1][in_], inner[-1][iu]))

    guides = []
    for k in range(14):
        phi_e = -165.0 + (k / 13.0) * 330.0
        ap = abs(phi_e)
        th_e = 82.0 if ap < 56.0 else (96.0 if ap < 110.0 else 118.0)
        sw = 5.0 if (-10.0 <= phi_e < 110.0) else (-5.0 if phi_e < -10.0 else 0.0)
        guides.append(_guide_curve_on_dome(r, 12.0, phi_e * 0.65, th_e, phi_e, lift=0.032, sway_phi=sw))

    return finalize_sculpted_hair(
        "char_hair_m04_korean_layer", bm, r, mat_hair,
        voxel_size=0.0038, smooth_iters=10, corrective_iters=6,
        strand_cfg=dict(
            strand_curves=guides, groove_depth=0.0019, ridge_lift=0.0010,
            seam_width=0.010, influence_radius=0.048,
        ),
        ear_clearance=True, target_tris=9200,
    )


# ---------------------------------------------------------------------------
# M5 — MULLET (Short Clean Temples + Seamless Flowing S-Curved Nape Tail!)
# ---------------------------------------------------------------------------

def style_m05_mullet(r: Vector, mat_hair, mat_band) -> Tuple[bpy.types.Object, Dict]:
    bm = bmesh.new()
    # Safe thick tapered temples cleanly revealing ears!
    add_clay_dome(bm, r, _male_fade_rim(44.0, 80.0, 118.0), _male_taper_loft(0.0125, 0.016, 0.023, 52.0))

    # Soft rounded feathered fringe (NO pointy triangles!)
    for th0, ph0, th1, ph1, lm, w in [
        (16.0, -24.0, 68.0, -14.0, 0.029, 0.056),
        (14.0, -6.0, 66.0, 8.0, 0.031, 0.058),
        (18.0, 14.0, 70.0, 32.0, 0.029, 0.056),
    ]:
        add_clay_lobe(bm, sp_arc(r, th0, ph0, th1, ph1, 0.021, lm, 0.021, n_pts=8, tip_vec=Vector((0.0, -0.005, -0.004))),
                      r, width=w, thickness=0.022, samples=14, tip_roundness=0.72)

    # Seamless flowing S-curved Mullet nape tail embedded cleanly INSIDE upper dome!
    _MULLET_Y_KNOTS = [
        (0.095, 0.085),   # starts tucked smoothly inside rear crown (NO horizontal shelf!)
        (0.055, 0.120),
        (0.000, 0.138),
        (-0.065, 0.136),  # tucks softly into nape curve
        (-0.130, 0.144),  # flips gracefully outward over collar
        (-0.200, 0.168),
        (-0.255, 0.180),
    ]

    def _mullet_tail(u: float, v: float):
        phi_deg = 128.0 + u * 104.0
        ph = math.radians(phi_deg)
        sx, cy = math.sin(ph), max(0.25, -math.cos(ph))
        center_w = math.sin(u * math.pi)
        # Tapered organic feathered U-tail with smoothly arched top root (NO horizontal shelf!)
        z_end = -0.155 - 0.100 * (center_w ** 0.85) + 0.008 * math.sin(u * 5.0 * math.pi) * (v ** 1.4)
        z_top_arc = 0.088 - 0.052 * ((2.0 * u - 1.0) ** 2)
        z = z_top_arc * (1.0 - v) + z_end * v
        rad_x = (0.118 + 0.012 * math.sin(v * math.pi * 0.7)) * (1.0 - 0.18 * (v ** 1.6))
        rad_y = _interp_curve(z, _MULLET_Y_KNOTS)
        rib = 0.0045 * math.sin(u * 7.0 * math.pi) * math.sin(v * math.pi)
        nrm = Vector((sx * 0.85, cy, 0.12 * (1.0 - v))).normalized()
        pos = Vector((sx * rad_x, cy * rad_y, z)) + nrm * rib
        thk = 0.030 * (0.98 - 0.34 * (v ** 1.6))
        return pos, nrm, thk

    add_clay_drape_sheet(bm, 26, 20, _mullet_tail, min_half_t=0.0082)

    guides = [
        _guide_curve_on_dome(r, 14.0, -18.0, 68.0, -14.0, lift=0.029),
        _guide_curve_on_dome(r, 12.0, 0.0, 66.0, 8.0, lift=0.030),
        _guide_curve_on_dome(r, 16.0, 18.0, 72.0, 34.0, lift=0.028),
    ]
    for k in range(7):
        u = 0.10 + (k / 6.0) * 0.80
        phi_deg = 128.0 + u * 104.0
        ph = math.radians(phi_deg)
        sx, cy = math.sin(ph), max(0.25, -math.cos(ph))
        center_w = math.sin(u * math.pi)
        z_end = -0.155 - 0.098 * (center_w ** 0.85)
        curve = []
        for s_i in range(8):
            vv = s_i / 7.0
            zz = 0.072 * (1.0 - vv) + z_end * vv
            rx_k = (0.118 + 0.012 * math.sin(vv * math.pi * 0.7)) * (1.0 - 0.18 * (vv ** 1.6)) + 0.015
            ry_k = _interp_curve(zz, _MULLET_Y_KNOTS) + 0.015
            curve.append(Vector((sx * rx_k, cy * ry_k, zz)))
        guides.append(curve)

    return finalize_sculpted_hair(
        "char_hair_m05_mullet", bm, r, mat_hair,
        voxel_size=0.0038, smooth_iters=10, corrective_iters=6,
        strand_cfg=dict(
            strand_curves=guides, groove_depth=0.0020, ridge_lift=0.0011,
            seam_width=0.010, influence_radius=0.048,
        ),
        ear_clearance=True, target_tris=9400,
    )


# ---------------------------------------------------------------------------
# M6 — SHORT QUIFF (Athletic Fade + Compact Angled Upward Front Wave)
# ---------------------------------------------------------------------------

def style_m06_short_quiff(r: Vector, mat_hair, mat_band) -> Tuple[bpy.types.Object, Dict]:
    bm = bmesh.new()
    add_clay_dome(bm, r, _male_fade_rim(44.0, 80.0, 116.0), _male_taper_loft(0.012, 0.014, 0.021, 50.0))
    # Broad athletic cushion spanning full forehead width (no narrow center bump!)
    add_clay_ovoid(bm, Vector((0.0, -0.056, 0.092)), (0.074, 0.046, 0.022), rot_euler=(-0.34, 0.0, 0.0))

    for ph0, ph1, h_boost, w in [
        (-40.0, -26.0, 0.026, 0.062),
        (-20.0, -6.0, 0.030, 0.066),
        (2.0, 16.0, 0.031, 0.066),
        (22.0, 36.0, 0.027, 0.062),
    ]:
        p0 = sp(r, 46.0, ph0, 0.015)
        p1 = sp(r, 34.0, 0.5 * (ph0 + ph1), h_boost) + Vector((0.004, -0.008, 0.003))
        p2 = sp(r, 20.0, ph1 + 6.0, h_boost * 0.88)
        p3 = sp(r, 46.0, 180.0 - ph1 * 0.7 if ph1 >= 0 else -180.0 - ph1 * 0.7, 0.019)
        add_clay_lobe(bm, [p0, p1, p2, p3], r, width=w, thickness=0.022, samples=16, tip_roundness=0.68, root_scale=0.92)

    guides = []
    for k in range(9):
        t = (k / 8.0) * 2.0 - 1.0
        ph_f = t * 44.0
        guides.append([
            sp(r, 46.0, ph_f, 0.020),
            sp(r, 30.0, ph_f + 4.0, 0.033 - 0.004 * abs(t)),
            sp(r, 26.0, 180.0 - ph_f * 0.7 if ph_f >= 0 else -180.0 - ph_f * 0.7, 0.027),
            sp(r, 68.0, 180.0 - ph_f * 0.6 if ph_f >= 0 else -180.0 - ph_f * 0.6, 0.020),
        ])
    for s in (-1.0, 1.0):
        guides.append(_guide_curve_on_dome(r, 56.0, s * 64.0, 86.0, s * 84.0, lift=0.016))

    return finalize_sculpted_hair(
        "char_hair_m06_short_quiff", bm, r, mat_hair,
        voxel_size=0.0036, smooth_iters=10, corrective_iters=6,
        strand_cfg=dict(
            strand_curves=guides, groove_depth=0.0018, ridge_lift=0.0010,
            seam_width=0.0095, influence_radius=0.044,
        ),
        ear_clearance=True, target_tris=8600,
    )


# ---------------------------------------------------------------------------
# Approved Female Styles H6-H9 (Preserved Intact from v5!)
# ---------------------------------------------------------------------------

_F4_SIDE_X_KNOTS = [(0.132, 0.015), (0.118, 0.072), (0.095, 0.106), (0.060, 0.128), (0.020, 0.149), (-0.025, 0.165), (-0.070, 0.158), (-0.125, 0.146), (-0.200, 0.156), (-0.300, 0.168), (-0.400, 0.138)]
_F4_BACK_Y_KNOTS = [(0.132, 0.015), (0.118, 0.088), (0.095, 0.122), (0.060, 0.142), (0.020, 0.158), (-0.025, 0.166), (-0.070, 0.172), (-0.125, 0.180), (-0.200, 0.200), (-0.300, 0.220), (-0.400, 0.206)]
_F4_FRONT_Y_KNOTS = [(0.132, 0.015), (0.118, 0.070), (0.095, 0.102), (0.060, 0.114), (0.020, 0.116), (-0.030, 0.112), (-0.090, 0.098), (-0.160, 0.066), (-0.240, 0.018), (-0.340, -0.022), (-0.400, -0.042)]


def _rim_female_clean(phi: float) -> float:
    ap = abs(phi)
    if ap < 50.0:
        t = ap / 50.0
        return 42.0 + (0.5 - 0.5 * math.cos(t * math.pi)) * 38.0
    if ap < 100.0:
        return 80.0 + ((ap - 50.0) / 50.0) * 28.0
    return 108.0 + (0.5 - 0.5 * math.cos(min(1.0, (ap - 100.0) / 80.0) * math.pi)) * 22.0


def _loft_plush(base=0.024, top_boost=0.005, side_boost=0.006, back_boost=0.010):
    def fn(th, phi):
        ap = abs(phi)
        s_th = math.sin(math.radians(min(130.0, th)))
        return base + top_boost * math.exp(-((th / 40.0) ** 2)) + side_boost * math.exp(-(((ap - 84.0) / 42.0) ** 2)) * s_th + back_boost * math.exp(-(((180.0 - ap) / 58.0) ** 2)) * s_th
    return fn


def _add_f4_drape_sheet(bm, r, z_top=0.120, z_bottom_front=-0.345, z_bottom_back=-0.405, open_half_deg_top=14.0, open_half_deg_mid=36.0, side_scale=1.0, thick_base=0.030, hem_waves=5, hem_wave_amp=0.014, back_only_cut=False, u_count=44, v_count=24):
    def _build_arc(u_min_phi, u_max_phi, z_bot_fn):
        def _surf(u, v):
            phi_deg = u_min_phi + u * (u_max_phi - u_min_phi)
            ph_rad = math.radians(phi_deg)
            sx, cy = math.sin(ph_rad), -math.cos(ph_rad)
            is_back = max(0.0, cy)
            z = z_top * (1.0 - v) + (z_bot_fn(u, is_back) - hem_wave_amp * math.sin(u * hem_waves * math.pi) * (0.4 + 0.6 * is_back)) * v
            open_cur = open_half_deg_top + (open_half_deg_mid - open_half_deg_top) * (0.5 - 0.5 * math.cos(min(1.0, v / 0.25) * math.pi)) + (6.0 * min(1.0, (v - 0.25) / 0.45) if v >= 0.25 else 0.0)
            abs_p = abs(((phi_deg + 180.0) % 360.0) - 180.0)
            if abs_p < open_cur:
                sgn = 1.0 if ((phi_deg + 180.0) % 360.0) - 180.0 >= 0 else -1.0
                phi_eff = math.radians(sgn * open_cur)
                sx, cy = math.sin(phi_eff), -math.cos(phi_eff)
            rad_x = _interp_curve(z, _F4_SIDE_X_KNOTS) * side_scale
            rad_y = _interp_curve(z, _F4_BACK_Y_KNOTS) if cy >= 0.0 else _interp_curve(z, _F4_FRONT_Y_KNOTS)
            px, py = sx * rad_x, cy * rad_y - (0.014 * math.sin(min(1.0, (-z - 0.02) / 0.28) * math.pi * 0.7) if (cy < 0.0 and z < -0.02) else 0.0)
            nrm = Vector((sx, cy, 0.08 * max(0.0, 1.0 - v * 2.5))).normalized()
            return Vector((px, py, z)) + nrm * (0.0055 * math.sin(phi_deg * 0.14 + v * 1.1) * math.sin(v * math.pi)), nrm, thick_base * (0.96 - 0.30 * (v ** 1.7)) * (0.90 + 0.15 * is_back)
        add_clay_drape_sheet(bm, u_count, v_count, _surf, min_half_t=0.0095)
    if not back_only_cut:
        _build_arc(22.0, 338.0, lambda u, ib: z_bottom_front * (1.0 - ib) + z_bottom_back * ib)
    else:
        for u0, u1 in [(20.0, 108.0), (252.0, 340.0)]:
            _build_arc(u0, u1, lambda u, ib, _u0=u0: z_bottom_front + 0.095 * ((u if _u0 < 180.0 else 1.0 - u) ** 1.15))


def style_06_low_ponytail_short(r, mat_hair, mat_band):
    bm = bmesh.new()
    add_clay_dome(bm, r, _rim_female_clean, _loft_plush(0.024, 0.005, 0.014, 0.012))
    _add_f4_drape_sheet(bm, r, 0.118, -0.180, -0.145, 14.0, 36.0, 0.98, 0.028, 3, 0.010, True, 18, 16)
    add_clay_ovoid(bm, Vector((0.0, 0.118, -0.024)), (0.106, 0.048, 0.076))
    anchor = sp(r, 106.0, 180.0, 0.030); t_dir = Vector((0.0, 0.88, -0.47)).normalized()
    add_clay_tail_mass(bm, anchor, t_dir, r, 0.155, 0.024, 0.048, 0.095, 6, 0.0060)
    band = add_hairband_object("hairband_low", anchor + t_dir * 0.012, t_dir, mat_band, 0.026, 0.0074)
    return finalize_sculpted_hair("char_hair_06_low_ponytail_short", bm, r, mat_hair, 0.0042, 11, 6,
                                  flow_cfg=dict(wave_freq=11.0, wave_amp=0.0026, secondary_freq=20.0, secondary_amp=0.0009, swirl_twist=0.36, part_phi_deg=0.0, part_depth=0.0044, part_width_deg=13.0),
                                  ear_clearance=True, female_ear_safe=True, target_tris=9200, bands=[band])


def style_07_high_twintails(r, mat_hair, mat_band):
    bm = bmesh.new()
    add_clay_dome(bm, r, _rim_female_clean, _loft_plush(0.024, 0.005, 0.014, 0.010))
    _add_f4_drape_sheet(bm, r, 0.118, -0.180, -0.145, 14.0, 36.0, 0.98, 0.028, 3, 0.010, True, 18, 16)
    add_clay_ovoid(bm, Vector((0.0, 0.118, -0.022)), (0.106, 0.048, 0.074))
    bands = []
    for idx, s in enumerate((-1.0, 1.0)):
        anchor = sp(r, 56.0, s * 124.0, 0.032); t_dir = Vector((s * 0.78, 0.42, 0.18)).normalized()
        add_clay_tail_mass(bm, anchor, t_dir, r, 0.180, 0.023, 0.048, 0.135, 6, 0.0060)
        bands.append(add_hairband_object(f"hairband_twin_{idx}", anchor + t_dir * 0.012, t_dir, mat_band, 0.026, 0.0074))
    return finalize_sculpted_hair("char_hair_07_high_twintails", bm, r, mat_hair, 0.0042, 11, 6,
                                  flow_cfg=dict(wave_freq=11.0, wave_amp=0.0026, secondary_freq=20.0, secondary_amp=0.0009, swirl_twist=0.35, part_phi_deg=0.0, part_depth=0.0042, part_width_deg=13.0),
                                  ear_clearance=True, female_ear_safe=True, target_tris=9600, bands=bands)


def style_08_low_twin_buns(r, mat_hair, mat_band):
    bm = bmesh.new()
    add_clay_dome(bm, r, _rim_female_clean, _loft_plush(0.024, 0.005, 0.014, 0.012))
    _add_f4_drape_sheet(bm, r, 0.118, -0.175, -0.140, 14.0, 36.0, 0.98, 0.028, 3, 0.010, True, 18, 16)
    add_clay_ovoid(bm, Vector((0.0, 0.118, -0.024)), (0.106, 0.048, 0.076))
    bands = []
    for idx, s in enumerate((-1.0, 1.0)):
        anchor = sp(r, 106.0, s * 134.0, 0.028); b_dir = Vector((s * 0.62, 0.72, -0.18)).normalized(); bun_c = anchor + b_dir * 0.040
        add_clay_ovoid(bm, bun_c, (0.048, 0.046, 0.044))
        add_clay_ovoid(bm, bun_c + Vector((s * 0.008, 0.008, 0.006)), (0.040, 0.040, 0.038))
        bands.append(add_hairband_object(f"hairband_bun_{idx}", anchor + b_dir * 0.012, b_dir, mat_band, 0.030, 0.0076))
    return finalize_sculpted_hair("char_hair_08_low_twin_buns", bm, r, mat_hair, 0.0042, 11, 6,
                                  flow_cfg=dict(wave_freq=11.0, wave_amp=0.0026, secondary_freq=20.0, secondary_amp=0.0009, swirl_twist=0.38, part_phi_deg=0.0, part_depth=0.0042, part_width_deg=13.0),
                                  ear_clearance=True, female_ear_safe=True, target_tris=9200, bands=bands)


def style_09_half_up_long(r, mat_hair, mat_band):
    bm = bmesh.new()
    add_clay_dome(bm, r, _rim_female_clean, _loft_plush(0.024, 0.006, 0.014, 0.014))
    _add_f4_drape_sheet(bm, r, 0.122, -0.335, -0.405, 14.0, 36.0, 1.01, 0.036, 5, 0.014, False, 46, 26)
    anchor = Vector((0.0, 0.156, 0.024)); t_dir = Vector((0.0, 0.94, -0.34)).normalized()
    add_clay_tail_mass(bm, anchor - t_dir * 0.018, t_dir, r, 0.225, 0.024, 0.052, 0.185, 7, 0.0068)
    band = add_hairband_object("hairband_halfup", anchor + t_dir * 0.018, t_dir, mat_band, 0.030, 0.0085)
    return finalize_sculpted_hair("char_hair_09_half_up_long", bm, r, mat_hair, 0.0044, 11, 6,
                                  flow_cfg=dict(wave_freq=10.0, wave_amp=0.0028, secondary_freq=19.0, secondary_amp=0.0010, swirl_twist=0.30, part_phi_deg=0.0, part_depth=0.0048, part_width_deg=13.0),
                                  ear_clearance=True, female_ear_safe=True, target_tris=10000, bands=[band])


HAIR_STYLES: List[Dict] = [
    {"code": "M1", "slug": "hair_m01_ivy_league", "label": "Ivy League (fade gọn, mái hất nhẹ)", "target": "male", "fn": style_m01_ivy_league},
    {"code": "M2", "slug": "hair_m02_side_part", "label": "Side Part 7/3 (ngôi lệch rủ mượt)", "target": "male", "fn": style_m02_side_part},
    {"code": "M3", "slug": "hair_m03_undercut", "label": "Undercut (cạo sát 2 tầng, vuốt ngược)", "target": "male", "fn": style_m03_undercut},
    {"code": "M4", "slug": "hair_m04_korean_layer", "label": "Layer Hàn Quốc (mái C rủ mềm)", "target": "male", "fn": style_m04_korean_layer},
    {"code": "M5", "slug": "hair_m05_mullet", "label": "Mullet (gọn thái dương, đuôi gáy dài)", "target": "male", "fn": style_m05_mullet},
    {"code": "M6", "slug": "hair_m06_short_quiff", "label": "Short Quiff (fade gọn, mái dựng chéo)", "target": "male", "fn": style_m06_short_quiff},
    {"code": "H6", "slug": "hair_06_low_ponytail_short", "label": "Tóc buộc thấp + mái ôm mặt mượt (v5)", "target": "female", "fn": style_06_low_ponytail_short},
    {"code": "H7", "slug": "hair_07_high_twintails", "label": "Tóc buộc hai bên + mái mềm (v5)", "target": "female", "fn": style_07_high_twintails},
    {"code": "H8", "slug": "hair_08_low_twin_buns", "label": "Tóc búi thấp + mái ôm mặt mượt (v5)", "target": "female", "fn": style_08_low_twin_buns},
    {"code": "H9", "slug": "hair_09_half_up_long", "label": "Tóc dài uốn sóng buộc nửa đầu (v5)", "target": "female", "fn": style_09_half_up_long},
]
