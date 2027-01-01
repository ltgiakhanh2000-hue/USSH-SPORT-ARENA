"""
Builds production-ready rigged student avatars with smooth anatomical skinning,
normalized 23-bone arm_student hierarchy, locked hair_socket, preserved 4 facial
shape keys (Basis, blink, smile, young_face), and 12 looping skeletal animations
exported as glTF NLA tracks.

Inputs (READ-ONLY — never overwritten!):
  - assets-src/blender/scenes/char_student_male_hairless.blend
  - assets-src/blender/scenes/char_student_female_hairless.blend
  - assets-src/blender/character_pipeline/cranium_fit.json

Outputs:
  - assets-src/blender/scenes/char_student_{male,female}_rigged.blend
  - apps/web/public/assets/models/char_student_{male,female}_rigged.glb
  - assets-src/blender/previews/rig_qa/{male,female}_*.png (6 poses each w/ default hair)
  - assets-src/blender/previews/rig_qa/rig_audit.json

Usage:
  blender --background --python assets-src/blender/character_pipeline/build_rigged_characters.py
  blender --background --python assets-src/blender/character_pipeline/build_rigged_characters.py -- --only male --no-render
"""

from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

REPO_ROOT = Path(__file__).resolve().parents[3]
SCENES_DIR = REPO_ROOT / "assets-src" / "blender" / "scenes"
MODELS_DIR = REPO_ROOT / "apps" / "web" / "public" / "assets" / "models"
HAIRS_DIR = MODELS_DIR / "hairs"
PIPELINE_DIR = Path(__file__).resolve().parent
CRANIUM_FIT_PATH = PIPELINE_DIR / "cranium_fit.json"
QA_DIR = REPO_ROOT / "assets-src" / "blender" / "previews" / "rig_qa"

QA_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_HAIR_GLB = {
    "male": HAIRS_DIR / "hair_p02_pixar_hero_part.glb",
    "female": HAIRS_DIR / "hair_f01_side_tucked_silky.glb",
}

EXPECTED_BONES = [
    "root", "pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head",
    "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l",
    "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r",
    "thigh_l", "calf_l", "foot_l", "ball_l",
    "thigh_r", "calf_r", "foot_r", "ball_r",
]

EXPECTED_CLIPS = [
    "idle", "walk", "run", "jump", "sit", "wave",
    "clap", "dance_callback", "dance_apple", "dance_shuffle",
    "pullup", "cycling",
]

