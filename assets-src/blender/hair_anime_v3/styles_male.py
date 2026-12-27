"""4 Upgraded Stylized Anime Male Hairstyles (v3.2 — Strict L0-L4 Stack & Buoyant Flow).

Implements ALL 6 male user refinements:
  1. Unified E & F (NOT chopped into many tiny fish-scale layers).
  2. Buoyant lifted crown volume A (`crown_loft 0.022-0.027`) + delicate L4 lift accents.
  3. Strict monotonic radial-loft ordering L0->L4 so layers NEVER stab/cross each other;
     on M4 swept-back, horizontal E glides cleanly IN FRONT and tapers smoothly into F.
  4. Dynamic windswept backward energy at F/G (not flat or droopy).
  5. Seamless fused roots (`root_embed=0.0055-0.0070`) anchored cleanly inside L0.
  6. Airy, fluffy, forehead-balancing M4 swept-back (NOT overly bald forehead!).
"""

from __future__ import annotations

from typing import Callable, Dict, List, Tuple

import bmesh
from mathutils import Vector

from core import Base, sm
from sculpt_engine import (
    add_crown_accents,
    add_mirrored_lock,
    add_sculpted_lock,
    add_under_curtain,
    add_unified_back_flow,
    build_sculpted_crown_shell,
    finalize_sculpted_mesh,
    skull_guide,
)


def _male_base_shell(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    hairline: List[Tuple[float, float]],
    part_az: float | None,
    crown_loft: float = 0.024,
    part_depth: float = 0.0042,
    flute_count: int = 22,
    flute_amp: float = 0.0012,
) -> None:
    def thick(az: float, el: float) -> float:
        t_top = sm(8.0, 74.0, el)
        t_back = sm(62.0, 145.0, abs(az))
        return 0.0078 + crown_loft * t_top * 0.72 + 0.0068 * t_back

    build_sculpted_crown_shell(
        bm, uv_layer, base, hairline, thick,
        part_az=part_az, part_depth=part_depth,
        flute_count=flute_count, flute_amp=flute_amp,
        na=38, nv=10, inner_margin=0.0022, ear_follow=0.58,
    )


def _add_blended_male_sides(
    bm, uv, base,
    side_len_el: float = -30.0,
    front_loft: float = 0.021,
    rear_loft: float = 0.015,
    wind_back: float = 0.006,
) -> None:
    """L2 continuous ear-covering side locks:
    start fused high in crown, glide cleanly OVER temple/ear (front_loft),
    and taper smoothly back/down toward rear_loft so they blend into L1 back F!
    """
    side_specs = [
        ([(48, 56, 0.020), (66, 26, front_loft), (74, -4, 0.016), (70, side_len_el, 0.011)], 0.050, 0.0110, 0.72),
        ([(62, 50, 0.019), (86, 18, front_loft + 0.002), (96, -10, rear_loft + 0.002), (94, side_len_el - 4, rear_loft - 0.003)], 0.054, 0.0114, 0.88),
        ([(78, 44, 0.018), (104, 14, rear_loft + 0.004), (114, -14, rear_loft), (112, side_len_el - 6, rear_loft - 0.004)], 0.052, 0.0112, 0.86),
    ]
    for specs, w, th, ef in side_specs:
        add_mirrored_lock(
            bm, uv, base, skull_guide(base, specs, ear=ef),
            width=w, thickness=th, samples=10,
            root_w=0.92, root_th=0.44, root_embed=0.0060,
            taper_start=0.60, tip_w=0.18, crest=0.15, flute=0.09,
            mid_swell=0.14, soft_tip=True,
            tip_curl=Vector((0.0, wind_back, 0.0)),
            clearance=0.0038,
        )


# ---------------------------------------------------------------------------
# M1: 7/3 Swept Side Layer (Ref: male_hair3.png — Unified Flow + Buoyant A)
# ---------------------------------------------------------------------------

