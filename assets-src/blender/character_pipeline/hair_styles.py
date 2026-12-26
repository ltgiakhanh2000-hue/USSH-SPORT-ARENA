"""
True Sculpted FAH-Reference Hair Recipes (v2 — Cohesive Grooved Hollow Shells +
Buttery-Smooth Flat-Leaf Locks + Fluted Tails / Buns / Draped Curtain).

NOTE: User uploaded 10 images; images 9 & 10 (5c9a6f3c.png & 6c44c4d0.png) are
identical duplicates of hair_09_half_up_long.
"""

from __future__ import annotations

import math
from typing import Dict, List

import bmesh
from mathutils import Vector

from hair_core import (
    build_draped_curtain,
    build_fluted_bun,
    build_fluted_tail,
    build_hairband,
    build_leaf_lock,
    build_sculpted_hollow_shell,
    sp,
    sp_arc,
)


def _hairline_short(phi: float) -> float:
    """Smooth student hairline: open forehead, soft temple sideburn, behind-ear arch, V-nape."""
    ap = abs(phi)
    # Smooth cosine-blended transitions (zero sawtooth ear notch!)
    if ap < 58.0:
        t = ap / 58.0
        return 62.0 + (0.5 - 0.5 * math.cos(t * math.pi)) * 24.0
    if ap < 98.0:
        t = (ap - 58.0) / 40.0
        return 86.0 - 4.0 * math.sin(t * math.pi) + t * 14.0
    t = min(1.0, (ap - 98.0) / 82.0)
    return 100.0 + (0.5 - 0.5 * math.cos(t * math.pi)) * 24.0


def _hairline_full(phi: float) -> float:
    """Smooth fuller hairline hugging forehead, temples & behind ears with ZERO jagged notch."""
    ap = abs(phi)
    if ap < 62.0:
        t = ap / 62.0
        return 66.0 + (0.5 - 0.5 * math.cos(t * math.pi)) * 24.0
    if ap < 102.0:
        t = (ap - 62.0) / 40.0
        return 90.0 - 3.0 * math.sin(t * math.pi) + t * 14.0
    t = min(1.0, (ap - 102.0) / 78.0)
    return 104.0 + (0.5 - 0.5 * math.cos(t * math.pi)) * 24.0


def _neat_sideburns(bm, uv_l, r: Vector, end_deg: float = 104.0, w: float = 0.032):
    for s in (1.0, -1.0):
        pts = sp_arc(r, 56.0, s * 64.0, end_deg, s * 80.0, 0.008, 0.015, 0.009, sway_phi=s * 8.0)
        build_leaf_lock(bm, uv_l, pts, r, width=w, thickness=0.012, samples=10)


def style_01_spiky_quiff(bm: bmesh.types.BMesh, uv_l, r: Vector) -> None:
    """Ref 1 (d80c33a7.jpg): Brushed-up spiky quiff + sharp sideburns + combed V-nape."""
    build_sculpted_hollow_shell(
        bm, uv_l, r, _hairline_short,
        base_thick_m=0.017, groove_count=20, groove_depth_m=0.0044,
        thickness_fn=lambda th, ph: 0.016 + 0.010 * math.exp(-((ph / 58.0) ** 2)) * math.exp(-(((th - 42.0) / 32.0) ** 2)),
    )
    _neat_sideburns(bm, uv_l, r, end_deg=104.0, w=0.032)

    # 7 soft wide upturned quiff peaks fanning UP & FORWARD across forehead (never sideways bowtie!)
    for i in range(7):
        t = (i / 6.0) * 2.0 - 1.0
        phi = t * 38.0
        cw = 1.0 - abs(t) * 0.50
        pts = sp_arc(
            r, 20.0, phi * 0.55, 58.0, phi * 0.96,
            0.012, 0.022 + 0.008 * cw, 0.028 + 0.012 * cw,
            n_pts=7, tip_vec=Vector((t * 0.002, -0.012 * cw, 0.026 * cw)),
        )
        build_leaf_lock(bm, uv_l, pts, r, width=0.036 + 0.006 * cw, thickness=0.016, samples=11)

    # Pointed V-nape finishing tips blending straight out of grooved back dome
    for i in range(7):
        t = (i / 6.0) * 2.0 - 1.0
        phi = 180.0 + t * 44.0
        pts = sp_arc(
            r, 76.0, phi, 130.0 - abs(t) * 16.0, 180.0 + t * 24.0,
            0.012, 0.018, 0.010, n_pts=6,
        )
        build_leaf_lock(bm, uv_l, pts, r, width=0.040, thickness=0.014, samples=9)


