"""Isolated R&D Prototype: High-Density Multi-Strand Mesh vs. Blender 5.3 Fur Hair (CURVES).

Compares TWO approaches on 1 Male sample (M4: 6/4 Middle-Part Comma) and
1 Female sample (F4: Half-Up Layered Waves) against the current Pixar Sculpted v4 baseline:
  - Method A (`*_hd`):  ~4-5x higher polygon density, 24-vert 5-ridge sculpted profile,
                        24-30 spline samples, split sub-strands, wispy flyaways, 2048px fiber PBR.
                        Watertight (NM=0, Open=0), exportable to GLB / Three.js.
  - Method B (`*_fur`): True Blender 5.3 `hair_curves` groom (22k M4 / 28k F4 curves,
                        330k-450k control points) over a recessed matte dark scalp cap
                        (+ cobalt-navy tie on F4), shaded with `ShaderNodeBsdfHairPrincipled`
                        (CHIANG / MELANIN driven by Hair Info -> Intercept).

Strictly isolated inside `assets-src/blender/pixar_hair/previews/exp_fur_highres/`.
Zero production `.blend` or `.glb` files are modified.

Usage:
  blender --background --python assets-src/blender/pixar_hair/exp_fur_highres_demo.py
  blender --background --python assets-src/blender/pixar_hair/exp_fur_highres_demo.py -- --only male --fast
  blender --background --python assets-src/blender/pixar_hair/exp_fur_highres_demo.py -- --only female --fast
"""

from __future__ import annotations

import json
import math
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from core import (
    Base,
    _add_area,
    _ensure_cam,
    clamp,
    dirv,
    interp,
    lerp,
    setup_studio,
    sm,
    vec_to_azel,
)
from pixar_helpers import (
    PIXAR_SNUG_EAR_HAIRLINE,
    _piecewise_fold_spine,
    skull_guide,
    skull_pt,
)
from sculpt_engine import (
    _get_col_layer,
    _orient_faces_outward,
    _relax_spine_clearance,
    add_hair_tie,
    add_under_curtain,
    build_sculpted_crown_shell,
    catmull_rom,
    create_accent_material,
)
from styles_female import build_f4_half_up_layered
from styles_male import build_m04_middle_part_comma

OUT_DIR = HERE / "previews" / "exp_fur_highres"
OUT_DIR.mkdir(parents=True, exist_ok=True)
META_PATH = OUT_DIR / "exp_meta.json"


# ---------------------------------------------------------------------------
# Shared Guide Specification (Single Flow Truth for Both Method A & Method B)
# ---------------------------------------------------------------------------

@dataclass
class LockGuide:
    pts: List[Vector]
    width: float
    thickness: float
    kind: str = "main"          # main, comma, back, side, sideburn, gather, cheek, tail, wave
    samples: int = 24
    root_w: float = 0.94
    root_th: float = 0.45
    root_embed: float = 0.0058
    taper_start: float = 0.62
    tip_w: float = 0.22
    tip_th: float = 0.28
    taper_pow: float = 0.95
    crest: float = 0.24
    flute: float = 0.14
    cup: float = 0.16
    mid_swell: float = 0.22
    tip_ext: float = 0.0032
    tip_curl: Optional[Vector] = None
    soft_tip: bool = True
    roll_deg: float = 0.0
    fold_tension: float = 0.0
    clearance: float = 0.0042
    ao_scale: float = 1.0
    use_clearance: bool = True
    out_hint: Optional[Vector] = None
    fur_count: int = 0
    fur_clump_count: int = 4
    fur_clump_str: float = 0.45
    fur_frizz: float = 0.0020
    fur_wave: float = 0.0018
    fur_wave_freq: float = 1.5
    fur_spread_rad: float = 1.0
    fur_loft_bias: float = 0.0
    fur_thick_mul: float = 1.0
    split_children: int = 2
    tags: Tuple[str, ...] = field(default_factory=tuple)


def _mirror_pts(pts: Sequence[Vector]) -> List[Vector]:
    return [Vector((-p.x, p.y, p.z)) for p in pts]


def _ang_diff(a: float, b: float) -> float:
    return ((a - b + 180.0) % 360.0) - 180.0


def _collect_m4_guides(base: Base) -> Tuple[List[Tuple[float, float]], List[LockGuide]]:
    hairline = [(0, 0.062), (26, 0.056), *PIXAR_SNUG_EAR_HAIRLINE[2:]]
    guides: List[LockGuide] = []

    # 1. Sideburns + rear-ear rim bridge (both sides)
    sb_pts = skull_guide(base, [(73.0, 16.0, 0.012), (77.5, -6.0, 0.009), (81.0, -26.0, 0.005)], ear=0.08)
    rear_pts = skull_guide(base, [(108.0, 14.0, 0.018), (126.0, 2.0, 0.019), (136.0, -16.0, 0.016), (148.0, -32.0, 0.011), (166.0, -38.0, 0.009)], ear=0.32)
    for flip in (False, True):
        guides.append(LockGuide(
            pts=_mirror_pts(sb_pts) if flip else [p.copy() for p in sb_pts],
            width=0.032, thickness=0.010, kind="sideburn", samples=18,
            taper_start=0.58, tip_w=0.18, crest=0.16, flute=0.10, mid_swell=0.12,
            soft_tip=True, clearance=0.0030, ao_scale=0.94,
            fur_count=520, fur_clump_count=3, fur_clump_str=0.38, fur_frizz=0.0014, fur_wave=0.0010, fur_thick_mul=0.82,
            split_children=2,
        ))
        guides.append(LockGuide(
            pts=_mirror_pts(rear_pts) if flip else [p.copy() for p in rear_pts],
            width=0.042, thickness=0.012, kind="side", samples=22,
            taper_start=0.66, tip_w=0.28, crest=0.16, flute=0.10, mid_swell=0.14,
            soft_tip=True, clearance=0.0038, ao_scale=0.94,
            fur_count=620, fur_clump_count=3, fur_clump_str=0.40, fur_frizz=0.0016, fur_wave=0.0012, fur_thick_mul=0.88,
            split_children=2,
        ))

    # 2. Snug side wraps (both sides)
    for specs, w, th in (
        ([(48, 42, 0.019), (80, 28, 0.026), (118, 14, 0.028), (150, -4, 0.021), (174, -24, 0.012)], 0.070, 0.020),
        ([(60, 22, 0.015), (94, 12, 0.020), (128, -4, 0.021), (156, -22, 0.015), (174, -30, 0.010)], 0.066, 0.018),
    ):
        base_pts = skull_guide(base, specs, ear=0.35)
        for flip in (False, True):
            guides.append(LockGuide(
                pts=_mirror_pts(base_pts) if flip else [p.copy() for p in base_pts],
                width=w, thickness=th, kind="side", samples=26,
                taper_start=0.68, tip_w=0.30, crest=0.20, flute=0.13, mid_swell=0.18,
                soft_tip=True, clearance=0.0038,
                fur_count=1050, fur_clump_count=4, fur_clump_str=0.45, fur_frizz=0.0018, fur_wave=0.0016,
                split_children=2,
            ))

    # 3. Full back flow carpet (crown -> back -> nape)
    sway_deg = 4.0
    tracks = (-148.0, -166.0, 180.0, 166.0, 148.0)
    for idx, az_mid in enumerate(tracks):
        sgn = -1.0 if az_mid < 0 else (1.0 if az_mid > 0 and az_mid != 180.0 else 0.0)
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
            (az_top, 82.0, 0.039 * 0.72),
            (az_mid - sgn * sway_deg * 0.35, lerp(82.0, 22.0, 0.48), 0.039),
            (az_mid, 18.0, 0.032),
            (az_bot, lerp(18.0, -30.0, 0.56), lerp(0.032, 0.012, 0.55)),
            (az_bot, -30.0, 0.012),
        ]
        guides.append(LockGuide(
            pts=skull_guide(base, specs, ear=0.22),
            width=0.088, thickness=0.027, kind="back", samples=28,
            taper_start=0.68, tip_w=0.30, crest=0.26, flute=0.16, mid_swell=0.20,
            soft_tip=True, clearance=0.0038, ao_scale=0.96 + 0.04 * (idx % 2),
            fur_count=1280, fur_clump_count=5, fur_clump_str=0.46, fur_frizz=0.0020, fur_wave=0.0020,
            split_children=3,
        ))

    # 4. Two slender comma locks (6/4 asymmetric part at -14 deg)
    comma_specs = [
        ([(-11, 46, 0.020), (2, 58, 0.050), (24, 46, 0.045), (32, 24, 0.035), (20, 8, 0.022)], 0.044, 0.017, 0.10, 6.0, 920),
        ([(-16, 46, 0.018), (-24, 55, 0.040), (-40, 42, 0.039), (-42, 24, 0.030), (-32, 10, 0.020)], 0.036, 0.015, 0.09, -6.0, 780),
    ]
    for specs, w, th, tw, rl, fc in comma_specs:
        guides.append(LockGuide(
            pts=skull_guide(base, specs, ear=0.25),
            width=w, thickness=th, kind="comma", samples=26,
            root_w=0.95, root_th=0.46, root_embed=0.0058,
            taper_start=0.56, tip_w=tw, tip_th=0.24, soft_tip=False,
            crest=0.27, flute=0.15, mid_swell=0.24, tip_ext=0.0032,
            roll_deg=rl, fold_tension=0.78, clearance=0.0046,
            fur_count=fc, fur_clump_count=3, fur_clump_str=0.52, fur_frizz=0.0016, fur_wave=0.0018, fur_thick_mul=0.88,
            split_children=2,
        ))

    # 5. Six big swept-back main locks (3 big 6-side + 3 small 4-side)
    swept_specs = [
        ([(4, 44, 0.022), (18, 56, 0.052), (52, 42, 0.048), (98, 26, 0.036), (146, 6, 0.022)], 0.072, 0.025, 0.76, 1180),
        ([(-10, 60, 0.025), (14, 70, 0.056), (58, 54, 0.048), (114, 32, 0.036), (158, 6, 0.022)], 0.078, 0.027, 0.74, 1250),
        ([(-12, 74, 0.026), (34, 76, 0.052), (96, 56, 0.042), (150, 24, 0.028)], 0.082, 0.027, 0.62, 1250),
        ([(-26, 42, 0.020), (-42, 50, 0.042), (-74, 36, 0.038), (-118, 20, 0.028), (-156, 2, 0.020)], 0.058, 0.021, 0.76, 980),
        ([(-18, 58, 0.023), (-42, 64, 0.046), (-84, 48, 0.039), (-132, 24, 0.028), (-164, 0, 0.020)], 0.064, 0.022, 0.74, 1080),
        ([(-16, 74, 0.025), (-56, 72, 0.045), (-112, 50, 0.036), (-156, 20, 0.024)], 0.068, 0.023, 0.62, 1080),
    ]
    for specs, w, th, ft, fc in swept_specs:
        guides.append(LockGuide(
            pts=skull_guide(base, specs, ear=0.34),
            width=w, thickness=th, kind="main", samples=28,
            root_w=0.96, root_th=0.46, root_embed=0.0058,
            taper_start=0.68, tip_w=0.22, crest=0.27, flute=0.16, mid_swell=0.24,
            soft_tip=True, fold_tension=ft, clearance=0.0042,
            fur_count=fc, fur_clump_count=4, fur_clump_str=0.48, fur_frizz=0.0019, fur_wave=0.0020,
            split_children=3,
        ))

    return hairline, guides


