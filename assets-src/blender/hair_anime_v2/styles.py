"""Four Reference-Inspired Anime Ribbon Hairstyles v3.0 (2 Male + 2 Female).

Inspired directly by the user's 3 uploaded Blender 3D Anime Hair reference sheets:
  - M1  anime_m01_swept_prince   (Ref Image 2 Bottom-Center: 7/3 Swept Prince / College Cut)
  - M2  anime_m02_fluffy_protag  (Ref Image 2 Top-Center + Bottom-Left: Fluffy Layered M-Fringe)
  - F1  anime_f01_silky_hairdown (Ref Image 3 Bottom-Left: Silky Wavy Hair-Down w/ Swept Fringe)
  - F2  anime_f02_high_ponytail  (Ref Image 3 Bottom-Right: Sporty High Ponytail w/ Swept Fringe)

Design discipline:
  - Keep bold sculptural shape & clean layered ribbon definition (NO sawtooth, NO broom bristles!).
  - Full coverage on temples/sideburns/ears/nape (zero bald gaps).
  - Thin blade-like ribbons (width:thickness ~ 5:1-6:1) hugging the skull smoothly.
"""

from __future__ import annotations

import math
from typing import Callable, Dict, List, Tuple

import bmesh
from mathutils import Vector

from core import Base, dirv, interp, lerp, sm
import ribbon_engine as RE


def _make_thick_fn(crown: float, mid: float, side: float, nape: float) -> Callable[[float, float], float]:
    def fn(az: float, el: float) -> float:
        a = abs(az)
        t = lerp(mid, crown, sm(35.0, 82.0, el))
        side_t = lerp(side, nape, sm(100.0, 165.0, a))
        return lerp(side_t, t, sm(-10.0, 42.0, el))
    return fn


def _smooth_ear_lock(
    bm, uv, base, az_start: float, az_mid: float, az_end: float,
    z_tip: float, width: float, thickness: float = 0.010,
    loft: float = 0.020, flair_x: float = 0.0, flair_y: float = 0.0,
    samples: int = 14, taper_start: float = 0.54, tip_w: float = 0.08,
    crest: float = 0.12, ear: float = 0.88, clearance: float = 0.0040,
    mirrored: bool = True, ao_scale: float = 1.0,
):
    az_r = math.radians(az_end)
    sx, cy = math.sin(az_r), -math.cos(az_r)
    r_mid = base.radius(az_end, -8.0, ear=ear) + loft
    pts = RE.mixed_guide(
        base,
        [(az_start, 76, loft * 0.82), (az_mid, 42, loft * 1.12), (az_end, 12, loft * 1.06)],
        [
            (sx * r_mid, cy * r_mid, -0.024),
            (sx * (r_mid - 0.004) + flair_x * 0.45, cy * (r_mid - 0.004) + flair_y * 0.45, lerp(-0.024, z_tip, 0.56)),
            (sx * (r_mid - 0.010) + flair_x, cy * (r_mid - 0.010) + flair_y, z_tip),
        ],
        ear=ear,
    )
    fn = RE.add_mirrored_ribbon if mirrored else RE.add_anime_ribbon
    fn(
        bm, uv, base, pts, width=width, thickness=thickness, samples=samples,
        taper_start=taper_start, tip_w=tip_w, crest=crest, cup=0.14,
        clearance=clearance, ao_scale=ao_scale,
    )