def style_02_slicked_back(bm: bmesh.types.BMesh, uv_l, r: Vector) -> None:
    """Ref 2 (00ef43ce.jpg): Bold swept-back wavy dome + layered feather tips at back/nape."""
    build_sculpted_hollow_shell(
        bm, uv_l, r, _hairline_short,
        base_thick_m=0.021, groove_count=20, groove_depth_m=0.0048,
        thickness_fn=lambda th, ph: 0.018 + 0.012 * math.sin(min(1.0, th / 110.0) * math.pi),
    )
    _neat_sideburns(bm, uv_l, r, end_deg=102.0, w=0.030)

    # 9 lush wide curved locks sweeping UP & OVER THE CROWN (never horizontally around ears!)
    for i in range(9):
        t = (i / 8.0) * 2.0 - 1.0
        at = abs(t)
        s = 1.0 if t >= 0 else -1.0
        ph_f = t * 52.0
        ph_b = 180.0 + t * 50.0
        pts = [
            sp(r, 60.0 + at * 8.0, ph_f, 0.012),
            sp(r, 38.0 + at * 10.0, ph_f * 0.88, 0.024),
            sp(r, 16.0 + at * 14.0, ph_f * 0.60, 0.028),
            sp(r, 14.0 + at * 16.0, ph_b if at > 0.35 else (180.0 + s * 4.0), 0.028),
            sp(r, 42.0 + at * 12.0, ph_b, 0.028),
            sp(r, 72.0 + at * 10.0, ph_b, 0.028),
            sp(r, 100.0 + at * 8.0, ph_b, 0.030) + Vector((s * 0.010 * at, 0.020, -0.010)),
        ]
        build_leaf_lock(bm, uv_l, pts, r, width=0.042 + (1.0 - at) * 0.008, thickness=0.017, samples=14)

    # Lower nape layered feather tips
    for i in range(7):
        t = (i / 6.0) * 2.0 - 1.0
        phi = 180.0 + t * 46.0
        pts = sp_arc(
            r, 82.0, phi, 134.0 - abs(t) * 14.0, 180.0 + t * 38.0,
            0.012, 0.022, 0.026,
            n_pts=6, tip_vec=Vector((t * 0.016, 0.022, -0.018)),
        )
        build_leaf_lock(bm, uv_l, pts, r, width=0.042, thickness=0.016, samples=10)


def style_03_side_swept(bm: bmesh.types.BMesh, uv_l, r: Vector) -> None:
    """Ref 3 (f3160e95.jpg): Side-swept bangs + slender temple locks + overlapping back clumps."""
    build_sculpted_hollow_shell(
        bm, uv_l, r, _hairline_full,
        base_thick_m=0.020, groove_count=20, groove_depth_m=0.0040,
    )

    # Plush wide overlapping side-swept bangs (right -> left across forehead)
    bangs = [
        (-52.0, 4.0, 74.0, 0.044),
        (-36.0, 26.0, 76.0, 0.048),
        (-18.0, 46.0, 80.0, 0.048),
        (0.0, 62.0, 84.0, 0.042),
        (-62.0, -28.0, 82.0, 0.036),
    ]
    for p0, p1, th_end, w in bangs:
        pts = sp_arc(
            r, 24.0, -24.0, th_end, p1,
            0.013, 0.024, 0.018, n_pts=7, sway_phi=(p0 + p1) * 0.25,
            tip_vec=Vector((0.006, -0.006, -0.004)),
        )
        build_leaf_lock(bm, uv_l, pts, r, width=w, thickness=0.016, samples=12)

    # Slender face-framing side locks hugging cheeks cleanly
    for s, th_end in ((-1.0, 108.0), (1.0, 104.0)):
        pts = sp_arc(r, 36.0, s * 56.0, th_end, s * 62.0, 0.012, 0.020, 0.014, n_pts=7, sway_phi=s * 12.0, tip_vec=Vector((0.0, -0.008, -0.010)))
        build_leaf_lock(bm, uv_l, pts, r, width=0.032, thickness=0.013, samples=11)

    # 2 plush overlapping diamond-leaf tiers hugging back smoothly
    for th0, th1, cnt, span, w, lift_tip in [
        (24.0, 92.0, 8, 72.0, 0.052, 0.022),
        (60.0, 132.0, 8, 66.0, 0.048, 0.024),
    ]:
        for i in range(cnt):
            t = (i / (cnt - 1)) * 2.0 - 1.0
            phi = 180.0 + t * span
            pts = sp_arc(
                r, th0, 180.0 + t * span * 0.65, th1, phi,
                0.012, 0.024, lift_tip, n_pts=7,
                tip_vec=Vector((t * 0.012, 0.014, -0.008)),
            )
            build_leaf_lock(bm, uv_l, pts, r, width=w, thickness=0.017, samples=11)


