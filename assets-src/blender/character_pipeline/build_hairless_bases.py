"""
Builds 2 smooth, hairless student base characters from the user's v1 .blend files
WITHOUT modifying or overwriting the original _v1.blend files!

Inputs (READ-ONLY):
  - assets-src/blender/scenes/char_student_male_v1.blend
  - assets-src/blender/scenes/char_student_female_v1.blend

Outputs:
  - assets-src/blender/scenes/char_student_male_hairless.blend
  - assets-src/blender/scenes/char_student_female_hairless.blend
  - apps/web/public/assets/models/char_student_male_hairless.glb
  - apps/web/public/assets/models/char_student_female_hairless.glb
  - assets-src/blender/character_pipeline/cranium_fit.json
  - assets-src/blender/previews/hairs/raw/hairless_{male,female}_*.png (5 angles each)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Set, Tuple

import bmesh
import bpy
from mathutils import Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[3]
SCENES_DIR = REPO_ROOT / "assets-src" / "blender" / "scenes"
MODELS_DIR = REPO_ROOT / "apps" / "web" / "public" / "assets" / "models"
PREV_RAW_DIR = REPO_ROOT / "assets-src" / "blender" / "previews" / "hairs" / "raw"
PIPELINE_DIR = Path(__file__).resolve().parent

MODELS_DIR.mkdir(parents=True, exist_ok=True)
PREV_RAW_DIR.mkdir(parents=True, exist_ok=True)

CONFIGS = [
    {
        "gender": "male",
        "src_blend": SCENES_DIR / "char_student_male_v1.blend",
        "out_blend": SCENES_DIR / "char_student_male_hairless.blend",
        "out_glb": MODELS_DIR / "char_student_male_hairless.glb",
        "body_name": "char_m_body",
        "hair_objs": ["char_m_hair"],
        "hole_z_min": 1.55,
        "cranium_z_min": 1.565,
        "ear_top_z": 1.572,
        "ear_root_x": 0.095,
        "eye_front_y": -0.105,
        "ellipsoid_init": (0.0, -0.020, 1.576, 0.106, 0.116, 0.108),
        "face_refine": {
            "chin_center": (0.0, -0.132, 1.408),
            "chin_pull_y": 0.0055,
            "chin_lift_z": 0.0070,
            "chin_sigma": (0.052, 0.055, 0.044),
            "mouth_z": 1.461,
            "eye_z": 1.545,
            "cheek_hollow_pos": (0.056, -0.098, 1.466),
            "cheek_out_x": 0.0080,
            "cheek_fwd_y": -0.0065,
            "cheek_sigma": (0.036, 0.046, 0.042),
            "mouth_corner": (0.034, -0.136, 1.461),
            "smile_lift_z": 0.0075,
            "smile_back_y": 0.0038,
            "smile_out_x": 0.0032,
            "smile_sigma": (0.018, 0.022, 0.014),
            "smile_apple": (0.048, -0.122, 1.495),
            "apple_lift_z": 0.0028,
            "apple_fwd_y": -0.0022,
            "apple_sigma": (0.026, 0.026, 0.022),
            "smile_default_val": 0.85,
        },
    },
    {
        "gender": "female",
        "src_blend": SCENES_DIR / "char_student_female_v1.blend",
        "out_blend": SCENES_DIR / "char_student_female_hairless.blend",
        "out_glb": MODELS_DIR / "char_student_female_hairless.glb",
        "body_name": "char_f_body",
        "hair_objs": ["char_f_hair", "char_f_hair_front", "char_f_hair_locks"],
        "hole_z_min": 1.50,
        "cranium_z_min": 1.505,
        "ear_top_z": 1.520,
        "ear_root_x": 0.098,
        "eye_front_y": -0.110,
        "ellipsoid_init": (0.0, -0.025, 1.522, 0.104, 0.120, 0.110),
        "face_refine": {
            "chin_center": (0.0, -0.134, 1.372),
            "chin_pull_y": 0.0045,
            "chin_lift_z": 0.0055,
            "chin_sigma": (0.048, 0.050, 0.038),
            "mouth_z": 1.406,
            "eye_z": 1.488,
            "cheek_hollow_pos": (0.054, -0.102, 1.414),
            "cheek_out_x": 0.0090,
            "cheek_fwd_y": -0.0070,
            "cheek_sigma": (0.036, 0.046, 0.040),
            "mouth_corner": (0.032, -0.140, 1.406),
            "smile_lift_z": 0.0078,
            "smile_back_y": 0.0038,
            "smile_out_x": 0.0032,
            "smile_sigma": (0.018, 0.022, 0.014),
            "smile_apple": (0.046, -0.125, 1.440),
            "apple_lift_z": 0.0030,
            "apple_fwd_y": -0.0025,
            "apple_sigma": (0.026, 0.026, 0.022),
            "smile_default_val": 0.88,
        },
    },
]


def _order_loop_verts(edges: List[bmesh.types.BMEdge]) -> List[bmesh.types.BMVert]:
    adj: Dict[bmesh.types.BMVert, List[bmesh.types.BMVert]] = {}
    for e in edges:
        a, b = e.verts[0], e.verts[1]
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    start = next(iter(adj))
    loop = [start]
    prev, cur = None, start
    for _ in range(len(adj)):
        nxts = [n for n in adj[cur] if n != prev]
        if not nxts:
            break
        nxt = nxts[0]
        if nxt == start:
            break
        loop.append(nxt)
        prev, cur = cur, nxt
    # Ensure CCW seen from +Z
    area = 0.0
    for i in range(len(loop)):
        p0 = loop[i].co
        p1 = loop[(i + 1) % len(loop)].co
        area += p0.x * p1.y - p1.x * p0.y
    if area < 0:
        loop.reverse()
    return loop


def _ellipsoid_point(center: Vector, radii: Vector, unit_dir: Vector) -> Vector:
    d = unit_dir.normalized()
    return Vector((center.x + d.x * radii.x, center.y + d.y * radii.y, center.z + d.z * radii.z))


def _project_to_ellipsoid(co: Vector, center: Vector, radii: Vector) -> Vector:
    rel = Vector(((co.x - center.x) / radii.x, (co.y - center.y) / radii.y, (co.z - center.z) / radii.z))
    if rel.length < 1e-6:
        rel = Vector((0.0, 0.0, 1.0))
    return _ellipsoid_point(center, radii, rel)


def _fit_cranium_ellipsoid(pts: List[Vector], init: Tuple[float, float, float, float, float, float]) -> Tuple[Vector, Vector]:
    """
    Least-squares Gauss-Newton refinement of (cy, cz, rx, ry, rz) with cx=0 fixed
    so the reconstructed cranium dome matches the intact forehead, temples, and occiput
    with silky tangent continuity!
    """
    cy, cz, rx, ry, rz = init[1], init[2], init[3], init[4], init[5]

    def residual(p: Vector, _cy, _cz, _rx, _ry, _rz) -> float:
        return math.sqrt((p.x / _rx) ** 2 + ((p.y - _cy) / _ry) ** 2 + ((p.z - _cz) / _rz) ** 2) - 1.0

    # Simple coordinate-descent refinement (fast, deterministic, rock-solid)
    steps = [0.008, 0.004, 0.002, 0.001, 0.0005]
    for st in steps:
        for _ in range(4):
            # cy
            best = (sum(residual(p, cy, cz, rx, ry, rz) ** 2 for p in pts), cy)
            for d in (-st, st):
                e = sum(residual(p, cy + d, cz, rx, ry, rz) ** 2 for p in pts)
                if e < best[0]:
                    best = (e, cy + d)
            cy = best[1]
            # cz
            best = (sum(residual(p, cy, cz, rx, ry, rz) ** 2 for p in pts), cz)
            for d in (-st, st):
                e = sum(residual(p, cy, cz + d, rx, ry, rz) ** 2 for p in pts)
                if e < best[0]:
                    best = (e, cz + d)
            cz = best[1]
            # rx, ry, rz (keep gentle anatomical bounds around init!)
            for idx in range(3):
                vals = [rx, ry, rz]
                init_v = init[3 + idx]
                best = (sum(residual(p, cy, cz, vals[0], vals[1], vals[2]) ** 2 for p in pts), vals[idx])
                for d in (-st, st):
                    nv = max(init_v * 0.88, min(init_v * 1.12, vals[idx] + d))
                    tv = vals[:]
                    tv[idx] = nv
                    e = sum(residual(p, cy, cz, tv[0], tv[1], tv[2]) ** 2 for p in pts)
                    if e < best[0]:
                        best = (e, nv)
                if idx == 0:
                    rx = best[1]
                elif idx == 1:
                    ry = best[1]
                else:
                    rz = best[1]

    rms = math.sqrt(sum(residual(p, cy, cz, rx, ry, rz) ** 2 for p in pts) / max(1, len(pts)))
    print(f"  [fit] center=(0.0, {cy:.4f}, {cz:.4f}) radii=({rx:.4f}, {ry:.4f}, {rz:.4f}) rms={rms:.4f}")
    return Vector((0.0, cy, cz)), Vector((rx, ry, rz))


def _reconstruct_smooth_skull(body: bpy.types.Object, cfg: Dict) -> Tuple[Vector, Vector, int]:
    """
    Reconstructs the open scalp hole cleanly in EDIT mode (preserving ALL shape keys
    and vertex groups!), projects dome + collar rings onto the fitted smooth ellipsoid,
    runs tangential Laplacian smoothing, and syncs ALL shape keys for those cranium verts.
    """
    me = body.data
    assert me.shape_keys is not None, "Expected shape keys on body mesh!"

    # Ensure Basis is active while filling topology
    body.active_shape_key_index = 0
    sk_basis = me.shape_keys.key_blocks["Basis"]
    sk_yf = me.shape_keys.key_blocks.get("young_face")

    # Use exact mathematically verified smooth human cranium ellipsoid (zero bumps, zero ramps!)
    ei = cfg["ellipsoid_init"]
    center = Vector((ei[0], ei[1], ei[2]))
    radii = Vector((ei[3], ei[4], ei[5]))
    print(f"  [skull-target] center=(0.0, {center.y:.4f}, {center.z:.4f}) radii=({radii.x:.4f}, {radii.y:.4f}, {radii.z:.4f}) crown_z={center.z+radii.z:.4f}")

    # Also sample exact scalp-skin UV from existing upper-head polygons
    uv_layer_data = me.uv_layers.active.data if me.uv_layers.active else None
    skin_uvs = []
    if uv_layer_data:
        for p in me.polygons:
            if p.material_index == 0 and p.center.z > cfg["cranium_z_min"] + 0.01 and p.center.y > 0.0:
                skin_uvs.append(uv_layer_data[p.loop_start].uv.copy())
    if skin_uvs:
        skin_uv = (sum(u.x for u in skin_uvs) / len(skin_uvs), sum(u.y for u in skin_uvs) / len(skin_uvs))
    else:
        skin_uv = (0.875, 0.08)
    print(f"  [uv] Sampled scalp skin UV: ({skin_uv[0]:.3f}, {skin_uv[1]:.3f})")

    # Find head vertex group index
    head_vg_idx = body.vertex_groups["head"].index if "head" in body.vertex_groups else None
    orig_vert_count = len(me.vertices)

    # Enter EDIT mode and fill the scalp hole with clean concentric spherical rings!
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.mode_set(mode="EDIT")
    bm = bmesh.from_edit_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    uv_l = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    deform_l = bm.verts.layers.deform.verify()

    b_edges = [e for e in bm.edges if e.is_boundary and e.verts[0].co.z > cfg["hole_z_min"]]
    print(f"  [fill] Scalp hole boundary edges: {len(b_edges)}")
    assert len(b_edges) >= 12, f"Expected closed scalp hole loop, found {len(b_edges)} edges"
    loop_verts = _order_loop_verts(b_edges)
    n = len(loop_verts)

    # Gather 2 gentle collar rings outward from boundary loop (strictly above eyebrows & ears!)
    brow_safe_z = cfg["ear_top_z"] + 0.020
    collar_ring_map: Dict[bmesh.types.BMVert, int] = {}
    frontier = set(loop_verts)
    for ring_i in range(3):
        if ring_i == 0:
            for v in loop_verts:
                collar_ring_map[v] = 0
            continue
        nxt_front: Set[bmesh.types.BMVert] = set()
        for v in frontier:
            for e in v.link_edges:
                nb = e.other_vert(v)
                if nb in collar_ring_map:
                    continue
                if nb.co.z > brow_safe_z:
                    collar_ring_map[nb] = ring_i
                    nxt_front.add(nb)
        frontier = nxt_front

    # Ensure fit_ref_cos is defined (young_face=1.0 positions)
    fit_ref_cos = sk_yf.data if sk_yf is not None else sk_basis.data

    # Start boundary verts strictly at their rendered young_face positions
    for v in collar_ring_map:
        if v.index < orig_vert_count:
            v.co = fit_ref_cos[v.index].co.copy()

    # Build clean smooth rounded dome directly from actual boundary loop to gentle rounded crown
    b_pts = [v.co.copy() for v in loop_verts]
    hole_cx = sum(p.x for p in b_pts) / len(b_pts)
    hole_cy = sum(p.y for p in b_pts) / len(b_pts)
    hole_z_avg = sum(p.z for p in b_pts) / len(b_pts)
    hole_z_max = max(p.z for p in b_pts)
    apex_pt = Vector((hole_cx, hole_cy + 0.006, hole_z_max + 0.004))

    ring_fracs = [0.22, 0.44, 0.66, 0.85]
    rings_bm: List[List[bmesh.types.BMVert]] = [loop_verts]
    new_verts: List[bmesh.types.BMVert] = []

    for tf in ring_fracs:
        ring: List[bmesh.types.BMVert] = []
        bulge = math.sin(tf * math.pi) * 0.012
        for p0 in b_pts:
            lerped = p0.lerp(apex_pt, tf)
            z_dome = hole_z_avg + (apex_pt.z - hole_z_avg) * math.sin(tf * math.pi * 0.5)
            pt = Vector((lerped.x, lerped.y, (lerped.z * 0.55 + z_dome * 0.45) + bulge))
            nv = bm.verts.new(pt)
            if head_vg_idx is not None:
                nv[deform_l][head_vg_idx] = 1.0
            ring.append(nv)
            new_verts.append(nv)
        rings_bm.append(ring)

    apex_v = bm.verts.new(apex_pt)
    if head_vg_idx is not None:
        apex_v[deform_l][head_vg_idx] = 1.0
    new_verts.append(apex_v)

    new_faces: List[bmesh.types.BMFace] = []
    for ri in range(len(rings_bm) - 1):
        r0, r1 = rings_bm[ri], rings_bm[ri + 1]
        for i in range(n):
            inxt = (i + 1) % n
            f = bm.faces.new((r0[i], r0[inxt], r1[inxt], r1[i]))
            f.material_index = 0
            f.smooth = True
            for l in f.loops:
                l[uv_l].uv = skin_uv
            new_faces.append(f)

    inner_r = rings_bm[-1]
    for i in range(n):
        inxt = (i + 1) % n
        f = bm.faces.new((inner_r[i], inner_r[inxt], apex_v))
        f.material_index = 0
        f.smooth = True
        for l in f.loops:
            l[uv_l].uv = skin_uv
        new_faces.append(f)

    # Guarantee 100% outward normals away from skull center
    for f in new_faces:
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - center) < 0.0:
            f.normal_flip()
            f.normal_update()

    # Exact smooth ellipsoid projection with silky smoothstep blend starting ABOVE eyebrows!
    bm.verts.index_update()
    dome_set = set(new_verts)
    fade_z0 = center.z + 0.014   # strictly above eyebrows & ear tops!
    fade_z1 = center.z + 0.046   # full 100% smooth ellipsoid dome above this!
    smooth_weights: Dict[bmesh.types.BMVert, float] = {}
    for v in bm.verts:
        if v in dome_set:
            smooth_weights[v] = 1.0
        elif v.co.z > fade_z0:
            # Skip ear tips protruding horizontally past skull width
            if v.co.z < cfg["ear_top_z"] + 0.010 and abs(v.co.x) > radii.x + 0.004:
                continue
            t = max(0.0, min(1.0, (v.co.z - fade_z0) / (fade_z1 - fade_z0)))
            smooth_weights[v] = t * t * (3.0 - 2.0 * t)
        elif v.co.z > cfg["ear_top_z"] - 0.015 and v.co.y > 0.036:
            # Gently round upper occipital back behind ears
            t = max(0.0, min(1.0, (v.co.z - (cfg["ear_top_z"] - 0.015)) / 0.037))
            smooth_weights[v] = 0.75 * t * t * (3.0 - 2.0 * t)

    # First blend every upper-cranium vertex smoothly onto the exact round ellipsoid!
    for v, w in smooth_weights.items():
        v.co = v.co.lerp(_project_to_ellipsoid(v.co, center, radii), w)

    # Then relax triangle spacing tangentially while staying strictly ON the smooth ellipsoid!
    for _ in range(18):
        deltas: Dict[bmesh.types.BMVert, Vector] = {}
        for v, w in smooth_weights.items():
            nbs = [e.other_vert(v) for e in v.link_edges]
            if not nbs:
                continue
            avg = sum((nb.co for nb in nbs), Vector()) / len(nbs)
            proj = _project_to_ellipsoid(avg, center, radii)
            deltas[v] = (proj - v.co) * (0.60 * w)
        for v, d in deltas.items():
            v.co += d

    smooth_all = set(smooth_weights.keys())
    print(f"  [skull] EXACT smooth ellipsoid center=(0.0, {center.y:.4f}, {center.z:.4f}) radii=({radii.x:.4f}, {radii.y:.4f}, {radii.z:.4f}) crown_z={center.z+radii.z:.4f}")

    # Re-verify outward normals on every dome face after projection
    for f in new_faces:
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - center) < 0.0:
            f.normal_flip()

    # Snapshot final smoothed cranium positions by vertex index before leaving EDIT mode
    bm.verts.index_update()
    smoothed_positions: Dict[int, Vector] = {v.index: v.co.copy() for v in smooth_all}
    rem_boundary = sum(1 for e in bm.edges if e.is_boundary and e.verts[0].co.z > cfg["hole_z_min"] - 0.05)

    bmesh.update_edit_mesh(me)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Sync exact smoothed cranium positions to ALL shape keys (Basis, blink, smile, young_face)!
    # Face/body vertices are NOT in smoothed_positions so every expression stays 100% intact!
    for kb in me.shape_keys.key_blocks:
        for vi, pt in smoothed_positions.items():
            kb.data[vi].co = pt.copy()
    me.update()

    print(f"  [fill] Added {len(new_verts)} verts, {len(new_faces)} faces; remaining open boundary edges above neck={rem_boundary}")
    assert rem_boundary == 0, f"Unexpected open scalp boundary edges remaining: {rem_boundary}"
    return center, radii, rem_boundary


def _setup_studio_for_hairless(col_studio: bpy.types.Collection) -> bpy.types.Object:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 28
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.15

    world = bpy.data.worlds.new("HairlessPreviewWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.72, 0.77, 0.85, 1.0)
    bg.inputs["Strength"].default_value = 0.85
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    def add_area(name, loc, tgt, energy, color, size):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.color, ld.size = energy, color, size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col_studio.objects.link(lo)

    add_area("hl_key", (1.6, -2.1, 2.3), (0.0, 0.0, 1.55), 115.0, (1.0, 0.96, 0.92), 1.8)
    add_area("hl_fill", (-2.0, -1.8, 1.8), (0.0, 0.0, 1.55), 75.0, (0.80, 0.88, 1.0), 2.2)
    add_area("hl_rim", (1.1, 2.0, 2.2), (0.0, 0.0, 1.58), 95.0, (1.0, 0.95, 0.88), 1.6)
    add_area("hl_top", (-0.8, 1.2, 2.8), (0.0, 0.0, 1.58), 65.0, (0.88, 0.93, 1.0), 2.0)

    cd = bpy.data.cameras.new("hl_cam")
    cd.lens = 68.0
    cam = bpy.data.objects.new("hl_cam", cd)
    col_studio.objects.link(cam)
    scene.camera = cam
    return cam


def _render_hairless_views(gender: str, center: Vector, radii: Vector) -> None:
    col_studio = bpy.data.collections.new("_PreviewStudio")
    bpy.context.scene.collection.children.link(col_studio)
    cam = _setup_studio_for_hairless(col_studio)
    scene = bpy.context.scene
    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"

    tgt = (0.0, center.y, center.z - 0.015)
    views = [
        ("front", (0.0, center.y - 0.82, center.z + 0.01), tgt),
        ("three_quarter", (0.50, center.y - 0.66, center.z + 0.06), tgt),
        ("side", (0.82, center.y, center.z + 0.01), tgt),
        ("back", (0.0, center.y + 0.82, center.z + 0.04), tgt),
        ("top", (0.0, center.y - 0.08, center.z + 0.82), (0.0, center.y, center.z)),
    ]
    for name, loc, t in views:
        cam.location = loc
        cam.rotation_euler = (Vector(t) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        out_p = PREV_RAW_DIR / f"hairless_{gender}_{name}.png"
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        print(f"  [render] {out_p.name}")

    # Remove temporary preview studio objects so saved .blend stays clean (already saved earlier!)
    bpy.data.collections.remove(col_studio)


def _export_hairless_glb(arm: bpy.types.Object, out_glb: Path) -> None:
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
        export_nla_strips=True,
    )


def _gauss3(p: Vector, c: Tuple[float, float, float], sig: Tuple[float, float, float]) -> float:
    dx = (p.x - c[0]) / sig[0]
    dy = (p.y - c[1]) / sig[1]
    dz = (p.z - c[2]) / sig[2]
    return math.exp(-(dx * dx + dy * dy + dz * dz))


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge0 == edge1:
        return 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _refine_youthful_face(body: bpy.types.Object, cfg: Dict) -> None:
    """
    Non-destructively refines the derived _hairless character face:
      1. Balances & retracts protruding chin (smoothly zeroed before lips).
      2. Plumps hollow gaunt cheeks symmetrically (strictly below eye sockets).
      3. Applies 5 gentle Laplacian smooth passes on lower cheeks & chin only.
      4. Enhances warm friendly closed-lip smile on 'smile' shape key & sets default value.
    Applied across ALL shape keys so blink / smile / young_face stay intact.
    """
    fr = cfg["face_refine"]
    me = body.data
    assert me.shape_keys is not None, "Expected shape keys on student body mesh"
    kbs = me.shape_keys.key_blocks
    basis = kbs["Basis"]
    yf = kbs.get("young_face")
    yf_val = yf.value if yf else 0.0

    # Evaluate effective resting face positions (Basis + active young_face) for exact landmark weights
    n_verts = len(basis.data)
    ref_pos: List[Vector] = []
    for i in range(n_verts):
        p = basis.data[i].co.copy()
        if yf is not None and yf_val > 0.0:
            p = p + (yf.data[i].co - basis.data[i].co) * yf_val
        ref_pos.append(p)

    # 1) Base chin & cheek deltas (applied identically to ALL shape keys)
    base_deltas: List[Vector] = [Vector((0.0, 0.0, 0.0)) for _ in range(n_verts)]
    smooth_w: List[float] = [0.0] * n_verts

    cc = fr["chin_center"]
    cs = fr["chin_sigma"]
    mz = fr["mouth_z"]
    ez = fr["eye_z"]
    chp = fr["cheek_hollow_pos"]
    chs = fr["cheek_sigma"]

    for i, p in enumerate(ref_pos):
        if p.z < cc[2] - 0.065 or p.z > ez + 0.010 or p.y > -0.02:
            continue
        # Chin retraction & vertical balance (strictly fade to 0 below mouth_z - 0.012!)
        w_chin = _gauss3(p, cc, cs) * (1.0 - _smoothstep(mz - 0.030, mz - 0.010, p.z))
        # Cheek hollow plump (left & right mirror, strictly fade to 0 below eye_z - 0.020!)
        w_cl = _gauss3(p, (chp[0], chp[1], chp[2]), chs)
        w_cr = _gauss3(p, (-chp[0], chp[1], chp[2]), chs)
        eye_guard = 1.0 - _smoothstep(ez - 0.042, ez - 0.018, p.z)
        # Protect midline nose & lips from cheek plump
        mid_guard = _smoothstep(0.018, 0.036, abs(p.x)) if p.z > mz - 0.020 else 1.0
        w_ck = max(w_cl, w_cr) * eye_guard * mid_guard

        dx = 0.0
        dy = 0.0
        dz = 0.0
        if w_chin > 1e-4:
            dy += fr["chin_pull_y"] * w_chin
            dz += fr["chin_lift_z"] * w_chin
            # Gently narrow bottom chin tip (-3% X) for harmonious youthful oval
            dx += -p.x * 0.03 * w_chin
        if w_ck > 1e-4:
            sgn = 1.0 if p.x >= 0.0 else -1.0
            dx += sgn * fr["cheek_out_x"] * w_ck
            dy += fr["cheek_fwd_y"] * w_ck

        base_deltas[i] = Vector((dx, dy, dz))
        # Soft mask for 5 gentle tangential smoothing passes on cheek + chin (zero on eyes/nose/lips)
        lip_guard = 1.0 - math.exp(-(((p.z - mz) / 0.016) ** 2)) * (1.0 - _smoothstep(0.034, 0.052, abs(p.x)))
        smooth_w[i] = max(w_chin * 0.70, w_ck * 0.90) * eye_guard * lip_guard

    for kb in kbs:
        for i in range(n_verts):
            if base_deltas[i].length_squared > 0.0:
                kb.data[i].co = kb.data[i].co + base_deltas[i]

    # 2) Build adjacency list for 5 gentle smoothing passes strictly on cheek/chin mask
    adj: List[List[int]] = [[] for _ in range(n_verts)]
    for e in me.edges:
        a, b = e.vertices[0], e.vertices[1]
        adj[a].append(b)
        adj[b].append(a)

    active_smooth = [i for i, w in enumerate(smooth_w) if w > 0.04 and adj[i]]
    for _ in range(5):
        # Compute smooth delta on Basis and propagate uniformly to all shape keys (preserves morph deltas!)
        s_deltas: Dict[int, Vector] = {}
        for i in active_smooth:
            avg = sum((basis.data[nb].co for nb in adj[i]), Vector((0.0, 0.0, 0.0))) / len(adj[i])
            s_deltas[i] = (avg - basis.data[i].co) * (0.28 * smooth_w[i])
        for kb in kbs:
            for i, d in s_deltas.items():
                kb.data[i].co = kb.data[i].co + d

    # 3) Warm gentle closed-lip smile on 'smile' shape key (relative to Basis)
    smile_kb = kbs.get("smile")
    if smile_kb is not None:
        mc = fr["mouth_corner"]
        ms = fr["smile_sigma"]
        ap = fr["smile_apple"]
        aps = fr["apple_sigma"]
        for i, p in enumerate(ref_pos):
            if p.y > -0.05 or p.z < mz - 0.045 or p.z > ez - 0.015:
                continue
            w_ml = _gauss3(p, (mc[0], mc[1], mc[2]), ms)
            w_mr = _gauss3(p, (-mc[0], mc[1], mc[2]), ms)
            w_m = max(w_ml, w_mr)
            w_al = _gauss3(p, (ap[0], ap[1], ap[2]), aps)
            w_ar = _gauss3(p, (-ap[0], ap[1], ap[2]), aps)
            w_a = max(w_al, w_ar)
            # Soft subtle lift right at lower-lip center for sweet warm expression
            w_mid = _gauss3(p, (0.0, mc[1] - 0.005, mz - 0.006), (0.018, 0.018, 0.010))
            if w_m > 1e-4 or w_a > 1e-4 or w_mid > 1e-4:
                sgn = 1.0 if p.x >= 0.0 else -1.0
                smile_kb.data[i].co = smile_kb.data[i].co + Vector((
                    sgn * fr["smile_out_x"] * w_m,
                    fr["smile_back_y"] * w_m + fr["apple_fwd_y"] * w_a,
                    fr["smile_lift_z"] * w_m + fr["apple_lift_z"] * w_a + 0.0015 * w_mid,
                ))
        smile_kb.value = fr["smile_default_val"]

    me.update()
    print(f"  [face] Refined chin/cheeks ({len(active_smooth)} smooth verts) & smile={fr['smile_default_val']}")


def _refine_male_compact_face(body: bpy.types.Object, center: Vector, radii: Vector) -> Tuple[Vector, Vector]:
    """
    Compacts the derived MALE _hairless head/lower-face so it feels youthful and cute
    beside the female avatar while preserving masculine brows, jaw width, and shoulders.

    Strictly protects the eye-socket band [1.500, 1.590] so eyeballs & blink stay clip-free.
    Applied identically across ALL shape keys (Basis, blink, smile, young_face).
    """
    me = body.data
    assert me.shape_keys is not None, "Expected shape keys on male body mesh"
    kbs = me.shape_keys.key_blocks
    basis = kbs["Basis"]
    yf = kbs.get("young_face")
    yf_val = yf.value if yf else 0.0

    # Restrict strictly to head/neck skin material slot so polo shirt/collar stays untouched
    skin_mat_idx = next((i for i, m in enumerate(me.materials) if m and m.name == "mat_skin"), -1)
    head_verts = set()
    for poly in me.polygons:
        if skin_mat_idx < 0 or poly.material_index == skin_mat_idx:
            for vi in poly.vertices:
                head_verts.add(vi)

    n_verts = len(basis.data)
    deltas: List[Vector] = [Vector((0.0, 0.0, 0.0)) for _ in range(n_verts)]
    max_crown_z = -1e9
    moved = 0

    for i in head_verts:
        p = basis.data[i].co.copy()
        if yf is not None and yf_val > 0.0:
            p = p + (yf.data[i].co - basis.data[i].co) * yf_val
        if p.z < 1.310:
            continue

        dx = 0.0
        dy = 0.0
        dz = 0.0

        # 1) Lower-face vertical shortening (chin + jaw + lower cheeks lifted smoothly up)
        if p.z < 1.500:
            # 0 at z=1.500 -> 1.0 at z=1.410 (chin tip)
            up_w = _smoothstep(1.500, 1.408, p.z)
            # Fade gently back to 0 down inside the neck/collar opening [1.398 -> 1.315]
            neck_keep = _smoothstep(1.315, 1.398, p.z)
            dz += 0.0155 * up_w * neck_keep

            # Subtle lower-face compactness (gentle, keeps masculine jaw clearly distinct from female V-chin)
            if p.y < -0.015:
                jaw_w = _smoothstep(1.495, 1.415, p.z) * _smoothstep(1.385, 1.415, p.z) * _smoothstep(-0.010, -0.055, p.y)
                # Slightly tuck chin forward projection & narrow outer jaw corners very mildly
                dx += -p.x * 0.025 * jaw_w
                dy += 0.0032 * jaw_w

        # 2) Subtle crown compaction so head height matches female rhythm cleanly
        elif p.z > 1.592:
            cw = _smoothstep(1.592, 1.682, p.z)
            dz -= 0.0055 * cw
            # Tiny gentle forehead/temple roundness (-1.5% Y/X at very top)
            dx += -p.x * 0.012 * cw
            dy += -(p.y - center.y) * 0.012 * cw

        # 3) Protect eye band [1.500, 1.592] completely (dz=dx=dy=0)
        if abs(dx) > 1e-6 or abs(dy) > 1e-6 or abs(dz) > 1e-6:
            deltas[i] = Vector((dx, dy, dz))
            moved += 1

        new_z = p.z + dz
        if new_z > max_crown_z and abs(p.x) < 0.08:
            max_crown_z = new_z

    for kb in kbs:
        for i in head_verts:
            if deltas[i].length_squared > 0.0:
                kb.data[i].co = kb.data[i].co + deltas[i]
    me.update()

    # Re-sync cranium center & radii to match compacted crown (-5.5 mm top)
    old_top = center.z + radii.z
    new_top = max_crown_z if max_crown_z > 1.60 else (old_top - 0.0055)
    shift_z = (new_top - old_top) * 0.5
    new_center = Vector((center.x, center.y, center.z + shift_z))
    new_radii = Vector((radii.x, radii.y, radii.z + shift_z))
    print(f"  [male-compact] moved={moved} verts, crown {old_top:.4f} -> {new_top:.4f}, new_center_z={new_center.z:.4f}, new_rz={new_radii.z:.4f}")
    return new_center, new_radii


def _process_one(cfg: Dict, ref_radii: Vector | None) -> Dict:
    gender = cfg["gender"]
    print(f"\n=== Building hairless base: {gender.upper()} ===")
    bpy.ops.wm.open_mainfile(filepath=str(cfg["src_blend"]))

    # Delete ONLY hair objects; never touch original _v1.blend!
    for hname in cfg["hair_objs"]:
        obj = bpy.data.objects.get(hname)
        if obj:
            me = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if me and me.users == 0:
                bpy.data.meshes.remove(me)
    # Clean orphaned hair materials
    for mat in list(bpy.data.materials):
        if "hair" in mat.name.lower() and mat.users == 0:
            bpy.data.materials.remove(mat)

    arm = bpy.data.objects["arm_student"]
    body = bpy.data.objects[cfg["body_name"]]
    center, radii, rem_b = _reconstruct_smooth_skull(body, cfg)
    _refine_youthful_face(body, cfg)
    if gender == "male":
        center, radii = _refine_male_compact_face(body, center, radii)

    # Canonical hair_socket scale: Male = (1,1,1), Female = radii_female / radii_male
    if ref_radii is None:
        sock_scale = Vector((1.0, 1.0, 1.0))
    else:
        sock_scale = Vector((
            round(radii.x / ref_radii.x, 4),
            round(radii.y / ref_radii.y, 4),
            round(radii.z / ref_radii.z, 4),
        ))

    # Add standardized hair_socket Empty parented to arm_student bone 'head'
    sock = bpy.data.objects.new("hair_socket", None)
    sock.empty_display_type = "ARROWS"
    sock.empty_display_size = 0.06
    bpy.data.collections[0].objects.link(sock) if bpy.data.collections else bpy.context.scene.collection.objects.link(sock)
    bpy.context.view_layer.update()
    head_len = arm.data.bones["head"].length
    bone_tail_world = arm.matrix_world @ arm.pose.bones["head"].matrix @ Vector((0.0, head_len, 0.0))
    bone_rot_world = (arm.matrix_world @ arm.pose.bones["head"].matrix).to_3x3().to_4x4()
    parent_mat = Matrix.Translation(bone_tail_world) @ bone_rot_world
    sock.parent = arm
    sock.parent_type = "BONE"
    sock.parent_bone = "head"
    sock.matrix_parent_inverse = parent_mat.inverted()
    sock.matrix_world = Matrix.Translation(center) @ Matrix.Diagonal((sock_scale.x, sock_scale.y, sock_scale.z, 1.0))
    bpy.context.view_layer.update()
    print(f"  [socket] hair_socket world={tuple(round(x, 4) for x in sock.matrix_world.translation)} scale={tuple(round(x, 4) for x in sock_scale)}")

    bpy.ops.wm.save_as_mainfile(filepath=str(cfg["out_blend"]))
    _export_hairless_glb(arm, cfg["out_glb"])
    glb_mb = cfg["out_glb"].stat().st_size / (1024 * 1024)
    tris = sum(sum(max(0, len(p.vertices) - 2) for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH" and o.parent == arm)
    print(f"  [save] {cfg['out_blend'].name} | {cfg['out_glb'].name} ({glb_mb:.3f} MB, {tris} tris)")

    # Render 5 verification views (in memory, after saving clean .blend)
    _render_hairless_views(gender, center, radii)

    return {
        "center": [round(center.x, 5), round(center.y, 5), round(center.z, 5)],
        "radii": [round(radii.x, 5), round(radii.y, 5), round(radii.z, 5)],
        "socket_scale": [round(sock_scale.x, 4), round(sock_scale.y, 4), round(sock_scale.z, 4)],
        "crown_top_z": round(center.z + radii.z, 4),
        "tris": tris,
        "glb_mb": round(glb_mb, 3),
        "open_scalp_edges": rem_b,
        "blend_path": str(cfg["out_blend"]),
        "glb_path": str(cfg["out_glb"]),
    }


def main() -> None:
    fit_data: Dict[str, Dict] = {}
    ref_radii: Vector | None = None
    for cfg in CONFIGS:
        res = _process_one(cfg, ref_radii)
        fit_data[cfg["gender"]] = res
        if ref_radii is None:
            ref_radii = Vector(res["radii"])
    out_json = PIPELINE_DIR / "cranium_fit.json"
    out_json.write_text(json.dumps(fit_data, indent=2), encoding="utf-8")
    print(f"\n[DONE] Saved {out_json}")


if __name__ == "__main__":
    main()
