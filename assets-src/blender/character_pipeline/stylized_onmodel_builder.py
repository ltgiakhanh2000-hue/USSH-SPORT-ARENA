"""
On-Model Stylized Character Builder (v9 — Complete Redesign).

Fixes every issue identified in user feedback:
  1. Face: NO floating Quaternius eyebrows, NO wide dark FS 28 eyelid stack.
     Single softly feathered eyebrow pair painted onto continuous face UV;
     only the 1-ring boundary of FS 28 touching the open eye hole gets a
     delicate ~1.5 mm warm-brown lash rim. Un-decimated front-half native
     sculpted 3D eyes stay silky round!
  2. Collar: Thin (2.8 mm), sleek, flat-lying folded polo collar matching
     HinhanhgameUSSH/dongphuc-ao.jpg & -ao2.jpg, shrinkwrapped +2.0..2.4 mm
     flush onto the chest/shoulders with tapered triangular front points,
     flush white placket strip, and 2 small 4.2 mm pearly-white 3D buttons.
  3. Cuffs, Hem & Pants: Exact bmesh.ops.bisect_plane cuts give razor-straight
     sleeve cuffs, flat 360° untucked polo hem, and clean pant ankle hem
     (zero zigzag triangles or dark ankle spikes). Tailored relaxed athletic
     track-pant drape softens the crotch crease and knee/calf dents.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

from config import CharacterSpec
from materials import QUATERNIUS_HAIR_ROOT, create_character_materials

HUMAN_BASE_BLEND = Path(
    r"D:\USSH-Game\human-base-meshes-bundle-v1.4.1\human-base-meshes-bundle-v1.4.1\human_base_meshes_bundle.blend"
)
HAIR_ORIGIN_DIR = QUATERNIUS_HAIR_ROOT / "Origin at 0" / "glTF (Godot)"


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = _clamp((x - e0) / max(1e-6, e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def _mesh_tris(obj: bpy.types.Object) -> int:
    return sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)


def _bounds(obj: bpy.types.Object) -> Tuple[Vector, Vector]:
    mw = obj.matrix_world
    vs = [mw @ v.co for v in obj.data.vertices]
    if not vs:
        return Vector(), Vector()
    return (
        Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))),
        Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs))),
    )


def _make_bvh(objs: List[bpy.types.Object]) -> BVHTree:
    verts: List[Vector] = []
    polys: List[Tuple[int, ...]] = []
    off = 0
    for o in objs:
        mw = o.matrix_world
        m = o.data
        verts.extend([mw @ v.co for v in m.vertices])
        for p in m.polygons:
            polys.append(tuple(i + off for i in p.vertices))
        off += len(m.vertices)
    return BVHTree.FromPolygons(verts, polys, all_triangles=False)


def _set_smooth(obj: bpy.types.Object) -> None:
    for p in obj.data.polygons:
        p.use_smooth = True


def _strip_drivers_and_mods(obj: bpy.types.Object) -> None:
    try:
        if obj.animation_data:
            obj.animation_data_clear()
    except Exception:
        pass
    try:
        obj.modifiers.clear()
    except Exception:
        pass


def _append_human_base(is_female: bool, col: bpy.types.Collection) -> Tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    base_name = "GEO-body_female_stylized" if is_female else "GEO-body_male_stylized"
    names = [base_name, f"{base_name}.eye.L", f"{base_name}.eye.R"]
    with bpy.data.libraries.load(str(HUMAN_BASE_BLEND), link=False) as (df, dt):
        dt.objects = [n for n in names if n in df.objects]

    loaded: Dict[str, bpy.types.Object] = {}
    for o in dt.objects:
        if o is None:
            continue
        _strip_drivers_and_mods(o)
        o.data = o.data.copy()
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        o.hide_viewport = False
        o.hide_render = False
        loaded[o.name] = o

    # Update depsgraph BEFORE unparenting so eye.L / eye.R keep exact world positions!
    bpy.context.view_layer.update()
    world_mats = {n: o.matrix_world.copy() for n, o in loaded.items()}
    for n, o in loaded.items():
        o.parent = None
        o.data.transform(world_mats[n])
        o.matrix_world = Matrix.Identity(4)
        o.data.update()
    return loaded[base_name], loaded[f"{base_name}.eye.L"], loaded[f"{base_name}.eye.R"]


def _import_gltf_mesh(filepath: Path, col: bpy.types.Collection, name: str) -> bpy.types.Object:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(filepath))
    bpy.context.view_layer.update()
    added = [o for o in (set(bpy.data.objects) - before)]
    meshes = [o for o in added if o.type == "MESH"]
    assert meshes, f"No mesh found in {filepath}"
    target = meshes[0]
    for o in added:
        if o != target:
            bpy.data.objects.remove(o, do_unlink=True)
    for c in list(target.users_collection):
        c.objects.unlink(target)
    col.objects.link(target)
    bpy.context.view_layer.update()
    mw = target.matrix_world.copy()
    target.parent = None
    target.data.transform(mw)
    target.matrix_world = Matrix.Identity(4)
    target.data.update()
    target.name = name
    target.data.name = name
    return target


def _fs_array(mesh: bpy.types.Mesh) -> List[int]:
    attr = mesh.attributes.get(".sculpt_face_set")
    if attr is None:
        return [0] * len(mesh.polygons)
    return [d.value for d in attr.data]


def _fs_center(mesh: bpy.types.Mesh, fs: List[int], fsids: Set[int], x_sign: int = 0) -> Vector:
    pts: List[Vector] = []
    for p, fsid in zip(mesh.polygons, fs):
        if fsid in fsids:
            for vi in p.vertices:
                co = mesh.vertices[vi].co
                if x_sign == 0 or (co.x * x_sign > 0.005):
                    pts.append(co)
    return sum(pts, Vector()) / len(pts) if pts else Vector()


def _seam_edges(mesh: bpy.types.Mesh, fs: List[int], fs_a: int, fs_b: int) -> List[Tuple[int, int]]:
    edge_fs: Dict[Tuple[int, int], Set[int]] = {}
    for p, fsid in zip(mesh.polygons, fs):
        for ek in p.edge_keys:
            edge_fs.setdefault(ek, set()).add(fsid)
    return [ek for ek, s in edge_fs.items() if fs_a in s and fs_b in s]


def _order_closed_loop(edges: List[Tuple[int, int]], verts) -> List[int]:
    adj: Dict[int, List[int]] = {}
    for a, b in edges:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    start = next(iter(adj))
    loop = [start]
    prev, cur = -1, start
    for _ in range(len(adj)):
        nxts = [n for n in adj[cur] if n != prev]
        if not nxts:
            break
        nxt = nxts[0]
        if nxt == start:
            break
        loop.append(nxt)
        prev, cur = cur, nxt
    area = 0.0
    for i in range(len(loop)):
        p0 = verts[loop[i]].co
        p1 = verts[loop[(i + 1) % len(loop)]].co
        area += p0.x * p1.y - p1.x * p0.y
    if area < 0:
        loop.reverse()
    return loop


def _refine_youthful_face(body: bpy.types.Object, fs: List[int], is_female: bool) -> None:
    """Gentle youthful polish + harmonious ear tuck (12% inward in X)."""
    m = body.data
    nose_vs = {vi for p, d in zip(m.polygons, fs) if d == 45 for vi in p.vertices}
    lip_vs = {vi for p, d in zip(m.polygons, fs) if d in (47, 48) for vi in p.vertices}
    jaw_vs = {vi for p, d in zip(m.polygons, fs) if d == 46 for vi in p.vertices}
    ear_vs = {vi for p, d in zip(m.polygons, fs) if d == 29 for vi in p.vertices}

    for vi in nose_vs:
        m.vertices[vi].co.x *= 0.90 if not is_female else 0.94

    # Tuck outer ear helix inward by 12% around ear root so ears sit harmoniously
    for sx in (1.0, -1.0):
        side_ears = [vi for vi in ear_vs if m.vertices[vi].co.x * sx > 0.0]
        if side_ears:
            root_x = min(abs(m.vertices[vi].co.x) for vi in side_ears)
            for vi in side_ears:
                co = m.vertices[vi].co
                dx = abs(co.x) - root_x
                co.x = math.copysign(root_x + dx * 0.86, co.x)

    if not is_female:
        jaw_c = sum((m.vertices[vi].co for vi in jaw_vs), Vector()) / len(jaw_vs)
        for vi in jaw_vs:
            co = m.vertices[vi].co
            if co.y < jaw_c.y:
                co.x *= 0.965

    # Soft friendly neutral smile
    for vi in lip_vs:
        co = m.vertices[vi].co
        dx = abs(co.x)
        if dx > 0.014:
            w = _smoothstep(0.014, 0.042, dx)
            co.z += (0.0036 if is_female else 0.0030) * w
            co.y -= 0.0010 * w
    m.update()


def _bisect_subset(bm: bmesh.types.BMesh, faces: List[bmesh.types.BMFace], plane_co: Vector, plane_no: Vector) -> None:
    if not faces:
        return
    edges: Set[bmesh.types.BMEdge] = set()
    verts: Set[bmesh.types.BMVert] = set()
    for f in faces:
        edges.update(f.edges)
        verts.update(f.verts)
    geom = list(faces) + list(edges) + list(verts)
    bmesh.ops.bisect_plane(
        bm,
        geom=geom,
        dist=1e-5,
        plane_co=plane_co,
        plane_no=plane_no.normalized(),
        use_snap_center=False,
        clear_outer=False,
        clear_inner=False,
    )


def _laplacian_smooth_bm(verts: Set[bmesh.types.BMVert], iterations: int = 4, factor: float = 0.42) -> None:
    for _ in range(iterations):
        deltas: Dict[bmesh.types.BMVert, Vector] = {}
        for v in verts:
            nbs = [e.other_vert(v) for e in v.link_edges]
            if not nbs:
                continue
            avg = sum((nb.co for nb in nbs), Vector()) / len(nbs)
            deltas[v] = (avg - v.co) * factor
        for v, d in deltas.items():
            v.co += d


def _setup_body_bisect_garments_and_uvs(
    body: bpy.types.Object,
    fs_orig: List[int],
    spec: CharacterSpec,
    mats: Dict[str, bpy.types.Material],
) -> Dict:
    """
    v9 On-Model Uniform Builder using exact bmesh.ops.bisect_plane cuts!
      - Razor-straight circular short-sleeve cuffs (zero zigzag triangles).
      - Dead-flat 360° untucked polo shirt hem with subtle drape step.
      - Clean flat pant ankle hem inside sneaker collar (zero dark ankle spikes).
      - Tailored relaxed straight-cut athletic track pants.
      - Continuous face UV covering FS 44/45/46/27/28 (1-ring delicate lash rim only!).
    """
    m = body.data
    is_f = spec.gender == "female"

    # Measure key anatomical reference frames BEFORE modifying topology
    neck_edges = _seam_edges(m, fs_orig, 6, 259)
    neck_loop_vi = _order_closed_loop(neck_edges, m.vertices)
    neck_pts = [m.vertices[vi].co.copy() for vi in neck_loop_vi]
    sh_cy = sum(p.y for p in neck_pts) / len(neck_pts)
    top_z = max(p.z for p in neck_pts)

    cw_edges = _seam_edges(m, fs_orig, 259, 258)
    cw_vs = {vi for ek in cw_edges for vi in ek}
    cw_z = sum(m.vertices[vi].co.z for vi in cw_vs) / len(cw_vs)
    waist_c = _fs_center(m, fs_orig, {258})
    thigh_c = _fs_center(m, fs_orig, {256})
    pelvis_z = waist_c.z * 0.62 + thigh_c.z * 0.38
    hem_z = _lerp(cw_z, pelvis_z, 0.38 if not is_f else 0.34)
    ankle_hem_z = spec.shoe_h * 0.68
    crotch_z = thigh_c.z + (0.165 if not is_f else 0.155)

    # Measure true upper-arm axes & exact bisect planes for sleeves
    arm_info: Dict[int, Dict] = {}
    for sx in (1, -1):
        sh_c = _fs_center(m, fs_orig, {260}, sx)
        ua_c = _fs_center(m, fs_orig, {263}, sx)
        fa_c = _fs_center(m, fs_orig, {262}, sx)
        el_c = ua_c.lerp(fa_c, 0.52)
        arm_dir = (el_c - sh_c).normalized()
        arm_len = (el_c - sh_c).length
        d_sleeve_end = arm_len * spec.sleeve_end_t
        d_cuff_top = d_sleeve_end - spec.cuff_width_m
        arm_info[sx] = {
            "sh_c": sh_c,
            "el_c": el_c,
            "arm_dir": arm_dir,
            "d_cuff_top": d_cuff_top,
            "d_sleeve_end": d_sleeve_end,
            "p_cuff_top": sh_c + arm_dir * d_cuff_top,
            "p_sleeve_end": sh_c + arm_dir * d_sleeve_end,
        }

    # Measure face bounds identically to brow-ridge & lip UV calibration!
    eye_fs_c = _fs_center(m, fs_orig, {28})
    lip_fs_c = _fs_center(m, fs_orig, {47, 48})
    eye_span = max(
        0.04,
        max(abs(m.vertices[vi].co.x) for pi, d in enumerate(fs_orig) if d == 28 for vi in m.polygons[pi].vertices) * 0.65,
    )
    face_z_lo = lip_fs_c.z - 0.045
    face_z_hi = eye_fs_c.z + 0.095

    # Exact material slots on char_<g>_body: 0=skin, 1=top, 2=bottom, 3=accent
    m.materials.clear()
    m.materials.append(mats["mat_skin"])
    m.materials.append(mats["mat_uniform_top"])
    m.materials.append(mats["mat_uniform_bottom"])
    m.materials.append(mats["mat_accent"])

    # Load into bmesh — Blender preserves .sculpt_face_set int face layer across bisect_plane!
    bm = bmesh.new()
    bm.from_mesh(m)
    fs_l = bm.faces.layers.int.get(".sculpt_face_set")
    if fs_l is None:
        fs_l = bm.faces.layers.int.new(".sculpt_face_set")
        bm.faces.ensure_lookup_table()
        for fi, f in enumerate(bm.faces):
            f[fs_l] = fs_orig[fi]

    # 1. Exact razor-straight sleeve cuff & sleeve end cuts
    for sx in (1, -1):
        ai = arm_info[sx]
        arm_min_x = abs(ai["sh_c"].x) * 0.72
        for pk in ("p_cuff_top", "p_sleeve_end"):
            target_f = [
                f for f in bm.faces
                if f[fs_l] == 263 and f.calc_center_median().x * sx > arm_min_x
            ]
            _bisect_subset(bm, target_f, ai[pk], ai["arm_dir"])

    # 2. Exact flat 360° untucked polo hem cut
    hem_target = [
        f for f in bm.faces
        if f[fs_l] in (258, 259) and abs(f.calc_center_median().z - hem_z) < 0.055
    ]
    _bisect_subset(bm, hem_target, Vector((0.0, 0.0, hem_z)), Vector((0.0, 0.0, 1.0)))

    # 3. Exact flat pant ankle hem cut & cull hidden bare feet/toes + hidden inner back scalp
    ankle_target = [
        f for f in bm.faces
        if f[fs_l] in (257, 288, 316, 317, 318, 319, 320, 321, 322)
        and abs(f.calc_center_median().z - ankle_hem_z) < 0.045
    ]
    _bisect_subset(bm, ankle_target, Vector((0.0, 0.0, ankle_hem_z)), Vector((0.0, 0.0, 1.0)))

    scalp_z = eye_fs_c.z + (0.045 if is_f else 0.055)
    scalp_y = -0.008 if is_f else -0.015
    del_faces = [
        f for f in bm.faces
        if f[fs_l] in range(316, 323)
        or (f[fs_l] in (257, 288) and f.calc_center_median().z < ankle_hem_z - 0.0004)
        or (f[fs_l] == 44 and all(v.co.z > scalp_z and v.co.y > scalp_y for v in f.verts))
    ]
    if del_faces:
        bmesh.ops.delete(bm, geom=del_faces, context="FACES")

    # 4. Assign material indices cleanly across exact bisected loops!
    shirt_faces: Set[bmesh.types.BMFace] = set()
    cuff_faces: Set[bmesh.types.BMFace] = set()
    pants_faces: Set[bmesh.types.BMFace] = set()
    sleeve_faces: Set[bmesh.types.BMFace] = set()

    for f in bm.faces:
        fsid = f[fs_l]
        fc = f.calc_center_median()
        if fsid in (259, 260):
            f.material_index = 1
            shirt_faces.add(f)
        elif fsid == 263:
            sx = 1 if fc.x >= 0 else -1
            ai = arm_info[sx]
            dot = (fc - ai["sh_c"]).dot(ai["arm_dir"])
            if dot < ai["d_cuff_top"] - 0.0002:
                f.material_index = 1
                shirt_faces.add(f)
                sleeve_faces.add(f)
            elif dot < ai["d_sleeve_end"] - 0.0002:
                f.material_index = 3
                cuff_faces.add(f)
                sleeve_faces.add(f)
            else:
                f.material_index = 0
        elif fsid == 258:
            if fc.z >= hem_z - 0.0002:
                f.material_index = 1
                shirt_faces.add(f)
            else:
                f.material_index = 2
                pants_faces.add(f)
        elif fsid in (256, 257, 288):
            f.material_index = 2
            pants_faces.add(f)
        else:
            f.material_index = 0

    # 5. Soften clothing drape on torso & relaxed straight-cut athletic track pants!
    neck_vset: Set[bmesh.types.BMVert] = set()
    for f in bm.faces:
        if f[fs_l] == 6:
            for v in f.verts:
                if any(nf[fs_l] == 259 for nf in v.link_faces):
                    neck_vset.add(v)

    shirt_verts = {v for f in shirt_faces for v in f.verts}
    cuff_verts = {v for f in cuff_faces for v in f.verts}
    pants_verts = {v for f in pants_faces for v in f.verts}
    hem_verts = shirt_verts & pants_verts
    sleeve_verts = {v for f in sleeve_faces for v in f.verts}
    pants_leg_verts = {v for f in pants_faces for v in f.verts if f[fs_l] in (256, 257, 288)}

    # Smooth abdominal/pec contours gently under cotton polo
    _laplacian_smooth_bm((shirt_verts - neck_vset - hem_verts - sleeve_verts), iterations=4, factor=0.40)
    # Soften kneecap & calf dents inside track pants
    _laplacian_smooth_bm((pants_leg_verts - hem_verts), iterations=5, factor=0.45)

    # Gentle untucked polo ease over pants waist (never boxy!)
    for v in (shirt_verts - neck_vset):
        if v in sleeve_verts:
            sx = 1 if v.co.x >= 0 else -1
            ai = arm_info[sx]
            d = (v.co - ai["sh_c"]).dot(ai["arm_dir"])
            axis_pt = ai["sh_c"] + ai["arm_dir"] * d
            rad = v.co - axis_pt
            if rad.length > 0.005:
                v.co += rad.normalized() * 0.0028
            continue
        if v.co.z < top_z - 0.018:
            out = Vector((v.co.x, v.co.y - sh_cy, 0.0))
            if out.length > 0.01:
                out.normalize()
                t_hem = 1.0 - _smoothstep(hem_z, top_z - 0.08, v.co.z)
                ease = 0.0040 + 0.0052 * t_hem
                if v in hem_verts:
                    ease += 0.0020
                if abs(v.co.x) < (0.175 if is_f else 0.205):
                    v.co += out * ease

    # Subtle sleeve cuff radial ease so cuff wraps smoothly proud of bare arm
    for v in cuff_verts:
        sx = 1 if v.co.x >= 0 else -1
        ai = arm_info[sx]
        d = (v.co - ai["sh_c"]).dot(ai["arm_dir"])
        axis_pt = ai["sh_c"] + ai["arm_dir"] * d
        rad = v.co - axis_pt
        if rad.length > 0.005:
            v.co += rad.normalized() * 0.0022

    # Compute smooth leg centerlines for straight-cut relaxed track pants!
    def leg_center_bm(zt: float, sx: float) -> Tuple[float, float]:
        pts = [
            v.co for v in pants_leg_verts
            if v.co.x * sx > 0.008 and abs(v.co.z - zt) < 0.032
        ]
        if not pts:
            return (sx * (0.078 if is_f else 0.086), 0.0)
        return (
            (min(p.x for p in pts) + max(p.x for p in pts)) * 0.5,
            (min(p.y for p in pts) + max(p.y for p in pts)) * 0.5,
        )

    for v in (pants_verts - hem_verts):
        z = v.co.z
        # Gently relax anatomical groin crease so it reads like athletic fabric
        if abs(z - crotch_z) < 0.095 and abs(v.co.x) < 0.052:
            w_g = math.exp(-(((z - crotch_z) / 0.055) ** 2 + (v.co.x / 0.038) ** 2))
            v.co.z -= 0.010 * w_g
            if v.co.y < 0.0:
                v.co.y -= 0.006 * w_g
            else:
                v.co.y += 0.006 * w_g

        if z < crotch_z + 0.02:
            sx = 1.0 if v.co.x >= 0 else -1.0
            lcx, lcy = leg_center_bm(z, sx)
            out = Vector((v.co.x - lcx, v.co.y - lcy, 0.0))
            if out.length > 0.006:
                t_leg = _clamp((z - ankle_hem_z) / max(0.10, crotch_z - ankle_hem_z))
                # Straight-cut relaxed athletic ease: +6mm upper thigh -> +10mm knee -> +12mm calf -> +10mm cuff
                if t_leg > 0.50:
                    ease = _lerp(0.0105, 0.0060, (t_leg - 0.50) / 0.50)
                elif t_leg > 0.25:
                    ease = _lerp(0.0125, 0.0105, (t_leg - 0.25) / 0.25)
                else:
                    ease = _lerp(0.0100, 0.0125, t_leg / 0.25)
                v.co += out.normalized() * ease
        else:
            out = Vector((v.co.x, v.co.y - sh_cy, 0.0))
            if out.length > 0.01:
                v.co += out.normalized() * 0.0040

    # Measure torso shirt width after ease for crisp front/back polo UV mapping
    torso_shirt_xs = [v.co.x for f in (shirt_faces - sleeve_faces) for v in f.verts]
    shirt_half_w = max(0.14, max(abs(x) for x in torso_shirt_xs) * 0.96)
    pants_zs = [v.co.z for v in pants_verts]
    pants_z0, pants_z1 = min(pants_zs), max(pants_zs)

    # 6. Write crisp per-material UVs + mark material/swatch seams for clean DECIMATE
    uv_l = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    lash_faces: Set[bmesh.types.BMFace] = set()
    lip_inner_faces: Set[bmesh.types.BMFace] = set()
    mouth_faces: Set[bmesh.types.BMFace] = set()

    for f in bm.faces:
        fsid = f[fs_l]
        fc = f.calc_center_median()
        mat_i = f.material_index

        if mat_i == 1:  # mat_uniform_top (tex_polo_blue_collar.png)
            if f in sleeve_faces:
                for l in f.loops:
                    l[uv_l].uv = (0.25, 0.50)  # pure white pique cotton swatch
            else:
                is_front = fc.y < sh_cy + 0.004
                for l in f.loops:
                    co = l.vert.co
                    v = _clamp((co.z - hem_z) / max(0.01, top_z - hem_z), 0.01, 0.99)
                    if is_front:
                        u_loc = _clamp((co.x + shirt_half_w) / (2.0 * shirt_half_w), 0.01, 0.99)
                        l[uv_l].uv = (0.005 + u_loc * 0.490, v)
                    else:
                        u_loc = _clamp((shirt_half_w - co.x) / (2.0 * shirt_half_w), 0.01, 0.99)
                        l[uv_l].uv = (0.505 + u_loc * 0.490, v)

        elif mat_i == 3:  # sleeve cuff trim (projected strictly along arm_dir -> dead-straight!)
            sx = 1 if fc.x >= 0 else -1
            ai = arm_info[sx]
            for l in f.loops:
                d = (l.vert.co - ai["sh_c"]).dot(ai["arm_dir"])
                vt = _clamp((d - ai["d_cuff_top"]) / max(0.005, ai["d_sleeve_end"] - ai["d_cuff_top"]), 0.0, 1.0)
                l[uv_l].uv = (0.25, _lerp(0.86, 0.505, vt))

        elif mat_i == 2:  # mat_uniform_bottom (tex_pants_navy.png)
            if fc.z > crotch_z or abs(fc.x) < 0.012:
                for l in f.loops:
                    v = _clamp((l.vert.co.z - pants_z0) / max(0.01, pants_z1 - pants_z0), 0.02, 0.98)
                    l[uv_l].uv = (0.14, v)
            else:
                sx = 1.0 if fc.x >= 0 else -1.0
                lcx, lcy = leg_center_bm(fc.z, sx)
                ang_m = math.atan2(-(fc.y - lcy), sx * (fc.x - lcx))
                for l in f.loops:
                    co = l.vert.co
                    ai_ang = math.atan2(-(co.y - lcy), sx * (co.x - lcx))
                    while ai_ang - ang_m > math.pi:
                        ai_ang -= 2.0 * math.pi
                    while ai_ang - ang_m < -math.pi:
                        ai_ang += 2.0 * math.pi
                    u = _clamp(0.5 + ai_ang / (2.0 * math.pi), 0.01, 0.99)
                    v = _clamp((co.z - pants_z0) / max(0.01, pants_z1 - pants_z0), 0.02, 0.98)
                    l[uv_l].uv = (u, v)

        else:  # mat_skin (continuous face map with integrated brows + 1-ring delicate upper lash!)
            if fsid in (47, 48):
                lip_inner_faces.add(f)
                for l in f.loops:
                    l[uv_l].uv = (0.125, 0.08)
            elif fsid == 49:
                mouth_faces.add(f)
                for l in f.loops:
                    l[uv_l].uv = (0.625, 0.08)
            elif fsid == 28 and any(e.is_boundary for e in f.edges) and fc.z > eye_fs_c.z + 0.002:
                # ONLY the single innermost 1-ring directly touching the open eye hole!
                lash_faces.add(f)
                for l in f.loops:
                    l[uv_l].uv = (0.375, 0.08)
            elif fsid in (44, 45, 46, 27, 28):
                if fc.y < eye_fs_c.y + 0.085 and face_z_lo < fc.z < face_z_hi:
                    for l in f.loops:
                        co = l.vert.co
                        u = _clamp(0.50 + co.x / (eye_span * 4.2), 0.06, 0.94)
                        v = _clamp(0.18 + (co.z - face_z_lo) / max(0.05, face_z_hi - face_z_lo) * 0.78, 0.18, 0.96)
                        l[uv_l].uv = (u, v)
                else:
                    for l in f.loops:
                        l[uv_l].uv = (0.875, 0.08)
            else:
                for l in f.loops:
                    l[uv_l].uv = (0.875, 0.08)

    # Mark UV island seams on material borders & tiny utility-swatch borders so DECIMATE stays razor crisp!
    for e in bm.edges:
        if len(e.link_faces) == 2:
            f0, f1 = e.link_faces[0], e.link_faces[1]
            if f0.material_index != f1.material_index:
                e.seam = True
            else:
                g0 = 1 if f0 in lip_inner_faces else (2 if f0 in mouth_faces else (3 if f0 in lash_faces else 0))
                g1 = 1 if f1 in lip_inner_faces else (2 if f1 in mouth_faces else (3 if f1 in lash_faces else 0))
                if g0 != g1:
                    e.seam = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(m)
    bm.free()
    m.update()

    # Recompute exact ordered neck loop after bisect/ease directly from updated mesh & face sets!
    fs_now = _fs_array(m)
    neck_edges_now = _seam_edges(m, fs_now, 6, 259)
    neck_pts_now = [m.vertices[vi].co.copy() for vi in _order_closed_loop(neck_edges_now, m.vertices)]

    return {
        "neck_pts": neck_pts_now,
        "hem_z": hem_z,
        "top_z": top_z,
        "sh_cy": sh_cy,
        "shirt_half_w": shirt_half_w,
        "eye_fs_c": eye_fs_c,
        "lip_fs_c": lip_fs_c,
        "ankle_hem_z": ankle_hem_z,
    }


def _create_sleek_polo_collar(
    spec: CharacterSpec,
    body: bpy.types.Object,
    garment_info: Dict,
    mats: Dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Build a thin (2.8 mm), sleek, flat-lying folded polo collar matching
    HinhanhgameUSSH/dongphuc-ao.jpg & -ao2.jpg, PLUS a slim flush white front
    placket strip (2.4 x 11.5 cm) and 2 small crisp 4.2 mm white 3D buttons!
    """
    neck_pts: List[Vector] = garment_info["neck_pts"]
    body_bvh = _make_bvh([body])

    cx = sum(p.x for p in neck_pts) / len(neck_pts)
    cy = sum(p.y for p in neck_pts) / len(neck_pts)

    items = []
    for p in neck_pts:
        ang = math.atan2(p.y - cy, p.x - cx)
        rel = (ang + math.pi * 0.5) % (math.pi * 2.0)  # 0 = front center (-Y)
        items.append((rel, p))
    items.sort(key=lambda t: t[0])

    # Tight front V-gap (9 deg each side) so collar points hug the placket neatly!
    gap_rad = math.radians(9.0)
    raw_loop = [p for rel, p in items if gap_rad <= rel <= (math.pi * 2.0 - gap_rad)]
    if len(raw_loop) < 12:
        raw_loop = [p for _, p in items]

    # Build dense smooth collar loop (~48 stations) by linear interpolation along raw_loop
    def resample_open(pts: List[Vector], count: int) -> List[Vector]:
        dists = [0.0]
        for i in range(1, len(pts)):
            dists.append(dists[-1] + (pts[i] - pts[i - 1]).length)
        total = dists[-1]
        out: List[Vector] = []
        j = 0
        for i in range(count):
            s = (i / (count - 1)) * total
            while j < len(pts) - 2 and dists[j + 1] < s:
                j += 1
            seg = max(1e-6, dists[j + 1] - dists[j])
            out.append(pts[j].lerp(pts[j + 1], (s - dists[j]) / seg))
        return out

    collar_pts = resample_open(raw_loop, 32)
    n = len(collar_pts)

    bm = bmesh.new()
    uv_c = bm.loops.layers.uv.new("UVMap")

    def snap_proud(pt: Vector, offset: float) -> Vector:
        loc, norm, _, _ = body_bvh.find_nearest(pt)
        if loc is not None and norm is not None:
            return loc + norm * offset
        return pt

    rings: List[List[bmesh.types.BMVert]] = []
    for i, p_raw in enumerate(collar_pts):
        t_tip = min(i, n - 1 - i) / max(1.0, (n - 1) * 0.5)  # 0 at front placket tips, 1 at center back
        out = Vector((p_raw.x - cx, p_raw.y - cy, 0.0))
        if out.length < 1e-4:
            out = Vector((0.0, 1.0, 0.0))
        out.normalize()
        front_w = max(0.0, -out.y)

        # Gently scoop front center neckline downward onto collarbone (~1.0 cm)
        scoop = 0.010 * (front_w ** 1.6)
        p = p_raw - Vector((0.0, 0.0, scoop))

        # Sleek real polo dimensions: 1.3 cm stand back -> 0.5 cm front; 2.5 cm leaf -> 3.3 cm front points!
        stand_h = _lerp(0.005, 0.013, _smoothstep(0.0, 0.55, t_tip))
        point_boost = math.exp(-((t_tip / 0.14) ** 2))
        leaf_len = 0.025 + 0.009 * point_boost
        leaf_drop = 0.014 + 0.013 * (front_w ** 1.2) + 0.009 * point_boost

        # Smooth 6-point thin (~3 mm) folded cross-section with generous clearance so chest never pokes through!
        p_in_bot = snap_proud(p - Vector((0.0, 0.0, 0.004)), 0.0032)
        p_in_top = snap_proud(p + out * 0.001 + Vector((0.0, 0.0, stand_h)), 0.0036)
        p_crest = p + out * 0.0050 + Vector((0.0, 0.0, stand_h + 0.0022))
        # Mid-leaf & outer-leaf lie cleanly proud & flat over chest/trapezius/back (ZERO white poke-through!)
        p_mid_raw = p + out * (leaf_len * 0.52) - Vector((0.0, 0.0, leaf_drop * 0.40))
        p_mid_out = snap_proud(p_mid_raw, 0.0062)
        p_edge_raw = p + out * leaf_len - Vector((0.0, 0.0, leaf_drop))
        p_edge_out = snap_proud(p_edge_raw, 0.0048)
        p_edge_in = snap_proud(p_edge_raw, 0.0020)

        rings.append([bm.verts.new(pt) for pt in (p_in_bot, p_in_top, p_crest, p_mid_out, p_edge_out, p_edge_in)])

    # UV V coordinates mapping outer leaf border onto Q1 white + navy trim (v = 0.505..0.58)
    prof_v = [0.86, 0.86, 0.84, 0.72, 0.510, 0.520]
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(6):
            kn = (k + 1) % 6
            f = bm.faces.new((a[k], b[k], b[kn], a[kn]))
            f.material_index = 0  # mat_accent
            v0, v1 = prof_v[k], prof_v[kn]
            f.loops[0][uv_c].uv = (0.20, v0)
            f.loops[1][uv_c].uv = (0.30, v0)
            f.loops[2][uv_c].uv = (0.30, v1)
            f.loops[3][uv_c].uv = (0.20, v1)

    for end_r, rev in ((rings[0], True), (rings[-1], False)):
        fc = bm.faces.new(list(reversed(end_r)) if rev else end_r)
        fc.material_index = 0
        for l in fc.loops:
            l[uv_c].uv = (0.25, 0.82)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh_col = bpy.data.meshes.new(f"{spec.prefix}_collar")
    bm.to_mesh(mesh_col)
    bm.free()

    collar_obj = bpy.data.objects.new(f"{spec.prefix}_collar", mesh_col)
    col.objects.link(collar_obj)
    collar_obj.data.materials.append(mats["mat_accent"])
    collar_obj.data.materials.append(mats["mat_uniform_top"])

    # Now append slim flush white front placket strip (mat_uniform_top) + 2 small 4.2 mm pearly buttons!
    bm_add = bmesh.new()
    bm_add.from_mesh(collar_obj.data)
    uv_a = bm_add.loops.layers.uv.get("UVMap") or bm_add.loops.layers.uv.new("UVMap")

    # Start placket cleanly BELOW collar tips so white placket never pokes through blue collar!
    front_top_z = min(collar_pts[0].z, collar_pts[-1].z) - 0.022
    plack_w = 0.022
    plack_h = 0.108
    rows_z = 8
    cols_x = 3
    p_front_grid: List[List[bmesh.types.BMVert]] = []
    p_back_grid: List[List[bmesh.types.BMVert]] = []
    for rz in range(rows_z):
        tz = rz / (rows_z - 1)
        pz = front_top_z - tz * plack_h
        row_f = []
        row_b = []
        for cx_i in range(cols_x):
            tx = (cx_i / (cols_x - 1)) - 0.5
            px = tx * plack_w
            loc, norm, _, _ = body_bvh.ray_cast(Vector((px, -0.45, pz)), Vector((0.0, 1.0, 0.0)), 0.55)
            if loc is None:
                loc = Vector((px, cy - 0.08, pz))
                norm = Vector((0.0, -1.0, 0.0))
            norm.normalize()
            row_f.append(bm_add.verts.new(loc + norm * 0.0020))
            row_b.append(bm_add.verts.new(loc + norm * 0.0005))
        p_front_grid.append(row_f)
        p_back_grid.append(row_b)

    for rz in range(rows_z - 1):
        for cx_i in range(cols_x - 1):
            ff = bm_add.faces.new((p_front_grid[rz][cx_i], p_front_grid[rz][cx_i + 1], p_front_grid[rz + 1][cx_i + 1], p_front_grid[rz + 1][cx_i]))
            ff.material_index = 1  # mat_uniform_top white swatch
            for l in ff.loops:
                l[uv_a].uv = (0.25, 0.50)

    # Bottom/side tiny edge caps on placket
    for rz in range(rows_z - 1):
        for side_i in (0, cols_x - 1):
            fs_ = bm_add.faces.new((
                p_front_grid[rz][side_i], p_back_grid[rz][side_i],
                p_back_grid[rz + 1][side_i], p_front_grid[rz + 1][side_i]
            ))
            fs_.material_index = 1
            for l in fs_.loops:
                l[uv_a].uv = (0.25, 0.50)
    for cx_i in range(cols_x - 1):
        fb = bm_add.faces.new((
            p_front_grid[-1][cx_i], p_front_grid[-1][cx_i + 1],
            p_back_grid[-1][cx_i + 1], p_back_grid[-1][cx_i]
        ))
        fb.material_index = 1
        for l in fb.loops:
            l[uv_a].uv = (0.25, 0.50)

    # 2 small crisp 4.2 mm pearly-white 3D buttons (mat_accent Q3 white!)
    for dz in (-0.032, -0.072):
        bz = front_top_z + dz
        loc, norm, _, _ = body_bvh.ray_cast(Vector((0.0, -0.45, bz)), Vector((0.0, 1.0, 0.0)), 0.55)
        if loc is None:
            continue
        norm.normalize()
        rot = Vector((0, 0, 1)).rotation_difference(norm).to_matrix().to_4x4()
        b_btn = bmesh.new()
        bmesh.ops.create_cone(
            b_btn, cap_ends=True, cap_tris=False, segments=12,
            radius1=0.0042, radius2=0.0042, depth=0.0024,
            matrix=Matrix.Translation(loc + norm * 0.0032) @ rot,
        )
        uv_b = b_btn.loops.layers.uv.new("UVMap")
        for f in b_btn.faces:
            f.material_index = 0  # mat_accent
            for l in f.loops:
                l[uv_b].uv = (0.25, 0.25)  # Q3 pure white
        me_t = bpy.data.meshes.new("_tmp_btn")
        b_btn.to_mesh(me_t)
        b_btn.free()
        bm_add.from_mesh(me_t)
        bpy.data.meshes.remove(me_t)

    bmesh.ops.recalc_face_normals(bm_add, faces=bm_add.faces)
    bm_add.to_mesh(collar_obj.data)
    bm_add.free()
    collar_obj.data.update()
    _set_smooth(collar_obj)
    return collar_obj


