"""
USSH Virtual Sports Arena - Blender 5.x Procedural Asset Pipeline (v2)
======================================================================
Generates 12 stylized low-poly, high-craft 3D assets inspired by the 21 real
reference photos in HinhanhgameUSSH/, saves editable .blend files to
assets-src/blender/scenes/, and exports optimized .glb files to
apps/web/public/assets/models/.

Coordinate mapping on export (export_yup=True -> Babylon.js glTF loader):
  Blender (bx, by, bz)  --[glTF Y-up]-->  (bx, bz, -by)
                        --[Babylon LH]--> (-bx, bz, -by)
  Convention in this script:
    - Blender +Z is UP      -> Babylon +Y is UP
    - Blender -Y is FRONT   -> Babylon +Z is FRONT (Outdoor Plaza side)
    - Blender +Y is BACK    -> Babylon -Z is BACK  (Indoor court back wall side)
    - Symmetric props facing the court face Blender +Y -> Babylon -Z at rotY = 0.

Run headless:
  blender --background --python "d:\\USSH-Game\\assets-src\\blender\\build_arena_assets.py"
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Iterable, Optional

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector


SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent
SCENES_DIR = SCRIPT_DIR / "scenes"
MODELS_OUT_DIR = REPO_ROOT / "apps" / "web" / "public" / "assets" / "models"

SCENES_DIR.mkdir(parents=True, exist_ok=True)
MODELS_OUT_DIR.mkdir(parents=True, exist_ok=True)


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_material(
    name: str,
    rgba: tuple[float, float, float, float],
    roughness: float = 0.55,
    metallic: float = 0.0,
    double_sided: bool = False,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        if "Base Color" in bsdf.inputs:
            bsdf.inputs["Base Color"].default_value = rgba
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = roughness
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metallic
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = rgba[3]
    if hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = not double_sided
    if hasattr(mat, "blend_method") and rgba[3] < 0.99:
        mat.blend_method = "BLEND"
    return mat


def link_obj(obj: bpy.types.Object) -> bpy.types.Object:
    bpy.context.scene.collection.objects.link(obj)
    return obj


def make_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    material: Optional[bpy.types.Material] = None,
    smooth: bool = False,
    edge_split_deg: Optional[float] = None,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj)
    if material is not None:
        mesh.materials.append(material)
    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True
    if edge_split_deg is not None:
        mod = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
        mod.split_angle = math.radians(edge_split_deg)
    return obj


def add_cylinder_between(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    radius: float,
    segments: int = 10,
) -> None:
    diff = p1 - p0
    length = diff.length
    if length < 1e-5:
        return
    quat = Vector((0.0, 0.0, 1.0)).rotation_difference(diff.normalized())
    mid = (p0 + p1) * 0.5
    mat = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=length,
        matrix=mat,
    )


def add_box_between(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    width: float,
    height: float,
) -> None:
    diff = p1 - p0
    length = diff.length
    if length < 1e-5:
        return
    direction = diff.normalized()
    up = Vector((0.0, 0.0, 1.0))
    if abs(direction.dot(up)) > 0.98:
        up = Vector((0.0, 1.0, 0.0))
    side = direction.cross(up).normalized()
    real_up = side.cross(direction).normalized()
    rot = Matrix((side, direction, real_up)).transposed().to_4x4()
    mid = (p0 + p1) * 0.5
    scale = Matrix.Diagonal((width, length, height, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(mid) @ rot @ scale)


def save_and_export(asset_name: str, objs: Iterable[bpy.types.Object]) -> Path:
    obj_list = list(objs)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in obj_list:
        obj.select_set(True)
    if obj_list:
        bpy.context.view_layer.objects.active = obj_list[0]

    blend_path = SCENES_DIR / f"{asset_name}.blend"
    glb_path = MODELS_OUT_DIR / f"{asset_name}.glb"

    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
    )
    size_kb = glb_path.stat().st_size / 1024.0
    print(f"[GLB OK] {asset_name}.glb -> {size_kb:.1f} KB")
    return glb_path


# ---------------------------------------------------------------------------
# 1. Lotus-Leaf Curved Blue Roof + 6 Unobstructed Trusses + Ocean-Blue Canopy
# ---------------------------------------------------------------------------
def roof_half_depth_bounds(x: float) -> tuple[float, float]:
    """
    Clean lotus-leaf ('lá sen') oval canopy resting gently over the whole arena
    from back to front, wide enough to shelter both X = +-21.4 side walls & the
    left-side (+X Babylon) exterior balcony/stairs without drooping clumsily.
    """
    rx = 27.6
    u = max(-0.995, min(0.995, x / rx))
    ellipse = math.sqrt(max(0.0, 1.0 - u * u))
    y_front = -2.8 - 20.6 * (ellipse ** 0.76)
    lobe_boost = 2.8 * (math.sin(abs(u) * math.pi) ** 1.15)
    center_notch = 2.6 * math.exp(-((u / 0.24) ** 2))
    y_back = 1.8 + 17.4 * (ellipse ** 0.74) + lobe_boost - center_notch
    return y_front, y_back


def roof_height(x: float, y: float) -> float:
    """
    Smooth lotus-leaf arch matching createArenaScene.ts getRoofUndersideY(x, z):
      eaves ~10.9m, front lip ~11.8m, crown ~14.8m, gentle side dip.
    """
    y_front, y_back = roof_half_depth_bounds(x)
    span = max(2.0, y_back - y_front)
    t = max(0.0, min(1.0, (y - y_front) / span))
    u = max(-1.0, min(1.0, x / 27.6))
    base = 10.9 + 0.9 * (1.0 - t)
    crown = 3.6 * (math.sin(t * math.pi) ** 0.88)
    side_drop = -1.1 * (u * u)
    rib = 0.04 * math.sin(x * 3.0)
    return base + crown + side_drop + rib


def build_arena_roof_and_trusses() -> None:
    reset_scene()
    objs: list[bpy.types.Object] = []

    mat_roof_blue = make_material(
        "RoofBlueCorrugated", (0.11, 0.43, 0.78, 1.0), roughness=0.40, metallic=0.28, double_sided=True
    )
    mat_roof_underside = make_material(
        "RoofUndersideSlate", (0.72, 0.82, 0.86, 1.0), roughness=0.68, metallic=0.14, double_sided=True
    )
    mat_fascia = make_material(
        "RoofFasciaCobalt", (0.05, 0.22, 0.56, 1.0), roughness=0.34, metallic=0.36
    )
    mat_truss = make_material(
        "SteelPortalTruss", (0.54, 0.65, 0.70, 1.0), roughness=0.44, metallic=0.40
    )
    mat_skylight = make_material(
        "RoofSkylight", (0.86, 0.95, 1.0, 0.78), roughness=0.16, metallic=0.05, double_sided=True
    )
    mat_light_fixture = make_material(
        "ArenaCeilingLamp", (0.98, 0.99, 1.0, 1.0), roughness=0.2, metallic=0.1
    )
    mat_canopy_glass = make_material(
        "OceanCanopyGlass", (0.06, 0.48, 0.80, 0.52), roughness=0.16, metallic=0.08, double_sided=True
    )
    mat_canopy_frame = make_material(
        "OceanCanopyFrame", (0.18, 0.28, 0.38, 1.0), roughness=0.35, metallic=0.72
    )

    nx = 64
    ny = 22
    x_min, x_max = -27.2, 27.2
    thickness = 0.28

    bm_top = bmesh.new()
    bm_bot = bmesh.new()
    bm_fascia = bmesh.new()

    top_grid: list[list[bmesh.types.BMVert]] = []
    bot_grid: list[list[bmesh.types.BMVert]] = []

    for ix in range(nx + 1):
        u = ix / nx
        x = x_min + u * (x_max - x_min)
        y_f, y_b = roof_half_depth_bounds(x)
        rt = []
        rb = []
        for iy in range(ny + 1):
            v = iy / ny
            y = y_f + v * (y_b - y_f)
            z = roof_height(x, y)
            rt.append(bm_top.verts.new((x, y, z)))
            rb.append(bm_bot.verts.new((x, y, z - thickness)))
        top_grid.append(rt)
        bot_grid.append(rb)

    for ix in range(nx):
        for iy in range(ny):
            bm_top.faces.new((
                top_grid[ix][iy],
                top_grid[ix + 1][iy],
                top_grid[ix + 1][iy + 1],
                top_grid[ix][iy + 1],
            ))
            bm_bot.faces.new((
                bot_grid[ix][iy],
                bot_grid[ix][iy + 1],
                bot_grid[ix + 1][iy + 1],
                bot_grid[ix + 1][iy],
            ))

    # Deep cobalt-blue curved fascia rim
    perimeter_pts: list[Vector] = []
    for ix in range(nx + 1):
        x = x_min + (ix / nx) * (x_max - x_min)
        yf, _ = roof_half_depth_bounds(x)
        perimeter_pts.append(Vector((x, yf, roof_height(x, yf))))
    for ix in range(nx, -1, -1):
        x = x_min + (ix / nx) * (x_max - x_min)
        _, yb = roof_half_depth_bounds(x)
        perimeter_pts.append(Vector((x, yb, roof_height(x, yb))))

    fascia_h = 0.44
    fascia_out = 0.14
    prev_pair = None
    first_pair = None
    for idx, p in enumerate(perimeter_pts):
        p_next = perimeter_pts[(idx + 1) % len(perimeter_pts)]
        tangent = p_next - p
        tangent.z = 0.0
        if tangent.length < 1e-4:
            tangent = Vector((1.0, 0.0, 0.0))
        normal_out = Vector((tangent.y, -tangent.x, 0.0)).normalized()
        vt = bm_fascia.verts.new(p + normal_out * fascia_out + Vector((0, 0, 0.08)))
        vb = bm_fascia.verts.new(p + normal_out * fascia_out - Vector((0, 0, fascia_h)))
        if prev_pair is not None:
            bm_fascia.faces.new((prev_pair[0], vt, vb, prev_pair[1]))
        else:
            first_pair = (vt, vb)
        prev_pair = (vt, vb)
    if prev_pair and first_pair:
        bm_fascia.faces.new((prev_pair[0], first_pair[0], first_pair[1], prev_pair[1]))

    objs.append(make_mesh_obj("ArenaRoofTop", bm_top, mat_roof_blue, smooth=True))
    objs.append(make_mesh_obj("ArenaRoofUnderside", bm_bot, mat_roof_underside, smooth=True))
    objs.append(make_mesh_obj("ArenaRoofFascia", bm_fascia, mat_fascia, smooth=True, edge_split_deg=50))

    # Translucent skylight strips
    bm_sky = bmesh.new()
    for strip_v in (0.28, 0.72):
        for seg in range(4):
            xs0 = -19.5 + seg * 10.2
            xs1 = xs0 + 7.2
            sub_pts = 8
            prev_sky = None
            for s in range(sub_pts + 1):
                x = xs0 + (xs1 - xs0) * (s / sub_pts)
                yf, yb = roof_half_depth_bounds(x)
                y0 = yf + (strip_v - 0.017) * (yb - yf)
                y1 = yf + (strip_v + 0.017) * (yb - yf)
                v0 = bm_sky.verts.new((x, y0, roof_height(x, y0) + 0.09))
                v1 = bm_sky.verts.new((x, y1, roof_height(x, y1) + 0.09))
                if prev_sky is not None:
                    bm_sky.faces.new((prev_sky[0], v0, v1, prev_sky[1]))
                prev_sky = (v0, v1)
    objs.append(make_mesh_obj("ArenaRoofSkylights", bm_sky, mat_skylight, smooth=True))

    # 6 symmetric interior steel portal trusses (NO center truss at x=0 blocking banner!)
    bm_truss = bmesh.new()
    bm_lamps = bmesh.new()
    truss_xs = (-17.5, -10.5, -3.5, 3.5, 10.5, 17.5)
    for tx in truss_xs:
        yf, yb = roof_half_depth_bounds(tx)
        y_start = max(-19.2, yf + 1.1)
        y_end = min(16.55, yb - 1.1)
        steps = 12
        pts_top = []
        pts_bot = []
        for i in range(steps + 1):
            y = y_start + (y_end - y_start) * (i / steps)
            zt = roof_height(tx, y) - 0.34
            pts_top.append(Vector((tx, y, zt)))
            pts_bot.append(Vector((tx, y, zt - 0.80)))
        for i in range(steps):
            add_box_between(bm_truss, pts_top[i], pts_top[i + 1], 0.34, 0.16)
            add_box_between(bm_truss, pts_bot[i], pts_bot[i + 1], 0.34, 0.16)
            if i % 2 == 0:
                add_box_between(bm_truss, pts_top[i], pts_bot[i], 0.22, 0.14)
        # Front knee brace & rear brace terminated flush at back wall (y=16.65, clear of banner!)
        add_box_between(bm_truss, pts_bot[0], Vector((tx, -19.25, 6.8)), 0.30, 0.34)
        add_box_between(bm_truss, pts_bot[-1], Vector((tx, 16.65, 9.2)), 0.28, 0.30)

        for ly in (-4.0, 2.5, 9.0):
            lz = roof_height(tx, ly) - 1.38
            add_cylinder_between(bm_truss, Vector((tx, ly, lz + 0.34)), Vector((tx, ly, lz + 0.08)), 0.03, 6)
            bmesh.ops.create_cone(
                bm_lamps,
                cap_ends=True,
                segments=12,
                radius1=0.34,
                radius2=0.18,
                depth=0.12,
                matrix=Matrix.Translation((tx, ly, lz)),
            )

    for pv in (0.18, 0.36, 0.54, 0.72, 0.86):
        for i in range(len(truss_xs) - 1):
            x0, x1 = truss_xs[i], truss_xs[i + 1]
            yf0, yb0 = roof_half_depth_bounds(x0)
            yf1, yb1 = roof_half_depth_bounds(x1)
            y0 = yf0 + pv * (yb0 - yf0)
            y1 = yf1 + pv * (yb1 - yf1)
            p0 = Vector((x0, y0, roof_height(x0, y0) - 0.52))
            p1 = Vector((x1, y1, roof_height(x1, y1) - 0.52))
            add_box_between(bm_truss, p0, p1, 0.16, 0.16)

    objs.append(make_mesh_obj("ArenaSteelTrusses", bm_truss, mat_truss, smooth=False))
    objs.append(make_mesh_obj("ArenaCeilingLamps", bm_lamps, mat_light_fixture, smooth=True))

    # Restored small translucent ocean-blue polycarbonate entrance canopy (clear below signboard!)
    bm_can = bmesh.new()
    bm_cf = bmesh.new()
    can_nx, can_ny = 18, 8
    cx_half = 7.8
    cy0, cy1 = -19.4, -24.2
    can_grid: list[list[bmesh.types.BMVert]] = []
    for ix in range(can_nx + 1):
        x = -cx_half + (ix / can_nx) * 2.0 * cx_half
        row = []
        for iy in range(can_ny + 1):
            v = iy / can_ny
            y = cy0 + v * (cy1 - cy0)
            z = 4.20 - 0.60 * (v ** 1.2) + 0.12 * math.sin(v * math.pi)
            row.append(bm_can.verts.new((x, y, z)))
        can_grid.append(row)
    for ix in range(can_nx):
        for iy in range(can_ny):
            bm_can.faces.new((
                can_grid[ix][iy],
                can_grid[ix + 1][iy],
                can_grid[ix + 1][iy + 1],
                can_grid[ix][iy + 1],
            ))
    for rx in (-7.4, -3.7, 0.0, 3.7, 7.4):
        pts = [
            Vector((rx, cy0 + (v / 6) * (cy1 - cy0), 4.18 - 0.60 * ((v / 6) ** 1.2) + 0.12 * math.sin((v / 6) * math.pi)))
            for v in range(7)
        ]
        for i in range(6):
            add_box_between(bm_cf, pts[i], pts[i + 1], 0.10, 0.13)
        if abs(rx) > 1.0:
            add_cylinder_between(bm_cf, Vector((rx, cy0, 4.92)), Vector((rx, cy0 + 0.65 * (cy1 - cy0), 3.92)), 0.036, 8)
    add_box_between(bm_cf, Vector((-cx_half, cy1, 3.60)), Vector((cx_half, cy1, 3.60)), 0.12, 0.12)

    objs.append(make_mesh_obj("EntranceCanopyGlass", bm_can, mat_canopy_glass, smooth=True))
    objs.append(make_mesh_obj("EntranceCanopyFrame", bm_cf, mat_canopy_frame, smooth=False))

    save_and_export("arena_roof_and_trusses", objs)


# ---------------------------------------------------------------------------
# 2. Upgraded Ergonomic Molded Stadium Seat (single mesh for ThinInstancing)
# ---------------------------------------------------------------------------
def build_stadium_seat() -> None:
    reset_scene()
    mat_shell = make_material("SeatShellBase", (0.94, 0.95, 0.97, 1.0), roughness=0.30, metallic=0.06)

    bm = bmesh.new()
    pan_w = 0.48
    pan_d = 0.40
    nx, ny = 8, 6
    verts_top = []
    verts_bot = []
    thick = 0.042
    for ix in range(nx + 1):
        u = (ix / nx) * 2.0 - 1.0
        x = u * (pan_w * 0.5)
        rt = []
        rb = []
        for iy in range(ny + 1):
            v = iy / ny
            y = -0.15 + v * pan_d
            cup = 0.032 * (u * u)
            lip = -0.028 * (((v - 0.86) / 0.14) ** 2) if v > 0.86 else 0.0
            slope = 0.02 * v
            z = 0.13 + cup + slope + lip
            rt.append(bm.verts.new((x, y, z)))
            rb.append(bm.verts.new((x, y, z - thick)))
        verts_top.append(rt)
        verts_bot.append(rb)
    for ix in range(nx):
        for iy in range(ny):
            bm.faces.new((verts_top[ix][iy], verts_top[ix + 1][iy], verts_top[ix + 1][iy + 1], verts_top[ix][iy + 1]))
            bm.faces.new((verts_bot[ix][iy], verts_bot[ix][iy + 1], verts_bot[ix + 1][iy + 1], verts_bot[ix + 1][iy]))
    for ix in range(nx):
        bm.faces.new((verts_top[ix][0], verts_bot[ix][0], verts_bot[ix + 1][0], verts_top[ix + 1][0]))
        bm.faces.new((verts_top[ix][ny], verts_top[ix + 1][ny], verts_bot[ix + 1][ny], verts_bot[ix][ny]))
    for iy in range(ny):
        bm.faces.new((verts_top[0][iy], verts_top[0][iy + 1], verts_bot[0][iy + 1], verts_bot[0][iy]))
        bm.faces.new((verts_top[nx][iy], verts_bot[nx][iy], verts_bot[nx][iy + 1], verts_top[nx][iy + 1]))

    # Contoured backrest with raised side wings & subtle lumbar rib
    bt_f = []
    bt_b = []
    for ix in range(nx + 1):
        u = (ix / nx) * 2.0 - 1.0
        x = u * (pan_w * 0.5)
        rf = []
        rb = []
        for iz in range(8):
            v = iz / 7.0
            wrap = 0.068 * (u * u)
            recline = -0.105 * v
            taper = 1.0 - 0.14 * (v ** 3)
            rib = -0.012 if 0.34 < v < 0.44 or 0.56 < v < 0.66 else 0.0
            z = 0.11 + v * 0.36
            y = -0.15 + wrap + recline + rib
            rf.append(bm.verts.new((x * taper, y, z)))
            rb.append(bm.verts.new((x * taper, y - 0.040, z)))
        bt_f.append(rf)
        bt_b.append(rb)
    for ix in range(nx):
        for iz in range(7):
            bm.faces.new((bt_f[ix][iz], bt_f[ix][iz + 1], bt_f[ix + 1][iz + 1], bt_f[ix + 1][iz]))
            bm.faces.new((bt_b[ix][iz], bt_b[ix + 1][iz], bt_b[ix + 1][iz + 1], bt_b[ix][iz + 1]))
    for ix in range(nx):
        bm.faces.new((bt_f[ix][7], bt_b[ix][7], bt_b[ix + 1][7], bt_f[ix + 1][7]))
    for iz in range(7):
        bm.faces.new((bt_f[0][iz], bt_b[0][iz], bt_b[0][iz + 1], bt_f[0][iz + 1]))
        bm.faces.new((bt_f[nx][iz], bt_f[nx][iz + 1], bt_b[nx][iz + 1], bt_b[nx][iz]))

    # Recessed mounting pedestal resting at Z = 0
    bmesh.ops.create_cube(
        bm,
        size=1.0,
        matrix=Matrix.Translation((0.0, 0.01, 0.055)) @ Matrix.Diagonal((0.24, 0.22, 0.11, 1.0)),
    )

    obj = make_mesh_obj("StadiumSeat", bm, mat_shell, smooth=True, edge_split_deg=42)
    save_and_export("stadium_seat", [obj])


# ---------------------------------------------------------------------------
# 3. Authentic 4-Seat Team Bench (khandai-1.jpg) - faces +Y (Babylon -Z)
# ---------------------------------------------------------------------------
def build_player_bench() -> None:
    reset_scene()
    mat_frame = make_material("BenchSteelDark", (0.20, 0.24, 0.29, 1.0), roughness=0.40, metallic=0.68)
    mat_seat = make_material("BenchSeatNavy", (0.09, 0.20, 0.44, 1.0), roughness=0.34, metallic=0.08)
    mat_accent = make_material("BenchTrimSilver", (0.72, 0.76, 0.80, 1.0), roughness=0.30, metallic=0.80)

    bm_f = bmesh.new()
    bm_s = bmesh.new()
    bm_a = bmesh.new()

    # Main horizontal beam + 2 splayed leg assemblies
    add_box_between(bm_f, Vector((-1.14, 0.0, 0.36)), Vector((1.14, 0.0, 0.36)), 0.08, 0.08)
    for lx in (-0.88, 0.88):
        add_box_between(bm_f, Vector((lx, -0.24, 0.04)), Vector((lx, 0.24, 0.04)), 0.07, 0.06)
        add_box_between(bm_f, Vector((lx, -0.18, 0.05)), Vector((lx, -0.02, 0.36)), 0.06, 0.06)
        add_box_between(bm_f, Vector((lx, 0.18, 0.05)), Vector((lx, 0.02, 0.36)), 0.06, 0.06)
        # Floor anchor caps
        for fy in (-0.23, 0.23):
            bmesh.ops.create_cube(
                bm_a,
                size=1.0,
                matrix=Matrix.Translation((lx, fy, 0.015)) @ Matrix.Diagonal((0.11, 0.10, 0.03, 1.0)),
            )

    # 4 contoured bucket seats mounted side-by-side
    for sx in (-0.90, -0.30, 0.30, 0.90):
        # Curved seat pan
        bmesh.ops.create_cube(
            bm_s,
            size=1.0,
            matrix=Matrix.Translation((sx, 0.04, 0.43)) @ Matrix.Diagonal((0.46, 0.40, 0.055, 1.0)),
        )
        # Front lip
        bmesh.ops.create_cube(
            bm_s,
            size=1.0,
            matrix=Matrix.Translation((sx, 0.23, 0.40)) @ Euler((math.radians(32), 0, 0)).to_matrix().to_4x4() @ Matrix.Diagonal((0.44, 0.09, 0.045, 1.0)),
        )
        # Slightly reclined contoured backrest
        bmesh.ops.create_cube(
            bm_s,
            size=1.0,
            matrix=Matrix.Translation((sx, -0.16, 0.65)) @ Euler((math.radians(-12), 0, 0)).to_matrix().to_4x4() @ Matrix.Diagonal((0.46, 0.055, 0.40, 1.0)),
        )
        # Side bolsters
        for side in (-0.22, 0.22):
            bmesh.ops.create_cube(
                bm_s,
                size=1.0,
                matrix=Matrix.Translation((sx + side, -0.13, 0.63)) @ Euler((math.radians(-12), 0, 0)).to_matrix().to_4x4() @ Matrix.Diagonal((0.045, 0.08, 0.34, 1.0)),
            )
        # Support spine bracket behind seat
        add_box_between(bm_f, Vector((sx, -0.02, 0.36)), Vector((sx, -0.17, 0.60)), 0.06, 0.04)

    objs = [
        make_mesh_obj("PlayerBenchFrame", bm_f, mat_frame, smooth=False),
        make_mesh_obj("PlayerBenchSeats", bm_s, mat_seat, smooth=True, edge_split_deg=40),
        make_mesh_obj("PlayerBenchTrim", bm_a, mat_accent, smooth=False),
    ]
    save_and_export("player_bench", objs)


# ---------------------------------------------------------------------------
# 4. Evaporative Industrial Air Cooler (khandai-1.jpg) - faces +Y (Babylon -Z)
# ---------------------------------------------------------------------------
def build_air_cooler() -> None:
    reset_scene()
    mat_body = make_material("CoolerBodyWhiteGray", (0.86, 0.89, 0.92, 1.0), roughness=0.38, metallic=0.12)
    mat_trim = make_material("CoolerTrimSlate", (0.30, 0.35, 0.40, 1.0), roughness=0.45, metallic=0.25)
    mat_grille = make_material("CoolerGrilleDark", (0.14, 0.17, 0.22, 1.0), roughness=0.65, metallic=0.25)
    mat_pad = make_material("CoolerHoneycombBlue", (0.16, 0.44, 0.58, 1.0), roughness=0.82)
    mat_panel = make_material("CoolerControlAccent", (0.06, 0.68, 0.86, 1.0), roughness=0.22)

    bm_body = bmesh.new()
    bm_trim = bmesh.new()
    bm_gr = bmesh.new()
    bm_pad = bmesh.new()
    bm_pan = bmesh.new()

    # 4 black caster wheels at base (z = 0..0.11)
    for wx in (-0.32, 0.32):
        for wy in (-0.21, 0.21):
            bmesh.ops.create_cone(
                bm_gr,
                cap_ends=True,
                segments=12,
                radius1=0.055,
                radius2=0.055,
                depth=0.045,
                matrix=Matrix.Translation((wx, wy, 0.055)) @ Euler((0, math.radians(90), 0)).to_matrix().to_4x4(),
            )

    # Lower water tank cabinet (wider skirt)
    bmesh.ops.create_cube(
        bm_body,
        size=1.0,
        matrix=Matrix.Translation((0, 0, 0.36)) @ Matrix.Diagonal((0.86, 0.60, 0.50, 1.0)),
    )
    # Upper blower housing
    bmesh.ops.create_cube(
        bm_body,
        size=1.0,
        matrix=Matrix.Translation((0, 0, 1.06)) @ Matrix.Diagonal((0.82, 0.56, 0.90, 1.0)),
    )
    # Top sloped cap lid
    bmesh.ops.create_cube(
        bm_trim,
        size=1.0,
        matrix=Matrix.Translation((0, 0, 1.54)) @ Matrix.Diagonal((0.86, 0.60, 0.08, 1.0)),
    )
    # Dark waist seam separating tank & upper blower
    bmesh.ops.create_cube(
        bm_trim,
        size=1.0,
        matrix=Matrix.Translation((0, 0, 0.62)) @ Matrix.Diagonal((0.87, 0.61, 0.05, 1.0)),
    )

    # Recessed front dark air-outlet louver cavity (+Y side!)
    bmesh.ops.create_cube(
        bm_gr,
        size=1.0,
        matrix=Matrix.Translation((0, 0.278, 1.05)) @ Matrix.Diagonal((0.68, 0.04, 0.66, 1.0)),
    )
    # Horizontal white/gray louver slats across front fan grille
    for i in range(9):
        sz = 0.77 + i * 0.070
        bmesh.ops.create_cube(
            bm_body,
            size=1.0,
            matrix=Matrix.Translation((0, 0.30, sz)) @ Euler((math.radians(18), 0, 0)).to_matrix().to_4x4() @ Matrix.Diagonal((0.66, 0.025, 0.022, 1.0)),
        )
    # Vertical center louver rib
    bmesh.ops.create_cube(
        bm_trim,
        size=1.0,
        matrix=Matrix.Translation((0, 0.30, 1.05)) @ Matrix.Diagonal((0.026, 0.03, 0.66, 1.0)),
    )

    # Control panel bezel + cyan LED display near top front
    bmesh.ops.create_cube(
        bm_trim,
        size=1.0,
        matrix=Matrix.Translation((0, 0.282, 1.44)) @ Matrix.Diagonal((0.52, 0.035, 0.095, 1.0)),
    )
    bmesh.ops.create_cube(
        bm_pan,
        size=1.0,
        matrix=Matrix.Translation((-0.08, 0.298, 1.44)) @ Matrix.Diagonal((0.20, 0.015, 0.048, 1.0)),
    )
    for bx in (0.10, 0.16, 0.22):
        bmesh.ops.create_cone(
            bm_pan,
            cap_ends=True,
            segments=8,
            radius1=0.018,
            radius2=0.018,
            depth=0.02,
            matrix=Matrix.Translation((bx, 0.298, 1.44)) @ Euler((math.radians(90), 0, 0)).to_matrix().to_4x4(),
        )

    # Water level slot window on lower front tank
    bmesh.ops.create_cube(
        bm_pan,
        size=1.0,
        matrix=Matrix.Translation((0, 0.302, 0.36)) @ Matrix.Diagonal((0.12, 0.015, 0.26, 1.0)),
    )

    # Side & back honeycomb cooling pad panels (left, right, rear)
    for sx in (-0.415, 0.415):
        bmesh.ops.create_cube(
            bm_pad,
            size=1.0,
            matrix=Matrix.Translation((sx, -0.02, 1.06)) @ Matrix.Diagonal((0.03, 0.42, 0.68, 1.0)),
        )
    bmesh.ops.create_cube(
        bm_pad,
        size=1.0,
        matrix=Matrix.Translation((0, -0.285, 1.06)) @ Matrix.Diagonal((0.66, 0.03, 0.68, 1.0)),
    )

    objs = [
        make_mesh_obj("CoolerBody", bm_body, mat_body, smooth=False),
        make_mesh_obj("CoolerTrim", bm_trim, mat_trim, smooth=False),
        make_mesh_obj("CoolerGrille", bm_gr, mat_grille, smooth=False),
        make_mesh_obj("CoolerPads", bm_pad, mat_pad, smooth=False),
        make_mesh_obj("CoolerPanel", bm_pan, mat_panel, smooth=False),
    ]
    save_and_export("air_cooler", objs)


# ---------------------------------------------------------------------------
# 5. Curved Exterior Staircase with Dark Gray Railings & Step Nosing
# ---------------------------------------------------------------------------
def build_curved_exterior_stair() -> None:
    """
    Quarter-circle curved staircase rising from Z = 0 (green apron Y = 0.75)
    up to Z = 5.45 (exterior 2nd-floor balcony Y = 6.20).
    """
    reset_scene()
    mat_concrete = make_material("StairConcrete", (0.76, 0.79, 0.82, 1.0), roughness=0.80)
    mat_nosing = make_material("StairNosingDark", (0.36, 0.42, 0.48, 1.0), roughness=0.72)
    mat_rail = make_material("StairRailGray", (0.32, 0.38, 0.44, 1.0), roughness=0.35, metallic=0.78)
    mat_cyan_col = make_material("StairSupportCyan", (0.18, 0.64, 0.82, 1.0), roughness=0.55)

    bm_steps = bmesh.new()
    bm_nose = bmesh.new()
    bm_rail = bmesh.new()
    bm_col = bmesh.new()

    inner_r = 2.6
    outer_r = 4.8
    num_steps = 22
    total_h = 5.45
    arc_start = math.radians(-8)
    arc_end = math.radians(90)

    for i in range(num_steps):
        t0 = i / num_steps
        t1 = (i + 1) / num_steps
        a0 = arc_start + t0 * (arc_end - arc_start)
        a1 = arc_start + t1 * (arc_end - arc_start)
        z_top = t1 * total_h
        z_bot = max(0.0, t0 * total_h - 0.36)

        # Mirrored X (-r*cos(a)) so Babylon (+X true left when facing -Z) matches cleanly!
        p00_t = Vector((-inner_r * math.cos(a0), inner_r * math.sin(a0), z_top))
        p10_t = Vector((-outer_r * math.cos(a0), outer_r * math.sin(a0), z_top))
        p11_t = Vector((-outer_r * math.cos(a1), outer_r * math.sin(a1), z_top))
        p01_t = Vector((-inner_r * math.cos(a1), inner_r * math.sin(a1), z_top))

        p00_b = Vector((p00_t.x, p00_t.y, z_bot))
        p10_b = Vector((p10_t.x, p10_t.y, z_bot))
        p11_b = Vector((p11_t.x, p11_t.y, z_bot))
        p01_b = Vector((p01_t.x, p01_t.y, z_bot))

        vt = [bm_steps.verts.new(p) for p in (p00_t, p10_t, p11_t, p01_t)]
        vb = [bm_steps.verts.new(p) for p in (p00_b, p10_b, p11_b, p01_b)]

        bm_steps.faces.new((vt[0], vt[3], vt[2], vt[1]))
        bm_steps.faces.new((vb[0], vb[1], vb[2], vb[3]))
        bm_steps.faces.new((vt[0], vt[1], vb[1], vb[0]))
        bm_steps.faces.new((vt[1], vt[2], vb[2], vb[1]))
        bm_steps.faces.new((vt[2], vt[3], vb[3], vb[2]))
        bm_steps.faces.new((vt[3], vt[0], vb[0], vb[3]))

        add_box_between(
            bm_nose,
            Vector((-inner_r * math.cos(a0), inner_r * math.sin(a0), z_top + 0.01)),
            Vector((-outer_r * math.cos(a0), outer_r * math.sin(a0), z_top + 0.01)),
            0.09,
            0.035,
        )

    for r in (inner_r + 0.08, outer_r - 0.08):
        prev_hi = prev_mid = prev_lo = None
        for i in range(num_steps + 1):
            t = i / num_steps
            a = arc_start + t * (arc_end - arc_start)
            z_base = t * total_h
            p_base = Vector((-r * math.cos(a), r * math.sin(a), z_base))
            p_hi = p_base + Vector((0, 0, 1.02))
            p_mid = p_base + Vector((0, 0, 0.56))
            p_lo = p_base + Vector((0, 0, 0.18))
            if i % 2 == 0 or i == num_steps:
                add_cylinder_between(bm_rail, p_base, p_hi, 0.032, 8)
            if prev_hi is not None:
                add_cylinder_between(bm_rail, prev_hi, p_hi, 0.042, 8)
                add_cylinder_between(bm_rail, prev_mid, p_mid, 0.026, 6)
                add_cylinder_between(bm_rail, prev_lo, p_lo, 0.024, 6)
            prev_hi, prev_mid, prev_lo = p_hi, p_mid, p_lo

    for frac in (0.48, 0.90):
        a = arc_start + frac * (arc_end - arc_start)
        cr = (inner_r + outer_r) * 0.52
        add_cylinder_between(
            bm_col,
            Vector((-cr * math.cos(a), cr * math.sin(a), 0.0)),
            Vector((-cr * math.cos(a), cr * math.sin(a), total_h * frac - 0.12)),
            0.34,
            12,
        )

    objs = [
        make_mesh_obj("CurvedStairConcrete", bm_steps, mat_concrete, smooth=False),
        make_mesh_obj("CurvedStairNosing", bm_nose, mat_nosing, smooth=False),
        make_mesh_obj("CurvedStairRails", bm_rail, mat_rail, smooth=True),
        make_mesh_obj("CurvedStairColumns", bm_col, mat_cyan_col, smooth=True),
    ]
    save_and_export("curved_exterior_stair", objs)


# ---------------------------------------------------------------------------
# 6. Futsal Goal, Basketball Hoop, Badminton Net (kept crisp & faithful)
# ---------------------------------------------------------------------------
def build_futsal_goal() -> None:
    reset_scene()
    mat_frame = make_material("GoalWhiteMetal", (0.95, 0.96, 0.98, 1.0), roughness=0.30, metallic=0.35)
    mat_net = make_material("GoalNetWhite", (0.92, 0.95, 0.98, 0.44), roughness=0.85, double_sided=True)

    bm_f = bmesh.new()
    bm_n = bmesh.new()
    hw, h, d_top, d_bot, r_post = 1.50, 2.00, 0.65, 1.10, 0.048

    add_cylinder_between(bm_f, Vector((-hw, 0, 0)), Vector((-hw, 0, h)), r_post, 10)
    add_cylinder_between(bm_f, Vector((hw, 0, 0)), Vector((hw, 0, h)), r_post, 10)
    add_cylinder_between(bm_f, Vector((-hw, 0, h)), Vector((hw, 0, h)), r_post, 10)
    add_cylinder_between(bm_f, Vector((-hw, 0, h)), Vector((-hw, d_top, h)), 0.032, 8)
    add_cylinder_between(bm_f, Vector((hw, 0, h)), Vector((hw, d_top, h)), 0.032, 8)
    add_cylinder_between(bm_f, Vector((-hw, d_top, h)), Vector((hw, d_top, h)), 0.032, 8)
    add_cylinder_between(bm_f, Vector((-hw, d_top, h)), Vector((-hw, d_bot, 0.03)), 0.03, 8)
    add_cylinder_between(bm_f, Vector((hw, d_top, h)), Vector((hw, d_bot, 0.03)), 0.03, 8)
    add_cylinder_between(bm_f, Vector((-hw, 0, 0.03)), Vector((-hw, d_bot, 0.03)), 0.03, 8)
    add_cylinder_between(bm_f, Vector((hw, 0, 0.03)), Vector((hw, d_bot, 0.03)), 0.03, 8)
    add_cylinder_between(bm_f, Vector((-hw, d_bot, 0.03)), Vector((hw, d_bot, 0.03)), 0.03, 8)

    def quad(p0, p1, p2, p3):
        bm_n.faces.new([bm_n.verts.new(p) for p in (p0, p1, p2, p3)])

    quad(Vector((-hw, 0, h)), Vector((hw, 0, h)), Vector((hw, d_top, h)), Vector((-hw, d_top, h)))
    quad(Vector((-hw, d_top, h)), Vector((hw, d_top, h)), Vector((hw, d_bot, 0)), Vector((-hw, d_bot, 0)))
    quad(Vector((-hw, 0, 0)), Vector((-hw, 0, h)), Vector((-hw, d_top, h)), Vector((-hw, d_bot, 0)))
    quad(Vector((hw, 0, 0)), Vector((hw, d_bot, 0)), Vector((hw, d_top, h)), Vector((hw, 0, h)))

    save_and_export("futsal_goal", [
        make_mesh_obj("FutsalGoalFrame", bm_f, mat_frame, smooth=True),
        make_mesh_obj("FutsalGoalNet", bm_n, mat_net, smooth=False),
    ])


def build_basketball_hoop() -> None:
    reset_scene()
    mat_white = make_material("HoopWhiteSteel", (0.94, 0.96, 0.98, 1.0), roughness=0.35, metallic=0.35)
    mat_pad = make_material("HoopBasePad", (0.10, 0.34, 0.72, 1.0), roughness=0.65)
    mat_glass = make_material("HoopBackboardGlass", (0.86, 0.94, 0.99, 0.45), roughness=0.12, double_sided=True)
    mat_rim = make_material("HoopOrangeRim", (0.92, 0.30, 0.08, 1.0), roughness=0.32, metallic=0.50)
    mat_net = make_material("HoopNetWhite", (0.96, 0.96, 0.96, 0.78), roughness=0.85, double_sided=True)

    bm_w, bm_p, bm_g, bm_r, bm_n = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()

    bmesh.ops.create_cube(
        bm_p,
        size=1.0,
        matrix=Matrix.Translation((0.0, 1.25, 0.32)) @ Matrix.Diagonal((1.05, 1.55, 0.64, 1.0)),
    )
    add_box_between(bm_w, Vector((0, 0.85, 0.55)), Vector((0, 0.58, 3.35)), 0.14, 0.14)
    add_box_between(bm_w, Vector((0, 0.58, 3.30)), Vector((0, -0.58, 3.30)), 0.12, 0.12)
    add_cylinder_between(bm_w, Vector((-0.55, 0.58, 3.30)), Vector((-0.55, -0.56, 3.30)), 0.025, 6)
    add_cylinder_between(bm_w, Vector((0.55, 0.58, 3.30)), Vector((0.55, -0.56, 3.30)), 0.025, 6)
    add_cylinder_between(bm_w, Vector((0, 1.55, 0.60)), Vector((0, 0.66, 2.55)), 0.032, 8)
    add_cylinder_between(bm_w, Vector((-0.38, 1.55, 0.60)), Vector((-0.08, 0.66, 2.55)), 0.024, 6)
    add_cylinder_between(bm_w, Vector((0.38, 1.55, 0.60)), Vector((0.08, 0.66, 2.55)), 0.024, 6)

    by, bw, bh, bz = -0.60, 1.80, 1.05, 3.42
    bmesh.ops.create_cube(
        bm_g,
        size=1.0,
        matrix=Matrix.Translation((0.0, by, bz)) @ Matrix.Diagonal((bw - 0.08, 0.03, bh - 0.08, 1.0)),
    )
    add_box_between(bm_w, Vector((-bw/2, by, bz - bh/2)), Vector((bw/2, by, bz - bh/2)), 0.055, 0.055)
    add_box_between(bm_w, Vector((-bw/2, by, bz + bh/2)), Vector((bw/2, by, bz + bh/2)), 0.055, 0.055)
    add_box_between(bm_w, Vector((-bw/2, by, bz - bh/2)), Vector((-bw/2, by, bz + bh/2)), 0.055, 0.055)
    add_box_between(bm_w, Vector((bw/2, by, bz - bh/2)), Vector((bw/2, by, bz + bh/2)), 0.055, 0.055)
    sq_w, sq_h, sq_z = 0.59, 0.45, 3.27
    add_box_between(bm_r, Vector((-sq_w/2, by - 0.018, sq_z - sq_h/2)), Vector((sq_w/2, by - 0.018, sq_z - sq_h/2)), 0.03, 0.03)
    add_box_between(bm_r, Vector((-sq_w/2, by - 0.018, sq_z + sq_h/2)), Vector((sq_w/2, by - 0.018, sq_z + sq_h/2)), 0.03, 0.03)
    add_box_between(bm_r, Vector((-sq_w/2, by - 0.018, sq_z - sq_h/2)), Vector((-sq_w/2, by - 0.018, sq_z + sq_h/2)), 0.03, 0.03)
    add_box_between(bm_r, Vector((sq_w/2, by - 0.018, sq_z - sq_h/2)), Vector((sq_w/2, by - 0.018, sq_z + sq_h/2)), 0.03, 0.03)

    ry, rz, rad = -0.96, 3.05, 0.23
    for i in range(14):
        a0 = (i / 14) * 2.0 * math.pi
        a1 = ((i + 1) / 14) * 2.0 * math.pi
        add_cylinder_between(
            bm_r,
            Vector((rad * math.cos(a0), ry + rad * math.sin(a0), rz)),
            Vector((rad * math.cos(a1), ry + rad * math.sin(a1), rz)),
            0.016,
            6,
        )
    add_box_between(bm_r, Vector((0, by, rz)), Vector((0, ry + rad, rz)), 0.08, 0.035)
    bmesh.ops.create_cone(
        bm_n,
        cap_ends=False,
        segments=12,
        radius1=0.14,
        radius2=0.22,
        depth=0.40,
        matrix=Matrix.Translation((0.0, ry, rz - 0.21)),
    )

    save_and_export("basketball_hoop", [
        make_mesh_obj("HoopSteel", bm_w, mat_white, smooth=False),
        make_mesh_obj("HoopPad", bm_p, mat_pad, smooth=False),
        make_mesh_obj("HoopBackboard", bm_g, mat_glass, smooth=False),
        make_mesh_obj("HoopRim", bm_r, mat_rim, smooth=True),
        make_mesh_obj("HoopNet", bm_n, mat_net, smooth=True),
    ])


def build_badminton_net() -> None:
    reset_scene()
    mat_blue = make_material("BadmintonPostBlue", (0.09, 0.34, 0.72, 1.0), roughness=0.42, metallic=0.35)
    mat_tape = make_material("BadmintonTapeWhite", (0.97, 0.97, 0.98, 1.0), roughness=0.65)
    mat_net = make_material("BadmintonNetDark", (0.14, 0.17, 0.22, 0.56), roughness=0.88, double_sided=True)

    bm_b, bm_t, bm_n = bmesh.new(), bmesh.new(), bmesh.new()
    hw, h_post = 3.05, 1.55
    for sx in (-hw, hw):
        bmesh.ops.create_cube(
            bm_b,
            size=1.0,
            matrix=Matrix.Translation((sx, 0.0, 0.06)) @ Matrix.Diagonal((0.36, 0.72, 0.12, 1.0)),
        )
        add_cylinder_between(bm_b, Vector((sx, 0, 0.08)), Vector((sx, 0, h_post)), 0.025, 8)
        add_cylinder_between(bm_b, Vector((sx, -0.26, 0.10)), Vector((sx, 0, 0.55)), 0.015, 6)
        add_cylinder_between(bm_b, Vector((sx, 0.26, 0.10)), Vector((sx, 0, 0.55)), 0.015, 6)

    add_box_between(bm_t, Vector((-hw, 0, h_post - 0.02)), Vector((hw, 0, h_post - 0.02)), 0.025, 0.055)
    bm_n.faces.new([
        bm_n.verts.new(Vector((-hw, 0, 0.79))),
        bm_n.verts.new(Vector((hw, 0, 0.79))),
        bm_n.verts.new(Vector((hw, 0, h_post - 0.04))),
        bm_n.verts.new(Vector((-hw, 0, h_post - 0.04))),
    ])

    save_and_export("badminton_net", [
        make_mesh_obj("BadmintonPosts", bm_b, mat_blue, smooth=True),
        make_mesh_obj("BadmintonTape", bm_t, mat_tape, smooth=False),
        make_mesh_obj("BadmintonNet", bm_n, mat_net, smooth=False),
    ])


# ---------------------------------------------------------------------------
# 7. Upgraded Detailed Tropical Campus Tree
# ---------------------------------------------------------------------------
def build_campus_tree() -> None:
    reset_scene()
    mat_bark = make_material("TreeBarkWarm", (0.39, 0.26, 0.17, 1.0), roughness=0.92)
    mat_leaf_deep = make_material("TreeLeafDeep", (0.12, 0.39, 0.16, 1.0), roughness=0.82)
    mat_leaf_mid = make_material("TreeLeafMid", (0.19, 0.53, 0.20, 1.0), roughness=0.78)
    mat_leaf_bright = make_material("TreeLeafBright", (0.30, 0.66, 0.25, 1.0), roughness=0.74)
    mat_leaf_sun = make_material("TreeLeafSun", (0.44, 0.74, 0.28, 1.0), roughness=0.72)

    bm_bark = bmesh.new()
    # Flared root buttresses
    for i in range(4):
        a = i * math.pi * 0.5 + 0.35
        add_cylinder_between(
            bm_bark,
            Vector((0.68 * math.cos(a), 0.68 * math.sin(a), 0.0)),
            Vector((0.16 * math.cos(a), 0.16 * math.sin(a), 0.85)),
            0.14,
            7,
        )
    # Curved segmented trunk
    pts = [
        (Vector((0.0, 0.0, 0.0)), 0.36),
        (Vector((0.06, 0.02, 1.25)), 0.26),
        (Vector((0.12, -0.06, 2.50)), 0.21),
        (Vector((0.04, 0.04, 3.80)), 0.16),
    ]
    for i in range(len(pts) - 1):
        p0, r0 = pts[i]
        p1, r1 = pts[i + 1]
        diff = p1 - p0
        quat = Vector((0, 0, 1)).rotation_difference(diff.normalized())
        bmesh.ops.create_cone(
            bm_bark,
            cap_ends=True,
            segments=9,
            radius1=r0,
            radius2=r1,
            depth=diff.length + 0.08,
            matrix=Matrix.Translation((p0 + p1) * 0.5) @ quat.to_matrix().to_4x4(),
        )
    # 4 primary spreading limbs + twigs
    limbs = [
        (Vector((0.06, -0.02, 2.9)), Vector((1.25, 0.55, 4.35)), 0.11),
        (Vector((0.05, 0.03, 3.0)), Vector((-1.15, 0.62, 4.45)), 0.10),
        (Vector((0.08, -0.04, 3.1)), Vector((0.35, -1.25, 4.55)), 0.10),
        (Vector((0.04, 0.04, 3.4)), Vector((-0.45, -0.85, 5.15)), 0.085),
    ]
    for p0, p1, r in limbs:
        add_cylinder_between(bm_bark, p0, p1, r, 7)

    def lobe(name: str, c: tuple[float, float, float], s: tuple[float, float, float], mat: bpy.types.Material):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in bm.verts:
            wob = 1.0 + 0.11 * math.sin(v.co.x * 3.3 + c[0]) * math.cos(v.co.y * 2.9 + c[1])
            v.co.x *= s[0] * wob
            v.co.y *= s[1] * wob
            v.co.z *= s[2] * wob
            v.co += Vector(c)
        return make_mesh_obj(name, bm, mat, smooth=False)

    objs = [
        make_mesh_obj("TreeTrunk", bm_bark, mat_bark, smooth=False),
        lobe("LeafCore", (0.0, 0.0, 4.85), (1.95, 1.85, 1.25), mat_leaf_deep),
        lobe("LeafEast", (1.45, 0.58, 4.55), (1.35, 1.25, 1.00), mat_leaf_mid),
        lobe("LeafWest", (-1.35, 0.65, 4.65), (1.35, 1.28, 1.05), mat_leaf_mid),
        lobe("LeafSouth", (0.32, -1.35, 4.65), (1.30, 1.18, 0.96), mat_leaf_bright),
        lobe("LeafNorth", (-0.25, 1.45, 4.72), (1.28, 1.20, 0.95), mat_leaf_deep),
        lobe("LeafMidTop", (0.55, 0.35, 5.78), (1.32, 1.22, 0.95), mat_leaf_bright),
        lobe("LeafMidTopW", (-0.62, -0.45, 5.65), (1.22, 1.18, 0.90), mat_leaf_mid),
        lobe("LeafCrown", (0.10, 0.05, 6.55), (1.05, 1.00, 0.78), mat_leaf_sun),
    ]
    save_and_export("campus_tree", objs)


# ---------------------------------------------------------------------------
# 8. NEW: Ornamental Campus Shrub Cluster with Flowers (for brick planters)
# ---------------------------------------------------------------------------
def build_campus_bush() -> None:
    reset_scene()
    mat_g1 = make_material("BushGreenDeep", (0.16, 0.45, 0.18, 1.0), roughness=0.84)
    mat_g2 = make_material("BushGreenFresh", (0.28, 0.62, 0.24, 1.0), roughness=0.78)
    mat_flower_y = make_material("FlowerYellow", (0.98, 0.80, 0.18, 1.0), roughness=0.65)
    mat_flower_c = make_material("FlowerCoral", (0.96, 0.42, 0.34, 1.0), roughness=0.65)

    def mound(name, c, s, mat):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for v in bm.verts:
            v.co.x *= s[0]
            v.co.y *= s[1]
            v.co.z = max(0.0, v.co.z * s[2] + c[2])
            v.co.x += c[0]
            v.co.y += c[1]
        return make_mesh_obj(name, bm, mat, smooth=False)

    bm_fy, bm_fc = bmesh.new(), bmesh.new()
    for p in ((0.18, 0.28, 0.56), (-0.28, 0.16, 0.60), (0.45, -0.18, 0.48), (-0.08, -0.32, 0.52)):
        bmesh.ops.create_icosphere(bm_fy, subdivisions=1, radius=0.065, matrix=Matrix.Translation(p))
    for p in ((-0.44, -0.08, 0.48), (0.04, 0.10, 0.72), (0.34, 0.22, 0.44)):
        bmesh.ops.create_icosphere(bm_fc, subdivisions=1, radius=0.060, matrix=Matrix.Translation(p))

    objs = [
        mound("BushCore", (0.0, 0.0, 0.26), (0.58, 0.50, 0.46), mat_g1),
        mound("BushLeft", (-0.42, 0.08, 0.22), (0.40, 0.38, 0.34), mat_g2),
        mound("BushRight", (0.44, -0.06, 0.20), (0.38, 0.36, 0.34), mat_g2),
        mound("BushFront", (0.08, 0.26, 0.20), (0.34, 0.30, 0.30), mat_g1),
        mound("BushTop", (-0.06, -0.04, 0.40), (0.34, 0.32, 0.32), mat_g2),
        make_mesh_obj("BushFlowersYellow", bm_fy, mat_flower_y, smooth=False),
        make_mesh_obj("BushFlowersCoral", bm_fc, mat_flower_c, smooth=False),
    ]
    save_and_export("campus_bush", objs)


# ---------------------------------------------------------------------------
# 9. NEW: Campus Park Lamp Post
# ---------------------------------------------------------------------------
def build_campus_lamp() -> None:
    reset_scene()
    mat_pole = make_material("LampPoleDark", (0.20, 0.25, 0.30, 1.0), roughness=0.38, metallic=0.72)
    mat_globe = make_material("LampGlobeWarm", (1.0, 0.96, 0.84, 0.94), roughness=0.18)

    bm_p, bm_g = bmesh.new(), bmesh.new()
    bmesh.ops.create_cone(bm_p, cap_ends=True, segments=10, radius1=0.18, radius2=0.12, depth=0.36, matrix=Matrix.Translation((0, 0, 0.18)))
    add_cylinder_between(bm_p, Vector((0, 0, 0.34)), Vector((0, 0, 3.25)), 0.055, 10)
    bmesh.ops.create_cone(bm_p, cap_ends=True, segments=10, radius1=0.11, radius2=0.07, depth=0.14, matrix=Matrix.Translation((0, 0, 3.30)))
    bmesh.ops.create_icosphere(bm_g, subdivisions=2, radius=0.22, matrix=Matrix.Translation((0, 0, 3.56)))
    bmesh.ops.create_cone(bm_p, cap_ends=True, segments=10, radius1=0.25, radius2=0.06, depth=0.10, matrix=Matrix.Translation((0, 0, 3.74)))

    save_and_export("campus_lamp", [
        make_mesh_obj("LampPole", bm_p, mat_pole, smooth=True),
        make_mesh_obj("LampGlobe", bm_g, mat_globe, smooth=True),
    ])


# ---------------------------------------------------------------------------
# 10. NEW: University Granite Park Bench (nhathidau-front1.jpg & back2.jpg)
# ---------------------------------------------------------------------------
def build_stone_bench() -> None:
    reset_scene()
    mat_granite = make_material("StoneBenchGranite", (0.78, 0.80, 0.82, 1.0), roughness=0.58)
    mat_leg = make_material("StoneBenchLeg", (0.58, 0.62, 0.66, 1.0), roughness=0.72)

    bm_g, bm_l = bmesh.new(), bmesh.new()
    # Seat slab (front edge +Y, back edge -Y)
    bmesh.ops.create_cube(bm_g, size=1.0, matrix=Matrix.Translation((0, 0.04, 0.44)) @ Matrix.Diagonal((1.76, 0.48, 0.07, 1.0)))
    # Backrest reclined BACKWARD (+14 deg around X moves top toward -Y, matching legs!)
    bmesh.ops.create_cube(bm_g, size=1.0, matrix=Matrix.Translation((0, -0.23, 0.72)) @ Euler((math.radians(14), 0, 0)).to_matrix().to_4x4() @ Matrix.Diagonal((1.76, 0.065, 0.38, 1.0)))
    # Two sculpted concrete side supports aligned flush beneath seat & backrest
    for sx in (-0.64, 0.64):
        bmesh.ops.create_cube(bm_l, size=1.0, matrix=Matrix.Translation((sx, 0.02, 0.21)) @ Matrix.Diagonal((0.12, 0.46, 0.42, 1.0)))
        bmesh.ops.create_cube(bm_l, size=1.0, matrix=Matrix.Translation((sx, -0.25, 0.58)) @ Euler((math.radians(14), 0, 0)).to_matrix().to_4x4() @ Matrix.Diagonal((0.10, 0.10, 0.36, 1.0)))

    save_and_export("stone_bench", [
        make_mesh_obj("StoneBenchTop", bm_g, mat_granite, smooth=False),
        make_mesh_obj("StoneBenchLegs", bm_l, mat_leg, smooth=False),
    ])


# ---------------------------------------------------------------------------
# 11. Outdoor Fitness Station
# ---------------------------------------------------------------------------
def build_outdoor_fitness() -> None:
    reset_scene()
    mat_pad = make_material("FitnessPadGray", (0.72, 0.76, 0.79, 1.0), roughness=0.85)
    mat_blue = make_material("FitnessSteelBlue", (0.09, 0.42, 0.78, 1.0), roughness=0.35, metallic=0.55)
    mat_yellow = make_material("FitnessAccentYellow", (0.95, 0.74, 0.14, 1.0), roughness=0.36, metallic=0.30)
    mat_dark = make_material("FitnessSeatDark", (0.18, 0.21, 0.26, 1.0), roughness=0.65)

    bm_pad, bm_b, bm_y, bm_d = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    bmesh.ops.create_cube(bm_pad, size=1.0, matrix=Matrix.Translation((0, 0, 0.05)) @ Matrix.Diagonal((4.8, 2.4, 0.10, 1.0)))

    for px in (-2.0, -0.2):
        add_cylinder_between(bm_b, Vector((px, -0.35, 0.10)), Vector((px, -0.35, 2.25)), 0.055, 10)
        add_cylinder_between(bm_b, Vector((px, 0.45, 0.10)), Vector((px, 0.45, 1.95)), 0.05, 10)
    add_cylinder_between(bm_y, Vector((-2.0, -0.35, 2.15)), Vector((-0.2, -0.35, 2.15)), 0.032, 10)
    add_cylinder_between(bm_y, Vector((-2.0, 0.45, 1.85)), Vector((-0.2, 0.45, 1.85)), 0.032, 10)
    for dy in (-0.30, 0.30):
        add_cylinder_between(bm_y, Vector((-1.6, dy, 1.15)), Vector((-0.6, dy, 1.15)), 0.03, 8)
        add_cylinder_between(bm_b, Vector((-1.6, dy, 0.10)), Vector((-1.6, dy, 1.15)), 0.038, 8)
        add_cylinder_between(bm_b, Vector((-0.6, dy, 0.10)), Vector((-0.6, dy, 1.15)), 0.038, 8)

    bx = 1.35
    add_box_between(bm_b, Vector((bx - 0.55, 0, 0.14)), Vector((bx + 0.55, 0, 0.14)), 0.18, 0.08)
    add_box_between(bm_b, Vector((bx - 0.32, 0, 0.14)), Vector((bx - 0.22, 0, 0.92)), 0.10, 0.10)
    add_box_between(bm_b, Vector((bx + 0.26, 0, 0.14)), Vector((bx + 0.18, 0, 1.15)), 0.10, 0.10)
    add_cylinder_between(bm_y, Vector((bx + 0.18, -0.28, 1.15)), Vector((bx + 0.18, 0.28, 1.15)), 0.025, 8)
    bmesh.ops.create_cube(bm_d, size=1.0, matrix=Matrix.Translation((bx - 0.24, 0, 0.98)) @ Matrix.Diagonal((0.28, 0.22, 0.08, 1.0)))
    add_cylinder_between(bm_y, Vector((bx, -0.20, 0.42)), Vector((bx, 0.20, 0.42)), 0.022, 8)
    bmesh.ops.create_cube(bm_d, size=1.0, matrix=Matrix.Translation((bx, -0.22, 0.42)) @ Matrix.Diagonal((0.18, 0.10, 0.04, 1.0)))
    bmesh.ops.create_cube(bm_d, size=1.0, matrix=Matrix.Translation((bx, 0.22, 0.42)) @ Matrix.Diagonal((0.18, 0.10, 0.04, 1.0)))
    bmesh.ops.create_cone(bm_y, cap_ends=True, segments=16, radius1=0.28, radius2=0.28, depth=0.06, matrix=Matrix.Translation((bx + 0.34, 0, 0.56)) @ Euler((math.radians(90), 0, 0)).to_matrix().to_4x4())

    save_and_export("outdoor_fitness", [
        make_mesh_obj("FitnessPad", bm_pad, mat_pad, smooth=False),
        make_mesh_obj("FitnessBlue", bm_b, mat_blue, smooth=True),
        make_mesh_obj("FitnessYellow", bm_y, mat_yellow, smooth=True),
        make_mesh_obj("FitnessDark", bm_d, mat_dark, smooth=False),
    ])


def main() -> None:
    print(f"[USSH Blender Pipeline v2] Blender {bpy.app.version_string}")
    build_arena_roof_and_trusses()
    build_stadium_seat()
    build_player_bench()
    build_air_cooler()
    build_curved_exterior_stair()
    build_futsal_goal()
    build_basketball_hoop()
    build_badminton_net()
    build_campus_tree()
    build_campus_bush()
    build_campus_lamp()
    build_stone_bench()
    build_outdoor_fitness()
    print("[USSH Blender Pipeline v2] All 13 GLB assets built successfully.")


if __name__ == "__main__":
    main()
