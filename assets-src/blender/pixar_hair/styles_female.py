"""4 Unified Stylized Pixar Sculpted Velvet Female Hairstyles (v4.0).

Harmonized strictly with the approved Male Pixar roster (M1-M4, P1-P3) and
docs/visual-direction/07-unified-pixar-hair-design-bible.md:
  - F1: hair_f01_side_tucked_silky  (7/3 folded sweep, ear-tucked + cobalt-navy hairclip)
  - F2: hair_f02_fluffy_twintails   (symmetrical folded curtain + plush twintails)
  - F3: hair_f03_low_twin_buns      (symmetrical folded curtain + plush swirled twin buns)
  - F4: hair_f04_half_up_layered    (7/3 folded bangs + plush half-up waves)

Key v4 unification upgrades:
  1. Pixar plush volume: th 0.017-0.024 m, crest 0.22-0.25, flute 0.055-0.068, mid_swell 0.22-0.26.
  2. Crisp segmented folds (`fold_tension`) separating 1 slender comma wisp from broad swept locks.
  3. Measured Female ear hugging (+X: front rim az 81-90 deg, top helix el +6..+9 deg, rear 123-132 deg).
  4. Left eye (+X) clearance >= 0.0064-0.0068 m; sealed part line (`part_depth=0.0022`).
  5. Full crown -> back -> nape coverage + preserved cobalt-navy `mat_accent` clip/ties.
  6. Preserves golden benchmark `hair_free_04_long_wavy_girl` untouched.
"""

from __future__ import annotations

from typing import Callable, Dict, List, Tuple

import bmesh
from mathutils import Vector

from core import Base, lerp, sm
from sculpt_engine import (
    add_crown_accents,
    add_gather_stream,
    add_hair_clip,
    add_mirrored_lock,
    add_sculpted_bun,
    add_sculpted_lock,
    add_sculpted_tail,
    add_under_curtain,
    build_sculpted_crown_shell,
    finalize_sculpted_mesh,
    skull_guide,
    skull_pt,
)


def _female_base_shell(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    hairline: List[Tuple[float, float]],
    part_az: float | None,
    crown_loft: float = 0.028,
    part_depth: float = 0.0022,
    flute_count: int = 18,
) -> None:
    def thick(az: float, el: float) -> float:
        t_top = sm(8.0, 74.0, el)
        t_back = sm(62.0, 145.0, abs(az))
        return 0.0095 + crown_loft * t_top * 0.78 + 0.0085 * t_back

    build_sculpted_crown_shell(
        bm, uv_layer, base, hairline, thick,
        part_az=part_az, part_depth=part_depth,
        flute_count=flute_count, flute_amp=0.0008,
        na=38, nv=10, inner_margin=0.0022, ear_follow=0.58,
    )


