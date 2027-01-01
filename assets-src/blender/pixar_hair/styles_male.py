"""Complete 7-Style Male Pixar Production Roster (v3 — Snug Ear Rim + Full Back Flow).

Implements ALL user Pixar Flow-First & Anatomical rules:
  - Measured snug male ear-rim hairline & anterior sideburns (az 73-81° + rear rim).
  - Longer/wider bangs concealing the hollow scalp cap rim completely.
  - Full-length continuous crown -> upper back -> mid back -> nape wave carpets
    (ZERO smooth bare bowling-ball back domes!).
  - Clean 2-3 broad sculpted clumps per direction (NO cluttered strip spam!).

Promoted Upgraded Classics (P1-P3):
  - P1: hair_p01_dinsai_quiff       (upgraded Nine Naphat Pompadour)
  - P2: hair_p02_pixar_hero_part    (upgraded Classic Pixar Hero Part)
  - P3: hair_p03_wavy_tousled       (upgraded Fluffy Wavy Tousled)

New 4 Styles from HinhMau_Toc/male_hair_{1..4}.png (M1-M4):
  - M1: hair_m01_crop_textured      (ref: male_hair_1.png — Textured Short Crop)
  - M2: hair_m02_wavy_comma_perm    (ref: male_hair_2.png — Wavy Comma Perm)
  - M3: hair_m03_swept_pompadour    (ref: male_hair_3.png — Swept-Back Dynamic Pompadour)
  - M4: hair_m04_middle_part_comma  (ref: male_hair_4.png — Classic 6/4 Middle-Part Comma)
"""

from __future__ import annotations

from typing import Callable, Dict, Optional, Tuple

import bmesh
from mathutils import Vector

from core import Base
from pixar_helpers import (
    PIXAR_SNUG_EAR_HAIRLINE,
    add_full_back_flow_carpet,
    add_mirrored_lock,
    add_pixar_sideburns,
    add_pixar_wave_lock,
    build_pixar_tapered_shell,
    finalize_sculpted_mesh,
    skull_guide,
    skull_pt,
)


def _snug_side_wraps(bm, uv, base, loft_top: float = 0.025, loft_low: float = 0.019, flute: float = 0.05) -> None:
    """2 broad sleek ear-hugging waves/side converging smoothly into rear nape."""
    side_wraps = [
        ([(48, 42, 0.019), (80, 28, loft_top), (118, 14, loft_top + 0.002), (150, -4, 0.021), (174, -24, 0.012)], 0.070, 0.020),
        ([(60, 22, 0.015), (94, 12, loft_low), (128, -4, loft_low + 0.001), (156, -22, 0.015), (174, -30, 0.010)], 0.066, 0.018),
    ]
    for specs, w, th in side_wraps:
        add_mirrored_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.35),
            width=w, thickness=th, samples=14,
            root_w=0.94, root_th=0.45, root_embed=0.0055,
            taper_start=0.68, tip_w=0.36, crest=0.18, flute=flute,
            mid_swell=0.18, soft_tip=True, clearance=0.0038,
        )


# ===========================================================================
# P1: Upgraded Nine Naphat Clean Sculpted Pompadour/Quiff
# ===========================================================================