def _swept_female_fringe(bm, uv, base) -> None:
    """Signature silky asymmetric swept anime fringe from Ref Image 3 (shared by F1 & F2!)."""
    # Thin curved backing tucked cleanly high inside the sweep arc (bright clean brow opening!)
    RE.add_under_curtain(
        bm, uv, base,
        az_lo=-44.0, az_hi=40.0, z_top=0.096,
        hem_z_fn=lambda az: interp(az, [(-44.0, 0.018), (-20.0, 0.036), (0.0, 0.050), (22.0, 0.064), (40.0, 0.046)]),
        hang_out_fn=lambda az, dz: 0.0,
        thickness=0.006, na=18, nv=7, clearance=0.0042, ear_follow=0.22,
        ao_top=0.80, ao_bot=0.74, loft_bump=0.011,
    )

    # 5 seamlessly shingled silky flat-curved ribbons sweeping from +30 deg crown across to right temple (-48 deg)
    fringe_locks = [
        # Broad hero sweep across center forehead (grazes right brow gracefully)
        ([(24, 78, 0.016), (6, 56, 0.028), (-14, 32, 0.029), (-30, 12, 0.025), (-42, -4, 0.018)], 0.056, 0.0095, 4, 0.62, 0.14),
        # Mid sweeping layer bridging upper forehead to center brow
        ([(28, 76, 0.016), (12, 52, 0.027), (-4, 28, 0.026), (-18, 12, 0.020)], 0.052, 0.0090, 3, 0.60, 0.12),
        # Inner sweeping ribbon softly framing left side of brow line
        ([(30, 72, 0.015), (20, 48, 0.025), (8, 28, 0.024), (-4, 15, 0.018)], 0.046, 0.0085, 2, 0.58, 0.12),
        # Outer sweeping lock flowing into right cheek sidelock
        ([(22, 80, 0.015), (-4, 60, 0.028), (-28, 36, 0.028), (-46, 12, 0.024), (-54, -14, 0.018)], 0.054, 0.0095, 5, 0.64, 0.14),
        # Left-temple (+az) soft framing lock merging neatly behind left cheek lock
        ([(30, 76, 0.015), (40, 52, 0.026), (48, 28, 0.025), (54, 0, 0.020)], 0.048, 0.0095, -4, 0.60, 0.14),
    ]
    for specs, w, th, roll, ts, tw in fringe_locks:
        RE.add_anime_ribbon(
            bm, uv, base, RE.skull_guide(base, specs, ear=0.28),
            width=w, thickness=th, samples=15, roll_deg=roll,
            taper_start=ts, tip_w=tw, crest=0.10, cup=0.12, clearance=0.0040,
        )


# =====================================================================================
# M1 — anime_m01_swept_prince (Ref Image 2 Bottom-Center: 7/3 Swept Prince Cut)
# =====================================================================================