def _make_gather_pts(
    base: Base,
    start_az: float,
    start_el: float,
    tie_anchor: Vector,
    loft_start: float = 0.022,
    loft_mid: float = 0.026,
    ear_follow: float = 0.74,
) -> List[Vector]:
    p0 = skull_pt(base, start_az, start_el, loft_start, ear=ear_follow)
    t_az, t_el = vec_to_azel(tie_anchor)
    da = _ang_diff(t_az, start_az)
    p1 = skull_pt(base, start_az + da * 0.36, lerp(start_el, t_el, 0.34), loft_mid, ear=ear_follow)
    p2 = skull_pt(base, start_az + da * 0.72, lerp(start_el, t_el, 0.70), lerp(loft_mid, 0.012, 0.45), ear=ear_follow)
    return [p0, p1, p2, tie_anchor.copy()]


def _collect_f4_guides(base: Base) -> Tuple[List[Tuple[float, float]], List[LockGuide], Vector, Vector]:
    hairline = [(0, 0.066), (26, 0.058), (52, 0.030), (74, -0.022), (98, -0.044), (126, -0.072), (154, -0.092), (180, -0.096)]
    guides: List[LockGuide] = []

    # 1. Slender arched 7/3 comma wisp (protects female +X left eye!)
    guides.append(LockGuide(
        pts=skull_guide(base, [(26, 78, 0.031), (6, 52, 0.040), (-18, 24, 0.039), (-42, -2, 0.033), (-54, -22, 0.027)], ear=0.52),
        width=0.046, thickness=0.018, kind="comma", samples=26,
        root_w=0.94, root_th=0.45, root_embed=0.0064,
        taper_start=0.58, tip_w=0.18, crest=0.24, flute=0.14, mid_swell=0.24,
        soft_tip=True, fold_tension=0.54, roll_deg=-7.0,
        tip_curl=Vector((-0.006, -0.002, -0.001)), clearance=0.0072,
        fur_count=900, fur_clump_count=3, fur_clump_str=0.50, fur_frizz=0.0016, fur_wave=0.0020, fur_thick_mul=0.88,
        split_children=2,
    ))

    # 2. Four swept folded bang locks
    sweeps = [
        ([(28, 76, 0.030), (-10, 48, 0.037), (-40, 16, 0.035), (-58, -16, 0.028), (-60, -40, 0.022)], 0.068, 0.022, -8.0, 0.54, Vector((-0.006, 0.002, -0.001)), 1050),
        ([(24, 74, 0.029), (-26, 44, 0.035), (-58, 12, 0.032), (-72, -20, 0.025), (-70, -48, 0.020)], 0.064, 0.0215, -9.0, 0.52, None, 980),
        ([(24, 76, 0.029), (44, 46, 0.035), (60, 12, 0.032), (66, -20, 0.025), (62, -44, 0.020)], 0.062, 0.021, 8.0, 0.52, Vector((0.005, 0.002, -0.001)), 980),
        ([(26, 72, 0.027), (54, 42, 0.033), (70, 10, 0.029), (74, -22, 0.023), (70, -46, 0.019)], 0.058, 0.0195, 9.0, 0.48, None, 900),
    ]
    for specs, w, th, rl, ft, curl, fc in sweeps:
        guides.append(LockGuide(
            pts=skull_guide(base, specs, ear=0.54),
            width=w, thickness=th, kind="main", samples=26,
            root_w=0.95, root_th=0.46, root_embed=0.0064,
            taper_start=0.64, tip_w=0.22, crest=0.24, flute=0.15, mid_swell=0.24,
            soft_tip=True, fold_tension=ft, roll_deg=rl, tip_curl=curl, clearance=0.0070,
            fur_count=fc, fur_clump_count=4, fur_clump_str=0.48, fur_frizz=0.0018, fur_wave=0.0022,
            split_children=3,
        ))

    # 3. Cheek-framing side locks (both sides)
    ck_pts = [skull_pt(base, 48, 46, 0.027, ear=0.58), skull_pt(base, 72, 12, 0.030, ear=0.72), skull_pt(base, 76, -16, 0.026, ear=0.74), Vector((0.104, -0.046, -0.094))]
    for flip in (False, True):
        guides.append(LockGuide(
            pts=_mirror_pts(ck_pts) if flip else [p.copy() for p in ck_pts],
            width=0.056, thickness=0.0185, kind="cheek", samples=24,
            root_w=0.94, root_th=0.45, root_embed=0.0060,
            taper_start=0.60, tip_w=0.20, crest=0.23, flute=0.14, mid_swell=0.21,
            soft_tip=True, fold_tension=0.42, clearance=0.0070,
            fur_count=850, fur_clump_count=3, fur_clump_str=0.46, fur_frizz=0.0018, fur_wave=0.0020,
            split_children=2,
        ))

    # 4. Half-up gather streams into rear anchor
    anchor = skull_pt(base, 180.0, 2.0, 0.023, ear=0.0)
    axis_dir = Vector((0.0, 0.94, -0.34)).normalized()
    for az, el in ((70, 48), (110, 48), (148, 58)):
        for sgn in (1.0, -1.0):
            guides.append(LockGuide(
                pts=_make_gather_pts(base, sgn * az, el, anchor, loft_start=0.022, loft_mid=0.026, ear_follow=0.74),
                width=0.064, thickness=0.020, kind="gather", samples=24,
                root_w=0.92, root_th=0.38, root_embed=0.0068,
                taper_start=0.60, tip_w=0.26, crest=0.22, flute=0.14, mid_swell=0.22,
                soft_tip=True, fold_tension=0.46, clearance=0.0056,
                fur_count=850, fur_clump_count=4, fur_clump_str=0.46, fur_frizz=0.0018, fur_wave=0.0016,
                split_children=2,
            ))

    # 5. Half-up ponytail core + 6 sculpted tail clumps
    d = axis_dir
    right = d.cross(Vector((0.0, 0.0, 1.0))).normalized()
    out_d = Vector((d.x, d.y, 0.0)).normalized()
    length, bulge, back_arch = 0.146, 0.045, 0.058
    core_pts = [
        anchor - d * 0.010,
        anchor + out_d * (back_arch * 0.55) + Vector((0.0, 0.0, d.z * 0.032 + 0.012)),
        anchor + out_d * (back_arch * 0.95) + Vector((0.0, 0.0, -length * 0.28)),
        anchor + out_d * (back_arch * 1.00) + Vector((0.0, 0.0, -length * 0.68)),
        anchor + out_d * (back_arch * 0.85) + Vector((0.0, 0.0, -length)),
    ]
    guides.append(LockGuide(
        pts=core_pts, width=bulge * 1.48, thickness=bulge * 0.80, kind="tail", samples=24,
        root_w=0.45, taper_start=0.58, tip_w=0.24, crest=0.23, flute=0.14, mid_swell=0.26,
        soft_tip=True, out_hint=d + Vector((0.0, 0.0, 0.3)), clearance=0.005, ao_scale=0.84,
        fur_count=1000, fur_clump_count=5, fur_clump_str=0.45, fur_frizz=0.0024, fur_wave=0.0028,
        split_children=0,
    ))
    for i in range(6):
        ang = (i / 6.0) * 2.0 * math.pi
        ca, sa = math.cos(ang), math.sin(ang)
        spread = bulge * 0.62
        lat = right * (ca * spread) + out_d * (sa * spread * 0.55)
        L = length * (0.90 + 0.12 * (0.5 + 0.5 * math.sin(ang * 2.0 + 0.6)))
        pts = [
            anchor - d * 0.006 + lat * 0.24,
            anchor + out_d * (back_arch * 0.52) + lat * 0.92 + Vector((0.0, 0.0, d.z * 0.035 + 0.016)),
            anchor + out_d * (back_arch * 0.98) + lat * 1.24 + Vector((0.0, 0.0, -L * 0.26)),
            anchor + out_d * (back_arch * 1.05 + sa * 0.010) + lat * 1.12 + Vector((0.0, 0.0, -L * 0.64)),
            anchor + out_d * (back_arch * 0.88 + 0.014 * (0.5 + 0.5 * sa)) + lat * 0.64 + Vector((0.0, 0.0, -L)),
        ]
        hint = (right * ca + out_d * (0.9 + 0.4 * sa) + Vector((0.0, 0.0, 0.18))).normalized()
        guides.append(LockGuide(
            pts=pts, width=bulge * 0.86, thickness=0.0185, kind="tail", samples=24,
            root_w=0.44, taper_start=0.60, tip_w=0.20, crest=0.24, flute=0.15, mid_swell=0.26,
            roll_deg=ca * -16.0, soft_tip=True, out_hint=hint, clearance=0.005,
            fur_count=620, fur_clump_count=3, fur_clump_str=0.48, fur_frizz=0.0026, fur_wave=0.0032,
            split_children=2,
        ))

    # 6. Seven flowing shoulder waves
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
        guides.append(LockGuide(
            pts=[p0, p1, p2, p3], width=0.078, thickness=0.021, kind="wave", samples=28,
            root_w=0.95, root_th=0.46, root_embed=0.0062,
            taper_start=0.68, tip_w=0.30, crest=0.23, flute=0.15, mid_swell=0.24,
            soft_tip=True, fold_tension=0.34, tip_curl=out_h * 0.005 + out_side * 0.003,
            clearance=0.0066, ao_scale=0.93 + 0.06 * (idx % 2),
            fur_count=1080, fur_clump_count=5, fur_clump_str=0.46, fur_frizz=0.0024, fur_wave=0.0032, fur_wave_freq=1.8,
            split_children=3,
        ))

    # 7. Crown lift crests sealing top part line
    for specs, w, th in (
        ([(28, 82, 0.029), (4, 72, 0.036), (-30, 54, 0.031)], 0.056, 0.0175),
        ([(24, 80, 0.029), (52, 70, 0.035), (86, 52, 0.030)], 0.054, 0.0170),
        ([(26, 84, 0.029), (180, 68, 0.036), (166, 46, 0.030)], 0.058, 0.0175),
    ):
        guides.append(LockGuide(
            pts=skull_guide(base, specs, ear=0.45),
            width=w, thickness=th, kind="main", samples=22,
            root_w=0.90, root_th=0.42, root_embed=0.0068,
            taper_start=0.60, tip_w=0.20, crest=0.23, flute=0.14, mid_swell=0.22,
            soft_tip=True, fold_tension=0.35, clearance=0.0044,
            fur_count=720, fur_clump_count=3, fur_clump_str=0.42, fur_frizz=0.0018, fur_wave=0.0018,
            split_children=2,
        ))

    return hairline, guides, anchor, axis_dir