def _add_symmetrical_folded_curtain_bangs(bm, uv, base, cheek_len_z: float = -0.092) -> None:
    """Symmetrical (B=0) Pixar folded curtain bangs: 1 slender inner comma wisp +
    2 broad plush folded drapes per side + snug ear-hugging cheek frame.
    Clearance >= 0.0068 m guards female +X left-eye protrusion (~7.9 mm).
    """
    # 1 slender inner comma wisp per side — arches openly away from eyes while sealing part line!
    add_mirrored_lock(
        bm, uv, base,
        skull_guide(base, [
            (4, 82, 0.029),
            (22, 52, 0.037),
            (40, 18, 0.036),
            (52, -12, 0.029),
            (50, -30, 0.023),
        ], ear=0.54),
        width=0.044, thickness=0.017, samples=13,
        root_w=0.94, root_th=0.45, root_embed=0.0062,
        taper_start=0.58, tip_w=0.24, crest=0.23, flute=0.055,
        mid_swell=0.24, soft_tip=True, fold_tension=0.48,
        roll_deg=7.0, tip_curl=Vector((0.004, -0.003, -0.001)),
        clearance=0.0070,
    )

    # 2 broad plush folded drapes sweeping outward & hugging temple rim cleanly
    drapes = [
        ([(10, 80, 0.028), (30, 48, 0.037), (50, 14, 0.035), (62, -16, 0.027), (60, -36, 0.022)], 0.066, 0.021, 0.50, 8.0, Vector((0.005, 0.001, -0.001))),
        ([(16, 78, 0.026), (40, 44, 0.034), (60, 12, 0.032), (70, -18, 0.025), (68, -38, 0.020)], 0.066, 0.0205, 0.48, 9.0, None),
    ]
    for specs, w, th, ft, rl, curl in drapes:
        add_mirrored_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.56),
            width=w, thickness=th, samples=13,
            root_w=0.95, root_th=0.46, root_embed=0.0062,
            taper_start=0.64, tip_w=0.26, crest=0.23, flute=0.060,
            mid_swell=0.24, soft_tip=True, fold_tension=ft,
            roll_deg=rl, tip_curl=curl, clearance=0.0070,
        )

    # Snug cheek-hugging side lock (D) curving softly inward toward jaw ahead of ear rim
    cheek_p0 = skull_pt(base, 44.0, 50.0, 0.026, ear=0.58)
    cheek_p1 = skull_pt(base, 68.0, 14.0, 0.029, ear=0.72)
    cheek_p2 = skull_pt(base, 74.0, -14.0, 0.025, ear=0.76)
    cheek_p3 = Vector((cheek_p2.x * 0.87, cheek_p2.y - 0.011, cheek_len_z))
    add_mirrored_lock(
        bm, uv, base, [cheek_p0, cheek_p1, cheek_p2, cheek_p3],
        width=0.056, thickness=0.0180, samples=12,
        root_w=0.94, root_th=0.45, root_embed=0.0060,
        taper_start=0.58, tip_w=0.22, crest=0.22, flute=0.058,
        mid_swell=0.20, soft_tip=True, fold_tension=0.40,
        tip_curl=Vector((-0.006, -0.005, -0.001)), clearance=0.0066,
    )


def _add_female_crown_lift(bm, uv, base, part_az: float = 0.0) -> None:
    """Plush integrated crown crests sealing the top part line seamlessly."""
    if abs(part_az) < 5.0:
        specs_list = [
            ([(2, 82, 0.029), (26, 72, 0.036), (56, 54, 0.031)], 0.056, 0.0175, None),
            ([(-2, 82, 0.029), (-26, 72, 0.036), (-56, 54, 0.031)], 0.056, 0.0175, None),
            ([(0, 84, 0.029), (180, 68, 0.036), (166, 46, 0.030)], 0.058, 0.0175, None),
        ]
    else:
        specs_list = [
            ([(part_az + 2, 82, 0.029), (part_az - 22, 72, 0.036), (part_az - 56, 54, 0.031)], 0.056, 0.0175, None),
            ([(part_az - 2, 80, 0.029), (part_az + 26, 70, 0.035), (part_az + 60, 52, 0.030)], 0.054, 0.0170, None),
            ([(part_az, 84, 0.029), (180, 68, 0.036), (166, 46, 0.030)], 0.058, 0.0175, None),
        ]
    for specs, w, th, curl in specs_list:
        add_sculpted_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.45),
            width=w, thickness=th, samples=10,
            root_w=0.90, root_th=0.42, root_embed=0.0068,
            taper_start=0.60, tip_w=0.22, crest=0.22, flute=0.058,
            mid_swell=0.22, soft_tip=True, fold_tension=0.35,
            tip_curl=curl, clearance=0.0044, ao_scale=1.0,
        )