def style_04_messy_layered(bm: bmesh.types.BMesh, uv_l, r: Vector) -> None:
    """Ref 4 (62734862.jpg): Fluffy messy crop + parted jagged bangs + broad leaf back tiers."""
    build_sculpted_hollow_shell(
        bm, uv_l, r, _hairline_full,
        base_thick_m=0.022, groove_count=22, groove_depth_m=0.0044,
        thickness_fn=lambda th, ph: 0.021 + 0.008 * math.sin(min(1.0, th / 100.0) * math.pi),
    )

    # Soft jagged overlapping bangs across forehead
    for phi_t, th_t, w in [
        (-58.0, 86.0, 0.042),
        (-34.0, 78.0, 0.046),
        (-10.0, 80.0, 0.046),
        (14.0, 76.0, 0.046),
        (38.0, 82.0, 0.044),
        (62.0, 88.0, 0.040),
    ]:
        pts = sp_arc(r, 18.0, phi_t * 0.3, th_t, phi_t, 0.016, 0.026, 0.020, n_pts=7, sway_phi=8.0 if phi_t >= 0 else -8.0, tip_vec=Vector((0.0, -0.008, -0.006)))
        build_leaf_lock(bm, uv_l, pts, r, width=w, thickness=0.017, samples=11)

    # 2 broad overlapping leaf-clump back tiers with playful ear-back flare!
    for th0, th1, cnt, span, w, flare in [
        (20.0, 88.0, 9, 108.0, 0.056, 0.014),
        (56.0, 128.0, 9, 96.0, 0.050, 0.022),
    ]:
        for i in range(cnt):
            t = (i / (cnt - 1)) * 2.0 - 1.0
            phi = 180.0 + t * span
            ph_rad = math.radians(phi)
            pts = sp_arc(
                r, th0, 180.0 + t * span * 0.58, th1, phi,
                0.014, 0.028, 0.026, n_pts=7,
                tip_vec=Vector((math.sin(ph_rad) * flare, -math.cos(ph_rad) * flare * 0.65, -0.006)),
            )
            build_leaf_lock(bm, uv_l, pts, r, width=w, thickness=0.018, samples=11)


def style_05_curtain_part(bm: bmesh.types.BMesh, uv_l, r: Vector) -> None:
    """Ref 5 (936a2f0f.jpg): Center-parted M-shaped curtain bangs + sleek layered medium back."""
    build_sculpted_hollow_shell(
        bm, uv_l, r, _hairline_full,
        base_thick_m=0.019, groove_count=20, groove_depth_m=0.0040, center_part=True,
    )

    # Symmetric plush M-shaped curtain bangs framing forehead & cheekbones!
    for s in (1.0, -1.0):
        for p_end, th_end, w, drop in [
            (28.0, 84.0, 0.042, -0.006),
            (46.0, 92.0, 0.046, -0.010),
            (66.0, 102.0, 0.044, -0.016),
            (84.0, 112.0, 0.040, -0.018),
        ]:
            pts = sp_arc(
                r, 16.0, s * 8.0, th_end, s * p_end,
                0.013, 0.024, 0.017, n_pts=7, sway_phi=s * -8.0,
                tip_vec=Vector((s * 0.006, -0.006, drop)),
            )
            build_leaf_lock(bm, uv_l, pts, r, width=w, thickness=0.015, samples=12)

    # Sleek medium layered back flaring softly at nape
    for i in range(9):
        t = (i / 8.0) * 2.0 - 1.0
        phi = 180.0 + t * 80.0
        pts = sp_arc(
            r, 20.0, 180.0 + t * 44.0, 130.0, phi,
            0.012, 0.022, 0.022, n_pts=8,
            tip_vec=Vector((t * 0.014, 0.020, -0.022)),
        )
        build_leaf_lock(bm, uv_l, pts, r, width=0.048, thickness=0.016, samples=12)


