import "@babylonjs/loaders/glTF";
import {
  AnimationGroup,
  AssetContainer,
  Color3,
  Constants,
  DynamicTexture,
  LoadAssetContainerAsync,
  Mesh,
  MeshBuilder,
  Node,
  PBRMaterial,
  RawCubeTexture,
  Scene,
  ShadowGenerator,
  StandardMaterial,
  Texture,
  TransformNode,
} from "@babylonjs/core";
import {
  BODY_OPTIONS,
  DEFAULT_HAIR_BY_GENDER,
  GENDER_OPTIONS,
  HAIR_OPTIONS,
  type BodyUniformId,
  type CharacterAppearance,
  type CharacterGender,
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

export interface RiggedAvatarHandle {
  root: TransformNode;
  applyAppearance: (next: CharacterAppearance) => void;
  update: (dt: number, state: AvatarAnimState) => void;
  dispose: () => void;
}

export interface RiggedAvatarOptions {
  name: string;
  appearance: CharacterAppearance;
  scale?: number;
  nametag?: string;
  shadowGen?: ShadowGenerator;
}

// Scene-level caches so all players/NPCs share loaded GLB containers & textures
const bodyContainerCache = new WeakMap<
  Scene,
  Map<CharacterGender, Promise<AssetContainer>>
>();
const hairContainerCache = new WeakMap<
  Scene,
  Map<HairStyleId, Promise<AssetContainer>>
>();
const textureCache = new WeakMap<Scene, Map<string, Texture>>();
const envReadyScenes = new WeakSet<Scene>();

function getBodyContainer(
  scene: Scene,
  gender: CharacterGender
): Promise<AssetContainer> {
  let map = bodyContainerCache.get(scene);
  if (!map) {
    map = new Map();
    bodyContainerCache.set(scene, map);
  }
  let cached = map.get(gender);
  if (!cached) {
    const opt =
      GENDER_OPTIONS.find((g) => g.id === gender) ?? GENDER_OPTIONS[0];
    cached = LoadAssetContainerAsync(opt.glbPath, scene);
    map.set(gender, cached);
  }
  return cached;
}

function getHairContainer(
  scene: Scene,
  hairId: HairStyleId
): Promise<AssetContainer> {
  let map = hairContainerCache.get(scene);
  if (!map) {
    map = new Map();
    hairContainerCache.set(scene, map);
  }
  let cached = map.get(hairId);
  if (!cached) {
    const opt = HAIR_OPTIONS.find((h) => h.id === hairId) ?? HAIR_OPTIONS[0];
    cached = LoadAssetContainerAsync(opt.glbPath, scene);
    map.set(hairId, cached);
  }
  return cached;
}

function getGltfTexture(scene: Scene, url: string): Texture {
  let map = textureCache.get(scene);
  if (!map) {
    map = new Map();
    textureCache.set(scene, map);
  }
  let tex = map.get(url);
  if (!tex) {
    // glTF exported UVs use invertY = false in Babylon.js
    tex = new Texture(url, scene, false, false);
    tex.wrapU = Texture.CLAMP_ADDRESSMODE;
    tex.wrapV = Texture.CLAMP_ADDRESSMODE;
    map.set(url, tex);
  }
  return tex;
}

/**
 * Installs a lightweight offline daylight PBR cube environment on the scene
 * (sky blue top #CFE8FF, warm cream horizon #F5EFE6, cool blue-slate bounce #7A8FB8)
 * so PBRMaterials (skin, hair, eye, uniform) render brightly without external HDRs.
 */
export function ensureDaylightPbrEnvironment(scene: Scene): void {
  if (envReadyScenes.has(scene) || scene.environmentTexture) {
    envReadyScenes.add(scene);
    return;
  }
  envReadyScenes.add(scene);

  const size = 8;
  const makeFace = (
    topRgb: [number, number, number],
    midRgb: [number, number, number],
    botRgb: [number, number, number]
  ): Uint8Array => {
    const data = new Uint8Array(size * size * 4);
    for (let y = 0; y < size; y++) {
      const t = y / Math.max(1, size - 1);
      const a = t < 0.5 ? topRgb : midRgb;
      const b = t < 0.5 ? midRgb : botRgb;
      const u = t < 0.5 ? t * 2 : (t - 0.5) * 2;
      const r = Math.round(a[0] * (1 - u) + b[0] * u);
      const g = Math.round(a[1] * (1 - u) + b[1] * u);
      const bl = Math.round(a[2] * (1 - u) + b[2] * u);
      for (let x = 0; x < size; x++) {
        const idx = (y * size + x) * 4;
        data[idx] = r;
        data[idx + 1] = g;
        data[idx + 2] = bl;
        data[idx + 3] = 255;
      }
    }
    return data;
  };

  const sky: [number, number, number] = [207, 232, 255];
  const horizon: [number, number, number] = [245, 239, 230];
  const ground: [number, number, number] = [138, 158, 192];

  const cube = new RawCubeTexture(
    scene,
    [
      makeFace(sky, horizon, ground), // +X
      makeFace(sky, horizon, ground), // -X
      makeFace(sky, sky, sky), // +Y (top)
      makeFace(ground, ground, ground), // -Y (bottom)
      makeFace(sky, horizon, ground), // +Z
      makeFace(sky, horizon, ground), // -Z
    ],
    size,
    Constants.TEXTUREFORMAT_RGBA,
    Constants.TEXTURETYPE_UNSIGNED_BYTE,
    false,
    false,
    Texture.BILINEAR_SAMPLINGMODE,
    null
  );
  cube.name = "usshDaylightPbrEnv";
  scene.environmentTexture = cube;
  scene.environmentIntensity = 0.78;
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

function matchesBaseName(nodeName: string, target: string): boolean {
  return (
    nodeName === target ||
    nodeName.endsWith(`_${target}`) ||
    nodeName.endsWith(`:${target}`)
  );
}

/**
 * Strips GLTF export suffixes like ".001" or instance prefixes when matching mat_* slots.
 */
function hasMatSlot(matName: string, slot: string): boolean {
  const lower = matName.toLowerCase();
  return lower.includes(slot);
}

function hexToClampedTint(hex: string, refHex: string): Color3 {
  const target = Color3.FromHexString(hex);
  const ref = Color3.FromHexString(refHex);
  const r = Math.min(1.35, Math.max(0.35, target.r / Math.max(0.05, ref.r)));
  const g = Math.min(1.35, Math.max(0.35, target.g / Math.max(0.05, ref.g)));
  const b = Math.min(1.35, Math.max(0.35, target.b / Math.max(0.05, ref.b)));
  return new Color3(r, g, b);
}

/**
 * Production rigged student avatar powered by:
 * - /assets/models/char_student_{male,female}_rigged.glb (23-bone arm_student, 12 skeletal clips, 4 shape keys)
 * - /assets/models/hairs/<hairId>.glb mounted directly onto the bone-driven `hair_socket` node
 * - Explicit `mat_*` material slots for live uniform, skin-tone, and hair-color swapping
 */
export function createRiggedAvatar(
  scene: Scene,
  opts: RiggedAvatarOptions
): RiggedAvatarHandle {
  ensureDaylightPbrEnvironment(scene);

  const root = new TransformNode(opts.name, scene);
  const scale = opts.scale ?? 1.0;
  root.scaling.setAll(scale);

  let currentAppearance: CharacterAppearance = { ...opts.appearance };
  let activeGender: CharacterGender | null = null;
  let disposed = false;
  let bodyLoadToken = 0;
  let hairLoadToken = 0;

  // Currently mounted body resources
  let bodyRootNodes: Node[] = [];
  let bodyMeshes: Mesh[] = [];
  let hairSocket: TransformNode | null = null;
  let animGroups = new Map<string, AnimationGroup>();
  let currentAnimName: AvatarAnimState | null = null;
  let fadingOutAnim: AnimationGroup | null = null;
  let fadingOutWeight = 0;
  let fadingInWeight = 1;
  let activeAnimGroup: AnimationGroup | null = null;
  let blinkTarget: { influence: number } | null = null;

  // Cloned per-instance materials for isolation
  let skinMats: PBRMaterial[] = [];
  let topMats: PBRMaterial[] = [];
  let accentMats: PBRMaterial[] = [];

  // Currently mounted modular hair resources
  let mountedHairId: HairStyleId | null = null;
  let hairRootNodes: Node[] = [];
  let hairMeshes: Mesh[] = [];
  let hairMats: PBRMaterial[] = [];

  // Optional floating nametag above NPCs
  let nametagTex: DynamicTexture | null = null;
  if (opts.nametag) {
    nametagTex = new DynamicTexture(
      `${opts.name}_tagTex`,
      { width: 384, height: 72 },
      scene,
      true
    );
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

    const tagPlane = MeshBuilder.CreatePlane(
      `${opts.name}_nametag`,
      { width: 1.48, height: 0.28 },
      scene
    );
    tagPlane.parent = root;
    tagPlane.position.y = 2.02;
    tagPlane.billboardMode = Mesh.BILLBOARDMODE_ALL;
    const tagMat = new StandardMaterial(`${opts.name}_tagMat`, scene);
    tagMat.diffuseTexture = nametagTex;
    tagMat.diffuseTexture.hasAlpha = true;
    tagMat.emissiveColor = Color3.White();
    tagMat.disableLighting = true;
    tagPlane.material = tagMat;
    tagPlane.isPickable = false;
  }

  const disposeMountedHair = () => {
    for (const m of hairMeshes) {
      opts.shadowGen?.removeShadowCaster(m);
    }
    for (const mat of hairMats) {
      mat.dispose();
    }
    for (const rn of hairRootNodes) {
      rn.dispose(false, true);
    }
    hairMeshes = [];
    hairMats = [];
    hairRootNodes = [];
    mountedHairId = null;
  };

  const disposeMountedBody = () => {
    disposeMountedHair();
    for (const ag of animGroups.values()) {
      ag.stop();
      ag.dispose();
    }
    animGroups.clear();
    activeAnimGroup = null;
    fadingOutAnim = null;
    currentAnimName = null;
    blinkTarget = null;
    hairSocket = null;

    for (const m of bodyMeshes) {
      opts.shadowGen?.removeShadowCaster(m);
    }
    for (const mat of skinMats) mat.dispose();
    for (const mat of topMats) mat.dispose();
    for (const mat of accentMats) mat.dispose();
    for (const rn of bodyRootNodes) {
      rn.dispose(false, true);
    }
    bodyMeshes = [];
    skinMats = [];
    topMats = [];
    accentMats = [];
    bodyRootNodes = [];
    activeGender = null;
  };

  const applyHairTint = (hairHex: string) => {
    const isDefault = hairHex.toLowerCase() === "#26222c";
    const col = isDefault
      ? Color3.White()
      : Color3.FromHexString(hairHex).scale(1.65);
    const clamped = new Color3(
      Math.min(1.8, Math.max(0.18, col.r)),
      Math.min(1.8, Math.max(0.18, col.g)),
      Math.min(1.8, Math.max(0.18, col.b))
    );
    for (const m of hairMats) {
      m.albedoColor = clamped.clone();
      m.roughness = 0.52;
      m.metallic = 0.0;
    }
  };

  const applyUniformAndSkin = (appearance: CharacterAppearance) => {
    const bodyOpt =
      BODY_OPTIONS.find((b) => b.id === appearance.bodyId) ?? BODY_OPTIONS[0];
    const shirtTex = getGltfTexture(scene, bodyOpt.shirtTex);
    const accentTex = getGltfTexture(scene, bodyOpt.accentTex);

    for (const m of topMats) {
      m.albedoTexture = shirtTex;
      m.albedoColor = Color3.White();
      m.roughness = 0.78;
      m.metallic = 0.0;
    }
    for (const m of accentMats) {
      m.albedoTexture = accentTex;
      m.albedoColor = Color3.White();
      m.roughness = 0.62;
      m.metallic = 0.0;
    }

    const skinTint = hexToClampedTint(appearance.skinHex, "#f5caa4");
    for (const m of skinMats) {
      m.albedoColor = skinTint.clone();
      m.roughness = 0.52;
      m.metallic = 0.0;
    }
  };

  const mountHair = (hairId: HairStyleId) => {
    if (!hairSocket || disposed) return;
    if (mountedHairId === hairId && hairRootNodes.length > 0) {
      applyHairTint(currentAppearance.hairHex);
      return;
    }

    const token = ++hairLoadToken;
    const targetSocket = hairSocket;
    const hairOpt =
      HAIR_OPTIONS.find((h) => h.id === hairId) ??
      HAIR_OPTIONS.find(
        (h) => h.id === DEFAULT_HAIR_BY_GENDER[currentAppearance.gender]
      )!;

    void getHairContainer(scene, hairOpt.id)
      .then((container) => {
        if (disposed || token !== hairLoadToken || hairSocket !== targetSocket) {
          return;
        }
        disposeMountedHair();

        const inst = container.instantiateModelsToScene(
          (n) => `${opts.name}_hair_${token}_${n}`,
          true
        );

        const nextRootNodes: Node[] = [];
        const nextMeshes: Mesh[] = [];
        const nextMats: PBRMaterial[] = [];

        // Discard Babylon glTF's redundant __root__ RH->LH wrapper when attaching
        // under hair_socket (which is already inside the character's __root__!)
        for (const rn of inst.rootNodes) {
          if (rn.name.includes("__root__")) {
            const directChildren = [...rn.getChildren()];
            for (const ch of directChildren) {
              ch.parent = targetSocket;
              if (ch instanceof TransformNode) {
                ch.position.y += hairOpt.offsetY ?? 0;
                ch.position.z += hairOpt.offsetZ ?? 0;
                if (hairOpt.scaleMul && hairOpt.scaleMul !== 1) {
                  ch.scaling.scaleInPlace(hairOpt.scaleMul);
                }
              }
              nextRootNodes.push(ch);
            }
            rn.dispose(true, false);
          } else {
            rn.parent = targetSocket;
            nextRootNodes.push(rn);
          }
        }

        // Collect all hair meshes & clone mat_hair for independent tinting
        const clonedHairMatMap = new Map<string, PBRMaterial>();
        for (const rn of nextRootNodes) {
          const all = [rn, ...getAllDescendants(rn)];
          for (const d of all) {
            if (d instanceof Mesh) {
              d.isPickable = false;
              d.receiveShadows = true;
              opts.shadowGen?.addShadowCaster(d);
              nextMeshes.push(d);

              const mat = d.material;
              if (mat instanceof PBRMaterial) {
                if (hasMatSlot(mat.name, "mat_hair")) {
                  let cloned = clonedHairMatMap.get(mat.name);
                  if (!cloned) {
                    cloned = mat.clone(`${opts.name}_hairMat_${token}`);
                    cloned.backFaceCulling = false;
                    cloned.metallic = 0.0;
                    cloned.roughness = 0.52;
                    cloned.environmentIntensity = 0.65;
                    clonedHairMatMap.set(mat.name, cloned);
                    nextMats.push(cloned);
                  }
                  d.material = cloned;
                } else if (hasMatSlot(mat.name, "mat_accent")) {
                  mat.roughness = 0.56;
                  mat.metallic = 0.0;
                }
              }
            }
          }
        }

        hairRootNodes = nextRootNodes;
        hairMeshes = nextMeshes;
        hairMats = nextMats;
        mountedHairId = hairOpt.id;
        applyHairTint(currentAppearance.hairHex);
      })
      .catch((err) => {
        console.warn(`[avatar] Failed to load hair ${hairOpt.glbPath}:`, err);
      });
  };

  const startAnimation = (state: AvatarAnimState, immediate = false) => {
    const nextGroup = animGroups.get(state) ?? animGroups.get("idle") ?? null;
    if (!nextGroup) return;
    if (currentAnimName === state && activeAnimGroup === nextGroup) return;

    if (immediate || !activeAnimGroup) {
      for (const ag of animGroups.values()) {
        if (ag !== nextGroup) {
          ag.setWeightForAllAnimatables(0);
          ag.stop();
        }
      }
      nextGroup.play(true);
      nextGroup.setWeightForAllAnimatables(1);
      activeAnimGroup = nextGroup;
      fadingOutAnim = null;
      fadingOutWeight = 0;
      fadingInWeight = 1;
      currentAnimName = state;
      return;
    }

    // Cleanly stop any previous fade-out clip
    if (fadingOutAnim && fadingOutAnim !== nextGroup) {
      fadingOutAnim.setWeightForAllAnimatables(0);
      fadingOutAnim.stop();
    }

    fadingOutAnim = activeAnimGroup;
    fadingOutWeight = fadingInWeight;
    activeAnimGroup = nextGroup;
    fadingInWeight = 0.02;
    nextGroup.play(true);
    nextGroup.setWeightForAllAnimatables(fadingInWeight);
    currentAnimName = state;
  };

  const loadBody = (gender: CharacterGender, desiredState: AvatarAnimState) => {
    const token = ++bodyLoadToken;
    void getBodyContainer(scene, gender)
      .then((container) => {
        if (disposed || token !== bodyLoadToken) return;
        disposeMountedBody();

        const inst = container.instantiateModelsToScene(
          (n) => `${opts.name}_${gender}_${n}`,
          true
        );

        bodyRootNodes = inst.rootNodes;
        for (const rn of inst.rootNodes) {
          rn.parent = root;
        }

        const allNodes: Node[] = [];
        for (const rn of inst.rootNodes) {
          allNodes.push(rn, ...getAllDescendants(rn));
        }

        // Locate bone-driven hair_socket node
        hairSocket =
          (allNodes.find(
            (n) =>
              n instanceof TransformNode &&
              matchesBaseName(n.name, "hair_socket")
          ) as TransformNode | undefined) ?? null;

        // Collect body meshes, morph blink target, and clone explicit mat_* slots
        const clonedMap = new Map<string, PBRMaterial>();
        for (const d of allNodes) {
          if (!(d instanceof Mesh)) continue;
          d.isPickable = false;
          d.receiveShadows = true;
          opts.shadowGen?.addShadowCaster(d);
          bodyMeshes.push(d);

          // Grab facial 'blink' shape key if present
          if (d.morphTargetManager && !blinkTarget) {
            for (let i = 0; i < d.morphTargetManager.numTargets; i++) {
              const t = d.morphTargetManager.getTarget(i);
              if (t.name.toLowerCase().includes("blink")) {
                blinkTarget = t;
                break;
              }
            }
          }

          const mat = d.material;
          if (!(mat instanceof PBRMaterial)) continue;

          if (hasMatSlot(mat.name, "mat_skin")) {
            let c = clonedMap.get("skin");
            if (!c) {
              c = mat.clone(`${opts.name}_skinMat_${token}`);
              c.metallic = 0.0;
              c.roughness = 0.52;
              clonedMap.set("skin", c);
              skinMats.push(c);
            }
            d.material = c;
          } else if (hasMatSlot(mat.name, "mat_uniform_top")) {
            let c = clonedMap.get("top");
            if (!c) {
              c = mat.clone(`${opts.name}_topMat_${token}`);
              c.backFaceCulling = false;
              c.metallic = 0.0;
              c.roughness = 0.78;
              clonedMap.set("top", c);
              topMats.push(c);
            }
            d.material = c;
          } else if (hasMatSlot(mat.name, "mat_accent")) {
            let c = clonedMap.get("accent");
            if (!c) {
              c = mat.clone(`${opts.name}_accentMat_${token}`);
              c.backFaceCulling = false;
              c.metallic = 0.0;
              c.roughness = 0.62;
              clonedMap.set("accent", c);
              accentMats.push(c);
            }
            d.material = c;
          } else if (hasMatSlot(mat.name, "mat_uniform_bottom")) {
            mat.backFaceCulling = false;
            mat.metallic = 0.0;
            mat.roughness = 0.78;
          } else if (hasMatSlot(mat.name, "mat_eye")) {
            mat.metallic = 0.0;
            mat.roughness = 0.08;
            mat.clearCoat.isEnabled = true;
            mat.clearCoat.intensity = 0.35;
          }
        }

        // Index all 12 exported skeletal animation groups by lowercase name
        for (const ag of inst.animationGroups) {
          const cleanName = ag.name
            .replace(/^.*_(idle|walk|run|jump|sit|wave|clap|dance_callback|dance_apple|dance_shuffle|pullup|cycling)$/i, "$1")
            .toLowerCase();
          ag.enableBlending = true;
          ag.blendingSpeed = 0.14;
          ag.stop();
          ag.setWeightForAllAnimatables(0);
          animGroups.set(cleanName, ag);
        }

        activeGender = gender;
        applyUniformAndSkin(currentAppearance);
        startAnimation(desiredState, true);
        mountHair(currentAppearance.hairId);
      })
      .catch((err) => {
        console.warn(`[avatar] Failed to load ${gender} rigged body:`, err);
      });
  };

  const applyAppearance = (next: CharacterAppearance) => {
    const prevGender = currentAppearance.gender;
    currentAppearance = { ...next };

    if (activeGender === null) {
      if (next.gender !== prevGender) {
        loadBody(next.gender, lastRequestedState);
      }
      return;
    }

    if (next.gender !== activeGender) {
      loadBody(next.gender, lastRequestedState);
      return;
    }

    applyUniformAndSkin(next);
    mountHair(next.hairId);
  };

  let lastRequestedState: AvatarAnimState = "idle";
  let blinkTimer = 2.0 + Math.random() * 2.5;
  let blinkPhase = -1;

  // Trigger initial body + default hair load immediately
  loadBody(currentAppearance.gender, "idle");

  const update = (dt: number, state: AvatarAnimState) => {
    lastRequestedState = state;
    if (!activeGender || animGroups.size === 0) return;

    startAnimation(state, false);

    // Smooth cross-fade weights (~0.16s transition)
    if (fadingOutAnim && activeAnimGroup) {
      const rate = dt / 0.16;
      fadingInWeight = Math.min(1, fadingInWeight + rate);
      fadingOutWeight = Math.max(0, fadingOutWeight - rate);
      activeAnimGroup.setWeightForAllAnimatables(fadingInWeight);
      fadingOutAnim.setWeightForAllAnimatables(fadingOutWeight);
      if (fadingOutWeight <= 0.001) {
        fadingOutAnim.stop();
        fadingOutAnim = null;
      }
    }

    // Subtle natural procedural eye blink
    if (blinkTarget) {
      if (blinkPhase < 0) {
        blinkTimer -= dt;
        if (blinkTimer <= 0) {
          blinkPhase = 0;
        }
      } else {
        blinkPhase += dt / 0.14;
        if (blinkPhase >= 1) {
          blinkTarget.influence = 0;
          blinkPhase = -1;
          blinkTimer = 3.2 + Math.random() * 2.8;
        } else {
          blinkTarget.influence = Math.sin(blinkPhase * Math.PI);
        }
      }
    }
  };

  return {
    root,
    applyAppearance,
    update,
    dispose: () => {
      disposed = true;
      bodyLoadToken++;
      hairLoadToken++;
      nametagTex?.dispose();
      disposeMountedBody();
      root.dispose(false, true);
    },
  };
}
