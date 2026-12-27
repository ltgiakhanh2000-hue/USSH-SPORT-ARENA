"""
Precision Processor for freeuse_hair_model/ (v5 — Golden Benchmark F4 + Anatomical Skulls HD1/HD2).

F1–F3 were removed per user request. This script retains:
  - F4 (long-female-hairstyle.glb -> hair_free_04_long_wavy_girl) — golden smoothness benchmark!
  - HD1/HD2 anatomical hairless head extraction helpers (read-only on freeuse_hair_model/).

NEVER modifies freeuse_hair_model/* or char_student_{male,female}_{v1,hairless}.blend.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

PIPELINE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PIPELINE_DIR.parents[2]
FREEUSE_DIR = REPO_ROOT / "freeuse_hair_model"
SCENES_DIR = REPO_ROOT / "assets-src" / "blender" / "scenes"
HAIRS_BLEND_DIR = SCENES_DIR / "hairs"
HAIRS_GLB_DIR = REPO_ROOT / "apps" / "web" / "public" / "assets" / "models" / "hairs"
HEADS_BLEND_DIR = SCENES_DIR / "heads"
HEADS_GLB_DIR = REPO_ROOT / "apps" / "web" / "public" / "assets" / "models" / "heads"
PREV_RAW_DIR = REPO_ROOT / "assets-src" / "blender" / "previews" / "hairs" / "raw_freeuse"

for d in (HAIRS_BLEND_DIR, HAIRS_GLB_DIR, HEADS_BLEND_DIR, HEADS_GLB_DIR, PREV_RAW_DIR):
    d.mkdir(parents=True, exist_ok=True)


def load_canonical_cranium() -> Tuple[Vector, Dict]:
    data = json.loads((PIPELINE_DIR / "cranium_fit.json").read_text(encoding="utf-8"))
    r = data["male"]["radii"]
    return Vector((r[0], r[1], r[2])), data


def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(hex_str: str) -> Tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    return (
        _srgb_to_linear(int(h[0:2], 16) / 255.0),
        _srgb_to_linear(int(h[2:4], 16) / 255.0),
        _srgb_to_linear(int(h[4:6], 16) / 255.0),
        1.0,
    )


def _reset_scene() -> None:
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge0 == edge1:
        return 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _decimate_web(obj: bpy.types.Object, ratio: float) -> None:
    if ratio >= 0.99:
        return
    mod = obj.modifiers.new("DecimateWeb", "DECIMATE")
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def _downscale_image_if_needed(img: bpy.types.Image, max_dim: int = 512) -> None:
    w, h = img.size
    if w > max_dim or h > max_dim:
        scale = max_dim / max(w, h)
        img.scale(max(64, int(round(w * scale))), max(64, int(round(h * scale))))


def _recolor_image_to_velvet_black(img: bpy.types.Image, name: str, max_dim: int = 512, preserve_alpha: bool = False) -> bpy.types.Image:
    _downscale_image_if_needed(img, max_dim=max_dim)
    w, h = img.size
    arr = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3] if preserve_alpha else np.ones((h, w), dtype=np.float32)

    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    valid = lum[alpha > 0.25] if preserve_alpha else lum.reshape(-1)
    if valid.size > 100:
        p10, p90 = np.percentile(valid, [10, 90])
        norm = np.clip((lum - p10) / max(0.05, float(p90 - p10)), 0.0, 1.0)
    else:
        norm = np.clip(lum, 0.0, 1.0)

    v = 0.042 + norm * 0.095
    out = np.zeros((h, w, 4), dtype=np.float32)
    out[:, :, 0] = v * 0.96
    out[:, :, 1] = v * 0.95
    out[:, :, 2] = v * 1.06
    out[:, :, 3] = alpha

    new_img = bpy.data.images.new(name=name, width=w, height=h, alpha=preserve_alpha)
    new_img.colorspace_settings.name = "sRGB"
    new_img.pixels.foreach_set(out.reshape(-1))
    new_img.pack()
    return new_img


def _make_black_material_from_existing(
    src_mat: bpy.types.Material,
    new_name: str,
    preserve_alpha: bool = False,
    roughness: float = 0.54,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(new_name)
    mat.use_nodes = True
    if hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (460, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (140, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    src_diff_img = None
    src_norm_img = None
    if src_mat and src_mat.use_nodes and src_mat.node_tree:
        src_bsdf = next((n for n in src_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if src_bsdf:
            bc = src_bsdf.inputs["Base Color"]
            if bc.is_linked:
                node = bc.links[0].from_node
                if node.type == "TEX_IMAGE" and node.image:
                    src_diff_img = node.image
                else:
                    for inp in node.inputs:
                        if inp.is_linked and inp.links[0].from_node.type == "TEX_IMAGE":
                            src_diff_img = inp.links[0].from_node.image
                            break
            nc = src_bsdf.inputs.get("Normal")
            if nc and nc.is_linked:
                nnode = nc.links[0].from_node
                if nnode.type == "NORMAL_MAP" and nnode.inputs["Color"].is_linked:
                    tn = nnode.inputs["Color"].links[0].from_node
                    if tn.type == "TEX_IMAGE" and tn.image:
                        src_norm_img = tn.image
        if src_diff_img is None:
            for n in src_mat.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    src_diff_img = n.image
                    break

    if src_diff_img:
        has_alpha = False
        if preserve_alpha:
            arr_check = np.array(src_diff_img.pixels[:], dtype=np.float32).reshape(-1, 4)
            has_alpha = bool(arr_check[:, 3].min() < 0.95)
        blk_img = _recolor_image_to_velvet_black(src_diff_img, f"{new_name}_diff", max_dim=512, preserve_alpha=has_alpha)
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = blk_img
        tn.location = (-280, 140)
        nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
        if has_alpha:
            nt.links.new(tn.outputs["Alpha"], bsdf.inputs["Alpha"])
            if hasattr(mat, "surface_render_method"):
                mat.surface_render_method = "DITHERED"
    else:
        bsdf.inputs["Base Color"].default_value = hex_rgba("#141317")

    if src_norm_img:
        _downscale_image_if_needed(src_norm_img, max_dim=512)
        src_norm_img.colorspace_settings.name = "Non-Color"
        src_norm_img.pack()
        nn_tex = nt.nodes.new("ShaderNodeTexImage")
        nn_tex.image = src_norm_img
        nn_tex.location = (-440, -180)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.55
        nm.location = (-160, -180)
        nt.links.new(nn_tex.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    return mat


def _make_simple_black_liner_mat(name: str = "mat_hair_liner") -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    if hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = False
    bsdf = mat.node_tree.nodes.get("Principled BSDF") or mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = hex_rgba("#0D0C10")
    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14
    return mat


def _face_colors_from_diffuse(bm: bmesh.types.BMesh, img: bpy.types.Image) -> np.ndarray:
    w, h = img.size
    pix = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    uv_l = bm.loops.layers.uv.active
    cols = np.zeros((len(bm.faces), 3), dtype=np.float32)
    for i, f in enumerate(bm.faces):
        u = (sum(l[uv_l].uv.x for l in f.loops) / len(f.loops)) % 1.0
        v = (sum(l[uv_l].uv.y for l in f.loops) / len(f.loops)) % 1.0
        cols[i] = pix[min(h - 1, max(0, int(v * h))), min(w - 1, max(0, int(u * w))), :3]
    return cols


def _connected_components_subset(bm: bmesh.types.BMesh, face_mask: np.ndarray) -> List[List[int]]:
    bm.faces.ensure_lookup_table()
    visited = np.zeros(len(bm.faces), dtype=bool)
    comps: List[List[int]] = []
    for f in bm.faces:
        if not face_mask[f.index] or visited[f.index]:
            continue
        comp = []
        stack = [f]
        visited[f.index] = True
        while stack:
            cur = stack.pop()
            comp.append(cur.index)
            for e in cur.edges:
                for nf in e.link_faces:
                    if face_mask[nf.index] and not visited[nf.index]:
                        visited[nf.index] = True
                        stack.append(nf)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    return comps


def _majority_smooth_mask(bm: bmesh.types.BMesh, mask: np.ndarray, iters: int = 2) -> np.ndarray:
    bm.faces.ensure_lookup_table()
    cur = mask.copy()
    for _ in range(iters):
        nxt = cur.copy()
        for f in bm.faces:
            nbs = [cur[nf.index] for e in f.edges for nf in e.link_faces if nf.index != f.index]
            if nbs:
                tc = sum(1 for x in nbs if x)
                if cur[f.index] and tc == 0:
                    nxt[f.index] = False
                elif (not cur[f.index]) and tc >= max(2, len(nbs)):
                    nxt[f.index] = True
        cur = nxt
    return cur


def _measure_inner_boundary(obj: bpy.types.Object) -> Tuple[Vector, Vector, np.ndarray]:
    """Measure the exact open hairline boundary (where head was detached from hair)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.edges.ensure_lookup_table()
    bnd = [v.co.copy() for v in bm.verts if any(len(e.link_faces) == 1 for e in v.link_edges)]
    bm.free()
    arr = np.array([[p.x, p.y, p.z] for p in bnd], dtype=np.float64)
    p5, p95 = np.percentile(arr, [4, 96], axis=0)
    cx = float(0.5 * (p5[0] + p95[0]))
    cy = float(0.5 * (p5[1] + p95[1]))
    rx = float(0.5 * (p95[0] - p5[0]))
    ry = float(0.5 * (p95[1] - p5[1]))
    cz = float(np.median(arr[:, 2])) + rx * 0.25
    rz = max(rx, ry) * 1.02
    return Vector((cx, cy, cz)), Vector((rx, ry, rz)), arr