def build_m1_swept_side_layer(base: Base) -> Tuple:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    hairline = [(0, 0.068), (28, 0.060), (52, 0.036), (72, -0.020), (96, -0.038), (124, -0.068), (152, -0.088), (180, -0.092)]
    _male_base_shell(bm, uv, base, hairline, part_az=28.0, crown_loft=0.023, part_depth=0.0048)

    # L0: subtle bang backing
    add_under_curtain(
        bm, uv, base, az_lo=-52.0, az_hi=28.0, z_top=0.078,
        hem_z_fn=lambda az: 0.032 + 0.012 * sm(0.0, 28.0, az),
        hang_out_fn=lambda az, dz: 0.005,
        thickness=0.0065, na=14, nv=6, clearance=0.0036, ear_follow=0.2,
    )

    # L1: ONE unified flowing back curtain + windswept F/G accents
    add_unified_back_flow(
        bm, uv, base,
        az_list=[-164, -146, -128, -112, 112, 128, 146, 164, 180],
        nape_z=-0.106, el_start=70.0,
        loft_start=0.015, loft_mid=0.019, loft_end=0.015,
        wind_back=0.007, width=0.066, thickness=0.0124,
        sway_deg=-3.0, seed=111, soft_tip=True, add_wind_accents=False,
    )

    # L2: Smooth ear/side locks gliding cleanly over transition into L1
    _add_blended_male_sides(bm, uv, base, side_len_el=-28.0, front_loft=0.022, rear_loft=0.016, wind_back=0.006)

    # L3: Voluminous crown arch + soft sweeping 7/3 bangs (strictly above L2)
    crown_l3 = [
        ([(28, 84, 0.025), (-2, 68, 0.031), (-42, 48, 0.028), (-74, 24, 0.021)], 0.062, 0.0122),
        ([(30, 82, 0.025), (56, 62, 0.030), (84, 38, 0.026), (106, 14, 0.019)], 0.060, 0.0120),
        ([(24, 86, 0.025), (-18, 72, 0.030), (-116, 52, 0.026), (-142, 26, 0.020)], 0.060, 0.0120),
        ([(30, 86, 0.025), (88, 68, 0.030), (138, 46, 0.026), (158, 22, 0.020)], 0.060, 0.0120),
    ]
    for specs, w, th in crown_l3:
        add_sculpted_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.58),
            width=w, thickness=th, samples=10,
            root_w=0.92, root_th=0.44, root_embed=0.0062,
            taper_start=0.60, tip_w=0.18, crest=0.16, flute=0.09,
            mid_swell=0.16, soft_tip=True, clearance=0.0040,
        )

    sweeps = [
        ([(28, 78, 0.025), (10, 48, 0.031), (-10, 22, 0.029), (-28, 2, 0.020)], 0.060, 0.0122, -6.0, Vector((-0.006, -0.002, -0.003))),
        ([(24, 76, 0.025), (-2, 46, 0.030), (-26, 18, 0.028), (-46, 0, 0.019)], 0.058, 0.0120, -8.0, Vector((-0.007, 0.001, -0.003))),
        ([(20, 80, 0.026), (-12, 52, 0.031), (-38, 24, 0.027), (-56, 4, 0.019)], 0.054, 0.0116, -10.0, Vector((-0.006, 0.003, -0.003))),
        ([(30, 70, 0.024), (20, 40, 0.029), (6, 16, 0.026), (-12, 1, 0.018)], 0.052, 0.0114, -4.0, Vector((-0.004, -0.002, -0.003))),
        ([(32, 76, 0.025), (44, 44, 0.029), (56, 16, 0.026), (64, -4, 0.018)], 0.052, 0.0116, 6.0, Vector((0.005, 0.002, -0.003))),
        ([(34, 70, 0.024), (48, 38, 0.028), (60, 12, 0.024), (68, -10, 0.016)], 0.048, 0.0110, 8.0, Vector((0.004, 0.002, -0.002))),
    ]
    for specs, w, th, rl, curl in sweeps:
        add_sculpted_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.35),
            width=w, thickness=th, samples=11,
            root_w=0.92, root_th=0.44, root_embed=0.0060,
            taper_start=0.58, tip_w=0.14, crest=0.16, flute=0.10,
            mid_swell=0.16, roll_deg=rl, tip_curl=curl, clearance=0.0038,
        )

    # L4: Soft integrated crown volume crests sweeping along dome A (NO floating wings!)
    add_crown_accents(bm, uv, base, [
        ([(28, 82, 0.024), (8, 72, 0.032), (-24, 58, 0.029)], 0.042, 0.010, None),
        ([(30, 80, 0.024), (50, 68, 0.031), (82, 52, 0.027)], 0.040, 0.010, None),
        ([(24, 82, 0.024), (176, 68, 0.031), (160, 44, 0.026)], 0.042, 0.010, None),
    ])

    return finalize_sculpted_mesh("char_hair_m01_swept_side_layer", bm, base)


