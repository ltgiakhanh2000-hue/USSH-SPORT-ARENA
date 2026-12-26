"""
Soft Stylized PBR materials for USSH Student Characters (v9 — Complete Redesign).
Strictly implements the 7 mandatory CONTRACT.md material slots:
  mat_skin, mat_eye, mat_hair, mat_uniform_top, mat_uniform_bottom, mat_shoes, mat_accent

Loads Quaternius hair textures ONLY from the surviving Hairstyles/Textures/ folder!
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

import bpy

from config import CharacterSpec, hex_to_linear_rgba

TEXTURES_DIR = Path(__file__).resolve().parent.parent / "textures"
QUATERNIUS_HAIR_ROOT = Path(
    r"D:\USSH-Game\Universal Base Characters[Standard]\Universal Base Characters[Standard]\Hairstyles"
)
HAIR_TEX_DIR = QUATERNIUS_HAIR_ROOT / "Textures"
HAIR_NORMAL_GL_DIR = HAIR_TEX_DIR / "Normals Unity - Godot"


def _load_packed(path: Path, colorspace: str = "sRGB", max_dim: int = 1024) -> bpy.types.Image:
    if not path.exists():
        raise FileNotFoundError(f"Missing texture file: {path}")
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    w, h = img.size[0], img.size[1]
    if max(w, h) > max_dim and w > 0 and h > 0:
        scale = max_dim / max(w, h)
        img.scale(max(1, int(w * scale)), max(1, int(h * scale)))
    try:
        img.pack()
    except Exception:
        pass
    return img


def _set_bsdf(bsdf: bpy.types.Node, key: str, value) -> None:
    if key in bsdf.inputs:
        bsdf.inputs[key].default_value = value


def _add_normal_map(nt, bsdf, path: Path, strength: float = 0.28, max_dim: int = 512) -> None:
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-520, -260)
    tex.image = _load_packed(path, "Non-Color", max_dim=max_dim)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.location = (-220, -260)
    nm.inputs["Strength"].default_value = strength
    nt.links.new(tex.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])


def _new_pbr(name: str):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (460, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (120, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def create_character_materials(spec: CharacterSpec) -> Dict[str, bpy.types.Material]:
    """Create the exact 7 mandatory CONTRACT.md Soft Stylized PBR materials."""
    is_f = spec.gender == "female"

    # 1. mat_skin (continuous face map with integrated brows, blush, lips & thin lash rim)
    m_skin, nt, bsdf = _new_pbr("mat_skin")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-380, 120)
    tex.image = _load_packed(TEXTURES_DIR / ("tex_skin_female.png" if is_f else "tex_skin_male.png"), "sRGB", 1024)
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, "Roughness", 0.58)
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Specular IOR Level", 0.30)
    _set_bsdf(bsdf, "Subsurface Weight", 0.12)
    _set_bsdf(bsdf, "Subsurface Scale", 0.010)

    # 2. mat_eye (un-decimated native sculpted 3D Eye with warm chestnut iris + catchlights)
    m_eye, nt, bsdf = _new_pbr("mat_eye")
    tex_e = nt.nodes.new("ShaderNodeTexImage")
    tex_e.location = (-380, 120)
    tex_e.image = _load_packed(TEXTURES_DIR / "tex_eye_iris.png", "sRGB", 512)
    tex_e.extension = "EXTEND"
    nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, "Roughness", 0.10)
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Coat Weight", 0.35)
    _set_bsdf(bsdf, "Coat Roughness", 0.05)

    # 3. mat_hair (softer Pixar-style hair: reduced normal bump & gentler specular!)
    m_hair, nt, bsdf = _new_pbr("mat_hair")
    if hasattr(m_hair, "use_backface_culling"):
        m_hair.use_backface_culling = False
    tid = spec.hair_tex_id
    tex_h = nt.nodes.new("ShaderNodeTexImage")
    tex_h.location = (-560, 140)
    tex_h.image = _load_packed(HAIR_TEX_DIR / f"T_Hair_{tid}_BaseColor.png", "sRGB", 512)
    mix_h = nt.nodes.new("ShaderNodeMix")
    mix_h.data_type = "RGBA"
    mix_h.blend_type = "MULTIPLY"
    mix_h.location = (-240, 140)
    mix_h.inputs["Factor"].default_value = 0.96
    mix_h.inputs[6].default_value = (1.0, 1.0, 1.0, 1.0)
    mix_h.inputs[7].default_value = hex_to_linear_rgba("#1B1513")
    nt.links.new(tex_h.outputs["Color"], mix_h.inputs[6])
    nt.links.new(mix_h.outputs[2], bsdf.inputs["Base Color"])
    _add_normal_map(nt, bsdf, HAIR_NORMAL_GL_DIR / f"T_Hair_{tid}_Normal.png", strength=0.28, max_dim=512)
    _set_bsdf(bsdf, "Roughness", 0.54)
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Specular IOR Level", 0.28)

    # 4. mat_uniform_top (On-model VNU-HCM polo with contrast-boosted real logo_vnu.png!)
    m_top, nt, bsdf = _new_pbr("mat_uniform_top")
    if hasattr(m_top, "use_backface_culling"):
        m_top.use_backface_culling = False
    tex_t = nt.nodes.new("ShaderNodeTexImage")
    tex_t.location = (-360, 0)
    tex_t.image = _load_packed(TEXTURES_DIR / "tex_polo_blue_collar.png", "sRGB", 1024)
    tex_t.extension = "EXTEND"
    nt.links.new(tex_t.outputs["Color"], bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, "Roughness", 0.78)
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Specular IOR Level", 0.16)

    # 5. mat_uniform_bottom (Relaxed straight-cut USSH navy track pants)
    m_bot, nt, bsdf = _new_pbr("mat_uniform_bottom")
    if hasattr(m_bot, "use_backface_culling"):
        m_bot.use_backface_culling = False
    tex_b = nt.nodes.new("ShaderNodeTexImage")
    tex_b.location = (-360, 0)
    tex_b.image = _load_packed(TEXTURES_DIR / "tex_pants_navy.png", "sRGB", 1024)
    tex_b.extension = "REPEAT"
    nt.links.new(tex_b.outputs["Color"], bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, "Roughness", 0.78)
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Specular IOR Level", 0.18)

    # 6. mat_shoes (Athletic sneaker atlas)
    m_sh, nt, bsdf = _new_pbr("mat_shoes")
    tex_s = nt.nodes.new("ShaderNodeTexImage")
    tex_s.location = (-360, 0)
    tex_s.image = _load_packed(TEXTURES_DIR / "tex_shoes_atlas.png", "sRGB", 512)
    tex_s.extension = "EXTEND"
    nt.links.new(tex_s.outputs["Color"], bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, "Roughness", 0.48)
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Specular IOR Level", 0.34)

    # 7. mat_accent (Sleek flat-lying polo collar, buttons, sleeve cuff trim, shoelaces)
    m_acc, nt, bsdf = _new_pbr("mat_accent")
    if hasattr(m_acc, "use_backface_culling"):
        m_acc.use_backface_culling = False
    tex_a = nt.nodes.new("ShaderNodeTexImage")
    tex_a.location = (-360, 0)
    tex_a.image = _load_packed(TEXTURES_DIR / "tex_accent_atlas.png", "sRGB", 512)
    tex_a.extension = "EXTEND"
    nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, "Roughness", 0.62)
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Specular IOR Level", 0.24)

    return {
        "mat_skin": m_skin,
        "mat_eye": m_eye,
        "mat_hair": m_hair,
        "mat_uniform_top": m_top,
        "mat_uniform_bottom": m_bot,
        "mat_shoes": m_sh,
        "mat_accent": m_acc,
    }