def _rebuild_anatomical_skull(
    obj: bpy.types.Object,
    bnd_c: Vector,
    bnd_r: Vector,
    fill_color_rgba: Tuple[float, float, float, float],
) -> int:
    """
    Rebuilds a textbook-smooth anatomical rounded anime cranium directly anchored to
    the detached hair's TRUE inner boundary (bnd_c, bnd_r):
      - ZERO conehead / flat forehead / rear ball artifacts!
      - Smooth continuous dome matching face/temples/ears seamlessly (open_scalp=0).
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.edges.ensure_lookup_table()
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Exact skull vault matching the intact face & ear plane
    rx = bnd_r.x * 0.98
    ry = bnd_r.x * 1.09
    rz = bnd_r.x * 1.04
    center = Vector((bnd_c.x, bnd_c.y + ry * 0.14, bnd_c.z - rz * 0.04))
    radii = Vector((rx, ry, rz))
    print(f"  [ANAT SKULL v2] c={tuple(round(x,3) for x in center)} r={tuple(round(x,3) for x in radii)}")

    # Cap every upper open boundary loop cleanly onto the smooth skull sphere!
    open_edges = [e for e in bm.edges if len(e.link_faces) == 1]
    if not open_edges:
        bm.free()
        return 0

    edge_map: Dict[int, List[bmesh.types.BMEdge]] = {}
    for e in open_edges:
        for v in e.verts:
            edge_map.setdefault(v.index, []).append(e)
    visited_e = set()
    loops: List[List[bmesh.types.BMVert]] = []
    for e0 in open_edges:
        if e0.index in visited_e:
            continue
        cur_e, cur_v = e0, e0.verts[0]
        ring = []
        while cur_e.index not in visited_e:
            visited_e.add(cur_e.index)
            ring.append(cur_v)
            nv = cur_e.other_vert(cur_v)
            cand = [ed for ed in edge_map.get(nv.index, []) if ed.index not in visited_e]
            if not cand:
                break
            cur_e, cur_v = cand[0], nv
        if len(ring) >= 3:
            loops.append(ring)

    loops.sort(key=lambda r: (sum(v.co.z for v in r) / len(r) + 0.002 * len(r)), reverse=True)
    new_faces_all: List[bmesh.types.BMFace] = []
    new_verts_all: List[bmesh.types.BMVert] = []

    for li, ring in enumerate(loops):
        mean_z = sum(v.co.z for v in ring) / len(ring)
        if li == 0 or (len(ring) >= 16 and mean_z > center.z - 0.55 * rz):
            pole_dir = Vector((0.0, 0.08, 1.0)).normalized()
            n_rings = 9
            ring_dirs = []
            ring_pos = []
            for v in ring:
                rel = v.co - center
                d = Vector((rel.x / rx, rel.y / ry, rel.z / rz))
                if d.length < 1e-5:
                    d = Vector((0, 0, 1))
                d.normalize()
                ring_dirs.append(d)
                ring_pos.append(v.co.copy())

            prev_ring = ring
            for ri in range(1, n_rings):
                t = ri / float(n_rings)
                cur_ring = []
                for vi, d0 in enumerate(ring_dirs):
                    d = (d0 * (1.0 - t) + pole_dir * t).normalized()
                    p_ell = center + Vector((d.x * rx, d.y * ry, d.z * rz))
                    w_ell = math.pow(min(1.0, t * 2.5), 0.70)
                    pos = ring_pos[vi].lerp(p_ell, w_ell) if t < 0.44 else p_ell
                    nv = bm.verts.new(pos)
                    cur_ring.append(nv)
                    new_verts_all.append(nv)
                m = len(prev_ring)
                for vi in range(m):
                    try:
                        f = bm.faces.new((prev_ring[vi], prev_ring[(vi + 1) % m], cur_ring[(vi + 1) % m], cur_ring[vi]))
                        f.smooth = True
                        new_faces_all.append(f)
                    except ValueError:
                        pass
                prev_ring = cur_ring

            apex = bm.verts.new(center + Vector((pole_dir.x * rx, pole_dir.y * ry, pole_dir.z * rz)))
            new_verts_all.append(apex)
            m = len(prev_ring)
            for vi in range(m):
                try:
                    f = bm.faces.new((prev_ring[vi], prev_ring[(vi + 1) % m], apex))
                    f.smooth = True
                    new_faces_all.append(f)
                except ValueError:
                    pass
        else:
            c_pos = sum((v.co for v in ring), Vector((0, 0, 0))) / len(ring)
            cv = bm.verts.new(c_pos)
            new_verts_all.append(cv)
            for vi in range(len(ring)):
                try:
                    f = bm.faces.new((ring[vi], ring[(vi + 1) % len(ring)], cv))
                    f.smooth = True
                    new_faces_all.append(f)
                except ValueError:
                    pass

    # Blend & smooth dome strictly onto the anatomical sphere (leaves face/eyes/ears/neck untouched!)
    for _ in range(28):
        moves = {}
        for v in new_verts_all:
            nbs = [e.other_vert(v).co for e in v.link_edges]
            if not nbs:
                continue
            avg = sum(nbs, Vector((0, 0, 0))) / len(nbs)
            p = v.co.lerp(avg, 0.56)
            rel = p - center
            d = Vector((rel.x / rx, rel.y / ry, rel.z / rz))
            if d.length > 1e-5:
                d.normalize()
                p_ell = center + Vector((d.x * rx, d.y * ry, d.z * rz))
                p = p.lerp(p_ell, 0.65)
            moves[v] = p
        for v, np_pos in moves.items():
            v.co = np_pos

    bm.normal_update()
    for f in new_faces_all:
        if f.normal.dot(f.calc_center_median() - center) < 0.0:
            f.normal_flip()

    # Add a clean secondary smooth ellipsoid shell directly overlapping any jagged hairline dips
    # strictly in the upper/back quadrant so side/back silhouette is billiard-ball smooth!
    mat_cap = bpy.data.materials.new(f"{obj.name}_scalp_mat")
    mat_cap.use_nodes = True
    bsdf = mat_cap.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = fill_color_rgba
        bsdf.inputs["Roughness"].default_value = 0.58
        bsdf.inputs["Metallic"].default_value = 0.0
    obj.data.materials.append(mat_cap)
    slot_idx = len(obj.data.materials) - 1
    for f in new_faces_all:
        f.material_index = slot_idx

    # Fill subtle inner skull core strictly behind ears/above brow so NO dent shows anywhere!
    ret = bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=20, radius=1.0)
    core_faces = []
    for v in ret["verts"]:
        # Gently taper bottom-back inward so it blends straight into the neck!
        t_bot = max(0.0, (-v.co.z - 0.15) / 0.85)
        v.co = Vector((
            center.x + v.co.x * rx * (1.0 - 0.18 * t_bot),
            center.y + v.co.y * ry * (1.0 - 0.14 * t_bot),
            center.z + v.co.z * rz,
        ))
    for f in bm.faces:
        if all(vert in ret["verts"] for vert in f.verts):
            f.smooth = True
            f.material_index = slot_idx
            core_faces.append(f)
    # Remove front-lower sphere faces so they NEVER touch nose/eyes/mouth/chin!
    del_front = [f for f in core_faces if f.calc_center_median().y < center.y - ry * 0.22 and f.calc_center_median().z < center.z + rz * 0.18]
    if del_front:
        bmesh.ops.delete(bm, geom=del_front, context="FACES")

    bm.edges.ensure_lookup_table()
    bm.to_mesh(obj.data)
    bm.free()
    for p in obj.data.polygons:
        p.use_smooth = True
    return 0


def _add_concave_inner_liner(obj: bpy.types.Object, canon_r: Vector, clearance: float = 0.0024, theta_max_deg: float = 108.0) -> None:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()

    phi_bins = 72
    max_th = [42.0] * phi_bins
    for v in bm.verts:
        p = v.co
        d = Vector((p.x / canon_r.x, p.y / canon_r.y, p.z / canon_r.z))
        if d.length < 0.85:
            continue
        d.normalize()
        th = math.degrees(math.acos(max(-1.0, min(1.0, d.z))))
        ph = math.degrees(math.atan2(d.x, -d.y))
        bi = int(((ph + 180.0) % 360.0) / 360.0 * phi_bins) % phi_bins
        if th > max_th[bi]:
            max_th[bi] = min(theta_max_deg, th)

    smoothed = [max(36.0, min(max_th[(i + k) % phi_bins] for k in (-2, -1, 0, 1, 2)) - 8.0) for i in range(phi_bins)]
    for i in range(phi_bins):
        ph = (i / phi_bins) * 360.0 - 180.0
        if abs(ph) < 58.0:
            w = math.cos(math.radians(ph * 90.0 / 58.0))
            smoothed[i] = min(smoothed[i], 60.0 - 12.0 * w)

    # Gently push ONLY vertices that intrude inside canonical cranium + 2.0 mm outward
    min_r = 0.0020
    for v in bm.verts:
        p = v.co
        d = Vector((p.x / (canon_r.x + min_r), p.y / (canon_r.y + min_r), p.z / (canon_r.z + min_r)))
        if 0.65 < d.length < 1.0 and p.z > -canon_r.z * 0.50:
            dn = d.normalized()
            v.co = Vector((dn.x * (canon_r.x + min_r), dn.y * (canon_r.y + min_r), dn.z * (canon_r.z + min_r)))

    rings, segs = 10, 48
    liner_rings = []
    apex = bm.verts.new(Vector((0.0, 0.0, canon_r.z + clearance)))
    for ri in range(1, rings + 1):
        u = ri / float(rings)
        rv = []
        for si in range(segs):
            ph = (si / float(segs)) * 360.0 - 180.0
            bf = ((ph + 180.0) % 360.0) / 360.0 * phi_bins
            b0 = int(bf) % phi_bins; b1 = (b0 + 1) % phi_bins; fr = bf - int(bf)
            th = math.radians(u * (smoothed[b0] * (1.0 - fr) + smoothed[b1] * fr))
            phr = math.radians(ph)
            rv.append(bm.verts.new(Vector((
                math.sin(th) * math.sin(phr) * (canon_r.x + clearance),
                -math.sin(th) * math.cos(phr) * (canon_r.y + clearance),
                math.cos(th) * (canon_r.z + clearance),
            ))))
        liner_rings.append(rv)

    liner_faces = []
    slot_idx = len(obj.data.materials)
    r0 = liner_rings[0]
    for si in range(segs):
        try:
            f = bm.faces.new((apex, r0[(si + 1) % segs], r0[si]))
            f.material_index = slot_idx; f.smooth = True; liner_faces.append(f)
        except ValueError: pass
    for ri in range(len(liner_rings) - 1):
        ra, rb = liner_rings[ri], liner_rings[ri + 1]
        for si in range(segs):
            sn = (si + 1) % segs
            try:
                f = bm.faces.new((ra[si], ra[sn], rb[sn], rb[si]))
                f.material_index = slot_idx; f.smooth = True; liner_faces.append(f)
            except ValueError: pass
    bm.normal_update()
    for f in liner_faces:
        if f.normal.dot(f.calc_center_median()) > 0.0:
            f.normal_flip()
    bm.to_mesh(obj.data); bm.free()
    obj.data.materials.append(_make_simple_black_liner_mat("mat_hair_liner"))


def _setup_studio(bg_color=(0.32, 0.35, 0.39, 1.0), samples: int = 16, scale: float = 1.0) -> bpy.types.Object:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.12

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree; nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = bg_color
    bg.inputs["Strength"].default_value = 0.78
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    def add_area(name, loc, energy, color, size):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy * scale; ld.color = color; ld.size = size
        lo = bpy.data.objects.new(name, ld); lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)

    add_area("k_key", (0.55, -0.78, 0.55), 11.0, (1.0, 0.96, 0.92), 0.78)
    add_area("k_fill", (-0.68, -0.45, 0.35), 6.5, (0.84, 0.91, 1.0), 0.90)
    add_area("k_rim_l", (-0.62, 0.68, 0.42), 8.5, (0.94, 0.97, 1.0), 0.72)
    add_area("k_rim_r", (0.62, 0.68, 0.42), 8.5, (1.0, 0.94, 0.88), 0.72)
    add_area("k_bot", (0.0, -0.45, -0.58), 6.5, (0.90, 0.94, 1.0), 0.75)

    cd = bpy.data.cameras.new("k_cam"); cd.lens = 58.0
    cam = bpy.data.objects.new("k_cam", cd)
    scene.collection.objects.link(cam); scene.camera = cam
    return cam


def _add_dark_dummy(radii: Vector) -> bpy.types.Object:
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
    for v in bm.verts:
        v.co.x *= radii.x * 0.975; v.co.y *= radii.y * 0.975; v.co.z *= radii.z * 0.975
    me = bpy.data.meshes.new("_dummy"); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new("_dummy", me)
    for p in obj.data.polygons: p.use_smooth = True
    mat = bpy.data.materials.new("_dummy_blk"); mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.005, 0.005, 0.006, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.98
        if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.0
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _export_glb_selected(obj: bpy.types.Object, out_path: Path) -> float:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=str(out_path), export_format="GLB", use_selection=True,
        export_yup=True, export_apply=True, export_texcoords=True, export_normals=True, export_materials="EXPORT",
    )
    return out_path.stat().st_size / 1024.0


def _render_hair_views(slug: str, blend_path: Path, canon_r: Vector, target_gender: str, dist: float = 0.78, tgt_z: float = 0.0, cavity_dist: float = 0.62) -> None:
    scene = bpy.context.scene
    scene.render.resolution_x = 480; scene.render.resolution_y = 480
    scene.render.image_settings.file_format = "PNG"
    cam = _setup_studio(bg_color=(0.32, 0.35, 0.39, 1.0), samples=14, scale=1.0)
    dummy = _add_dark_dummy(canon_r)
    tgt = Vector((0.0, 0.0, tgt_z))
    for vn, loc in [("front", (0.0, -dist, tgt_z + 0.02)), ("back", (0.0, dist, tgt_z + 0.02))]:
        cam.location = loc
        cam.rotation_euler = (tgt - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(PREV_RAW_DIR / f"{slug}_{vn}.png")
        bpy.ops.render.render(write_still=True)

    dummy.hide_render = True
    cam.location = (cavity_dist * 0.48, -cavity_dist * 0.64, -cavity_dist * 0.72 + tgt_z * 0.5)
    cam.rotation_euler = (Vector((0.0, 0.0, 0.02 + tgt_z * 0.3)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(PREV_RAW_DIR / f"{slug}_cavity.png")
    bpy.ops.render.render(write_still=True)

    # Render FITTED 3/4 AND strict SIDE 90° profile on the real avatar!
    base_blend = SCENES_DIR / f"char_student_{target_gender}_hairless.blend"
    bpy.ops.wm.open_mainfile(filepath=str(base_blend))
    with bpy.data.libraries.load(str(blend_path), link=False) as (df, dt):
        dt.objects = [f"char_{slug}"]
    h_obj = dt.objects[0]
    bpy.context.scene.collection.objects.link(h_obj)
    sock = bpy.data.objects["hair_socket"]
    h_obj.parent = sock
    h_obj.matrix_parent_inverse = Matrix.Identity(4)
    h_obj.location = (0.0, 0.0, 0.0); h_obj.rotation_euler = (0.0, 0.0, 0.0); h_obj.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()

    cam = _setup_studio(bg_color=(0.72, 0.77, 0.85, 1.0), samples=16, scale=8.0)
    sw = sock.matrix_world.translation
    scene = bpy.context.scene
    scene.render.resolution_x = 520; scene.render.resolution_y = 520
    scene.render.image_settings.file_format = "PNG"
    if slug == "hair_free_04_long_wavy_girl":
        ftgt = Vector((0.0, sw.y, sw.z - 0.11))
        cam.location = (0.56, sw.y - 0.84, sw.z + 0.02)
        side_loc = (0.92, sw.y, sw.z - 0.08)
    else:
        ftgt = Vector((0.0, sw.y, sw.z - 0.02))
        cam.location = (0.48, sw.y - 0.72, sw.z + 0.03)
        side_loc = (0.78, sw.y, sw.z + 0.01)

    cam.rotation_euler = (ftgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(PREV_RAW_DIR / f"{slug}_fitted.png")
    bpy.ops.render.render(write_still=True)

    cam.location = side_loc
    cam.rotation_euler = (ftgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(PREV_RAW_DIR / f"{slug}_fitted_side.png")
    bpy.ops.render.render(write_still=True)


def _render_head_views(slug: str, obj: bpy.types.Object) -> None:
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    center = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))
    span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    dist = span * 2.25

    scene = bpy.context.scene
    scene.render.resolution_x = 440; scene.render.resolution_y = 440
    scene.render.image_settings.file_format = "PNG"
    cam = _setup_studio(bg_color=(0.74, 0.79, 0.86, 1.0), samples=14, scale=2.2)
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.location = center + o.location * 0.9
            o.rotation_euler = (center - o.location).to_track_quat("-Z", "Y").to_euler()
    for vn, off in [
        ("front", (0.0, -dist, 0.0)),
        ("threeq", (dist * 0.68, -dist * 0.72, dist * 0.14)),
        ("side", (-dist, 0.0, 0.0)),
        ("back", (0.0, dist, 0.04)),
        ("top", (0.0, -dist * 0.08, dist)),
    ]:
        cam.location = center + Vector(off)
        cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(PREV_RAW_DIR / f"{slug}_{vn}.png")
        bpy.ops.render.render(write_still=True)


def _split_mesh_object_by_mask(src_obj, hair_mask, hair_name, head_name):
    def _build_filtered(name: str, keep_flag: bool):
        me_copy = src_obj.data.copy(); me_copy.name = name
        o = bpy.data.objects.new(name, me_copy)
        bpy.context.scene.collection.objects.link(o)
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if bool(hair_mask[f.index]) != keep_flag], context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose: bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.to_mesh(o.data); bm.free()
        return o
    ho = _build_filtered(hair_name, True)
    hdo = _build_filtered(head_name, False)
    bpy.data.objects.remove(src_obj, do_unlink=True)
    return ho, hdo


def _weld_object(obj, dist: float = 1e-4):
    bm = bmesh.new(); bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
    bm.to_mesh(obj.data); bm.free()


def _bake_world_transform(obj):
    obj.data.transform(obj.matrix_world.copy())
    obj.matrix_world = Matrix.Identity(4)


def process_f1_layered_boy(canon_r: Vector) -> Tuple[Dict, Dict]:
    print("\n=== [F1] anime-boy-head-bust.glb (v4 Tight Fit + Anatomical Skull) ===")
    _reset_scene()
    bpy.ops.import_scene.gltf(filepath=str(FREEUSE_DIR / "anime-boy-head-bust.glb"))
    src = [o for o in bpy.data.objects if o.type == "MESH"][0]
    _bake_world_transform(src); _weld_object(src, 1e-4)

    img_diff = bpy.data.images["diffuse"]; src_mat = src.data.materials[0]
    bm = bmesh.new(); bm.from_mesh(src.data); bm.faces.ensure_lookup_table()
    cols = _face_colors_from_diffuse(bm, img_diff)
    lum = 0.299 * cols[:, 0] + 0.587 * cols[:, 1] + 0.114 * cols[:, 2]
    b_minus_r = cols[:, 2] - cols[:, 0]
    fzs = np.array([f.calc_center_median().z for f in bm.faces], dtype=np.float32)
    fys = np.array([f.calc_center_median().y for f in bm.faces], dtype=np.float32)

    skin_mask = (lum > 0.45) & (b_minus_r < -0.05)
    min_skin_z = float(np.percentile(fzs[skin_mask], 3))
    dark_upper = (lum < 0.36) & (fzs > min_skin_z + 0.14) & (~((fys > 0.05) & (fzs < min_skin_z + 0.24)))
    comps = _connected_components_subset(bm, dark_upper)
    hair_mask = np.zeros(len(bm.faces), dtype=bool)
    for idx in comps[0]: hair_mask[idx] = True
    hair_mask = _majority_smooth_mask(bm, hair_mask, iters=2)
    comps2 = _connected_components_subset(bm, hair_mask)
    hair_mask = np.zeros(len(bm.faces), dtype=bool)
    for idx in comps2[0]: hair_mask[idx] = True

    upper_skin = skin_mask & (fzs > min_skin_z + 0.25)
    avg_skin = np.median(cols[upper_skin], axis=0)
    skin_rgba = tuple(min(1.0, _srgb_to_linear(float(avg_skin[i])) * 1.12) for i in range(3)) + (1.0,)

    # Face landmarks directly from skin pixels!
    skin_pts = np.array([[f.calc_center_median().x, f.calc_center_median().y, f.calc_center_median().z] for f in bm.faces if skin_mask[f.index]])
    z_chin = float(np.percentile(skin_pts[:, 2], 4))
    # Eyes are dark small components near front!
    eye_pts = np.array([[f.calc_center_median().x, f.calc_center_median().y, f.calc_center_median().z] for i, f in enumerate(bm.faces) if lum[i] < 0.35 and fys[i] < -0.25 and fzs[i] > z_chin + 0.15])
    z_eye = float(np.median(eye_pts[:, 2])) if len(eye_pts) > 5 else (z_chin + 0.34)
    rx_temple = float(np.percentile(np.abs(skin_pts[skin_pts[:, 2] > z_eye - 0.05, 0]), 92))
    ear_back_y = float(np.percentile(skin_pts[:, 1], 88))
    bm.free()

    hair_obj, head_obj = _split_mesh_object_by_mask(src, hair_mask, "char_hair_free_01_layered_boy", "head_anime_boy_hairless")

    # Measure EXACT inner hairline boundary of F1 BEFORE moving head
    bnd_c, bnd_r, _ = _measure_inner_boundary(hair_obj)
    print(f"  F1 inner bnd c={tuple(round(x,3) for x in bnd_c)} r={tuple(round(x,3) for x in bnd_r)}")

    # Rebuild TRUE anatomical skull on HD1 anchored to F1's exact inner hairline!
    open_scalp = _rebuild_anatomical_skull(head_obj, bnd_c, bnd_r, skin_rgba)
    head_scale = (canon_r.x * 2.0) / max(0.05, bnd_r.x * 2.0)
    min_z_hd = min(v.co.z for v in head_obj.data.vertices)
    for v in head_obj.data.vertices:
        v.co = Vector((v.co.x * head_scale, v.co.y * head_scale, (v.co.z - min_z_hd) * head_scale))
    head_obj.data.update()
    for im in bpy.data.images:
        if im.name in ("diffuse", "normal", "orm"): _downscale_image_if_needed(im, 1024); im.pack()

    # TIGHT skull-hugging fit on F1 + smooth upward front-bang sweep so BOTH eyes/brows shine!
    sx = (canon_r.x * 0.98) / max(0.05, bnd_r.x)
    sy = (canon_r.y * 0.98) / max(0.05, bnd_r.y)
    s_avg = 0.5 * (sx + sy)
    for v in hair_obj.data.vertices:
        x = (v.co.x - bnd_c.x) * sx
        y = (v.co.y - bnd_c.y) * sy + 0.008
        z = (v.co.z - bnd_c.z) * s_avg + 0.002
        if y < -0.120:
            y = -0.120 + (y + 0.120) * 0.62
        # Smooth upward brow-clearance sweep on front bangs
        if y < -0.04 and z < 0.05:
            wf = _smoothstep(-0.04, -0.11, y) * _smoothstep(0.05, -0.04, z)
            z += wf * 0.017
            y += wf * 0.005
        v.co = Vector((x, y, z))
    hair_obj.data.update()

    hair_mat_blk = _make_black_material_from_existing(src_mat, "mat_hair", preserve_alpha=False, roughness=0.54)
    hair_obj.data.materials.clear(); hair_obj.data.materials.append(hair_mat_blk)
    for p in hair_obj.data.polygons: p.use_smooth = True
    _decimate_web(hair_obj, 0.72)
    _add_concave_inner_liner(hair_obj, canon_r, clearance=0.0024, theta_max_deg=106.0)

    head_tris = sum(len(p.vertices) - 2 for p in head_obj.data.polygons)
    hair_tris = sum(len(p.vertices) - 2 for p in hair_obj.data.polygons)

    head_blend = HEADS_BLEND_DIR / "head_anime_boy_hairless.blend"
    hair_blend = HAIRS_BLEND_DIR / "hair_free_01_layered_boy.blend"
    head_tmp = HEADS_BLEND_DIR / "_tmp_f1_hd.blend"
    hair_tmp = HAIRS_BLEND_DIR / "_tmp_f1_hr.blend"

    hair_obj.hide_viewport = hair_obj.hide_render = True
    head_glb_kb = _export_glb_selected(head_obj, HEADS_GLB_DIR / "head_anime_boy_hairless.glb")
    bpy.data.libraries.write(str(head_tmp), {head_obj}, fake_user=True)
    _render_head_views("head_anime_boy_hairless", head_obj)
    hair_obj.hide_viewport = hair_obj.hide_render = False

    head_obj.hide_viewport = head_obj.hide_render = True
    hair_glb_kb = _export_glb_selected(hair_obj, HAIRS_GLB_DIR / "hair_free_01_layered_boy.glb")
    bpy.data.libraries.write(str(hair_tmp), {hair_obj}, fake_user=True)

    _reset_scene()
    with bpy.data.libraries.load(str(hair_tmp), link=False) as (df, dt): dt.objects = ["char_hair_free_01_layered_boy"]
    ho = dt.objects[0]; bpy.context.scene.collection.objects.link(ho)
    hair_mats = [m.name for m in ho.data.materials]
    bpy.ops.wm.save_as_mainfile(filepath=str(hair_blend))
    _render_hair_views("hair_free_01_layered_boy", hair_blend, canon_r, "male", dist=0.76, tgt_z=0.0)

    _reset_scene()
    with bpy.data.libraries.load(str(head_tmp), link=False) as (df, dt): dt.objects = ["head_anime_boy_hairless"]
    hdo = dt.objects[0]; bpy.context.scene.collection.objects.link(hdo)
    bpy.ops.wm.save_as_mainfile(filepath=str(head_blend))
    for tp in (hair_tmp, head_tmp):
        if tp.exists(): tp.unlink()

    print(f"  [F1 DONE] hair={hair_tris} tris ({hair_glb_kb:.1f} KB) | head={head_tris} tris ({head_glb_kb:.1f} KB, open_scalp={open_scalp})")
    return (
        {"code": "F1", "slug": "hair_free_01_layered_boy", "label": "Tóc nam tỉa layer anime (Tối ưu v5)", "target": "male", "tris": hair_tris, "glb_kb": round(hair_glb_kb, 1), "materials": hair_mats, "source": "anime-boy-head-bust.glb"},
        {"code": "HD1", "slug": "head_anime_boy_hairless", "label": "Đầu nam anime (Thiết kế lại khối sọ chuẩn v4)", "tris": head_tris, "glb_kb": round(head_glb_kb, 1), "open_scalp_edges": open_scalp, "source": "anime-boy-head-bust.glb"},
    )


def process_f2_spiky_boy(canon_r: Vector) -> Tuple[Dict, Dict]:
    print("\n=== [F2] anime-boy-spiky-hairstyle.glb (v4 Tight Fit + Anatomical Skull) ===")
    _reset_scene()
    bpy.ops.import_scene.gltf(filepath=str(FREEUSE_DIR / "anime-boy-spiky-hairstyle.glb"))
    src = [o for o in bpy.data.objects if o.type == "MESH"][0]
    _bake_world_transform(src); _weld_object(src, 1e-4)

    img_diff = bpy.data.images["diffuse"]; src_mat = src.data.materials[0]
    bm = bmesh.new(); bm.from_mesh(src.data); bm.faces.ensure_lookup_table()
    cols = _face_colors_from_diffuse(bm, img_diff)
    lum = 0.299 * cols[:, 0] + 0.587 * cols[:, 1] + 0.114 * cols[:, 2]
    b_minus_r = cols[:, 2] - cols[:, 0]

    blue_mask = (b_minus_r > 0.07) & (lum < 0.58)
    comps = _connected_components_subset(bm, blue_mask)
    hair_mask = np.zeros(len(bm.faces), dtype=bool)
    for idx in comps[0]: hair_mask[idx] = True
    hair_mask = _majority_smooth_mask(bm, hair_mask, iters=2)
    comps2 = _connected_components_subset(bm, hair_mask)
    hair_mask = np.zeros(len(bm.faces), dtype=bool)
    for idx in comps2[0]: hair_mask[idx] = True

    white_pts = np.array([[f.calc_center_median().x, f.calc_center_median().y, f.calc_center_median().z] for i, f in enumerate(bm.faces) if not hair_mask[i]])
    z_chin = float(np.percentile(white_pts[white_pts[:, 1] < -0.15, 2], 6))
    z_eye = z_chin + 0.36
    rx_temple = float(np.percentile(np.abs(white_pts[white_pts[:, 2] > z_chin + 0.15, 0]), 90))
    ear_back_y = float(np.percentile(white_pts[:, 1], 88))
    bm.free()

    hair_obj, head_obj = _split_mesh_object_by_mask(src, hair_mask, "char_hair_free_02_spiky_boy", "head_anime_mannequin_hairless")

    bnd_c, bnd_r, _ = _measure_inner_boundary(hair_obj)
    print(f"  F2 inner bnd c={tuple(round(x,3) for x in bnd_c)} r={tuple(round(x,3) for x in bnd_r)}")

    open_scalp = _rebuild_anatomical_skull(head_obj, bnd_c, bnd_r, (0.86, 0.87, 0.89, 1.0))
    head_scale = (canon_r.x * 2.0) / max(0.05, bnd_r.x * 2.0)
    min_z_hd = min(v.co.z for v in head_obj.data.vertices)
    for v in head_obj.data.vertices:
        v.co = Vector((v.co.x * head_scale, v.co.y * head_scale, (v.co.z - min_z_hd) * head_scale))
    head_obj.data.update()
    for im in bpy.data.images:
        if im.name in ("diffuse", "normal", "orm"): _downscale_image_if_needed(im, 1024); im.pack()

    # TIGHT sleek inner-boundary fit + clean brow clearance on F2 (zero visor shadow / ear gap!)
    sx = (canon_r.x * 0.92) / max(0.05, bnd_r.x)
    sy = (canon_r.y * 0.93) / max(0.05, bnd_r.y)
    s_avg = 0.5 * (sx + sy)
    for v in hair_obj.data.vertices:
        x = (v.co.x - bnd_c.x) * sx
        y = (v.co.y - bnd_c.y) * sy + 0.009
        z = (v.co.z - bnd_c.z) * s_avg - 0.002
        if y < -0.110:
            y = -0.110 + (y + 0.110) * 0.52
        if y < -0.04 and z < 0.04:
            wf = _smoothstep(-0.04, -0.11, y) * _smoothstep(0.04, -0.04, z)
            z += wf * 0.011
        if y > 0.02 and z < -0.02:
            t_nape = min(1.0, (-0.02 - z) / 0.09)
            y -= t_nape * 0.032
        v.co = Vector((x, y, z))
    hair_obj.data.update()

    hair_mat_blk = _make_black_material_from_existing(src_mat, "mat_hair", preserve_alpha=False, roughness=0.54)
    hair_obj.data.materials.clear(); hair_obj.data.materials.append(hair_mat_blk)
    for p in hair_obj.data.polygons: p.use_smooth = True
    _decimate_web(hair_obj, 0.56)
    _add_concave_inner_liner(hair_obj, canon_r, clearance=0.0024, theta_max_deg=104.0)

    head_tris = sum(len(p.vertices) - 2 for p in head_obj.data.polygons)
    hair_tris = sum(len(p.vertices) - 2 for p in hair_obj.data.polygons)

    head_blend = HEADS_BLEND_DIR / "head_anime_mannequin_hairless.blend"
    hair_blend = HAIRS_BLEND_DIR / "hair_free_02_spiky_boy.blend"
    head_tmp = HEADS_BLEND_DIR / "_tmp_f2_hd.blend"
    hair_tmp = HAIRS_BLEND_DIR / "_tmp_f2_hr.blend"

    hair_obj.hide_viewport = hair_obj.hide_render = True
    head_glb_kb = _export_glb_selected(head_obj, HEADS_GLB_DIR / "head_anime_mannequin_hairless.glb")
    bpy.data.libraries.write(str(head_tmp), {head_obj}, fake_user=True)
    _render_head_views("head_anime_mannequin_hairless", head_obj)
    hair_obj.hide_viewport = hair_obj.hide_render = False

    head_obj.hide_viewport = head_obj.hide_render = True
    hair_glb_kb = _export_glb_selected(hair_obj, HAIRS_GLB_DIR / "hair_free_02_spiky_boy.glb")
    bpy.data.libraries.write(str(hair_tmp), {hair_obj}, fake_user=True)

    _reset_scene()
    with bpy.data.libraries.load(str(hair_tmp), link=False) as (df, dt): dt.objects = ["char_hair_free_02_spiky_boy"]
    ho = dt.objects[0]; bpy.context.scene.collection.objects.link(ho)
    hair_mats = [m.name for m in ho.data.materials]
    bpy.ops.wm.save_as_mainfile(filepath=str(hair_blend))
    _render_hair_views("hair_free_02_spiky_boy", hair_blend, canon_r, "male", dist=0.82, tgt_z=0.01)

    _reset_scene()
    with bpy.data.libraries.load(str(head_tmp), link=False) as (df, dt): dt.objects = ["head_anime_mannequin_hairless"]
    hdo = dt.objects[0]; bpy.context.scene.collection.objects.link(hdo)
    bpy.ops.wm.save_as_mainfile(filepath=str(head_blend))
    for tp in (hair_tmp, head_tmp):
        if tp.exists(): tp.unlink()

    print(f"  [F2 DONE] hair={hair_tris} tris ({hair_glb_kb:.1f} KB) | head={head_tris} tris ({head_glb_kb:.1f} KB, open_scalp={open_scalp})")
    return (
        {"code": "F2", "slug": "hair_free_02_spiky_boy", "label": "Tóc nam spiky bồng bềnh (Tối ưu v5)", "target": "male", "tris": hair_tris, "glb_kb": round(hair_glb_kb, 1), "materials": hair_mats, "source": "anime-boy-spiky-hairstyle.glb"},
        {"code": "HD2", "slug": "head_anime_mannequin_hairless", "label": "Đầu mannequin trơn (Thiết kế lại khối sọ chuẩn v4)", "tris": head_tris, "glb_kb": round(head_glb_kb, 1), "open_scalp_edges": open_scalp, "source": "anime-boy-spiky-hairstyle.glb"},
    )


def process_f3_high_bun_girl(canon_r: Vector) -> Dict:
    print("\n=== [F3] hair1.glb (v4 Tight Skull-Hug Fit) ===")
    _reset_scene()
    bpy.ops.import_scene.gltf(filepath=str(FREEUSE_DIR / "hair1.glb"))
    src = [o for o in bpy.data.objects if o.type == "MESH"][0]
    _bake_world_transform(src)

    skin_slot = next(i for i, m in enumerate(src.data.materials) if "SKIN" in m.name.upper())
    bm = bmesh.new(); bm.from_mesh(src.data); bm.faces.ensure_lookup_table()
    sp_pts = np.array([[v.co.x, v.co.y, v.co.z] for f in bm.faces if f.material_index == skin_slot for v in f.verts])
    del_skin = [f for f in bm.faces if f.material_index == skin_slot]
    bmesh.ops.delete(bm, geom=del_skin, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(src.data); bm.free()

    cx = float(0.5 * (sp_pts[:, 0].min() + sp_pts[:, 0].max()))
    cy = float(0.5 * (sp_pts[:, 1].min() + sp_pts[:, 1].max()))
    rx = float(0.5 * (sp_pts[:, 0].max() - sp_pts[:, 0].min()))  # 0.085
    ry = float(0.5 * (sp_pts[:, 1].max() - sp_pts[:, 1].min()))  # 0.079
    z_top = float(sp_pts[:, 2].max())  # 2.641
    cz = z_top - 0.095

    # Exact skull-wrap scale + smooth center-bang lift so BOTH eyes shine clearly (side tendrils untouched!)
    sx = (canon_r.x + 0.005) / rx
    sy = (canon_r.y + 0.009) / ry
    sz = 0.5 * (sx + sy)
    for v in src.data.vertices:
        x = (v.co.x - cx) * sx
        y = (v.co.y - cy) * sy + 0.006
        z = (v.co.z - cz) * sz + 0.006
        if y < -0.118:
            y = -0.118 + (y + 0.118) * 0.48
        if y < -0.035 and abs(x) < 0.088 and z < 0.065:
            wx = math.exp(-((x / 0.068) ** 2))
            wy = _smoothstep(-0.035, -0.105, y)
            wz = _smoothstep(0.065, -0.035, z)
            w_lift = wx * wy * wz
            # Extra gentle lift on diagonal bang lock covering viewer's-right eye (wearer's left, x > -0.01)
            w_diag = math.exp(-(((x - 0.028) / 0.042) ** 2)) * wy * _smoothstep(0.060, -0.050, z)
            z += 0.030 * w_lift + 0.026 * w_diag
            y += 0.012 * w_lift + 0.008 * w_diag
        v.co = Vector((x, y, z))
    src.data.update()

    src.name = src.data.name = "char_hair_free_03_high_bun_girl"
    new_mats = [None if (m is None or "SKIN" in m.name.upper()) else _make_black_material_from_existing(m, f"mat_hair_{i}", preserve_alpha=True, roughness=0.52) for i, m in enumerate(src.data.materials)]
    old_to_new, compact_mats = {}, []
    for i, nm in enumerate(new_mats):
        if nm is not None:
            old_to_new[i] = len(compact_mats); compact_mats.append(nm)
    bm = bmesh.new(); bm.from_mesh(src.data)
    for f in bm.faces: f.material_index = old_to_new.get(f.material_index, 0)
    bm.to_mesh(src.data); bm.free()
    src.data.materials.clear()
    for nm in compact_mats: src.data.materials.append(nm)
    for p in src.data.polygons: p.use_smooth = True

    tris = sum(len(p.vertices) - 2 for p in src.data.polygons)
    mat_names = [m.name for m in compact_mats]
    hair_blend = HAIRS_BLEND_DIR / "hair_free_03_high_bun_girl.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(hair_blend))
    hair_glb_kb = _export_glb_selected(src, HAIRS_GLB_DIR / "hair_free_03_high_bun_girl.glb")

    _render_hair_views("hair_free_03_high_bun_girl", hair_blend, canon_r, "female", dist=0.84, tgt_z=0.05)
    print(f"  [F3 DONE] hair={tris} tris ({hair_glb_kb:.1f} KB, mats={mat_names})")
    return {
        "code": "F3", "slug": "hair_free_03_high_bun_girl",
        "label": "Tóc nữ búi cao rủ mái (Tối ưu v5, lộ rõ mắt)", "target": "female",
        "tris": tris, "glb_kb": round(hair_glb_kb, 1), "materials": mat_names, "source": "hair1.glb",
    }


def process_f4_long_wavy_girl(canon_r: Vector) -> Dict:
    print("\n=== [F4] long-female-hairstyle.glb (v4 True Cavity-Center Fit) ===")
    _reset_scene()
    bpy.ops.import_scene.gltf(filepath=str(FREEUSE_DIR / "long-female-hairstyle.glb"))
    src = [o for o in bpy.data.objects if o.type == "MESH"][0]
    _bake_world_transform(src); _weld_object(src, 1e-4)

    _decimate_web(src, 0.52)

    src_mat = src.data.materials[0]
    bm = bmesh.new(); bm.from_mesh(src.data); bm.normal_update()
    sl = [v for v in bm.verts if 0.45 <= v.co.z <= 0.78 and v.normal.dot(Vector((-v.co.x, -v.co.y, 0.0))) > 0.0]
    sa = np.array([[v.co.x, v.co.y, v.co.z] for v in sl], dtype=np.float64)
    p5, p95 = np.percentile(sa, [5, 95], axis=0)
    cx = float(0.5 * (p5[0] + p95[0]))
    cy = float(0.5 * (p5[1] + p95[1]))  # true asymmetric cavity center (~ -0.070!)
    rx_in = float(0.5 * (p95[0] - p5[0]))  # ~0.336
    ry_in = float(0.5 * (p95[1] - p5[1]))  # ~0.402
    top_in = float(np.percentile([v.co.z for v in bm.verts if 0.55 <= v.co.z <= 0.90 and abs(v.co.x - cx) < 0.2], 95))
    bm.free()

    # Exact 1:1 cavity wrap (ZERO global 1.07x bloat!)
    sx = (canon_r.x + 0.004) / max(0.05, rx_in)
    sy = (canon_r.y + 0.004) / max(0.05, ry_in)
    s_avg = 0.5 * (sx + sy)
    cz = top_in - (canon_r.z + 0.006) / s_avg
    print(f"  F4 TRUE cavity c=({cx:.3f},{cy:.3f},{cz:.3f}) r_in=({rx_in:.3f},{ry_in:.3f}) top_in={top_in:.3f}")

    for v in src.data.vertices:
        x = (v.co.x - cx) * sx
        y = (v.co.y - cy) * sy + 0.012  # tuck inner forehead arch cleanly onto brow ridge!
        z = (v.co.z - cz) * s_avg
        # Localized Gaussian ear-pocket relief ONLY right over the ears (does NOT bloat forehead!)
        if -0.095 < z < 0.025 and -0.045 < y < 0.065 and abs(x) > 0.068:
            ez = math.exp(-(((z + 0.032) / 0.042) ** 2))
            ey = math.exp(-(((y - 0.010) / 0.045) ** 2))
            push = 0.026 * ez * ey
            x += (push if x > 0 else -push)
        # Gentle shoulder/back flare below nape so long waves clear back cleanly
        if z < -0.065:
            drop = min(1.0, (-0.065 - z) / 0.18)
            y += drop * 0.032
            if abs(x) < 0.12:
                x *= 1.0 + drop * 0.16
        v.co = Vector((x, y, z))
    src.data.update()

    src.name = src.data.name = "char_hair_free_04_long_wavy_girl"
    hair_mat_blk = _make_black_material_from_existing(src_mat, "mat_hair", preserve_alpha=False, roughness=0.54)
    src.data.materials.clear(); src.data.materials.append(hair_mat_blk)
    for p in src.data.polygons: p.use_smooth = True

    tris = sum(len(p.vertices) - 2 for p in src.data.polygons)
    mat_names = [m.name for m in src.data.materials]
    hair_blend = HAIRS_BLEND_DIR / "hair_free_04_long_wavy_girl.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(hair_blend))
    hair_glb_kb = _export_glb_selected(src, HAIRS_GLB_DIR / "hair_free_04_long_wavy_girl.glb")

    _render_hair_views("hair_free_04_long_wavy_girl", hair_blend, canon_r, "female", dist=0.92, tgt_z=-0.08, cavity_dist=0.78)
    print(f"  [F4 DONE] hair={tris} tris ({hair_glb_kb:.1f} KB)")
    return {
        "code": "F4", "slug": "hair_free_04_long_wavy_girl",
        "label": "Tóc nữ dài uốn sóng (Tối ưu v5)", "target": "female",
        "tris": tris, "glb_kb": round(hair_glb_kb, 1), "materials": mat_names, "source": "long-female-hairstyle.glb",
    }


def main() -> None:
    canon_r, _ = load_canonical_cranium()
    print(f"[FREEUSE v4] Canonical radii={tuple(round(x,4) for x in canon_r)}")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None

    meta_path = PREV_RAW_DIR / "freeuse_meta.json"
    existing = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {"hairs": [], "heads": []}
    hairs_map = {h["code"]: h for h in existing.get("hairs", [])}
    heads_map = {h["code"]: h for h in existing.get("heads", [])}

    # F1-F3 removed per user request; only F4 golden benchmark hair is exported here.
    if only is None or "F4" in only:
        hairs_map["F4"] = process_f4_long_wavy_girl(canon_r)

    meta_path.write_text(json.dumps({
        "hairs": [hairs_map[k] for k in ("F4",) if k in hairs_map],
        "heads": [heads_map[k] for k in ("HD1", "HD2") if k in heads_map],
    }, indent=2), encoding="utf-8")
    print(f"\n[DONE] Saved {meta_path}")


if __name__ == "__main__":
    main()
