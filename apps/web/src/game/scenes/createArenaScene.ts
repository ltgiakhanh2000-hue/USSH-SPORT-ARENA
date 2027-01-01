import {
  Color3,
  Color4,
  DirectionalLight,
  HemisphericLight,
  Mesh,
  MeshBuilder,
  Scene,
  ShadowGenerator,
  StandardMaterial,
  Texture,
  TransformNode,
  Vector3,
} from "@babylonjs/core";
import {
  buildInstancedStadiumSeats,
  loadArenaModels,
  spawnModelInstance,
  type SeatTransform,
} from "../assets";
import { createThirdPersonCamera } from "../camera";
import {
  DEFAULT_APPEARANCE,
  createCampusNpcs,
  createRiggedAvatar,
  ensureDaylightPbrEnvironment,
  type CharacterAppearance,
} from "../characters";
import { createPlayerController, type PlayerActivityMode } from "../controls";
import { InteractionScanner } from "../interactions";
import {
  ARENA_LEVELS,
  TOUR_POINTS,
  getZoneAtPosition,
  type EmoteId,
  type InteractableItem,
  type ZoneInfo,
} from "./arenaLayout";
import {
  createBrickPlanterTexture,
  createBrickWalkwayTexture,
  createCampusGrassTexture,
  createConcreteStepTexture,
  createGraniteTerraceTexture,
  createIndoorCourtTexture,
  createOutdoorBadmintonTexture,
  createSignTexture,
  createSportsMottoBannerTexture,
  createSunnySkyTexture,
} from "./createCourtTextures";

export interface ArenaSceneCallbacks {
  onZoneChange?: (zone: ZoneInfo) => void;
  onInteractableChange?: (item: InteractableItem | null) => void;
  onActivityChange?: (mode: PlayerActivityMode) => void;
  onOpenDialogue?: (item: InteractableItem) => void;
  onOpenSportsMenu?: () => void;
  onOpenCustomizer?: () => void;
  onAssetsLoaded?: (summary: { loadedCount: number; totalCount: number }) => void;
}

export interface ArenaSceneController {
  teleportToPoint: (tourPointId: string) => void;
  setAppearance: (appearance: CharacterAppearance) => void;
  triggerEmote: (emote: EmoteId) => void;
  triggerInteract: () => void;
  togglePointerLock: () => boolean;
  exitActivity: () => void;
  dispose: () => void;
}

/**
 * Exact TypeScript mirror of Blender's lotus-leaf roof underside height so
 * every wall, curved glass segment, mullion, and louvre seals cleanly with ZERO gap.
 */
function getRoofUndersideY(babX: number, babZ: number): number {
  const bx = -babX;
  const by = -babZ;
  const rx = 27.6;
  const u = Math.max(-0.995, Math.min(0.995, bx / rx));
  const ellipse = Math.sqrt(Math.max(0, 1 - u * u));
  const yFront = -2.8 - 20.6 * Math.pow(ellipse, 0.76);
  const lobeBoost = 2.8 * Math.pow(Math.sin(Math.abs(u) * Math.PI), 1.15);
  const centerNotch = 2.6 * Math.exp(-Math.pow(u / 0.24, 2));
  const yBack = 1.8 + 17.4 * Math.pow(ellipse, 0.74) + lobeBoost - centerNotch;
  const span = Math.max(2.0, yBack - yFront);
  const t = Math.max(0, Math.min(1, (by - yFront) / span));
  const base = 10.9 + 0.9 * (1 - t);
  const crown = 3.6 * Math.pow(Math.sin(t * Math.PI), 0.88);
  const sideDrop = -1.1 * (u * u);
  return base + crown + sideDrop - 0.28;
}

function makeMat(
  scene: Scene,
  name: string,
  hex: string,
  opts?: {
    alpha?: number;
    spec?: number;
    power?: number;
    emissiveHex?: string;
    doubleSided?: boolean;
    texture?: Texture;
  }
): StandardMaterial {
  const mat = new StandardMaterial(name, scene);
  mat.diffuseColor = opts?.texture ? Color3.White() : Color3.FromHexString(hex);
  if (opts?.texture) {
    mat.diffuseTexture = opts.texture;
  }
  const sp = opts?.spec ?? 0.14;
  mat.specularColor = new Color3(sp, sp, sp);
  mat.specularPower = opts?.power ?? 24;
  if (opts?.alpha !== undefined && opts.alpha < 1) {
    mat.alpha = opts.alpha;
  }
  if (opts?.emissiveHex) {
    mat.emissiveColor = Color3.FromHexString(opts.emissiveHex);
  }
  if (opts?.doubleSided) {
    mat.backFaceCulling = false;
  }
  return mat;
}

function makeBox(
  scene: Scene,
  name: string,
  w: number,
  h: number,
  d: number,
  x: number,
  y: number,
  z: number,
  mat: StandardMaterial | null,
  flags?: {
    collide?: boolean;
    walkable?: boolean;
    camBlock?: boolean;
    invisible?: boolean;
    rx?: number;
    ry?: number;
    rz?: number;
  }
): Mesh {
  const m = MeshBuilder.CreateBox(name, { width: w, height: h, depth: d }, scene);
  m.position.set(x, y, z);
  if (flags?.rx) m.rotation.x = flags.rx;
  if (flags?.ry) m.rotation.y = flags.ry;
  if (flags?.rz) m.rotation.z = flags.rz;
  if (mat) m.material = mat;
  if (flags?.invisible) {
    m.isVisible = false;
  }
  m.checkCollisions = Boolean(flags?.collide);
  m.isPickable = Boolean(flags?.walkable || flags?.camBlock);
  m.receiveShadows = !flags?.invisible;
  m.metadata = {
    walkable: Boolean(flags?.walkable),
    camBlock: Boolean(flags?.camBlock),
  };
  return m;
}

function addBeamBetween(
  scene: Scene,
  name: string,
  p0: Vector3,
  p1: Vector3,
  thickness: number,
  mat: StandardMaterial
): Mesh {
  const diff = p1.subtract(p0);
  const len = diff.length();
  const beam = MeshBuilder.CreateBox(
    name,
    { width: thickness, height: thickness, depth: len },
    scene
  );
  beam.position.copyFrom(p0).addInPlace(p1).scaleInPlace(0.5);
  beam.lookAt(p1);
  beam.material = mat;
  beam.isPickable = false;
  beam.receiveShadows = true;
  return beam;
}

function buildContinuousRailing(
  scene: Scene,
  name: string,
  points: Vector3[],
  mat: StandardMaterial,
  collide = true
): void {
  if (points.length < 2) return;
  for (let i = 0; i < points.length - 1; i++) {
    const a = points[i];
    const b = points[i + 1];
    const segLen = Vector3.Distance(a, b);
    if (segLen < 0.05) continue;

    addBeamBetween(scene, `${name}_top_${i}`, a.add(new Vector3(0, 1.02, 0)), b.add(new Vector3(0, 1.02, 0)), 0.068, mat);
    addBeamBetween(scene, `${name}_mid_${i}`, a.add(new Vector3(0, 0.56, 0)), b.add(new Vector3(0, 0.56, 0)), 0.042, mat);
    addBeamBetween(scene, `${name}_low_${i}`, a.add(new Vector3(0, 0.18, 0)), b.add(new Vector3(0, 0.18, 0)), 0.036, mat);

    const divisions = Math.max(1, Math.round(segLen / 1.4));
    for (let s = 0; s <= divisions; s++) {
      if (i > 0 && s === 0) continue;
      const p = Vector3.Lerp(a, b, s / divisions);
      const post = MeshBuilder.CreateBox(
        `${name}_post_${i}_${s}`,
        { width: 0.058, height: 1.04, depth: 0.058 },
        scene
      );
      post.position.set(p.x, p.y + 0.52, p.z);
      post.material = mat;
      post.isPickable = false;
    }

    if (collide) {
      const col = MeshBuilder.CreateBox(
        `${name}_col_${i}`,
        { width: 0.16, height: 1.15, depth: segLen },
        scene
      );
      col.position.set((a.x + b.x) * 0.5, (a.y + b.y) * 0.5 + 0.56, (a.z + b.z) * 0.5);
      col.lookAt(new Vector3(b.x, col.position.y, b.z));
      col.isVisible = false;
      col.checkCollisions = true;
      col.isPickable = false;
    }
  }
}

function addWalkableRamp(
  scene: Scene,
  name: string,
  width: number,
  x: number,
  y0: number,
  z0: number,
  y1: number,
  z1: number
): Mesh {
  const dy = y1 - y0;
  const dz = z1 - z0;
  const len = Math.hypot(dy, dz);
  const angle = Math.atan2(dy, dz);
  const ramp = MeshBuilder.CreateBox(name, { width, height: 0.16, depth: len }, scene);
  ramp.position.set(x, (y0 + y1) * 0.5 - 0.05, (z0 + z1) * 0.5);
  ramp.rotation.x = -angle;
  ramp.isVisible = false;
  ramp.checkCollisions = false;
  ramp.isPickable = true;
  ramp.metadata = { walkable: true };
  return ramp;
}