# Topological parent-before-child traversal order
BONE_ORDER = EXPECTED_BONES[:]


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def _smoothstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-8:
        return 1.0 if x >= e1 else 0.0
    t = _clamp((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def _dist_to_segment(p: Vector, a: Vector, b: Vector) -> Tuple[float, float]:
    """Returns (closest_distance, clamped_t_along_ab)."""
    ab = b - a
    l2 = ab.length_squared
    if l2 < 1e-10:
        return (p - a).length, 0.0
    t = _clamp((p - a).dot(ab) / l2)
    proj = a + ab * t
    return (p - proj).length, t


def _normalize_rig_and_socket(
    arm: bpy.types.Object,
    cranium_cfg: Dict,
) -> Dict[str, Matrix]:
    """
    Normalizes bone rolls, sets root.use_deform = False, resets pose to neutral rest,
    and re-locks hair_socket to the head bone using exact cranium_fit.json coordinates.
    Returns dict of rest bone 3x3 world matrices (arm_student is identity).
    """
    # Clear active action & reset pose completely
    if arm.animation_data:
        arm.animation_data.action = None
        for tr in list(arm.animation_data.nla_tracks):
            arm.animation_data.nla_tracks.remove(tr)
    arm.data.pose_position = "POSE"
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        pb.location = Vector((0.0, 0.0, 0.0))
        pb.scale = Vector((1.0, 1.0, 1.0))

    # Clear old actions so output .blend stays clean
    for act in list(bpy.data.actions):
        if act.name == "pose_relaxed" or act.users == 0:
            bpy.data.actions.remove(act)

    # Normalize rolls in EDIT mode for clean symmetric axes
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    for name in EXPECTED_BONES:
        assert name in eb, f"Missing expected bone: {name}"
        b = eb[name]
        b.use_deform = (name != "root")
        if name in ("root", "pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head",
                    "thigh_l", "calf_l", "thigh_r", "calf_r"):
            b.align_roll(Vector((0.0, -1.0, 0.0)))
        elif name in ("foot_l", "ball_l", "foot_r", "ball_r"):
            b.align_roll(Vector((0.0, 0.0, 1.0)))
        elif name in ("clavicle_l", "clavicle_r"):
            b.align_roll(Vector((0.0, 0.0, 1.0)))
        elif name in ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r"):
            b.align_roll(Vector((0.0, -1.0, 0.0)))
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    # Re-lock hair_socket cleanly onto 'head' bone at exact cranium_fit.json world center/scale
    center = Vector(cranium_cfg["center"])
    sock_scale = Vector(cranium_cfg["socket_scale"])
    sock = bpy.data.objects.get("hair_socket")
    if sock is None:
        sock = bpy.data.objects.new("hair_socket", None)
        sock.empty_display_type = "ARROWS"
        sock.empty_display_size = 0.06
        bpy.context.scene.collection.objects.link(sock)

    sock.parent = None
    bpy.context.view_layer.update()

    head_bone = arm.data.bones["head"]
    head_pb = arm.pose.bones["head"]
    bone_tail_world = arm.matrix_world @ head_pb.matrix @ Vector((0.0, head_bone.length, 0.0))
    bone_rot_world = (arm.matrix_world @ head_pb.matrix).to_3x3().to_4x4()
    parent_mat = Matrix.Translation(bone_tail_world) @ bone_rot_world

    sock.parent = arm
    sock.parent_type = "BONE"
    sock.parent_bone = "head"
    sock.matrix_parent_inverse = parent_mat.inverted()
    sock.matrix_world = Matrix.Translation(center) @ Matrix.Diagonal((sock_scale.x, sock_scale.y, sock_scale.z, 1.0))
    bpy.context.view_layer.update()

    actual_loc = sock.matrix_world.translation
    actual_sc = sock.matrix_world.to_scale()
    print(
        f"  [socket] locked to head | world_loc={[round(x, 4) for x in actual_loc]} "
        f"scale={[round(x, 4) for x in actual_sc]} (target={[round(x, 4) for x in center]})"
    )

    return {b.name: (arm.matrix_world @ b.matrix_local).to_3x3().copy() for b in arm.data.bones}


def _assign_weights_dict(
    obj: bpy.types.Object,
    arm: bpy.types.Object,
    vert_weights: List[Dict[str, float]],
    max_infl: int = 4,
) -> None:
    """Writes top-N normalized vertex weights into obj without touching shape keys."""
    obj.parent = arm
    mod = next((m for m in obj.modifiers if m.type == "ARMATURE"), None)
    if mod is None:
        mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    mod.use_deform_preserve_volume = False

    obj.vertex_groups.clear()
    vg_cache: Dict[str, bpy.types.VertexGroup] = {}
    valid_bones = set(arm.data.bones.keys())

    for vi, wmap in enumerate(vert_weights):
        items = [(bn, float(w)) for bn, w in wmap.items() if bn in valid_bones and w > 1e-4]
        items.sort(key=lambda x: -x[1])
        items = items[:max_infl]
        if not items:
            items = [("pelvis", 1.0)]
        tot = sum(w for _, w in items) or 1.0
        for bn, w in items:
            vg = vg_cache.get(bn)
            if vg is None:
                vg = obj.vertex_groups.new(name=bn)
                vg_cache[bn] = vg
            vg.add([vi], w / tot, "REPLACE")


def _smooth_weights_laplacian(
    me: bpy.types.Mesh,
    weights: List[Dict[str, float]],
    locked_mask: List[bool],
    iterations: int = 3,
    factor: float = 0.45,
    midline_protect: Optional[List[bool]] = None,
) -> List[Dict[str, float]]:
    """Smooths vertex weights along mesh edges while protecting locked verts & midline legs."""
    n = len(me.vertices)
    adj: List[List[int]] = [[] for _ in range(n)]
    for e in me.edges:
        a, b = e.vertices[0], e.vertices[1]
        adj[a].append(b)
        adj[b].append(a)

    cur = [dict(w) for w in weights]
    for _ in range(iterations):
        nxt: List[Dict[str, float]] = [dict(w) for w in cur]
        for i in range(n):
            if locked_mask[i] or not adj[i]:
                continue
            acc: Dict[str, float] = {}
            count = 0.0
            my_x = me.vertices[i].co.x
            protect = midline_protect[i] if midline_protect else False
            for nb in adj[i]:
                if protect and my_x * me.vertices[nb].co.x < -1e-4:
                    continue
                for bn, w in cur[nb].items():
                    acc[bn] = acc.get(bn, 0.0) + w
                count += 1.0
            if count <= 0.0:
                continue
            out: Dict[str, float] = {}
            keys = set(cur[i].keys()) | set(acc.keys())
            for bn in keys:
                avg_w = acc.get(bn, 0.0) / count
                v = cur[i].get(bn, 0.0) * (1.0 - factor) + avg_w * factor
                if v > 1e-4:
                    out[bn] = v
            tot = sum(out.values())
            if tot > 1e-6:
                nxt[i] = {k: v / tot for k, v in out.items()}
        cur = nxt
    return cur


def _skin_character_meshes(arm: bpy.types.Object, gender: str) -> Dict[str, Dict]:
    """
    Smooth anatomical skinning for body, collar, eyes, and shoes while preserving ALL
    shape keys on body untouched. Uses capsule proximity with region isolation so
    arms never pull ribs, left/right thighs never bleed across crotch, and collar
    transfers weights 1:1 from body surface via BVHTree.
    """
    pre = "char_m_" if gender == "male" else "char_f_"
    bones = arm.data.bones
    bh = {b.name: b.head_local.copy() for b in bones}
    bt = {b.name: b.tail_local.copy() for b in bones}

    body = bpy.data.objects[f"{pre}body"]
    collar = bpy.data.objects.get(f"{pre}collar")
    eyes = bpy.data.objects.get(f"{pre}eyes")
    shoes = bpy.data.objects.get(f"{pre}shoes")

    b_me = body.data
    n_b = len(b_me.vertices)
    # Always compute weights from Basis rest coordinates!
    basis_cos = (
        [b_me.shape_keys.key_blocks["Basis"].data[i].co.copy() for i in range(n_b)]
        if b_me.shape_keys
        else [v.co.copy() for v in b_me.vertices]
    )

    z_pelvis = bh["pelvis"].z
    z_waist = bh["spine_01"].z
    z_chest_lo = bh["spine_02"].z
    z_chest_hi = bh["spine_03"].z
    z_neck_base = bh["neck_01"].z
    z_chin = bh["head"].z
    sh_abs_x = abs(bh["upperarm_l"].x)
    knee_z = bh["calf_l"].z
    ankle_z = bh["foot_l"].z
    hip_z = bh["thigh_l"].z

    # Build vertex material-slot lookup so skin-only arms/hands can NEVER leak to pants/thighs!
    skin_mat_idx = next((i for i, m in enumerate(b_me.materials) if m and m.name == "mat_skin"), -1)
    is_skin_vert: List[bool] = [False] * n_b
    if skin_mat_idx >= 0:
        for poly in b_me.polygons:
            if poly.material_index == skin_mat_idx:
                for vi in poly.vertices:
                    is_skin_vert[vi] = True

    # Measure torso outer side envelope (excluding arms) for clean arm/torso split
    arm_y_l = bh["upperarm_l"].y
    body_w: List[Dict[str, float]] = []
    locked_head: List[bool] = [False] * n_b
    midline_leg: List[bool] = [False] * n_b

    for i, co in enumerate(basis_cos):
        ax = abs(co.x)
        suf = "l" if co.x >= 0.0 else "r"
        other_suf = "r" if co.x >= 0.0 else "l"

        # 1) Head & Face — 100% rigid on head above jaw/ear line
        if co.z >= z_chin + 0.008:
            body_w.append({"head": 1.0})
            locked_head[i] = True
            continue

        # 2) Neck transition (smooth neck_01 <-> head below chin, spine_03 <-> neck_01 at collar base)
        if co.z >= z_neck_base - 0.015 and ax < sh_abs_x * 0.78:
            if co.z >= z_neck_base + 0.010:
                wh = _smoothstep(z_neck_base + 0.025, z_chin + 0.008, co.z)
                body_w.append({"head": wh, "neck_01": 1.0 - wh})
                continue
            else:
                wn = _smoothstep(z_neck_base - 0.015, z_neck_base + 0.032, co.z)
                body_w.append({"neck_01": wn, "spine_03": 1.0 - wn})
                continue

        # 2b) Any mat_skin vertex below neck_base is STRICTLY arm / forearm / hand / fingers!
        #     (Pants are mat_uniform_bottom, so hands can NEVER leak onto thigh/calf bones!)
        if is_skin_vert[i] and co.z < z_neck_base:
            wr_p = bh[f"hand_{suf}"]
            el_p = bh[f"lowerarm_{suf}"]
            hand_dir = (bt[f"hand_{suf}"] - el_p).normalized()
            sd = (co - wr_p).dot(hand_dir)
            if sd >= -0.020:
                wh = 1.0 if sd >= 0.015 else _smoothstep(-0.040, 0.015, sd)
                body_w.append({f"hand_{suf}": wh, f"lowerarm_{suf}": 1.0 - wh})
                continue
            el_dir = (bt[f"lowerarm_{suf}"] - bh[f"upperarm_{suf}"]).normalized()
            se = (co - el_p).dot(el_dir)
            if se >= -0.055:
                wl = _smoothstep(-0.055, 0.050, se)
                body_w.append({f"lowerarm_{suf}": wl, f"upperarm_{suf}": 1.0 - wl})
                continue
            body_w.append({f"upperarm_{suf}": 1.0})
            continue

        # 3) Check arm capsule proximity vs torso/pelvis (extend well below hip so ALL fingertips match hand!)
        if co.z > bh["hand_l"].z - 0.18:
            d_ua, t_ua = _dist_to_segment(co, bh[f"upperarm_{suf}"], bt[f"upperarm_{suf}"])
            d_la, t_la = _dist_to_segment(co, bh[f"lowerarm_{suf}"], bt[f"lowerarm_{suf}"])
            d_ha, t_ha = _dist_to_segment(co, bh[f"hand_{suf}"], bt[f"hand_{suf}"])
            d_cl, t_cl = _dist_to_segment(co, bh[f"clavicle_{suf}"], bt[f"clavicle_{suf}"])
            d_arm_min = min(d_ua, d_la, d_ha)

            # Unconditional hand + fingers lock (even when fingertips hang well below pelvis/thigh!)
            sh_x = abs(bh[f"upperarm_{suf}"].x)
            hand_head = bh[f"hand_{suf}"]
            hand_tail = bt[f"hand_{suf}"]
            d_hip_seg, _ = _dist_to_segment(co, bh[f"thigh_{suf}"], bt[f"thigh_{suf}"])
            if (ax > sh_x * 1.15 and d_ha < 0.16 and co.z < bt[f"lowerarm_{suf}"].z + 0.08) or (
                d_ha < 0.11 and d_ha < d_hip_seg - 0.015 and co.z < bh[f"lowerarm_{suf}"].z
            ):
                wr_p = hand_head
                arm_dir = (hand_tail - bh[f"lowerarm_{suf}"]).normalized()
                sd = (co - wr_p).dot(arm_dir)
                if sd >= -0.025:
                    wh = _smoothstep(-0.045, 0.018, sd)
                    body_w.append({f"hand_{suf}": max(0.85 if sd > 0.0 else wh, wh), f"lowerarm_{suf}": min(0.15 if sd > 0.0 else 1.0 - wh, 1.0 - wh)})
                    continue
                el_p = bh[f"lowerarm_{suf}"]
                el_dir = (bt[f"lowerarm_{suf}"] - bh[f"upperarm_{suf}"]).normalized()
                se = (co - el_p).dot(el_dir)
                wl = _smoothstep(-0.055, 0.050, se)
                body_w.append({f"lowerarm_{suf}": wl, f"upperarm_{suf}": 1.0 - wl})
                continue

            # Clear outer arm (forearm / elbow / outer upperarm)
            if (d_ha < 0.095 and ax > sh_x * 0.85) or (d_la < 0.080 and ax > sh_x * 0.80):
                # Forearm <-> Hand wrist blend
                wr_p = hand_head
                arm_dir = (hand_tail - bh[f"lowerarm_{suf}"]).normalized()
                sd = (co - wr_p).dot(arm_dir)
                if sd > -0.045:
                    wh = _smoothstep(-0.045, 0.025, sd)
                    body_w.append({f"hand_{suf}": wh, f"lowerarm_{suf}": 1.0 - wh})
                    continue
                # Upperarm <-> Lowerarm elbow blend
                el_p = bh[f"lowerarm_{suf}"]
                el_dir = (bt[f"lowerarm_{suf}"] - bh[f"upperarm_{suf}"]).normalized()
                se = (co - el_p).dot(el_dir)
                wl = _smoothstep(-0.055, 0.050, se)
                body_w.append({f"lowerarm_{suf}": wl, f"upperarm_{suf}": 1.0 - wl})
                continue

            # Shoulder / upperarm zone — smooth 3-way blend: spine_03 -> clavicle -> upperarm -> lowerarm
            # Exclude lower torso flanks below armpit (co.z < upperarm.z - 0.14 unless clearly out on arm!)
            if ax > sh_x * 0.62 and d_arm_min < 0.135 and co.z > bh[f"upperarm_{suf}"].z - 0.24:
                # Distance beyond shoulder root plane
                sh_p = bh[f"upperarm_{suf}"]
                out_from_sh = ax - sh_x * 0.64
                if out_from_sh > 0.0:
                    arm_dir = (bt[f"upperarm_{suf}"] - sh_p).normalized()
                    el_p = bh[f"lowerarm_{suf}"]
                    se = (co - el_p).dot(arm_dir)
                    # Blend along upper arm toward elbow
                    if se > -0.060 and d_la < d_ua + 0.04:
                        wl = _smoothstep(-0.060, 0.055, se)
                        body_w.append({f"lowerarm_{suf}": wl, f"upperarm_{suf}": 1.0 - wl})
                        continue
                    # Smooth shoulder cap transition: torso -> clavicle -> upperarm
                    w_arm = _smoothstep(0.0, 0.075, ax - sh_x * 0.72)
                    # Softly suppress arm influence on lower side torso (armpit separation!)
                    pit_guard = _smoothstep(sh_p.z - 0.16, sh_p.z - 0.04, co.z)
                    if ax < sh_x + 0.025:
                        w_arm *= (0.35 + 0.65 * pit_guard)
                    w_clav = (1.0 - w_arm) * _smoothstep(sh_x * 0.50, sh_x * 0.88, ax) * _smoothstep(z_chest_lo, z_chest_hi + 0.03, co.z)
                    w_torso = max(0.0, 1.0 - w_arm - w_clav)
                    # Pick appropriate spine level for torso remainder
                    if co.z >= z_chest_lo:
                        w3 = _smoothstep(z_chest_lo, z_neck_base, co.z)
                        body_w.append({
                            f"upperarm_{suf}": w_arm,
                            f"clavicle_{suf}": w_clav,
                            "spine_03": w_torso * w3,
                            "spine_02": w_torso * (1.0 - w3),
                        })
                    else:
                        w2 = _smoothstep(z_waist, z_chest_lo, co.z)
                        body_w.append({
                            f"upperarm_{suf}": w_arm,
                            f"clavicle_{suf}": w_clav,
                            "spine_02": w_torso * w2,
                            "spine_01": w_torso * (1.0 - w2),
                        })
                    continue

        # 4) Torso spine chain (pelvis -> spine_01 -> spine_02 -> spine_03 -> neck_01)
        if co.z >= hip_z + 0.035:
            if co.z >= z_chest_hi:
                wn = _smoothstep(z_neck_base - 0.025, z_neck_base + 0.040, co.z)
                body_w.append({"neck_01": wn, "spine_03": 1.0 - wn})
            elif co.z >= z_chest_lo:
                w3 = _smoothstep(z_chest_lo, z_chest_hi + 0.02, co.z)
                body_w.append({"spine_03": w3, "spine_02": 1.0 - w3})
            elif co.z >= z_waist:
                w2 = _smoothstep(z_waist, z_chest_lo + 0.02, co.z)
                body_w.append({"spine_02": w2, "spine_01": 1.0 - w2})
            else:
                wp = _smoothstep(hip_z + 0.035, z_waist + 0.03, co.z)
                body_w.append({"spine_01": wp, "pelvis": 1.0 - wp})
            continue

        # 5) Legs & Hip/Crotch zone (strict midline isolation to avoid inner-thigh pulling!)
        midline_leg[i] = (co.z < hip_z + 0.02)
        if co.z >= hip_z - 0.075:
            # Smooth pelvis <-> thigh blend around hip/glute/hem area
            wt = 1.0 - _smoothstep(hip_z - 0.075, hip_z + 0.045, co.z)
            # Keep crotch midline slightly firmer on pelvis so legs don't pinch center
            crotch_guard = _smoothstep(0.012, 0.068, ax)
            wt *= (0.35 + 0.65 * crotch_guard)
            body_w.append({f"thigh_{suf}": wt, "pelvis": 1.0 - wt})
        elif co.z >= knee_z - 0.070:
            # Smooth thigh <-> calf knee blend
            wt = _smoothstep(knee_z - 0.070, knee_z + 0.070, co.z)
            body_w.append({f"thigh_{suf}": wt, f"calf_{suf}": 1.0 - wt})
        else:
            # Smooth calf <-> foot ankle blend
            wf = _smoothstep(ankle_z - 0.02, ankle_z + 0.06, co.z)
            body_w.append({f"calf_{suf}": wf, f"foot_{suf}": 1.0 - wf})

    # Smooth body weights across connected vertices (3 passes, locked head + leg midline guard)
    body_w = _smooth_weights_laplacian(b_me, body_w, locked_head, iterations=3, factor=0.45, midline_protect=midline_leg)
    _assign_weights_dict(body, arm, body_w, max_infl=4)

    audit: Dict[str, Dict] = {}

    def _audit_mesh(obj: bpy.types.Object) -> Dict:
        me = obj.data
        unw = sum(1 for v in me.vertices if len(v.groups) == 0)
        bad_sum = sum(1 for v in me.vertices if abs(sum(g.weight for g in v.groups) - 1.0) > 0.02)
        max_i = max((len(v.groups) for v in me.vertices), default=0)
        return {
            "verts": len(me.vertices),
            "tris": sum(max(0, len(p.vertices) - 2) for p in me.polygons),
            "unweighted": unw,
            "bad_weight_sum": bad_sum,
            "max_influences": max_i,
            "shape_keys": [k.name for k in me.shape_keys.key_blocks] if me.shape_keys else [],
        }

    audit[body.name] = _audit_mesh(body)

    # Collar: transfer smooth weights 1:1 from nearest body surface via BVHTree!
    if collar is not None:
        b_bvh = BVHTree.FromPolygons(
            basis_cos,
            [tuple(p.vertices) for p in b_me.polygons],
            all_triangles=False,
        )
        c_me = collar.data
        c_w: List[Dict[str, float]] = []
        for v in c_me.vertices:
            loc, _, fidx, _ = b_bvh.find_nearest(v.co, 0.08)
            if fidx is not None:
                poly = b_me.polygons[fidx]
                acc: Dict[str, float] = {}
                w_tot = 0.0
                for vi in poly.vertices:
                    d = max(1e-4, (basis_cos[vi] - v.co).length)
                    iw = 1.0 / d
                    for bn, bw in body_w[vi].items():
                        acc[bn] = acc.get(bn, 0.0) + bw * iw
                    w_tot += iw
                c_w.append({k: val / w_tot for k, val in acc.items()})
            else:
                c_w.append({"spine_03": 0.80, "neck_01": 0.20})
        c_w = _smooth_weights_laplacian(c_me, c_w, [False] * len(c_me.vertices), iterations=2, factor=0.4)
        _assign_weights_dict(collar, arm, c_w, max_infl=4)
        audit[collar.name] = _audit_mesh(collar)

    # Eyes: 100% locked to head
    if eyes is not None:
        _assign_weights_dict(eyes, arm, [{"head": 1.0} for _ in eyes.data.vertices], max_infl=1)
        audit[eyes.name] = _audit_mesh(eyes)

    # Shoes: smooth calf / foot / ball blend
    if shoes is not None:
        s_me = shoes.data
        s_w: List[Dict[str, float]] = []
        for v in s_me.vertices:
            co = v.co
            suf = "l" if co.x >= 0.0 else "r"
            ball_y = bh[f"ball_{suf}"].y
            # Front toe box bends with ball_l/r; ankle rim blends gently to calf
            tb = _smoothstep(ball_y + 0.04, ball_y - 0.04, co.y)
            tc = _smoothstep(0.065, 0.115, co.z) * (1.0 - tb)
            tf = max(0.0, 1.0 - tb - tc)
            s_w.append({f"foot_{suf}": tf, f"ball_{suf}": tb, f"calf_{suf}": tc})
        s_w = _smooth_weights_laplacian(s_me, s_w, [False] * len(s_me.vertices), iterations=2, factor=0.35)
        _assign_weights_dict(shoes, arm, s_w, max_infl=4)
        audit[shoes.name] = _audit_mesh(shoes)

    return audit


def _world_euler_to_bone_quat(
    rest_rot: Matrix,
    rx_deg: float = 0.0,
    ry_deg: float = 0.0,
    rz_deg: float = 0.0,
) -> Quaternion:
    """
    Converts a desired delta rotation (degrees) expressed in REST WORLD coordinates
    (+X = pitch fwd for +Z bones / back for -Z bones; +Y = tilt L/R; +Z = yaw L)
    into the exact local rotation_quaternion for the bone, independent of bone roll!
    """
    dR = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
    local_R = rest_rot.inverted() @ dR @ rest_rot
    return local_R.to_quaternion().normalized()


def _world_vec_to_bone_loc(rest_rot: Matrix, dx: float, dy: float, dz: float) -> Vector:
    return rest_rot.inverted() @ Vector((dx, dy, dz))


def _author_clip(
    arm: bpy.types.Object,
    rest_rots: Dict[str, Matrix],
    name: str,
    end_frame: int,
    pose_fn,
    sample_step: int = 2,
) -> bpy.types.Action:
    """
    Authors a smooth looping Quaternion Action sampled cleanly every `sample_step` frames
    with explicit quaternion sign continuity (make_compatible) and identical endpoints.
    """
    scene = bpy.context.scene
    act = bpy.data.actions.new(name=name)
    act.use_fake_user = True
    arm.animation_data.action = act

    # Ensure we collect clean bone list used across this clip
    frames = list(range(0, end_frame, sample_step))
    if frames[-1] != end_frame:
        frames.append(end_frame)

    prev_quats: Dict[str, Quaternion] = {}
    all_rot_bones = EXPECTED_BONES[1:]  # skip root (stays identity)

    for fr in frames:
        t = (fr / end_frame) if fr < end_frame else 0.0  # exact periodic loop endpoint!
        rot_deg, pelvis_loc = pose_fn(t)

        for bn in all_rot_bones:
            pb = arm.pose.bones[bn]
            pb.rotation_mode = "QUATERNION"
            rx, ry, rz = rot_deg.get(bn, (0.0, 0.0, 0.0))
            q = _world_euler_to_bone_quat(rest_rots[bn], rx, ry, rz)
            if bn in prev_quats:
                q.make_compatible(prev_quats[bn])
            prev_quats[bn] = q.copy()
            pb.rotation_quaternion = q
            pb.keyframe_insert(data_path="rotation_quaternion", frame=fr)

        pelvis_pb = arm.pose.bones["pelvis"]
        dx, dy, dz = pelvis_loc
        pelvis_pb.location = _world_vec_to_bone_loc(rest_rots["pelvis"], dx, dy, dz)
        pelvis_pb.keyframe_insert(data_path="location", frame=fr)

    # Ensure Blender 5.3 Action Slot is wired into NLA track properly
    slot = act.slots[0] if hasattr(act, "slots") and len(act.slots) > 0 else None
    tr = arm.animation_data.nla_tracks.new()
    tr.name = name
    tr.mute = True
    strip = tr.strips.new(name=name, start=0, action=act)
    if slot is not None and hasattr(strip, "action_slot"):
        strip.action_slot = slot
    arm.animation_data.action = None
    return act


def _build_all_12_clips(arm: bpy.types.Object, rest_rots: Dict[str, Matrix]) -> List[str]:
    """
    Authors 12 smooth looping skeletal animations in world-aligned delta angles.
    Sign guide (Blender Z-up, Front = -Y, Left = +X, Right = -X):
      - Spine / Neck / Head (+Z up):   +X bows fwd (-Y) | +Y leans right (-X) | +Z yaws LEFT (+X)
      - Thigh / Calf / Arm (-Z down):  -X swings FWD (-Y) | +X swings BACK (+Y)
      - Knee bend (calf):              +X bends knee BACK (+Y)
      - Elbow bend (lowerarm):         -X bends elbow FWD (-Y)
      - Left arm (+X,-Z):              +Y brings DOWN toward hip | -Y lifts UP/OUT
      - Right arm (-X,-Z):             -Y brings DOWN toward hip | +Y lifts UP/OUT
      - Foot ankle (pointing -Y):      +X toes UP (dorsiflex) | -X toes DOWN (plantarflex)
    """
    arm.animation_data_create()
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.frame_start = 0

    # Measure exact A-pose outward angle for natural hip-clear arm hang
    ua_l = arm.data.bones["upperarm_l"]
    v_l = ua_l.tail_local - ua_l.head_local
    rest_out_deg = math.degrees(math.atan2(abs(v_l.x), max(1e-4, -v_l.z)))
    tuck = max(8.0, rest_out_deg - 10.5)  # natural relaxed hang ~10.5 deg out from vertical!
    pelvis_z = arm.data.bones["pelvis"].head_local.z
    sit_drop = -(pelvis_z - 0.115)  # sits cleanly on seat pan at Z = 0!
    cycle_drop = -(pelvis_z - 0.135)

    TAU = math.pi * 2.0

    def pose_idle(t: float):
        b = math.sin(TAU * t)
        b2 = math.sin(TAU * t - 0.6)
        sw = math.sin(TAU * t * 0.5) if False else math.sin(TAU * t)
        r = {
            "pelvis": (0.0, 0.4 * sw, 1.0 * b2),
            "spine_01": (0.6 + 0.8 * b, -0.3 * sw, -0.5 * b2),
            "spine_02": (0.8 + 1.4 * b, 0.0, -0.4 * b2),
            "spine_03": (-0.6 - 1.0 * b, 0.0, 0.0),
            "neck_01": (0.0, 0.0, 0.6 * b2),
            "head": (0.8 * b2, 0.5 * sw, 2.2 * math.sin(TAU * t)),
            "clavicle_l": (0.0, -1.2 * b, 0.0),
            "clavicle_r": (0.0, 1.2 * b, 0.0),
            "upperarm_l": (-3.0 + 1.2 * b, tuck - 1.4 * b, 0.0),
            "upperarm_r": (-3.0 - 1.2 * b, -tuck + 1.4 * b, 0.0),
            "lowerarm_l": (-14.0 - 1.5 * b, 2.0, 0.0),
            "lowerarm_r": (-14.0 + 1.5 * b, -2.0, 0.0),
            "hand_l": (-4.0, 4.0, 0.0),
            "hand_r": (-4.0, -4.0, 0.0),
            "thigh_l": (-1.5, -1.2, 0.0),
            "thigh_r": (-1.5, 1.2, 0.0),
            "calf_l": (2.5, 0.0, 0.0),
            "calf_r": (2.5, 0.0, 0.0),
            "foot_l": (-1.0, 0.0, 0.0),
            "foot_r": (-1.0, 0.0, 0.0),
        }
        return r, (0.004 * sw, 0.0, 0.006 * b)

    def pose_walk(t: float):
        ph = TAU * t
        s = math.sin(ph)
        c = math.cos(ph)
        bob = abs(s) * 0.028 - 0.014
        # Leg swing: left fwd when s > 0
        knee_l = max(0.0, math.sin(ph - 0.85)) * 38.0 + 6.0
        knee_r = max(0.0, math.sin(ph + math.pi - 0.85)) * 38.0 + 6.0
        foot_l = 12.0 * math.sin(ph + 0.4) - max(0.0, -s) * 14.0
        foot_r = 12.0 * math.sin(ph + math.pi + 0.4) - max(0.0, s) * 14.0
        ball_l = max(0.0, -s) * 20.0
        ball_r = max(0.0, s) * 20.0
        r = {
            "pelvis": (2.5, 2.2 * c, -5.5 * s),
            "spine_01": (1.5, -1.2 * c, 3.0 * s),
            "spine_02": (2.0, -1.0 * c, 3.5 * s),
            "spine_03": (1.0, 0.0, 2.5 * s),
            "neck_01": (-1.0, 0.0, -1.5 * s),
            "head": (-1.5, 0.0, -2.0 * s),
            "clavicle_l": (0.0, 0.0, -2.0 * s),
            "clavicle_r": (0.0, 0.0, -2.0 * s),
            "upperarm_l": (26.0 * s, tuck - 1.5, 0.0),
            "upperarm_r": (-26.0 * s, -tuck + 1.5, 0.0),
            "lowerarm_l": (-18.0 - max(0.0, -s) * 22.0, 2.0, 0.0),
            "lowerarm_r": (-18.0 - max(0.0, s) * 22.0, -2.0, 0.0),
            "hand_l": (-5.0, 2.0, 0.0),
            "hand_r": (-5.0, -2.0, 0.0),
            "thigh_l": (-29.0 * s, -1.0, 0.0),
            "thigh_r": (29.0 * s, 1.0, 0.0),
            "calf_l": (knee_l, 0.0, 0.0),
            "calf_r": (knee_r, 0.0, 0.0),
            "foot_l": (foot_l, 0.0, 0.0),
            "foot_r": (foot_r, 0.0, 0.0),
            "ball_l": (ball_l, 0.0, 0.0),
            "ball_r": (ball_r, 0.0, 0.0),
        }
        return r, (0.012 * c, 0.0, bob)

    def pose_run(t: float):
        ph = TAU * t
        s = math.sin(ph)
        c = math.cos(ph)
        bob = abs(s) * 0.062 - 0.020
        knee_l = max(0.0, math.sin(ph - 0.75)) * 74.0 + 18.0
        knee_r = max(0.0, math.sin(ph + math.pi - 0.75)) * 74.0 + 18.0
        r = {
            "pelvis": (7.0, 2.8 * c, -8.5 * s),
            "spine_01": (4.0, -1.5 * c, 5.0 * s),
            "spine_02": (4.5, -1.2 * c, 5.5 * s),
            "spine_03": (2.0, 0.0, 3.5 * s),
            "neck_01": (-5.0, 0.0, -2.5 * s),
            "head": (-5.5, 0.0, -3.5 * s),
            "upperarm_l": (48.0 * s - 8.0, tuck - 4.0, 0.0),
            "upperarm_r": (-48.0 * s - 8.0, -tuck + 4.0, 0.0),
            "lowerarm_l": (-80.0 - max(0.0, -s) * 18.0, 6.0, 0.0),
            "lowerarm_r": (-80.0 - max(0.0, s) * 18.0, -6.0, 0.0),
            "hand_l": (-8.0, 0.0, 0.0),
            "hand_r": (-8.0, 0.0, 0.0),
            "thigh_l": (-46.0 * s - 6.0, -1.0, 0.0),
            "thigh_r": (46.0 * s - 6.0, 1.0, 0.0),
            "calf_l": (knee_l, 0.0, 0.0),
            "calf_r": (knee_r, 0.0, 0.0),
            "foot_l": (-18.0 * max(0.0, -s) + 12.0 * max(0.0, s), 0.0, 0.0),
            "foot_r": (-18.0 * max(0.0, s) + 12.0 * max(0.0, -s), 0.0, 0.0),
            "ball_l": (max(0.0, -s) * 28.0, 0.0, 0.0),
            "ball_r": (max(0.0, s) * 28.0, 0.0, 0.0),
        }
        return r, (0.010 * c, 0.0, bob)

    def pose_jump(t: float):
        f = math.sin(TAU * t)
        r = {
            "pelvis": (-4.0, 0.0, 0.0),
            "spine_01": (3.0, 0.0, 0.0),
            "spine_02": (3.0, 0.0, 0.0),
            "head": (-6.0, 0.0, 0.0),
            "upperarm_l": (-32.0 + 6.0 * f, -30.0, 0.0),
            "upperarm_r": (-32.0 - 6.0 * f, 30.0, 0.0),
            "lowerarm_l": (-42.0, 0.0, 0.0),
            "lowerarm_r": (-42.0, 0.0, 0.0),
            "thigh_l": (-44.0 + 5.0 * f, -5.0, 0.0),
            "thigh_r": (-16.0 - 5.0 * f, 5.0, 0.0),
            "calf_l": (64.0, 0.0, 0.0),
            "calf_r": (38.0, 0.0, 0.0),
            "foot_l": (-18.0, 0.0, 0.0),
            "foot_r": (-24.0, 0.0, 0.0),
        }
        return r, (0.0, 0.0, 0.06 + 0.03 * f)

    def pose_sit(t: float):
        b = math.sin(TAU * t)
        r = {
            "pelvis": (-3.0, 0.0, 0.0),
            "spine_01": (2.0 + 0.8 * b, 0.0, 0.0),
            "spine_02": (3.0 + 1.2 * b, 0.0, 0.0),
            "spine_03": (-1.5 - 0.8 * b, 0.0, 0.0),
            "head": (-1.5, 0.0, 6.0 * math.sin(TAU * t)),
            "upperarm_l": (-28.0, tuck - 4.0, 0.0),
            "upperarm_r": (-28.0, -tuck + 4.0, 0.0),
            "lowerarm_l": (-46.0, 12.0, 0.0),
            "lowerarm_r": (-46.0, -12.0, 0.0),
            "hand_l": (-6.0, 8.0, 0.0),
            "hand_r": (-6.0, -8.0, 0.0),
            "thigh_l": (-84.0, -6.0, 0.0),
            "thigh_r": (-84.0, 6.0, 0.0),
            "calf_l": (88.0, 0.0, 0.0),
            "calf_r": (88.0, 0.0, 0.0),
            "foot_l": (-3.0, 0.0, 0.0),
            "foot_r": (-3.0, 0.0, 0.0),
        }
        return r, (0.0, 0.0, sit_drop + 0.004 * b)

    def pose_wave(t: float):
        ph = TAU * t
        wv = math.sin(ph * 2.0)  # 2 brisk waves per loop
        b = math.sin(ph)
        r = {
            "pelvis": (0.0, 1.5 * b, -2.0),
            "spine_01": (0.0, -2.0, 2.0),
            "spine_02": (-1.5, -2.5, 3.0),
            "spine_03": (-1.0, -1.5, 2.0),
            "head": (-1.5, -4.5, -5.0 + 3.0 * b),
            "clavicle_r": (0.0, 12.0, 0.0),
            "upperarm_r": (-18.0, 114.0 + 4.0 * wv, 0.0),  # lifted clearly outside head!
            "lowerarm_r": (-26.0, 28.0 + 22.0 * wv, 0.0),
            "hand_r": (0.0, 16.0 * wv, 0.0),
            "clavicle_l": (0.0, -1.0 * b, 0.0),
            "upperarm_l": (-4.0, tuck + 2.0, 0.0),
            "lowerarm_l": (-18.0, 4.0, 0.0),
            "thigh_l": (-1.5, -2.0, 0.0),
            "thigh_r": (-1.5, 2.0, 0.0),
            "calf_l": (2.5, 0.0, 0.0),
            "calf_r": (2.5, 0.0, 0.0),
        }
        return r, (-0.008 * b, 0.0, 0.006 * abs(b))

    def pose_clap(t: float):
        ph = TAU * t
        cl = abs(math.sin(ph * 2.0))  # 2 claps per loop
        r = {
            "pelvis": (1.5, 0.0, 0.0),
            "spine_01": (1.5, 0.0, 0.0),
            "spine_02": (2.5 + 2.0 * cl, 0.0, 0.0),
            "head": (-2.0, 0.0, 2.0 * math.sin(ph)),
            "upperarm_l": (-52.0, tuck - 12.0 - 8.0 * cl, 0.0),
            "upperarm_r": (-52.0, -tuck + 12.0 + 8.0 * cl, 0.0),
            "lowerarm_l": (-56.0, 18.0 + 18.0 * cl, 0.0),
            "lowerarm_r": (-56.0, -18.0 - 18.0 * cl, 0.0),
            "hand_l": (-10.0, 20.0 + 16.0 * cl, 0.0),
            "hand_r": (-10.0, -20.0 - 16.0 * cl, 0.0),
            "thigh_l": (-4.0 - 3.0 * cl, -1.5, 0.0),
            "thigh_r": (-4.0 - 3.0 * cl, 1.5, 0.0),
            "calf_l": (8.0 + 6.0 * cl, 0.0, 0.0),
            "calf_r": (8.0 + 6.0 * cl, 0.0, 0.0),
        }
        return r, (0.0, 0.0, -0.015 * cl)

    def pose_dance_callback(t: float):
        ph = TAU * t
        g = math.sin(ph)
        g2 = math.cos(ph)
        bounce = abs(g2)
        r = {
            "pelvis": (2.0, 7.0 * g, 14.0 * g),
            "spine_01": (2.0, -5.0 * g, -8.0 * g),
            "spine_02": (2.0, -5.0 * g, -8.0 * g),
            "spine_03": (0.0, -2.0 * g, -6.0 * g),
            "head": (-2.0, 5.0 * g, 10.0 * g),
            "clavicle_l": (0.0, -6.0 * g, 0.0),
            "clavicle_r": (0.0, -6.0 * g, 0.0),
            "upperarm_l": (-34.0 + 18.0 * g2, -14.0 - 24.0 * g, 0.0),
            "upperarm_r": (-34.0 - 18.0 * g2, 14.0 - 24.0 * g, 0.0),
            "lowerarm_l": (-62.0 + 22.0 * g, 14.0, 0.0),
            "lowerarm_r": (-62.0 - 22.0 * g, -14.0, 0.0),
            "thigh_l": (-10.0 - 12.0 * max(0.0, g), -4.0, 0.0),
            "thigh_r": (-10.0 - 12.0 * max(0.0, -g), 4.0, 0.0),
            "calf_l": (16.0 + 18.0 * max(0.0, g), 0.0, 0.0),
            "calf_r": (16.0 + 18.0 * max(0.0, -g), 0.0, 0.0),
        }
        return r, (0.055 * g, 0.0, -0.025 + 0.032 * bounce)

    def pose_dance_apple(t: float):
        ph = TAU * t
        swap = math.sin(ph)
        beat = abs(math.sin(ph * 2.0))
        l_up = max(0.0, swap)
        r_up = max(0.0, -swap)
        r = {
            "pelvis": (2.0, -6.0 * swap, 8.0 * swap),
            "spine_01": (0.0, 4.0 * swap, -6.0 * swap),
            "spine_02": (1.5, 5.0 * swap, -6.0 * swap),
            "head": (-2.0, -4.0 * swap, 8.0 * swap),
            "upperarm_l": (-20.0 - 24.0 * l_up, tuck - 10.0 - 96.0 * l_up, 0.0),
            "upperarm_r": (-20.0 - 24.0 * r_up, -tuck + 10.0 + 96.0 * r_up, 0.0),
            "lowerarm_l": (-24.0 - 38.0 * l_up, 8.0, 0.0),
            "lowerarm_r": (-24.0 - 38.0 * r_up, -8.0, 0.0),
            "thigh_l": (-18.0 * l_up - 4.0, -4.0, 0.0),
            "thigh_r": (-18.0 * r_up - 4.0, 4.0, 0.0),
            "calf_l": (28.0 * l_up + 8.0, 0.0, 0.0),
            "calf_r": (28.0 * r_up + 8.0, 0.0, 0.0),
        }
        return r, (0.025 * swap, 0.0, -0.028 + 0.045 * beat)

    def pose_dance_shuffle(t: float):
        ph = TAU * t
        fast = math.sin(ph * 2.0)
        half = math.sin(ph)
        hop = abs(math.cos(ph * 2.0))
        r = {
            "pelvis": (4.0, 5.0 * half, 22.0 * half),
            "spine_01": (2.0, -3.0 * half, -12.0 * half),
            "spine_02": (3.0, -3.0 * half, -12.0 * half),
            "head": (-3.0, 0.0, -10.0 * half),
            "upperarm_l": (-34.0 * fast - 12.0, -28.0 - 18.0 * half, 0.0),
            "upperarm_r": (34.0 * fast - 12.0, 28.0 - 18.0 * half, 0.0),
            "lowerarm_l": (-68.0, 10.0, 0.0),
            "lowerarm_r": (-68.0, -10.0, 0.0),
            "thigh_l": (-34.0 * fast - 8.0, -5.0, 0.0),
            "thigh_r": (34.0 * fast - 8.0, 5.0, 0.0),
            "calf_l": (24.0 + 36.0 * max(0.0, fast), 0.0, 0.0),
            "calf_r": (24.0 + 36.0 * max(0.0, -fast), 0.0, 0.0),
        }
        return r, (0.04 * half, 0.0, 0.015 + 0.068 * hop)

    def pose_pullup(t: float):
        rep = 0.5 - 0.5 * math.cos(TAU * t)  # 0=hang, 1=chin over bar
        r = {
            "pelvis": (-2.0, 0.0, 0.0),
            "spine_01": (-2.0, 0.0, 0.0),
            "spine_02": (-4.0 * rep, 0.0, 0.0),
            "head": (-10.0 - 8.0 * rep, 0.0, 0.0),
            "clavicle_l": (0.0, -16.0 + 8.0 * rep, 0.0),
            "clavicle_r": (0.0, 16.0 - 8.0 * rep, 0.0),
            "upperarm_l": (-18.0, -138.0 + 42.0 * rep, 0.0),
            "upperarm_r": (-18.0, 138.0 - 42.0 * rep, 0.0),
            "lowerarm_l": (-18.0 - 66.0 * rep, 0.0, 0.0),
            "lowerarm_r": (-18.0 - 66.0 * rep, 0.0, 0.0),
            "thigh_l": (-16.0 - 10.0 * rep, -3.0, 0.0),
            "thigh_r": (-16.0 - 10.0 * rep, 3.0, 0.0),
            "calf_l": (48.0 + 18.0 * rep, 0.0, 0.0),
            "calf_r": (48.0 + 18.0 * rep, 0.0, 0.0),
        }
        return r, (0.0, 0.0, 0.05 + 0.28 * rep)

    def pose_cycling(t: float):
        ph = TAU * t
        s = math.sin(ph)
        c = math.cos(ph)
        r = {
            "pelvis": (6.0, 1.5 * s, 0.0),
            "spine_01": (8.0, 0.0, 0.0),
            "spine_02": (8.0, 0.0, 0.0),
            "spine_03": (4.0, 0.0, 0.0),
            "neck_01": (-8.0, 0.0, 0.0),
            "head": (-10.0, 0.0, 0.0),
            "upperarm_l": (-54.0, tuck - 10.0, 0.0),
            "upperarm_r": (-54.0, -tuck + 10.0, 0.0),
            "lowerarm_l": (-22.0, 8.0, 0.0),
            "lowerarm_r": (-22.0, -8.0, 0.0),
            "thigh_l": (-52.0 - 24.0 * s, -4.0, 0.0),
            "thigh_r": (-52.0 + 24.0 * s, 4.0, 0.0),
            "calf_l": (64.0 + 28.0 * c, 0.0, 0.0),
            "calf_r": (64.0 - 28.0 * c, 0.0, 0.0),
            "foot_l": (-8.0 + 10.0 * s, 0.0, 0.0),
            "foot_r": (-8.0 - 10.0 * s, 0.0, 0.0),
        }
        return r, (0.0, 0.0, cycle_drop)

    specs = [
        ("idle", 60, pose_idle, 4),
        ("walk", 32, pose_walk, 2),
        ("run", 22, pose_run, 2),
        ("jump", 24, pose_jump, 4),
        ("sit", 48, pose_sit, 4),
        ("wave", 40, pose_wave, 2),
        ("clap", 28, pose_clap, 2),
        ("dance_callback", 48, pose_dance_callback, 2),
        ("dance_apple", 40, pose_dance_apple, 2),
        ("dance_shuffle", 32, pose_dance_shuffle, 2),
        ("pullup", 48, pose_pullup, 3),
        ("cycling", 28, pose_cycling, 2),
    ]

    names: List[str] = []
    for name, end_fr, fn, step in specs:
        _author_clip(arm, rest_rots, name, end_fr, fn, sample_step=step)
        names.append(name)
        print(f"  [anim] {name:16s} frames=0..{end_fr} step={step}")
    return names


def _export_rigged_glb(arm: bpy.types.Object, out_glb: Path) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent == arm:
            o.select_set(True)
        elif o.name == "hair_socket":
            o.select_set(True)
    bpy.context.view_layer.objects.active = arm

    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="JPEG",
        export_image_quality=90,
        export_skins=True,
        export_morph=True,
        export_morph_normal=True,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_nla_strips=True,
        export_optimize_animation_size=False,
        export_force_sampling=True,
    )


def _inspect_glb_json(glb_path: Path) -> Dict:
    with open(glb_path, "rb") as f:
        magic, ver, _ = struct.unpack("<4sII", f.read(12))
        assert magic == b"glTF" and ver == 2
        jlen, jtype = struct.unpack("<II", f.read(8))
        j = json.loads(f.read(jlen).decode("utf-8"))
    skins = j.get("skins", [])
    anims = [a.get("name") for a in j.get("animations", [])]
    nodes = j.get("nodes", [])
    node_names = [n.get("name") for n in nodes]
    head_idx = next((i for i, n in enumerate(nodes) if n.get("name") == "head"), None)
    head_children = [nodes[c].get("name") for c in nodes[head_idx].get("children", [])] if head_idx is not None else []
    tris = 0
    for m in j.get("meshes", []):
        for p in m.get("primitives", []):
            if "indices" in p:
                tris += j["accessors"][p["indices"]]["count"] // 3
    return {
        "glb_kb": round(glb_path.stat().st_size / 1024.0, 1),
        "glb_mb": round(glb_path.stat().st_size / (1024.0 * 1024.0), 3),
        "skin_joints": len(skins[0].get("joints", [])) if skins else 0,
        "animation_count": len(anims),
        "animations": anims,
        "has_hair_socket": "hair_socket" in node_names,
        "head_children": head_children,
        "tris": tris,
    }


def _render_qa_poses(gender: str, blend_path: Path) -> List[str]:
    """Opens the saved rigged .blend, mounts the default modular hair GLB onto hair_socket,
    and renders 6 key poses (idle, walk, run, sit, wave, pullup) for visual self-QA."""
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    arm = bpy.data.objects["arm_student"]
    sock = bpy.data.objects["hair_socket"]

    # Import default hair GLB onto hair_socket
    hair_glb = DEFAULT_HAIR_GLB[gender]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(hair_glb))
    added = [o for o in set(bpy.data.objects) - before]
    for o in added:
        if o.type == "MESH":
            o.parent = sock
            o.matrix_parent_inverse = Matrix.Identity(4)
            o.location = Vector((0.0, 0.0, 0.0))
            o.rotation_euler = Euler((0.0, 0.0, 0.0))
            o.scale = Vector((1.0, 1.0, 1.0))

    # Studio lighting
    col = bpy.data.collections.new("_RigQA")
    bpy.context.scene.collection.children.link(col)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 14
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 480
    scene.render.resolution_y = 600
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -0.25

    world = bpy.data.worlds.new("QAWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.76, 0.84, 0.94, 1.0)
    bg.inputs["Strength"].default_value = 0.95
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    def add_area(nm, loc, tgt, energy, color, size):
        ld = bpy.data.lights.new(nm, "AREA")
        ld.energy, ld.color, ld.size = energy, color, size
        lo = bpy.data.objects.new(nm, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col.objects.link(lo)

    add_area("qa_key", (2.2, -2.6, 2.8), (0, 0, 0.95), 140.0, (1.0, 0.96, 0.92), 2.2)
    add_area("qa_fill", (-2.4, -2.0, 2.0), (0, 0, 0.95), 95.0, (0.80, 0.88, 1.0), 2.5)
    add_area("qa_rim", (1.2, 2.4, 2.6), (0, 0, 1.1), 110.0, (1.0, 0.96, 0.90), 2.0)

    # Subtle ground plane
    bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0, 0, 0))
    ground = bpy.context.active_object
    gmat = bpy.data.materials.new("QAGround")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.78, 0.82, 0.88, 1.0)
    gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
    ground.data.materials.append(gmat)

    cd = bpy.data.cameras.new("qa_cam")
    cd.lens = 50.0
    cam = bpy.data.objects.new("qa_cam", cd)
    col.objects.link(cam)
    scene.camera = cam

    pose_specs = [
        ("idle", 0, (0.85, -2.95, 1.02), (0.0, 0.0, 0.90)),
        ("walk", 8, (2.25, -1.95, 1.00), (0.0, 0.0, 0.90)),
        ("run", 6, (2.35, -1.75, 1.00), (0.0, 0.0, 0.90)),
        ("sit", 12, (2.15, -2.15, 0.55), (0.0, -0.10, 0.10)),
        ("wave", 10, (0.95, -2.85, 1.10), (0.0, 0.0, 0.98)),
        ("pullup", 24, (0.20, -3.45, 1.38), (0.0, 0.0, 1.24)),
    ]

    # Build lookup for NLA tracks
    tracks = {tr.name: tr for tr in arm.animation_data.nla_tracks}
    rendered: List[str] = []
    for pname, frame, cam_loc, cam_tgt in pose_specs:
        ground.location.z = -0.45 if pname == "sit" else 0.0
        for tn, tr in tracks.items():
            tr.mute = (tn != pname)
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        cam.location = cam_loc
        cam.rotation_euler = (Vector(cam_tgt) - Vector(cam_loc)).to_track_quat("-Z", "Y").to_euler()
        out_p = QA_DIR / f"{gender}_{pname}.png"
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        rendered.append(str(out_p))
        print(f"  [qa-render] {out_p.name}")
    return rendered