def build_p01_dinsai_quiff(base: Base):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    build_pixar_tapered_shell(
        bm, uv, base, PIXAR_SNUG_EAR_HAIRLINE, part_az=-32.0,
        crown_loft=0.025, side_loft=0.010, back_loft=0.016,
        part_depth=0.0024, flute_count=14, flute_amp=0.0006,
    )
    add_pixar_sideburns(bm, uv, base, add_rear_rim=True)
    _snug_side_wraps(bm, uv, base, loft_top=0.024, loft_low=0.019, flute=0.045)

    # Full-length crown -> back -> nape sculpted carpet (ZERO smooth bare back!)
    add_full_back_flow_carpet(
        bm, uv, base, crown_el=80.0, nape_el=-30.0,
        loft_top=0.036, loft_mid=0.029, loft_nape=0.012,
        width=0.086, thickness=0.026, sway_deg=8.0,
        crest=0.25, flute=0.075,
    )

    # Hero Pompadour Wave (wider/longer across forehead to hide hollow cap rim!)
    hero_waves = [
        ([(-36, 30, 0.020), (-14, 52, 0.044), (14, 54, 0.049), (48, 46, 0.045), (90, 32, 0.035), (138, 12, 0.024)], 0.090, 0.030, Vector((0.012, 0.010, 0.006)), True),
        ([(-34, 48, 0.024), (-4, 68, 0.047), (34, 66, 0.047), (86, 50, 0.039), (142, 22, 0.026)], 0.094, 0.031, None, True),
        ([(-26, 36, 0.021), (4, 44, 0.041), (40, 40, 0.043), (72, 30, 0.038)], 0.072, 0.024, Vector((0.018, 0.008, 0.012)), False),
    ]
    for specs, w, th, curl, is_soft in hero_waves:
        add_pixar_wave_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.30),
            width=w, thickness=th, samples=16,
            crest=0.22, flute=0.045, mid_swell=0.24,
            taper_start=0.68, tip_w=0.26 if is_soft else 0.14,
            soft_tip=is_soft, tip_curl=curl, clearance=0.0040,
        )

    # Left (-X) cohesive tuck sweep (2 broad clumps)
    for specs, w, th in (
        ([(-26, 34, 0.019), (-58, 42, 0.033), (-96, 30, 0.031), (-138, 12, 0.024)], 0.080, 0.024),
        ([(-26, 54, 0.022), (-68, 60, 0.037), (-116, 42, 0.032), (-154, 16, 0.023)], 0.084, 0.026),
    ):
        add_pixar_wave_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.35),
            width=w, thickness=th, samples=15, crest=0.21, flute=0.045,
            taper_start=0.66, tip_w=0.28, soft_tip=True, clearance=0.0040,
        )

    return finalize_sculpted_mesh("hair_p01_dinsai_quiff", bm, base)


# ===========================================================================
# P2: Upgraded Classic Pixar Hero Swept Parted Hair
# ===========================================================================

def build_p02_pixar_hero_part(base: Base):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    build_pixar_tapered_shell(
        bm, uv, base, PIXAR_SNUG_EAR_HAIRLINE, part_az=24.0,
        crown_loft=0.025, side_loft=0.010, back_loft=0.017,
        part_depth=0.0024, flute_count=16, flute_amp=0.0007,
    )
    add_pixar_sideburns(bm, uv, base, add_rear_rim=True)
    _snug_side_wraps(bm, uv, base, loft_top=0.026, loft_low=0.020, flute=0.055)

    # Full-length crown -> back -> nape sculpted carpet (eliminates bare bowling-ball back!)
    add_full_back_flow_carpet(
        bm, uv, base, crown_el=82.0, nape_el=-30.0,
        loft_top=0.038, loft_mid=0.031, loft_nape=0.012,
        width=0.088, thickness=0.027, sway_deg=-6.0,
        crest=0.25, flute=0.080,
    )

    # Primary parted crown sweeps (overlapping tightly across +24° -> rear back!)
    for specs, w, th in (
        ([(30, 58, 0.023), (-6, 72, 0.046), (-50, 58, 0.044), (-102, 38, 0.034), (-148, 12, 0.024)], 0.090, 0.029),
        ([(32, 72, 0.025), (-22, 80, 0.044), (-88, 64, 0.038), (-142, 32, 0.028)], 0.094, 0.029),
        ([(16, 56, 0.022), (50, 62, 0.037), (94, 46, 0.035), (140, 20, 0.025)], 0.086, 0.027),
    ):
        add_pixar_wave_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.35),
            width=w, thickness=th, samples=15, crest=0.22, flute=0.055,
            taper_start=0.68, tip_w=0.28, soft_tip=True, clearance=0.0040,
        )

    # Longer/wider crown-continuous arched bangs concealing the hollow cap rim completely!
    add_pixar_wave_lock(
        bm, uv, base,
        [skull_pt(base, 32, 74, 0.028, 0.0), skull_pt(base, 18, 60, 0.042, 0.0), skull_pt(base, -6, 40, 0.040, 0.0), skull_pt(base, -32, 20, 0.034, 0.0), skull_pt(base, -50, 4, 0.022, 0.0)],
        width=0.078, thickness=0.024, samples=15, root_w=0.96, root_th=0.48, root_embed=0.0052,
        crest=0.23, flute=0.055, mid_swell=0.24, taper_start=0.60, tip_w=0.14, soft_tip=False,
        roll_deg=-6.0, clearance=0.0048,
    )
    add_pixar_wave_lock(
        bm, uv, base,
        [skull_pt(base, 30, 68, 0.026, 0.0), skull_pt(base, 18, 50, 0.037, 0.0), skull_pt(base, 2, 28, 0.034, 0.0), skull_pt(base, -14, 12, 0.026, 0.0), skull_pt(base, -24, 0, 0.017, 0.0)],
        width=0.054, thickness=0.018, samples=14, root_w=0.95, root_th=0.46, root_embed=0.0050,
        crest=0.22, flute=0.05, mid_swell=0.20, taper_start=0.58, tip_w=0.12, soft_tip=False,
        roll_deg=-4.0, clearance=0.0048,
    )
    add_pixar_wave_lock(
        bm, uv, base,
        [skull_pt(base, 16, 68, 0.026, 0.0), skull_pt(base, 36, 48, 0.033, 0.0), skull_pt(base, 54, 22, 0.029, 0.0), skull_pt(base, 66, 2, 0.019, 0.0)],
        width=0.060, thickness=0.019, samples=13, root_w=0.96, root_th=0.46, root_embed=0.0050,
        crest=0.20, flute=0.05, mid_swell=0.18, taper_start=0.58, tip_w=0.20, soft_tip=True,
        clearance=0.0048,
    )

    return finalize_sculpted_mesh("hair_p02_pixar_hero_part", bm, base)