def _build_native_sculpted_eyes(
    spec: CharacterSpec,
    eye_l: bpy.types.Object,
    eye_r: bpy.types.Object,
    mat_eye: bpy.types.Material,
    col: bpy.types.Collection,
) -> Tuple[bpy.types.Object, Vector]:
    """
    Keep UN-DECIMATED front-half native sculpted 3D eyes (FS 52 pupil, FS 53 iris,
    FS 358 sclera) so pupils and irises stay 100% silky round!
    """
    eye_centers = []
    for eo in (eye_l, eye_r):
        m = eo.data
        efs = _fs_array(m)
        pupil_pts = [m.vertices[vi].co for p, d in zip(m.polygons, efs) if d == 52 for vi in p.vertices]
        iris_pts = [m.vertices[vi].co for p, d in zip(m.polygons, efs) if d == 53 for vi in p.vertices]
        center_all = sum((v.co for v in m.vertices), Vector()) / len(m.vertices)
        pc = sum(pupil_pts, Vector()) / len(pupil_pts)
        iris_r = max(math.hypot(p.x - pc.x, p.z - pc.z) for p in iris_pts)
        eye_centers.append((center_all, pc, iris_r))

        bm = bmesh.new()
        bm.from_mesh(m)
        uv_l = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
        bm.faces.ensure_lookup_table()
        uv_scale = 0.440 / max(1e-4, iris_r)
        for fi, f in enumerate(bm.faces):
            fsid = efs[fi]
            if fsid in (52, 53):
                for l in f.loops:
                    co = l.vert.co
                    u = _clamp(0.5 + (co.x - pc.x) * uv_scale, 0.02, 0.98)
                    v = _clamp(0.5 + (co.z - pc.z) * uv_scale, 0.02, 0.98)
                    l[uv_l].uv = (u, v)
            else:
                for l in f.loops:
                    l[uv_l].uv = (0.02, 0.02)

        # Cull hidden rear hemisphere only (NO decimation!)
        to_del = [v for v in bm.verts if v.co.y > center_all.y + 0.006]
        if to_del:
            bmesh.ops.delete(bm, geom=to_del, context="VERTS")
        bm.to_mesh(m)
        bm.free()
        m.materials.clear()
        m.materials.append(mat_eye)
        m.update()

    bpy.ops.object.select_all(action="DESELECT")
    eye_l.select_set(True)
    eye_r.select_set(True)
    bpy.context.view_layer.objects.active = eye_l
    bpy.ops.object.join()
    eye_l.name = f"{spec.prefix}_eyes"
    eye_l.data.name = f"{spec.prefix}_eyes"
    _set_smooth(eye_l)
    avg_c = (eye_centers[0][0] + eye_centers[1][0]) * 0.5
    return eye_l, avg_c