# ---------------------------------------------------------------------------
# Method A: High-Density Multi-Strand Sculpted Mesh (24-vert + 2048px Fiber PBR)
# ---------------------------------------------------------------------------

def _hd_24vert_profile(crest: float = 0.24, flute: float = 0.14, cup: float = 0.16) -> List[Tuple[float, float, float]]:
    """Exact 24-vertex sculpted cross-section: 5 fiber ridges + 4 deep grooves + concave underside."""
    right_top = [
        (0.00, 0.96 + crest, 1.00),                          # 0: center ridge
        (0.14, 0.78 + crest * 0.22 - flute * 0.98, 0.67),    # 1: groove 1R
        (0.28, 0.90 + crest * 0.72, 0.98),                   # 2: ridge 1R
        (0.43, 0.68 + crest * 0.16 - flute * 1.02, 0.65),    # 3: groove 2R
        (0.58, 0.80 + crest * 0.58, 0.95),                   # 4: ridge 2R
        (0.73, 0.50 - cup * 0.10 - flute * 0.62, 0.70),      # 5: groove 3R
        (0.87, 0.38 - cup * 0.20, 0.88),                     # 6: shoulder R
        (1.00, -0.02 - cup * 0.52, 0.72),                    # 7: feathered wing R
    ]
    bottom = [
        (0.80, -0.20 - cup * 0.30, 0.61),                    # 8
        (0.56, -0.30 - cup * 0.20, 0.55),                    # 9
        (0.32, -0.35 - cup * 0.14, 0.52),                    # 10
        (0.12, -0.38 - cup * 0.10, 0.49),                    # 11
        (0.00, -0.39 - cup * 0.08, 0.48),                    # 12
        (-0.12, -0.38 - cup * 0.10, 0.49),                   # 13
        (-0.32, -0.35 - cup * 0.14, 0.52),                   # 14
        (-0.56, -0.30 - cup * 0.20, 0.55),                   # 15
        (-0.80, -0.20 - cup * 0.30, 0.61),                   # 16
    ]
    left_top = [(-x, y, ao) for x, y, ao in reversed(right_top[1:])]  # 7 verts (17..23)
    return right_top + bottom + left_top  # exactly 24 verts


def _hd_16vert_profile(crest: float = 0.22, flute: float = 0.12, cup: float = 0.14) -> List[Tuple[float, float, float]]:
    """Crisp 16-vertex fine ribbed profile for split secondary strands & wispy flyaways."""
    return [
        (0.00, 0.94 + crest, 1.00),
        (0.22, 0.72 + crest * 0.20 - flute * 0.90, 0.70),
        (0.46, 0.80 + crest * 0.55, 0.96),
        (0.72, 0.48 - cup * 0.12, 0.86),
        (1.00, -0.02 - cup * 0.48, 0.72),
        (0.76, -0.22 - cup * 0.26, 0.60),
        (0.46, -0.32 - cup * 0.16, 0.54),
        (0.18, -0.36 - cup * 0.10, 0.50),
        (0.00, -0.38 - cup * 0.08, 0.48),
        (-0.18, -0.36 - cup * 0.10, 0.50),
        (-0.46, -0.32 - cup * 0.16, 0.54),
        (-0.76, -0.22 - cup * 0.26, 0.60),
        (-1.00, -0.02 - cup * 0.48, 0.72),
        (-0.72, 0.48 - cup * 0.12, 0.86),
        (-0.46, 0.80 + crest * 0.55, 0.96),
        (-0.22, 0.72 + crest * 0.20 - flute * 0.90, 0.70),
    ]


def _build_spine_frames(spine: List[Vector], out_hint: Optional[Vector] = None) -> Tuple[List[Vector], List[Vector], List[Vector]]:
    n = len(spine)
    T_list, N_list, B_list = [], [], []
    prev_N: Optional[Vector] = None
    prev_B: Optional[Vector] = None
    for idx, c in enumerate(spine):
        tg = (spine[min(n - 1, idx + 1)] - spine[max(0, idx - 1)]).normalized()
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
            bl = prev_N * 0.52 + N * 0.48
            bl -= tg * bl.dot(tg)
            if bl.length > 1e-5:
                N = bl.normalized()
        B = tg.cross(N).normalized()
        if prev_B is not None and B.dot(prev_B) < 0.0:
            B = -B
        prev_N, prev_B = N, B
        T_list.append(tg)
        N_list.append(N)
        B_list.append(B)
    return T_list, N_list, B_list


def add_hd_lock(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    pts_in: Sequence[Vector],
    width: float,
    thickness: float,
    prof: List[Tuple[float, float, float]],
    samples: int = 24,
    root_w: float = 0.94,
    root_th: float = 0.45,
    root_embed: float = 0.0058,
    taper_start: float = 0.62,
    tip_w: float = 0.18,
    tip_th: float = 0.28,
    taper_pow: float = 0.95,
    mid_swell: float = 0.22,
    tip_ext: float = 0.0032,
    tip_curl: Optional[Vector] = None,
    soft_tip: bool = True,
    roll_deg: float = 0.0,
    fold_tension: float = 0.0,
    clearance: float = 0.0042,
    use_clearance: bool = True,
    out_hint: Optional[Vector] = None,
    ao_scale: float = 1.0,
    wave_lat: float = 0.0,
    wave_rad: float = 0.0,
    wave_freq: float = 1.5,
    wave_phase: float = 0.0,
) -> List[bmesh.types.BMFace]:
    col_layer = _get_col_layer(bm)
    pts = [p.copy() for p in pts_in]
    if fold_tension > 1e-4 and len(pts) >= 3:
        spine = _piecewise_fold_spine(pts, samples, fold_tension * 0.62)
    else:
        spine = catmull_rom(pts, samples)

    if root_embed > 0.0 and samples >= 3:
        r0 = spine[0].normalized() if spine[0].length > 1e-6 else Vector((0.0, 0.0, 1.0))
        r1 = spine[1].normalized() if spine[1].length > 1e-6 else r0
        spine[0] = spine[0] - r0 * root_embed
        spine[1] = spine[1] - r1 * (root_embed * 0.35)
        root_th = min(root_th, 0.44)
        root_w = max(root_w, 0.90)

    if abs(wave_lat) > 1e-5 or abs(wave_rad) > 1e-5:
        _, N0, B0 = _build_spine_frames(spine, out_hint=out_hint)
        for idx in range(samples):
            t = idx / float(max(1, samples - 1))
            env = math.sin(math.pi * t) ** 0.85
            spine[idx] = (
                spine[idx]
                + B0[idx] * (wave_lat * env * math.sin(2.0 * math.pi * wave_freq * t + wave_phase))
                + N0[idx] * (wave_rad * env * math.cos(2.0 * math.pi * wave_freq * t + wave_phase))
            )

    if soft_tip:
        taper_pow = min(taper_pow, 0.80)
        tip_w = max(tip_w, 0.18)
        tip_th = max(tip_th, 0.34)
        tip_ext = min(tip_ext, 0.0024)

    if tip_curl is not None:
        for idx in range(samples):
            t = idx / float(max(1, samples - 1))
            if t > 0.58:
                u_c = ((t - 0.58) / 0.42) ** 2
                spine[idx] = spine[idx] + tip_curl * u_c

    if use_clearance:
        spine = _relax_spine_clearance(spine, base, clearance=clearance + thickness * 0.42, pin_start=1, iters=8)

    _, N_list, B_list = _build_spine_frames(spine, out_hint=out_hint)
    K = len(prof)
    rings, uv_rings, ao_rings = [], [], []

    for idx, c in enumerate(spine):
        t = idx / float(max(1, samples - 1))
        N, B = N_list[idx], B_list[idx]
        ang_deg = roll_deg * t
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
        half_w = max(0.0009, width * 0.5 * w_env)
        half_t = max(0.0007, thickness * 0.5 * th_env)

        root_ao = lerp(0.70, 1.0, sm(0.0, 0.20, t)) * ao_scale
        ring, uvr, aor = [], [], []
        for x_s, y_s, ao_m in prof:
            p_v = c + B * (x_s * half_w) + N * (y_s * half_t)
            if use_clearance and idx > 0 and p_v.z < 0.062:
                p_v = base.push_out(p_v, margin=max(0.0020, clearance * 0.55), max_dist=0.06)
            ring.append(bm.verts.new(p_v))
            uvr.append((0.5 + 0.45 * x_s, t))
            aor.append(clamp(ao_m * root_ao, 0.44, 1.0))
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
        _sf(bm.faces.new((rings[0][k], rings[0][kn], v_root)), [uv_rings[0][k], uv_rings[0][kn], (0.5, 0.0)], [ao_rings[0][k], ao_rings[0][kn], 0.62 * ao_scale])

    t_end = (spine[-1] - spine[-2]).normalized()
    v_tip = bm.verts.new(spine[-1] + t_end * tip_ext)
    lr, lu, la = rings[-1], uv_rings[-1], ao_rings[-1]
    if soft_tip:
        pre_c = spine[-1] + t_end * (tip_ext * 0.55)
        pre_ring = [bm.verts.new(rv.co.lerp(pre_c, 0.58)) for rv in lr]
        for k in range(K):
            kn = (k + 1) % K
            _sf(bm.faces.new((lr[kn], lr[k], pre_ring[k], pre_ring[kn])), [lu[kn], lu[k], (0.5, 0.985), (0.5, 0.985)], [la[kn], la[k], 0.85 * ao_scale, 0.85 * ao_scale])
            _sf(bm.faces.new((pre_ring[kn], pre_ring[k], v_tip)), [(0.5, 0.985), (0.5, 0.985), (0.5, 1.0)], [0.85 * ao_scale, 0.85 * ao_scale, 0.87 * ao_scale])
    else:
        for k in range(K):
            kn = (k + 1) % K
            _sf(bm.faces.new((lr[kn], lr[k], v_tip)), [lu[kn], lu[k], (0.5, 1.0)], [la[kn], la[k], 0.88 * ao_scale])

    _orient_faces_outward(created, bm)
    return created