# ===========================================================================
# P3: Upgraded Fluffy Wavy Tousled Pixar Hair (Sealed Part + Full Back Waves)
# ===========================================================================

def build_p03_wavy_tousled(base: Base):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    build_pixar_tapered_shell(
        bm, uv, base, PIXAR_SNUG_EAR_HAIRLINE, part_az=34.0,
        crown_loft=0.027, side_loft=0.011, back_loft=0.018,
        part_depth=0.0020, flute_count=16, flute_amp=0.0007,
    )
    add_pixar_sideburns(bm, uv, base, add_rear_rim=True)
    _snug_side_wraps(bm, uv, base, loft_top=0.031, loft_low=0.023, flute=0.06)

    # Full-length bouncy S-wave crown -> back -> nape carpet
    add_full_back_flow_carpet(
        bm, uv, base, crown_el=82.0, nape_el=-30.0,
        loft_top=0.044, loft_mid=0.038, loft_nape=0.014,
        width=0.088, thickness=0.028, sway_deg=6.0,
        tip_curl=Vector((0.0, 0.018, 0.010)),
        crest=0.26, flute=0.082, wave_amp_lat=0.006,
    )

    # Sealing part-line bridge wave along +34° ridge
    add_pixar_wave_lock(
        bm, uv, base,
        skull_guide(base, [(32, 30, 0.021), (32, 52, 0.040), (34, 74, 0.045), (156, 66, 0.038)], ear=0.32),
        width=0.076, thickness=0.025, samples=15, root_w=0.96, root_th=0.46, root_embed=0.0055,
        crest=0.22, flute=0.05, mid_swell=0.24, taper_start=0.66, tip_w=0.28, soft_tip=True, clearance=0.0040,
    )

    # Longer/wider diagonal S-wave crown (hides hollow cap rim completely!)
    for specs, w, th, w_lat, w_rad, ph, curl in (
        ([(42, 38, 0.022), (14, 52, 0.049), (-18, 48, 0.054), (-54, 32, 0.047), (-88, 14, 0.034)], 0.084, 0.027, 0.008, 0.006, 0.0, Vector((-0.016, 0.006, 0.012))),
        ([(40, 56, 0.025), (10, 74, 0.054), (-30, 70, 0.054), (-72, 48, 0.045), (-116, 26, 0.032)], 0.088, 0.028, -0.007, 0.006, 0.7, Vector((-0.014, 0.014, 0.012))),
        ([(38, 28, 0.020), (6, 32, 0.040), (-26, 22, 0.041), (-58, 10, 0.034), (-78, 0, 0.025)], 0.074, 0.023, 0.007, 0.005, 0.3, Vector((-0.012, 0.0, 0.008))),
    ):
        add_pixar_wave_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.35),
            width=w, thickness=th, samples=15, root_w=0.96, root_th=0.46, root_embed=0.0055,
            crest=0.25, flute=0.06, mid_swell=0.26, taper_start=0.64, tip_w=0.22,
            soft_tip=True, tip_curl=curl, wave_amp_lat=w_lat, wave_amp_rad=w_rad,
            wave_freq=1.15, wave_phase=ph, clearance=0.0044,
        )

    # Opposite (+X) 2 broad upward-curling accents
    for specs, w, th, curl in (
        ([(26, 44, 0.022), (52, 54, 0.040), (80, 44, 0.038), (114, 28, 0.028)], 0.070, 0.023, Vector((0.014, 0.006, 0.014))),
        ([(26, 62, 0.024), (66, 70, 0.043), (114, 54, 0.036), (150, 30, 0.026)], 0.076, 0.024, Vector((0.010, 0.014, 0.012))),
    ):
        add_pixar_wave_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.35),
            width=w, thickness=th, samples=14, root_w=0.96, root_th=0.46, root_embed=0.0055,
            crest=0.24, flute=0.06, mid_swell=0.24, taper_start=0.62, tip_w=0.22,
            soft_tip=True, tip_curl=curl, wave_amp_lat=0.005, wave_freq=1.0, clearance=0.0040,
        )

    return finalize_sculpted_mesh("hair_p03_wavy_tousled", bm, base)