def _fit_modular_hair(
    spec: CharacterSpec,
    body: bpy.types.Object,
    fs: List[int],
    eye_c: Vector,
    collar_obj: bpy.types.Object,
    mats: Dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Fit modular Quaternius hair cleanly — NO separate floating eyebrows mesh!"""
    is_f = spec.gender == "female"
    hair_obj = _import_gltf_mesh(HAIR_ORIGIN_DIR / spec.hair_file, col, f"{spec.prefix}_hair")

    m = body.data
    cran_vs = [
        m.vertices[vi].co
        for p, d in zip(m.polygons, fs) if d == 44
        for vi in p.vertices if m.vertices[vi].co.z > eye_c.z + 0.008
    ]
    c_xmin, c_xmax = min(v.x for v in cran_vs), max(v.x for v in cran_vs)
    c_ymin, c_ymax = min(v.y for v in cran_vs), max(v.y for v in cran_vs)
    c_zmax = max(v.z for v in cran_vs)
    c_w = c_xmax - c_xmin
    c_d = c_ymax - c_ymin
    c_cy = (c_ymin + c_ymax) * 0.5
    c_h = c_zmax - eye_c.z

    hmin, hmax = _bounds(hair_obj)
    hs = hmax - hmin
    if is_f:
        crown_vs = [v.co for v in hair_obj.data.vertices if v.co.z > hmin.z + 0.52 * hs.z]
        hc_w = max(v.x for v in crown_vs) - min(v.x for v in crown_vs)
        hc_d = max(v.y for v in crown_vs) - min(v.y for v in crown_vs)
        hc_cy = (max(v.y for v in crown_vs) + min(v.y for v in crown_vs)) * 0.5
        hc_cx = (max(v.x for v in crown_vs) + min(v.x for v in crown_vs)) * 0.5
        sx = (c_w * 1.12) / max(0.05, hc_w)
        sy = (c_d * 1.09) / max(0.05, hc_d)
        sz = (c_h * 1.18) / max(0.05, (hmax.z - (hmin.z + 0.42 * hs.z)))
        for v in hair_obj.data.vertices:
            v.co.x = (v.co.x - hc_cx) * sx
            v.co.y = (v.co.y - hc_cy) * sy + c_cy + 0.004
            v.co.z = (v.co.z - hmax.z) * sz + c_zmax + 0.017
    else:
        hc_cx = (hmin.x + hmax.x) * 0.5
        hc_cy = (hmin.y + hmax.y) * 0.5
        sx = (c_w * 1.10) / max(0.05, hs.x)
        # Slightly fuller Y depth + 3 mm drop settles Male sideburns cleanly near ears!
        sy = (c_d * 1.15) / max(0.05, hs.y)
        sz = (c_h * 1.24) / max(0.05, hs.z)
        for v in hair_obj.data.vertices:
            v.co.x = (v.co.x - hc_cx) * sx
            v.co.y = (v.co.y - hc_cy) * sy + c_cy + 0.004
            v.co.z = (v.co.z - hmax.z) * sz + c_zmax + 0.017
    hair_obj.data.update()

    # Keep Hair_Long smooth (gentle 0.90 decimate max)
    if spec.hair_decimate_ratio < 0.99:
        mod = hair_obj.modifiers.new("DecimateHair", "DECIMATE")
        mod.ratio = spec.hair_decimate_ratio
        bpy.ops.object.select_all(action="DESELECT")
        hair_obj.select_set(True)
        bpy.context.view_layer.objects.active = hair_obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    obs_bvh = _make_bvh([body, collar_obj])
    for v in hair_obj.data.vertices:
        loc, norm, _, _ = obs_bvh.find_nearest(v.co)
        if loc is not None and norm is not None:
            near_ear = abs(v.co.x) > c_w * 0.40 and (eye_c.z - 0.065) < v.co.z < (eye_c.z + 0.025)
            min_clear = 0.013 if near_ear else (0.010 if v.co.y > 0.01 or v.co.z < eye_c.z - 0.05 else 0.0055)
            if (v.co - loc).dot(norm) < min_clear:
                v.co = loc + norm * min_clear
    hair_obj.data.update()

    hair_obj.data.materials.clear()
    hair_obj.data.materials.append(mats["mat_hair"])
    _set_smooth(hair_obj)
    return hair_obj


def _fit_sneakers(
    spec: CharacterSpec,
    foot_cx: float,
    foot_cy: float,
    mats: Dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> Tuple[bpy.types.Object, bpy.types.Object]:
    L, W, H = spec.shoe_len, spec.shoe_w, spec.shoe_h
    sole_h = 0.028

    bm = bmesh.new()
    bm_laces = bmesh.new()
    for sx in (1.0, -1.0):
        cx = sx * foot_cx
        cy = foot_cy + 0.012
        yaw = Euler((0.0, 0.0, -sx * math.radians(5.0))).to_matrix().to_4x4()
        xform = Matrix.Translation((cx, cy, 0.0)) @ yaw
        b_sh = bmesh.new()
        bmesh.ops.create_uvsphere(b_sh, u_segments=16, v_segments=10, radius=1.0)
        for v in b_sh.verts:
            nx, ny, nz = v.co.x, v.co.y, v.co.z
            x = nx * W * 0.5
            y = ny * L * 0.5 - L * 0.04
            if ny < 0.0:
                x *= 1.0 + 0.14 * math.sin((-ny) * math.pi * 0.85)
            else:
                x *= 1.0 - 0.12 * (ny ** 1.4)
            if nz < -0.20:
                z = 0.0
            else:
                t_up = (nz + 0.20) / 1.20
                toe_slope = 1.0 - 0.40 * (max(0.0, -ny) ** 1.22)
                z = t_up * H * toe_slope
                if ny < -0.65 and nz < 0.0:
                    z += 0.007 * ((-ny - 0.65) / 0.35)
                if ny > 0.10 and nz > 0.30:
                    z += 0.018 * ny * nz
            v.co = Vector((x, y, z))
        for v in b_sh.verts:
            if v.co.z < sole_h + 0.006:
                v.co.x *= 1.06
                v.co.y = (v.co.y + L * 0.04) * 1.04 - L * 0.04
        bmesh.ops.transform(b_sh, matrix=xform, verts=b_sh.verts)
        uv_l = b_sh.loops.layers.uv.new("UVMap")
        for f in b_sh.faces:
            az = sum(l.vert.co.z for l in f.loops) / len(f.loops)
            ay = sum(l.vert.co.y for l in f.loops) / len(f.loops)
            if az < 0.004 and f.normal.z < -0.5:
                for l in f.loops:
                    l[uv_l].uv = (0.75, 0.25)
            elif az < sole_h + 0.006:
                for l in f.loops:
                    l[uv_l].uv = (0.25, 0.04 + _clamp(l.vert.co.z / (sole_h + 0.006), 0.04, 0.96) * 0.42)
            elif az > H * 0.72 and ay > cy - 0.02:
                for l in f.loops:
                    l[uv_l].uv = (0.75, 0.75)
            else:
                for l in f.loops:
                    l[uv_l].uv = (
                        _clamp((l.vert.co.y - cy + L * 0.54) / (L * 1.05), 0.02, 0.98) * 0.46 + 0.02,
                        _clamp((l.vert.co.z - sole_h) / (H - sole_h + 0.02), 0.02, 0.98) * 0.46 + 0.52,
                    )
        me_t = bpy.data.meshes.new("_tmp_shoe")
        b_sh.to_mesh(me_t)
        b_sh.free()
        bm.from_mesh(me_t)
        bpy.data.meshes.remove(me_t)

        for k, (ly, lz) in enumerate([(-L * 0.20, H * 0.75), (-L * 0.12, H * 0.83), (-L * 0.04, H * 0.90)]):
            wl = W * (0.26 + k * 0.02)
            p_l, p_r = xform @ Vector((-wl, ly, lz)), xform @ Vector((+wl, ly, lz))
            diff = p_r - p_l
            rot = Vector((0, 0, 1)).rotation_difference(diff.normalized()).to_matrix().to_4x4()
            bmesh.ops.create_cone(
                bm_laces, cap_ends=True, cap_tris=False, segments=6,
                radius1=0.0038, radius2=0.0038, depth=diff.length,
                matrix=Matrix.Translation((p_l + p_r) * 0.5) @ rot,
            )

    uv_la = bm_laces.loops.layers.uv.new("UVMap")
    for f in bm_laces.faces:
        for l in f.loops:
            l[uv_la].uv = (0.25, 0.25)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_sh = bpy.data.meshes.new(f"{spec.prefix}_shoes")
    bm.to_mesh(m_sh)
    bm.free()
    shoes_obj = bpy.data.objects.new(f"{spec.prefix}_shoes", m_sh)
    col.objects.link(shoes_obj)
    shoes_obj.data.materials.append(mats["mat_shoes"])
    _set_smooth(shoes_obj)

    bmesh.ops.recalc_face_normals(bm_laces, faces=bm_laces.faces)
    m_la = bpy.data.meshes.new(f"{spec.prefix}_shoelaces")
    bm_laces.to_mesh(m_la)
    bm_laces.free()
    laces_obj = bpy.data.objects.new(f"{spec.prefix}_shoelaces", m_la)
    col.objects.link(laces_obj)
    laces_obj.data.materials.append(mats["mat_accent"])
    _set_smooth(laces_obj)
    return shoes_obj, laces_obj


def _build_arm_student_rig(joints: Dict[str, Vector], col: bpy.types.Collection) -> bpy.types.Object:
    arm_data = bpy.data.armatures.new("arm_student")
    arm_obj = bpy.data.objects.new("arm_student", arm_data)
    col.objects.link(arm_obj)
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def bone(name: str, h: Vector, t: Vector, parent: Optional[str] = None, conn: bool = False):
        b = eb.new(name)
        b.head, b.tail = h, t
        if parent and parent in eb:
            b.parent = eb[parent]
            b.use_connect = conn

    bone("root", Vector((0, 0, 0)), Vector((0, 0, 0.12)))
    bone("pelvis", joints["pelvis"], joints["waist"], "root")
    bone("spine_01", joints["waist"], joints["chest_lo"], "pelvis", True)
    bone("spine_02", joints["chest_lo"], joints["chest_hi"], "spine_01", True)
    bone("spine_03", joints["chest_hi"], joints["neck_base"], "spine_02", True)
    bone("neck_01", joints["neck_base"], joints["chin"], "spine_03", True)
    bone("head", joints["chin"], joints["head_top"], "neck_01", True)

    for suf, sx in (("l", 1.0), ("r", -1.0)):
        clav_h = Vector((sx * 0.032, joints["neck_base"].y, joints["neck_base"].z - 0.018))
        sh, el, wr, ht = joints[f"sh_{suf}"], joints[f"el_{suf}"], joints[f"wr_{suf}"], joints[f"ht_{suf}"]
        bone(f"clavicle_{suf}", clav_h, sh, "spine_03")
        bone(f"upperarm_{suf}", sh, el, f"clavicle_{suf}", True)
        bone(f"lowerarm_{suf}", el, wr, f"upperarm_{suf}", True)
        bone(f"hand_{suf}", wr, ht, f"lowerarm_{suf}", True)

        hip, kn, ak, bl, toe = joints[f"hip_{suf}"], joints[f"kn_{suf}"], joints[f"ak_{suf}"], joints[f"bl_{suf}"], joints[f"toe_{suf}"]
        bone(f"thigh_{suf}", hip, kn, "pelvis")
        bone(f"calf_{suf}", kn, ak, f"thigh_{suf}", True)
        bone(f"foot_{suf}", ak, bl, f"calf_{suf}", True)
        bone(f"ball_{suf}", bl, toe, f"foot_{suf}", True)

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def _bind_weights(obj: bpy.types.Object, arm: bpy.types.Object, weight_fn) -> None:
    obj.parent = arm
    mod = next((m for m in obj.modifiers if m.type == "ARMATURE"), None) or obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    obj.vertex_groups.clear()
    vg_cache: Dict[str, bpy.types.VertexGroup] = {}
    for v in obj.data.vertices:
        items = sorted([(bn, w) for bn, w in weight_fn(v.co).items() if bn in arm.data.bones and w > 1e-4], key=lambda x: -x[1])[:4]
        if not items:
            items = [("pelvis", 1.0)]
        tot = sum(w for _, w in items) or 1.0
        for bn, w in items:
            if bn not in vg_cache:
                vg_cache[bn] = obj.vertex_groups.new(name=bn)
            vg_cache[bn].add([v.index], w / tot, "REPLACE")


def _add_shape_keys(body: bpy.types.Object, eye_c: Vector, lip_c: Vector) -> None:
    """Add glTF morph targets 'blink' & 'smile' with explicit value = 0.0 (Blender 5.3 fix!)."""
    body.shape_key_add(name="Basis", from_mix=False)
    sk_blink = body.shape_key_add(name="blink", from_mix=False)
    sk_smile = body.shape_key_add(name="smile", from_mix=False)
    sk_blink.value = 0.0
    sk_smile.value = 0.0
    for i, v in enumerate(body.data.vertices):
        co = v.co
        if co.y < eye_c.y - 0.005:
            if eye_c.z + 0.002 < co.z < eye_c.z + 0.036 and 0.012 < abs(co.x) < 0.085:
                w = math.exp(-(((co.z - (eye_c.z + 0.016)) / 0.014) ** 2))
                sk_blink.data[i].co.z -= 0.018 * w
                sk_blink.data[i].co.y -= 0.002 * w
        if co.y < lip_c.y + 0.025 and abs(co.z - lip_c.z) < 0.024 and 0.012 < abs(co.x) < 0.056:
            w = math.exp(-(((co.z - lip_c.z) / 0.016) ** 2 + ((abs(co.x) - 0.028) / 0.018) ** 2))
            sk_smile.data[i].co.z += 0.0055 * w
            sk_smile.data[i].co.x += math.copysign(0.0030 * w, co.x)
            sk_smile.data[i].co.y -= 0.0018 * w


def _author_idle_nla(arm: bpy.types.Object) -> None:
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.frame_start = 0
    scene.frame_end = 60
    arm.animation_data_create()
    act = bpy.data.actions.new(name="idle")
    arm.animation_data.action = act
    for fr, b in ((0, 0.0), (15, 0.5), (30, 1.0), (45, 0.5), (60, 0.0)):
        for bn, ax, amp in [
            ("spine_02", 0, 1.2 * b),
            ("spine_03", 0, -1.0 * b),
            ("head", 0, 0.8 * (b - 0.5)),
            ("upperarm_l", 1, -0.8 * b),
            ("upperarm_r", 1, +0.8 * b),
        ]:
            pb = arm.pose.bones.get(bn)
            if pb:
                pb.rotation_mode = "XYZ"
                rot = [0.0, 0.0, 0.0]
                rot[ax] = math.radians(amp)
                pb.rotation_euler = tuple(rot)
                pb.keyframe_insert("rotation_euler", frame=fr)
    tr = arm.animation_data.nla_tracks.new()
    tr.name = "idle"
    tr.strips.new("idle", 0, act)
    arm.animation_data.action = None
    scene.frame_set(0)
    bpy.context.view_layer.update()


def build_stylized_onmodel_student(
    spec: CharacterSpec,
    col: bpy.types.Collection,
) -> Tuple[bpy.types.Object, List[bpy.types.Object], Dict[str, Tuple[float, float, float]], int]:
    is_f = spec.gender == "female"
    p = spec.prefix
    mats = create_character_materials(spec)

    # 1. Append authentic sculpted base mesh & native 3D eyes, scale uniformly, ground Z=0
    body, eye_l, eye_r = _append_human_base(is_f, col)
    body.name = f"{p}_body"
    body.data.name = f"{p}_body"
    bmin, bmax = _bounds(body)
    cx = (bmin.x + bmax.x) * 0.5
    sc = spec.target_height / (bmax.z - bmin.z)
    xf = Matrix.Scale(sc, 4) @ Matrix.Translation((-cx, 0.0, -bmin.z))
    for o in (body, eye_l, eye_r):
        o.data.transform(xf)
        o.data.update()
    bpy.context.view_layer.update()

    fs = _fs_array(body.data)

    # Measure bare foot bounds BEFORE culling ankle/foot faces
    foot_pts_l = [
        body.data.vertices[vi].co
        for poly, d in zip(body.data.polygons, fs) if d in range(316, 323)
        for vi in poly.vertices if body.data.vertices[vi].co.x > 0
    ]
    foot_cx = (min(pt.x for pt in foot_pts_l) + max(pt.x for pt in foot_pts_l)) * 0.5
    foot_cy = (min(pt.y for pt in foot_pts_l) + max(pt.y for pt in foot_pts_l)) * 0.5

    # Gentle slimming on Male torso/shoulders (zero bodybuilder bulk)
    if not is_f:
        z_nb_s = _fs_center(body.data, fs, {6}).z - 0.05
        for v in body.data.vertices:
            if v.co.z < z_nb_s:
                w_h = 1.0 - _smoothstep(z_nb_s - 0.06, z_nb_s, v.co.z)
                v.co.x *= _lerp(1.0, 0.945, w_h)
        body.data.update()

    # Measure anatomical joint centers directly from authentic Face Sets
    neck_c = _fs_center(body.data, fs, {6})
    chest_c = _fs_center(body.data, fs, {259})
    waist_c = _fs_center(body.data, fs, {258})
    chin_z = min(body.data.vertices[vi].co.z for pi, d in enumerate(fs) if d == 46 for vi in body.data.polygons[pi].vertices)
    head_top_z = max(v.co.z for v in body.data.vertices)
    joints: Dict[str, Vector] = {
        "pelvis": Vector((0.0, waist_c.y, _lerp(waist_c.z, _fs_center(body.data, fs, {256}).z, 0.35))),
        "waist": Vector((0.0, waist_c.y, waist_c.z)),
        "chest_lo": Vector((0.0, chest_c.y, _lerp(waist_c.z, chest_c.z, 0.55))),
        "chest_hi": Vector((0.0, chest_c.y, chest_c.z + 0.05)),
        "neck_base": Vector((0.0, neck_c.y, _fs_center(body.data, fs, {259}).z + 0.11)),
        "chin": Vector((0.0, neck_c.y, chin_z + 0.015)),
        "head_top": Vector((0.0, neck_c.y - 0.01, head_top_z)),
    }
    for suf, sx in (("l", 1), ("r", -1)):
        sh = _fs_center(body.data, fs, {260}, sx)
        ua = _fs_center(body.data, fs, {263}, sx)
        fa = _fs_center(body.data, fs, {262}, sx)
        ha = _fs_center(body.data, fs, {273}, sx)
        el = ua.lerp(fa, 0.52)
        wr = fa.lerp(ha, 0.65)
        ht = ha + (ha - wr).normalized() * 0.075
        joints[f"sh_{suf}"], joints[f"el_{suf}"], joints[f"wr_{suf}"], joints[f"ht_{suf}"] = sh, el, wr, ht
        th = _fs_center(body.data, fs, {256}, sx)
        ca = _fs_center(body.data, fs, {257}, sx)
        ak = _fs_center(body.data, fs, {288}, sx)
        joints[f"hip_{suf}"] = Vector((th.x, waist_c.y, joints["pelvis"].z))
        joints[f"kn_{suf}"] = th.lerp(ca, 0.52)
        joints[f"ak_{suf}"] = ak
        joints[f"bl_{suf}"] = Vector((sx * foot_cx, foot_cy - 0.04, 0.030))
        joints[f"toe_{suf}"] = Vector((sx * foot_cx, foot_cy - 0.10, 0.020))

    # 2. Gentle youthful face polish + ear tuck + exact bisect_plane garments & continuous face UV!
    _refine_youthful_face(body, fs, is_f)
    garment_info = _setup_body_bisect_garments_and_uvs(body, fs, spec, mats)
    fs_after = _fs_array(body.data)

    # 3. Sleek flat-lying 2.8 mm folded polo collar + flush white placket + 2 small buttons!
    collar_obj = _create_sleek_polo_collar(spec, body, garment_info, mats, col)

    # 4. Un-decimated front-half native sculpted 3D eyes (silky round!)
    eyes_obj, eye_c = _build_native_sculpted_eyes(spec, eye_l, eye_r, mats["mat_eye"], col)

    # 5. Modular Quaternius hair (NO floating eyebrows mesh!)
    hair_obj = _fit_modular_hair(spec, body, fs_after, eye_c, collar_obj, mats, col)

    # 6. Contoured athletic sneakers at Z = 0
    shoes_obj, laces_obj = _fit_sneakers(spec, foot_cx, foot_cy, mats, col)

    # 7. Clean symmetric delimit DECIMATE on char_<g>_body preserving ALL razor-straight bisected seams!
    dec = body.modifiers.new("DecimateBody", "DECIMATE")
    dec.decimate_type = "COLLAPSE"
    dec.ratio = spec.body_decimate_ratio
    dec.use_symmetry = True
    dec.symmetry_axis = "X"
    dec.delimit = {"MATERIAL", "SEAM"}
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.modifier_apply(modifier=dec.name)
    _set_smooth(body)

    all_meshes = [body, eyes_obj, hair_obj, collar_obj, shoes_obj, laces_obj]
    print("  [tris breakdown]:", {o.name: _mesh_tris(o) for o in all_meshes}, "TOTAL:", sum(_mesh_tris(o) for o in all_meshes))

    # 8. Add blink & smile morph targets (explicitly value = 0.0!)
    _add_shape_keys(body, eye_c, garment_info["lip_fs_c"])

    # 9. Build 23-bone arm_student rig & bind smooth normalized weights (<= 4 influences/vert)
    arm = _build_arm_student_rig(joints, col)
    z_nb = joints["neck_base"].z
    z_c = joints["chest_lo"].z
    z_w = joints["waist"].z
    z_p = joints["pelvis"].z
    z_kn = joints["kn_l"].z

    def body_w(co: Vector) -> Dict[str, float]:
        if co.z >= z_nb:
            wh = _smoothstep(z_nb, z_nb + 0.06, co.z)
            return {"head": wh, "neck_01": 1.0 - wh}
        suf = "l" if co.x >= 0 else "r"
        sh_x = abs(joints[f"sh_{suf}"].x)
        el_x = abs(joints[f"el_{suf}"].x)
        wr_x = abs(joints[f"wr_{suf}"].x)
        if co.z > z_p + 0.08 and abs(co.x) > sh_x * 0.86:
            px = abs(co.x)
            if px >= wr_x - 0.015:
                return {f"hand_{suf}": 0.90, f"lowerarm_{suf}": 0.10}
            if px >= el_x:
                t = _clamp((px - el_x) / max(0.01, wr_x - el_x))
                return {f"lowerarm_{suf}": 1.0 - 0.25 * t, f"hand_{suf}": 0.25 * t}
            t = _clamp((px - sh_x * 0.86) / max(0.01, el_x - sh_x * 0.86))
            return {f"clavicle_{suf}": (1.0 - t) * 0.35, f"upperarm_{suf}": 0.65 + 0.35 * t}
        if co.z >= z_c:
            w3 = _smoothstep(z_c, z_nb, co.z)
            return {"spine_03": w3, "spine_02": 1.0 - w3}
        if co.z >= z_w:
            w2 = _smoothstep(z_w, z_c, co.z)
            return {"spine_02": w2, "spine_01": 1.0 - w2}
        if co.z >= z_p:
            wp = _smoothstep(z_p, z_w, co.z)
            return {"spine_01": wp, "pelvis": 1.0 - wp}
        if co.z >= z_kn:
            wt = _smoothstep(z_kn, z_p, co.z)
            return {f"thigh_{suf}": wt, f"calf_{suf}": 1.0 - wt}
        wf = _smoothstep(0.08, z_kn, co.z)
        return {f"calf_{suf}": wf, f"foot_{suf}": 1.0 - wf}

    def shoe_w(co: Vector) -> Dict[str, float]:
        suf = "l" if co.x >= 0 else "r"
        tb = _clamp((foot_cy - 0.04 - co.y) / 0.08)
        return {f"foot_{suf}": 1.0 - tb, f"ball_{suf}": tb}

    _bind_weights(body, arm, body_w)
    _bind_weights(eyes_obj, arm, lambda co: {"head": 1.0})
    _bind_weights(hair_obj, arm, lambda co: {"head": 1.0} if co.z > joints["chin"].z - 0.03 else {"head": 0.78, "neck_01": 0.22})
    _bind_weights(collar_obj, arm, lambda co: {"spine_03": 0.85, "neck_01": 0.15})
    _bind_weights(shoes_obj, arm, shoe_w)
    _bind_weights(laces_obj, arm, shoe_w)

    max_infl = max(sum(1 for g in v.groups if g.weight > 1e-4) for o in all_meshes for v in o.data.vertices)
    _author_idle_nla(arm)

    # 10. Compute exact raycast-verified 3D landmarks for annotated preview sheets
    _, hmax = _bounds(hair_obj)
    sh_l = joints["sh_l"]
    el_l = joints["el_l"]
    ha_l = joints["ht_l"]
    hip_l = joints["hip_l"]
    kn_l = joints["kn_l"]
    ak_l = joints["ak_l"]
    hw = garment_info["shirt_half_w"]
    body_bvh = _make_bvh([body])

    def chest_hit(x_val: float, z_val: float, fallback_y: float) -> Tuple[float, float, float]:
        loc, _, _, _ = body_bvh.ray_cast(Vector((x_val, -0.45, z_val)), Vector((0.0, 1.0, 0.0)), 0.55)
        if loc is not None:
            return (loc.x, loc.y - 0.004, loc.z)
        return (x_val, fallback_y, z_val)

    front_chest_y = min(v.co.y for v in body.data.vertices if abs(v.co.x) < 0.04 and abs(v.co.z - z_c) < 0.04)
    back_chest_y = max(v.co.y for v in body.data.vertices if abs(v.co.x) < 0.04 and abs(v.co.z - z_c) < 0.04)

    # Raycast logo_vnuhcm anchor directly onto exact chest front surface!
    logo_z = _lerp(garment_info["hem_z"], garment_info["top_z"], 0.68)
    logo_pt = chest_hit(hw * 0.34, logo_z, front_chest_y + 0.010)
    navy_stripe_pt = chest_hit(-hw * 0.42, logo_z + 0.018, front_chest_y + 0.012)
    sky_stripe_pt = chest_hit(hw * 0.50, _lerp(garment_info["hem_z"], garment_info["top_z"], 0.25), front_chest_y + 0.014)

    landmarks: Dict[str, Tuple[float, float, float]] = {
        "hair_crown": (0.0, 0.0, hmax.z - 0.025),
        "hair_bangs": (0.025, eye_c.y - 0.055, eye_c.z + 0.095),
        "hair_main": (0.11 if is_f else 0.07, 0.03, eye_c.z - (0.08 if is_f else -0.08)),
        "head_center": (0.0, eye_c.y - 0.04, eye_c.z - 0.01),
        "head_side": (0.105, 0.0, eye_c.z),
        "ears": (0.122, 0.01, eye_c.z - 0.01),
        "eyes": (0.042, eye_c.y - 0.038, eye_c.z),
        "eyebrows": (0.046, eye_c.y - 0.042, eye_c.z + 0.040),
        "nose_tip": (0.0, eye_c.y - 0.075, eye_c.z - 0.042),
        "mouth_smile": tuple(garment_info["lip_fs_c"]),
        "collar": (0.044, joints["neck_base"].y - 0.068, z_nb + 0.004),
        "shirt": chest_hit(0.0, _lerp(z_w, z_c, 0.30), front_chest_y - 0.008),
        "stripe_navy_right": navy_stripe_pt,
        "logo_vnuhcm": logo_pt,
        "stripe_sky_left": sky_stripe_pt,
        "sleeves": (sh_l.x + 0.055, sh_l.y, _lerp(sh_l.z, el_l.z, 0.44)),
        "hand": tuple(ha_l),
        "pants": (hip_l.x + 0.062, 0.0, _lerp(kn_l.z, hip_l.z, 0.55)),
        "pants_stripe": (ak_l.x + 0.058, ak_l.y, ak_l.z + 0.19),
        "shoes": (foot_cx + 0.052, foot_cy - 0.025, 0.048),
        "shoe_upper": (foot_cx + 0.050, foot_cy, 0.064),
        "shoe_midsole": (foot_cx + 0.054, foot_cy - 0.045, 0.016),
        "back_print_vnuhcm": (0.0, back_chest_y + 0.008, z_c + 0.035),
        "ruler_ground": (0.0, 0.0, 0.0),
        "ruler_chin": (0.0, 0.0, joints["chin"].z),
        "ruler_head_top": (0.0, 0.0, hmax.z),
    }
    return arm, all_meshes, landmarks, max_infl