# ---------------------------------------------------------------------------
# M2: Fluffy Wolf Layer (Ref: male_hair4.png — Buoyant A + Windswept Back)
# ---------------------------------------------------------------------------

def build_m2_fluffy_wolf_layer(base: Base) -> Tuple:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    hairline = [(0, 0.058), (26, 0.050), (50, 0.028), (74, -0.024), (98, -0.044), (126, -0.072), (154, -0.092), (180, -0.096)]
    _male_base_shell(bm, uv, base, hairline, part_az=12.0, crown_loft=0.026, part_depth=0.0032)

    add_under_curtain(
        bm, uv, base, az_lo=-50.0, az_hi=50.0, z_top=0.078,
        hem_z_fn=lambda az: 0.030 + 0.010 * sm(0.0, 48.0, abs(az)),
        hang_out_fn=lambda az, dz: 0.005,
        thickness=0.0066, na=16, nv=6, clearance=0.0036, ear_follow=0.2,
    )

    # L1: Unified cohesive wolf-layer back with breezy swept tips (NOT 3 chopped rows!)
    add_unified_back_flow(
        bm, uv, base,
        az_list=[-164, -146, -128, -110, 110, 128, 146, 164, 180],
        nape_z=-0.120, el_start=70.0,
        loft_start=0.016, loft_mid=0.021, loft_end=0.016,
        wind_back=0.009, width=0.066, thickness=0.0126,
        sway_deg=3.5, seed=211, soft_tip=True, add_wind_accents=False,
    )

    # L2: Fluffy ear/side blend locks
    _add_blended_male_sides(bm, uv, base, side_len_el=-34.0, front_loft=0.024, rear_loft=0.018, wind_back=0.010)

    # L3: Plush crown arch + airy layered diagonal bangs
    crown_l3 = [
        ([(14, 86, 0.027), (42, 68, 0.034), (78, 44, 0.030), (108, 20, 0.022)], 0.062, 0.0126),
        ([(14, 86, 0.027), (-26, 70, 0.034), (-66, 46, 0.030), (-98, 22, 0.022)], 0.062, 0.0126),
        ([(14, 86, 0.027), (118, 66, 0.032), (150, 42, 0.028), (170, 18, 0.022)], 0.062, 0.0126),
        ([(14, 86, 0.027), (-118, 66, 0.032), (-150, 42, 0.028), (-170, 18, 0.022)], 0.062, 0.0126),
    ]
    for specs, w, th in crown_l3:
        add_sculpted_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.60),
            width=w, thickness=th, samples=10,
            root_w=0.92, root_th=0.44, root_embed=0.0062,
            taper_start=0.60, tip_w=0.18, crest=0.17, flute=0.10,
            mid_swell=0.18, soft_tip=True, clearance=0.0040,
        )

    bangs = [
        ([(14, 78, 0.026), (4, 46, 0.032), (-10, 18, 0.029), (-24, -2, 0.020)], 0.060, 0.0124, -6.0, Vector((-0.005, -0.002, -0.003))),
        ([(8, 74, 0.025), (16, 42, 0.031), (22, 16, 0.028), (14, -4, 0.019)], 0.056, 0.0120, 4.0, Vector((-0.004, -0.002, -0.003))),
        ([(20, 76, 0.026), (32, 44, 0.031), (42, 16, 0.027), (46, -4, 0.019)], 0.056, 0.0118, 8.0, Vector((0.006, 0.001, -0.003))),
        ([(-4, 76, 0.026), (-22, 46, 0.031), (-38, 18, 0.027), (-48, -4, 0.019)], 0.058, 0.0120, -8.0, Vector((-0.006, 0.001, -0.003))),
        ([(28, 80, 0.026), (48, 48, 0.031), (60, 20, 0.026), (66, -4, 0.018)], 0.052, 0.0114, 10.0, Vector((0.006, 0.002, -0.003))),
        ([(-16, 80, 0.026), (-42, 48, 0.031), (-58, 20, 0.026), (-66, -4, 0.018)], 0.054, 0.0114, -10.0, Vector((-0.006, 0.002, -0.003))),
    ]
    for specs, w, th, rl, curl in bangs:
        add_sculpted_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.35),
            width=w, thickness=th, samples=11,
            root_w=0.92, root_th=0.44, root_embed=0.0060,
            taper_start=0.56, tip_w=0.14, crest=0.17, flute=0.10,
            mid_swell=0.18, roll_deg=rl, tip_curl=curl, clearance=0.0038,
        )

    # L4: Integrated buoyant crown volume crests (NO floating hover flaps!)
    add_crown_accents(bm, uv, base, [
        ([(14, 82, 0.025), (-10, 74, 0.034), (-38, 56, 0.030)], 0.044, 0.0105, None),
        ([(18, 82, 0.025), (44, 70, 0.033), (76, 52, 0.028)], 0.042, 0.010, None),
        ([(12, 82, 0.025), (176, 68, 0.033), (156, 44, 0.027)], 0.044, 0.0105, None),
    ])

    return finalize_sculpted_mesh("char_hair_m02_fluffy_wolf_layer", bm, base)


