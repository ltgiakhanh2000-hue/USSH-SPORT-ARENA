"""
Configuration, Master Harmonized Palette, and CONTRACT.md naming registry
for the USSH Virtual Sports Arena character pipeline (v9 — Complete On-Model Redesign).

Fixes over v8:
  - Single integrated stylized eyebrow pair painted directly at measured brow-ridge UVs
    (removes floating Quaternius Eyebrows_*.gltf + wide dark FS 28 eyelid stack).
  - Thin, flat-lying folded polo collar matching HinhanhgameUSSH/dongphuc-ao.jpg & -ao2.jpg,
    with tapered front points meeting a flush white placket + 2 small 3D buttons.
  - Razor-straight sleeve cuffs, flat 360° untucked polo hem, and clean ankle hem via
    bmesh.ops.bisect_plane (zero zigzag polygon borders or dark ankle spikes).
  - Relaxed straight-cut athletic track pants matching dongphuc-quan.jpg (softened crotch
    crease, smoothed knee/calf dents, straight taper down to ankle hem).
  - Un-decimated front-half native sculpted 3D eyes (silky round pupils/irises).
  - Contrast-boosted real VNU-HCM logo from HinhanhgameUSSH/logo_vnu.png.

Blender coordinates: 1 BU = 1 m, +Z up, -Y front (glTF +Z front), min Z = 0.000.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple


def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear_rgba(hex_color: str, alpha: float = 1.0) -> Tuple[float, float, float, float]:
    h = hex_color.lstrip("#")
    return (
        _srgb_to_linear(int(h[0:2], 16) / 255.0),
        _srgb_to_linear(int(h[2:4], 16) / 255.0),
        _srgb_to_linear(int(h[4:6], 16) / 255.0),
        alpha,
    )


PALETTE = {
    "USSH_BLUE": "#2B74C7",
    "SKY_TEAL": "#1EA5E4",
    "NAVY_DARK": "#1A2B4C",
    "NAVY_PANTS": "#1E2B46",
    "POLO_WHITE": "#F5F7FA",
    "WARM_CREAM": "#EFECE6",
    "SHADOW_TINT": "#7A8FB8",
    "SKIN_MALE": "#EDC09C",
    "SKIN_FEMALE": "#F5CCB0",
    "HAIR_DARK": "#1B1513",
    "EYE_IRIS": "#5B361D",
    "SHOE_WHITE": "#F3F5F8",
}


@dataclass(frozen=True)
class CharacterSpec:
    slug: str
    gender: str  # "male" | "female"
    prefix: str  # "char_m" | "char_f"
    target_height: float
    hair_file: str
    hair_tex_id: str  # "1" or "2"
    hair_decimate_ratio: float
    sleeve_end_t: float  # fraction from shoulder center toward elbow center
    cuff_width_m: float  # width of ribbed USSH blue cuff band along arm
    body_decimate_ratio: float
    skin_hex: str
    shoe_len: float
    shoe_w: float
    shoe_h: float


MALE_SPEC = CharacterSpec(
    slug="char_student_male",
    gender="male",
    prefix="char_m",
    target_height=1.70,
    hair_file="Hair_SimpleParted.gltf",
    hair_tex_id="1",
    hair_decimate_ratio=1.0,
    sleeve_end_t=0.46,
    cuff_width_m=0.022,
    body_decimate_ratio=0.44,
    skin_hex=PALETTE["SKIN_MALE"],
    shoe_len=0.258,
    shoe_w=0.112,
    shoe_h=0.104,
)

FEMALE_SPEC = CharacterSpec(
    slug="char_student_female",
    gender="female",
    prefix="char_f",
    target_height=1.64,
    hair_file="Hair_Long.gltf",
    hair_tex_id="2",
    hair_decimate_ratio=0.78,
    sleeve_end_t=0.44,
    cuff_width_m=0.020,
    body_decimate_ratio=0.38,
    skin_hex=PALETTE["SKIN_FEMALE"],
    shoe_len=0.242,
    shoe_w=0.104,
    shoe_h=0.098,
)

PART_CATALOG: Dict[str, List[Dict[str, str]]] = {
    "male": [
        {"code": "M1", "name": "char_m_hair", "label": "Tóc rẽ ngôi (modular Hair_SimpleParted)", "mat": "mat_hair"},
        {"code": "M2", "name": "eyebrows (mat_skin)", "label": "Lông mày vẽ liền mạch trên da (không xếp lớp)", "mat": "mat_skin"},
        {"code": "M3", "name": "char_m_body", "label": "Dáng stylized v1.4.1 + mặt trẻ trung", "mat": "mat_skin"},
        {"code": "M4", "name": "char_m_eyes", "label": "Mắt 3D gốc (không decimate, tròn mượt)", "mat": "mat_eye"},
        {"code": "M5", "name": "char_m_collar", "label": "Cổ bẻ mỏng 2.8mm ôm sát + trụ & 2 khuy", "mat": "mat_accent"},
        {"code": "M6", "name": "shirt_on_model", "label": "Áo polo cắt phẳng trên thân (logo thật)", "mat": "mat_uniform_top"},
        {"code": "M7", "name": "sleeve_cuffs", "label": "Viền tay ngắn cắt phẳng (trắng–navy–xanh)", "mat": "mat_accent"},
        {"code": "M8", "name": "pants_on_model", "label": "Quần thể thao dáng suông xanh than", "mat": "mat_uniform_bottom"},
        {"code": "M9", "name": "char_m_shoes", "label": "Giày thể thao dây 3D (Z = 0)", "mat": "mat_shoes"},
        {"code": "M10", "name": "back_print_vnuhcm", "label": "Chữ in lưng ĐHQG TP.HCM", "mat": "mat_uniform_top"},
    ],
    "female": [
        {"code": "F1", "name": "char_f_hair", "label": "Tóc dài ngang vai (modular Hair_Long)", "mat": "mat_hair"},
        {"code": "F2", "name": "eyebrows (mat_skin)", "label": "Lông mày vẽ liền mạch trên da (không xếp lớp)", "mat": "mat_skin"},
        {"code": "F3", "name": "char_f_body", "label": "Dáng stylized v1.4.1 + mặt tươi trẻ", "mat": "mat_skin"},
        {"code": "F4", "name": "char_f_eyes", "label": "Mắt 3D gốc (không decimate, tròn mượt)", "mat": "mat_eye"},
        {"code": "F5", "name": "char_f_collar", "label": "Cổ bẻ mỏng 2.8mm ôm sát + trụ & 2 khuy", "mat": "mat_accent"},
        {"code": "F6", "name": "shirt_on_model", "label": "Áo polo cắt phẳng trên thân (logo thật)", "mat": "mat_uniform_top"},
        {"code": "F7", "name": "sleeve_cuffs", "label": "Viền tay ngắn cắt phẳng (trắng–navy–xanh)", "mat": "mat_accent"},
        {"code": "F8", "name": "pants_on_model", "label": "Quần thể thao dáng suông (giống nam)", "mat": "mat_uniform_bottom"},
        {"code": "F9", "name": "char_f_shoes", "label": "Giày thể thao dây 3D (Z = 0)", "mat": "mat_shoes"},
        {"code": "F10", "name": "back_print_vnuhcm", "label": "Chữ in lưng ĐHQG TP.HCM", "mat": "mat_uniform_top"},
    ],
}

MATERIAL_SLOTS_INFO = [
    {"slot": "mat_skin", "rough": "0.58", "desc": "Da ấm + lông mày/má/môi liền mạch + mí mảnh"},
    {"slot": "mat_eye", "rough": "0.08", "desc": "Nhãn cầu 3D gốc tròn mượt + catchlight đôi"},
    {"slot": "mat_hair", "rough": "0.54", "desc": "Tóc modular Quaternius (normal dịu Pixar)"},
    {"slot": "mat_uniform_top", "rough": "0.78", "desc": "Áo polo cắt phẳng trên model (logo_vnu thật)"},
    {"slot": "mat_uniform_bottom", "rough": "0.78", "desc": "Quần dài suông xanh than (sọc xanh–trắng)"},
    {"slot": "mat_shoes", "rough": "0.48", "desc": "Giày thể thao sóng xanh, đế Z = 0"},
    {"slot": "mat_accent", "rough": "0.62", "desc": "Cổ bẻ mỏng, viền tay, khuy nhỏ, dây giày"},
]