# ===========================================================================
# M1: Textured Short Crop Undercut (NEW — Ref: HinhMau_Toc/male_hair_1.png)
# ===========================================================================
# Analysis:
#   - High crisp tapered undercut hugging ear rim & nape cleanly.
#   - Layered chunky diagonal/forward textured crop waves sweeping across the crown
#     and dipping low over forehead/brows (conceals cap rim completely!).
#   - Playful angled lifted rear crown flicks + full crown->back->nape carpet.
# ===========================================================================

def build_m01_crop_textured(base: Base):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # Balanced textured crop dome following the snug ear-rim hairline contour
    build_pixar_tapered_shell(
        bm, uv, base, PIXAR_SNUG_EAR_HAIRLINE, part_az=-26.0,
        crown_loft=0.024, side_loft=0.009, back_loft=0.015,
        part_depth=0.0020, flute_count=16, flute_amp=0.0006,
    )
    add_pixar_sideburns(bm, uv, base, add_rear_rim=True, width=0.032, thickness=0.010)
    _snug_side_wraps(bm, uv, base, loft_top=0.020, loft_low=0.016, flute=0.045)

    # Full-length sleek tapered back carpet (zero bald dome!)
    add_full_back_flow_carpet(
        bm, uv, base, crown_el=78.0, nape_el=-30.0,
        loft_top=0.032, loft_mid=0.024, loft_nape=0.011,
        width=0.084, thickness=0.024, sway_deg=6.0,
        crest=0.25, flute=0.080,
    )

    # Row 1 — Front Hairline Contour Row (6 side-by-side lifted-then-angled crop locks!)
    # Anchored straight along the curved forehead hairline (az -56°..+54°, el 46°..54°)
    # so the front hollow cap rim is 100% concealed temple-to-temple.
    front_hairline_row = [
        # (specs, width, thickness, tip_w, curl)
        ([(-56, 46, 0.018), (-56, 44, 0.035), (-52, 26, 0.033), (-48, 16, 0.024)], 0.046, 0.018, 0.11, Vector((-0.004, -0.006, 0.003))),
        ([(-36, 52, 0.020), (-34, 52, 0.038), (-26, 30, 0.037), (-18, 15, 0.025)], 0.050, 0.020, 0.10, Vector((0.002, -0.008, 0.002))),
        # Hero center-left dipping asymmetric notch (male_hair_1.png hallmark!)
        ([(-14, 54, 0.022), (-10, 54, 0.042), (-2, 30, 0.040), (8, 10, 0.026)], 0.060, 0.022, 0.11, Vector((0.005, -0.010, -0.001))),
        # Hero center-right dipping asymmetric tuft framing right brow
        ([(10, 54, 0.022), (14, 54, 0.044), (22, 30, 0.041), (32, 12, 0.026)], 0.060, 0.022, 0.11, Vector((0.007, -0.009, 0.001))),
        ([(32, 52, 0.020), (36, 52, 0.040), (42, 32, 0.038), (48, 16, 0.026)], 0.050, 0.020, 0.10, Vector((0.008, -0.005, 0.004))),
        ([(52, 46, 0.018), (56, 44, 0.035), (62, 28, 0.033), (68, 16, 0.024)], 0.046, 0.018, 0.11, Vector((0.010, -0.002, 0.004))),
    ]
    for specs, w, th, tw, curl in front_hairline_row:
        add_pixar_wave_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.25),
            width=w, thickness=th, samples=11,
            root_w=0.94, root_th=0.45, root_embed=0.0060,
            crest=0.26, flute=0.065, mid_swell=0.26,
            taper_start=0.52, tip_w=tw, tip_th=0.24,
            soft_tip=False, tip_ext=0.0034, tip_curl=curl, clearance=0.0044,
            hd_splits=2, hd_wisp=True,
        )

    # Row 2 — Mid-Crown Shingled Lifted Layer (5 broad puffy tufts riding proud above Row 1!)
    mid_crown_row = [
        ([(-52, 64, 0.024), (-44, 62, 0.046), (-36, 44, 0.046), (-28, 28, 0.036)], 0.056, 0.021, Vector((-0.004, -0.004, 0.009))),
        ([(-28, 68, 0.026), (-18, 66, 0.050), (-8, 46, 0.049), (2, 28, 0.038)], 0.060, 0.022, Vector((0.004, -0.006, 0.010))),
        ([(-2, 72, 0.028), (6, 68, 0.054), (16, 46, 0.052), (24, 28, 0.040)], 0.062, 0.023, Vector((0.008, -0.006, 0.011))),
        ([(24, 70, 0.026), (34, 64, 0.050), (44, 46, 0.048), (52, 30, 0.038)], 0.058, 0.022, Vector((0.010, -0.003, 0.010))),
        ([(48, 64, 0.024), (58, 56, 0.044), (68, 40, 0.042), (76, 26, 0.033)], 0.054, 0.020, Vector((0.012, 0.002, 0.008))),
    ]
    for specs, w, th, curl in mid_crown_row:
        add_pixar_wave_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.28),
            width=w, thickness=th, samples=11,
            root_w=0.95, root_th=0.46, root_embed=0.0058,
            crest=0.27, flute=0.065, mid_swell=0.28,
            taper_start=0.52, tip_w=0.10, tip_th=0.24,
            soft_tip=False, tip_ext=0.0036, tip_curl=curl, clearance=0.0044,
            hd_splits=2, hd_wisp=False,
        )

    # Row 3 — Rear-Crown Swept-Up Accents (3 broad tapered tufts flowing back!)
    for specs, w, th, curl in (
        ([(0, 64, 0.038), (16, 84, 0.054), (156, 66, 0.042)], 0.070, 0.024, Vector((0.014, 0.020, 0.018))),
        ([(-24, 62, 0.038), (-34, 80, 0.050), (-148, 58, 0.040)], 0.068, 0.024, Vector((-0.014, 0.018, 0.016))),
        ([(28, 60, 0.034), (48, 72, 0.046), (128, 48, 0.036)], 0.064, 0.022, Vector((0.018, 0.014, 0.016))),
    ):
        add_pixar_wave_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.30),
            width=w, thickness=th, samples=11,
            crest=0.27, flute=0.065, mid_swell=0.26,
            taper_start=0.54, tip_w=0.09, tip_th=0.24,
            soft_tip=False, tip_ext=0.0036, tip_curl=curl, clearance=0.0040,
        )

    return finalize_sculpted_mesh("hair_m01_crop_textured", bm, base)