# ---------------------------------------------------------------------------
# M3: Center-Parted Curtain Layer (Ref: male_hair5.png — Unified Flow + Lift)
# ---------------------------------------------------------------------------

def build_m3_curtain_center_part(base: Base) -> Tuple:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    hairline = [(0, 0.068), (24, 0.062), (48, 0.036), (72, -0.022), (96, -0.042), (126, -0.070), (154, -0.090), (180, -0.094)]
    _male_base_shell(bm, uv, base, hairline, part_az=0.0, crown_loft=0.024, part_depth=0.0052)

    # L1: Unified medium-length flowing curtain back + windswept G energy
    add_unified_back_flow(
        bm, uv, base,
        az_list=[-164, -146, -128, -110, 110, 128, 146, 164, 180],
        nape_z=-0.124, el_start=70.0,
        loft_start=0.015, loft_mid=0.020, loft_end=0.016,
        wind_back=0.008, width=0.066, thickness=0.0126,
        sway_deg=0.0, seed=311, soft_tip=True, add_wind_accents=False,
    )

    # L2: Continuous side locks tucking softly over ears and blending into L1
    _add_blended_male_sides(bm, uv, base, side_len_el=-38.0, front_loft=0.023, rear_loft=0.017, wind_back=0.008)

    # L3: Symmetrical voluminous crown + graceful M-arch curtain bangs
    add_mirrored_lock(
        bm, uv, base,
        skull_guide(base, [(6, 86, 0.026), (48, 68, 0.032), (92, 46, 0.027), (128, 20, 0.020)], ear=0.60),
        width=0.062, thickness=0.0124, samples=10,
        root_w=0.92, root_th=0.44, root_embed=0.0062,
        taper_start=0.60, tip_w=0.18, crest=0.16, flute=0.09, soft_tip=True,
    )
    add_mirrored_lock(
        bm, uv, base,
        skull_guide(base, [(8, 86, 0.026), (116, 68, 0.032), (150, 44, 0.027), (170, 18, 0.020)], ear=0.60),
        width=0.062, thickness=0.0124, samples=10,
        root_w=0.92, root_th=0.44, root_embed=0.0062,
        taper_start=0.60, tip_w=0.18, crest=0.16, flute=0.09, soft_tip=True,
    )

    curtain = [
        ([(4, 80, 0.025), (14, 48, 0.031), (28, 18, 0.029), (40, -6, 0.020)], 0.060, 0.0122, 8.0, Vector((0.006, 0.001, -0.003))),
        ([(12, 76, 0.025), (28, 46, 0.030), (44, 16, 0.028), (54, -12, 0.019)], 0.058, 0.0120, 10.0, Vector((0.005, 0.003, -0.003))),
        ([(2, 72, 0.023), (10, 42, 0.028), (18, 18, 0.025), (22, 0, 0.017)], 0.050, 0.0110, 4.0, Vector((0.003, -0.002, -0.003))),
        ([(20, 80, 0.025), (42, 50, 0.030), (58, 20, 0.027), (68, -10, 0.019)], 0.056, 0.0118, 10.0, Vector((0.005, 0.004, -0.003))),
    ]
    for specs, w, th, rl, curl in curtain:
        add_mirrored_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.45),
            width=w, thickness=th, samples=11,
            root_w=0.92, root_th=0.44, root_embed=0.0060,
            taper_start=0.58, tip_w=0.14, crest=0.16, flute=0.10,
            mid_swell=0.16, roll_deg=rl, tip_curl=curl, clearance=0.0038,
        )

    # L4: Soft flush mirrored crown volume crests at A
    add_crown_accents(bm, uv, base, [
        ([(6, 82, 0.024), (26, 72, 0.032), (56, 56, 0.028)], 0.042, 0.010, None),
        ([(-6, 82, 0.024), (-26, 72, 0.032), (-56, 56, 0.028)], 0.042, 0.010, None),
        ([(0, 82, 0.024), (180, 68, 0.032), (166, 46, 0.026)], 0.044, 0.010, None),
    ])

    return finalize_sculpted_mesh("char_hair_m03_curtain_center_part", bm, base)


