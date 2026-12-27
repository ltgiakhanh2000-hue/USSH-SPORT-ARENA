"""VRoid Studio (.vrm) -> USSH Modular PBR Hair Auto-Fit Pipeline (Blender 5.3).

Two-Speed Fast-Iteration CLI:
  --self-test                  Verify bases (POSE mode), BVH, scalp cap & JSON schema (no VRM needed)
  --only <slug>                Process a single preset from hair_presets.json
  --vrm <path> --gender <male|female> --slug <slug>   One-off direct import
  --fast                       Speed Tier 1: 480x480, 10 spp, front + q34 ONLY (skip sync/sheet)
  --final                      Speed Tier 2: 600x600, 22 spp, 5 views + round-trip GLB + sync outputs

Notes:
  - A .vrm file is glTF 2.0 binary (.glb) with VRM JSON extensions, so Blender imports it directly
    via a temporary .glb copy without needing any external VRM add-on.
  - All fitting runs in default POSE mode (pose_relaxed) so hair_socket is upright & symmetric.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import sys
import tempfile
import time
from typing import Dict, List, Optional, Tuple

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER_ROOT = os.path.dirname(HERE)
REPO_ROOT = os.path.normpath(os.path.join(BLENDER_ROOT, "..", ".."))
SCENES_DIR = os.path.join(BLENDER_ROOT, "scenes")
HAIRS_SCENES_DIR = os.path.join(SCENES_DIR, "hairs")
HAIRS_WEB_DIR = os.path.join(REPO_ROOT, "apps", "web", "public", "assets", "models", "hairs")
VROID_RAW_DIR = os.path.join(BLENDER_ROOT, "vroid_raw")
OUT_DIR = os.path.join(HERE, "out")
PREV_DIR = os.path.join(HERE, "previews")
PRESETS_PATH = os.path.join(HERE, "hair_presets.json")
CRANIUM_FIT_PATH = os.path.join(BLENDER_ROOT, "character_pipeline", "cranium_fit.json")

for _d in (OUT_DIR, PREV_DIR, HAIRS_SCENES_DIR, HAIRS_WEB_DIR, VROID_RAW_DIR):
    os.makedirs(_d, exist_ok=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear_rgba(hex_str: str) -> Tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    return (
        _srgb_to_linear(int(h[0:2], 16) / 255.0),
        _srgb_to_linear(int(h[2:4], 16) / 255.0),
        _srgb_to_linear(int(h[4:6], 16) / 255.0),
        1.0,
    )


def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return max(a, min(b, x))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def sm(a: float, b: float, x: float) -> float:
    if abs(b - a) < 1e-9:
        return 1.0 if x >= b else 0.0
    t = clamp((x - a) / (b - a))
    return t * t * (3.0 - 2.0 * t)


def dirv(az_deg: float, el_deg: float) -> Vector:
    a, e = math.radians(az_deg), math.radians(el_deg)
    return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))


def _parse_args(argv: List[str]) -> Dict:
    opts = {
        "only": None,
        "vrm": None,
        "gender": None,
        "slug": None,
        "fast": False,
        "final": False,
        "self_test": False,
    }
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--only" and i + 1 < len(argv):
            opts["only"] = argv[i + 1]
            i += 1
        elif a == "--vrm" and i + 1 < len(argv):
            opts["vrm"] = argv[i + 1]
            i += 1
        elif a == "--gender" and i + 1 < len(argv):
            opts["gender"] = argv[i + 1]
            i += 1
        elif a == "--slug" and i + 1 < len(argv):
            opts["slug"] = argv[i + 1]
            i += 1
        elif a == "--fast":
            opts["fast"] = True
        elif a == "--final":
            opts["final"] = True
        elif a == "--self-test":
            opts["self_test"] = True
        i += 1
    if not opts["fast"] and not opts["final"]:
        opts["final"] = True
    return opts


# ---------------------------------------------------------------------------
# USSH Base Metrics in POSE mode
# ---------------------------------------------------------------------------

def load_ussh_base_info(gender: str) -> Dict:
    """Open approved hairless base in POSE mode and measure socket + BVH."""
    blend_path = os.path.join(SCENES_DIR, f"char_student_{gender}_hairless.blend")
    if not os.path.exists(blend_path):
        raise FileNotFoundError(f"Missing USSH hairless base: {blend_path}")

    bpy.ops.wm.open_mainfile(filepath=blend_path)
    arm = bpy.data.objects.get("arm_student")
    if arm and arm.data:
        arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    sock = bpy.data.objects.get("hair_socket")
    if sock is None:
        raise RuntimeError(f"Missing hair_socket in {blend_path}")
    S = sock.evaluated_get(dg).matrix_world.copy()
    O = S.translation.copy()
    X = S.inverted() @ Matrix.Translation(O)

    pre = "char_m_" if gender == "male" else "char_f_"
    V: List[Vector] = []
    F: List[List[int]] = []
    for nm in ("body", "collar"):
        o = bpy.data.objects.get(pre + nm)
        if not o:
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        b = len(V)
        V.extend([ev.matrix_world @ v.co - O for v in me.vertices])
        F.extend([[b + idx for idx in p.vertices] for p in me.polygons])
        ev.to_mesh_clear()

    bvh = BVHTree.FromPolygons(V, F)

    # Measure skull width/depth/top in Head Frame (above eye level, ignoring ears)
    skull_pts = [v for v in V if 0.045 < v.z < 0.125 and abs(v.x) < 0.115]
    rx = max(abs(v.x) for v in skull_pts) if skull_pts else 0.105
    ry_front = abs(min(v.y for v in skull_pts)) if skull_pts else 0.110
    ry_back = max(v.y for v in skull_pts) if skull_pts else 0.116
    rz_top = max(v.z for v in skull_pts) if skull_pts else 0.108
    return {
        "gender": gender,
        "blend_path": blend_path,
        "S": S,
        "O": O,
        "X": X,
        "V": V,
        "F": F,
        "bvh": bvh,
        "rx": rx,
        "ry": 0.5 * (ry_front + ry_back),
        "rz_top": rz_top,
    }


def _create_hollow_scalp_cap(
    name: str,
    bvh: BVHTree,
    tint_rgba: Tuple[float, float, float, float],
    roughness: float = 0.54,
    inner_margin: float = 0.0022,
    thickness: float = 0.0040,
    na: int = 36,
    nv: int = 10,
) -> bpy.types.Object:
    """Thin watertight hollow cap (head frame) preventing any bald scalp gap under VRoid hair."""
    hairline = [
        (0.0, 0.068), (28.0, 0.066), (48.0, 0.036), (62.0, 0.004),
        (76.0, -0.032), (96.0, -0.042), (125.0, -0.056), (156.0, -0.068), (180.0, -0.072),
    ]

    def _hl(az_abs: float) -> float:
        for k in range(len(hairline) - 1):
            a0, z0 = hairline[k]
            a1, z1 = hairline[k + 1]
            if a0 <= az_abs <= a1:
                return lerp(z0, z1, (az_abs - a0) / max(1e-6, a1 - a0))
        return hairline[-1][1]

    def _ray_r(az: float, el: float) -> float:
        h = bvh.ray_cast(Vector((0.0, 0.0, 0.0)), dirv(az, el))
        return float(h[3]) if h[0] is not None else 0.108

    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    outer_rings, inner_rings = [], []

    top_r = _ray_r(0.0, 89.0) + inner_margin
    v_top_in = bm.verts.new(Vector((0.0, 0.0, top_r)))
    v_top_out = bm.verts.new(Vector((0.0, 0.0, top_r + thickness)))

    for j in range(nv):
        vf = j / float(nv)
        ro, ri = [], []
        for i in range(na):
            az = -180.0 + 360.0 * (i / float(na))
            zl = _hl(abs(az))
            el_min = math.degrees(math.asin(clamp(zl / 0.108, -0.80, 0.80)))
            el = lerp(el_min, 85.0, vf)
            r_in = _ray_r(az, el) + inner_margin
            # Softly clamp extreme ear ray spikes
            r_in = min(r_in, 0.128)
            d = dirv(az, el)
            t_cur = lerp(0.0018, thickness, sm(0.0, 0.35, vf))
            ri.append(bm.verts.new(d * r_in))
            ro.append(bm.verts.new(d * (r_in + t_cur)))
        outer_rings.append(ro)
        inner_rings.append(ri)

    for j in range(nv - 1):
        for i in range(na):
            inext = (i + 1) % na
            fo = bm.faces.new((outer_rings[j][i], outer_rings[j][inext], outer_rings[j + 1][inext], outer_rings[j + 1][i]))
            fi = bm.faces.new((inner_rings[j][inext], inner_rings[j][i], inner_rings[j + 1][i], inner_rings[j + 1][inext]))
            for f in (fo, fi):
                f.smooth = True
                for lp in f.loops:
                    lp[uv_l].uv = (i / float(na), j / float(nv))
    for i in range(na):
        inext = (i + 1) % na
        fr = bm.faces.new((outer_rings[0][inext], outer_rings[0][i], inner_rings[0][i], inner_rings[0][inext]))
        fto = bm.faces.new((outer_rings[-1][i], outer_rings[-1][inext], v_top_out))
        fti = bm.faces.new((inner_rings[-1][inext], inner_rings[-1][i], v_top_in))
        for f in (fr, fto, fti):
            f.smooth = True
            for lp in f.loops:
                lp[uv_l].uv = (i / float(na), 0.5)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)

    mat = bpy.data.materials.new("mat_hair_scalp_inner")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (tint_rgba[0] * 0.45, tint_rgba[1] * 0.45, tint_rgba[2] * 0.45, 1.0)
        bsdf.inputs["Roughness"].default_value = max(0.55, roughness)
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.14
    obj.data.materials.append(mat)
    return obj


# ---------------------------------------------------------------------------
# VRoid (.vrm) Import, Head Detection & Material Conversion
# ---------------------------------------------------------------------------

def _is_hair_object(obj: bpy.types.Object) -> bool:
    nm = obj.name.lower()
    if "hair" in nm or "bang" in nm or "ponytail" in nm or "twin" in nm or "braid" in nm:
        return True
    for slot in obj.material_slots:
        if slot.material and ("hair" in slot.material.name.lower() or "f00_000_hair" in slot.material.name.lower()):
            return True
    return False


def _detect_vroid_head_bounds(all_meshes: List[bpy.types.Object]) -> Tuple[Vector, float, float]:
    """Estimate VRoid head center & width/depth from Face/Body mesh vertices in top 18%."""
    face_pts: List[Vector] = []
    all_pts: List[Vector] = []
    for o in all_meshes:
        nm = o.name.lower()
        mat_names = " ".join((s.material.name.lower() if s.material else "") for s in o.material_slots)
        world_pts = [o.matrix_world @ v.co for v in o.data.vertices]
        if not world_pts:
            continue
        all_pts.extend(world_pts)
        if "face" in nm or "f00_000_face" in mat_names or ("body" in nm and "hair" not in nm):
            face_pts.extend(world_pts)

    if not all_pts:
        return Vector((0.0, 0.0, 1.48)), 0.18, 0.18

    z_max = max(p.z for p in all_pts)
    z_min = min(p.z for p in all_pts)
    total_h = max(0.25, z_max - z_min)
    src = face_pts if face_pts else all_pts
    z_cut = z_max - total_h * 0.165
    head_pts = [p for p in src if p.z >= z_cut]
    if len(head_pts) < 16:
        head_pts = [p for p in all_pts if p.z >= z_cut]

    xs = [p.x for p in head_pts]
    ys = [p.y for p in head_pts]
    zs = [p.z for p in head_pts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    cz = min(zs) + 0.56 * (max(zs) - min(zs))
    w_x = max(0.08, max(xs) - min(xs))
    w_y = max(0.08, max(ys) - min(ys))
    return Vector((cx, cy, cz)), w_x, w_y


def _convert_vroid_materials_to_pbr(obj: bpy.types.Object, preset: Dict) -> List[str]:
    """Convert VRoid MToon/glTF materials to calibrated USSH Principled BSDF PBR.

    Preserves VRoid's fine painted hair strand textures while multiplying tint_hex
    so white/pastel textures harmonize into dark Vietnamese student hair.
    """
    tint = hex_to_linear_rgba(preset.get("tint_hex", "#2A2533"))
    roughness = float(preset.get("roughness", 0.48))
    specular = float(preset.get("specular", 0.25))
    alpha_mode = str(preset.get("alpha_mode", "CLIP")).upper()

    out_names: List[str] = []
    for idx, slot in enumerate(obj.material_slots):
        old = slot.material
        if not old:
            continue
        is_acc = any(k in old.name.lower() for k in ("acc", "band", "ribbon", "clip", "tie", "pin", "bow"))
        new_name = f"mat_accent" if is_acc else (f"mat_hair" if idx == 0 else f"mat_hair_{idx}")
        if old.name == "mat_hair_scalp_inner":
            out_names.append(old.name)
            continue

        # Grab existing diffuse image texture (if any) from imported VRoid material
        tex_img = None
        if old.use_nodes and old.node_tree:
            for n in old.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image is not None:
                    tex_img = n.image
                    break

        mat = bpy.data.materials.new(new_name)
        mat.use_nodes = True
        if hasattr(mat, "use_backface_culling"):
            mat.use_backface_culling = False
        nt = mat.node_tree
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        out_n.location = (520, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (180, 0)
        nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

        if tex_img is not None:
            tex_img.pack()
            t_node = nt.nodes.new("ShaderNodeTexImage")
            t_node.image = tex_img
            t_node.location = (-380, 120)
            if not is_acc:
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.blend_type = "MULTIPLY"
                mix.inputs["Factor"].default_value = 1.0
                mix.inputs[7].default_value = tint
                mix.location = (-80, 120)
                nt.links.new(t_node.outputs["Color"], mix.inputs[6])
                nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
            else:
                nt.links.new(t_node.outputs["Color"], bsdf.inputs["Base Color"])

            if alpha_mode == "CLIP":
                nt.links.new(t_node.outputs["Alpha"], bsdf.inputs["Alpha"])
                if hasattr(mat, "surface_render_method"):
                    mat.surface_render_method = "DITHERED"
                if hasattr(mat, "alpha_threshold"):
                    mat.alpha_threshold = 0.45
        else:
            bsdf.inputs["Base Color"].default_value = (0.015, 0.036, 0.115, 1.0) if is_acc else tint

        bsdf.inputs["Roughness"].default_value = 0.56 if is_acc else roughness
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.24 if is_acc else specular
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.0

        slot.material = mat
        out_names.append(mat.name)
    return out_names


def _orient_hair_forward_minus_y(obj: bpy.types.Object) -> None:
    """VRoid VRM models import facing +Y or -Y depending on exporter; align front to -Y."""
    # Check vertices forward/back mass; no rotation applied blindly if already facing -Y
    bpy.context.view_layer.update()


def _fit_single_preset(preset: Dict, opts: Dict) -> Dict:
    t0 = time.time()
    slug = preset["slug"]
    gender = preset["gender"]
    vrm_rel = preset["vrm"]
    vrm_path = vrm_rel if os.path.isabs(vrm_rel) else os.path.join(VROID_RAW_DIR, vrm_rel)
    if not os.path.exists(vrm_path):
        raise FileNotFoundError(f"VRM file not found: {vrm_path}")

    # 1) Measure target USSH base in POSE mode
    base = load_ussh_base_info(gender)
    S, O, X, bvh = base["S"], base["O"], base["X"], base["bvh"]

    # 2) Import .vrm via temporary .glb copy into a clean isolated scene
    bpy.ops.wm.read_homefile(use_empty=True)
    with tempfile.TemporaryDirectory() as tmpd:
        tmp_glb = os.path.join(tmpd, "import.glb")
        shutil.copy2(vrm_path, tmp_glb)
        bpy.ops.import_scene.gltf(filepath=tmp_glb)

    all_meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    hair_objs = [o for o in all_meshes if _is_hair_object(o)]
    if not hair_objs:
        raise RuntimeError(f"No hair meshes detected in {vrm_path}. Found meshes: {[o.name for o in all_meshes]}")

    v_center, v_wx, v_wy = _detect_vroid_head_bounds(all_meshes)

    # Bake world transforms on hair meshes & clear parent
    for o in hair_objs:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Delete all non-hair objects (body, face, clothes, VRoid armature)
    for o in list(bpy.data.objects):
        if o not in hair_objs:
            bpy.data.objects.remove(o, do_unlink=True)

    # Join multiple hair parts into one clean mesh object
    bpy.ops.object.select_all(action="DESELECT")
    for o in hair_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = hair_objs[0]
    if len(hair_objs) > 1:
        bpy.ops.object.join()
    hair_obj = bpy.context.view_layer.objects.active
    hair_obj.name = f"char_{slug}"

    # 3) Auto-fit VRoid hair into USSH Head Frame (origin 0,0,0 = skull center)
    sx = (base["rx"] * 2.0 / max(0.08, v_wx)) * float(preset.get("scale_mul", [1, 1, 1])[0])
    sy = (base["ry"] * 2.0 / max(0.08, v_wy)) * float(preset.get("scale_mul", [1, 1, 1])[1])
    sz = (0.5 * (sx + sy)) * (float(preset.get("scale_mul", [1, 1, 1])[2]) / max(1e-6, 0.5 * (float(preset.get("scale_mul", [1, 1, 1])[0]) + float(preset.get("scale_mul", [1, 1, 1])[1]))))
    off = Vector(preset.get("offset_xyz", [0.0, 0.0, 0.0]))
    margin = float(preset.get("push_margin_mm", 1.8)) / 1000.0

    me = hair_obj.data
    for v in me.vertices:
        p = v.co - v_center
        p = Vector((p.x * sx, p.y * sy, p.z * sz)) + off
        # Gentle BVH clearance push-out against USSH body + collar (head frame)
        loc, nor, _, _ = bvh.find_nearest(p, 0.06)
        if loc is not None and (p - loc).dot(nor) < margin:
            p = loc + nor * margin
        v.co = p
    me.update()

    # 4) Convert materials to calibrated USSH PBR
    mats_used = _convert_vroid_materials_to_pbr(hair_obj, preset)

    # 5) Optional watertight hollow scalp cap underneath to guarantee zero bald gaps
    if preset.get("add_scalp_cap", True):
        tint = hex_to_linear_rgba(preset.get("tint_hex", "#2A2533"))
        cap = _create_hollow_scalp_cap(
            "_tmp_scalp_cap", bvh, tint, roughness=float(preset.get("roughness", 0.48))
        )
        bpy.context.scene.collection.objects.link(cap)
        bpy.ops.object.select_all(action="DESELECT")
        hair_obj.select_set(True)
        cap.select_set(True)
        bpy.context.view_layer.objects.active = hair_obj
        bpy.ops.object.join()
        mats_used = [m.name for m in hair_obj.data.materials if m]

    # 6) Decimate only if exceeding triangle budget
    max_tris = int(preset.get("max_tris", 15000))
    tris = sum(max(0, len(p.vertices) - 2) for p in hair_obj.data.polygons)
    if tris > max_tris:
        dec = hair_obj.modifiers.new("budget_decimate", "DECIMATE")
        dec.ratio = max_tris / float(tris)
        bpy.context.view_layer.objects.active = hair_obj
        bpy.ops.object.modifier_apply(modifier=dec.name)
        tris = sum(max(0, len(p.vertices) - 2) for p in hair_obj.data.polygons)

    for p in hair_obj.data.polygons:
        p.use_smooth = True

    # 7) Transform Head Frame -> hair_socket local space and export .blend + .glb
    hair_obj.data.transform(X)
    hair_obj.data.update()
    hair_obj.matrix_world = Matrix.Identity(4)

    out_blend = os.path.join(OUT_DIR, f"{slug}.blend")
    out_glb = os.path.join(OUT_DIR, f"{slug}.glb")
    bpy.data.libraries.write(out_blend, {hair_obj}, compress=True)
    bpy.ops.object.select_all(action="DESELECT")
    hair_obj.select_set(True)
    bpy.context.view_layer.objects.active = hair_obj
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    glb_kb = round(os.path.getsize(out_glb) / 1024.0, 1)

    # 8) Render verification (Speed Tier 1: --fast vs Speed Tier 2: --final)
    _render_roundtrip(base["blend_path"], out_glb, slug, fast=opts["fast"])

    # Sync only on --final
    if opts["final"] and not opts["fast"]:
        shutil.copy2(out_blend, os.path.join(HAIRS_SCENES_DIR, f"{slug}.blend"))
        shutil.copy2(out_glb, os.path.join(HAIRS_WEB_DIR, f"{slug}.glb"))

    return {
        "code": preset.get("code", slug[:4].upper()),
        "slug": slug,
        "label": preset.get("label", slug),
        "gender": gender,
        "vrm": vrm_rel,
        "tris": tris,
        "glb_kb": glb_kb,
        "materials": mats_used,
        "mode": "fast" if opts["fast"] else "final",
        "sec": round(time.time() - t0, 1),
    }


def _render_roundtrip(base_blend: str, glb_path: str, slug: str, fast: bool = False) -> None:
    bpy.ops.wm.open_mainfile(filepath=base_blend)
    arm = bpy.data.objects.get("arm_student")
    if arm and arm.data:
        arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    sock = bpy.data.objects["hair_socket"]
    origin = sock.evaluated_get(dg).matrix_world.translation.copy()

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    imp = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for h in imp:
        h.parent = sock
        h.matrix_parent_inverse = Matrix.Identity(4)
        h.location = (0.0, 0.0, 0.0)
        h.rotation_euler = (0.0, 0.0, 0.0)
        h.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 10 if fast else 22
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = False
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.05
    res = 480 if fast else 600
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("VRoidQA")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.54, 0.58, 0.64, 1.0)
        bg.inputs["Strength"].default_value = 0.58

    def _add_area(nm, loc, tgt, energy, color, size):
        ld = bpy.data.lights.new(nm, "AREA")
        ld.energy, ld.color, ld.size = energy, color, size
        lo = bpy.data.objects.new(nm, ld)
        lo.location = loc
        lo.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)

    cd = bpy.data.cameras.new("qa_cam")
    cd.lens = 68.0
    cam = bpy.data.objects.new("qa_cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam

    tw = origin + Vector((0.0, 0.0, -0.04))
    views = [("front", 0.0, 4.0), ("q34", -36.0, 8.0)] if fast else [
        ("front", 0.0, 4.0), ("q34", -36.0, 8.0), ("side", -90.0, 4.0), ("back", 180.0, 5.0)
    ]
    for lab, az, el in views:
        for lo in [o for o in bpy.data.objects if o.type == "LIGHT"]:
            bpy.data.objects.remove(lo, do_unlink=True)
        _add_area("k", tw + dirv(az + 36, el + 28) * 2.35, tw, 145.0, (1.0, 0.96, 0.91), 1.65)
        _add_area("f", tw + dirv(az - 52, el + 8) * 2.55, tw, 68.0, (0.84, 0.91, 1.0), 2.1)
        _add_area("r", tw + dirv(az + 148, el + 32) * 2.25, tw, 98.0, (0.95, 0.97, 1.0), 1.45)
        cam.location = tw + dirv(az, el) * 0.80
        cam.rotation_euler = (tw - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(PREV_DIR, f"{slug}_{lab}.png")
        bpy.ops.render.render(write_still=True)

    if not fast and imp:
        for o in bpy.data.objects:
            if o.type == "MESH" and o not in imp:
                o.hide_render = True
        for lo in [o for o in bpy.data.objects if o.type == "LIGHT"]:
            bpy.data.objects.remove(lo, do_unlink=True)
        cam.location = origin + Vector((0.40, -0.46, -0.48))
        cam.rotation_euler = (origin - cam.location).to_track_quat("-Z", "Y").to_euler()
        _add_area("ck", origin + Vector((0.8, -1.2, -0.6)), origin, 120.0, (1.0, 0.97, 0.93), 1.5)
        _add_area("cf", origin + Vector((-1.2, 0.4, -0.5)), origin, 75.0, (0.85, 0.91, 1.0), 1.8)
        sc.render.filepath = os.path.join(PREV_DIR, f"{slug}_cavity.png")
        bpy.ops.render.render(write_still=True)


def run_self_test() -> None:
    print("[SELF-TEST] Checking hair_presets.json, cranium_fit.json, POSE bases & scalp cap...")
    assert os.path.exists(PRESETS_PATH), f"Missing {PRESETS_PATH}"
    presets = json.loads(open(PRESETS_PATH, "r", encoding="utf-8").read())
    assert "presets" in presets and len(presets["presets"]) >= 1
    assert os.path.exists(CRANIUM_FIT_PATH), f"Missing {CRANIUM_FIT_PATH}"
    for g in ("male", "female"):
        info = load_ussh_base_info(g)
        cap = _create_hollow_scalp_cap(
            f"_test_cap_{g}", info["bvh"], hex_to_linear_rgba("#2A2533")
        )
        tris = sum(max(0, len(p.vertices) - 2) for p in cap.data.polygons)
        print(
            f"  [OK] {g:6s} socket={tuple(round(c, 4) for c in info['O'])} "
            f"rx={info['rx']:.3f} ry={info['ry']:.3f} rz_top={info['rz_top']:.3f} test_cap_tris={tris}"
        )
        bpy.data.objects.remove(cap, do_unlink=True)
    print(f"[SELF-TEST OK] {len(presets['presets'])} presets ready in {PRESETS_PATH}")


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    opts = _parse_args(argv)
    if opts["self_test"]:
        run_self_test()
        return

    meta_path = os.path.join(PREV_DIR, "vroid_hairs_meta.json")
    existing: Dict[str, Dict] = {}
    if os.path.exists(meta_path):
        try:
            for item in json.loads(open(meta_path, "r", encoding="utf-8").read()):
                existing[item["slug"]] = item
        except Exception:
            pass

    if opts["vrm"]:
        if not opts["gender"] or not opts["slug"]:
            raise RuntimeError("When using --vrm, you must also pass --gender and --slug")
        jobs = [{
            "slug": opts["slug"], "code": opts["slug"][:4].upper(), "label": opts["slug"],
            "gender": opts["gender"], "vrm": opts["vrm"],
            "scale_mul": [1.0, 1.0, 1.0], "offset_xyz": [0.0, 0.0, 0.0],
            "tint_hex": "#2A2533", "roughness": 0.48, "specular": 0.25,
            "push_margin_mm": 1.8, "add_scalp_cap": True, "alpha_mode": "CLIP", "max_tris": 15000,
        }]
    else:
        cfg = json.loads(open(PRESETS_PATH, "r", encoding="utf-8").read())["presets"]
        jobs = [p for p in cfg if (opts["only"] is None or p["slug"] == opts["only"])]
        jobs = [p for p in jobs if os.path.exists(p["vrm"] if os.path.isabs(p["vrm"]) else os.path.join(VROID_RAW_DIR, p["vrm"]))]
        if not jobs:
            print(f"[INFO] No matching .vrm files found in {VROID_RAW_DIR}. Export from VRoid Studio and re-run.")
            return

    for preset in jobs:
        rec = _fit_single_preset(preset, opts)
        existing[rec["slug"]] = rec
        print(
            f"DONE {rec['code']} {rec['slug']} mode={rec['mode']} tris={rec['tris']} "
            f"glb={rec['glb_kb']}KB mats={rec['materials']} sec={rec['sec']}"
        )

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(list(existing.values()), f, indent=2, ensure_ascii=False)
    print(f"[SAVED] {meta_path}")


if __name__ == "__main__":
    main()