def build_m01_swept_prince(base: Base) -> Tuple[bmesh.types.BMesh, object]:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # Clean raised 7/3 side-part hairline (zero flat black bar on forehead!)
    hairline = [
        (0.0, 0.068), (28.0, 0.084), (44.0, 0.056), (56.0, 0.018),
        (68.0, -0.022), (82.0, -0.042), (104.0, -0.048), (128.0, -0.062),
        (154.0, -0.074), (180.0, -0.078),
    ]
    RE.build_scalp_cap(
        bm, uv, base, hairline,
        thick_fn=_make_thick_fn(0.017, 0.012, 0.010, 0.012),
        na=44, nv=12, inner_margin=0.0022, ear_follow=0.45,
    )

    RE.add_under_curtain(
        bm, uv, base,
        az_lo=92.0, az_hi=268.0, z_top=0.034,
        hem_z_fn=lambda az: interp(abs(180.0 - abs(az)), [(0.0, -0.128), (36.0, -0.118), (64.0, -0.096), (88.0, -0.074)]),
        hang_out_fn=lambda az, dz: 0.005 + 0.03 * dz,
        thickness=0.009, na=26, nv=11, clearance=0.0040, ear_follow=0.65,
    )

    # 1. Voluminous 7/3 Swept Prince Fringe (Ref Image 2 Bottom-Center: broad arched sweep grazing brow)
    prince_fringe = [
        # Main sweeping hero wave lifting softly at part (+34 deg), gliding across to right brow (-42 deg)
        ([(34, 72, 0.015), (14, 54, 0.032), (-10, 26, 0.031), (-30, 8, 0.025), (-44, -2, 0.018)], 0.058, 0.0100, 4, 0.58, 0.08),
        # Lower sleek sweeping companion lock grazing right-center forehead
        ([(30, 66, 0.016), (8, 42, 0.029), (-12, 18, 0.026), (-26, 6, 0.019)], 0.048, 0.0092, 3, 0.56, 0.08),
        # Outer sweeping side-arch connecting high crown to right temple wing
        ([(34, 78, 0.015), (6, 58, 0.032), (-26, 34, 0.029), (-48, 12, 0.024), (-58, -10, 0.019)], 0.058, 0.0100, 5, 0.60, 0.10),
        # Soft airy top crest swoop
        ([(36, 80, 0.016), (12, 68, 0.032), (-22, 48, 0.029), (-50, 24, 0.024)], 0.056, 0.0100, 2, 0.62, 0.16),
        # Part-side (+az) shorter tucked framing sweep hugging left brow edge
        ([(36, 72, 0.015), (46, 52, 0.027), (54, 26, 0.024), (60, -6, 0.018)], 0.050, 0.0095, -4, 0.56, 0.08),
    ]
    for specs, w, th, roll, ts, tw in prince_fringe:
        RE.add_anime_ribbon(
            bm, uv, base, RE.skull_guide(base, specs, ear=0.25),
            width=w, thickness=th, samples=16, roll_deg=roll,
            taper_start=ts, tip_w=tw, crest=0.10, cup=0.11, clearance=0.0036,
        )

    # 2. Clean Cheek-Hugging Sideburns
    RE.add_mirrored_ribbon(
        bm, uv, base,
        RE.mixed_guide(base, [(50, 68, 0.015), (58, 42, 0.020), (62, 14, 0.018)],
                       [(0.114, -0.044, -0.022), (0.108, -0.040, -0.060), (0.098, -0.034, -0.092)], ear=0.35),
        width=0.038, thickness=0.0095, samples=14, roll_deg=4, taper_start=0.52, tip_w=0.07, crest=0.14, cup=0.15, clearance=0.0036,
    )

    # 3. Sleek Swept-Back Over-Ear Layered Wings (smooth overlap, subtle crisp tips)
    for az_s, az_m, az_e, z_tip, w, loft, fx in [
        (60, 72, 74, -0.092, 0.056, 0.021, 0.003),
        (74, 86, 88, -0.096, 0.060, 0.022, 0.007),
        (88, 100, 104, -0.106, 0.062, 0.022, 0.006),
        (104, 116, 120, -0.118, 0.062, 0.021, 0.004),
        (118, 128, 130, -0.128, 0.062, 0.020, 0.003),
    ]:
        _smooth_ear_lock(bm, uv, base, az_s, az_m, az_e, z_tip, w, loft=loft, flair_x=fx, ear=0.88, crest=0.06)

    # 4. Neat Tapered Layered Anime Nape (silky unified back, crest=0.05)
    for az, z_tip in [(136, -0.126), (150, -0.138), (165, -0.144), (180, -0.146), (-165, -0.144), (-150, -0.138), (-136, -0.126)]:
        az_r = math.radians(az)
        sx, cy = math.sin(az_r), -math.cos(az_r)
        pts = RE.mixed_guide(
            base,
            [(az, 74, 0.015), (az, 44, 0.021), (az, 12, 0.021), (az, -16, 0.018)],
            [
                (sx * 0.118, cy * 0.128, -0.086),
                (sx * 0.106, cy * 0.116, lerp(-0.086, z_tip, 0.56)),
                (sx * 0.098, cy * 0.108, z_tip),
            ],
            ear=0.55,
        )
        RE.add_anime_ribbon(
            bm, uv, base, pts, width=0.064, thickness=0.010, samples=15,
            taper_start=0.58, tip_w=0.12, crest=0.05, cup=0.07, clearance=0.0040, ao_scale=0.96,
        )

    for az, z_tip in [(144, -0.122), (162, -0.132), (180, -0.136), (-162, -0.132), (-144, -0.122)]:
        az_r = math.radians(az)
        sx, cy = math.sin(az_r), -math.cos(az_r)
        pts = RE.mixed_guide(
            base,
            [(az, 82, 0.015), (az, 50, 0.024), (az, 16, 0.024), (az, -12, 0.022)],
            [
                (sx * 0.126, cy * 0.136, lerp(-0.050, z_tip, 0.65)),
                (sx * 0.116, cy * 0.126, z_tip),
            ],
            ear=0.60,
        )
        RE.add_anime_ribbon(
            bm, uv, base, pts, width=0.064, thickness=0.0095, samples=14,
            taper_start=0.58, tip_w=0.12, crest=0.06, cup=0.07, clearance=0.0042, ao_scale=1.0,
        )

    return bm, uv