# ---------------------------------------------------------------------------
# M4: Airy Swept-Back Sporty (Ref: male_hair1+2.png — E->F Priority + Less Forehead!)
# ---------------------------------------------------------------------------

def build_m4_swept_back_sporty(base: Base) -> Tuple:
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # Lower hairline slightly so forehead looks youthful & balanced (NOT overly exposed!)
    hairline = [(0, 0.056), (28, 0.054), (52, 0.040), (70, 0.004), (92, -0.026), (120, -0.058), (150, -0.078), (180, -0.086)]
    _male_base_shell(bm, uv, base, hairline, part_az=None, crown_loft=0.024, flute_count=22, flute_amp=0.0012)

    # L1: Unified flowing back F -> G with sporty windswept tail (NOT vertical walls cutting E!)
    add_unified_back_flow(
        bm, uv, base,
        az_list=[-166, -148, -130, 130, 148, 166, 180],
        nape_z=-0.098, el_start=66.0,
        loft_start=0.014, loft_mid=0.018, loft_end=0.014,
        wind_back=0.008, width=0.064, thickness=0.0120,
        sway_deg=0.0, seed=411, soft_tip=True, add_wind_accents=False,
    )

    # L2: STRICT E -> F PRIORITY! Horizontal swept-back temple/ear locks with tapered
    # embedded front roots (NO square block cut edges!) sweeping smoothly into L1!
    e_to_f_sweeps = [
        ([(42, 34, 0.012), (68, 24, 0.023), (98, 20, 0.022), (124, 14, 0.016), (144, 8, 0.012)], 0.052, 0.0114, 0.78),
        ([(50, 22, 0.012), (76, 12, 0.022), (104, 4, 0.021), (128, -4, 0.015), (148, -10, 0.012)], 0.050, 0.0112, 0.88),
        # Continuous sideburn emerging directly INSIDE the temple sweep (no floating oval!)
        ([(60, 16, 0.011), (70, -2, 0.013), (74, -20, 0.012), (72, -36, 0.008)], 0.036, 0.0094, 0.84),
        ([(76, 38, 0.016), (108, 22, 0.022), (132, 6, 0.016), (148, -14, 0.012)], 0.052, 0.0114, 0.84),
    ]
    for specs, w, th, ef in e_to_f_sweeps:
        add_mirrored_lock(
            bm, uv, base, skull_guide(base, specs, ear=ef),
            width=w, thickness=th, samples=10,
            root_w=0.52, root_th=0.28, root_embed=0.010,
            taper_start=0.58, tip_w=0.18, crest=0.15, flute=0.09,
            mid_swell=0.16, soft_tip=True,
            tip_curl=Vector((0.0, 0.005, 0.0)), clearance=0.0038,
        )

    # L3: Airy, fluffy swept-up & lightly separated crown crest (softly arches forward THEN back!)
    center_wave = [
        ([(0, 28, 0.012), (0, 52, 0.034), (0, 78, 0.038), (180, 62, 0.028), (180, 34, 0.020)], 0.060, 0.0126),
        ([(14, 28, 0.012), (16, 52, 0.033), (28, 76, 0.036), (156, 60, 0.027), (158, 32, 0.019)], 0.056, 0.0122),
        ([(28, 28, 0.012), (34, 50, 0.031), (48, 72, 0.033), (138, 54, 0.025), (144, 26, 0.018)], 0.054, 0.0118),
        ([(42, 28, 0.012), (52, 46, 0.027), (72, 60, 0.028), (124, 42, 0.023), (132, 18, 0.017)], 0.052, 0.0115),
    ]
    s0, w0, t0 = center_wave[0]
    add_sculpted_lock(
        bm, uv, base, skull_guide(base, s0, ear=0.45),
        width=w0, thickness=t0, samples=12,
        root_w=0.92, root_th=0.44, root_embed=0.0062,
        taper_start=0.62, tip_w=0.18, crest=0.18, flute=0.10,
        mid_swell=0.22, soft_tip=True, clearance=0.0036,
    )
    for specs, w, th in center_wave[1:]:
        add_mirrored_lock(
            bm, uv, base, skull_guide(base, specs, ear=0.50),
            width=w, thickness=th, samples=12,
            root_w=0.90, root_th=0.44, root_embed=0.0062,
            taper_start=0.62, tip_w=0.18, crest=0.18, flute=0.10,
            mid_swell=0.20, soft_tip=True, clearance=0.0036,
        )

    # L4: Soft diagonal forehead wisps (curving gracefully sideways!) + flush crown lift
    add_crown_accents(bm, uv, base, [
        ([(8, 46, 0.024), (24, 28, 0.025), (38, 14, 0.020)], 0.036, 0.0095, Vector((0.005, 0.002, -0.002))),
        ([(-8, 46, 0.024), (-26, 28, 0.025), (-42, 14, 0.020)], 0.036, 0.0095, Vector((-0.005, 0.002, -0.002))),
        ([(0, 62, 0.032), (0, 78, 0.039), (180, 64, 0.033)], 0.044, 0.0105, None),
        ([(20, 60, 0.031), (28, 74, 0.037), (156, 60, 0.031)], 0.040, 0.010, None),
        ([(-20, 60, 0.031), (-28, 74, 0.037), (-156, 60, 0.031)], 0.040, 0.010, None),
    ])

    return finalize_sculpted_mesh("char_hair_m04_swept_back_sporty", bm, base)


MALE_BUILDERS: Dict[str, Tuple[str, str, str, Callable]] = {
    "hair_m01_swept_side_layer": ("M1", "Swept Side Layer 7/3", "male_hair3.png", build_m1_swept_side_layer),
    "hair_m02_fluffy_wolf_layer": ("M2", "Fluffy Wolf Layer", "male_hair4.png", build_m2_fluffy_wolf_layer),
    "hair_m03_curtain_center_part": ("M3", "Curtain Center Part", "male_hair5.png", build_m3_curtain_center_part),
    "hair_m04_swept_back_sporty": ("M4", "Swept-Back Sporty (Airy)", "male_hair1+2.png", build_m4_swept_back_sporty),
}
