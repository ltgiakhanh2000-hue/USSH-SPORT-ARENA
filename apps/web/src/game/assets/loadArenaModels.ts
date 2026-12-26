import "@babylonjs/loaders/glTF";
import {
  AbstractMesh,
  Color3,
  ImportMeshAsync,
  Matrix,
  Mesh,
  Quaternion,
  Scene,
  StandardMaterial,
  TransformNode,
  Vector3,
} from "@babylonjs/core";

export interface LoadedArenaModels {
  roofAndTrusses: TransformNode | null;
  seatTemplate: Mesh | null;
  playerBench: TransformNode | null;
  airCooler: TransformNode | null;
  curvedStair: TransformNode | null;
  futsalGoal: TransformNode | null;
  basketballHoop: TransformNode | null;
  badmintonNet: TransformNode | null;
  campusTree: TransformNode | null;
  campusBush: TransformNode | null;
  campusLamp: TransformNode | null;
  stoneBench: TransformNode | null;
  outdoorFitness: TransformNode | null;
}

async function loadGlbTemplate(
  scene: Scene,
  filename: string,
  rootName: string
): Promise<{ root: TransformNode; meshes: AbstractMesh[] } | null> {
  try {
    const result = await ImportMeshAsync(`/assets/models/${filename}`, scene);
    const root = new TransformNode(rootName, scene);
    for (const m of result.meshes) {
      if (m.parent === null) {
        m.parent = root;
      }
      m.isPickable = false;
      m.receiveShadows = true;
    }
    root.setEnabled(false);
    return { root, meshes: result.meshes };
  } catch (err) {
    console.warn(`[assets] Failed to load /assets/models/${filename}:`, err);
    return null;
  }
}

export async function loadArenaModels(scene: Scene): Promise<LoadedArenaModels> {
  const [
    roof,
    seat,
    bench,
    cooler,
    stair,
    goal,
    hoop,
    net,
    tree,
    bush,
    lamp,
    stoneBench,
    fitness,
  ] = await Promise.all([
    loadGlbTemplate(scene, "arena_roof_and_trusses.glb", "tpl_roof"),
    loadGlbTemplate(scene, "stadium_seat.glb", "tpl_seat"),
    loadGlbTemplate(scene, "player_bench.glb", "tpl_player_bench"),
    loadGlbTemplate(scene, "air_cooler.glb", "tpl_air_cooler"),
    loadGlbTemplate(scene, "curved_exterior_stair.glb", "tpl_curved_stair"),
    loadGlbTemplate(scene, "futsal_goal.glb", "tpl_futsal_goal"),
    loadGlbTemplate(scene, "basketball_hoop.glb", "tpl_basketball_hoop"),
    loadGlbTemplate(scene, "badminton_net.glb", "tpl_badminton_net"),
    loadGlbTemplate(scene, "campus_tree.glb", "tpl_campus_tree"),
    loadGlbTemplate(scene, "campus_bush.glb", "tpl_campus_bush"),
    loadGlbTemplate(scene, "campus_lamp.glb", "tpl_campus_lamp"),
    loadGlbTemplate(scene, "stone_bench.glb", "tpl_stone_bench"),
    loadGlbTemplate(scene, "outdoor_fitness.glb", "tpl_outdoor_fitness"),
  ]);

  // Extract first real geometry mesh from stadium_seat.glb for ThinInstancing
  let seatTemplate: Mesh | null = null;
  if (seat) {
    const found = seat.meshes.find(
      (m): m is Mesh => m instanceof Mesh && m.getTotalVertices() > 0
    );
    if (found) {
      seatTemplate = found;
      seatTemplate.parent = null;
      seatTemplate.position.setAll(0);
      seatTemplate.rotationQuaternion = Quaternion.Identity();
      seatTemplate.scaling.setAll(1);
      seatTemplate.setEnabled(false);
    }
  }

  return {
    roofAndTrusses: roof?.root ?? null,
    seatTemplate,
    playerBench: bench?.root ?? null,
    airCooler: cooler?.root ?? null,
    curvedStair: stair?.root ?? null,
    futsalGoal: goal?.root ?? null,
    basketballHoop: hoop?.root ?? null,
    badmintonNet: net?.root ?? null,
    campusTree: tree?.root ?? null,
    campusBush: bush?.root ?? null,
    campusLamp: lamp?.root ?? null,
    stoneBench: stoneBench?.root ?? null,
    outdoorFitness: fitness?.root ?? null,
  };
}

export function spawnModelInstance(
  template: TransformNode | null,
  name: string,
  position: Vector3,
  rotationY = 0,
  scale = 1,
  parent?: TransformNode
): TransformNode | null {
  if (!template) return null;
  const clone = template.clone(name, parent ?? null, false);
  if (!clone) return null;
  clone.position.copyFrom(position);
  clone.rotationQuaternion = null;
  clone.rotation.set(0, rotationY, 0);
  clone.scaling.setAll(scale);
  clone.setEnabled(true);
  clone.getChildTransformNodes(false).forEach((n) => n.setEnabled(true));
  clone.getChildMeshes().forEach((m) => {
    m.setEnabled(true);
    m.receiveShadows = true;
  });
  return clone;
}

export interface SeatTransform {
  position: Vector3;
  rotationY: number;
  label?: string;
}

/**
 * Renders hundreds of ergonomic molded stadium seats from the Blender GLB template
 * in just 2 draw calls (1 Royal Blue mesh + 1 Crimson Red mesh) via ThinInstance.
 *
 * CRITICAL: Calls makeGeometryUnique() on each cloned mesh so the Red batch's
 * thin-instance matrix buffer NEVER overwrites the Blue batch's buffer, and
 * refreshes bounding info + disables frustum culling loss.
 */
export function buildInstancedStadiumSeats(
  scene: Scene,
  seatTemplate: Mesh | null,
  blueSeats: SeatTransform[],
  redSeats: SeatTransform[]
): void {
  if (!seatTemplate) return;

  const createBatch = (name: string, transforms: SeatTransform[], hex: string) => {
    if (transforms.length === 0) return;
    const mesh = seatTemplate.clone(name, null);
    if (!mesh) return;
    // Isolate geometry so both blue & red thin-instance buffers live independently!
    mesh.makeGeometryUnique();
    mesh.isVisible = true;
    mesh.setEnabled(true);
    mesh.isPickable = false;
    mesh.receiveShadows = true;
    mesh.alwaysSelectAsActiveMesh = true;

    const mat = new StandardMaterial(`${name}Mat`, scene);
    mat.diffuseColor = Color3.FromHexString(hex);
    mat.specularColor = new Color3(0.45, 0.48, 0.56);
    mat.specularPower = 38;
    mat.backFaceCulling = false;
    mesh.material = mat;

    const matrices = new Float32Array(transforms.length * 16);
    const scaleVec = new Vector3(1.06, 1.06, 1.06);
    const tmp = new Matrix();

    transforms.forEach((t, idx) => {
      const rot = Quaternion.RotationYawPitchRoll(t.rotationY, 0, 0);
      Matrix.ComposeToRef(scaleVec, rot, t.position, tmp);
      tmp.copyToArray(matrices, idx * 16);
    });

    mesh.thinInstanceSetBuffer("matrix", matrices, 16, true);
    mesh.thinInstanceRefreshBoundingInfo(true);
  };

  createBatch("StadiumSeatsBlue", blueSeats, "#1650d6");
  createBatch("StadiumSeatsRed", redSeats, "#d4262b");
}