# =====================================================================================
# M2 — anime_m02_fluffy_protag (Ref Image 2 Top-Center + Bottom-Left: M-Shape Fluffy Layered)
# =====================================================================================

def build_m02_fluffy_protag(base: Base) -> Tuple[bmesh.types.BMesh, object]:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # Clean open hairline (NO flat dark forehead backing bar behind M-fringe tips!)
    hairline = [
        (0.0, 0.068), (22.0, 0.064), (42.0, 0.040), (56.0, 0.008),
        (68.0, -0.028), (82.0, -0.044), (104.0, -0.050), (128.0, -0.064),
        (154.0, -0.076), (180.0, -0.080),
    ]
    RE.build_scalp_cap(
        bm, uv, base, hairline,
        thick_fn=_make_thick_fn(0.018, 0.013, 0.010, 0.012),
        na=44, nv=12, inner_margin=0.0022, ear_follow=0.45,
    )

    RE.add_under_curtain(
        bm, uv, base,
        az_lo=90.0, az_hi=270.0, z_top=0.036,
        hem_z_fn=lambda az: interp(abs(180.0 - abs(az)), [(0.0, -0.136), (36.0, -0.126), (64.0, -0.102), (90.0, -0.076)]),
        hang_out_fn=lambda az, dz: 0.008 + 0.09 * dz,
        thickness=0.010, na=28, nv=11, clearance=0.0040, ear_follow=0.65,
    )

    # 1. Iconic Anime M-Shape Fluffy Layered Fringe (soft wider leaf tips, bright natural skin peeks!)
    m_fringe = [
        # Central hero converging leaf clump dipping softly between eyes
        ([(1, 78, 0.017), (1, 52, 0.030), (0, 26, 0.029), (-1, 2, 0.020)], 0.062, 0.0100, 0.0, 0.68, 0.14),
        # Left & right curved flanking side-bangs grazing brow & curving inward gently
        ([(15, 78, 0.016), (17, 52, 0.030), (19, 26, 0.028), (15, 5, 0.020)], 0.058, 0.0095, -4.0, 0.68, 0.14),
        ([(-15, 78, 0.016), (-17, 52, 0.030), (-19, 26, 0.028), (-15, 5, 0.020)], 0.058, 0.0095, 4.0, 0.68, 0.14),
        # Outer framing wing-bangs sweeping smoothly into cheek sidelocks
        ([(27, 78, 0.016), (34, 50, 0.028), (40, 24, 0.027), (46, -4, 0.020)], 0.058, 0.0100, -5.0, 0.66, 0.14),
        ([(-27, 78, 0.016), (-34, 50, 0.028), (-40, 24, 0.027), (-46, -4, 0.020)], 0.058, 0.0100, 5.0, 0.66, 0.14),
        # Soft airy upper crown arches
        ([(0, 86, 0.018), (8, 72, 0.031), (24, 50, 0.029), (36, 28, 0.024)], 0.054, 0.0095, -2.0, 0.62, 0.16),
        ([(0, 86, 0.018), (-8, 72, 0.031), (-24, 50, 0.029), (-36, 28, 0.024)], 0.054, 0.0095, 2.0, 0.62, 0.16),
    ]
    for specs, w, th, roll, ts, tw in m_fringe:
        RE.add_anime_ribbon(
            bm, uv, base, RE.skull_guide(base, specs, ear=0.25),
            width=w, thickness=th, samples=15, roll_deg=roll,
            taper_start=ts, tip_w=tw, crest=0.09, cup=0.10, clearance=0.0038,
        )

    # 2. Cheek-Hugging Sideburns
    RE.add_mirrored_ribbon(
        bm, uv, base,
        RE.mixed_guide(base, [(48, 68, 0.015), (56, 42, 0.021), (60, 14, 0.020)],
                       [(0.114, -0.046, -0.022), (0.110, -0.042, -0.062), (0.098, -0.034, -0.096)], ear=0.35),
        width=0.040, thickness=0.0100, samples=14, roll_deg=4, taper_start=0.52, tip_w=0.06, crest=0.15, cup=0.15, clearance=0.0036,
    )

    # 3. Full Fluffy Over-Ear Side Wings (2-3 tasteful outward silhouette flicks per side)
    for az_s, az_m, az_e, z_tip, w, loft, fx in [
        (60, 72, 74, -0.094, 0.056, 0.021, 0.008),
        (74, 86, 88, -0.104, 0.060, 0.022, 0.018),
        (88, 100, 104, -0.112, 0.062, 0.022, 0.016),
        (104, 116, 120, -0.122, 0.062, 0.021, 0.010),
        (118, 128, 130, -0.132, 0.062, 0.020, 0.006),
    ]:
        _smooth_ear_lock(bm, uv, base, az_s, az_m, az_e, z_tip, w, loft=loft, flair_x=fx, ear=0.88, crest=0.06)

    # 4. Fuller Layered Wolf Nape (silky unified back)
    for az, z_tip in [(136, -0.136), (150, -0.152), (165, -0.148), (180, -0.160), (-165, -0.148), (-150, -0.152), (-136, -0.136)]:
        az_r = math.radians(az)
        sx, cy = math.sin(az_r), -math.cos(az_r)
        pts = RE.mixed_guide(
            base,
            [(az, 74, 0.015), (az, 44, 0.021), (az, 12, 0.021), (az, -16, 0.018)],
            [
                (sx * 0.124, cy * 0.134, -0.088),
                (sx * 0.124, cy * 0.136, lerp(-0.088, z_tip, 0.54)),
                (sx * 0.136, cy * 0.148, z_tip),
            ],
            ear=0.55,
        )
        RE.add_anime_ribbon(
            bm, uv, base, pts, width=0.064, thickness=0.0105, samples=15,
            taper_start=0.56, tip_w=0.11, crest=0.05, cup=0.07, clearance=0.0040, ao_scale=0.96,
        )

    for az, z_tip in [(144, -0.130), (162, -0.140), (180, -0.142), (-162, -0.140), (-144, -0.130)]:
        az_r = math.radians(az)
        sx, cy = math.sin(az_r), -math.cos(az_r)
        pts = RE.mixed_guide(
            base,
            [(az, 82, 0.015), (az, 50, 0.024), (az, 16, 0.024), (az, -12, 0.022)],
            [
                (sx * 0.132, cy * 0.142, lerp(-0.050, z_tip, 0.65)),
                (sx * 0.134, cy * 0.146, z_tip),
            ],
            ear=0.60,
        )
        RE.add_anime_ribbon(
            bm, uv, base, pts, width=0.064, thickness=0.0095, samples=14,
            taper_start=0.56, tip_w=0.11, crest=0.06, cup=0.07, clearance=0.0042, ao_scale=1.0,
        )

    return bm, uv


