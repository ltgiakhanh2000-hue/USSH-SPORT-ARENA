import "@babylonjs/loaders/glTF";
import {
  AssetContainer,
  Color3,
  DynamicTexture,
  LoadAssetContainerAsync,
  Mesh,
  MeshBuilder,
  Node,
  PBRMaterial,
  Scene,
  ShadowGenerator,
  StandardMaterial,
  TransformNode,
} from "@babylonjs/core";
import {
  BODY_OPTIONS,
  HAIR_OPTIONS,
  type BodyUniformId,
  type CharacterAppearance,
  type HairStyleId,
} from "./characterCustomization";

export type AvatarAnimState =
  | "idle"
  | "walk"
  | "run"
  | "jump"
  | "sit"
  | "wave"
  | "clap"
  | "dance_callback"
  | "dance_apple"
  | "dance_shuffle"
  | "pullup"
  | "cycling";

export interface PackAvatarHandle {
  root: TransformNode;
  applyAppearance: (next: CharacterAppearance) => void;
  update: (dt: number, state: AvatarAnimState) => void;
  dispose: () => void;
}

export interface PackAvatarOptions {
  name: string;
  appearance: CharacterAppearance;
  scale?: number;
  nametag?: string;
  shadowGen?: ShadowGenerator;
}

// Cache one AssetContainer per Babylon Scene so all 7 avatars share a single GLB download
const containerCache = new WeakMap<Scene, Promise<AssetContainer>>();

function getCharacterContainer(scene: Scene): Promise<AssetContainer> {
  let cached = containerCache.get(scene);
  if (!cached) {
    cached = LoadAssetContainerAsync("/assets/models/character_pack.glb", scene);
    containerCache.set(scene, cached);
  }
  return cached;
}

interface BodyRig {
  root: TransformNode;
  leftArm: TransformNode | null;
  rightArm: TransformNode | null;
  leftLegPivot: TransformNode;
  rightLegPivot: TransformNode;
}

function getAllDescendants(node: Node): Node[] {
  const result: Node[] = [];
  const stack: Node[] = [...node.getChildren()];
  while (stack.length > 0) {
    const cur = stack.pop()!;
    result.push(cur);
    stack.push(...cur.getChildren());
  }
  return result;
}

function matchesOriginalName(nodeName: string, target: string): boolean {
  return nodeName === target || nodeName.endsWith(`_${target}`);
}

/**
 * Checks whether a material is the character pack's default skin color
 * ([0.96, 0.79, 0.64] sRGB; avoids rosy cheeks [1.0, 0.62, 0.62]).
 */
function isSkinColor(c: Color3): boolean {
  return c.r > 0.62 && c.g > 0.34 && c.b > 0.16 && c.r > c.g + 0.08 && c.g > c.b + 0.08;
}

/**
 * Checks whether a material inside a Toc_* group is the dark hair color
 * ([0.17, 0.14, 0.13] sRGB; avoids cyan hairbands [0.09, 0.60, 0.79]).
 */
function isHairColor(c: Color3): boolean {
  return c.r < 0.25 && c.g < 0.22 && c.b < 0.22;
}

/**
 * Modular animated 3D student avatar powered by /assets/models/character_pack.glb.
 * Supports live switching of 3 uniforms (Than_A/B/C), 14 hairstyles (Toc_m1..m7, f1..f7),
 * custom skin tones, and custom hair colors with per-instance material isolation.
 */