# ===========================================================================
# M2: Wavy Side-Parted Comma Perm (NEW — Ref: HinhMau_Toc/male_hair_2.png)
# ===========================================================================
# Analysis:
#   - Snug ear-hugging tapered sides/back.
#   - Part around az ≈ -18°; lush glossy S-wave curls rippling across entire crown!
#   - 2 soft curved S-comma bangs draping low on forehead + 1 right arch (NO cap rim!).
#   - Full-length S-waves spanning crown -> back -> nape cleanly.
# ===========================================================================

def build_m02_wavy_comma_perm(base: Base):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # Crisp 7/3 side part (az=-26°) sweeping UP & across to +X!
    build_pixar_tapered_shell(
        bm, uv, base, PIXAR_SNUG_EAR_HAIRLINE, part_az=-26.0,
        crown_loft=0.028, side_loft=0.010, back_loft=0.017,
        part_depth=0.0024, flute_count=16, flute_amp=0.0008,
    )
    add_pixar_sideburns(bm, uv, base, add_rear_rim=True)
    _snug_side_wraps(bm, uv, base, loft_top=0.026, loft_low=0.020, flute=0.06)

    # Full-length rippling S-wave crown -> back -> nape carpet!
    add_full_back_flow_carpet(
        bm, uv, base, crown_el=82.0, nape_el=-30.0,
        loft_top=0.042, loft_mid=0.035, loft_nape=0.012,
        width=0.088, thickness=0.027, sway_deg=8.0,
        tip_curl=Vector((0.0, 0.012, 0.006)),
        crest=0.27, flute=0.085, wave_amp_lat=0.008,
    )

    # Glossy swept-up S-wave crown ribbons (strong 7/3 flow lifting upward from -26°!)
    for specs, w, th, w_lat, ph, curl in (
        ([(-28, 60, 0.026), (4, 74, 0.052), (46, 62, 0.048), (94, 42, 0.038), (144, 18, 0.026)], 0.084, 0.028, 0.010, 0.0, Vector((0.012, 0.012, 0.010))),
        ([(-24, 72, 0.027), (22, 82, 0.050), (78, 66, 0.042), (132, 38, 0.032)], 0.088, 0.028, -0.009, 0.8, Vector((0.010, 0.014, 0.010))),
        ([(-22, 56, 0.025), (-52, 68, 0.044), (-92, 48, 0.038), (-136, 24, 0.028)], 0.080, 0.026, 0.009, 0.4, Vector((-0.012, 0.012, 0.008))),
        ([(-22, 70, 0.026), (-66, 72, 0.042), (-118, 48, 0.035), (-158, 20, 0.025)], 0.084, 0.027, -0.008, 1.1, None),
    ):
        add_pixar_wave_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.34),
            width=w, thickness=th, samples=16, root_w=0.96, root_th=0.46, root_embed=0.0055,
            crest=0.26, flute=0.065, mid_swell=0.26, taper_start=0.66, tip_w=0.24,
            soft_tip=True, tip_curl=curl, wave_amp_lat=w_lat, wave_amp_rad=0.006,
            wave_freq=1.40, wave_phase=ph, clearance=0.0040,
        )

    # 4 Swept-Up Rippling 7/3 Wavy Bangs (arch high off forehead, bright brow, zero cap rim!)
    swept_up_bangs = [
        # 1. Hero 7-side lifted S-wave sweeping UP (el 38 -> 66 -> 58 -> 34 -> 18) across forehead to +X
        ([(-28, 38, 0.024), (-12, 64, 0.054), (16, 62, 0.055), (44, 42, 0.044), (62, 18, 0.032)], 0.072, 0.025, 0.012, 0.007, 0.0, False, 0.14),
        # 2. Secondary rippled mid-wave arching beneath crest with graceful brow-kissing S-comma tip
        ([(-26, 36, 0.022), (-4, 56, 0.048), (22, 46, 0.046), (38, 24, 0.036), (32, 6, 0.023)], 0.062, 0.021, -0.011, 0.006, 0.6, False, 0.12),
        # 3. Upper 7-side crest stacking wavy texture above main sweep
        ([(-24, 50, 0.028), (6, 70, 0.056), (38, 58, 0.050), (66, 34, 0.038)], 0.068, 0.024, 0.010, 0.006, 1.2, True, 0.18),
        # 4. 3-side (-X) lifted S-wave wing balancing the 7/3 part cleanly upward
        ([(-28, 44, 0.025), (-40, 64, 0.050), (-58, 50, 0.043), (-68, 28, 0.030)], 0.066, 0.022, 0.010, 0.006, 0.3, True, 0.16),
    ]
    for specs, w, th, w_lat, w_rad, ph, is_soft, tw in swept_up_bangs:
        add_pixar_wave_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.25),
            width=w, thickness=th, samples=16, root_w=0.96, root_th=0.48, root_embed=0.0052,
            crest=0.27, flute=0.07, mid_swell=0.26, taper_start=0.58, tip_w=tw,
            soft_tip=is_soft, tip_ext=0.0032,
            wave_amp_lat=w_lat, wave_amp_rad=w_rad, wave_freq=1.40, wave_phase=ph,
            clearance=0.0046,
        )

    return finalize_sculpted_mesh("hair_m02_wavy_comma_perm", bm, base)