# =====================================================================================
# F1 — anime_f01_silky_hairdown (Ref Image 3 Bottom-Left: Wavy Hair-Down w/ Swept Fringe)
# =====================================================================================

def build_f01_silky_hairdown(base: Base) -> Tuple[bmesh.types.BMesh, object]:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    hairline = [
        (0.0, 0.062), (24.0, 0.062), (44.0, 0.040), (58.0, 0.008),
        (70.0, -0.032), (84.0, -0.046), (106.0, -0.050), (132.0, -0.064),
        (158.0, -0.074), (180.0, -0.078),
    ]
    RE.build_scalp_cap(
        bm, uv, base, hairline,
        thick_fn=_make_thick_fn(0.017, 0.013, 0.011, 0.013),
        na=44, nv=12, inner_margin=0.0022, ear_follow=0.50,
    )

    # Full wavy inner under-curtain tucked slightly INSIDE outer back ribbons (ZERO bulge-through!)
    RE.add_under_curtain(
        bm, uv, base,
        az_lo=74.0, az_hi=286.0, z_top=0.036,
        hem_z_fn=lambda az: interp(abs(180.0 - abs(az)), [(0.0, -0.284), (42.0, -0.274), (78.0, -0.248), (106.0, -0.200)]),
        hang_out_fn=lambda az, dz: 0.004 + 0.03 * dz,
        thickness=0.010, na=32, nv=14, clearance=0.0040, ear_follow=0.70,
    )

    # 1. Signature Silky Swept Fringe (Ref Image 3)
    _swept_female_fringe(bm, uv, base)

    # 2. Delicate Inward-Curving Cheek Sidelocks (tóc mai)
    RE.add_mirrored_ribbon(
        bm, uv, base,
        RE.mixed_guide(
            base,
            [(46, 72, 0.015), (56, 44, 0.022), (62, 16, 0.021)],
            [
                (0.118, -0.056, -0.022),
                (0.116, -0.058, -0.088),
                (0.106, -0.064, -0.150),
                (0.098, -0.066, -0.198),
            ],
            ear=0.50,
        ),
        width=0.044, thickness=0.0105, samples=16, roll_deg=6, taper_start=0.66, tip_w=0.14, crest=0.10, cup=0.14, clearance=0.0044,
    )

    # 3. Shoulder-Framing Wavy Side Layers (gentle S-curve flick at ends, Ref Image 3 Bottom-Left!)
    side_wave = [
        ([(58, 74, 0.015), (72, 42, 0.024), (78, 12, 0.024)],
         [
             (0.142, -0.020, -0.024),
             (0.138, -0.016, -0.098),
             (0.144, -0.008, -0.172),
             (0.138, 0.010, -0.228),
             (0.152, 0.018, -0.264),  # cute outward wavy anime flick
         ], 0.056, 0.011, 0.10),
        ([(78, 74, 0.015), (92, 42, 0.023), (98, 12, 0.023)],
         [
             (0.144, 0.044, -0.046),
             (0.138, 0.092, -0.128),
             (0.142, 0.110, -0.205),
             (0.132, 0.116, -0.256),
             (0.146, 0.124, -0.284),
         ], 0.060, 0.011, 0.09),
        ([(98, 74, 0.015), (112, 42, 0.023), (118, 12, 0.023)],
         [
             (0.124, 0.094, -0.054),
             (0.120, 0.122, -0.138),
             (0.124, 0.136, -0.214),
             (0.118, 0.142, -0.264),
             (0.128, 0.152, -0.294),
         ], 0.062, 0.011, 0.09),
    ]
    for skull_s, hang_s, w, th, cr in side_wave:
        RE.add_mirrored_ribbon(
            bm, uv, base, RE.mixed_guide(base, skull_s, hang_s, ear=0.90),
            width=w, thickness=th, samples=18, taper_start=0.68, tip_w=0.14,
            crest=cr, cup=0.12, clearance=0.0056,
        )

    # 4. Lush Wavy Upper-Back Cascade (z ~ -0.29..-0.31 m, gentle S-wave)
    back_lower = [
        (128, -0.292), (145, -0.304), (162, -0.308), (180, -0.312),
        (-162, -0.308), (-145, -0.304), (-128, -0.292),
    ]
    for az, z_tip in back_lower:
        az_r = math.radians(az)
        sx, cy = math.sin(az_r), -math.cos(az_r)
        pts = RE.mixed_guide(
            base,
            [(az, 74, 0.015), (az, 38, 0.020), (az, 6, 0.020)],
            [
                (sx * 0.132, cy * 0.142, -0.088),
                (sx * 0.126, cy * 0.140, -0.162),
                (sx * 0.136, cy * 0.154, -0.232),
                (sx * 0.128, cy * 0.146, z_tip),
            ],
            ear=0.58,
        )
        RE.add_anime_ribbon(
            bm, uv, base, pts, width=0.072, thickness=0.011, samples=18,
            taper_start=0.68, tip_w=0.16, crest=0.05, cup=0.07, clearance=0.0062, ao_scale=0.96,
        )

    for az, z_tip in [(140, -0.268), (160, -0.280), (180, -0.282), (-160, -0.280), (-140, -0.268)]:
        az_r = math.radians(az)
        sx, cy = math.sin(az_r), -math.cos(az_r)
        pts = RE.mixed_guide(
            base,
            [(az, 82, 0.016), (az, 46, 0.028), (az, 12, 0.030)],
            [
                (sx * 0.148, cy * 0.160, -0.112),
                (sx * 0.142, cy * 0.156, -0.198),
                (sx * 0.152, cy * 0.170, z_tip),
            ],
            ear=0.68,
        )
        RE.add_anime_ribbon(
            bm, uv, base, pts, width=0.068, thickness=0.010, samples=16,
            taper_start=0.66, tip_w=0.14, crest=0.06, cup=0.07, clearance=0.0072, ao_scale=1.0,
        )

    return bm, uv


