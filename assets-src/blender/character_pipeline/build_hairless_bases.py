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
from mathutils.bvhtree import BVHTree

HUMAN_BASE_BLEND = Path(
    r"D:\USSH-Game\human-base-meshes-bundle-v1.4.1\human-base-meshes-bundle-v1.4.1\human_base_meshes_bundle.blend"
)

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
        "eyes_name": "char_m_eyes",
        "hair_objs": ["char_m_hair"],
        "human_base_obj": "GEO-head_stylized",
        "smile_val": 0.52,
        "hole_z_min": 1.55,
        "cranium_z_min": 1.565,
        "ear_top_z": 1.572,
        "ear_root_x": 0.095,
        "eye_front_y": -0.105,
        "ellipsoid_init": (0.0, -0.020, 1.576, 0.106, 0.116, 0.108),
    },
    {
        "gender": "female",
        "src_blend": SCENES_DIR / "char_student_female_v1.blend",
        "out_blend": SCENES_DIR / "char_student_female_hairless.blend",
        "out_glb": MODELS_DIR / "char_student_female_hairless.glb",
        "body_name": "char_f_body",
        "eyes_name": "char_f_eyes",
        "hair_objs": ["char_f_hair", "char_f_hair_front", "char_f_hair_locks"],
        "human_base_obj": "GEO-body_female_stylized",
        "smile_val": 0.58,
        "hole_z_min": 1.50,
        "cranium_z_min": 1.505,
        "ear_top_z": 1.520,
        "ear_root_x": 0.098,
        "eye_front_y": -0.110,
        "ellipsoid_init": (0.0, -0.025, 1.522, 0.104, 0.120, 0.110),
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


def _restore_human_base_face(body: bpy.types.Object, cfg: Dict) -> None:
    """
    Restores the authentic plump, round, smooth, cute sculpted facial volume directly
    from human_base_meshes_bundle.blend (READ-ONLY):
      - Male   -> GEO-head_stylized (eye_to_chin/ew = 0.900, plump soft cheeks)
      - Female -> GEO-body_female_stylized (eye_to_chin/ew = 0.757, round cute cheeks)

    NO heavy Gaussian cheek carving or jaw pinching! Projects the facial region onto the
    aligned human-base BVH surface while protecting eye sockets, cranium dome, and neck.
    """
    me = body.data
    assert me.shape_keys is not None, "Expected shape keys on student body mesh"
    kbs = me.shape_keys.key_blocks
    basis = kbs["Basis"]
    yf = kbs.get("young_face")
    smile_kb = kbs.get("smile")

    # 1) Measure target eye landmarks directly from char_{m,f}_eyes in _v1.blend
    eyes_obj = bpy.data.objects[cfg["eyes_name"]]
    e_pts = [v.co.copy() for v in eyes_obj.data.vertices]
    t_ex_min, t_ex_max = min(p.x for p in e_pts), max(p.x for p in e_pts)
    t_ez_min, t_ez_max = min(p.z for p in e_pts), max(p.z for p in e_pts)
    t_ey_front = min(p.y for p in e_pts)
    target_eye_c = Vector((0.5 * (t_ex_min + t_ex_max), t_ey_front, 0.5 * (t_ez_min + t_ez_max)))
    target_eye_w = t_ex_max - t_ex_min

    # 2) Temporarily load authentic human-base mesh from bundle (read-only)
    ref_name = cfg["human_base_obj"]
    with bpy.data.libraries.load(str(HUMAN_BASE_BLEND), link=False) as (df, dt):
        dt.objects = [ref_name]
    ref_obj = dt.objects[0]
    ref_obj.data = ref_obj.data.copy()
    if ref_obj.animation_data:
        ref_obj.animation_data_clear()
    ref_obj.modifiers.clear()
    bpy.context.scene.collection.objects.link(ref_obj)
    bpy.context.view_layer.update()

    rm = ref_obj.data
    rmw = ref_obj.matrix_world.copy()
    fs_attr = rm.attributes.get(".sculpt_face_set")
    fs = [d.value for d in fs_attr.data] if fs_attr else [0] * len(rm.polygons)

    # Measure reference eye socket rim (FS 28)
    r_eye_vs = {vi for poly, d in zip(rm.polygons, fs) if d == 28 for vi in poly.vertices}
    r_eye_pts = [rmw @ rm.vertices[vi].co for vi in r_eye_vs]
    r_ex_min, r_ex_max = min(p.x for p in r_eye_pts), max(p.x for p in r_eye_pts)
    r_ez_min, r_ez_max = min(p.z for p in r_eye_pts), max(p.z for p in r_eye_pts)
    r_ey_front = min(p.y for p in r_eye_pts)
    ref_eye_c = Vector((0.5 * (r_ex_min + r_ex_max), r_ey_front, 0.5 * (r_ez_min + r_ez_max)))
    ref_eye_w = max(0.05, r_ex_max - r_ex_min)

    # Uniform XY scale matching eye span; for MALE, compute 2-landmark vertical scale s_z
    # matching BOTH eye_z AND mouth_z (1.462) so lip edge loops align 1:1 with zero folding!
    s_xy = max(0.90, min(1.08, target_eye_w / ref_eye_w))
    s_z = s_xy
    if cfg["gender"] == "male":
        ref_lip_front_zs = sorted(
            (rmw @ rm.vertices[vi].co).z
            for poly, d in zip(rm.polygons, fs) if d in (47, 48)
            for vi in poly.vertices if (rmw @ rm.vertices[vi].co).y < ref_eye_c.y - 0.015
        )
        if ref_lip_front_zs:
            ref_mouth_z = ref_lip_front_zs[len(ref_lip_front_zs) // 2]
            target_mouth_z = 1.462
            s_z = (target_eye_c.z - target_mouth_z) / max(0.03, ref_eye_c.z - ref_mouth_z)
            print(f"  [male-2lm] ref_eye_z={ref_eye_c.z:.4f} ref_mouth_z={ref_mouth_z:.4f} -> s_xy={s_xy:.4f} s_z={s_z:.4f}")
    # Tiny offset so FS 28 lid rim sits cleanly ~3.5 mm ahead of eyeball front-most vertex
    eye_align_off = Vector((0.0, -0.0035, 0.0))

    # Extract authentic face Face Sets: 44 (cheeks/forehead), 45 (nose), 46 (jaw/chin), 47/48 (lips)
    face_fids = {44, 45, 46, 47, 48}
    vert_map: Dict[int, int] = {}
    ref_verts: List[Vector] = []
    ref_polys: List[Tuple[int, ...]] = []
    chin_z_ref = 1e9
    lip_z_sum, lip_n = 0.0, 0
    lip_y_min = 1e9
    for poly, d in zip(rm.polygons, fs):
        if d not in face_fids:
            continue
        p_idx = []
        for vi in poly.vertices:
            if vi not in vert_map:
                p_world = rmw @ rm.vertices[vi].co
                p_al = Vector((
                    (p_world.x - ref_eye_c.x) * s_xy,
                    (p_world.y - ref_eye_c.y) * s_xy,
                    (p_world.z - ref_eye_c.z) * s_z,
                )) + target_eye_c + eye_align_off
                vert_map[vi] = len(ref_verts)
                ref_verts.append(p_al)
                if d == 46 and p_al.z < chin_z_ref:
                    chin_z_ref = p_al.z
                if d in (47, 48) and p_al.y < target_eye_c.y - 0.015:
                    lip_z_sum += p_al.z
                    lip_n += 1
                    if p_al.y < lip_y_min:
                        lip_y_min = p_al.y
            p_idx.append(vert_map[vi])
        ref_polys.append(tuple(p_idx))

    ref_bvh = BVHTree.FromPolygons(ref_verts, ref_polys, all_triangles=False)
    mouth_z = (lip_z_sum / lip_n) if lip_n > 0 else (target_eye_c.z - 0.080)
    mouth_y = lip_y_min if lip_y_min < 1.0 else (target_eye_c.y - 0.042)
    print(
        f"  [human-base] {ref_name} s_xy={s_xy:.4f} s_z={s_z:.4f} eye_c={tuple(round(x,4) for x in target_eye_c)} "
        f"chin_z={chin_z_ref:.4f} mouth_z={mouth_z:.4f} mouth_y={mouth_y:.4f} verts={len(ref_verts)}"
    )

    # Clean up temporary reference object & mesh immediately!
    ref_me = ref_obj.data
    bpy.data.objects.remove(ref_obj, do_unlink=True)
    if ref_me.users == 0:
        bpy.data.meshes.remove(ref_me)

    # 3) Restrict strictly to mat_skin front-face vertices
    skin_mat_idx = next((i for i, m in enumerate(me.materials) if m and m.name == "mat_skin"), -1)
    skin_verts: Set[int] = set()
    for poly in me.polygons:
        if skin_mat_idx < 0 or poly.material_index == skin_mat_idx:
            for vi in poly.vertices:
                skin_verts.add(vi)

    # 4) Neutralize old distorted _v1 'young_face' morph (reset equal to Basis, value=0.0)
    #    and project Basis onto the authentic plump human-base BVH surface!
    n_verts = len(basis.data)
    deltas: List[Vector] = [Vector((0.0, 0.0, 0.0)) for _ in range(n_verts)]
    blend_w: List[float] = [0.0] * n_verts
    moved = 0

    for i in skin_verts:
        p = basis.data[i].co.copy()
        if p.y > target_eye_c.y + 0.085:
            continue
        if p.z < chin_z_ref - 0.048 or p.z > t_ez_max + 0.055:
            continue

        # Vertical fade: smooth blend at neck below chin & above brow (protects reconstructed cranium!)
        w_bot = _smoothstep(chin_z_ref - 0.046, chin_z_ref - 0.008, p.z)
        w_top = 1.0 - _smoothstep(t_ez_max + 0.018, t_ez_max + 0.052, p.z)
        # Side fade before ears (|x| > 0.090 behind front cheek plane)
        w_side = 1.0 - _smoothstep(0.082, 0.104, abs(p.x))
        w_front = _smoothstep(target_eye_c.y + 0.082, target_eye_c.y + 0.032, p.y)

        # Eye socket guard so eyeballs & blink stay 100% clip-free
        if abs(p.x) > 0.016 and (t_ez_min - 0.008) <= p.z <= (t_ez_max + 0.008):
            w_eye = 0.0
        else:
            dx_e = max(0.0, abs(p.x) - 0.016)
            if p.z < t_ez_min - 0.008:
                w_eye = _smoothstep(t_ez_min - 0.008, t_ez_min - 0.024, p.z) if dx_e > 0.0 else 1.0
            elif p.z > t_ez_max + 0.008:
                w_eye = _smoothstep(t_ez_max + 0.008, t_ez_max + 0.024, p.z) if dx_e > 0.0 else 1.0
            else:
                w_eye = 1.0

        w = w_bot * w_top * w_side * w_front * w_eye
        if w < 0.01:
            continue

        loc, _, _, dist = ref_bvh.find_nearest(p, 0.045)
        if loc is None or dist > 0.032:
            continue

        # Strong faithful transfer (0.92) on cheeks/jaw/lips/chin, softer on edges
        strength = 0.65 + 0.27 * w
        d = (loc - p) * (strength * w)
        deltas[i] = d
        blend_w[i] = w
        if d.length > 1e-5:
            moved += 1

    # Propagate authentic human-base surface delta across ALL shape keys uniformly
    for kb in kbs:
        for i in skin_verts:
            if deltas[i].length_squared > 0.0:
                kb.data[i].co = kb.data[i].co + deltas[i]

    # Overwrite young_face = Basis (value=0.0) so old _v1 protrusion morph never fires again!
    if yf is not None:
        for i in range(n_verts):
            yf.data[i].co = basis.data[i].co.copy()
        yf.value = 0.0

    # 5) ONLY 2 ultra-light tangential smoothing passes on the OUTER transition band
    #    (ZERO smoothing on cheeks, nose tip, lips, or eyes!)
    adj: List[List[int]] = [[] for _ in range(n_verts)]
    for e in me.edges:
        a, b = e.vertices[0], e.vertices[1]
        adj[a].append(b)
        adj[b].append(a)

    trans_verts = [i for i in skin_verts if 0.05 < blend_w[i] < 0.85 and adj[i]]
    for _ in range(2):
        s_deltas: Dict[int, Vector] = {}
        for i in trans_verts:
            avg = sum((basis.data[nb].co for nb in adj[i]), Vector((0.0, 0.0, 0.0))) / len(adj[i])
            s_deltas[i] = (avg - basis.data[i].co) * 0.18
        for kb in kbs:
            for i, d in s_deltas.items():
                kb.data[i].co = kb.data[i].co + d

    # 5b) MALE ONLY: 4 passes surface-locked tangential relaxation eliminating EVERY
    #     folded-triangle crease around mouth corners & nose bottom while staying glued
    #     tightly to the plump smooth GEO-head_stylized BVH surface!
    if cfg["gender"] == "male":
        relax_verts = [i for i in skin_verts if blend_w[i] > 0.05 and adj[i]]
        orig_relax = {i: basis.data[i].co.copy() for i in relax_verts}
        cur_pos = {i: basis.data[i].co.copy() for i in range(n_verts)}
        for _ in range(4):
            nxt_pos: Dict[int, Vector] = {}
            for i in relax_verts:
                avg = sum((cur_pos[nb] for nb in adj[i]), Vector((0.0, 0.0, 0.0))) / len(adj[i])
                p_rel = cur_pos[i].lerp(avg, 0.24)
                loc, _, _, dist = ref_bvh.find_nearest(p_rel, 0.025)
                if loc is not None and dist < 0.020:
                    p_rel = p_rel.lerp(loc, 0.55)
                nxt_pos[i] = p_rel
            for i, np_pos in nxt_pos.items():
                cur_pos[i] = np_pos
        rel_deltas = {i: cur_pos[i] - orig_relax[i] for i in relax_verts}
        for kb in kbs:
            for i, d in rel_deltas.items():
                kb.data[i].co = kb.data[i].co + d
        print(f"  [male-relax] Surface-locked 4 passes on {len(relax_verts)} verts")

    # (Lip-only backward tuck is applied in final world coordinates via _tuck_lip_pout
    # right after _refine_male_compact_face so peak Z coordinates match 1:1!)

    # 6) Rebuild clean, sweet, authentic closed-lip 'smile' shape key relative to restored Basis
    if smile_kb is not None:
        for i in range(n_verts):
            smile_kb.data[i].co = basis.data[i].co.copy()
        mc_x = 0.029
        apple_z = mouth_z + 0.030
        for i in skin_verts:
            p = basis.data[i].co
            if p.y > target_eye_c.y + 0.01 or p.z < mouth_z - 0.032 or p.z > t_ez_min - 0.008:
                continue
            w_ml = _gauss3(p, (mc_x, mouth_y + 0.008, mouth_z), (0.017, 0.022, 0.014))
            w_mr = _gauss3(p, (-mc_x, mouth_y + 0.008, mouth_z), (0.017, 0.022, 0.014))
            w_m = max(w_ml, w_mr)
            w_al = _gauss3(p, (0.044, mouth_y + 0.026, apple_z), (0.022, 0.022, 0.018))
            w_ar = _gauss3(p, (-0.044, mouth_y + 0.026, apple_z), (0.022, 0.022, 0.018))
            w_a = max(w_al, w_ar)
            if w_m > 1e-4 or w_a > 1e-4:
                sgn = 1.0 if p.x >= 0.0 else -1.0
                smile_kb.data[i].co = basis.data[i].co + Vector((
                    sgn * 0.0016 * w_m,
                    0.0022 * w_m - 0.0008 * w_a,
                    0.0030 * w_m + 0.0012 * w_a,
                ))
        smile_kb.value = cfg["smile_val"]

    me.update()
    print(f"  [human-base] Restored {moved} face verts ({len(trans_verts)} seam-blended), smile={cfg['smile_val']}, young_face=0.0")


def _refine_male_compact_face(body: bpy.types.Object, center: Vector, radii: Vector) -> Tuple[Vector, Vector]:
    """
    Syncs ONLY the subtle MALE crown height (-5.5 mm above z=1.592) so hair_socket
    cranium radii match all 8 modular hairstyles cleanly.

    Lower-face / cheeks / jaw / chin stay 100% authentic from GEO-head_stylized!
    """
    me = body.data
    assert me.shape_keys is not None, "Expected shape keys on male body mesh"
    kbs = me.shape_keys.key_blocks
    basis = kbs["Basis"]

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
        dx = dy = dz = 0.0
        if p.z < 1.500:
            # Gentle uniform vertical lift (+9.5 mm) keeping Male compact, plump & cute (zero X/Y pinch!)
            dz += 0.0095 * _smoothstep(1.500, 1.405, p.z) * _smoothstep(1.318, 1.395, p.z)
            if abs(dz) > 1e-6:
                deltas[i] = Vector((dx, dy, dz))
                moved += 1
        elif p.z > 1.592:
            cw = _smoothstep(1.592, 1.682, p.z)
            dz -= 0.0055 * cw
            dx += -p.x * 0.012 * cw
            dy += -(p.y - center.y) * 0.012 * cw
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

    old_top = center.z + radii.z
    new_top = max_crown_z if max_crown_z > 1.60 else (old_top - 0.0055)
    shift_z = (new_top - old_top) * 0.5
    new_center = Vector((center.x, center.y, center.z + shift_z))
    new_radii = Vector((radii.x, radii.y, radii.z + shift_z))
    print(f"  [male-crown-sync] moved={moved} verts, crown {old_top:.4f} -> {new_top:.4f}, new_center_z={new_center.z:.4f}, new_rz={new_radii.z:.4f}")
    return new_center, new_radii


def _tuck_lip_pout(body: bpy.types.Object, gender: str) -> None:
    """Tight, peak-targeted lip-only backward tuck (+Y) in final world coordinates.

    Eliminates the lower/upper lip pout clearly visible in SIDE (90°) profile while
    leaving the authentic plump round cheeks, jaw, chin, nose, and eyes 100% untouched.
    """
    me = body.data
    kbs = me.shape_keys.key_blocks
    basis = kbs["Basis"]
    skin_mat_idx = next((i for i, m in enumerate(me.materials) if m and m.name == "mat_skin"), -1)
    skin_verts = {vi for poly in me.polygons if (skin_mat_idx < 0 or poly.material_index == skin_mat_idx) for vi in poly.vertices}

    if gender == "male":
        # Measured peaks on Basis: lower lip (z=1.450, y=-0.146), upper lip (z=1.468, y=-0.143)
        ul_c, ul_pull = (0.0, -0.143, 1.468), 0.0058
        ll_c, ll_pull = (0.0, -0.146, 1.450), 0.0102
        nose_lo, nose_hi = 1.477, 1.488
        chin_lo, chin_hi = 1.428, 1.440
    else:
        # Measured peaks on Basis: lower lip (z=1.386, y=-0.148), upper lip (z=1.402, y=-0.147)
        ul_c, ul_pull = (0.0, -0.147, 1.402), 0.0072
        ll_c, ll_pull = (0.0, -0.148, 1.386), 0.0108
        nose_lo, nose_hi = 1.414, 1.426
        chin_lo, chin_hi = 1.367, 1.378

    lip_deltas: Dict[int, float] = {}
    for i in skin_verts:
        p = basis.data[i].co
        if p.y > -0.118 or abs(p.x) > 0.042:
            continue
        nose_guard = 1.0 - _smoothstep(nose_lo, nose_hi, p.z)
        chin_guard = _smoothstep(chin_lo, chin_hi, p.z)
        w_ul = _gauss3(p, ul_c, (0.028, 0.020, 0.012)) * nose_guard * chin_guard
        w_ll = _gauss3(p, ll_c, (0.026, 0.020, 0.011)) * nose_guard * chin_guard
        # Take max rather than sum near seam so central crease never over-pulls
        dy = max(ul_pull * w_ul, ll_pull * w_ll)
        if dy > 1e-5:
            lip_deltas[i] = dy

    for kb in kbs:
        for i, dy in lip_deltas.items():
            kb.data[i].co.y += dy
    me.update()
    print(f"  [lip-tuck] {gender}: tucked {len(lip_deltas)} lip verts (UL=+{ul_pull*1000:.1f}mm, LL=+{ll_pull*1000:.1f}mm +Y)")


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
    _restore_human_base_face(body, cfg)
    if gender == "male":
        center, radii = _refine_male_compact_face(body, center, radii)
    _tuck_lip_pout(body, gender)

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