# ===========================================================================
# M3: Swept-Back Dynamic Pompadour (NEW — Ref: HinhMau_Toc/male_hair_3.png)
# ===========================================================================
# Analysis:
#   - High sculpted architectural pompadour sweeping cleanly UP & BACK (part ≈ -24°).
#   - Crisp backward winged corners + full converging V-tapered back carpet down to nape.
#   - Snug ear-rim sideburns & sleek tapered sides with ZERO bare back dome.
# ===========================================================================

def build_m03_swept_pompadour(base: Base):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    build_pixar_tapered_shell(
        bm, uv, base, PIXAR_SNUG_EAR_HAIRLINE, part_az=-24.0,
        crown_loft=0.027, side_loft=0.010, back_loft=0.017,
        part_depth=0.0022, flute_count=14, flute_amp=0.0006,
    )
    add_pixar_sideburns(bm, uv, base, add_rear_rim=True)
    _snug_side_wraps(bm, uv, base, loft_top=0.024, loft_low=0.019, flute=0.045)

    # Full-length sleek V-converging back carpet (signature rear of male_hair_3.png!)
    add_full_back_flow_carpet(
        bm, uv, base, crown_el=82.0, nape_el=-30.0,
        loft_top=0.038, loft_mid=0.031, loft_nape=0.012,
        width=0.088, thickness=0.026, sway_deg=10.0,
        crest=0.25, flute=0.080,
    )

    # Tall dynamic swept-back pompadour crests (2-3 bold sculptural masses!)
    for specs, w, th, curl, is_soft in (
        ([(-28, 30, 0.022), (-6, 58, 0.050), (22, 62, 0.054), (58, 52, 0.048), (104, 34, 0.036), (148, 12, 0.024)], 0.090, 0.032, Vector((0.014, 0.016, 0.012)), False),
        ([(-24, 48, 0.024), (4, 72, 0.052), (44, 68, 0.050), (96, 48, 0.040), (146, 20, 0.026)], 0.092, 0.032, Vector((0.010, 0.014, 0.010)), False),
        ([(-18, 34, 0.021), (12, 46, 0.043), (48, 42, 0.045), (84, 30, 0.038)], 0.072, 0.025, Vector((0.020, 0.014, 0.014)), False),
    ):
        add_pixar_wave_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.30),
            width=w, thickness=th, samples=16, root_w=0.96, root_th=0.46, root_embed=0.0055,
            crest=0.24, flute=0.045, mid_swell=0.26, taper_start=0.66,
            tip_w=0.14 if not is_soft else 0.24, soft_tip=is_soft,
            tip_curl=curl, clearance=0.0040,
        )

    # Left (-X) architectural swept-back wing blending seamlessly into back carpet
    for specs, w, th in (
        ([(-22, 34, 0.020), (-54, 46, 0.038), (-96, 36, 0.034), (-142, 16, 0.024)], 0.080, 0.025),
        ([(-20, 56, 0.023), (-64, 64, 0.040), (-114, 46, 0.034), (-154, 20, 0.024)], 0.084, 0.026),
    ):
        add_pixar_wave_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.34),
            width=w, thickness=th, samples=15, crest=0.22, flute=0.045,
            taper_start=0.66, tip_w=0.26, soft_tip=True,
            tip_curl=Vector((-0.012, 0.012, 0.008)), clearance=0.0040,
        )

    return finalize_sculpted_mesh("hair_m03_swept_pompadour", bm, base)