export function createPackAvatar(
  scene: Scene,
  opts: PackAvatarOptions
): PackAvatarHandle {
  const root = new TransformNode(opts.name, scene);
  const rigRoot = new TransformNode(`${opts.name}_rig`, scene);
  rigRoot.parent = root;

  // GLB models are ~3.2 units tall -> scale to ~1.70m human height in Babylon world
  const baseScale = (opts.scale ?? 1.0) * 0.54;
  rigRoot.scaling.setAll(baseScale);

  // Pelvis anchor sits slightly above mid-hip for natural bounce/leaning
  const bodyAnchor = new TransformNode(`${opts.name}_bodyAnchor`, scene);
  bodyAnchor.parent = rigRoot;

  let currentAppearance: CharacterAppearance = { ...opts.appearance };
  let disposed = false;
  let loaded = false;

  const bodyRigs = new Map<BodyUniformId, BodyRig>();
  const hairGroups = new Map<HairStyleId, TransformNode>();
  const skinMaterials: Array<PBRMaterial | StandardMaterial> = [];
  const hairMaterials: Array<PBRMaterial | StandardMaterial> = [];
  let cleanupRoots: Node[] = [];

  // Optional floating nametag above NPCs
  let nametagTex: DynamicTexture | null = null;
  if (opts.nametag) {
    nametagTex = new DynamicTexture(`${opts.name}_tagTex`, { width: 384, height: 72 }, scene, true);
    const ctx = nametagTex.getContext() as CanvasRenderingContext2D;
    ctx.clearRect(0, 0, 384, 72);
    ctx.fillStyle = "rgba(15, 23, 42, 0.78)";
    ctx.beginPath();
    ctx.roundRect(12, 8, 360, 56, 28);
    ctx.fill();
    ctx.fillStyle = "#f8fafc";
    ctx.font = "bold 24px Arial, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(opts.nametag, 192, 37);
    nametagTex.update();

    const tagPlane = MeshBuilder.CreatePlane(`${opts.name}_nametag`, { width: 1.48, height: 0.28 }, scene);
    tagPlane.parent = root;
    tagPlane.position.y = 2.02 * (opts.scale ?? 1.0);
    tagPlane.billboardMode = Mesh.BILLBOARDMODE_ALL;
    const tagMat = new StandardMaterial(`${opts.name}_tagMat`, scene);
    tagMat.diffuseTexture = nametagTex;
    tagMat.diffuseTexture.hasAlpha = true;
    tagMat.emissiveColor = Color3.White();
    tagMat.disableLighting = true;
    tagPlane.material = tagMat;
    tagPlane.isPickable = false;
  }

  const applyAppearance = (next: CharacterAppearance) => {
    currentAppearance = { ...next };
    if (!loaded) return;

    for (const b of BODY_OPTIONS) {
      const rig = bodyRigs.get(b.id);
      if (rig) rig.root.setEnabled(b.id === next.bodyId);
    }
    for (const h of HAIR_OPTIONS) {
      const hg = hairGroups.get(h.id);
      if (hg) hg.setEnabled(h.id === next.hairId);
    }

    const skinCol = Color3.FromHexString(next.skinHex);
    const skinLinear = skinCol.toLinearSpace();
    for (const m of skinMaterials) {
      if (m instanceof PBRMaterial) {
        m.albedoColor = skinLinear.clone();
      } else {
        m.diffuseColor = skinCol.clone();
      }
    }

    const hairCol = Color3.FromHexString(next.hairHex);
    const hairLinear = hairCol.toLinearSpace();
    for (const m of hairMaterials) {
      if (m instanceof PBRMaterial) {
        m.albedoColor = hairLinear.clone();
      } else {
        m.diffuseColor = hairCol.clone();
      }
    }
  };

  void getCharacterContainer(scene)
    .then((container) => {
      if (disposed) return;

      const inst = container.instantiateModelsToScene((n) => `${opts.name}_${n}`, true);
      cleanupRoots = inst.rootNodes;

      // Search all nodes in instantiated hierarchy
      const allNodes: Node[] = [];
      for (const rn of inst.rootNodes) {
        allNodes.push(rn, ...getAllDescendants(rn));
      }

      // 1. Setup 3 modular body uniforms (Than_A, Than_B, Than_C)
      for (const bOpt of BODY_OPTIONS) {
        const found = allNodes.find(
          (n) => n instanceof TransformNode && matchesOriginalName(n.name, bOpt.id)
        ) as TransformNode | undefined;
        if (!found) continue;

        found.parent = bodyAnchor;
        found.position.set(0, 0, 0);
        found.rotationQuaternion = null;
        found.rotation.set(0, 0, 0);

        const leftLegPivot = new TransformNode(`${opts.name}_${bOpt.id}_legL`, scene);
        leftLegPivot.parent = found;
        leftLegPivot.position.set(-0.22, 1.04, 0);

        const rightLegPivot = new TransformNode(`${opts.name}_${bOpt.id}_legR`, scene);
        rightLegPivot.parent = found;
        rightLegPivot.position.set(0.22, 1.04, 0);

        let leftArm: TransformNode | null = null;
        let rightArm: TransformNode | null = null;

        const children = [...found.getChildren()];
        for (const ch of children) {
          if (ch === leftLegPivot || ch === rightLegPivot) continue;
          if (!(ch instanceof TransformNode)) continue;
          const p = ch.position;
          // Arm pivot sub-groups sit at (~ ±0.37, ~1.93, 0) and have child meshes
          if (ch.getChildren().length > 0 && Math.abs(p.y - 1.93) < 0.25 && Math.abs(p.x) > 0.25) {
            // Widen shoulders slightly outward so arms never clip into shirt torso!
            if (p.x < 0) {
              ch.position.x = -0.43;
              leftArm = ch;
            } else {
              ch.position.x = 0.43;
              rightArm = ch;
            }
            ch.rotationQuaternion = null;
            continue;
          }
          // Leg & shoe meshes sit below hip height (y < 1.02) on left or right side
          if (p.y < 1.02 && Math.abs(p.x) > 0.10) {
            const pivot = p.x < 0 ? leftLegPivot : rightLegPivot;
            const localPos = p.clone().subtract(pivot.position);
            ch.parent = pivot;
            ch.position.copyFrom(localPos);
          }
        }

        // Clone skin materials inside this body so each avatar has its own tintable skin
        for (const d of getAllDescendants(found)) {
          if (d instanceof Mesh) {
            d.isPickable = false;
            d.receiveShadows = true;
            opts.shadowGen?.addShadowCaster(d);
            if (d.material instanceof PBRMaterial) {
              if (!d.material.albedoTexture && isSkinColor(d.material.albedoColor)) {
                const cloned = d.material.clone(`${opts.name}_${d.name}_skinMat`);
                d.material = cloned;
                skinMaterials.push(cloned);
              }
            } else if (d.material instanceof StandardMaterial) {
              if (!d.material.diffuseTexture && isSkinColor(d.material.diffuseColor)) {
                const cloned = d.material.clone(`${opts.name}_${d.name}_skinMat`);
                d.material = cloned;
                skinMaterials.push(cloned);
              }
            }
          }
        }

        bodyRigs.set(bOpt.id, {
          root: found,
          leftArm,
          rightArm,
          leftLegPivot,
          rightLegPivot,
        });
      }

      // 2. Setup all 14 modular hairstyles (Toc_m1..m7, Toc_f1..f7)
      for (const hOpt of HAIR_OPTIONS) {
        const found = allNodes.find(
          (n) => n instanceof TransformNode && matchesOriginalName(n.name, hOpt.id)
        ) as TransformNode | undefined;
        if (!found) continue;

        found.parent = bodyAnchor;
        found.position.set(0, 0, 0);
        found.rotationQuaternion = null;
        found.rotation.set(0, 0, 0);

        for (const d of getAllDescendants(found)) {
          if (d instanceof Mesh) {
            d.isPickable = false;
            d.receiveShadows = true;
            opts.shadowGen?.addShadowCaster(d);
            if (d.material instanceof PBRMaterial) {
              if (!d.material.albedoTexture && isHairColor(d.material.albedoColor)) {
                const cloned = d.material.clone(`${opts.name}_${d.name}_hairMat`);
                d.material = cloned;
                hairMaterials.push(cloned);
              }
            } else if (d.material instanceof StandardMaterial) {
              if (!d.material.diffuseTexture && isHairColor(d.material.diffuseColor)) {
                const cloned = d.material.clone(`${opts.name}_${d.name}_hairMat`);
                d.material = cloned;
                hairMaterials.push(cloned);
              }
            }
          }
        }

        hairGroups.set(hOpt.id, found);
      }

      // Remove empty outer container root if unused
      for (const rn of inst.rootNodes) {
        if (rn.getChildren().length === 0) {
          rn.setEnabled(false);
        }
      }

      loaded = true;
      applyAppearance(currentAppearance);
    })
    .catch((err) => {
      console.warn("[avatar] Failed to load character_pack.glb:", err);
    });

  let time = Math.random() * 10;

  const update = (dt: number, state: AvatarAnimState) => {
    if (!loaded) return;
    time += dt;

    const rig = bodyRigs.get(currentAppearance.bodyId);
    if (!rig) return;

    // Reset relaxed outward defaults (Babylon LH: leftArm outward = -Z, rightArm outward = +Z)
    bodyAnchor.position.set(0, 0, 0);
    bodyAnchor.rotation.set(0, 0, 0);
    rig.leftLegPivot.rotation.set(0, 0, 0);
    rig.rightLegPivot.rotation.set(0, 0, 0);
    if (rig.leftArm) rig.leftArm.rotation.set(0, 0, -0.18);
    if (rig.rightArm) rig.rightArm.rotation.set(0, 0, 0.18);

    if (state === "idle") {
      const b = Math.sin(time * 2.2);
      bodyAnchor.position.y = b * 0.025;
      if (rig.leftArm) {
        rig.leftArm.rotation.x = b * 0.04;
        rig.leftArm.rotation.z = -0.18 - Math.abs(b) * 0.03;
      }
      if (rig.rightArm) {
        rig.rightArm.rotation.x = -b * 0.04;
        rig.rightArm.rotation.z = 0.18 + Math.abs(b) * 0.03;
      }
    } else if (state === "walk" || state === "run") {
      const freq = state === "run" ? 13.5 : 8.5;
      const amp = state === "run" ? 0.68 : 0.42;
      const s = Math.sin(time * freq);
      bodyAnchor.position.y = Math.abs(Math.cos(time * freq)) * (state === "run" ? 0.14 : 0.065);
      bodyAnchor.rotation.x = state === "run" ? 0.14 : 0.05;
      rig.leftLegPivot.rotation.x = s * amp;
      rig.rightLegPivot.rotation.x = -s * amp;
      if (rig.leftArm) {
        rig.leftArm.rotation.x = -s * amp * 0.85;
        rig.leftArm.rotation.z = -0.18;
      }
      if (rig.rightArm) {
        rig.rightArm.rotation.x = s * amp * 0.85;
        rig.rightArm.rotation.z = 0.18;
      }
    } else if (state === "jump") {
      bodyAnchor.position.y = 0.08;
      if (rig.leftArm) {
        rig.leftArm.rotation.x = -0.55;
        rig.leftArm.rotation.z = -0.65;
      }
      if (rig.rightArm) {
        rig.rightArm.rotation.x = -0.55;
        rig.rightArm.rotation.z = 0.65;
      }
      rig.leftLegPivot.rotation.x = -0.35;
      rig.rightLegPivot.rotation.x = 0.25;
    } else if (state === "sit") {
      bodyAnchor.position.y = -0.98;
      rig.leftLegPivot.rotation.x = -1.16;
      rig.rightLegPivot.rotation.x = -1.16;
      if (rig.leftArm) {
        rig.leftArm.rotation.x = -0.45;
        rig.leftArm.rotation.z = -0.16;
      }
      if (rig.rightArm) {
        rig.rightArm.rotation.x = -0.45;
        rig.rightArm.rotation.z = 0.16;
      }
    } else if (state === "wave") {
      // High, friendly wave clearly OUTSIDE the head!
      bodyAnchor.rotation.z = -0.05;
      if (rig.rightArm) {
        rig.rightArm.rotation.z = 2.35 + Math.sin(time * 9.5) * 0.26;
        rig.rightArm.rotation.x = -0.30;
      }
      if (rig.leftArm) rig.leftArm.rotation.z = -0.22;
    } else if (state === "clap") {
      // Clear forward chest-level clap
      const c = Math.abs(Math.sin(time * 10.0));
      bodyAnchor.position.y = c * 0.05;
      if (rig.leftArm) {
        rig.leftArm.rotation.x = -1.25;
        rig.leftArm.rotation.z = 0.26 + c * 0.16;
      }
      if (rig.rightArm) {
        rig.rightArm.rotation.x = -1.25;
        rig.rightArm.rotation.z = -0.26 - c * 0.16;
      }
    } else if (state === "dance_callback") {
      // TikTok 2026 "Call Back" inspired smooth hypnotic lateral groove
      const g = Math.sin(time * 3.8);
      const g2 = Math.cos(time * 3.8);
      bodyAnchor.position.set(g * 0.20, Math.abs(g2) * 0.09, 0);
      bodyAnchor.rotation.y = g * 0.24;
      bodyAnchor.rotation.z = -g * 0.08;
      if (rig.leftArm) {
        rig.leftArm.rotation.z = -0.65 - 0.55 * g;
        rig.leftArm.rotation.x = -0.75 + 0.45 * g2;
      }
      if (rig.rightArm) {
        rig.rightArm.rotation.z = 0.65 - 0.55 * g;
        rig.rightArm.rotation.x = -0.75 - 0.45 * g2;
      }
      rig.leftLegPivot.rotation.x = g * 0.28;
      rig.rightLegPivot.rotation.x = -g * 0.28;
    } else if (state === "dance_apple") {
      // TikTok "Apple Pop" inspired snappy 4-beat alternating outward arm pops
      const beat = Math.sin(time * 7.2);
      const sideSwap = Math.sin(time * 3.6);
      const liftL = Math.max(0, sideSwap);
      const liftR = Math.max(0, -sideSwap);
      bodyAnchor.position.y = Math.abs(beat) * 0.16;
      bodyAnchor.rotation.z = sideSwap * 0.14;
      if (rig.leftArm) {
        rig.leftArm.rotation.z = -0.52 - liftL * 1.65;
        rig.leftArm.rotation.x = -0.35 * liftL + 0.20 * beat;
      }
      if (rig.rightArm) {
        rig.rightArm.rotation.z = 0.52 + liftR * 1.65;
        rig.rightArm.rotation.x = -0.35 * liftR - 0.20 * beat;
      }
      rig.leftLegPivot.rotation.x = sideSwap * 0.30;
      rig.rightLegPivot.rotation.x = -sideSwap * 0.30;
    } else if (state === "dance_shuffle") {
      // TikTok 2026 Remix Shuffle: fast footwork kicks + hops + outward arm pumps
      const fast = Math.sin(time * 10.5);
      const half = Math.sin(time * 5.25);
      bodyAnchor.position.y = Math.abs(fast) * 0.24;
      bodyAnchor.rotation.y = Math.sin(time * 2.6) * 0.65;
      rig.leftLegPivot.rotation.x = fast * 0.62;
      rig.rightLegPivot.rotation.x = -fast * 0.62;
      if (rig.leftArm) {
        rig.leftArm.rotation.z = -0.95 - 0.45 * half;
        rig.leftArm.rotation.x = -0.55 * fast;
      }
      if (rig.rightArm) {
        rig.rightArm.rotation.z = 0.95 + 0.45 * half;
        rig.rightArm.rotation.x = 0.55 * fast;
      }
    } else if (state === "pullup") {
      // Overhead bar grip + smooth chin-up lift reps
      const rep = 0.5 - 0.5 * Math.cos(time * 2.8);
      bodyAnchor.position.y = 0.78 + rep * 0.55;
      if (rig.leftArm) {
        rig.leftArm.rotation.z = -2.92;
        rig.leftArm.rotation.x = -0.18;
      }
      if (rig.rightArm) {
        rig.rightArm.rotation.z = 2.92;
        rig.rightArm.rotation.x = -0.18;
      }
      rig.leftLegPivot.rotation.x = 0.42 + rep * 0.18;
      rig.rightLegPivot.rotation.x = 0.42 + rep * 0.18;
    } else if (state === "cycling") {
      // Seated on bike saddle leaning slightly forward with fast alternating pedaling
      const ped = Math.sin(time * 8.0);
      bodyAnchor.position.y = -0.96;
      bodyAnchor.rotation.x = 0.24;
      if (rig.leftArm) {
        rig.leftArm.rotation.x = -1.18;
        rig.leftArm.rotation.z = -0.16;
      }
      if (rig.rightArm) {
        rig.rightArm.rotation.x = -1.18;
        rig.rightArm.rotation.z = 0.16;
      }
      rig.leftLegPivot.rotation.x = -0.82 + ped * 0.44;
      rig.rightLegPivot.rotation.x = -0.82 - ped * 0.44;
    }
  };

  return {
    root,
    applyAppearance,
    update,
    dispose: () => {
      disposed = true;
      nametagTex?.dispose();
      for (const m of skinMaterials) m.dispose();
      for (const m of hairMaterials) m.dispose();
      for (const rn of cleanupRoots) rn.dispose();
      root.dispose(false, true);
    },
  };
}