function buildUssh3DSign(scene: Scene, matRed: StandardMaterial): TransformNode {
  const root = new TransformNode("UsshSign3D", scene);
  root.position.set(0, 6.26, 17.55);

  const h = 1.24;
  const t = 0.20;
  const d = 0.20;
  const bar = (name: string, w: number, bh: number, x: number, y: number) => {
    const b = MeshBuilder.CreateBox(name, { width: w, height: bh, depth: d }, scene);
    b.parent = root;
    b.position.set(x, y, 0);
    b.material = matRed;
    b.isPickable = false;
  };

  bar("U_l", t, h, -1.65 - 0.30, h / 2);
  bar("U_r", t, h, -1.65 + 0.30, h / 2);
  bar("U_b", 0.78, t, -1.65, t / 2);
  bar("S1_t", 0.74, t, -0.55, h - t / 2);
  bar("S1_m", 0.74, t, -0.55, h / 2);
  bar("S1_b", 0.74, t, -0.55, t / 2);
  bar("S1_ul", t, h * 0.5, -0.55 - 0.28, h * 0.75);
  bar("S1_lr", t, h * 0.5, -0.55 + 0.28, h * 0.25);
  bar("S2_t", 0.74, t, 0.55, h - t / 2);
  bar("S2_m", 0.74, t, 0.55, h / 2);
  bar("S2_b", 0.74, t, 0.55, t / 2);
  bar("S2_ul", t, h * 0.5, 0.55 - 0.28, h * 0.75);
  bar("S2_lr", t, h * 0.5, 0.55 + 0.28, h * 0.25);
  bar("H_l", t, h, 1.65 - 0.30, h / 2);
  bar("H_r", t, h, 1.65 + 0.30, h / 2);
  bar("H_m", 0.72, t, 1.65, h / 2);
  return root;
}

function buildCurvedFrontBand(
  scene: Scene,
  name: string,
  halfStraight: number,
  cornerZ: number,
  radius: number,
  yBottom: number,
  yTop: number,
  mat: StandardMaterial,
  walkable: boolean
): void {
  const height = yTop - yBottom;
  const midY = yBottom + height * 0.5;
  makeBox(
    scene,
    `${name}_center`,
    halfStraight * 2,
    height,
    radius + 0.6,
    0,
    midY,
    cornerZ + (radius - 0.6) * 0.5,
    mat,
    { walkable }
  );
  for (const side of [-1, 1] as const) {
    const cyl = MeshBuilder.CreateCylinder(
      `${name}_arc_${side}`,
      { diameter: radius * 2, height, tessellation: 28 },
      scene
    );
    cyl.position.set(side * halfStraight, midY, cornerZ);
    cyl.material = mat;
    cyl.receiveShadows = true;
    cyl.checkCollisions = false;
    cyl.isPickable = walkable;
    cyl.metadata = { walkable };
  }
}

function buildBrickPlanter(
  scene: Scene,
  name: string,
  x: number,
  z: number,
  w: number,
  d: number,
  matBrick: StandardMaterial,
  matCap: StandardMaterial,
  matSoil: StandardMaterial
): void {
  const h = 0.44;
  makeBox(scene, `${name}_base`, w, h, d, x, h * 0.5, z, matBrick, { collide: true });
  makeBox(scene, `${name}_cap`, w + 0.14, 0.08, d + 0.14, x, h + 0.04, z, matCap);
  makeBox(scene, `${name}_soil`, w - 0.24, 0.06, d - 0.24, x, h + 0.055, z, matSoil);
}

function addStaticSkyClouds(scene: Scene): void {
  const cloudMat = new StandardMaterial("staticCloudMat", scene);
  cloudMat.diffuseColor = Color3.FromHexString("#ffffff");
  cloudMat.emissiveColor = Color3.FromHexString("#dceeff");
  cloudMat.specularColor = Color3.Black();
  cloudMat.disableLighting = true;
  cloudMat.fogEnabled = false;
  cloudMat.alpha = 0.94;

  const cloudDefs: Array<{ x: number; y: number; z: number; s: number; rot: number }> = [
    { x: -58, y: 46, z: 62, s: 1.5, rot: 0.2 },
    { x: -24, y: 52, z: 74, s: 1.35, rot: 0.9 },
    { x: 18, y: 48, z: 80, s: 1.65, rot: 0.4 },
    { x: 64, y: 44, z: 54, s: 1.4, rot: 1.2 },
    { x: 78, y: 50, z: 12, s: 1.55, rot: 0.5 },
    { x: 72, y: 46, z: -38, s: 1.6, rot: 2.1 },
    { x: 34, y: 54, z: -72, s: 1.45, rot: 0.7 },
    { x: -16, y: 50, z: -80, s: 1.7, rot: 1.5 },
    { x: -62, y: 47, z: -56, s: 1.4, rot: 2.6 },
    { x: -82, y: 49, z: -6, s: 1.5, rot: 0.3 },
    { x: -70, y: 45, z: 34, s: 1.25, rot: 1.8 },
    // High overhead clouds visible looking straight up through skylights/glass
    { x: -12, y: 60, z: 22, s: 1.3, rot: 0.4 },
    { x: 26, y: 58, z: -14, s: 1.35, rot: 1.1 },
    { x: -32, y: 56, z: -18, s: 1.2, rot: 2.0 },
    { x: 6, y: 62, z: 42, s: 1.15, rot: 0.8 },
    { x: 46, y: 54, z: 38, s: 1.25, rot: 1.6 },
  ];

  const puffs: Array<[number, number, number, number, number, number]> = [
    [0, 0, 0, 7.6, 2.5, 4.4],
    [-4.6, -0.4, 0.8, 5.2, 1.9, 3.6],
    [4.8, -0.3, -0.6, 5.4, 2.0, 3.8],
    [-1.6, 1.4, -0.4, 4.6, 2.1, 3.2],
    [2.1, 1.2, 0.7, 4.2, 1.9, 3.0],
  ];

  cloudDefs.forEach((def, ci) => {
    const group = new TransformNode(`skyCloud_${ci}`, scene);
    group.position.set(def.x, def.y, def.z);
    group.rotation.y = def.rot;
    group.scaling.setAll(def.s);
    puffs.forEach(([px, py, pz, sx, sy, sz], pi) => {
      const m = MeshBuilder.CreateSphere(
        `cloudPuff_${ci}_${pi}`,
        { diameter: 1, segments: 10 },
        scene
      );
      m.parent = group;
      m.position.set(px, py, pz);
      m.scaling.set(sx, sy, sz);
      m.material = cloudMat;
      m.isPickable = false;
      m.checkCollisions = false;
    });
  });
}