# =====================================================================================
# F2 — anime_f02_high_ponytail (Ref Image 3 Bottom-Right: High Ponytail w/ Swept Fringe)
# =====================================================================================

def build_f02_high_ponytail(base: Base) -> Tuple[bmesh.types.BMesh, object]:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # Full smooth scalp cap covering crown, temples & nape cleanly
    hairline = [
        (0.0, 0.062), (24.0, 0.062), (44.0, 0.040), (58.0, 0.008),
        (70.0, -0.028), (82.0, -0.036), (102.0, -0.018), (128.0, -0.046),
        (156.0, -0.064), (180.0, -0.070),
    ]
    RE.build_scalp_cap(
        bm, uv, base, hairline,
        thick_fn=_make_thick_fn(0.018, 0.014, 0.011, 0.013),
        na=44, nv=12, inner_margin=0.0022, ear_follow=0.45,
    )

    # 1. Signature Silky Swept Fringe (Ref Image 3)
    _swept_female_fringe(bm, uv, base)

    # 2. Delicate Face-Framing Cheek Sidelocks (tóc mai)
    RE.add_mirrored_ribbon(
        bm, uv, base,
        RE.mixed_guide(
            base,
            [(46, 72, 0.015), (56, 44, 0.022), (62, 16, 0.021)],
            [
                (0.116, -0.056, -0.022),
                (0.112, -0.058, -0.078),
                (0.100, -0.058, -0.128),
            ],
            ear=0.48,
        ),
        width=0.038, thickness=0.010, samples=15, roll_deg=8, taper_start=0.58, tip_w=0.09, crest=0.12, cup=0.14, clearance=0.0042,
    )

    # 3. High Ponytail Anchor at upper-back crown (az=180, el=36)
    pt_el = 36.0
    anchor = dirv(180.0, pt_el) * (base.radius(180.0, pt_el, ear=0.0) + 0.026)
    tie_dir = Vector((0.0, 0.86, 0.51)).normalized()

    # Sleek gathered ribbons sweeping smoothly from temples, crown & nape INTO the hair tie!
    for az_s, el_s, az_m, el_m, w in [
        (56, 62, 118, 52, 0.058),
        (68, 36, 128, 36, 0.060),
        (78, 12, 134, 24, 0.060),
        (88, -6, 140, 14, 0.060),
        (96, -12, 148, 12, 0.058),
        (124, -18, 158, 10, 0.058),
        (152, -26, 170, 6, 0.058),
    ]:
        pts = RE.skull_guide(base, [(az_s, el_s, 0.016), (az_m, el_m, 0.022)], ear=0.58) + [anchor]
        RE.add_mirrored_ribbon(
            bm, uv, base, pts, width=w, thickness=0.0095, samples=14,
            root_w=0.84, taper_start=0.68, tip_w=0.34, crest=0.06, cup=0.07, clearance=0.0038,
        )

    # Center nape gathered sweep up into tie
    RE.add_anime_ribbon(
        bm, uv, base,
        RE.skull_guide(base, [(180, -28, 0.016), (180, 4, 0.021)], ear=0.40) + [anchor],
        width=0.058, thickness=0.010, samples=14,
        root_w=0.82, taper_start=0.68, tip_w=0.34, crest=0.08, cup=0.10, clearance=0.0040,
    )

    # Top crown sweep curving cleanly from left part back to tie
    for az_s in [-22, 0, 22, 42]:
        pts = RE.skull_guide(base, [(az_s, 72, 0.016), (az_s * 1.4 if abs(az_s) > 5 else 0, 82, 0.022), (180, 62, 0.022)], ear=0.25) + [anchor]
        RE.add_anime_ribbon(
            bm, uv, base, pts, width=0.052, thickness=0.0095, samples=14,
            root_w=0.76, taper_start=0.68, tip_w=0.32, crest=0.08, cup=0.10, clearance=0.0038,
        )

    # 4. Crisp Navy Hair Tie (`mat_accent`) + Flowing 7-Ribbon Ponytail Bundle
    RE.add_ponytail_bundle(
        bm, uv, base,
        anchor=anchor, axis_dir=tie_dir,
        length=0.29, bulge=0.044, back_arch=0.095, tie_radius=0.024,
    )

    return bm, uv