def _add_rounded_nape_hug(bm, uv, base, nape_z: float = -0.104) -> None:
    """Smooth plush U-curve inner nape hug overlapping high under gather streams (no flat shelf!)."""
    def _hem(az: float) -> float:
        d = abs(((az - 180.0 + 180.0) % 360.0) - 180.0)
        return nape_z + 0.022 + 0.022 * sm(16.0, 62.0, d)

    add_under_curtain(
        bm, uv, base, az_lo=116.0, az_hi=244.0, z_top=0.018,
        hem_z_fn=_hem,
        hang_out_fn=lambda az, dz: -0.002 + dz * 0.015,
        thickness=0.0105, na=18, nv=7, clearance=0.0042, ear_follow=0.75,
    )
    for idx, az in enumerate([-160, -138, 138, 160, 180]):
        p0 = skull_pt(base, az, 18.0, 0.015, ear=0.76)
        p1 = skull_pt(base, az, -12.0, 0.017, ear=0.76)
        p2 = Vector((p1.x, p1.y + 0.004, nape_z - 0.010))
        add_sculpted_lock(
            bm, uv, base, [p0, p1, p2],
            width=0.068, thickness=0.0160, samples=10,
            root_w=0.94, root_th=0.45, root_embed=0.0056,
            taper_start=0.64, tip_w=0.28, crest=0.17, flute=0.055,
            mid_swell=0.20, soft_tip=True, clearance=0.0042,
            ao_scale=0.93 + 0.04 * (idx % 2),
            hd_splits=1, hd_wisp=False,
        )


# ---------------------------------------------------------------------------
# F1: Stylized One-Side Ear-Tucked Silky Cut + Cobalt-Navy Hairclip
# ---------------------------------------------------------------------------

def build_f1_side_tucked_silky(base: Base) -> Tuple:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    hairline = [(0, 0.072), (26, 0.062), (52, 0.030), (74, -0.020), (96, -0.038), (126, -0.074), (154, -0.098), (180, -0.104)]
    _female_base_shell(bm, uv, base, hairline, part_az=26.0, crown_loft=0.028, part_depth=0.0022)

    def _f1_hem(az: float) -> float:
        d = abs(((az - 180.0 + 180.0) % 360.0) - 180.0)
        return -0.198 + 0.022 * sm(24.0, 82.0, d)

    add_under_curtain(
        bm, uv, base, az_lo=100.0, az_hi=260.0, z_top=0.058,
        hem_z_fn=_f1_hem,
        hang_out_fn=lambda az, dz: 0.009 + dz * 0.058,
        thickness=0.0110, na=22, nv=10, clearance=0.0056, ear_follow=0.75,
    )

    # 7 broad plush crown -> back C-curl waves covering entire dome & shoulder line
    back_azs = [110, 134, 158, 180, -158, -134, -110]
    for idx, az in enumerate(back_azs):
        p0 = skull_pt(base, az, 74.0, 0.022, ear=0.58)
        p1 = skull_pt(base, az, 26.0, 0.026, ear=0.72)
        p2 = skull_pt(base, az, -16.0, 0.023, ear=0.76)
        out_h = Vector((p2.x, p2.y, 0.0)).normalized()
        d_b = abs(((az - 180.0 + 180.0) % 360.0) - 180.0)
        z_end = -0.206 + 0.020 * sm(22.0, 76.0, d_b)
        p3 = Vector((p2.x, p2.y, lerp(p2.z, z_end, 0.56))) + out_h * 0.010
        p4 = Vector((p2.x, p2.y, z_end)) + out_h * 0.002
        add_sculpted_lock(
            bm, uv, base, [p0, p1, p2, p3, p4],
            width=0.078, thickness=0.021, samples=14,
            root_w=0.95, root_th=0.46, root_embed=0.0064,
            taper_start=0.66, tip_w=0.32, crest=0.22, flute=0.060,
            mid_swell=0.22, soft_tip=True, fold_tension=0.32,
            clearance=0.0060, ao_scale=0.94 + 0.05 * (idx % 2),
        )

    # Sleek +X ear-tucked side: 3 broad folded ribbons hugging measured female ear rim
    # (anterior az 81-90, top helix el +6..+9, posterior az 123-132 -> blend into back)
    tuck_sweeps = [
        ([(24, 76, 0.026), (50, 44, 0.031), (82, 16, 0.027), (114, 4, 0.023), (140, -18, 0.019)], 0.064, 0.0195, 0.50),
        ([(28, 64, 0.025), (56, 32, 0.029), (88, 10, 0.025), (118, -6, 0.021), (142, -32, 0.018)], 0.060, 0.0185, 0.48),
        ([(28, 52, 0.024), (56, 24, 0.027), (74, -2, 0.023), (78, -26, 0.018)], 0.048, 0.0170, 0.46),
    ]
    for specs, w, th, ft in tuck_sweeps:
        add_sculpted_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.72),
            width=w, thickness=th, samples=13,
            root_w=0.94, root_th=0.45, root_embed=0.0060,
            taper_start=0.64, tip_w=0.28, crest=0.22, flute=0.058,
            mid_swell=0.22, soft_tip=True, fold_tension=ft, clearance=0.0056,
        )

    # Signature USSH cobalt-navy hairclip accent on tucked side (+X, proud above HD split ribbons)
    clip_p = skull_pt(base, 64.0, 24.0, 0.056, ear=0.74)
    clip_n = clip_p.normalized()
    clip_t = Vector((0.35, 0.92, -0.18)).normalized()
    add_hair_clip(bm, uv, clip_p, clip_n, clip_t, length=0.050, width=0.0132, thickness=0.0076, mat_index=1)

    # Big -X draped side: 1 slender comma wisp curving off the eye + 3 broad folded sweeping waves
    add_sculpted_lock(
        bm, uv, base,
        skull_guide(base, [
            (28, 80, 0.030),
            (2, 52, 0.038),
            (-24, 20, 0.036),
            (-44, -10, 0.029),
            (-48, -32, 0.023),
        ], ear=0.58),
        width=0.044, thickness=0.017, samples=14,
        root_w=0.94, root_th=0.45, root_embed=0.0064,
        taper_start=0.58, tip_w=0.24, crest=0.23, flute=0.056,
        mid_swell=0.24, soft_tip=True, fold_tension=0.52,
        roll_deg=-7.0, clearance=0.0068,
    )
    drape_bangs = [
        ([(28, 78, 0.029), (-10, 48, 0.036), (-42, 16, 0.033), (-60, -18, 0.026), (-60, -44, 0.020)], 0.070, 0.022, -8.0, 0.52),
        ([(24, 76, 0.028), (-28, 44, 0.035), (-62, 12, 0.031), (-76, -22, 0.024), (-74, -50, 0.019)], 0.068, 0.0215, -8.0, 0.52),
        ([(28, 84, 0.030), (-8, 68, 0.038), (-56, 46, 0.034), (-98, 22, 0.026)], 0.078, 0.0235, 0.0, 0.48),
    ]
    for specs, w, th, rl, ft in drape_bangs:
        add_sculpted_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.60),
            width=w, thickness=th, samples=14,
            root_w=0.95, root_th=0.46, root_embed=0.0064,
            taper_start=0.64, tip_w=0.26, crest=0.24, flute=0.060,
            mid_swell=0.25, soft_tip=True, fold_tension=ft,
            roll_deg=rl, clearance=0.0064,
        )

    _add_female_crown_lift(bm, uv, base, part_az=26.0)
    return finalize_sculpted_mesh("char_hair_f01_side_tucked_silky", bm, base)