def style_06_low_ponytail_short(bm: bmesh.types.BMesh, uv_l, r: Vector) -> None:
    """Ref 6 (16f57d6a.jpg): Wispy center-part bangs + combed dome + continuous fluted short low ponytail."""
    build_sculpted_hollow_shell(
        bm, uv_l, r, _hairline_full,
        base_thick_m=0.017, groove_count=22, groove_depth_m=0.0038, center_part=True,
    )

    # Soft center-parted wispy bangs hugging forehead & cheeks
    for s in (1.0, -1.0):
        for p_end, th_end, w in [
            (20.0, 76.0, 0.036),
            (38.0, 82.0, 0.040),
            (58.0, 92.0, 0.038),
            (76.0, 108.0, 0.034),
        ]:
            pts = sp_arc(r, 18.0, s * 8.0, th_end, s * p_end, 0.012, 0.021, 0.014, n_pts=7, sway_phi=s * -5.0, tip_vec=Vector((0.0, -0.006, -0.008)))
            build_leaf_lock(bm, uv_l, pts, r, width=w, thickness=0.013, samples=11)

    # Soft combed wisps along nape below ponytail tie
    for i in range(5):
        t = (i / 4.0) * 2.0 - 1.0
        phi = 180.0 + t * 42.0
        pts = sp_arc(r, 94.0, phi, 134.0, phi, 0.010, 0.016, 0.018, n_pts=5, tip_vec=Vector((t * 0.008, 0.012, -0.016)))
        build_leaf_lock(bm, uv_l, pts, r, width=0.036, thickness=0.012, samples=8)

    tie_pos = sp(r, 108.0, 180.0, 0.018)
    aim = Vector((0.0, 0.88, -0.46)).normalized()
    build_hairband(bm, uv_l, tie_pos, aim, major_r=0.022, minor_r=0.006, mat_idx=1)
    build_fluted_tail(
        bm, uv_l, r, tie_pos, aim,
        length=0.098, max_r=0.036, drop=0.056, n_flutes=8, tip_count=5, seed=12,
    )


def style_07_high_twintails(bm: bmesh.types.BMesh, uv_l, r: Vector) -> None:
    """Ref 7 (828f09c6.jpg): Center-parted grooved dome + curtain bangs + 2 continuous fluted high twintails."""
    build_sculpted_hollow_shell(
        bm, uv_l, r, _hairline_full,
        base_thick_m=0.018, groove_count=22, groove_depth_m=0.0040, center_part=True,
    )

    for s in (1.0, -1.0):
        # Plush center-parted long curtain bangs & cheek-framing locks
        for p_end, th_end, w, drop in [
            (26.0, 86.0, 0.038, -0.008),
            (46.0, 96.0, 0.042, -0.016),
            (66.0, 110.0, 0.040, -0.024),
            (82.0, 116.0, 0.036, -0.018),
        ]:
            pts = sp_arc(r, 16.0, s * 8.0, th_end, s * p_end, 0.013, 0.022, 0.015, n_pts=7, sway_phi=s * -6.0, tip_vec=Vector((0.0, -0.008, drop)))
            build_leaf_lock(bm, uv_l, pts, r, width=w, thickness=0.014, samples=11)

        # High-side twintail tie + continuous sculpted fluted tail!
        tie_pos = sp(r, 64.0, s * 124.0, 0.018)
        aim = Vector((s * 0.72, 0.58, -0.34)).normalized()
        build_hairband(bm, uv_l, tie_pos, aim, major_r=0.024, minor_r=0.0065, mat_idx=1)
        build_fluted_tail(
            bm, uv_l, r, tie_pos, aim,
            length=0.145, max_r=0.048, drop=0.078, n_flutes=9, tip_count=6, seed=21 if s > 0 else 23,
        )


def style_08_low_twin_buns(bm: bmesh.types.BMesh, uv_l, r: Vector) -> None:
    """Ref 8 (1f4f2780.jpg): Full soft swept bangs + center-parted dome + 2 continuous swirled low buns."""
    build_sculpted_hollow_shell(
        bm, uv_l, r, _hairline_full,
        base_thick_m=0.017, groove_count=22, groove_depth_m=0.0038, center_part=True,
    )

    # Full soft layered bangs across forehead
    for phi_t, th_t, w in [
        (-58.0, 86.0, 0.038),
        (-36.0, 80.0, 0.044),
        (-14.0, 78.0, 0.044),
        (8.0, 82.0, 0.044),
        (32.0, 80.0, 0.042),
        (56.0, 88.0, 0.038),
    ]:
        pts = sp_arc(r, 18.0, -8.0, th_t, phi_t, 0.012, 0.021, 0.014, n_pts=7, sway_phi=-4.0, tip_vec=Vector((0.0, -0.006, -0.004)))
        build_leaf_lock(bm, uv_l, pts, r, width=w, thickness=0.013, samples=11)

    for s in (1.0, -1.0):
        # Soft ear tuft framing temple
        pts = sp_arc(r, 48.0, s * 64.0, 102.0, s * 76.0, 0.011, 0.017, 0.012, n_pts=6)
        build_leaf_lock(bm, uv_l, pts, r, width=0.032, thickness=0.012, samples=9)

        tie_pos = sp(r, 106.0, s * 124.0, 0.018)
        aim = Vector((s * 0.68, 0.62, -0.34)).normalized()
        build_hairband(bm, uv_l, tie_pos, aim, major_r=0.024, minor_r=0.0065, mat_idx=1)
        build_fluted_bun(bm, uv_l, tie_pos + aim * 0.034, aim, bun_r=0.045, n_flutes=10)


