---
name: ussh-pixar-nintendo-character
description: >-
  Guides modeling, rigging, uniform texturing, shading, and export of USSH
  Virtual Sports Arena student avatars and NPCs in the unified Pixar Luca x
  Nintendo Switch Sports Soft Stylized PBR art style. Activate whenever the
  user asks to create, edit, rig, animate, shade, or fix characters, avatars,
  hair, faces, uniforms, or NPCs in Blender or Three.js.
---

# USSH Pixar *Luca* × *Nintendo Switch Sports* Character Standard

Single authoritative skill for all student avatars and NPCs in USSH Virtual Sports Arena. Overrides any conflicting realistic, chibi SD, PS1 low-poly, or anime cel-shading instructions.

## 1. Non-Negotiable Visual Target

- **Reference:** Pixar *Luca* / *Turning Red* appeal × *Nintendo Switch Sports* athletic clarity.
- **Silhouette:** Friendly rounded shapes, smooth pillowy cheeks, clean chunky hair clumps, slightly oversized expressive hands and sneakers (`+15%`) for crisp readability from a 3rd-person camera (4–8 m away).
- **Strictly Forbidden:** 1:2–1:3 SD chibi, 7.5–8 head realistic anatomy, sharp/faceted low-poly faces, black ink outlines, or hard 2–3 band anime cel-shading.

## 2. Locked Proportion Table (`1.68 m` Student Standard)

| Measurement | Target | Ratio / Note |
|---|---|---|
| Total height | `1.66 – 1.70 m` | Grounded at `Z = 0` in Blender (`Y = 0` in Three.js) |
| Head height | `0.37 – 0.39 m` | **4.2 – 4.6 heads** (`~22–24%` of total height) |
| Head width × depth | `0.29 × 0.30 m` | Soft oval/squircle, gentle chin taper, no gaunt cheeks |
| Neck | `0.07 m` tall | Short, clean cylinder blended smoothly into torso |
| Shoulder width | `0.40 – 0.44 m` | Athletic youth silhouette (slightly softer for female variant) |
| Torso (shoulder → hip) | `0.50 m` | Clean taper at waist, rounded chest/back |
| Arm (shoulder → fingertip) | `0.56 m` | Slightly thicker stylized wrists/forearms |
| Hand length | `0.17 m` | `+15%` stylized scale; 4 readable rounded fingers + thumb |
| Leg (hip → sole) | `0.73 m` | Straight athletic legs with gentle calf curve |
| Sneaker length | `0.27 m` | `+15%` chunky rounded sports shoe for strong grounding |

## 3. Topology & Modeling Rules

- **Face:** Quad-dominant loops around eyes (min 3 concentric rings for blink/smile), mouth (min 3 rings), and jaw. recessed soft eye sockets with glossy convex eyes and crisp white **catchlight** highlight.
- **Hair:** Sculpted chunky strand masses (`Subdivision` + gentle bevel/smooth shading), never thin realistic hair cards or noisy alpha planes.
- **Uniforms (3 Official VNU-HCM / USSH Variants):** Reference `HinhanhgameUSSH/dongphuc-*.jpg` directly:
  1. `polo_blue_collar`: White polo, `#2B74C7` blue collar, diagonal navy/sky stripes.
  2. `polo_white_collar`: Minimalist white polo with diagonal side accents.
  3. `pe_navy`: Navy `#1F3354` VNU-HCM PE shirt with sporty blue/white side-striped shorts.
- Separate clothing from body with clean thickness (`Solidify` / offset) to prevent clipping during poses.
- Assign **explicit material slots** (`mat_skin`, `mat_eye`, `mat_hair`, `mat_uniform_top`, `mat_uniform_bottom`, `mat_shoes`, `mat_accent`). **Never** rely on runtime RGB threshold guessing.

## 4. Rigging & Animation (Blender → Three.js)

- **One clean humanoid Armature** named `arm_student` (Rigify export rig or standard humanoid hierarchy compatible with Mixamo / Quaternius Universal Animation Library).
- Max **4 bone influences per vertex**, normalized weights, tested on T-pose, arms overhead, squat, and sit.
- **Forbidden:** Animating detached rigid mesh nodes (`leftArm`, `leftLegPivot`).
- **Required NLA / GLB clips:** `idle`, `walk`, `run`, `jump`, `sit`, `wave`, `clap`, `cheer`, `dance`, plus optional sport clips (`swing`, `kick`, `shoot`).
- **Face expressions:** At minimum a `blink` shape key (and optional `smile` / `cheer`) exported cleanly in glTF morph targets.

## 5. Soft Stylized PBR Material Setup

| Slot | Roughness | Metallic | Notes |
|---|---|---|---|
| `mat_skin` | `0.55 – 0.65` | `0.0` | Warm peach base; subtle subsurface/wrap lighting in Three.js |
| `mat_hair` | `0.42 – 0.55` | `0.0` | Soft broad anisotropic-like specular sheen, chunky volume |
| `mat_eye` | `0.08 – 0.14` | `0.0` | Glossy cornea with crisp painted catchlight |
| `mat_uniform_*` | `0.72 – 0.85` | `0.0` | Soft matte cotton/sportswear (avoid plastic shine) |
| `mat_shoes` | `0.45 – 0.60` | `0.0` | Crisp rubber sole + subtle accent stripe |

In Three.js, enhance `MeshStandardMaterial` / `MeshPhysicalMaterial` with optional **soft wrapped diffuse** (`wrap ~ 0.3–0.4`) and a gentle **warm Fresnel rim light** so avatars pop cleanly off blue sports courts without turning into flat anime cel-shading.

## 6. Hybrid Authoring & QA Gate

1. **Blender Lab MCP (preferred when connected):** Inspect proportions directly in viewport, adjust face/hair silhouette interactively, check 3 angles visually. **Never call `read_factory_settings()` while connected to MCP.**
2. **Headless Python / `.blend`:** Save reusable source in `assets-src/blender/scenes/` and export optimized GLB to `apps/web/public/assets/models/`.
3. **Budget (100-player lobby target):** `8,000 – 15,000` tris per hero avatar (or modular shared-skeleton body + swappable hair/outfit atlas), `<= 2.5 MB` uncompressed before Draco.
4. **3-View Preview Gate (Mandatory):** Inspect **Front**, **3/4**, and **Back** renders in Blender at gameplay camera distance before exporting to Three.js. Verify:
   - Proportions match `4.2 – 4.6` heads.
   - No clipping between hair/collar/arms/shorts.
   - Feet sit flat on `Z = 0`, facing `-Y` in Blender (`+Z` in Three.js).
   - Silhouette reads clearly in solid flat grey.