def generate_hd_hair_textures(tex_size: int = 2048) -> Tuple[bpy.types.Image, bpy.types.Image, bpy.types.Image]:
    alb = bpy.data.images.get("tex_hd_fiber_albedo")
    nrm = bpy.data.images.get("tex_hd_fiber_normal")
    rgh = bpy.data.images.get("tex_hd_fiber_roughness")
    if alb and nrm and rgh:
        return alb, nrm, rgh

    w = h = tex_size
    u = np.linspace(0.0, 1.0, w, endpoint=False, dtype=np.float32)
    v = np.linspace(0.0, 1.0, h, endpoint=False, dtype=np.float32)
    uu, vv = np.meshgrid(u, v)

    rng = np.random.default_rng(777)
    macro = np.zeros((h, w), dtype=np.float32)
    for freq, amp in ((8.0, 0.36), (17.0, 0.32), (31.0, 0.24)):
        ph = float(rng.uniform(0.0, 2.0 * math.pi))
        wob = 0.005 * np.sin(2.0 * math.pi * vv * 1.2 + ph * 0.4)
        macro += amp * np.cos(2.0 * math.pi * (uu + wob) * freq + ph)
    macro = (macro - macro.min()) / max(1e-5, float(macro.max() - macro.min()))

    micro = np.zeros((h, w), dtype=np.float32)
    for freq, amp in ((53.0, 0.28), (97.0, 0.26), (167.0, 0.22), (263.0, 0.16), (389.0, 0.10)):
        ph = float(rng.uniform(0.0, 2.0 * math.pi))
        wob = 0.0025 * np.sin(2.0 * math.pi * vv * 2.1 + ph * 0.5)
        micro += amp * np.cos(2.0 * math.pi * (uu + wob) * freq + ph)
    micro = (micro - micro.min()) / max(1e-5, float(micro.max() - micro.min()))

    strand = 0.44 * macro + 0.56 * micro
    edge_dist = np.abs(uu - 0.5) * 2.0
    edge_ao = 1.0 - 0.16 * (edge_dist ** 2.0)
    root_dark = 0.72 + 0.28 * np.clip(vv / 0.22, 0.0, 1.0)
    tip_dark = 1.0 - 0.10 * np.clip((vv - 0.78) / 0.22, 0.0, 1.0)

    sheen_pos = (vv - (0.40 + 0.018 * np.sin(2.0 * math.pi * uu * 4.0))) / 0.22
    soft_sheen = np.exp(-(sheen_pos * sheen_pos)) * (0.55 + 0.45 * strand) * (1.0 - 0.24 * edge_dist ** 2.0)

    base_val = (0.078 + 0.056 * strand) * root_dark * tip_dark * edge_ao
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, 0] = np.clip(base_val * 1.04 + 0.036 * soft_sheen, 0.030, 0.25)
    rgba[:, :, 1] = np.clip(base_val * 0.99 + 0.032 * soft_sheen, 0.028, 0.23)
    rgba[:, :, 2] = np.clip(base_val * 1.06 + 0.038 * soft_sheen, 0.034, 0.26)

    alb = bpy.data.images.new("tex_hd_fiber_albedo", width=w, height=h, alpha=False)
    alb.colorspace_settings.name = "sRGB"
    alb.pixels.foreach_set(np.ascontiguousarray(rgba).ravel())
    alb.pack()

    height = 0.54 * macro + 0.46 * micro
    du = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    dv = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    strength = 4.20
    nx = -du * strength
    ny = -dv * (strength * 0.06)
    nz = np.ones_like(nx)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    n_rgba = np.ones((h, w, 4), dtype=np.float32)
    n_rgba[:, :, 0] = 0.5 + 0.5 * (nx / nlen)
    n_rgba[:, :, 1] = 0.5 + 0.5 * (ny / nlen)
    n_rgba[:, :, 2] = 0.5 + 0.5 * (nz / nlen)

    nrm = bpy.data.images.new("tex_hd_fiber_normal", width=w, height=h, alpha=False)
    nrm.colorspace_settings.name = "Non-Color"
    nrm.pixels.foreach_set(np.ascontiguousarray(n_rgba).ravel())
    nrm.pack()

    rough = np.clip(0.54 - 0.12 * soft_sheen - 0.07 * strand, 0.38, 0.55)
    r_rgba = np.ones((h, w, 4), dtype=np.float32)
    r_rgba[:, :, 0] = rough
    r_rgba[:, :, 1] = rough
    r_rgba[:, :, 2] = rough

    rgh = bpy.data.images.new("tex_hd_fiber_roughness", width=w, height=h, alpha=False)
    rgh.colorspace_settings.name = "Non-Color"
    rgh.pixels.foreach_set(np.ascontiguousarray(r_rgba).ravel())
    rgh.pack()

    return alb, nrm, rgh