STYLES: List[Dict] = [
    {
        "code": "M1",
        "slug": "anime_m01_swept_prince",
        "label": "Nam - Anime 7/3 Swept Prince (Tham khảo ảnh 2)",
        "gender": "male",
        "build": build_m01_swept_prince,
        "target_offset": (0.0, 0.0, -0.030),
        "dist": 0.72,
    },
    {
        "code": "M2",
        "slug": "anime_m02_fluffy_protag",
        "label": "Nam - Anime Fluffy M-Fringe (Tham khảo ảnh 2)",
        "gender": "male",
        "build": build_m02_fluffy_protag,
        "target_offset": (0.0, 0.0, -0.030),
        "dist": 0.72,
    },
    {
        "code": "F1",
        "slug": "anime_f01_silky_hairdown",
        "label": "Nữ - Anime Silky Wavy Hair-Down (Tham khảo ảnh 3)",
        "gender": "female",
        "build": build_f01_silky_hairdown,
        "target_offset": (0.0, 0.0, -0.092),
        "dist": 0.96,
    },
    {
        "code": "F2",
        "slug": "anime_f02_high_ponytail",
        "label": "Nữ - Anime Sporty High Ponytail (Tham khảo ảnh 3)",
        "gender": "female",
        "build": build_f02_high_ponytail,
        "target_offset": (0.0, 0.055, -0.042),
        "dist": 0.96,
    },
]
