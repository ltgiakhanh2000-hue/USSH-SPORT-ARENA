"""Pixar-style sculpted volume & Flow-First helpers built on `hair_anime_v3`.

Measured Male Ear Anatomy (`char_student_male_hairless.blend`, POSE mode, +X side):
  - Anterior rim (tragus / front helix): az ≈ 81°–90°  (el = -42°..+3°)
  - Superior rim (top helix):            el ≈ +9°..+12° (z ≈ +0.018..+0.022 m, az 96°–120°)
  - Posterior rim (back helix):          az ≈ 126°–135° (down to el ≈ -45°)
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import bmesh
from mathutils import Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from core import Base, clamp, dirv, lerp, render_hair_views, setup_studio, sm  # noqa: E402,F401
from sculpt_engine import (  # noqa: E402,F401
    add_mirrored_lock,
    add_sculpted_lock,
    build_sculpted_crown_shell,
    catmull_rom,
    finalize_sculpted_mesh,
    skull_guide,
    skull_pt,
)

# Snug anatomical ear-contour hairline (az_abs_deg, z_meters) measured on male base
PIXAR_SNUG_EAR_HAIRLINE: List[Tuple[float, float]] = [
    (0, 0.056),
    (26, 0.052),
    (50, 0.036),
    (68, 0.002),
    (78, -0.014),   # snug in front of ear tragus (zero bare cheek gap!)
    (92, 0.014),    # arches smoothly over anterior ear rim
    (108, 0.019),   # clears superior ear helix tightly
    (124, 0.004),   # hugs down behind upper ear
    (134, -0.032),  # wraps behind posterior ear helix
    (148, -0.068),  # drops cleanly toward nape
    (180, -0.088),  # neat tapered nape base
]


def build_pixar_tapered_shell(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    hairline_pts: Optional[List[Tuple[float, float]]] = None,
    part_az: Optional[float] = None,
    crown_loft: float = 0.025,
    side_loft: float = 0.010,
    back_loft: float = 0.016,
    part_depth: float = 0.0026,
    flute_count: int = 30,
    flute_amp: float = 0.0012,
    na: int = 60,
    nv: int = 15,
) -> None:
    """Watertight double-walled hollow scalp shell with measured snug ear contour."""
    hl = hairline_pts if hairline_pts is not None else PIXAR_SNUG_EAR_HAIRLINE

    def thick(az: float, el: float) -> float:
        t_top = sm(10.0, 76.0, el)
        t_back = sm(68.0, 148.0, abs(az))
        t_side = sm(48.0, 88.0, abs(az)) * (1.0 - sm(112.0, 144.0, abs(az)))
        return side_loft + crown_loft * (t_top ** 1.06) * 0.78 + back_loft * t_back + 0.0025 * t_side

    build_sculpted_crown_shell(
        bm, uv_layer, base, hl, thick,
        part_az=part_az, part_depth=part_depth,
        flute_count=flute_count, flute_amp=flute_amp,
        na=na, nv=nv, inner_margin=0.0022, ear_follow=0.14,
        ao_crown=0.90, ao_edge=0.70, ao_inner=0.50,
    )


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


def add_pixar_wave_lock(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    guide_pts: Sequence[Vector],
    width: float,
    thickness: float,
    samples: int = 15,
    crest: float = 0.22,
    flute: float = 0.05,
    cup: float = 0.12,
    mid_swell: float = 0.22,
    root_w: float = 0.94,
    root_th: float = 0.45,
    root_embed: float = 0.0060,
    taper_start: float = 0.66,
    tip_w: float = 0.24,
    tip_th: float = 0.30,
    taper_pow: float = 0.95,
    tip_ext: float = 0.0030,
    tip_curl: Optional[Vector] = None,
    soft_tip: bool = True,
    roll_deg: float = 0.0,
    wave_amp_lat: float = 0.0,
    wave_amp_rad: float = 0.0,
    wave_freq: float = 1.0,
    wave_phase: float = 0.0,
    fold_tension: float = 0.0,
    clearance: float = 0.0038,
    use_clearance: bool = True,
    out_hint: Optional[Vector] = None,
    ao_scale: float = 1.0,
    flip_x: bool = False,
    hd_splits: Optional[int] = None,
    hd_wisp: Optional[bool] = None,
    hd_rad_lift: float = 0.36,
) -> List[bmesh.types.BMFace]:
    """Smooth thick Pixar sculpted wave mass with optional sinusoidal 3D S-wave or crisp folds."""
    pts = [p.copy() for p in guide_pts]
    if fold_tension > 1e-4 and len(pts) >= 3:
        pts = _piecewise_fold_spine(pts, samples, fold_tension)
    if (abs(wave_amp_lat) > 1e-5 or abs(wave_amp_rad) > 1e-5) and len(pts) >= 2:
        dense = catmull_rom(pts, samples)
        out_pts: List[Vector] = []
        n = len(dense)
        for i, p in enumerate(dense):
            t = i / float(max(1, n - 1))
            tg = (dense[min(n - 1, i + 1)] - dense[max(0, i - 1)]).normalized()
            n_rad = p.normalized() if p.length > 1e-6 else Vector((0.0, 0.0, 1.0))
            n_rad = n_rad - tg * n_rad.dot(tg)
            n_rad = n_rad.normalized() if n_rad.length > 1e-6 else Vector((0.0, 0.0, 1.0))
            n_lat = tg.cross(n_rad).normalized()
            env = math.sin(math.pi * t) ** 0.85
            s_val = math.sin(2.0 * math.pi * wave_freq * t + wave_phase)
            c_val = math.sin(2.0 * math.pi * wave_freq * t + wave_phase + 0.65)
            out_pts.append(p + n_lat * (wave_amp_lat * env * s_val) + n_rad * (wave_amp_rad * env * c_val))
        pts = out_pts

    return add_sculpted_lock(
        bm, uv_layer, base, pts,
        width=width, thickness=thickness, samples=samples,
        root_w=root_w, taper_start=taper_start, tip_w=tip_w, taper_pow=taper_pow,
        root_th=root_th, tip_th=tip_th, crest=crest, flute=flute, cup=cup,
        mid_swell=mid_swell, tip_ext=tip_ext, tip_curl=tip_curl,
        root_embed=root_embed, soft_tip=soft_tip, clearance=clearance,
        use_clearance=use_clearance, roll_deg=roll_deg, out_hint=out_hint,
        ao_scale=ao_scale, flip_x=flip_x,
        hd_splits=hd_splits, hd_wisp=hd_wisp, hd_rad_lift=hd_rad_lift,
    )


def add_pixar_sideburns(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    az_top: float = 73.0,
    az_bot: float = 81.0,
    el_top: float = 16.0,
    el_bot: float = -26.0,
    width: float = 0.032,
    thickness: float = 0.010,
    loft_top: float = 0.012,
    loft_bot: float = 0.005,
    add_rear_rim: bool = True,
    ao_scale: float = 0.94,
) -> None:
    """Anatomically seated Pixar sideburns flush against the anterior ear rim (az 73-81°),
    plus optional rear-ear rim bridge wrapping behind the posterior helix into the nape.
    """
    mid_az = lerp(az_top, az_bot, 0.54)
    mid_el = lerp(el_top, el_bot, 0.52)
    pts = skull_guide(
        base,
        [
            (az_top, el_top, loft_top),
            (mid_az, mid_el, lerp(loft_top, loft_bot, 0.42)),
            (az_bot, el_bot, loft_bot),
        ],
        ear=0.08,
    )
    add_mirrored_lock(
        bm, uv_layer, base, pts,
        width=width, thickness=thickness, samples=9,
        root_w=0.94, root_th=0.45, root_embed=0.0052,
        taper_start=0.58, tip_w=0.22, tip_th=0.30,
        crest=0.14, flute=0.04, mid_swell=0.12,
        soft_tip=True, tip_ext=0.0020,
        clearance=0.0030, ao_scale=ao_scale,
        hd_splits=2, hd_wisp=False, hd_rad_lift=0.28,
    )

    if add_rear_rim:
        # Clean snug tapered wrap arching directly behind the posterior ear helix into the nape
        rear_pts = skull_guide(
            base,
            [
                (108.0, 14.0, 0.018),
                (126.0, 2.0, 0.019),
                (136.0, -16.0, 0.016),
                (148.0, -32.0, 0.011),
                (166.0, -38.0, 0.009),
            ],
            ear=0.32,
        )
        add_mirrored_lock(
            bm, uv_layer, base, rear_pts,
            width=0.042, thickness=0.012, samples=11,
            root_w=0.92, root_th=0.44, root_embed=0.0055,
            taper_start=0.66, tip_w=0.32, tip_th=0.32,
            crest=0.14, flute=0.04, mid_swell=0.14,
            soft_tip=True, tip_ext=0.0020,
            clearance=0.0038, ao_scale=ao_scale,
            hd_splits=2, hd_wisp=False, hd_rad_lift=0.28,
        )


def add_full_back_flow_carpet(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    crown_el: float = 78.0,
    nape_el: float = -30.0,
    loft_top: float = 0.036,
    loft_mid: float = 0.030,
    loft_nape: float = 0.012,
    width: float = 0.088,
    thickness: float = 0.025,
    sway_deg: float = 6.0,
    tip_curl: Optional[Vector] = None,
    crest: float = 0.25,
    flute: float = 0.080,
    wave_amp_lat: float = 0.0,
    ao_scale: float = 0.98,
    az_tracks: Optional[Sequence[float]] = None,
) -> None:
    """Carpets the ENTIRE upper crown -> upper back -> mid back -> nape continuously
    with broad overlapping sculpted waves (ZERO smooth bare bowling-ball back dome!).
    """
    tracks = az_tracks if az_tracks is not None else (-148.0, -166.0, 180.0, 166.0, 148.0)
    for idx, az_mid in enumerate(tracks):
        sgn = -1.0 if az_mid < 0 else (1.0 if az_mid > 0 and az_mid != 180.0 else 0.0)
        # Keep roots tucked snugly high near crown, gently converging toward nape centerline
        az_top = 180.0 + (az_mid - 180.0 if az_mid > 0 else (az_mid + 180.0) - 360.0) * 0.62
        if az_mid == 180.0:
            az_top = 180.0
        az_bot = 180.0 + ((az_mid - 180.0) if az_mid > 0 else (az_mid + 180.0)) * 0.28
        if az_mid < 0:
            az_top = -180.0 + (az_mid + 180.0) * 0.62
            az_bot = -180.0 + (az_mid + 180.0) * 0.30
        elif az_mid < 180.0:
            az_top = 180.0 - (180.0 - az_mid) * 0.62
            az_bot = 180.0 - (180.0 - az_mid) * 0.30
        else:
            az_top = 180.0 - sway_deg * 0.6
            az_bot = 180.0 + sway_deg * 0.3

        specs = [
            (az_top, crown_el, loft_top * 0.72),
            (az_mid - sgn * sway_deg * 0.35, lerp(crown_el, 22.0, 0.48), loft_top),
            (az_mid, 18.0, loft_mid),
            (az_bot, lerp(18.0, nape_el, 0.56), lerp(loft_mid, loft_nape, 0.55)),
            (az_bot, nape_el, loft_nape),
        ]
        add_pixar_wave_lock(
            bm, uv_layer, base, skull_guide(base, specs, ear=0.22),
            width=width, thickness=thickness, samples=15,
            crest=crest, flute=flute, mid_swell=0.20,
            taper_start=0.68, tip_w=0.36, soft_tip=True,
            tip_curl=tip_curl, wave_amp_lat=wave_amp_lat * (1.0 if idx % 2 == 0 else -1.0),
            wave_freq=1.0, clearance=0.0038,
            ao_scale=ao_scale * (0.96 + 0.04 * (idx % 2)),
        )