def create_hd_hair_material(name: str = "mat_hair_hd") -> bpy.types.Material:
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

    alb_img, nrm_img, rgh_img = generate_hd_hair_textures(2048)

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
    nm.inputs["Strength"].default_value = 0.54
    nm.location = (-120, -460)
    nt.links.new(t_nrm.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.30
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    return mat


def _spawn_split_sub_strands(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    g: LockGuide,
    prof_16: List[Tuple[float, float, float]],
    rng: np.random.Generator,
) -> int:
    """Spawn 2-3 offset secondary carved sub-strands riding along a primary lock's shoulders."""
    if g.split_children <= 0 or len(g.pts) < 2:
        return 0
    dense = _piecewise_fold_spine(g.pts, 12, g.fold_tension) if (g.fold_tension > 1e-4 and len(g.pts) >= 3) else catmull_rom(g.pts, 12)
    _, N_list, B_list = _build_spine_frames(dense, out_hint=g.out_hint)
    count = g.split_children
    if count == 2:
        lat_fracs = [-0.34, 0.34]
    else:
        lat_fracs = [-0.38, 0.02, 0.38]

    for ci, lf in enumerate(lat_fracs):
        child_pts: List[Vector] = []
        jitter_lat = float(rng.uniform(-0.08, 0.08))
        rad_lift = float(rng.uniform(0.30, 0.48))
        phase = float(rng.uniform(0.0, 2.0 * math.pi))
        for idx, p in enumerate(dense):
            t = idx / float(len(dense) - 1)
            lat_env = lerp(0.55, 1.05, math.sin(math.pi * clamp(t * 0.9)))
            offset_b = (lf + jitter_lat) * g.width * lat_env
            offset_n = g.thickness * rad_lift * (0.45 + 0.55 * math.sin(math.pi * clamp(t * 0.95)))
            if t > 0.72:
                offset_b += (1.0 if lf >= 0 else -1.0) * 0.0028 * ((t - 0.72) / 0.28)
            child_pts.append(p + B_list[idx] * offset_b + N_list[idx] * offset_n)
        sw = clamp(g.width * float(rng.uniform(0.24, 0.36)), 0.012, 0.028)
        st = clamp(g.thickness * float(rng.uniform(0.36, 0.48)), 0.0065, 0.0125)
        add_hd_lock(
            bm, uv_layer, base, child_pts,
            width=sw, thickness=st, prof=prof_16,
            samples=max(14, min(18, g.samples - 6)),
            root_w=0.82, root_th=0.40, root_embed=g.root_embed * 0.85,
            taper_start=max(0.50, g.taper_start - 0.08),
            tip_w=0.08, tip_th=0.22, taper_pow=1.08,
            mid_swell=0.18, tip_ext=0.0036,
            tip_curl=g.tip_curl, soft_tip=False,
            roll_deg=g.roll_deg * 0.6,
            clearance=g.clearance + 0.0005,
            use_clearance=g.use_clearance, out_hint=g.out_hint,
            ao_scale=g.ao_scale * (0.94 + 0.06 * (ci % 2)),
            wave_lat=float(rng.uniform(0.0008, 0.0018)),
            wave_rad=float(rng.uniform(0.0004, 0.0010)),
            wave_freq=1.6, wave_phase=phase,
        )
    return count


def _spawn_wispy_flyaways(
    bm: bmesh.types.BMesh,
    uv_layer,
    base: Base,
    guides: List[LockGuide],
    prof_16: List[Tuple[float, float, float]],
    rng: np.random.Generator,
    target_count: int = 22,
) -> int:
    candidates = [g for g in guides if g.kind in ("comma", "main", "cheek", "tail", "wave", "sideburn", "back")]
    spawned = 0
    for i in range(target_count):
        g = candidates[i % len(candidates)]
        dense = _piecewise_fold_spine(g.pts, 11, g.fold_tension) if (g.fold_tension > 1e-4 and len(g.pts) >= 3) else catmull_rom(g.pts, 11)
        _, N_list, B_list = _build_spine_frames(dense, out_hint=g.out_hint)
        side = -1.0 if (i % 2 == 0) else 1.0
        lat_off = side * g.width * float(rng.uniform(0.18, 0.48))
        n_off = g.thickness * float(rng.uniform(0.48, 0.72))
        pts: List[Vector] = []
        for idx, p in enumerate(dense):
            t = idx / float(len(dense) - 1)
            lift = n_off * (0.35 + 0.85 * math.sin(math.pi * clamp(t * 0.92)))
            drift = lat_off * lerp(0.5, 1.35, t) + side * 0.0045 * (t ** 2.0)
            pts.append(p + B_list[idx] * drift + N_list[idx] * lift)
        w = float(rng.uniform(0.008, 0.015))
        th = float(rng.uniform(0.0045, 0.0072))
        add_hd_lock(
            bm, uv_layer, base, pts,
            width=w, thickness=th, prof=prof_16, samples=16,
            root_w=0.65, root_th=0.38, root_embed=g.root_embed * 0.65,
            taper_start=0.45, tip_w=0.06, tip_th=0.18, taper_pow=1.18,
            mid_swell=0.14, tip_ext=0.0042, soft_tip=False,
            clearance=g.clearance + 0.0012,
            use_clearance=g.use_clearance, out_hint=g.out_hint,
            ao_scale=1.0,
            wave_lat=side * float(rng.uniform(0.0016, 0.0032)),
            wave_rad=float(rng.uniform(0.0008, 0.0018)),
            wave_freq=float(rng.uniform(1.5, 2.3)),
            wave_phase=float(rng.uniform(0.0, 2.0 * math.pi)),
        )
        spawned += 1
    return spawned


def _finalize_hd_mesh(obj_name: str, bm: bmesh.types.BMesh, base: Base) -> Tuple[bpy.types.Object, Dict]:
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

    # Never call me.materials.clear() after to_mesh()
    if len(me.materials) == 0:
        me.materials.append(create_hd_hair_material("mat_hair_hd"))
        if uses_accent:
            me.materials.append(create_accent_material("mat_accent"))
    else:
        me.materials[0] = create_hd_hair_material("mat_hair_hd")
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


def build_m4_hd(base: Base) -> Tuple[bpy.types.Object, Dict]:
    hairline, guides = _collect_m4_guides(base)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rng = np.random.default_rng(404)

    def thick(az: float, el: float) -> float:
        t_top = sm(10.0, 76.0, el)
        t_back = sm(68.0, 148.0, abs(az))
        t_side = sm(48.0, 88.0, abs(az)) * (1.0 - sm(112.0, 144.0, abs(az)))
        return 0.010 + 0.026 * (t_top ** 1.06) * 0.78 + 0.017 * t_back + 0.0025 * t_side

    m4_smooth_hl = [(0, 0.060), (12, 0.059), (26, 0.056), *hairline[2:]]
    build_sculpted_crown_shell(
        bm, uv, base, m4_smooth_hl, thick,
        part_az=-14.0, part_depth=0.0020,
        flute_count=32, flute_amp=0.0012,
        na=64, nv=16, inner_margin=0.0022, ear_follow=0.14,
        ao_crown=0.90, ao_edge=0.70, ao_inner=0.50,
    )

    split_total = 0
    for g in guides:
        prof = _hd_24vert_profile(crest=g.crest, flute=g.flute, cup=g.cup)
        add_hd_lock(
            bm, uv, base, g.pts,
            width=g.width * 0.88, thickness=g.thickness, prof=prof,
            samples=min(22, g.samples), root_w=g.root_w, root_th=g.root_th, root_embed=g.root_embed,
            taper_start=g.taper_start, tip_w=g.tip_w, tip_th=g.tip_th, taper_pow=g.taper_pow,
            mid_swell=g.mid_swell, tip_ext=g.tip_ext, tip_curl=g.tip_curl,
            soft_tip=g.soft_tip, roll_deg=g.roll_deg, fold_tension=g.fold_tension,
            clearance=g.clearance, use_clearance=g.use_clearance, out_hint=g.out_hint,
            ao_scale=g.ao_scale,
        )
        split_total += _spawn_split_sub_strands(bm, uv, base, g, _hd_16vert_profile(g.crest, g.flute, g.cup), rng)

    wisps = _spawn_wispy_flyaways(bm, uv, base, guides, _hd_16vert_profile(0.22, 0.12, 0.12), rng, target_count=20)
    obj, stats = _finalize_hd_mesh("hair_m04_hd_exp", bm, base)
    stats["split_strands"] = split_total
    stats["flyaway_wisps"] = wisps
    stats["profile"] = "24-vert 5-ridge + 16-vert splits"
    stats["tex_size"] = "2048px"
    return obj, stats


def build_f4_hd(base: Base) -> Tuple[bpy.types.Object, Dict]:
    hairline, guides, anchor, axis_dir = _collect_f4_guides(base)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rng = np.random.default_rng(504)

    def thick(az: float, el: float) -> float:
        t_top = sm(8.0, 74.0, el)
        t_back = sm(62.0, 145.0, abs(az))
        return 0.0095 + 0.028 * t_top * 0.78 + 0.0085 * t_back

    build_sculpted_crown_shell(
        bm, uv, base, hairline, thick,
        part_az=26.0, part_depth=0.0024,
        flute_count=32, flute_amp=0.0014,
        na=64, nv=16, inner_margin=0.0022, ear_follow=0.58,
    )

    def _f4_hem(az: float) -> float:
        d = abs(((az - 180.0 + 180.0) % 360.0) - 180.0)
        return -0.232 + 0.028 * sm(24.0, 74.0, d)

    add_under_curtain(
        bm, uv, base, az_lo=108.0, az_hi=252.0, z_top=0.010,
        hem_z_fn=_f4_hem,
        hang_out_fn=lambda az, dz: 0.010 + dz * 0.072,
        thickness=0.0110, na=32, nv=14, clearance=0.0060, ear_follow=0.75,
    )

    split_total = 0
    for g in guides:
        prof = _hd_24vert_profile(crest=g.crest, flute=g.flute, cup=g.cup)
        add_hd_lock(
            bm, uv, base, g.pts,
            width=g.width * 0.90, thickness=g.thickness, prof=prof,
            samples=min(22, g.samples), root_w=g.root_w, root_th=g.root_th, root_embed=g.root_embed,
            taper_start=g.taper_start, tip_w=g.tip_w, tip_th=g.tip_th, taper_pow=g.taper_pow,
            mid_swell=g.mid_swell, tip_ext=g.tip_ext, tip_curl=g.tip_curl,
            soft_tip=g.soft_tip, roll_deg=g.roll_deg, fold_tension=g.fold_tension,
            clearance=g.clearance, use_clearance=g.use_clearance, out_hint=g.out_hint,
            ao_scale=g.ao_scale,
        )
        split_total += _spawn_split_sub_strands(bm, uv, base, g, _hd_16vert_profile(g.crest, g.flute, g.cup), rng)

    wisps = _spawn_wispy_flyaways(bm, uv, base, guides, _hd_16vert_profile(0.22, 0.12, 0.12), rng, target_count=26)
    add_hair_tie(bm, uv, anchor + axis_dir * 0.012, axis_dir, radius=0.023, tube_r=0.0080, segs_maj=28, segs_min=12, mat_index=1)

    obj, stats = _finalize_hd_mesh("hair_f04_hd_exp", bm, base)
    stats["split_strands"] = split_total
    stats["flyaway_wisps"] = wisps
    stats["profile"] = "24-vert 5-ridge + 16-vert splits"
    stats["tex_size"] = "2048px"
    return obj, stats


# ---------------------------------------------------------------------------
# Method B: True Fur Hair Groom (Blender 5.3 CURVES + Principled Hair BSDF)
# ---------------------------------------------------------------------------

def create_matte_cap_material(name: str = "mat_fur_cap") -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.011, 0.010, 0.012, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.90
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.05
    return mat


def create_fur_hair_material(name: str = "mat_hair_fur_bsdf") -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)

    hair_bsdf = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    hair_bsdf.model = "CHIANG"
    hair_bsdf.parametrization = "MELANIN"
    hair_bsdf.location = (200, 0)

    hinfo = nt.nodes.new("ShaderNodeHairInfo")
    hinfo.location = (-360, 120)

    mrange = nt.nodes.new("ShaderNodeMapRange")
    mrange.clamp = True
    mrange.inputs["From Min"].default_value = 0.0
    mrange.inputs["From Max"].default_value = 0.30
    mrange.inputs["To Min"].default_value = 0.93
    mrange.inputs["To Max"].default_value = 0.80
    mrange.location = (-100, 120)

    nt.links.new(hinfo.outputs["Intercept"], mrange.inputs["Value"])
    nt.links.new(mrange.outputs["Result"], hair_bsdf.inputs["Melanin"])

    hair_bsdf.inputs["Melanin Redness"].default_value = 0.14
    hair_bsdf.inputs["Roughness"].default_value = 0.34
    hair_bsdf.inputs["Radial Roughness"].default_value = 0.44
    hair_bsdf.inputs["Coat"].default_value = 0.0
    hair_bsdf.inputs["IOR"].default_value = 1.55
    hair_bsdf.inputs["Offset"].default_value = math.radians(2.5)
    hair_bsdf.inputs["Random Color"].default_value = 0.07
    hair_bsdf.inputs["Random Roughness"].default_value = 0.14

    nt.links.new(hair_bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_recessed_scalp_cap(
    base: Base,
    hairline: List[Tuple[float, float]],
    name: str,
    ear_follow: float,
    with_female_back: bool = False,
    tie_anchor: Optional[Vector] = None,
    tie_axis: Optional[Vector] = None,
) -> List[bpy.types.Object]:
    objs: List[bpy.types.Object] = []
    # Recess forehead edge slightly higher so NO dark cap rim ever peeks under fur bangs
    recessed_hl = [(az, z + (0.0055 if az <= 52 else 0.0015)) for az, z in hairline]

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    build_sculpted_crown_shell(
        bm, uv, base, recessed_hl,
        thick_fn=lambda az, el: 0.0024,
        part_az=None, part_depth=0.0,
        flute_count=8, flute_amp=0.0,
        na=42, nv=12, inner_margin=0.0018, ear_follow=ear_follow,
        ao_crown=1.0, ao_edge=1.0, ao_inner=1.0,
    )
    if with_female_back:
        def _f4_hem(az: float) -> float:
            d = abs(((az - 180.0 + 180.0) % 360.0) - 180.0)
            return -0.220 + 0.028 * sm(24.0, 74.0, d)
        add_under_curtain(
            bm, uv, base, az_lo=110.0, az_hi=250.0, z_top=0.006,
            hem_z_fn=_f4_hem,
            hang_out_fn=lambda az, dz: 0.010 + dz * 0.068,
            thickness=0.0060, na=22, nv=10, clearance=0.0060, ear_follow=0.75,
        )

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(create_matte_cap_material("mat_fur_cap"))
    cap_obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(cap_obj)
    cap_obj.matrix_world.translation = base.O.copy()
    objs.append(cap_obj)

    if tie_anchor is not None and tie_axis is not None:
        bm_t = bmesh.new()
        uv_t = bm_t.loops.layers.uv.new("UVMap")
        add_hair_tie(bm_t, uv_t, tie_anchor + tie_axis * 0.012, tie_axis, radius=0.023, tube_r=0.0080, segs_maj=28, segs_min=12, mat_index=0)
        me_t = bpy.data.meshes.new(f"{name}_tie")
        bm_t.to_mesh(me_t)
        bm_t.free()
        for p in me_t.polygons:
            p.use_smooth = True
        me_t.materials.append(create_accent_material("mat_accent"))
        tie_obj = bpy.data.objects.new(f"{name}_tie", me_t)
        bpy.context.scene.collection.objects.link(tie_obj)
        tie_obj.matrix_world.translation = base.O.copy()
        objs.append(tie_obj)

    return objs


def _bil_radius_vec(M: np.ndarray, az: np.ndarray, el: np.ndarray) -> np.ndarray:
    az_w = ((az + 180.0) % 360.0) - 180.0
    x = np.clip((az_w + 180.0) / 3.0, 0.0, M.shape[1] - 1.001)
    y = np.clip((el + 78.0) / 3.0, 0.0, M.shape[0] - 1.001)
    j = np.clip(x.astype(np.int32), 0, M.shape[1] - 2)
    i = np.clip(y.astype(np.int32), 0, M.shape[0] - 2)
    u = x - j
    v = y - i
    return (
        (M[i, j] * (1.0 - u) + M[i, j + 1] * u) * (1.0 - v)
        + (M[i + 1, j] * (1.0 - u) + M[i + 1, j + 1] * u) * v
    )


def _apply_vectorized_clearance(
    pos_all: np.ndarray,
    base: Base,
    min_skull_margin: float = 0.0028,
    face_margin: float = 0.0046,
) -> np.ndarray:
    """Fast vectorized skull/ear push-out + selective BVH push-out in the face/eye zone."""
    # pos_all shape: (M, 3)
    x = pos_all[:, 0]
    y = pos_all[:, 1]
    z = pos_all[:, 2]
    r = np.sqrt(x * x + y * y + z * z)
    safe_r = np.maximum(r, 1e-6)
    az = np.degrees(np.arctan2(x, -y))
    el = np.degrees(np.arcsin(np.clip(z / safe_r, -1.0, 1.0)))
    az = np.nan_to_num(az, nan=0.0)
    el = np.nan_to_num(el, nan=0.0)

    r_skull = _bil_radius_vec(base.Rs, az, el) + _bil_radius_vec(base.Rear, az, el) * 0.65
    need_push = (z > -0.055) & (r < (r_skull + min_skull_margin))
    if np.any(need_push):
        scale = (r_skull[need_push] + min_skull_margin) / safe_r[need_push]
        pos_all[need_push, 0] *= scale
        pos_all[need_push, 1] *= scale
        pos_all[need_push, 2] *= scale

    # Selective BVH safety pass only on front face/eye zone to guarantee zero poke-through
    face_mask = (pos_all[:, 1] < -0.015) & (pos_all[:, 2] < 0.072) & (pos_all[:, 2] > -0.085)
    face_idxs = np.nonzero(face_mask)[0]
    bvh_fn = base.bvh.find_nearest
    for idx in face_idxs:
        p = Vector((float(pos_all[idx, 0]), float(pos_all[idx, 1]), float(pos_all[idx, 2])))
        loc, nor, _, _ = bvh_fn(p, 0.045)
        if loc is not None and nor is not None:
            sd = (p - loc).dot(nor)
            if sd < face_margin:
                np_ = loc + nor * face_margin
                pos_all[idx, 0] = np_.x
                pos_all[idx, 1] = np_.y
                pos_all[idx, 2] = np_.z
    return pos_all


def _resample_curves_len(pos: np.ndarray, len_frac: np.ndarray) -> np.ndarray:
    """Resample each curve in pos (C, P, 3) to span [0, len_frac[c]] smoothly."""
    C, P, _ = pos.shape
    t_dst = np.linspace(0.0, 1.0, P, dtype=np.float32)[None, :] * np.clip(len_frac, 0.45, 1.0)[:, None]
    u = t_dst * (P - 1)
    k = np.clip(u.astype(np.int32), 0, P - 2)
    f = (u - k)[:, :, None]
    ci = np.arange(C)[:, None]
    return pos[ci, k] * (1.0 - f) + pos[ci, k + 1] * f


def _generate_under_fur_layer(
    base: Base,
    hairline: List[Tuple[float, float]],
    count: int,
    pts_per_curve: int,
    rng: np.random.Generator,
    is_female: bool,
) -> Tuple[np.ndarray, np.ndarray]:
    """Short velvety under-fur / hairline feather coat softening edges & nape."""
    az = rng.uniform(-180.0, 180.0, size=count).astype(np.float32)
    # Bias density slightly toward hairline/sideburns/nape edges
    edge_bias = rng.random(size=count).astype(np.float32)
    hl_z = np.interp(np.abs(az), [p[0] for p in hairline], [p[1] for p in hairline]).astype(np.float32)
    r_est = np.maximum(0.095, _bil_radius_vec(base.Rs, az, np.zeros_like(az)))
    el_min = np.degrees(np.arcsin(np.clip(hl_z / r_est, -0.82, 0.85)))
    el_frac = np.where(edge_bias < 0.55, rng.uniform(0.0, 0.30, count), rng.uniform(0.25, 0.96, count)).astype(np.float32)
    el = el_min + (84.0 - el_min) * el_frac

    az_rad = np.radians(az)
    el_rad = np.radians(el)
    dirs = np.stack([
        np.sin(az_rad) * np.cos(el_rad),
        -np.cos(az_rad) * np.cos(el_rad),
        np.sin(el_rad),
    ], axis=1)
    r_surf = _bil_radius_vec(base.Rs, az, el) + _bil_radius_vec(base.Rear, az, el) * (0.58 if is_female else 0.16) + 0.0022
    roots = dirs * r_surf[:, None]

    # Comb backward/downward cleanly toward nape
    combed = np.array([0.0, 0.86, -0.45], dtype=np.float32)[None, :] - dirs * np.sum(
        dirs * np.array([0.0, 0.86, -0.45], dtype=np.float32)[None, :], axis=1, keepdims=True
    )
    cnorm = np.maximum(np.linalg.norm(combed, axis=1, keepdims=True), 1e-5)
    combed = combed / cnorm

    # Short plush fur lengths (16-34 mm on scalp edges, 28-46 mm upper crown)
    lengths = (0.016 + 0.022 * el_frac + rng.uniform(-0.004, 0.006, count)).astype(np.float32)
    t = np.linspace(0.0, 1.0, pts_per_curve, dtype=np.float32)[None, :]
    loft = (0.0018 + 0.0045 * np.sin(math.pi * t * 0.85))[:, :, None]

    pos = (
        roots[:, None, :]
        + combed[:, None, :] * (lengths[:, None] * t)[:, :, None]
        + dirs[:, None, :] * loft
    )
    # Soft organic fur jitter
    jitter = rng.normal(0.0, 0.0009, size=(count, pts_per_curve, 3)).astype(np.float32) * (t[:, :, None] ** 0.9)
    pos += jitter

    rad = (0.00125 * (1.0 - 0.84 * (t ** 1.15))).astype(np.float32)
    rad = np.broadcast_to(rad, (count, pts_per_curve)).copy()
    return pos, rad


def _generate_bundle_curves(
    base: Base,
    g: LockGuide,
    count: int,
    pts_per_curve: int,
    rng: np.random.Generator,
    is_flyaway: bool = False,
) -> Tuple[np.ndarray, np.ndarray]:
    if count <= 0:
        return np.zeros((0, pts_per_curve, 3), dtype=np.float32), np.zeros((0, pts_per_curve), dtype=np.float32)

    pts = [p.copy() for p in g.pts]
    spine = _piecewise_fold_spine(pts, pts_per_curve, g.fold_tension) if (g.fold_tension > 1e-4 and len(pts) >= 3) else catmull_rom(pts, pts_per_curve)
    if g.root_embed > 0.0 and pts_per_curve >= 3:
        r0 = spine[0].normalized() if spine[0].length > 1e-6 else Vector((0.0, 0.0, 1.0))
        spine[0] = spine[0] - r0 * (g.root_embed * 0.72)
    if g.tip_curl is not None:
        for idx in range(pts_per_curve):
            tf = idx / float(max(1, pts_per_curve - 1))
            if tf > 0.58:
                spine[idx] = spine[idx] + g.tip_curl * (((tf - 0.58) / 0.42) ** 2)
    if g.use_clearance:
        spine = _relax_spine_clearance(spine, base, clearance=g.clearance + g.thickness * 0.34, pin_start=1, iters=7)

    _, N_list, B_list = _build_spine_frames(spine, out_hint=g.out_hint)
    S = np.array([[p.x, p.y, p.z] for p in spine], dtype=np.float32)           # (P, 3)
    N = np.array([[v.x, v.y, v.z] for v in N_list], dtype=np.float32)          # (P, 3)
    B = np.array([[v.x, v.y, v.z] for v in B_list], dtype=np.float32)          # (P, 3)

    t = np.linspace(0.0, 1.0, pts_per_curve, dtype=np.float32)
    g_in = np.array([lerp(g.root_w, 1.0, sm(0.0, 0.20, float(tv))) for tv in t], dtype=np.float32)
    swell = np.array([1.0 + g.mid_swell * math.sin(math.pi * clamp(float(tv) / max(0.22, g.taper_start + 0.18))) for tv in t], dtype=np.float32)
    w_env = np.empty_like(t)
    for i, tv in enumerate(t):
        if tv <= g.taper_start:
            w_env[i] = g_in[i] * swell[i]
        else:
            u_tap = (float(tv) - g.taper_start) / max(1e-5, 1.0 - g.taper_start)
            leaf = math.pow(max(0.0, 1.0 - math.pow(u_tap, 1.32)), g.taper_pow)
            w_env[i] = lerp(g.tip_w, float(g_in[i] * swell[i]), leaf)
    th_env = np.array([lerp(g.root_th, 1.0, sm(0.0, 0.18, float(tv))) * lerp(1.0, g.tip_th, sm(g.taper_start * 0.80, 1.0, float(tv)) ** 1.08) for tv in t], dtype=np.float32)

    half_w = (g.width * 0.50 * w_env)[None, :]                                 # (1, P)
    half_t = (g.thickness * 0.50 * th_env * g.fur_spread_rad)[None, :]         # (1, P)

    # Structured elliptical cross-section biased outward above skull to avoid dipping inside
    u_off = rng.uniform(-1.0, 1.0, size=count).astype(np.float32)
    v_raw = rng.uniform(-0.18, 1.05, size=count).astype(np.float32)
    if g.kind == "tail":
        v_raw = rng.uniform(-0.85, 0.95, size=count).astype(np.float32)
    # Soft circular crown dome bulge
    v_off = v_raw - 0.14 * (u_off ** 2)

    if is_flyaway:
        u_off *= 1.12
        v_off = np.abs(v_off) * 0.75 + rng.uniform(0.55, 1.35, size=count).astype(np.float32)

    # Sub-clump attractors for crisp Pixar-styled fur strands rather than uniform fuzzball
    n_clumps = max(1, g.fur_clump_count)
    c_u = np.linspace(-0.72, 0.72, n_clumps, dtype=np.float32) if n_clumps > 1 else np.zeros(1, dtype=np.float32)
    c_v = rng.uniform(0.18, 0.82, size=n_clumps).astype(np.float32)
    cid = rng.integers(0, n_clumps, size=count)
    clump_pull = ((t ** 1.35) * (g.fur_clump_str * (0.25 if is_flyaway else 1.0)))[None, :]  # (1, P)

    u_eff = u_off[:, None] * (1.0 - clump_pull) + c_u[cid][:, None] * clump_pull
    v_eff = v_off[:, None] * (1.0 - clump_pull) + c_v[cid][:, None] * clump_pull

    # Organic fur/hair micro-wave & gentle frizz
    phase = rng.uniform(0.0, 2.0 * math.pi, size=(count, 1)).astype(np.float32)
    w_amp = g.fur_wave * (2.1 if is_flyaway else 1.0)
    w_env_sin = (np.maximum(0.0, np.sin(math.pi * t)) ** 0.75)[None, :]
    wave_b = w_amp * w_env_sin * np.sin(2.0 * math.pi * g.fur_wave_freq * t[None, :] + phase)
    wave_n = (w_amp * 0.55) * w_env_sin * np.cos(2.0 * math.pi * (g.fur_wave_freq * 1.15) * t[None, :] + phase * 1.3)

    frizz_scale = g.fur_frizz * (2.3 if is_flyaway else 1.0)
    frizz_b = rng.normal(0.0, frizz_scale, size=(count, pts_per_curve)).astype(np.float32) * (t[None, :] ** 1.05)
    frizz_n = rng.normal(0.0, frizz_scale * 0.85, size=(count, pts_per_curve)).astype(np.float32) * (t[None, :] ** 1.05)

    # Subtle lift bias so flyaway backlit fur creates soft silhouette halo
    loft_n = (rng.uniform(0.0022, 0.0052, size=(count, 1)).astype(np.float32) * (t[None, :] ** 0.7)) if is_flyaway else g.fur_loft_bias

    pos = (
        S[None, :, :]
        + B[None, :, :] * (u_eff * half_w + wave_b + frizz_b)[:, :, None]
        + N[None, :, :] * (v_eff * half_t + wave_n + frizz_n + loft_n)[:, :, None]
    )

    # Staggered organic strand lengths
    len_frac = rng.uniform(0.84, 1.00, size=count).astype(np.float32)
    pos = _resample_curves_len(pos, len_frac)

    # Plush fur-hair strand thickness taper:
    #   - 35% volume fill tier: 1.40 mm -> 0.20 mm
    #   - 65% primary combed tier: 0.95 mm -> 0.11 mm
    #   - flyaway halo tier: 0.56 mm -> 0.06 mm
    if is_flyaway:
        r0 = rng.uniform(0.00046, 0.00066, size=(count, 1)).astype(np.float32) * g.fur_thick_mul
        taper = (1.0 - 0.89 * (t[None, :] ** 1.05)).astype(np.float32)
    else:
        is_fill = rng.random(size=(count, 1)) < 0.35
        r_fill = rng.uniform(0.00125, 0.00155, size=(count, 1)).astype(np.float32)
        r_prim = rng.uniform(0.00080, 0.00110, size=(count, 1)).astype(np.float32)
        r0 = np.where(is_fill, r_fill, r_prim).astype(np.float32) * g.fur_thick_mul
        taper = np.where(
            is_fill,
            1.0 - 0.85 * (t[None, :] ** 1.25),
            1.0 - 0.88 * (t[None, :] ** 1.18),
        ).astype(np.float32)

    rad = np.maximum(0.00005, r0 * taper).astype(np.float32)
    return pos, rad


def _build_fur_groom(
    base: Base,
    hairline: List[Tuple[float, float]],
    guides: List[LockGuide],
    name: str,
    under_fur_count: int,
    flyaway_frac: float,
    pts_per_curve: int,
    is_female: bool,
    seed: int,
    tie_anchor: Optional[Vector] = None,
    tie_axis: Optional[Vector] = None,
) -> Tuple[bpy.types.Object, List[bpy.types.Object], Dict]:
    rng = np.random.default_rng(seed)

    cap_objs = _build_recessed_scalp_cap(
        base, hairline, name=f"{name}_cap",
        ear_follow=0.58 if is_female else 0.14,
        with_female_back=is_female,
        tie_anchor=tie_anchor, tie_axis=tie_axis,
    )

    all_pos: List[np.ndarray] = []
    all_rad: List[np.ndarray] = []

    uf_pos, uf_rad = _generate_under_fur_layer(base, hairline, under_fur_count, pts_per_curve, rng, is_female)
    all_pos.append(uf_pos)
    all_rad.append(uf_rad)

    bundle_total = 0
    flyaway_total = 0
    for g in guides:
        n_main = int(round(g.fur_count * (1.0 - flyaway_frac)))
        n_fly = int(round(g.fur_count * flyaway_frac))
        pm, rm = _generate_bundle_curves(base, g, n_main, pts_per_curve, rng, is_flyaway=False)
        pf, rf = _generate_bundle_curves(base, g, n_fly, pts_per_curve, rng, is_flyaway=True)
        if len(pm):
            all_pos.append(pm)
            all_rad.append(rm)
            bundle_total += len(pm)
        if len(pf):
            all_pos.append(pf)
            all_rad.append(rf)
            flyaway_total += len(pf)

    pos_arr = np.concatenate(all_pos, axis=0)   # (C, P, 3)
    rad_arr = np.concatenate(all_rad, axis=0)   # (C, P)
    C, P, _ = pos_arr.shape

    pos_flat = pos_arr.reshape(-1, 3)
    face_margin = 0.0068 if is_female else 0.0046
    pos_flat = _apply_vectorized_clearance(pos_flat, base, min_skull_margin=0.0028, face_margin=face_margin)
    pos_arr = pos_flat.reshape(C, P, 3)

    hc = bpy.data.hair_curves.new(name)
    hc.add_curves([P] * C)
    hc.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(pos_arr.ravel(), dtype=np.float32))
    r_attr = hc.attributes.new("radius", "FLOAT", "POINT")
    r_attr.data.foreach_set("value", np.ascontiguousarray(rad_arr.ravel(), dtype=np.float32))
    hc.materials.append(create_fur_hair_material("mat_hair_fur_bsdf"))

    curves_obj = bpy.data.objects.new(name, hc)
    bpy.context.scene.collection.objects.link(curves_obj)
    curves_obj.matrix_world.translation = base.O.copy()

    stats = {
        "curves": int(C),
        "points_per_curve": int(P),
        "total_points": int(C * P),
        "under_fur_curves": int(under_fur_count),
        "bundle_curves": int(bundle_total),
        "flyaway_curves": int(flyaway_total),
        "shader": "Principled Hair BSDF (CHIANG/MELANIN)",
        "hair_type": "STRIP",
    }
    return curves_obj, cap_objs, stats