# ===========================================================================
# M4: Classic 6/4 Middle-Parted Comma Hair (NEW — Ref: HinhMau_Toc/male_hair_4.png)
# ===========================================================================
# Analysis:
#   - Iconic 6/4 middle part (part ≈ -6°); symmetrical-yet-natural lush arched domes!
#   - 2 bold curved comma bangs framing both eyebrows cleanly (NO hollow cap rim!).
#   - Smooth swept-back sides wrapping snug against ear rim into full back carpet.
# ===========================================================================

def build_m04_middle_part_comma(base: Base):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # Smoothed forehead hairline eliminates the jagged rim notch at the center part
    m4_hairline = [
        (0, 0.060),
        (12, 0.059),
        (26, 0.056),
        *PIXAR_SNUG_EAR_HAIRLINE[2:],
    ]

    # True asymmetric 6/4 part at az = -14° (BIG 6-side on +X viewer's RIGHT, SMALL 4-side on -X!)
    build_pixar_tapered_shell(
        bm, uv, base, m4_hairline, part_az=-14.0,
        crown_loft=0.026, side_loft=0.010, back_loft=0.017,
        part_depth=0.0020, flute_count=30, flute_amp=0.0012,
    )
    add_pixar_sideburns(bm, uv, base, add_rear_rim=True)
    _snug_side_wraps(bm, uv, base, loft_top=0.026, loft_low=0.020, flute=0.05)

    # Full-length crown -> back -> nape sculpted carpet (zero bare dome!)
    add_full_back_flow_carpet(
        bm, uv, base, crown_el=82.0, nape_el=-30.0,
        loft_top=0.039, loft_mid=0.032, loft_nape=0.012,
        width=0.088, thickness=0.027, sway_deg=4.0,
        crest=0.26, flute=0.08,
    )

    # Exact 4-Lock-per-Side Anatomy with Crisp Segmented Pixar Folds:
    #   - 1 slender drooping comma lock (fold_tension = 0.78)
    #   - 3 big swept-back main locks merging into the primary rear flow (fold_tension = 0.62–0.76)
    # BIG 6-Side (+X, viewer's RIGHT — fuller, taller, broader)
    big_comma = [(-11, 46, 0.020), (2, 58, 0.050), (24, 46, 0.045), (32, 24, 0.035), (20, 8, 0.022)]
    big_swept = [
        ([(4, 44, 0.022), (18, 56, 0.052), (52, 42, 0.048), (98, 26, 0.036), (146, 6, 0.022)], 0.072, 0.025, 0.76),
        ([(-10, 60, 0.025), (14, 70, 0.056), (58, 54, 0.048), (114, 32, 0.036), (158, 6, 0.022)], 0.078, 0.027, 0.74),
        ([(-12, 74, 0.026), (34, 76, 0.052), (96, 56, 0.042), (150, 24, 0.028)], 0.082, 0.027, 0.62),
    ]

    # SMALL 4-Side (-X, viewer's LEFT — clearly narrower, lower, sleeker ~80% scale)
    small_comma = [(-16, 46, 0.018), (-24, 55, 0.040), (-40, 42, 0.039), (-42, 24, 0.030), (-32, 10, 0.020)]
    small_swept = [
        ([(-26, 42, 0.020), (-42, 50, 0.042), (-74, 36, 0.038), (-118, 20, 0.028), (-156, 2, 0.020)], 0.058, 0.021, 0.76),
        ([(-18, 58, 0.023), (-42, 64, 0.046), (-84, 48, 0.039), (-132, 24, 0.028), (-164, 0, 0.020)], 0.064, 0.022, 0.74),
        ([(-16, 74, 0.025), (-56, 72, 0.045), (-112, 50, 0.036), (-156, 20, 0.024)], 0.068, 0.023, 0.62),
    ]

    # Render 2 slender drooping comma locks (crisp segmented folds, NEVER fat horns!)
    for specs, w, th, tw, rl in (
        (big_comma, 0.044, 0.017, 0.10, 6.0),
        (small_comma, 0.036, 0.015, 0.09, -6.0),
    ):
        add_pixar_wave_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.25),
            width=w, thickness=th, samples=14,
            root_w=0.95, root_th=0.46, root_embed=0.0058,
            crest=0.27, flute=0.065, mid_swell=0.24, taper_start=0.56,
            tip_w=tw, tip_th=0.25, soft_tip=False, tip_ext=0.0032,
            roll_deg=rl, fold_tension=0.78, clearance=0.0046,
        )

    # Render 3 big swept-back main locks per side (harmonized single rear flow!)
    for specs, w, th, ft in big_swept + small_swept:
        add_pixar_wave_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.34),
            width=w, thickness=th, samples=15,
            root_w=0.96, root_th=0.46, root_embed=0.0058,
            crest=0.27, flute=0.065, mid_swell=0.24, taper_start=0.68,
            tip_w=0.26, soft_tip=True, fold_tension=ft, clearance=0.0042,
        )

    return finalize_sculpted_mesh("hair_m04_middle_part_comma", bm, base)