# ---------------------------------------------------------------------------
# F2: Fluffy Mid-High Twintails (Folded Curtain + Plush Pixar Tails)
# ---------------------------------------------------------------------------

def build_f2_fluffy_twintails(base: Base) -> Tuple:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    hairline = [(0, 0.074), (24, 0.066), (48, 0.034), (72, -0.020), (96, -0.042), (126, -0.070), (154, -0.090), (180, -0.094)]
    _female_base_shell(bm, uv, base, hairline, part_az=0.0, crown_loft=0.028, part_depth=0.0022)
    _add_symmetrical_folded_curtain_bangs(bm, uv, base, cheek_len_z=-0.098)

    anc_l = skull_pt(base, 128.0, 24.0, 0.022, ear=0.25)
    anc_r = Vector((-anc_l.x, anc_l.y, anc_l.z))
    dir_l = Vector((0.68, 0.70, 0.20)).normalized()
    dir_r = Vector((-0.68, 0.70, 0.20)).normalized()

    # 6 broad plush crown/mid-back -> tie gather waves per side (zero flat mid-back shelf!)
    for az_off, el in ((66, 52), (94, 4), (116, 62), (140, 26), (160, 56), (174, 8)):
        add_gather_stream(
            bm, uv, base, az_off, el, anc_l,
            width=0.072, thickness=0.020, loft_start=0.020, loft_mid=0.025,
            samples=9, ear_follow=0.84, clearance=0.0070,
            crest=0.22, flute=0.058, mid_swell=0.22, fold_tension=0.38,
        )
        add_gather_stream(
            bm, uv, base, -az_off, el, anc_r,
            width=0.072, thickness=0.020, loft_start=0.020, loft_mid=0.025,
            samples=9, ear_follow=0.84, clearance=0.0070,
            crest=0.22, flute=0.058, mid_swell=0.22, fold_tension=0.38,
        )

    add_sculpted_tail(
        bm, uv, base, anc_l, dir_l,
        length=0.172, bulge=0.052, back_arch=0.068,
        tie_radius=0.024, tie_tube_r=0.0082,
        clump_count=5, flare=0.014, samples=10, side_sign=1.0, soft_tip=True,
        lock_thickness=0.0185, crest=0.23, flute=0.060, mid_swell=0.26,
    )
    add_sculpted_tail(
        bm, uv, base, anc_r, dir_r,
        length=0.172, bulge=0.052, back_arch=0.068,
        tie_radius=0.024, tie_tube_r=0.0082,
        clump_count=5, flare=0.014, samples=10, side_sign=-1.0, soft_tip=True,
        lock_thickness=0.0185, crest=0.23, flute=0.060, mid_swell=0.26,
    )

    _add_rounded_nape_hug(bm, uv, base, nape_z=-0.104)
    _add_female_crown_lift(bm, uv, base, part_az=0.0)
    return finalize_sculpted_mesh("char_hair_f02_fluffy_twintails", bm, base)