def build_m4_fur(base: Base) -> Tuple[bpy.types.Object, List[bpy.types.Object], Dict]:
    hairline, guides = _collect_m4_guides(base)
    return _build_fur_groom(
        base, hairline, guides, name="hair_m04_fur_exp",
        under_fur_count=3600, flyaway_frac=0.14, pts_per_curve=15,
        is_female=False, seed=4401,
    )


def build_f4_fur(base: Base) -> Tuple[bpy.types.Object, List[bpy.types.Object], Dict]:
    hairline, guides, anchor, axis_dir = _collect_f4_guides(base)
    return _build_fur_groom(
        base, hairline, guides, name="hair_f04_fur_exp",
        under_fur_count=4200, flyaway_frac=0.14, pts_per_curve=16,
        is_female=True, seed=5501,
        tie_anchor=anchor, tie_axis=axis_dir,
    )


# ---------------------------------------------------------------------------
# Export & Round-Trip GLB Verification (Isolated Inside OUT_DIR)
# ---------------------------------------------------------------------------

def _export_hd_blend_and_glb(hair_obj: bpy.types.Object, base: Base, tag: str) -> Dict:
    blend_path = OUT_DIR / f"{tag}.blend"
    glb_path = OUT_DIR / f"{tag}.glb"

    me_copy = hair_obj.data.copy()
    me_copy.name = f"{tag}_exp"
    me_copy.transform(base.X)
    orig_name = hair_obj.name
    hair_obj.name = f"{orig_name}_tmp"
    tmp_obj = bpy.data.objects.new(orig_name, me_copy)
    bpy.context.scene.collection.objects.link(tmp_obj)
    tmp_obj.matrix_world = Matrix.Identity(4)

    if blend_path.exists():
        blend_path.unlink()
    bpy.data.libraries.write(str(blend_path), {tmp_obj}, fake_user=True)

    bpy.ops.object.select_all(action="DESELECT")
    tmp_obj.select_set(True)
    bpy.context.view_layer.objects.active = tmp_obj
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )

    bpy.data.objects.remove(tmp_obj, do_unlink=True)
    bpy.data.meshes.remove(me_copy, do_unlink=True)
    hair_obj.name = orig_name

    return {
        "blend_path": str(blend_path),
        "glb_path": str(glb_path),
        "glb_kb": round(glb_path.stat().st_size / 1024.0, 1),
    }