MALE_NEW_BUILDERS: Dict[str, Tuple[str, str, Optional[str], Callable]] = {
    "hair_m01_crop_textured": ("M1", "Textured Short Crop", "male_hair_1.png", build_m01_crop_textured),
    "hair_m02_wavy_comma_perm": ("M2", "Wavy Comma Perm", "male_hair_2.png", build_m02_wavy_comma_perm),
    "hair_m03_swept_pompadour": ("M3", "Swept-Back Pompadour", "male_hair_3.png", build_m03_swept_pompadour),
    "hair_m04_middle_part_comma": ("M4", "6/4 Middle-Part Comma", "male_hair_4.png", build_m04_middle_part_comma),
}

MALE_PROMOTED_BUILDERS: Dict[str, Tuple[str, str, Optional[str], Callable]] = {
    "hair_p01_dinsai_quiff": ("P1", "Dinsai Sculpted Quiff", None, build_p01_dinsai_quiff),
    "hair_p02_pixar_hero_part": ("P2", "Pixar Hero Part (Crown-Linked)", None, build_p02_pixar_hero_part),
    "hair_p03_wavy_tousled": ("P3", "Fluffy Wavy Tousled (Sealed)", None, build_p03_wavy_tousled),
}

ALL_MALE_BUILDERS: Dict[str, Tuple[str, str, Optional[str], Callable]] = {
    **MALE_PROMOTED_BUILDERS,
    **MALE_NEW_BUILDERS,
}