def style_09_half_up_long(bm: bmesh.types.BMesh, uv_l, r: Vector) -> None:
    """Refs 9 & 10 (5c9a6f3c.png / 6c44c4d0.png): Deep side-part + fluted half-up tail + continuous long curtain."""
    build_sculpted_hollow_shell(
        bm, uv_l, r, _hairline_full,
        base_thick_m=0.019, groove_count=22, groove_depth_m=0.0040,
    )

    # Deep side-parted sweeping front bangs (wearer's right -> left!)
    for p0, p1, th_end, w, lift_m in [
        (-36.0, 24.0, 84.0, 0.046, 0.024),
        (-20.0, 44.0, 94.0, 0.048, 0.023),
        (-4.0, 60.0, 104.0, 0.044, 0.020),
        (16.0, 74.0, 110.0, 0.040, 0.018),
    ]:
        pts = sp_arc(r, 16.0, -32.0, th_end, p1, 0.014, lift_m, 0.016, n_pts=7, sway_phi=8.0, tip_vec=Vector((0.006, -0.008, -0.012)))
        build_leaf_lock(bm, uv_l, pts, r, width=w, thickness=0.016, samples=12)

    # Balancing right temple locks
    for p_end, th_end in [(-62.0, 108.0), (-78.0, 116.0)]:
        pts = sp_arc(r, 22.0, -40.0, th_end, p_end, 0.013, 0.020, 0.014, n_pts=7, tip_vec=Vector((-0.004, -0.006, -0.014)))
        build_leaf_lock(bm, uv_l, pts, r, width=0.036, thickness=0.013, samples=10)

    # Continuous sculpted long flowing lower curtain wrapping smoothly behind ears & shoulders!
    build_draped_curtain(
        bm, uv_l, r,
        top_theta_deg=82.0, phi_half_span=76.0, drop_len=0.170,
        n_u=34, n_v=11, n_flutes=11, scallop_amp=0.030, flare_out=0.034,
    )

    # Half-up ponytail cascading over the continuous lower curtain (clear of hollow cavity!)
    tie_pos = sp(r, 82.0, 180.0, 0.026)
    aim = Vector((0.0, 0.64, -0.76)).normalized()
    build_hairband(bm, uv_l, tie_pos, aim, major_r=0.019, minor_r=0.0055, mat_idx=1)
    build_fluted_tail(
        bm, uv_l, r, tie_pos, aim,
        length=0.135, max_r=0.036, drop=0.105, n_flutes=8, tip_count=5, seed=41,
    )


HAIR_STYLES: List[Dict] = [
    {"code": "H1", "slug": "hair_01_spiky_quiff", "label": "Tóc quiff vuốt dựng (Ref 1)", "target": "male", "fn": style_01_spiky_quiff},
    {"code": "H2", "slug": "hair_02_slicked_back", "label": "Tóc vuốt ngược nhiều tầng (Ref 2)", "target": "male", "fn": style_02_slicked_back},
    {"code": "H3", "slug": "hair_03_side_swept", "label": "Tóc mái xéo tỉa tầng (Ref 3)", "target": "male", "fn": style_03_side_swept},
    {"code": "H4", "slug": "hair_04_messy_layered", "label": "Tóc tỉa rối bồng bềnh (Ref 4)", "target": "male", "fn": style_04_messy_layered},
    {"code": "H5", "slug": "hair_05_curtain_part", "label": "Tóc rẽ ngôi giữa curtain (Ref 5)", "target": "male", "fn": style_05_curtain_part},
    {"code": "H6", "slug": "hair_06_low_ponytail_short", "label": "Tóc buộc đuôi gà thấp ngắn (Ref 6)", "target": "female", "fn": style_06_low_ponytail_short},
    {"code": "H7", "slug": "hair_07_high_twintails", "label": "Tóc buộc hai bên cao (Ref 7)", "target": "female", "fn": style_07_high_twintails},
    {"code": "H8", "slug": "hair_08_low_twin_buns", "label": "Tóc búi hai bên thấp (Ref 8)", "target": "female", "fn": style_08_low_twin_buns},
    {"code": "H9", "slug": "hair_09_half_up_long", "label": "Tóc dài buộc nửa đầu (Ref 9/10)", "target": "female", "fn": style_09_half_up_long},
]