def _save_fur_blend(objs: List[bpy.types.Object], tag: str) -> str:
    blend_path = OUT_DIR / f"{tag}.blend"
    if blend_path.exists():
        blend_path.unlink()
    bpy.data.libraries.write(str(blend_path), set(objs), fake_user=True)
    return str(blend_path)


def _roundtrip_verify_glb(glb_path: str) -> Dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    total_tris = 0
    nonmanifold = 0
    open_edges = 0
    has_uv = False
    has_col = False
    mats = set()
    for o in meshes:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.edges.ensure_lookup_table()
        total_tris += sum(max(0, len(f.verts) - 2) for f in bm.faces)
        nonmanifold += sum(1 for e in bm.edges if not e.is_manifold)
        open_edges += sum(1 for e in bm.edges if len(e.link_faces) == 1)
        bm.free()
        if len(o.data.uv_layers) > 0:
            has_uv = True
        if len(o.data.color_attributes) > 0:
            has_col = True
        for m in o.data.materials:
            if m:
                mats.add(m.name)
    return {
        "rt_meshes": len(meshes),
        "rt_tris": total_tris,
        "rt_nonmanifold": nonmanifold,
        "rt_open_edges": open_edges,
        "rt_has_uv": has_uv,
        "rt_has_col": has_col,
        "rt_tex_count": len(bpy.data.images),
        "rt_materials": sorted(mats),
    }


