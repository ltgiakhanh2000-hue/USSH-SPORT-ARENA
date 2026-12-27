"""4 Upgraded Stylized Anime Female Hairstyles (v3.2 — Soft Rounded G, Symmetrical Long C, Buoyant A & New F1).

Implements ALL 5 female user refinements:
  1. Smooth rounded G ends (`soft_tip=True`) — ZERO sharp icicle tips!
  2. Symmetrical 2-part (B) longer face-framing curtain bangs (C) sweeping left & right (F2/F3).
  3. Buoyant voluminous crown A (`crown_loft 0.022-0.026`) + delicate L4 lift accents.
  4. Seamless C->D temple bridge closing bare forehead-corner skin gaps (F2/F3/F4).
  5. NEW F1 `hair_f01_side_tucked_silky` — stylized one-side ear-tucked shoulder-length cut
     with a crisp cobalt-navy hairclip (`mat_accent`) replacing `hair_f01_low_mini_ponytail`!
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
    crown_loft: float = 0.023,
    part_depth: float = 0.0050,
    flute_count: int = 22,
) -> None:
    def thick(az: float, el: float) -> float:
        t_top = sm(8.0, 74.0, el)
        t_back = sm(62.0, 145.0, abs(az))
        return 0.0076 + crown_loft * t_top * 0.72 + 0.0068 * t_back

    build_sculpted_crown_shell(
        bm, uv_layer, base, hairline, thick,
        part_az=part_az, part_depth=part_depth,
        flute_count=flute_count, flute_amp=0.0012,
        na=34, nv=9, inner_margin=0.0022, ear_follow=0.58,
    )


def _add_symmetrical_long_curtain_bangs(bm, uv, base, cheek_len_z: float = -0.095) -> None:
    """Strictly symmetrical 2-part (B=0) LONG curtain bangs (C) seamlessly bridged to D.

    Wider clearance clears female asymmetric L-eye (+X protrudes ~8 mm further forward!)
    so ZERO stray strand crosses either iris!
    """
    bangs = [
        # Inner main long sweeping drape parting symmetrically wider outside both eyes
        ([(10, 78, 0.025), (24, 48, 0.033), (40, 14, 0.032), (50, -14, 0.026), (54, -34, 0.020)], 0.056, 0.0120, 8.0, Vector((0.007, -0.003, -0.002))),
        # Secondary outer curtain layer hugging right behind inner drape
        ([(14, 76, 0.024), (30, 46, 0.031), (46, 14, 0.030), (58, -16, 0.024), (60, -38, 0.019)], 0.056, 0.0118, 10.0, Vector((0.005, 0.002, -0.002))),
        # Dedicated temple-corner bridge connecting C seamlessly straight into D!
        ([(20, 74, 0.023), (40, 44, 0.029), (56, 14, 0.027), (64, -16, 0.022), (62, -36, 0.018)], 0.056, 0.0116, 10.0, None),
    ]
    for specs, w, th, rl, curl in bangs:
        add_mirrored_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.52),
            width=w, thickness=th, samples=11,
            root_w=0.92, root_th=0.44, root_embed=0.0062,
            taper_start=0.60, tip_w=0.22, crest=0.15, flute=0.09,
            mid_swell=0.16, soft_tip=True, roll_deg=rl, tip_curl=curl, clearance=0.0062,
        )

    # Smooth cheek-hugging side locks (D) continuing straight down from temple bridge
    cheek_p0 = skull_pt(base, 44.0, 48.0, 0.023, ear=0.58)
    cheek_p1 = skull_pt(base, 64.0, 14.0, 0.026, ear=0.78)
    cheek_p2 = skull_pt(base, 66.0, -16.0, 0.022, ear=0.80)
    cheek_p3 = Vector((cheek_p2.x * 0.90, cheek_p2.y - 0.008, cheek_len_z))
    add_mirrored_lock(
        bm, uv, base, [cheek_p0, cheek_p1, cheek_p2, cheek_p3],
        width=0.050, thickness=0.0116, samples=10,
        root_w=0.92, root_th=0.44, root_embed=0.0060,
        taper_start=0.58, tip_w=0.24, crest=0.15, flute=0.09,
        mid_swell=0.15, soft_tip=True,
        tip_curl=Vector((-0.005, -0.004, -0.002)), clearance=0.0056,
    )


def _add_female_crown_lift(bm, uv, base, part_az: float = 0.0) -> None:
    """L4 soft flush crown volume crests at A (NO floating wing flaps!)."""
    if abs(part_az) < 5.0:
        add_crown_accents(bm, uv, base, [
            ([(6, 82, 0.024), (26, 72, 0.032), (54, 56, 0.028)], 0.042, 0.010, None),
            ([(-6, 82, 0.024), (-26, 72, 0.032), (-54, 56, 0.028)], 0.042, 0.010, None),
            ([(0, 82, 0.024), (180, 68, 0.032), (166, 48, 0.026)], 0.044, 0.010, None),
        ])
    else:
        add_crown_accents(bm, uv, base, [
            ([(part_az, 82, 0.024), (part_az - 22, 72, 0.032), (part_az - 54, 56, 0.028)], 0.042, 0.010, None),
            ([(part_az + 4, 80, 0.024), (part_az + 26, 70, 0.031), (part_az + 58, 54, 0.027)], 0.040, 0.010, None),
            ([(part_az - 4, 82, 0.024), (180, 68, 0.032), (166, 48, 0.026)], 0.042, 0.010, None),
        ])


def _add_rounded_nape_hug(bm, uv, base, nape_z: float = -0.104, seed: int = 501) -> None:
    """Soft rounded U-curve inner nape coverage with rounded plush lower tufts (ZERO sharp tips!)."""
    def _hem(az: float) -> float:
        d = abs(((az - 180.0 + 180.0) % 360.0) - 180.0)
        return nape_z + 0.024 + 0.022 * sm(16.0, 62.0, d)

    add_under_curtain(
        bm, uv, base, az_lo=118.0, az_hi=242.0, z_top=-0.010,
        hem_z_fn=_hem,
        hang_out_fn=lambda az, dz: -0.002 + dz * 0.015,
        thickness=0.0085, na=16, nv=6, clearance=0.0040, ear_follow=0.75,
    )
    for idx, az in enumerate([-162, -142, -124, 124, 142, 162, 180]):
        p0 = skull_pt(base, az, -8.0, 0.011, ear=0.78)
        p1 = skull_pt(base, az, -32.0, 0.012, ear=0.78)
        p2 = Vector((p1.x, p1.y + 0.004, nape_z - 0.012))
        add_sculpted_lock(
            bm, uv, base, [p0, p1, p2],
            width=0.048, thickness=0.0106, samples=8,
            root_w=0.92, root_th=0.44, root_embed=0.0052,
            taper_start=0.60, tip_w=0.26, crest=0.14, flute=0.08,
            soft_tip=True, clearance=0.0038, ao_scale=0.90 + 0.04 * (idx % 2),
        )


# ---------------------------------------------------------------------------
# NEW F1: Stylized One-Side Ear-Tucked Silky Cut (Replaces Low Mini Ponytail)
# ---------------------------------------------------------------------------

def build_f1_side_tucked_silky(base: Base) -> Tuple:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    hairline = [(0, 0.076), (28, 0.066), (54, 0.034), (74, -0.022), (98, -0.046), (128, -0.078), (156, -0.098), (180, -0.104)]
    _female_base_shell(bm, uv, base, hairline, part_az=28.0, crown_loft=0.024, part_depth=0.0052)

    # L0: Soft recessed shoulder-length back & side-left curtain (rounded hem!)
    def _f1_hem(az: float) -> float:
        d = abs(((az - 180.0 + 180.0) % 360.0) - 180.0)
        return -0.196 + 0.022 * sm(24.0, 82.0, d)

    add_under_curtain(
        bm, uv, base, az_lo=100.0, az_hi=260.0, z_top=0.056,
        hem_z_fn=_f1_hem,
        hang_out_fn=lambda az, dz: 0.008 + dz * 0.055,
        thickness=0.0095, na=20, nv=9, clearance=0.0052, ear_follow=0.75,
    )

    # L1: Silky cohesive C-curl shoulder-length back drape (soft rounded ends!)
    back_azs = [108, 128, 148, 166, 180, -166, -148, -128, -108]
    for idx, az in enumerate(back_azs):
        p0 = skull_pt(base, az, 68.0, 0.015, ear=0.60)
        p1 = skull_pt(base, az, 26.0, 0.021, ear=0.74)
        p2 = skull_pt(base, az, -16.0, 0.018, ear=0.78)
        out_h = Vector((p2.x, p2.y, 0.0)).normalized()
        d_b = abs(((az - 180.0 + 180.0) % 360.0) - 180.0)
        z_end = -0.206 + 0.020 * sm(22.0, 76.0, d_b)
        p3 = Vector((p2.x, p2.y, lerp(p2.z, z_end, 0.56))) + out_h * 0.016
        # Gentle inward C-curl at the rounded tips (zero spikes!)
        p4 = Vector((p2.x, p2.y, z_end)) + out_h * 0.004
        add_sculpted_lock(
            bm, uv, base, [p0, p1, p2, p3, p4],
            width=0.060, thickness=0.0124, samples=11,
            root_w=0.94, root_th=0.44, root_embed=0.0062,
            taper_start=0.64, tip_w=0.28, crest=0.15, flute=0.09,
            mid_swell=0.18, soft_tip=True, clearance=0.0056,
            ao_scale=0.93 + 0.06 * (idx % 2),
        )

    # L2 RIGHT/CHARACTER-LEFT (+X, TUCKED SIDE): sleekly sweeps back & behind ear!
    tuck_sweeps = [
        ([(28, 72, 0.022), (48, 44, 0.026), (72, 18, 0.024), (104, 0, 0.019), (124, -18, 0.016)], 0.054, 0.0118),
        ([(34, 62, 0.021), (56, 30, 0.024), (82, 6, 0.022), (108, -12, 0.018), (126, -32, 0.015)], 0.050, 0.0114),
        # Soft thin wisp framing just in front of tucked temple/cheek corner
        ([(32, 54, 0.021), (50, 26, 0.024), (62, -2, 0.020), (62, -28, 0.016)], 0.036, 0.0102),
    ]
    for specs, w, th in tuck_sweeps:
        add_sculpted_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.78),
            width=w, thickness=th, samples=10,
            root_w=0.92, root_th=0.44, root_embed=0.0058,
            taper_start=0.60, tip_w=0.24, crest=0.15, flute=0.09,
            soft_tip=True, clearance=0.0040,
        )

    # Crisp stylized USSH cobalt-navy hairclip accent on the tucked side (+X, above ear)
    clip_p = skull_pt(base, 64.0, 22.0, 0.034, ear=0.78)
    clip_n = clip_p.normalized()
    clip_t = Vector((0.35, 0.92, -0.18)).normalized()
    add_hair_clip(bm, uv, clip_p, clip_n, clip_t, length=0.046, width=0.0115, thickness=0.0065, mat_index=1)

    # L2 & L3 LEFT/VIEWER-LEFT (-X, DRAPED SIDE): lush long sweeping bangs + cheek curtain
    drape_bangs = [
        ([(28, 78, 0.025), (4, 48, 0.031), (-24, 18, 0.029), (-44, -14, 0.024), (-48, -42, 0.018)], 0.060, 0.0122, -8.0),
        ([(24, 76, 0.024), (-12, 46, 0.030), (-40, 14, 0.028), (-58, -22, 0.022), (-58, -52, 0.017)], 0.058, 0.0120, -10.0),
        ([(16, 72, 0.023), (-24, 44, 0.028), (-54, 12, 0.026), (-68, -24, 0.021), (-68, -56, 0.016)], 0.054, 0.0116, -10.0),
        # Gentle cheek-hugging long side frame on draped side
        ([(20, 74, 0.023), (-44, 42, 0.028), (-76, 10, 0.025), (-82, -26, 0.020), (-78, -60, 0.015)], 0.054, 0.0116, -8.0),
        # Soft crown-top flow bridging both halves seamlessly
        ([(28, 84, 0.026), (-6, 68, 0.032), (-52, 48, 0.029), (-92, 24, 0.022)], 0.060, 0.0122, 0.0),
    ]
    for specs, w, th, rl in drape_bangs:
        add_sculpted_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.60),
            width=w, thickness=th, samples=11,
            root_w=0.92, root_th=0.44, root_embed=0.0060,
            taper_start=0.60, tip_w=0.22, crest=0.15, flute=0.09,
            mid_swell=0.16, soft_tip=True, roll_deg=rl, clearance=0.0038,
        )

    _add_female_crown_lift(bm, uv, base, part_az=28.0)
    return finalize_sculpted_mesh("char_hair_f01_side_tucked_silky", bm, base)


# ---------------------------------------------------------------------------
# F2: Fluffy Mid-High Twintails (Ref: female_hair2.png — Long Symmetrical C + Soft G)
# ---------------------------------------------------------------------------

def build_f2_fluffy_twintails(base: Base) -> Tuple:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    hairline = [(0, 0.078), (24, 0.070), (48, 0.038), (72, -0.020), (96, -0.042), (126, -0.070), (154, -0.090), (180, -0.094)]
    _female_base_shell(bm, uv, base, hairline, part_az=0.0, crown_loft=0.024, part_depth=0.0056)
    _add_symmetrical_long_curtain_bangs(bm, uv, base, cheek_len_z=-0.098)

    anc_l = skull_pt(base, 128.0, 24.0, 0.018, ear=0.25)
    anc_r = Vector((-anc_l.x, anc_l.y, anc_l.z))
    dir_l = Vector((0.68, 0.70, 0.20)).normalized()
    dir_r = Vector((-0.68, 0.70, 0.20)).normalized()

    for az_off, el in ((66, 52), (88, 24), (116, 62), (144, 68), (164, 68), (174, 24)):
        add_gather_stream(bm, uv, base, az_off, el, anc_l, width=0.052, thickness=0.0114, loft_start=0.016, loft_mid=0.020, samples=9, ear_follow=0.92, clearance=0.0058)
        add_gather_stream(bm, uv, base, -az_off, el, anc_r, width=0.052, thickness=0.0114, loft_start=0.016, loft_mid=0.020, samples=9, ear_follow=0.92, clearance=0.0058)

    # Plush rounded twintails (`soft_tip=True` eliminates sharp spikes at G!)
    add_sculpted_tail(
        bm, uv, base, anc_l, dir_l,
        length=0.172, bulge=0.049, back_arch=0.068,
        tie_radius=0.023, tie_tube_r=0.0080,
        clump_count=7, flare=0.014, samples=10, side_sign=1.0, soft_tip=True,
    )
    add_sculpted_tail(
        bm, uv, base, anc_r, dir_r,
        length=0.172, bulge=0.049, back_arch=0.068,
        tie_radius=0.023, tie_tube_r=0.0080,
        clump_count=7, flare=0.014, samples=10, side_sign=-1.0, soft_tip=True,
    )

    _add_rounded_nape_hug(bm, uv, base, nape_z=-0.104, seed=601)
    _add_female_crown_lift(bm, uv, base, part_az=0.0)
    return finalize_sculpted_mesh("char_hair_f02_fluffy_twintails", bm, base)


# ---------------------------------------------------------------------------
# F3: Plush Swirled Low Twin Buns (Ref: female_hair3.png — Long Symmetrical C + Soft G)
# ---------------------------------------------------------------------------

def build_f3_low_twin_buns(base: Base) -> Tuple:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    hairline = [(0, 0.078), (26, 0.068), (50, 0.036), (74, -0.022), (98, -0.046), (128, -0.078), (156, -0.102), (180, -0.108)]
    _female_base_shell(bm, uv, base, hairline, part_az=0.0, crown_loft=0.024, part_depth=0.0052)

    # Symmetrical longer curtain bangs (C) seamlessly bridged to D (no bare temple corner!)
    _add_symmetrical_long_curtain_bangs(bm, uv, base, cheek_len_z=-0.088)

    anc_l = skull_pt(base, 124.0, -18.0, 0.016, ear=0.22)
    anc_r = Vector((-anc_l.x, anc_l.y, anc_l.z))
    dir_l = Vector((0.76, 0.62, -0.18)).normalized()
    dir_r = Vector((-0.76, 0.62, -0.18)).normalized()

    for az_off, el in ((72, 48), (96, 22), (124, 66), (146, 68), (166, 68), (174, 24)):
        add_gather_stream(bm, uv, base, az_off, el, anc_l, width=0.052, thickness=0.0114, loft_start=0.016, loft_mid=0.020, samples=9, ear_follow=0.84, clearance=0.0052)
        add_gather_stream(bm, uv, base, -az_off, el, anc_r, width=0.052, thickness=0.0114, loft_start=0.016, loft_mid=0.020, samples=9, ear_follow=0.84, clearance=0.0052)

    # Two plush swirled low twin buns with crisp navy rings
    add_sculpted_bun(bm, uv, base, anc_l, dir_l, bun_radius=0.041, tie_radius=0.024, tie_tube_r=0.0082, wrap_count=6)
    add_sculpted_bun(bm, uv, base, anc_r, dir_r, bun_radius=0.041, tie_radius=0.024, tie_tube_r=0.0082, wrap_count=6)

    # Extra soft nape coverage closing bottom-center skin sliver cleanly
    add_under_curtain(
        bm, uv, base, az_lo=130.0, az_hi=230.0, z_top=-0.018,
        hem_z_fn=lambda az: -0.114 + 0.018 * sm(14.0, 48.0, abs(((az - 180.0 + 180.0) % 360.0) - 180.0)),
        hang_out_fn=lambda az, dz: -0.002 + dz * 0.01,
        thickness=0.0085, na=14, nv=6, clearance=0.0038, ear_follow=0.75,
    )

    _add_female_crown_lift(bm, uv, base, part_az=0.0)
    return finalize_sculpted_mesh("char_hair_f03_low_twin_buns", bm, base)


# ---------------------------------------------------------------------------
# F4: Elegant Half-Up Layered Waves (Ref: female_hair4.png — Rounded Soft G + Buoyant A)
# ---------------------------------------------------------------------------

def build_f4_half_up_layered(base: Base) -> Tuple:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    hairline = [(0, 0.068), (28, 0.060), (54, 0.032), (74, -0.022), (98, -0.044), (126, -0.072), (154, -0.092), (180, -0.096)]
    _female_base_shell(bm, uv, base, hairline, part_az=28.0, crown_loft=0.024, part_depth=0.0054)

    # Lush 7/3 side-swept long bangs bridged cleanly into both temples/cheeks
    bangs = [
        ([(28, 76, 0.025), (10, 46, 0.031), (-16, 16, 0.028), (-38, -10, 0.022), (-46, -32, 0.017)], 0.058, 0.0124, -8.0, Vector((-0.007, -0.002, -0.003))),
        ([(24, 72, 0.024), (-8, 44, 0.029), (-36, 12, 0.027), (-54, -20, 0.021), (-56, -42, 0.016)], 0.054, 0.0120, -10.0, Vector((-0.006, 0.002, -0.003))),
        ([(30, 74, 0.024), (48, 44, 0.029), (62, 10, 0.025), (66, -24, 0.019), (62, -48, 0.015)], 0.052, 0.0116, 10.0, Vector((0.005, 0.002, -0.003))),
    ]
    for specs, w, th, rl, curl in bangs:
        add_sculpted_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.48),
            width=w, thickness=th, samples=11,
            root_w=0.92, root_th=0.44, root_embed=0.0060,
            taper_start=0.60, tip_w=0.22, crest=0.15, flute=0.09,
            mid_swell=0.16, soft_tip=True, roll_deg=rl, tip_curl=curl, clearance=0.0038,
        )

    # Seamless cheek-framing side locks (D) closing temple corners
    add_mirrored_lock(
        bm, uv, base,
        [skull_pt(base, 50, 44, 0.022, ear=0.58), skull_pt(base, 68, 12, 0.024, ear=0.76), skull_pt(base, 68, -18, 0.020, ear=0.76), Vector((0.104, -0.042, -0.098))],
        width=0.048, thickness=0.0114, samples=10,
        root_w=0.92, root_th=0.44, root_embed=0.0058,
        taper_start=0.58, tip_w=0.22, crest=0.15, flute=0.09, soft_tip=True,
    )

    # Upper half gathered smoothly into mid-back half-up tie
    anchor = skull_pt(base, 180.0, 2.0, 0.019, ear=0.0)
    axis_dir = Vector((0.0, 0.94, -0.34)).normalized()
    for az, el in ((72, 48), (102, 44), (132, 48), (156, 56)):
        add_gather_stream(bm, uv, base, az, el, anchor, width=0.048, thickness=0.0115, loft_start=0.018, loft_mid=0.020, samples=8, ear_follow=0.75, clearance=0.0046)
        add_gather_stream(bm, uv, base, -az, el, anchor, width=0.048, thickness=0.0115, loft_start=0.018, loft_mid=0.020, samples=8, ear_follow=0.75, clearance=0.0046)

    # Rounded silky half-up ponytail (`soft_tip=True`!)
    add_sculpted_tail(
        bm, uv, base, anchor, axis_dir,
        length=0.146, bulge=0.040, back_arch=0.056,
        tie_radius=0.022, tie_tube_r=0.0078,
        clump_count=6, flare=0.014, samples=10, soft_tip=True,
    )

    # Sleek vertically draping lower layered hair with rounded scalloped hem
    def _f4_hem(az: float) -> float:
        d = abs(((az - 180.0 + 180.0) % 360.0) - 180.0)
        return -0.232 + 0.028 * sm(24.0, 74.0, d)

    add_under_curtain(
        bm, uv, base, az_lo=110.0, az_hi=250.0, z_top=0.005,
        hem_z_fn=_f4_hem,
        hang_out_fn=lambda az, dz: 0.009 + dz * 0.072,
        thickness=0.0095, na=18, nv=9, clearance=0.0058, ear_follow=0.75,
    )

    wave_azs = [114, 130, 146, 162, 180, -162, -146, -130, -114]
    for idx, az in enumerate(wave_azs):
        p0 = skull_pt(base, az, 12.0, 0.015, ear=0.78)
        p1 = skull_pt(base, az, -18.0, 0.016, ear=0.78)
        out_h = Vector((p1.x, p1.y, 0.0)).normalized()
        out_side = Vector((out_h.x, 0.0, 0.0))
        d_back = abs(((az - 180.0 + 180.0) % 360.0) - 180.0)
        z_end = -0.246 + 0.022 * sm(20.0, 70.0, d_back) - (0.005 if idx % 2 == 0 else 0.0)
        p2 = Vector((p1.x, p1.y, -0.145)) + out_h * 0.020 + out_side * 0.006
        p3 = Vector((p1.x, p1.y, z_end)) + out_h * 0.022 + out_side * 0.010
        add_sculpted_lock(
            bm, uv, base, [p0, p1, p2, p3],
            width=0.062, thickness=0.0122, samples=11,
            root_w=0.92, root_th=0.44, root_embed=0.0058,
            taper_start=0.68, tip_w=0.34, crest=0.14, flute=0.08,
            mid_swell=0.16, soft_tip=True,
            tip_curl=out_h * 0.005 + out_side * 0.003,
            clearance=0.0062, ao_scale=0.92 + 0.08 * (idx % 2),
        )

    _add_female_crown_lift(bm, uv, base, part_az=28.0)
    return finalize_sculpted_mesh("char_hair_f04_half_up_layered", bm, base)


FEMALE_BUILDERS: Dict[str, Tuple[str, str, str, Callable]] = {
    "hair_f01_side_tucked_silky": ("F1", "Side-Tucked Silky + Clip", "stylized_tuck", build_f1_side_tucked_silky),
    "hair_f02_fluffy_twintails": ("F2", "Fluffy Twintails (Long C)", "female_hair2.png", build_f2_fluffy_twintails),
    "hair_f03_low_twin_buns": ("F3", "Swirled Twin Buns (Long C)", "female_hair3.png", build_f3_low_twin_buns),
    "hair_f04_half_up_layered": ("F4", "Half-Up Layered (Soft G)", "female_hair4.png", build_f4_half_up_layered),
}