export function createArenaScene(
  scene: Scene,
  canvas: HTMLCanvasElement,
  callbacks: ArenaSceneCallbacks = {},
  initialAppearance: CharacterAppearance = DEFAULT_APPEARANCE
): ArenaSceneController {
  scene.clearColor = new Color4(0.48, 0.78, 0.98, 1.0);
  scene.collisionsEnabled = true;
  scene.ambientColor = new Color3(0.30, 0.34, 0.38);

  scene.imageProcessingConfiguration.toneMappingEnabled = true;
  scene.imageProcessingConfiguration.toneMappingType = 1;
  scene.imageProcessingConfiguration.contrast = 1.12;
  scene.imageProcessingConfiguration.exposure = 1.06;

  scene.fogMode = Scene.FOGMODE_EXP2;
  scene.fogDensity = 0.0022;
  scene.fogColor = new Color3(0.78, 0.90, 0.98);

  // Bright sunlit gradient sky dome
  const skyDome = MeshBuilder.CreateSphere(
    "skyDome",
    { diameter: 260, segments: 24, sideOrientation: Mesh.BACKSIDE },
    scene
  );
  const skyMat = new StandardMaterial("skyDomeMat", scene);
  skyMat.emissiveTexture = createSunnySkyTexture(scene);
  skyMat.disableLighting = true;
  skyMat.fogEnabled = false;
  skyDome.material = skyMat;
  skyDome.isPickable = false;

  // Visible glowing sun aligned with directional sunlight vector
  const sunDisc = MeshBuilder.CreateSphere("sunDisc", { diameter: 11.5, segments: 16 }, scene);
  sunDisc.position.set(66, 86, 68);
  const sunDiscMat = new StandardMaterial("sunDiscMat", scene);
  sunDiscMat.emissiveColor = new Color3(1.0, 0.98, 0.86);
  sunDiscMat.disableLighting = true;
  sunDiscMat.fogEnabled = false;
  sunDisc.material = sunDiscMat;
  sunDisc.isPickable = false;

  const sunHalo = MeshBuilder.CreateSphere("sunHalo", { diameter: 24.0, segments: 16 }, scene);
  sunHalo.position.copyFrom(sunDisc.position);
  const sunHaloMat = new StandardMaterial("sunHaloMat", scene);
  sunHaloMat.emissiveColor = new Color3(1.0, 0.92, 0.65);
  sunHaloMat.alpha = 0.28;
  sunHaloMat.disableLighting = true;
  sunHaloMat.fogEnabled = false;
  sunHalo.material = sunHaloMat;
  sunHalo.isPickable = false;

  // Static fluffy stylized clouds scattered overhead & around the horizon
  addStaticSkyClouds(scene);

  // Brighter warm tropical daylight & crisp sun rays
  const hemi = new HemisphericLight("skyHemi", new Vector3(0.15, 1, 0.25), scene);
  hemi.intensity = 0.80;
  hemi.diffuse = new Color3(0.96, 0.99, 1.0);
  hemi.groundColor = new Color3(0.42, 0.50, 0.44);

  const sun = new DirectionalLight("sunDir", new Vector3(-0.46, -0.74, -0.49), scene);
  sun.position = new Vector3(44, 68, 48);
  sun.intensity = 1.52;
  sun.diffuse = new Color3(1.0, 0.96, 0.85);
  sun.specular = new Color3(1.0, 0.95, 0.80);

  const shadowGen = new ShadowGenerator(2048, sun);
  shadowGen.useBlurExponentialShadowMap = true;
  shadowGen.blurKernel = 14;
  shadowGen.darkness = 0.36;

  const indoorFill = new HemisphericLight("indoorBounce", new Vector3(0, -1, 0), scene);
  indoorFill.intensity = 0.14;
  indoorFill.diffuse = new Color3(0.55, 0.80, 0.95);
  indoorFill.specular = Color3.Black();

  // Textures & Materials
  const texGrass = createCampusGrassTexture(scene, 14, 14);
  const texBrickWalk = createBrickWalkwayTexture(scene, 3, 7, "brickWalkMain");
  const texBrickCross = createBrickWalkwayTexture(scene, 12, 1.5, "brickWalkCross");
  const texGranite = createGraniteTerraceTexture(scene, 6, 6, "graniteTerrace");
  const texGraniteTunnel = createGraniteTerraceTexture(scene, 2.2, 3.2, "graniteTunnel");
  const texConcrete = createConcreteStepTexture(scene, 6, 1);
  const texBrickPlanter = createBrickPlanterTexture(scene, 5, 1);

  const matGrass = makeMat(scene, "grass", "#4d9143", { spec: 0.03, texture: texGrass });
  const matBrickWalk = makeMat(scene, "brickWalk", "#b57262", { spec: 0.08, texture: texBrickWalk });
  const matBrickCross = makeMat(scene, "brickCross", "#b57262", { spec: 0.08, texture: texBrickCross });
  const matGranite = makeMat(scene, "graniteTerrace", "#c9d0d8", { spec: 0.18, texture: texGranite });
  const matGraniteTunnel = makeMat(scene, "graniteTunnel", "#c9d0d8", { spec: 0.18, texture: texGraniteTunnel });
  const matConcreteTread = makeMat(scene, "concreteTread", "#ccd4dc", { spec: 0.12, texture: texConcrete });
  const matConcreteRiser = makeMat(scene, "concreteRiser", "#8e99a6", { spec: 0.08 });
  const matApron = makeMat(scene, "greenApron", "#5bc45c", { spec: 0.14 });
  const matWallCyan = makeMat(scene, "wallCyan", "#289ec7", { spec: 0.12 });
  const matWallIce = makeMat(scene, "wallIce", "#90cde3", { spec: 0.10 });
  const matWallTrim = makeMat(scene, "wallTrimDark", "#1d7a9e", { spec: 0.22 });
  const matColumnWhite = makeMat(scene, "colWhite", "#d8e2e8", { spec: 0.18 });
  const matGlass = makeMat(scene, "curtainGlass", "#bce2f2", {
    alpha: 0.30,
    spec: 0.65,
    power: 48,
    doubleSided: true,
  });
  const matMullion = makeMat(scene, "mullionWhite", "#e4ebf0", { spec: 0.22 });
  const matRailGray = makeMat(scene, "railMetalGray", "#526070", { spec: 0.45, power: 36 });
  const matUsshRed = makeMat(scene, "usshRed", "#d62226", { spec: 0.32, emissiveHex: "#2e0606" });
  const matDoorDark = makeMat(scene, "doorDark", "#253e54", { spec: 0.24 });
  const matDoorGlass = makeMat(scene, "doorGlass", "#a5d8ee", { alpha: 0.55, spec: 0.55, doubleSided: true });
  const matPlanterBrick = makeMat(scene, "planterBrick", "#a8523e", { spec: 0.08, texture: texBrickPlanter });
  const matPlanterCap = makeMat(scene, "planterCap", "#cbd2d8", { spec: 0.12 });
  const matSoil = makeMat(scene, "planterSoil", "#4b382a", { spec: 0.02 });
  const matCurbRed = makeMat(scene, "curbRed", "#c93838", { spec: 0.10 });
  const matCurbWhite = makeMat(scene, "curbWhite", "#e6ecf0", { spec: 0.10 });

  const apY = ARENA_LEVELS.APRON_Y;
  const conY = ARENA_LEVELS.CONCOURSE_Y;
  const cornerHalf = 14.2;
  const cornerZ = 12.2;
  const wallArcR = 7.2;
  const sideWallX = 21.4;

  // -------------------------------------------------------------------------
  // 1. Campus Grounds, Interlocking Brick Walkways & Green Sports Apron
  //    TRUE LEFT (+X when facing -Z): Outdoor Badminton Courts & Curved Stair!
  //    TRUE RIGHT (-X when facing -Z): Outdoor Fitness Zone & Side Planter!
  // -------------------------------------------------------------------------
  makeBox(scene, "campusLawn", 126, 0.2, 126, 0, -0.1, 6, matGrass, { walkable: true });
  makeBox(scene, "plazaMainWalk", 18.0, 0.05, 22.0, 0, 0.025, 38.5, matBrickWalk, { walkable: true });
  makeBox(scene, "plazaCrossWalk", 68.0, 0.05, 3.8, 0, 0.026, 29.8, matBrickCross, { walkable: true });
  makeBox(scene, "backWalk", 56.0, 0.05, 2.6, 0, 0.026, -21.2, matBrickCross, { walkable: true });

  makeBox(scene, "sportsApronMain", 46.8, apY, 34.0, 0, apY * 0.5, -0.2, matApron, { walkable: true });
  // Green apron extension on TRUE LEFT (+X) for 2 outdoor badminton courts & curved stair!
  makeBox(scene, "sportsApronLeft", 16.0, apY, 34.0, 30.5, apY * 0.5, 4.0, matApron, { walkable: true });

  for (let i = 0; i < 21; i++) {
    makeBox(
      scene,
      `backCurb_${i}`,
      2.0,
      0.24,
      0.35,
      -20.0 + i * 2.0,
      apY + 0.12,
      -18.8,
      i % 2 === 0 ? matCurbRed : matCurbWhite,
      { collide: true }
    );
  }

  // Two outdoor sky-blue badminton courts on TRUE LEFT (+X)
  const outdoorCourtTex = createOutdoorBadmintonTexture(scene);
  const outdoorCourtMat = makeMat(scene, "outdoorCourtMat", "#ffffff", { spec: 0.22, texture: outdoorCourtTex });
  for (const [idx, cz] of [-1.0, 10.2].entries()) {
    const oc = MeshBuilder.CreatePlane(`outdoorCourt_${idx}`, { width: 6.2, height: 9.8 }, scene);
    oc.rotation.x = Math.PI / 2;
    oc.position.set(30.0, apY + 0.018, cz);
    oc.material = outdoorCourtMat;
    oc.isPickable = false;
    oc.receiveShadows = true;
  }

  // -------------------------------------------------------------------------
  // 2. Wide Curved Granite Terrace & 5 Curved Arc Steps (200-user scale)
  // -------------------------------------------------------------------------
  const stepLevels = 5;
  buildCurvedFrontBand(scene, "frontTerraceDeck", cornerHalf, cornerZ, 12.4, 0.0, apY - 0.004, matGranite, true);
  for (let i = 0; i < stepLevels; i++) {
    const stepTop = (apY - 0.004) * (1 - (i + 1) / (stepLevels + 1));
    const stepR = 12.4 + (i + 1) * 0.82;
    buildCurvedFrontBand(scene, `curvedStep_${i}`, cornerHalf, cornerZ, stepR, 0.0, stepTop, matGranite, true);
  }
  addWalkableRamp(scene, "frontCenterStepsRamp", cornerHalf * 2.04, 0, 0.02, 28.9, apY, 24.4);
  for (const side of [-1, 1] as const) {
    for (let s = 0; s < 5; s++) {
      const a = ((s + 0.5) / 5) * (Math.PI / 2);
      const rMid = 14.5;
      const rx = side * (cornerHalf + rMid * Math.sin(a));
      const rz = cornerZ + rMid * Math.cos(a);
      const ramp = MeshBuilder.CreateBox(`frontArcRamp_${side}_${s}`, { width: 5.2, height: 0.16, depth: 4.8 }, scene);
      ramp.position.set(rx, apY * 0.5 - 0.04, rz);
      ramp.rotation.y = side * a;
      ramp.rotation.x = -Math.atan2(apY, 4.3);
      ramp.isVisible = false;
      ramp.isPickable = true;
      ramp.metadata = { walkable: true };
    }
  }
  makeBox(scene, "tunnelFloor", 8.8, 0.08, 12.4, 0, apY - 0.022, 16.0, matGraniteTunnel, { walkable: true });

  // -------------------------------------------------------------------------
  // 3. Main Multi-Purpose Glossy Indoor Court Floor
  // -------------------------------------------------------------------------
  const courtTex = createIndoorCourtTexture(scene);
  const courtMat = makeMat(scene, "indoorCourtMat", "#ffffff", { spec: 0.42, power: 44, texture: courtTex });
  const indoorCourt = MeshBuilder.CreatePlane("indoorCourtPlane", { width: 42.6, height: 26.4 }, scene);
  indoorCourt.rotation.x = Math.PI / 2;
  indoorCourt.position.set(0, apY + 0.016, -3.2);
  indoorCourt.material = courtMat;
  indoorCourt.isPickable = false;
  indoorCourt.receiveShadows = true;

  // -------------------------------------------------------------------------
  // 4. Curved Front Facade Sealed Flush Up to Lotus-Leaf Roof Underside!
  //    Signboard raised cleanly ABOVE the restored ocean-blue entrance canopy.
  // -------------------------------------------------------------------------
  makeBox(scene, "frontWallL", 10.0, 3.35, 0.45, -9.2, apY + 1.675, 19.4, matWallCyan, { collide: true, camBlock: true });
  makeBox(scene, "frontWallR", 10.0, 3.35, 0.45, 9.2, apY + 1.675, 19.4, matWallCyan, { collide: true, camBlock: true });
  makeBox(scene, "frontMidTrim", 28.4, 0.28, 0.58, 0, 4.10, 19.4, matWallTrim);

  // Clean front signboard positioned high at Y = 5.65 (CLEAR above canopy Y = 4.20!)
  const mainSignTex = createSignTexture(scene, "mainEntranceSignTex", "NHÀ THI ĐẤU ĐA NĂNG", "", "#0f4c81", "#f8fafc", "#38bdf8");
  const mainSignMat = makeMat(scene, "mainSignMat", "#ffffff", { texture: mainSignTex, emissiveHex: "#1c2c3f" });
  const mainSign = MeshBuilder.CreatePlane("mainEntranceSign", { width: 7.8, height: 1.48 }, scene);
  mainSign.position.set(0, 5.65, 19.72);
  mainSign.material = mainSignMat;
  mainSign.rotation.y = Math.PI;

  // Relocated WC NAM & WC NỮ on outer front facade walls
  for (const [label, wx, title] of [
    ["wcMenFront", 10.2, "WC NAM"],
    ["wcWomenFront", -10.2, "WC NỮ"],
  ] as const) {
    makeBox(scene, `${label}Frame`, 1.48, 2.48, 0.20, wx, apY + 1.24, 19.62, matColumnWhite);
    makeBox(scene, `${label}Door`, 1.24, 2.28, 0.14, wx, apY + 1.14, 19.68, matDoorDark, { collide: true });
    makeBox(scene, `${label}Awning`, 1.9, 0.12, 0.72, wx, apY + 2.66, 19.95, matWallTrim);
    const wcTex = createSignTexture(scene, `${label}Tex`, title, "", "#0369a1", "#f8fafc", "#bae6fd");
    const wcMat = makeMat(scene, `${label}Mat`, "#ffffff", { texture: wcTex });
    const plaque = MeshBuilder.CreatePlane(`${label}Plaque`, { width: 1.28, height: 0.34 }, scene);
    plaque.position.set(wx, apY + 2.94, 19.72);
    plaque.rotation.y = Math.PI;
    plaque.material = wcMat;
  }

  // Front straight glass curtain wall sealed tightly up to lotus-leaf roof underside
  const frontRoofY = getRoofUndersideY(0, 19.42) + 0.18;
  const frontGlassH = frontRoofY - 4.10;
  makeBox(scene, "frontGlassCenter", 28.4, frontGlassH, 0.12, 0, 4.10 + frontGlassH * 0.5, 19.42, matGlass, { collide: true });
  for (let mx = -14.0; mx <= 14.0; mx += 2.8) {
    const colTop = getRoofUndersideY(mx, 19.42) + 0.15;
    const ch = colTop - 4.10;
    makeBox(scene, `frontMulV_${mx}`, 0.16, ch, 0.22, mx, 4.10 + ch * 0.5, 19.42, matMullion);
  }
  for (const my of [4.25, 6.20, 8.20, 10.20, 12.10]) {
    makeBox(scene, `frontMulH_${my}`, 28.6, 0.15, 0.22, 0, my, 19.42, matMullion);
  }
  for (const cx of [-14.2, -9.2, -4.4, 4.4, 9.2, 14.2]) {
    const cTop = getRoofUndersideY(cx, 19.45) + 0.12;
    const ch = cTop - apY;
    makeBox(scene, `frontCol_${cx}`, 0.68, ch, 0.68, cx, apY + ch * 0.5, 19.45, matWallCyan, { collide: true });
  }

  // Curved Front-Left & Front-Right corners sealed flush up to roof underside
  const arcSegs = 7;
  for (const side of [-1, 1] as const) {
    for (let i = 0; i < arcSegs; i++) {
      const a0 = (Math.PI / 2) * (i / arcSegs);
      const a1 = (Math.PI / 2) * ((i + 1) / arcSegs);
      const p0 = new Vector3(side * (cornerHalf + wallArcR * Math.sin(a0)), 0, cornerZ + wallArcR * Math.cos(a0));
      const p1 = new Vector3(side * (cornerHalf + wallArcR * Math.sin(a1)), 0, cornerZ + wallArcR * Math.cos(a1));
      const mid = p0.add(p1).scale(0.5);
      const segLen = Vector3.Distance(p0, p1) + 0.14;
      const yaw = Math.atan2(p1.x - p0.x, p1.z - p0.z);

      const segTopY = getRoofUndersideY(mid.x, mid.z) + 0.25;
      const glsH = segTopY - 4.10;

      const low = MeshBuilder.CreateBox(`cornerLow_${side}_${i}`, { width: 0.44, height: 3.35, depth: segLen }, scene);
      low.position.set(mid.x, apY + 1.675, mid.z);
      low.rotation.y = yaw;
      low.material = matWallCyan;
      low.checkCollisions = true;
      low.metadata = { camBlock: true };

      const trim = MeshBuilder.CreateBox(`cornerTrim_${side}_${i}`, { width: 0.56, height: 0.28, depth: segLen }, scene);
      trim.position.set(mid.x, 4.10, mid.z);
      trim.rotation.y = yaw;
      trim.material = matWallTrim;

      const gls = MeshBuilder.CreateBox(`cornerGlass_${side}_${i}`, { width: 0.12, height: glsH, depth: segLen }, scene);
      gls.position.set(mid.x, 4.10 + glsH * 0.5, mid.z);
      gls.rotation.y = yaw;
      gls.material = matGlass;
      gls.checkCollisions = true;

      const mul = MeshBuilder.CreateBox(`cornerMul_${side}_${i}`, { width: 0.24, height: glsH + 0.1, depth: 0.18 }, scene);
      mul.position.set(p0.x, 4.10 + glsH * 0.5, p0.z);
      mul.rotation.y = yaw;
      mul.material = matMullion;

      for (const my of [6.20, 8.20, 10.20, 11.80]) {
        if (my > segTopY - 0.3) continue;
        const hm = MeshBuilder.CreateBox(`cornerHMul_${side}_${i}_${my}`, { width: 0.22, height: 0.14, depth: segLen }, scene);
        hm.position.set(mid.x, my, mid.z);
        hm.rotation.y = yaw;
        hm.material = matMullion;
      }
    }
  }

  // Open Central Entrance Tunnel (with U-stair arch openings at Z = 12.6..14.8)
  for (const side of [-1, 1] as const) {
    const tx = side * 4.25;
    makeBox(scene, `tunnelWallFront_${side}`, 0.36, 3.35, 4.5, tx, apY + 1.675, 17.15, matWallCyan, { collide: true, camBlock: true });
    makeBox(scene, `tunnelWallBack_${side}`, 0.36, 3.35, 2.7, tx, apY + 1.675, 11.25, matWallCyan, { collide: true, camBlock: true });
    makeBox(scene, `tunnelArchBeam_${side}`, 0.36, 0.85, 2.4, tx, apY + 2.92, 13.8, matWallTrim);
  }
  makeBox(scene, "tunnelCeiling", 8.88, 0.38, 9.6, 0, 3.92, 14.6, matConcreteRiser, { collide: true, walkable: true, camBlock: true });
  makeBox(scene, "tunnelMouthParapet", 8.8, 0.34, 0.34, 0, 4.22, 10.02, matWallTrim, { collide: true });

  // Continuous gray safety railing along tunnel mouth + SLOPED side railings protecting Red VIP seats!
  buildContinuousRailing(
    scene,
    "tunnelMouthRail",
    [new Vector3(-4.22, 4.10, 10.05), new Vector3(4.22, 4.10, 10.05)],
    matRailGray,
    true
  );
  for (const side of [-1, 1] as const) {
    buildContinuousRailing(
      scene,
      `redVipSideRail_${side}`,
      [
        new Vector3(side * 4.22, 4.10, 10.05),
        new Vector3(side * 4.22, 4.38, 13.55),
        new Vector3(side * 4.22, conY, 17.12),
      ],
      matRailGray,
      true
    );
  }

  // Sport Directory Kiosk inside right front tunnel wall
  const kioskTex = createSignTexture(scene, "kioskScreenTex", "CHỌN MÔN THỂ THAO", "Nhấn [E] để xem 6 khu vực", "#0c4a6e", "#e0f2fe", "#38bdf8");
  const kioskScreenMat = makeMat(scene, "kioskScreenMat", "#ffffff", { texture: kioskTex, emissiveHex: "#1c3347" });
  makeBox(scene, "sportsKioskStand", 0.28, 2.1, 1.55, -3.88, apY + 1.05, 16.5, matDoorDark, { collide: true });
  const kioskScreen = MeshBuilder.CreatePlane("sportsKioskScreen", { width: 1.4, height: 0.9 }, scene);
  kioskScreen.position.set(-3.72, apY + 1.42, 16.5);
  kioskScreen.rotation.y = -Math.PI / 2;
  kioskScreen.material = kioskScreenMat;

  // -------------------------------------------------------------------------
  // 5. Side Walls (TRUE LEFT +X has 2nd-Floor Doorway to Exterior Balcony!)
  // -------------------------------------------------------------------------
  const sideTopY = getRoofUndersideY(sideWallX, 0) + 0.25;
  const sideUpperH = sideTopY - conY;

  // TRUE RIGHT (-X) solid side wall
  makeBox(scene, "sideLow_R", 0.45, 5.45, 28.8, -sideWallX, apY + 2.725, -2.2, matWallCyan, { collide: true, camBlock: true });
  makeBox(scene, "sideHigh_R", 0.30, sideUpperH, 28.8, -sideWallX, conY + sideUpperH * 0.5, -2.2, matWallIce, { collide: true, camBlock: true });
  for (let lz = -14.5; lz <= 11.5; lz += 1.65) {
    const lh = getRoofUndersideY(-sideWallX, lz) + 0.15 - conY;
    makeBox(scene, `louvre_R_${lz}`, 0.28, lh, 0.22, -sideWallX - 0.28, conY + lh * 0.5, lz, matMullion);
  }

  // TRUE LEFT (+X) side wall with REAL 2nd-floor DOOR OPENING at Z = 6.2 .. 8.4!
  makeBox(scene, "sideLow_L", 0.45, 5.45, 28.8, sideWallX, apY + 2.725, -2.2, matWallCyan, { collide: true, camBlock: true });
  makeBox(scene, "sideHigh_L_back", 0.34, sideUpperH, 22.8, sideWallX, conY + sideUpperH * 0.5, -5.2, matWallIce, { collide: true, camBlock: true });
  makeBox(scene, "sideHigh_L_front", 0.34, sideUpperH, 3.8, sideWallX, conY + sideUpperH * 0.5, 10.3, matWallIce, { collide: true, camBlock: true });
  const lintelH = sideTopY - (conY + 2.60);
  makeBox(scene, "sideHigh_L_lintel", 0.34, lintelH, 2.2, sideWallX, conY + 2.60 + lintelH * 0.5, 7.3, matWallIce, { collide: true, camBlock: true });
  for (let lz = -14.5; lz <= 11.5; lz += 1.65) {
    if (lz >= 5.6 && lz <= 8.9) continue;
    const lh = getRoofUndersideY(sideWallX, lz) + 0.15 - conY;
    makeBox(scene, `louvre_L_${lz}`, 0.28, lh, 0.22, sideWallX + 0.28, conY + lh * 0.5, lz, matMullion);
  }

  // Interactive Hinged 2nd-Floor Balcony Door (+X side!)
  makeBox(scene, "balconyDoorFrameL", 0.44, 2.65, 0.16, sideWallX, conY + 1.325, 6.18, matWallTrim);
  makeBox(scene, "balconyDoorFrameR", 0.44, 2.65, 0.16, sideWallX, conY + 1.325, 8.42, matWallTrim);
  makeBox(scene, "balconyDoorFrameT", 0.44, 0.18, 2.40, sideWallX, conY + 2.64, 7.30, matWallTrim);

  const doorSignTex = createSignTexture(scene, "balconyDoorSignTex", "VÀO KHÁN ĐÀI TẦNG 2", "Nhấn [E] mở / đóng cửa", "#0c4a6e", "#f8fafc", "#38bdf8");
  const doorSignMat = makeMat(scene, "balconyDoorSignMat", "#ffffff", { texture: doorSignTex });
  const doorPlaque = MeshBuilder.CreatePlane("balconyDoorPlaque", { width: 2.0, height: 0.44 }, scene);
  doorPlaque.position.set(sideWallX + 0.28, conY + 3.05, 7.30);
  doorPlaque.rotation.y = Math.PI / 2; // Face +X outward onto exterior balcony
  doorPlaque.material = doorSignMat;

  const doorPivot = new TransformNode("balconyDoorPivot", scene);
  doorPivot.position.set(sideWallX, conY, 6.26);
  const doorLeaf = MeshBuilder.CreateBox("balconyDoorLeaf", { width: 0.10, height: 2.52, depth: 2.06 }, scene);
  doorLeaf.parent = doorPivot;
  doorLeaf.position.set(0, 1.26, 1.03);
  doorLeaf.material = matDoorGlass;
  const doorStile = MeshBuilder.CreateBox("balconyDoorStile", { width: 0.13, height: 2.52, depth: 0.16 }, scene);
  doorStile.parent = doorPivot;
  doorStile.position.set(0, 1.26, 1.98);
  doorStile.material = matDoorDark;
  const doorHandle = MeshBuilder.CreateBox("balconyDoorHandle", { width: 0.24, height: 0.34, depth: 0.06 }, scene);
  doorHandle.parent = doorPivot;
  doorHandle.position.set(0, 1.08, 1.88);
  doorHandle.material = matColumnWhite;
  doorLeaf.checkCollisions = true;

  let isBalconyDoorOpen = false;
  let balconyDoorAngle = 0;

  // EXTERIOR 2ND-FLOOR BALCONY on TRUE LEFT (+X) — flush edge-to-edge with stair top at X = 24.0!
  // Stair top edge sits EXACTLY at X = 24.0, Z in [9.20, 11.40], Y = 6.20.
  makeBox(scene, "extBalconyDeck", 2.6, 0.34, 8.2, 22.7, conY - 0.17, 7.3, matConcreteTread, { walkable: true });
  for (const bz of [3.8, 7.4]) {
    makeBox(scene, `extBalconyCol_${bz}`, 0.42, conY - apY, 0.42, 23.6, apY + (conY - apY) * 0.5, bz, matWallCyan, { collide: true });
  }
  buildContinuousRailing(
    scene,
    "extBalconyRail",
    [new Vector3(21.4, conY, 3.25), new Vector3(23.95, conY, 3.25), new Vector3(23.95, conY, 9.28)],
    matRailGray,
    true
  );
  buildContinuousRailing(
    scene,
    "extBalconyRailEnd",
    [new Vector3(21.4, conY, 11.32), new Vector3(23.95, conY, 11.32)],
    matRailGray,
    true
  );

  // Seamless Interior Mezzanine Galleries + Curved Corner Concourse Decks + Continuous Railing!
  for (const side of [-1, 1] as const) {
    // Straight side mezzanine gallery (Z = -16.6 .. +12.2)
    makeBox(scene, `mezzanine_${side}`, 2.6, 0.30, 29.0, side * 20.1, conY - 0.15, -2.2, matConcreteTread, { walkable: true });

    // Curved corner concrete concourse bridge connecting straight side mezzanine -> upper concourse!
    const innerR = 4.8;
    const midR = 6.0;
    const bridgeSegs = 6;
    const railPts: Vector3[] = [new Vector3(side * 18.85, conY, -16.2), new Vector3(side * 18.85, conY, cornerZ)];
    for (let i = 0; i < bridgeSegs; i++) {
      const a0 = (Math.PI / 2) * (1 - i / bridgeSegs);
      const a1 = (Math.PI / 2) * (1 - (i + 1) / bridgeSegs);
      const am = (a0 + a1) * 0.5;
      const deck = MeshBuilder.CreateBox(`cornerDeck_${side}_${i}`, { width: 2.8, height: 0.30, depth: 2.9 }, scene);
      deck.position.set(side * (cornerHalf + midR * Math.sin(am)), conY - 0.15, cornerZ + midR * Math.cos(am));
      deck.rotation.y = side * am;
      deck.material = matConcreteTread;
      deck.receiveShadows = true;
      deck.isPickable = true;
      deck.metadata = { walkable: true };

      railPts.push(new Vector3(side * (cornerHalf + innerR * Math.sin(a1)), conY, cornerZ + innerR * Math.cos(a1)));
    }
    // Seamlessly continue along straight upper concourse inner edge to the OPEN Flight 2 stair landing (X = +-8.3)!
    railPts.push(new Vector3(side * 8.3, conY, 17.05));
    buildContinuousRailing(scene, `concourseLoopRail_${side}`, railPts, matRailGray, true);
  }

  // Straight upper concourse slab behind top seats
  makeBox(scene, "upperConcourse", 29.0, 0.34, 2.5, 0, conY - 0.17, 18.15, matConcreteTread, { walkable: true });
  // Center concourse railing behind Red VIP seats (leaving neat 1.2m walk-in entries at X = +-3.6 & OPEN stair landings X = +-[6.0..8.3]!)
  buildContinuousRailing(
    scene,
    "upperCenterRailL",
    [new Vector3(-6.0, conY, 17.12), new Vector3(-4.22, conY, 17.12)],
    matRailGray,
    true
  );
  buildContinuousRailing(
    scene,
    "upperCenterRailR",
    [new Vector3(4.22, conY, 17.12), new Vector3(6.0, conY, 17.12)],
    matRailGray,
    true
  );
  buildUssh3DSign(scene, matUsshRed);

  // Back Wall sealed flush up to roof underside + UNOBSTRUCTED motto banner!
  const backTopY = getRoofUndersideY(0, -16.6) + 0.25;
  const backUpperH = backTopY - 4.05;
  makeBox(scene, "backWallLow", 43.2, 3.3, 0.45, 0, apY + 1.65, -16.6, matWallCyan, { collide: true, camBlock: true });
  makeBox(scene, "backWallHigh", 43.2, backUpperH, 0.40, 0, 4.05 + backUpperH * 0.5, -16.6, matWallIce, { collide: true, camBlock: true });
  for (const bx of [-16, -8, 0, 8, 16]) {
    const bh = getRoofUndersideY(bx, -16.6) + 0.1 - apY;
    makeBox(scene, `backButtress_${bx}`, 0.9, bh, 0.95, bx, apY + bh * 0.5, -17.05, matWallCyan);
  }
  const winGlowMat = makeMat(scene, "winGlow", "#eaf7ff", { emissiveHex: "#c8ebff", alpha: 0.9 });
  for (const wx of [-12.5, -5.0, 5.0, 12.5]) {
    makeBox(scene, `backWin_${wx}`, 1.15, 6.0, 0.46, wx, apY + 6.6, -16.58, winGlowMat);
  }
  const mottoTex = createSportsMottoBannerTexture(scene);
  const mottoMat = makeMat(scene, "mottoMat", "#ffffff", { texture: mottoTex, emissiveHex: "#202226" });
  const mottoPlane = MeshBuilder.CreatePlane("mottoBanner", { width: 11.4, height: 1.90 }, scene);
  mottoPlane.position.set(0, 7.6, -16.25);
  mottoPlane.rotation.y = Math.PI;
  mottoPlane.material = mottoMat;

  // -------------------------------------------------------------------------
  // 6. Grandstands: U-Shaped Stairs (OPEN toward blue rows!), Trimmed Curved Seats
  // -------------------------------------------------------------------------
  makeBox(scene, "standFrontWallL", 13.0, 1.65, 0.35, -14.8, apY + 0.825, 9.9, matWallCyan, { collide: true, camBlock: true });
  makeBox(scene, "standFrontWallR", 13.0, 1.65, 0.35, 14.8, apY + 0.825, 9.9, matWallCyan, { collide: true, camBlock: true });
  buildContinuousRailing(scene, "standFrontRailL", [new Vector3(-20.9, apY + 1.65, 9.9), new Vector3(-8.4, apY + 1.65, 9.9)], matRailGray, true);
  buildContinuousRailing(scene, "standFrontRailR", [new Vector3(8.4, apY + 1.65, 9.9), new Vector3(20.9, apY + 1.65, 9.9)], matRailGray, true);

  // U-Shaped Interior Staircases (Outer Flight 2 railing REMOVED so players walk freely into Blue seat rows!)
  const midY = apY + 1.55;
  for (const side of [-1, 1] as const) {
    const f1X = side * 5.2;
    const f2X = side * 7.2;

    for (let i = 0; i < 8; i++) {
      const t = (i + 1) / 8;
      const sh = t * (midY - apY);
      const sz = 12.5 - (i / 8) * 3.1;
      makeBox(scene, `uStairF1_${side}_${i}`, 1.72, sh, 0.44, f1X, apY + sh * 0.5, sz, matConcreteTread);
    }
    addWalkableRamp(scene, `uRampF1_${side}`, 1.85, f1X, apY, 12.7, midY, 9.1);

    makeBox(scene, `uMidLanding_${side}`, 3.9, midY - apY, 1.9, side * 6.2, apY + (midY - apY) * 0.5, 8.25, matConcreteTread, { walkable: true });
    makeBox(scene, `uMidLip_${side}`, 3.9, 0.14, 1.9, side * 6.2, midY - 0.08, 8.25, matConcreteRiser);
    buildContinuousRailing(
      scene,
      `uMidRail_${side}`,
      [
        new Vector3(side * 4.35, midY, 9.15),
        new Vector3(side * 4.35, midY, 7.38),
        new Vector3(side * 8.10, midY, 7.38),
        new Vector3(side * 8.10, midY, 9.20),
      ],
      matRailGray,
      true
    );

    for (let i = 0; i < 16; i++) {
      const t = (i + 1) / 16;
      const sh = midY + t * (conY - midY);
      const sz = 9.35 + (i / 16) * 7.8;
      makeBox(scene, `uStairF2_${side}_${i}`, 1.86, sh - apY, 0.54, f2X, apY + (sh - apY) * 0.5, sz, matConcreteTread);
    }
    addWalkableRamp(scene, `uRampF2_${side}`, 1.95, f2X, midY, 9.1, conY, 17.45);
    // Keep ONLY inner drop-off railing; OUTER side toward Blue seats stays completely OPEN!
    buildContinuousRailing(
      scene,
      `uF2RailIn_${side}`,
      [new Vector3(side * 6.24, midY, 9.2), new Vector3(side * 6.24, conY, 17.12)],
      matRailGray,
      false
    );
  }

  // Concrete Tiers + Vibrant Blue & Red Seats (outer 3-4 seats trimmed cleanly clear of curved walls!)
  const numTiers = 8;
  const tierStartZ = 10.45;
  const tierStepZ = 0.86;
  const tierStartY = apY + 1.55;
  const tierStepY = 0.52;

  const blueSeats: SeatTransform[] = [];
  const redSeats: SeatTransform[] = [];
  const dynamicSeats: InteractableItem[] = [];

  for (let row = 0; row < numTiers; row++) {
    const rz = tierStartZ + row * tierStepZ;
    const ry = tierStartY + row * tierStepY;

    // Exact curved-wall & curved-corner-balcony clearance so zero seats ever clip!
    const dz = Math.max(0, rz - cornerZ);
    const curveWallX = cornerHalf + Math.sqrt(Math.max(0, wallArcR * wallArcR - dz * dz));
    const innerBridgeR = 4.65;
    const bridgeClearX = dz > 0 ? cornerHalf + Math.sqrt(Math.max(0, innerBridgeR * innerBridgeR - dz * dz)) : 18.0;
    const rawMaxSeatX = Math.min(17.8, curveWallX - 1.55, bridgeClearX - 0.45);

    for (const side of [-1, 1] as const) {
      const innerAbsX = 8.8;
      const candidateXs: number[] = [];
      for (let absX = innerAbsX; absX <= rawMaxSeatX; absX += 0.72) {
        candidateXs.push(absX);
      }
      // Explicitly remove the outermost 5 blue seats on the top 2 rows (row 6 & 7) on BOTH sides!
      const finalSeatXs =
        row >= 6 ? candidateXs.slice(0, Math.max(0, candidateXs.length - 5)) : candidateXs;

      const lastSeatX = finalSeatXs.length > 0 ? finalSeatXs[finalSeatXs.length - 1] : innerAbsX;
      const wingMaxX = row >= 6 ? Math.min(14.5, lastSeatX + 0.65) : Math.min(20.6, curveWallX - 0.15);
      const wingW = Math.max(3.6, wingMaxX - 8.4);
      const wingCenterX = side * (8.4 + wingW * 0.5);
      makeBox(scene, `tierBase_${side}_${row}`, wingW, ry - apY - 0.08, tierStepZ + 0.04, wingCenterX, apY + (ry - apY - 0.08) * 0.5, rz, matConcreteRiser);
      makeBox(scene, `tierTread_${side}_${row}`, wingW, 0.08, tierStepZ + 0.06, wingCenterX, ry - 0.04, rz, matConcreteTread, { walkable: true });

      for (const absX of finalSeatXs) {
        const sx = side * absX;
        const pos = new Vector3(sx, ry, rz);
        blueSeats.push({ position: pos, rotationY: 0 });
        dynamicSeats.push({
          id: `seat_blue_${side}_${row}_${absX.toFixed(1)}`,
          kind: "seat",
          label: `Ghế Xanh · Hàng ${row + 1}`,
          prompt: `Ngồi ghế Xanh (Hàng ${row + 1})`,
          position: { x: pos.x, y: ry + 0.14, z: pos.z },
          radius: 1.18,
          seatYaw: Math.PI,
        });
      }
    }

    if (row >= 4) {
      const slabH = ry - 3.92;
      makeBox(scene, `tierBase_C_${row}`, 8.6, slabH - 0.08, tierStepZ + 0.04, 0, 3.92 + (slabH - 0.08) * 0.5, rz, matConcreteRiser);
      makeBox(scene, `tierTread_C_${row}`, 8.6, 0.08, tierStepZ + 0.06, 0, ry - 0.04, rz, matConcreteTread, { walkable: true });
      for (let x = -3.7; x <= 3.7; x += 0.72) {
        const pos = new Vector3(x, ry, rz);
        redSeats.push({ position: pos, rotationY: 0 });
        dynamicSeats.push({
          id: `seat_red_${row}_${x.toFixed(1)}`,
          kind: "seat",
          label: `Ghế Đỏ VIP · Hàng ${row + 1}`,
          prompt: `Ngồi ghế Đỏ VIP (Hàng ${row + 1})`,
          position: { x: pos.x, y: ry + 0.14, z: pos.z },
          radius: 1.18,
          seatYaw: Math.PI,
        });
      }
    }
  }

  addWalkableRamp(scene, "standRampL", 9.6, -13.2, tierStartY, tierStartZ - 0.3, conY, 17.5);
  addWalkableRamp(scene, "standRampR", 9.6, 13.2, tierStartY, tierStartZ - 0.3, conY, 17.5);

  const benchXs = [-16.6, -12.0, 12.0, 16.6];
  for (const bx of benchXs) {
    for (const dx of [-0.9, -0.3, 0.3, 0.9]) {
      dynamicSeats.push({
        id: `seat_bench_${bx}_${dx}`,
        kind: "seat",
        label: "Ghế chờ đội bóng",
        prompt: "Ngồi ghế chờ bên sân",
        position: { x: bx + dx, y: apY + 0.44, z: 9.15 },
        radius: 1.25,
        seatYaw: Math.PI,
      });
    }
  }

  // Smooth curved ramp segments matching curved_exterior_stair.glb flush with balcony at X = 24.0!
  const stairCenterX = 24.0;
  const stairCenterZ = 14.0;
  const stairMidR = 3.7;
  const stairSegs = 9;
  for (let i = 0; i < stairSegs; i++) {
    const t0 = i / stairSegs;
    const t1 = (i + 1) / stairSegs;
    const a0 = (-8 + t0 * 98) * (Math.PI / 180);
    const a1 = (-8 + t1 * 98) * (Math.PI / 180);
    const x0 = stairCenterX + stairMidR * Math.cos(a0);
    const z0 = stairCenterZ - stairMidR * Math.sin(a0);
    const x1 = stairCenterX + stairMidR * Math.cos(a1);
    const z1 = stairCenterZ - stairMidR * Math.sin(a1);
    const y0 = apY + t0 * (conY - apY);
    const y1 = apY + t1 * (conY - apY);
    const segLen = Math.hypot(x1 - x0, z1 - z0, y1 - y0);
    const seg = MeshBuilder.CreateBox(`extStairRamp_${i}`, { width: 2.35, height: 0.18, depth: segLen + 0.3 }, scene);
    seg.position.set((x0 + x1) * 0.5, (y0 + y1) * 0.5 - 0.04, (z0 + z1) * 0.5);
    seg.rotation.y = Math.atan2(x1 - x0, z1 - z0);
    seg.rotation.x = -Math.atan2(y1 - y0, Math.hypot(x1 - x0, z1 - z0));
    seg.isVisible = false;
    seg.isPickable = true;
    seg.metadata = { walkable: true };
  }

  // -------------------------------------------------------------------------
  // 7. Brick-Bordered Planter Beds Framing the Plaza
  // -------------------------------------------------------------------------
  buildBrickPlanter(scene, "planterL1", -14.2, 34.0, 9.6, 4.2, matPlanterBrick, matPlanterCap, matSoil);
  buildBrickPlanter(scene, "planterR1", 14.2, 34.0, 9.6, 4.2, matPlanterBrick, matPlanterCap, matSoil);
  buildBrickPlanter(scene, "planterL2", -14.2, 41.2, 9.6, 3.6, matPlanterBrick, matPlanterCap, matSoil);
  buildBrickPlanter(scene, "planterR2", 14.2, 41.2, 9.6, 3.6, matPlanterBrick, matPlanterCap, matSoil);
  buildBrickPlanter(scene, "planterSideR", -26.8, 17.5, 4.8, 8.6, matPlanterBrick, matPlanterCap, matSoil);

  // -------------------------------------------------------------------------
  // 8. Load & Place All 13 Blender Architecture/Prop GLB Assets
  // -------------------------------------------------------------------------
  void loadArenaModels(scene).then((models) => {
    const all = [
      models.roofAndTrusses,
      models.seatTemplate,
      models.playerBench,
      models.airCooler,
      models.curvedStair,
      models.futsalGoal,
      models.basketballHoop,
      models.badmintonNet,
      models.campusTree,
      models.campusBush,
      models.campusLamp,
      models.stoneBench,
      models.outdoorFitness,
    ];
    const loadedCount = all.filter(Boolean).length;

    spawnModelInstance(models.roofAndTrusses, "ArenaRoofInstance", new Vector3(0, 0, 0), 0, 1);
    buildInstancedStadiumSeats(scene, models.seatTemplate, blueSeats, redSeats);

    for (const bx of benchXs) {
      spawnModelInstance(models.playerBench, `PlayerBench_${bx}`, new Vector3(bx, apY + 0.02, 9.15), 0, 1);
      makeBox(scene, `benchCol_${bx}`, 2.45, 0.85, 0.56, bx, apY + 0.42, 9.15, null, { collide: true, invisible: true });
    }
    for (const cx of [-9.2, 9.2, 19.6]) {
      spawnModelInstance(models.airCooler, `AirCooler_${cx}`, new Vector3(cx, apY + 0.02, 9.18), 0, 1);
      makeBox(scene, `coolerCol_${cx}`, 0.86, 1.56, 0.62, cx, apY + 0.78, 9.18, null, { collide: true, invisible: true });
    }

    spawnModelInstance(models.curvedStair, "CurvedExteriorStairInstance", new Vector3(stairCenterX, apY, stairCenterZ), 0, 1);

    spawnModelInstance(models.futsalGoal, "FutsalGoalWest", new Vector3(-18.2, apY + 0.02, -3.2), Math.PI / 2, 1);
    spawnModelInstance(models.futsalGoal, "FutsalGoalEast", new Vector3(18.2, apY + 0.02, -3.2), -Math.PI / 2, 1);

    spawnModelInstance(models.basketballHoop, "BasketballHoopLeft", new Vector3(-8.4, apY + 0.02, -14.8), 0, 1);
    spawnModelInstance(models.basketballHoop, "BasketballHoopRight", new Vector3(8.4, apY + 0.02, -14.8), 0, 1);

    spawnModelInstance(models.badmintonNet, "BadmintonNetIndoor1", new Vector3(-6.2, apY + 0.02, 2.5), 0, 1);
    spawnModelInstance(models.badmintonNet, "BadmintonNetIndoor2", new Vector3(8.6, apY + 0.02, -2.5), 0, 1);
    spawnModelInstance(models.badmintonNet, "BadmintonNetOutdoor1", new Vector3(30.0, apY + 0.02, 10.2), 0, 1);

    // Outdoor fitness on TRUE RIGHT (-X) aligned with rotationY = 0 for exact pull-up/bike snap!
    spawnModelInstance(models.outdoorFitness, "OutdoorFitnessInstance", new Vector3(-28.5, 0.0, 24.5), 0, 1);

    const bushSpots: Array<[number, number, number, number]> = [
      [-17.4, 0.48, 34.0, 1.05], [-14.2, 0.48, 34.0, 1.15], [-11.0, 0.48, 34.0, 1.02],
      [11.0, 0.48, 34.0, 1.04], [14.2, 0.48, 34.0, 1.15], [17.4, 0.48, 34.0, 1.0],
      [-17.0, 0.48, 41.2, 1.08], [-11.4, 0.48, 41.2, 1.0],
      [11.4, 0.48, 41.2, 1.02], [17.0, 0.48, 41.2, 1.08],
      [-26.8, 0.48, 14.5, 1.1], [-26.8, 0.48, 17.5, 1.15], [-26.8, 0.48, 20.5, 1.05],
    ];
    bushSpots.forEach(([bx, by, bz, sc], idx) => {
      spawnModelInstance(models.campusBush, `CampusBush_${idx}`, new Vector3(bx, by, bz), idx * 0.9, sc);
    });

    const lampSpots: Array<[number, number]> = [
      [-9.6, 31.6], [9.6, 31.6], [-9.6, 38.0], [9.6, 38.0], [-9.6, 44.5], [9.6, 44.5],
      [-24.5, 29.5], [24.5, 29.5],
    ];
    lampSpots.forEach(([lx, lz], idx) => {
      spawnModelInstance(models.campusLamp, `CampusLamp_${idx}`, new Vector3(lx, 0.0, lz), 0, 1);
    });

    const stoneBenchSpots: Array<[number, number, number, number]> = [
      [-12.0, 0.02, 31.2, Math.PI], [12.0, 0.02, 31.2, Math.PI],
      [-12.0, 0.02, 38.4, Math.PI], [12.0, 0.02, 38.4, Math.PI],
      [-12.0, apY + 0.02, -17.6, 0], [0.0, apY + 0.02, -17.6, 0], [12.0, apY + 0.02, -17.6, 0],
    ];
    stoneBenchSpots.forEach(([sx, sy, sz, rot], idx) => {
      spawnModelInstance(models.stoneBench, `StoneBench_${idx}`, new Vector3(sx, sy, sz), rot, 1);
    });

    const treePositions: Array<[number, number, number, number]> = [
      [-14.2, 0.45, 41.2, 0.95], [14.2, 0.45, 41.2, 0.98],
      [-24.0, 0.0, 34.5, 1.15], [24.0, 0.0, 34.5, 1.15],
      [34.5, 0.0, 26.5, 1.2], [41.0, 0.0, 12.0, 1.25], [41.5, 0.0, -2.0, 1.18],
      [37.5, 0.0, -17.5, 1.2], [22.0, 0.0, -25.0, 1.15], [8.0, 0.0, -25.5, 1.1],
      [-8.5, 0.0, -26.0, 1.18], [-22.0, 0.0, -24.5, 1.12], [-31.5, 0.0, -14.0, 1.22],
      [-31.0, 0.0, -1.0, 1.1], [-34.5, 0.0, 11.5, 1.15], [-35.5, 0.0, 27.5, 1.08],
    ];
    treePositions.forEach(([tx, ty, tz, sc], idx) => {
      spawnModelInstance(models.campusTree, `CampusTree_${idx}`, new Vector3(tx, ty, tz), idx * 1.17, sc);
    });

    callbacks.onAssetsLoaded?.({ loadedCount, totalCount: all.length });
  });

  // -------------------------------------------------------------------------
  // 9. Player Avatar (Modular GLB Pack), 6 NPCs, Camera, Controls & Interactions
  // -------------------------------------------------------------------------
  const spawnPoint = TOUR_POINTS[0];
  const initialPos = new Vector3(spawnPoint.position.x, spawnPoint.position.y, spawnPoint.position.z);

  ensureDaylightPbrEnvironment(scene);

  const playerAvatar = createRiggedAvatar(scene, {
    name: "playerAvatar",
    appearance: initialAppearance,
    scale: 1.0,
    shadowGen,
  });

  const npcGroup = createCampusNpcs(scene);
  const thirdPersonCam = createThirdPersonCamera(scene, canvas, initialPos, spawnPoint.yaw);
  const playerCtrl = createPlayerController(scene, thirdPersonCam.camera, playerAvatar, initialPos, spawnPoint.yaw);

  const doorInteractable: InteractableItem = {
    id: "balcony_door_toggle",
    kind: "door",
    label: "Cửa vào Tầng 2 – Khán đài",
    prompt: "Mở cửa đi vào tầng 2 khán đài",
    position: { x: sideWallX, y: conY, z: 7.3 },
    radius: 2.8,
  };

  const primaryInteractables: InteractableItem[] = [
    ...npcGroup.interactables,
    doorInteractable,
    {
      id: "kiosk_sports_dir",
      kind: "sports_board",
      label: "Bảng chọn Môn thể thao",
      prompt: "Mở danh mục 6 môn thể thao",
      position: { x: -3.4, y: apY, z: 16.5 },
      radius: 2.9,
    },
    {
      id: "fitness_pullup_station",
      kind: "fitness_pullup",
      label: "Xà đơn ngoài trời",
      prompt: "Đu xà đơn",
      position: { x: -27.4, y: 0.0, z: 24.85 },
      radius: 1.8,
      seatYaw: 0,
    },
    {
      id: "fitness_bike_station",
      kind: "fitness_bike",
      label: "Xe đạp tập ngoài trời",
      prompt: "Đạp xe tập thể dục",
      position: { x: -29.61, y: 0.98, z: 24.5 },
      radius: 1.8,
      seatYaw: -Math.PI / 2,
    },
  ];
  const scanner = new InteractionScanner(primaryInteractables);
  scanner.setDynamicSeats(dynamicSeats);

  let currentZoneId: string | null = null;
  let currentInteractable: InteractableItem | null = null;
  let currentActivity: PlayerActivityMode = "free";

  const triggerInteract = () => {
    if (playerCtrl.getActivityMode() !== "free") {
      playerCtrl.exitActivity();
      return;
    }
    if (!currentInteractable) return;
    if (currentInteractable.kind === "npc") {
      callbacks.onOpenDialogue?.(currentInteractable);
    } else if (currentInteractable.kind === "sports_board") {
      callbacks.onOpenSportsMenu?.();
    } else if (currentInteractable.kind === "uniform_booth") {
      callbacks.onOpenCustomizer?.();
    } else if (currentInteractable.kind === "door") {
      isBalconyDoorOpen = !isBalconyDoorOpen;
      doorLeaf.checkCollisions = !isBalconyDoorOpen;
      doorInteractable.prompt = isBalconyDoorOpen
        ? "Đóng cửa ban công tầng 2"
        : "Mở cửa đi vào tầng 2 khán đài";
      callbacks.onInteractableChange?.({ ...doorInteractable });
    } else if (currentInteractable.kind === "seat") {
      playerCtrl.enterSit(
        new Vector3(
          currentInteractable.position.x,
          currentInteractable.position.y,
          currentInteractable.position.z
        ),
        currentInteractable.seatYaw ?? Math.PI
      );
    } else if (currentInteractable.kind === "fitness_pullup") {
      playerCtrl.enterPullup(
        new Vector3(
          currentInteractable.position.x,
          currentInteractable.position.y,
          currentInteractable.position.z
        ),
        currentInteractable.seatYaw ?? 0
      );
    } else if (currentInteractable.kind === "fitness_bike") {
      playerCtrl.enterCycling(
        new Vector3(
          currentInteractable.position.x,
          currentInteractable.position.y,
          currentInteractable.position.z
        ),
        currentInteractable.seatYaw ?? -Math.PI / 2
      );
    }
  };

  const onKeyDown = (e: KeyboardEvent) => {
    const tag = (e.target as HTMLElement | null)?.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    if (e.code === "KeyE") {
      triggerInteract();
    } else if (e.code === "KeyL") {
      thirdPersonCam.setPointerLock(!thirdPersonCam.isPointerLocked());
    }
  };
  window.addEventListener("keydown", onKeyDown);

  const renderObs = scene.onBeforeRenderObservable.add(() => {
    const dt = scene.getEngine().getDeltaTime() / 1000;
    playerCtrl.update(dt);
    npcGroup.update(dt);
    thirdPersonCam.update(dt, playerCtrl.position);

    const targetDoorAngle = isBalconyDoorOpen ? -Math.PI * 0.56 : 0;
    if (Math.abs(targetDoorAngle - balconyDoorAngle) > 0.004) {
      balconyDoorAngle += (targetDoorAngle - balconyDoorAngle) * Math.min(1, dt * 8);
      doorPivot.rotation.y = balconyDoorAngle;
    }

    const zone = getZoneAtPosition(playerCtrl.position);
    if (zone.id !== currentZoneId) {
      currentZoneId = zone.id;
      callbacks.onZoneChange?.(zone);
    }

    const scan = scanner.scan(playerCtrl.position);
    if (scan.changed) {
      currentInteractable = scan.item;
      callbacks.onInteractableChange?.(scan.item);
    }

    const act = playerCtrl.getActivityMode();
    if (act !== currentActivity) {
      currentActivity = act;
      callbacks.onActivityChange?.(act);
    }
  });

  const initZone = getZoneAtPosition(initialPos);
  currentZoneId = initZone.id;
  callbacks.onZoneChange?.(initZone);

  return {
    teleportToPoint: (tourPointId: string) => {
      const pt = TOUR_POINTS.find((p) => p.id === tourPointId);
      if (!pt) return;
      const targetPos = new Vector3(pt.position.x, pt.position.y, pt.position.z);
      playerCtrl.teleportTo(targetPos, pt.yaw);
      thirdPersonCam.setYawBehindPlayer(pt.yaw);
    },
    setAppearance: (appearance: CharacterAppearance) => {
      playerAvatar.applyAppearance(appearance);
    },
    triggerEmote: (emote: EmoteId) => {
      playerCtrl.triggerEmote(emote);
    },
    triggerInteract,
    togglePointerLock: () => {
      const next = !thirdPersonCam.isPointerLocked();
      thirdPersonCam.setPointerLock(next);
      return next;
    },
    exitActivity: () => {
      playerCtrl.exitActivity();
    },
    dispose: () => {
      scene.onBeforeRenderObservable.remove(renderObs);
      window.removeEventListener("keydown", onKeyDown);
      playerCtrl.dispose();
      thirdPersonCam.dispose();
      npcGroup.dispose();
      playerAvatar.dispose();
      shadowGen.dispose();
    },
  };
}