# ---------------------------------------------------------------------------
# Consistent 5-View Studio Renderer (Includes Dedicated Macro Close-Up)
# ---------------------------------------------------------------------------

def render_exp_views(
    base: Base,
    tag: str,
    views: Tuple[str, ...],
    res: int,
    samples: int,
    tgt_z_off: float,
    dist_mul: float,
    is_fur: bool = False,
) -> Dict[str, str]:
    sc = setup_studio(res=res, samples=samples, use_denoising=False)
    if is_fur:
        sc.render.hair_type = "STRIP"
        sc.render.hair_subdiv = 1
        sc.cycles.max_bounces = 6
        sc.cycles.diffuse_bounces = 3
        sc.cycles.glossy_bounces = 3

    cam = _ensure_cam(sc, lens=68.0)
    O = base.O
    tgt = Vector((O.x, O.y, O.z + tgt_z_off))
    base_dist = 0.90 * dist_mul

    rim_boost = 1.25 if is_fur else 1.0
    _add_area(sc, "qa_key", (tgt.x + 1.15, tgt.y - 1.95, tgt.z + 1.05), tgt, 138.0 * rim_boost, (1.00, 0.96, 0.92), 1.35)
    _add_area(sc, "qa_fill", (tgt.x - 1.55, tgt.y - 1.45, tgt.z + 0.55), tgt, 76.0 * rim_boost, (0.86, 0.92, 1.00), 1.60)
    _add_area(sc, "qa_rim_l", (tgt.x - 1.35, tgt.y + 1.75, tgt.z + 0.85), tgt, 102.0 * rim_boost, (0.94, 0.97, 1.00), 1.25)
    _add_area(sc, "qa_rim_r", (tgt.x + 1.35, tgt.y + 1.75, tgt.z + 0.85), tgt, 98.0 * rim_boost, (1.00, 0.95, 0.90), 1.25)
    _add_area(sc, "qa_back_fill", (tgt.x, tgt.y + 2.25, tgt.z + 0.35), tgt, 66.0 * rim_boost, (0.92, 0.95, 1.00), 1.70)

    # Macro close-up focuses on bangs / part line / crown / temple edge
    macro_tgt = Vector((O.x + 0.014, O.y - 0.036, O.z + 0.044))
    view_defs = {
        "front": (Vector((0.0, -base_dist, 0.03)), tgt, 68.0),
        "q34": (Vector((base_dist * 0.62, -base_dist * 0.78, 0.05)), tgt, 68.0),
        "side": (Vector((base_dist * 1.04, 0.0, 0.02)), tgt, 68.0),
        "back": (Vector((0.0, base_dist * 1.04, 0.04)), tgt, 68.0),
        "closeup": (Vector((0.21, -0.49, 0.14)), macro_tgt, 105.0),
    }

    paths: Dict[str, str] = {}
    for vn in views:
        off, t, lens = view_defs[vn]
        cam.data.lens = lens
        cam.location = t + off
        cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
        p = str(OUT_DIR / f"{tag}_{vn}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths[vn] = p
    return paths


def _load_meta() -> Dict:
    if META_PATH.exists():
        try:
            return json.loads(META_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    only = "all"
    if "--only" in argv:
        only = argv[argv.index("--only") + 1].lower()
    fast = "--fast" in argv

    res = 480 if fast else 640
    samples_mesh = 16 if fast else 28
    samples_fur = 20 if fast else 36

    meta = _load_meta()
    genders = []
    if only in ("all", "male", "m4"):
        genders.append("male")
    if only in ("all", "female", "f4"):
        genders.append("female")

    t_start = time.time()
    print(f"[EXP_FUR_HD] Running {genders} | res={res} | samples_mesh={samples_mesh} | samples_fur={samples_fur}")

    for gender in genders:
        is_female = gender == "female"
        code = "F4" if is_female else "M4"
        prefix = "f4" if is_female else "m4"
        tgt_z = -0.052 if is_female else -0.014
        dist_mul = 1.12 if is_female else 1.07
        prod_slug = "hair_f04_half_up_layered" if is_female else "hair_m04_middle_part_comma"

        # 0. Baseline macro close-up only (reuses existing production front/q34/side/back)
        t0 = time.time()
        print(f"\n=== [{code}] Baseline close-up ({prod_slug}) ===")
        base = Base(gender)
        base_obj, base_stats = build_f4_half_up_layered(base) if is_female else build_m04_middle_part_comma(base)
        render_exp_views(base, f"{prefix}_base", ("closeup",), res=res, samples=samples_mesh, tgt_z_off=tgt_z, dist_mul=dist_mul, is_fur=False)
        print(f"  [BASE] tris={base_stats['tris']} verts={base_stats['verts']} ({time.time() - t0:.1f}s)")
        meta[f"{prefix}_base"] = {
            "gender": gender,
            "code": code,
            "method": "baseline",
            "prod_slug": prod_slug,
            **base_stats,
        }

        # 1. Method A: High-Density Multi-Strand Mesh (24-vert + split sub-strands + 2048px fiber PBR)
        t0 = time.time()
        print(f"\n=== [{code}] Method A — High-Density Multi-Strand Mesh ({prefix}_hd) ===")
        base = Base(gender)
        hd_obj, hd_stats = build_f4_hd(base) if is_female else build_m4_hd(base)
        print(
            f"  [HD] tris={hd_stats['tris']} verts={hd_stats['verts']} nm={hd_stats['nonmanifold']} "
            f"open={hd_stats['open_edges']} splits={hd_stats['split_strands']} wisps={hd_stats['flyaway_wisps']} "
            f"min_sd={hd_stats['min_clearance_mm']}mm clips={hd_stats['clipped_verts']} mats={hd_stats['materials']}"
        )
        render_exp_views(base, f"{prefix}_hd", ("front", "q34", "side", "back", "closeup"), res=res, samples=samples_mesh, tgt_z_off=tgt_z, dist_mul=dist_mul, is_fur=False)
        exp_hd = _export_hd_blend_and_glb(hd_obj, base, f"{prefix}_hd")
        rt_hd = _roundtrip_verify_glb(exp_hd["glb_path"])
        print(
            f"  [HD GLB RT] {exp_hd['glb_kb']} KB | tris={rt_hd['rt_tris']} nm={rt_hd['rt_nonmanifold']} "
            f"open={rt_hd['rt_open_edges']} uv={rt_hd['rt_has_uv']} col={rt_hd['rt_has_col']} "
            f"tex={rt_hd['rt_tex_count']} mats={rt_hd['rt_materials']} ({time.time() - t0:.1f}s)"
        )
        meta[f"{prefix}_hd"] = {
            "gender": gender,
            "code": code,
            "method": "hd_mesh",
            **hd_stats,
            "glb_kb": exp_hd["glb_kb"],
            **rt_hd,
        }
        META_PATH.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

        # 2. Method B: True Fur Hair Groom (Blender 5.3 CURVES + Principled Hair BSDF)
        t0 = time.time()
        print(f"\n=== [{code}] Method B — True Fur Hair Groom ({prefix}_fur) ===")
        base = Base(gender)
        fur_obj, cap_objs, fur_stats = build_f4_fur(base) if is_female else build_m4_fur(base)
        print(
            f"  [FUR] curves={fur_stats['curves']} pts={fur_stats['total_points']} "
            f"(under={fur_stats['under_fur_curves']} bundle={fur_stats['bundle_curves']} fly={fur_stats['flyaway_curves']})"
        )
        render_exp_views(base, f"{prefix}_fur", ("front", "q34", "side", "back", "closeup"), res=res, samples=samples_fur, tgt_z_off=tgt_z, dist_mul=dist_mul, is_fur=True)
        fur_blend = _save_fur_blend([fur_obj, *cap_objs], f"{prefix}_fur")
        print(f"  [FUR] saved {fur_blend} ({time.time() - t0:.1f}s)")
        meta[f"{prefix}_fur"] = {
            "gender": gender,
            "code": code,
            "method": "fur_curves",
            **fur_stats,
            "blend_kb": round(Path(fur_blend).stat().st_size / 1024.0, 1),
        }
        META_PATH.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    META_PATH.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[DONE] Wrote {META_PATH} in {time.time() - t_start:.1f}s")


if __name__ == "__main__":
    main()