def _process_gender(gender: str, do_render: bool) -> Dict:
    src_blend = SCENES_DIR / f"char_student_{gender}_hairless.blend"
    out_blend = SCENES_DIR / f"char_student_{gender}_rigged.blend"
    out_glb = MODELS_DIR / f"char_student_{gender}_rigged.glb"

    cranium_fit = json.loads(CRANIUM_FIT_PATH.read_text(encoding="utf-8"))
    print(f"\n=== RIGGING & ANIMATING: {gender.upper()} ===")
    bpy.ops.wm.open_mainfile(filepath=str(src_blend))

    arm = bpy.data.objects["arm_student"]
    rest_rots = _normalize_rig_and_socket(arm, cranium_fit[gender])
    mesh_audit = _skin_character_meshes(arm, gender)
    for mn, ma in mesh_audit.items():
        print(f"  [skin] {mn:15s} v={ma['verts']:5d} tris={ma['tris']:5d} unw={ma['unweighted']} badsum={ma['bad_weight_sum']} max_i={ma['max_influences']} sk={ma['shape_keys']}")
        assert ma["unweighted"] == 0, f"{mn} has unweighted verts!"
        assert ma["max_influences"] <= 4, f"{mn} exceeds 4 bone influences!"

    anim_names = _build_all_12_clips(arm, rest_rots)

    # Set idle unmuted as default preview track? Keep all muted or idle active for clean rest preview
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()

    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    _export_rigged_glb(arm, out_glb)
    glb_audit = _inspect_glb_json(out_glb)
    print(f"  [glb] {out_glb.name} | {glb_audit['glb_kb']} KB | joints={glb_audit['skin_joints']} | anims={glb_audit['animation_count']} | head_children={glb_audit['head_children']}")

    assert glb_audit["skin_joints"] == 23, f"Expected 23 joints, got {glb_audit['skin_joints']}"
    assert glb_audit["has_hair_socket"], "hair_socket missing in exported GLB!"
    missing = [c for c in EXPECTED_CLIPS if c not in glb_audit["animations"]]
    assert not missing, f"Missing animations in GLB: {missing}"

    qa_imgs = _render_qa_poses(gender, out_blend) if do_render else []
    return {
        "gender": gender,
        "blend_path": str(out_blend),
        "glb_path": str(out_glb),
        "meshes": mesh_audit,
        "glb": glb_audit,
        "qa_renders": qa_imgs,
    }


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    do_render = "--no-render" not in argv
    only = None
    if "--only" in argv:
        only = argv[argv.index("--only") + 1].lower().split(",")
    genders = only if only else ["male", "female"]

    results = {}
    for g in genders:
        results[g] = _process_gender(g, do_render)

    audit_path = QA_DIR / "rig_audit.json"
    audit_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\n[DONE] Rigged & exported {genders}. Audit -> {audit_path}")


if __name__ == "__main__":
    main()