# ---------------------------------------------------------------------------
# F3: Plush Swirled Low Twin Buns (Folded Curtain + Plush Pixar Buns)
# ---------------------------------------------------------------------------

def build_f3_low_twin_buns(base: Base) -> Tuple:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    hairline = [(0, 0.074), (26, 0.064), (50, 0.032), (74, -0.022), (98, -0.046), (128, -0.078), (156, -0.102), (180, -0.108)]
    _female_base_shell(bm, uv, base, hairline, part_az=0.0, crown_loft=0.028, part_depth=0.0022)
    _add_symmetrical_folded_curtain_bangs(bm, uv, base, cheek_len_z=-0.090)

    anc_l = skull_pt(base, 124.0, -18.0, 0.020, ear=0.22)
    anc_r = Vector((-anc_l.x, anc_l.y, anc_l.z))
    dir_l = Vector((0.76, 0.62, -0.18)).normalized()
    dir_r = Vector((-0.76, 0.62, -0.18)).normalized()

    # 6 broad plush parallel diagonal gather waves per side into low buns (no X-crease!)
    for az_off, el in ((68, 52), (96, 12), (116, 64), (142, 66), (164, 52), (172, 16)):
        add_gather_stream(
            bm, uv, base, az_off, el, anc_l,
            width=0.070, thickness=0.0195, loft_start=0.020, loft_mid=0.024,
            samples=10, ear_follow=0.80, clearance=0.0058,
            crest=0.21, flute=0.056, mid_swell=0.22, fold_tension=0.38,
        )
        add_gather_stream(
            bm, uv, base, -az_off, el, anc_r,
            width=0.070, thickness=0.0195, loft_start=0.020, loft_mid=0.024,
            samples=10, ear_follow=0.80, clearance=0.0058,
            crest=0.21, flute=0.056, mid_swell=0.22, fold_tension=0.38,
        )

    add_sculpted_bun(
        bm, uv, base, anc_l, dir_l,
        bun_radius=0.042, tie_radius=0.025, tie_tube_r=0.0084, wrap_count=6,
        lock_thickness=0.017, crest=0.23, flute=0.060, mid_swell=0.22,
    )
    add_sculpted_bun(
        bm, uv, base, anc_r, dir_r,
        bun_radius=0.042, tie_radius=0.025, tie_tube_r=0.0084, wrap_count=6,
        lock_thickness=0.017, crest=0.23, flute=0.060, mid_swell=0.22,
    )

    add_under_curtain(
        bm, uv, base, az_lo=128.0, az_hi=232.0, z_top=0.008,
        hem_z_fn=lambda az: -0.114 + 0.018 * sm(14.0, 48.0, abs(((az - 180.0 + 180.0) % 360.0) - 180.0)),
        hang_out_fn=lambda az, dz: -0.002 + dz * 0.01,
        thickness=0.0105, na=16, nv=7, clearance=0.0040, ear_follow=0.75,
    )

    _add_female_crown_lift(bm, uv, base, part_az=0.0)
    return finalize_sculpted_mesh("char_hair_f03_low_twin_buns", bm, base)


