import {
  Color3,
  DynamicTexture,
  Mesh,
  MeshBuilder,
  Scene,
  StandardMaterial,
  TransformNode,
} from "@babylonjs/core";
import type { UniformPresetId } from "../scenes/arenaLayout";
import {
  createUniformPantsTexture,
  createUniformShirtTexture,
} from "../scenes/createCourtTextures";

export type AvatarAnimState =
  | "idle"
  | "walk"
  | "run"
  | "jump"
  | "sit"
  | "wave"
  | "cheer"
  | "clap"
  | "dance"
  | "exercise";

export interface StudentAvatarHandle {
  root: TransformNode;
  setUniform: (preset: UniformPresetId) => void;
  update: (dt: number, state: AvatarAnimState) => void;
  dispose: () => void;
}

export interface StudentAvatarOptions {
  name: string;
  uniform?: UniformPresetId;
  hairColor?: Color3;
  skinColor?: Color3;
  shoeColor?: Color3;
  scale?: number;
  withBackpack?: boolean;
  nametag?: string;
}

/**
 * Stylized, friendly low-poly USSH/VNU-HCM student avatar.
 * Grounded at root.position.y = 0 (feet touch Y = 0), facing +Z in local space.
 */
export function createStudentAvatar(
  scene: Scene,
  opts: StudentAvatarOptions
): StudentAvatarHandle {
  const root = new TransformNode(opts.name, scene);
  const scale = opts.scale ?? 1.0;
  root.scaling.setAll(scale);

  const pelvis = new TransformNode(`${opts.name}_pelvis`, scene);
  pelvis.parent = root;
  pelvis.position.y = 0.86;

  // Materials
  const skinMat = new StandardMaterial(`${opts.name}_skin`, scene);
  skinMat.diffuseColor = opts.skinColor ?? new Color3(0.95, 0.80, 0.67);
  skinMat.specularColor = new Color3(0.12, 0.1, 0.08);

  const hairMat = new StandardMaterial(`${opts.name}_hair`, scene);
  hairMat.diffuseColor = opts.hairColor ?? new Color3(0.14, 0.11, 0.10);
  hairMat.specularColor = new Color3(0.25, 0.25, 0.25);

  const shirtMat = new StandardMaterial(`${opts.name}_shirt`, scene);
  shirtMat.specularColor = new Color3(0.1, 0.1, 0.12);
  let activeShirtTex: DynamicTexture | null = null;

  const pantsTex = createUniformPantsTexture(scene);
  const pantsMat = new StandardMaterial(`${opts.name}_pants`, scene);
  pantsMat.diffuseTexture = pantsTex;
  pantsMat.specularColor = new Color3(0.08, 0.08, 0.1);

  const shoeMat = new StandardMaterial(`${opts.name}_shoe`, scene);
  shoeMat.diffuseColor = opts.shoeColor ?? new Color3(0.95, 0.96, 0.98);
  shoeMat.specularColor = new Color3(0.2, 0.2, 0.2);

  const accentMat = new StandardMaterial(`${opts.name}_accent`, scene);
  accentMat.diffuseColor = new Color3(0.04, 0.52, 0.85);

  const setUniform = (preset: UniformPresetId) => {
    if (activeShirtTex) {
      activeShirtTex.dispose();
    }
    activeShirtTex = createUniformShirtTexture(scene, preset);
    shirtMat.diffuseTexture = activeShirtTex;
    shirtMat.diffuseColor = Color3.White();
    accentMat.diffuseColor =
      preset === "polo_v1"
        ? new Color3(0.02, 0.45, 0.82)
        : preset === "polo_v2"
          ? new Color3(0.92, 0.95, 0.98)
          : new Color3(0.10, 0.16, 0.28);
  };
  setUniform(opts.uniform ?? "polo_v1");

  // Torso (slightly rounded stylized capsule/box)
  const torsoPivot = new TransformNode(`${opts.name}_torsoPivot`, scene);
  torsoPivot.parent = pelvis;

  const torso = MeshBuilder.CreateBox(
    `${opts.name}_torso`,
    { width: 0.40, height: 0.52, depth: 0.23 },
    scene
  );
  torso.parent = torsoPivot;
  torso.position.y = 0.28;
  torso.material = shirtMat;

  // Collar ring
  const collar = MeshBuilder.CreateCylinder(
    `${opts.name}_collar`,
    { diameter: 0.21, height: 0.055, tessellation: 14 },
    scene
  );
  collar.parent = torsoPivot;
  collar.position.y = 0.55;
  collar.material = accentMat;

  // Optional friendly campus backpack
  if (opts.withBackpack) {
    const bagMat = new StandardMaterial(`${opts.name}_bag`, scene);
    bagMat.diffuseColor = new Color3(0.16, 0.42, 0.72);
    const bag = MeshBuilder.CreateBox(
      `${opts.name}_backpack`,
      { width: 0.30, height: 0.34, depth: 0.13 },
      scene
    );
    bag.parent = torsoPivot;
    bag.position.set(0, 0.29, -0.17);
    bag.material = bagMat;
  }

  // Head + face + friendly hair
  const headPivot = new TransformNode(`${opts.name}_headPivot`, scene);
  headPivot.parent = torsoPivot;
  headPivot.position.y = 0.57;

  const neck = MeshBuilder.CreateCylinder(
    `${opts.name}_neck`,
    { diameter: 0.11, height: 0.08, tessellation: 10 },
    scene
  );
  neck.parent = headPivot;
  neck.position.y = 0.03;
  neck.material = skinMat;

  const head = MeshBuilder.CreateSphere(
    `${opts.name}_head`,
    { diameter: 0.31, segments: 14 },
    scene
  );
  head.parent = headPivot;
  head.position.y = 0.19;
  head.scaling.set(0.95, 1.02, 0.94);
  head.material = skinMat;

  const hairCap = MeshBuilder.CreateSphere(
    `${opts.name}_hairCap`,
    { diameter: 0.33, segments: 12 },
    scene
  );
  hairCap.parent = headPivot;
  hairCap.position.set(0, 0.23, -0.025);
  hairCap.scaling.set(0.99, 0.88, 0.98);
  hairCap.material = hairMat;

  const bangs = MeshBuilder.CreateBox(
    `${opts.name}_bangs`,
    { width: 0.24, height: 0.075, depth: 0.07 },
    scene
  );
  bangs.parent = headPivot;
  bangs.position.set(0, 0.285, 0.11);
  bangs.rotation.x = 0.2;
  bangs.material = hairMat;

  // Friendly eyes (facing +Z)
  const eyeMat = new StandardMaterial(`${opts.name}_eye`, scene);
  eyeMat.diffuseColor = new Color3(0.08, 0.09, 0.12);
  eyeMat.specularColor = new Color3(0.8, 0.8, 0.8);
  for (const sx of [-0.055, 0.055]) {
    const eye = MeshBuilder.CreateSphere(
      `${opts.name}_eye_${sx}`,
      { diameter: 0.034, segments: 8 },
      scene
    );
    eye.parent = headPivot;
    eye.position.set(sx, 0.20, 0.135);
    eye.material = eyeMat;
  }

  // Arms
  const makeArm = (side: -1 | 1) => {
    const pivot = new TransformNode(`${opts.name}_arm_${side}`, scene);
    pivot.parent = torsoPivot;
    pivot.position.set(side * 0.255, 0.49, 0);

    const sleeve = MeshBuilder.CreateBox(
      `${opts.name}_sleeve_${side}`,
      { width: 0.12, height: 0.20, depth: 0.13 },
      scene
    );
    sleeve.parent = pivot;
    sleeve.position.y = -0.08;
    sleeve.material = shirtMat;

    const forearm = MeshBuilder.CreateCylinder(
      `${opts.name}_forearm_${side}`,
      { diameterTop: 0.095, diameterBottom: 0.078, height: 0.28, tessellation: 10 },
      scene
    );
    forearm.parent = pivot;
    forearm.position.y = -0.28;
    forearm.material = skinMat;

    const hand = MeshBuilder.CreateSphere(
      `${opts.name}_hand_${side}`,
      { diameter: 0.09, segments: 8 },
      scene
    );
    hand.parent = pivot;
    hand.position.y = -0.43;
    hand.material = skinMat;

    return pivot;
  };
  const leftArm = makeArm(-1);
  const rightArm = makeArm(1);

  // Legs
  const makeLeg = (side: -1 | 1) => {
    const pivot = new TransformNode(`${opts.name}_leg_${side}`, scene);
    pivot.parent = pelvis;
    pivot.position.set(side * 0.11, 0.02, 0);

    const thigh = MeshBuilder.CreateCylinder(
      `${opts.name}_legMesh_${side}`,
      { diameterTop: 0.145, diameterBottom: 0.115, height: 0.78, tessellation: 10 },
      scene
    );
    thigh.parent = pivot;
    thigh.position.y = -0.40;
    thigh.material = pantsMat;

    const shoe = MeshBuilder.CreateBox(
      `${opts.name}_shoe_${side}`,
      { width: 0.13, height: 0.095, depth: 0.24 },
      scene
    );
    shoe.parent = pivot;
    shoe.position.set(0, -0.81, 0.045);
    shoe.material = shoeMat;

    return pivot;
  };
  const leftLeg = makeLeg(-1);
  const rightLeg = makeLeg(1);

  // Optional floating nametag above NPCs
  if (opts.nametag) {
    const tagTex = new DynamicTexture(
      `${opts.name}_tagTex`,
      { width: 384, height: 72 },
      scene,
      true
    );
    const ctx = tagTex.getContext() as CanvasRenderingContext2D;
    ctx.clearRect(0, 0, 384, 72);
    ctx.fillStyle = "rgba(15, 23, 42, 0.76)";
    ctx.beginPath();
    ctx.roundRect(12, 8, 360, 56, 28);
    ctx.fill();
    ctx.fillStyle = "#f8fafc";
    ctx.font = "bold 24px Arial, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(opts.nametag, 192, 37);
    tagTex.update();

    const tagPlane = MeshBuilder.CreatePlane(
      `${opts.name}_nametag`,
      { width: 1.55, height: 0.29 },
      scene
    );
    tagPlane.parent = root;
    tagPlane.position.y = 2.08;
    tagPlane.billboardMode = Mesh.BILLBOARDMODE_ALL;
    const tagMat = new StandardMaterial(`${opts.name}_tagMat`, scene);
    tagMat.diffuseTexture = tagTex;
    tagMat.diffuseTexture.hasAlpha = true;
    tagMat.emissiveColor = Color3.White();
    tagMat.disableLighting = true;
    tagPlane.material = tagMat;
    tagPlane.isPickable = false;
  }

  let time = Math.random() * 10;

  const update = (dt: number, state: AvatarAnimState) => {
    time += dt;

    // Reset gentle defaults
    torsoPivot.rotation.set(0, 0, 0);
    headPivot.rotation.set(0, 0, 0);
    leftArm.rotation.set(0, 0, 0.08);
    rightArm.rotation.set(0, 0, -0.08);
    leftLeg.rotation.set(0, 0, 0);
    rightLeg.rotation.set(0, 0, 0);
    pelvis.position.set(0, 0.86, 0);

    if (state === "idle") {
      const breathe = Math.sin(time * 2.1);
      pelvis.position.y = 0.86 + breathe * 0.012;
      leftArm.rotation.x = breathe * 0.04;
      rightArm.rotation.x = -breathe * 0.04;
      headPivot.rotation.y = Math.sin(time * 0.7) * 0.08;
    } else if (state === "walk" || state === "run") {
      const freq = state === "run" ? 13.5 : 8.5;
      const amp = state === "run" ? 0.72 : 0.44;
      const s = Math.sin(time * freq);
      pelvis.position.y = 0.86 + Math.abs(Math.cos(time * freq)) * (state === "run" ? 0.07 : 0.035);
      torsoPivot.rotation.x = state === "run" ? 0.16 : 0.06;
      torsoPivot.rotation.y = s * 0.08;
      leftLeg.rotation.x = s * amp;
      rightLeg.rotation.x = -s * amp;
      leftArm.rotation.x = -s * amp * 0.85;
      rightArm.rotation.x = s * amp * 0.85;
    } else if (state === "jump") {
      pelvis.position.y = 0.90;
      leftArm.rotation.x = -0.8;
      rightArm.rotation.x = -0.8;
      leftArm.rotation.z = 0.45;
      rightArm.rotation.z = -0.45;
      leftLeg.rotation.x = -0.35;
      rightLeg.rotation.x = 0.25;
    } else if (state === "sit") {
      pelvis.position.y = 0.48;
      leftLeg.rotation.x = -1.42;
      rightLeg.rotation.x = -1.42;
      leftArm.rotation.x = -0.45;
      rightArm.rotation.x = -0.45;
      headPivot.rotation.y = Math.sin(time * 0.8) * 0.14;
    } else if (state === "wave") {
      rightArm.rotation.z = -2.45;
      rightArm.rotation.x = Math.sin(time * 9.0) * 0.25;
      rightArm.rotation.y = Math.sin(time * 9.0) * 0.22;
      leftArm.rotation.z = 0.18;
      headPivot.rotation.z = -0.06;
    } else if (state === "cheer") {
      const bounce = Math.abs(Math.sin(time * 7.5));
      pelvis.position.y = 0.86 + bounce * 0.12;
      leftArm.rotation.z = 2.6 + Math.sin(time * 10) * 0.18;
      rightArm.rotation.z = -2.6 - Math.sin(time * 10) * 0.18;
      torsoPivot.rotation.x = -0.08;
    } else if (state === "clap") {
      const c = Math.abs(Math.sin(time * 11.0));
      leftArm.rotation.x = -1.15;
      rightArm.rotation.x = -1.15;
      leftArm.rotation.z = -0.22 + c * 0.22;
      rightArm.rotation.z = 0.22 - c * 0.22;
      torsoPivot.rotation.x = 0.05;
    } else if (state === "dance") {
      const beat = Math.sin(time * 6.5);
      const beat2 = Math.cos(time * 6.5);
      pelvis.position.set(beat * 0.11, 0.86 + Math.abs(beat2) * 0.08, 0);
      torsoPivot.rotation.z = -beat * 0.14;
      leftArm.rotation.z = 1.65 + beat * 0.85;
      rightArm.rotation.z = -1.65 + beat * 0.85;
      leftLeg.rotation.x = beat * 0.28;
      rightLeg.rotation.x = -beat * 0.28;
      headPivot.rotation.y = beat * 0.22;
    } else if (state === "exercise") {
      const rep = Math.sin(time * 3.8);
      pelvis.position.y = 0.80 + rep * 0.09;
      torsoPivot.rotation.x = 0.18 - rep * 0.14;
      leftArm.rotation.x = -1.8 + rep * 0.35;
      rightArm.rotation.x = -1.8 + rep * 0.35;
      leftLeg.rotation.x = rep * 0.2;
      rightLeg.rotation.x = -rep * 0.2;
    }
  };

  root.getChildMeshes().forEach((m) => {
    m.isPickable = false;
    m.receiveShadows = true;
  });

  return {
    root,
    setUniform,
    update,
    dispose: () => {
      activeShirtTex?.dispose();
      pantsTex.dispose();
      root.dispose(false, true);
    },
  };
}