# ---------------------------------------------------------------------------
# F4: Elegant Half-Up Layered Waves (7/3 Folded Bangs + Plush Waves)
# ---------------------------------------------------------------------------

def build_f4_half_up_layered(base: Base) -> Tuple:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    hairline = [(0, 0.066), (26, 0.058), (52, 0.030), (74, -0.022), (98, -0.044), (126, -0.072), (154, -0.092), (180, -0.096)]
    _female_base_shell(bm, uv, base, hairline, part_az=26.0, crown_loft=0.028, part_depth=0.0022)

    # 7/3 asymmetric folded bangs:
    # 1 slender arched comma wisp sweeping cleanly over -X brow corner (zero eye blockage / clipping!)
    add_sculpted_lock(
        bm, uv, base,
        skull_guide(base, [
            (26, 78, 0.031),
            (6, 52, 0.040),
            (-18, 24, 0.039),
            (-42, -2, 0.033),
            (-54, -22, 0.027),
        ], ear=0.52),
        width=0.046, thickness=0.018, samples=14,
        root_w=0.94, root_th=0.45, root_embed=0.0064,
        taper_start=0.58, tip_w=0.24, crest=0.23, flute=0.056,
        mid_swell=0.24, soft_tip=True, fold_tension=0.54,
        roll_deg=-7.0, tip_curl=Vector((-0.006, -0.002, -0.001)),
        clearance=0.0072,
    )
    # 2 broad lifted-folded sweeps on big -X side + 2 sleeker sweeps on +X side
    sweeps = [
        ([(28, 76, 0.030), (-10, 48, 0.037), (-40, 16, 0.035), (-58, -16, 0.028), (-60, -40, 0.022)], 0.068, 0.022, -8.0, 0.54, Vector((-0.006, 0.002, -0.001))),
        ([(24, 74, 0.029), (-26, 44, 0.035), (-58, 12, 0.032), (-72, -20, 0.025), (-70, -48, 0.020)], 0.064, 0.0215, -9.0, 0.52, None),
        ([(24, 76, 0.029), (44, 46, 0.035), (60, 12, 0.032), (66, -20, 0.025), (62, -44, 0.020)], 0.062, 0.021, 8.0, 0.52, Vector((0.005, 0.002, -0.001))),
        ([(26, 72, 0.027), (54, 42, 0.033), (70, 10, 0.029), (74, -22, 0.023), (70, -46, 0.019)], 0.058, 0.0195, 9.0, 0.48, None),
    ]
    for specs, w, th, rl, ft, curl in sweeps:
        add_sculpted_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.54),
            width=w, thickness=th, samples=14,
            root_w=0.95, root_th=0.46, root_embed=0.0064,
            taper_start=0.64, tip_w=0.26, crest=0.23, flute=0.060,
            mid_swell=0.24, soft_tip=True, fold_tension=ft,
            roll_deg=rl, tip_curl=curl, clearance=0.0070,
        )

    # Snug cheek-framing side locks (D) wrapping cleanly ahead of measured female ear rim
    add_mirrored_lock(
        bm, uv, base,
        [skull_pt(base, 48, 46, 0.027, ear=0.58), skull_pt(base, 72, 12, 0.030, ear=0.72), skull_pt(base, 76, -16, 0.026, ear=0.74), Vector((0.104, -0.046, -0.094))],
        width=0.056, thickness=0.0185, samples=12,
        root_w=0.94, root_th=0.45, root_embed=0.0060,
        taper_start=0.60, tip_w=0.24, crest=0.22, flute=0.058,
        mid_swell=0.21, soft_tip=True, fold_tension=0.42, clearance=0.0070,
    )

    anchor = skull_pt(base, 180.0, 2.0, 0.023, ear=0.0)
    axis_dir = Vector((0.0, 0.94, -0.34)).normalized()
    for az, el in ((70, 48), (110, 48), (148, 58)):
        add_gather_stream(
            bm, uv, base, az, el, anchor,
            width=0.064, thickness=0.020, loft_start=0.022, loft_mid=0.026,
            samples=11, ear_follow=0.74, clearance=0.0056,
            crest=0.22, flute=0.060, mid_swell=0.22, fold_tension=0.46,
        )
        add_gather_stream(
            bm, uv, base, -az, el, anchor,
            width=0.064, thickness=0.020, loft_start=0.022, loft_mid=0.026,
            samples=11, ear_follow=0.74, clearance=0.0056,
            crest=0.22, flute=0.060, mid_swell=0.22, fold_tension=0.46,
        )

    add_sculpted_tail(
        bm, uv, base, anchor, axis_dir,
        length=0.146, bulge=0.045, back_arch=0.058,
        tie_radius=0.023, tie_tube_r=0.0080,
        clump_count=6, flare=0.014, samples=11, soft_tip=True,
        lock_thickness=0.0185, crest=0.23, flute=0.060, mid_swell=0.26,
    )

    def _f4_hem(az: float) -> float:
        d = abs(((az - 180.0 + 180.0) % 360.0) - 180.0)
        return -0.232 + 0.028 * sm(24.0, 74.0, d)

    add_under_curtain(
        bm, uv, base, az_lo=108.0, az_hi=252.0, z_top=0.010,
        hem_z_fn=_f4_hem,
        hang_out_fn=lambda az, dz: 0.010 + dz * 0.072,
        thickness=0.0110, na=20, nv=10, clearance=0.0060, ear_follow=0.75,
    )

    wave_azs = [116, 138, 160, 180, -160, -138, -116]
    for idx, az in enumerate(wave_azs):
        p0 = skull_pt(base, az, 24.0, 0.020, ear=0.76)
        p1 = skull_pt(base, az, -18.0, 0.022, ear=0.76)
        out_h = Vector((p1.x, p1.y, 0.0)).normalized()
        out_side = Vector((out_h.x, 0.0, 0.0))
        d_back = abs(((az - 180.0 + 180.0) % 360.0) - 180.0)
        z_end = -0.246 + 0.022 * sm(20.0, 70.0, d_back) - (0.004 if idx % 2 == 0 else 0.0)
        p2 = Vector((p1.x, p1.y, -0.145)) + out_h * 0.022 + out_side * 0.006
        p3 = Vector((p1.x, p1.y, z_end)) + out_h * 0.024 + out_side * 0.010
        add_sculpted_lock(
            bm, uv, base, [p0, p1, p2, p3],
            width=0.078, thickness=0.021, samples=14,
            root_w=0.95, root_th=0.46, root_embed=0.0062,
            taper_start=0.68, tip_w=0.34, crest=0.22, flute=0.060,
            mid_swell=0.24, soft_tip=True, fold_tension=0.34,
            tip_curl=out_h * 0.005 + out_side * 0.003,
            clearance=0.0066, ao_scale=0.93 + 0.06 * (idx % 2),
        )

    _add_female_crown_lift(bm, uv, base, part_az=26.0)
    return finalize_sculpted_mesh("char_hair_f04_half_up_layered", bm, base)


FEMALE_BUILDERS: Dict[str, Tuple[str, str, str, Callable]] = {
    "hair_f01_side_tucked_silky": ("F1", "Side-Tucked Silky + Clip", "stylized_tuck", build_f1_side_tucked_silky),
    "hair_f02_fluffy_twintails": ("F2", "Fluffy Twintails (Folded C)", "female_hair2.png", build_f2_fluffy_twintails),
    "hair_f03_low_twin_buns": ("F3", "Swirled Twin Buns (Folded C)", "female_hair3.png", build_f3_low_twin_buns),
    "hair_f04_half_up_layered": ("F4", "Half-Up Layered (Pixar v4)", "female_hair4.png", build_f4_half_up_layered),
}
