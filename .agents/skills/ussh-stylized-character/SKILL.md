---
name: ussh-stylized-character
description: >-
  Guides modeling, hairless base preparation, modular hollow hair creation,
  rigging, uniform texturing, shading, and export of USSH Virtual Sports Arena
  student avatars and NPCs in the locked Stylized Vietnamese Youth PBR (5.5-6.2
  heads) art style. Activate whenever the user asks to create, edit, rig,
  animate, shade, or fix characters, avatars, hair, faces, uniforms, or NPCs in
  Blender or Three.js.
---

# USSH Stylized Vietnamese Youth PBR Character Standard (v2.0)

Single authoritative skill for all student avatars, modular hairstyles, uniforms, and NPCs in USSH Virtual Sports Arena. Replaces `ussh-pixar-nintendo-character` and overrides any conflicting Pixar *Luca*, SD chibi, realistic 7.5–8 head, PS1 low-poly, or anime cel-shading instructions.

## 1. Non-Negotiable Visual Target

- **Style:** **Stylized Vietnamese Youth PBR** (*Semi-Realistic Stylized / Modern AA Stylized*).
- **Reference Aesthetic:** The user-approved base scenes `assets-src/blender/scenes/char_student_male_v1.blend` and `char_student_female_v1.blend` (plus their smooth hairless variants `*_hairless.blend`).
- **Character Feel:** Youthful, fresh, approachable Vietnamese university students:
  - Natural oval cranium, soft cheekbones, clean slim jaw and chin.
  - Bright, expressive dark-brown eyes with crisp white **catchlight**, delicate nose and soft smiling lips.
  - Slender athletic college build: male mildly structured (never bulky/bodybuilder), female slim and sporty (**wearing matching long PE pants — NEVER shorts**).
- **Face, Eyes & Skin Pixar Appeal Checklist (from `scenario-blender-sculpting` + `scenario-blender-texturing-shading`):**
  - Upper eyelid naturally drapes over the top ~12–15% of the iris (no startled wide-eyed stare).
  - Balanced lower-face ratio & soft jaw/cheekbone planes (no flat cheeks, protruding chin, or heavy bulbous nose).
  - Ears tucked naturally against head side silhouette (no excessive outward flare).
  - Warm rosy anatomical skin variation (subtle warmth on cheeks, nose tip, ears, lips) rather than uniform chalky/gray clay; clean crisp catchlights.
- **Strictly Forbidden:**
  - Over-rounded Pixar *Luca* "Lego-block" proportions (`4.2–4.6` heads).
  - SD chibi (`1:2–1:3`) or coarse mitten hands.
  - Gaunt, aged, or hyper-realistic `7.5–8` head anatomy / sunken sockets / alpha hair cards.
  - PS1/PS2 flat faceted low-poly, anime black ink outlines, or hard 2–3 band cel-shading.
  - **Sculpting full human faces or bodies procedurally from raw Blender primitives in Python.**

## 2. Locked Proportion Table (Measured Ground Truth from `_hairless.blend`, `POSE` mode)

| Measurement | Male (`char_student_male_hairless` — compact v2.3) | Female (`char_student_female_hairless`) | Target Range / Rule |
|---|---|---|---|
| Total height (grounded `Z = 0`) | **`1.679 m`** | **`1.633 m`** | Male `1.66–1.72 m` · Female `1.60–1.66 m` |
| Head height (chin → crown) | **`0.264 m`** | **`0.267 m`** | Balanced youthful stylized ratio |
| Eye center → chin | **`0.132 m`** *(shortened from `0.147 m`)* | **`0.125 m`** | Harmonious side-by-side appeal |
| Cranium ellipsoid center `(x, y, z)` | `(0.0, -0.020, 1.57325)` | `(0.0, -0.025, 1.522)` | Synced to `cranium_fit.json` |
| Cranium ellipsoid radii `(rx, ry, rz)` | `(0.106, 0.116, 0.10525) m` | `(0.104, 0.120, 0.110) m` | Lump-free, `0` open scalp edges |
| `hair_socket` scale | `(1.0, 1.0, 1.0)` | `(0.9811, 1.0345, 1.0451)` | Canonical fit scale for all modular hairs |

> **Grounding & Orientation:** Feet rest flat at `Z = 0` in Blender (`Y = 0` in Three.js), facing **`-Y`** in Blender (**`+Z`** in Three.js). **Always open hairless bases in `POSE` mode (`pose_relaxed`), never `REST`.**

## 3. Base-Mesh-First & Non-Destructive Rule

1. **Always start from approved bases:** `assets-src/blender/scenes/char_student_{male,female}_hairless.blend` (for modular hair/outfit/animation work) or `*_v1.blend` (reference only — **NEVER overwrite `*_v1.blend`**).
2. **If creating a new body archetype:** Start from a curated stylized human base mesh (e.g. `human-base-meshes-bundle-v1.4.1/`), re-proportion to `5.5–6.2` heads, never build organic human heads/bodies from boxes/spheres via script.
3. **Hairless Skull Contract:**
   - Must have **`0` open scalp edges** (`open_scalp_edges: 0`).
   - Smooth ellipsoid cranium free of lumps, ridges, dents, or forehead steps.
   - Sync vertex positions of the reconstructed scalp across **all shape keys** (`Basis`, `blink`, `smile`, `young_face`).
   - After any `bmesh` hole fill, verify outward normals via dot-product against cranium center (never trust blind `recalc_face_normals` on partial domes).

## 4. Uniforms & Official VNU-HCM Branding

Reference `HinhanhgameUSSH/dongphuc-*.jpg` directly:

- **Shirt Cut:** Polo worn **untucked (outside the pants)** — never fake tucked-in waists.
- **Collar & Sleeves:** Continuous, seamless folded collar wrapping completely around the neck (`Front / Side / Back`), smooth integrated sleeve cuffs (no floating/cut half-shells).
- **Pants Rule:** **Both male and female students wear matching long athletic PE pants** (`mat_uniform_bottom`). **No shorts on the female avatar.**
- **3 Official Variants:**
  1. `polo_blue_collar`: White polo, `#2B74C7` collar, diagonal navy/sky stripes.
  2. `polo_white_collar`: Minimalist white polo with subtle diagonal side accents.
  3. `pe_navy`: Navy `#1F3354` VNU-HCM PE shirt with sporty blue/white side stripes.
- **Official Chest Logo (Left Chest):**
  - Use **`HinhanhgameUSSH/VNUHCM_logo.svg`** (white-background version) on white polo shirts.
  - Use **`HinhanhgameUSSH/logo_vnu.png`** (transparent PNG) on blue/navy shirts.
  - **NEVER** hand-draw placeholder or synthetic text logos.

## 5. Modular Hair Architecture — VRoid Studio / Curated Asset Auto-Fit Pipeline (v3.0)

Stop trying to sculpt complex organic anime hair blindly from raw Python coordinates. Preferred source workflows:

1. **Primary Workflow — VRoid Studio (`.vrm` → Blender Auto-Fit PBR):**
   - Pick/blend **default Pixiv VRoid Studio presets** (cleared for commercial game avatars; never resell raw extracted packs), export `.vrm` into **`assets-src/blender/vroid_raw/`**.
   - Declare tweaks (`scale_mul`, `offset_xyz`, `tint_hex`, `roughness`, `max_tris`) in **`assets-src/blender/vroid_hair_pipeline/hair_presets.json`**.
   - Fast tweak loop (`~6–8 s`, `front` + `q34`): `blender -b --python fit_vroid_hair.py -- --only <slug> --fast`
   - Final delivery gate (5 views + cavity + round-trip GLB + sync): `blender -b --python fit_vroid_hair.py -- --only <slug> --final`
   - The script automatically strips VRoid body/rig, aligns hair onto USSH `hair_socket` in `POSE` mode, applies gentle BVH clearance push-out, adds a thin hollow `scalp_cap`, converts `MToon` → calibrated `Principled BSDF` (`mat_hair`, keeping painted strand textures multiplied by `tint_hex` `#2A2533`, `Roughness 0.48`, `Specular 0.25`, `Coat 0.0`, `CLIP` alpha), decimates only if `> 15,000` tris, and exports `.blend` + `.glb`.
2. **Secondary Workflow — Curated CC0 / CC-BY Stylized Meshes (e.g., Golden Benchmark `F4`):**
   - Reference benchmark `F4` (`hair_free_04_long_wavy_girl`, `10,124` tris, hollow cavity, smooth satin highlight).
3. **Explicitly Forbidden:**
   - AAA realistic wispy alpha-card fuzz, voxel-melted play-doh bangs, sawtooth/broom bristle spikes, or tomboy/pixie cuts on the default female showcase roster.
4. **Sculpted Pixar Flow-First Rules (official pipeline: `assets-src/blender/pixar_hair/` — see `docs/visual-direction/07-unified-pixar-hair-design-bible.md`):**
   - **Primary Flow First → Converging Back/Nape Wrap:** Always establish **one primary combing direction** across the entire head (typically sweeping front/crown → backward) and converge swept waves smoothly together around the occipital & nape centerline (`az → ±165..180°`). **Never** insert conflicting downward-pointing nape strips that cut across a swept-back flow.
   - **Sub-Directions with 2–3 Broad Clumps Only:** Define secondary sub-directions (volume waves, curls, front accents) using **only 2–3 large, plush sculpted clumps per direction**. Never spam many small/redundant strips along the same direction (causes messy, fragmented silhouettes).
   - **Crown-Continuous Bangs & Sealed Part Line:** Every bang (including lifted arched comma bangs) must grow continuously from the crown/part trajectory with shared overlapping root shoulders (`root_w ≈ 0.92–0.96`, `root_embed ≈ 0.005–0.0065 m`) — never detach bangs as floating strips. Seal the part line (`ngôi tóc`) by overlapping opposing root shoulders tightly across the part crease so the underlying hollow scalp shell NEVER peeks through as a bare gap.
   - **Dense Ear-Hugging & Nape Continuity:** Wrap temple, over-ear, behind-ear, and nape masses densely and cohesively around the head silhouette (no sparse/thin gaps above the ears or neck) while keeping a clean watertight hollow cavity (`open_edges = 0`, `nonmanifold = 0`).
   - **Longer/Wider Bangs Concealing Hollow Cap Rim:** Always extend bangs wide and long enough across the forehead & temples so the front edge/cavity (`hõm`) of the hollow scalp shell is NEVER exposed.
   - **Full-Length Continuous Crown → Back → Nape Coverage:** Optimize clump count while keeping full-length waves spanning continuously from the crown/part all the way across the upper back, mid back, and into the nape — NEVER leave a smooth bare dome on top or back while only sculpting one region.
   - **Anatomical Ear-Rim Hugging Sideburns & Hairline:** Position sideburns flush against the measured anterior ear rim (`az ≈ 72°–82°`, NOT floating forward on the cheek) and contour the hairline snugly around the top (`el ≈ +9°..+12°`, `az 90°–124°`) and rear rim (`az 128°–142°`) of the ear into the nape.
5. **Storage, Origin & Runtime Attachment:**
   - Source: `assets-src/blender/scenes/hairs/<slug>.blend`
   - Export: `apps/web/public/assets/models/hairs/<slug>.glb`
   - Origin at cranium center `(0, 0, 0)`, facing `-Y` in Blender (`+Z` in Three.js), parented directly to `hair_socket` (`POSE` mode). Optional hairbands/ties use `mat_accent`.

## 6. Rigging, Shape Keys & Calibrated PBR Materials

- **Armature:** Single 23-bone humanoid rig named **`arm_student`**:
  `root`, `pelvis`, `spine_01`, `spine_02`, `spine_03`, `neck_01`, `head`, `clavicle_{l,r}`, `upperarm_{l,r}`, `lowerarm_{l,r}`, `hand_{l,r}`, `thigh_{l,r}`, `calf_{l,r}`, `foot_{l,r}`, `ball_{l,r}`.
- **Skinning:** Max **4 bone influences per vertex**, normalized weights. Never animate detached rigid mesh nodes.
- **Actions / Clips:** Current rest/relaxed pose is `pose_relaxed`; gameplay NLA/GLB clips use lowercase names: `idle`, `walk`, `run`, `jump`, `sit`, `wave`, `clap`, `cheer`, `dance`, plus optional sport clips (`swing`, `kick`, `shoot`).
- **Shape Keys (Body Mesh):** `Basis`, `blink`, `smile`, `young_face` — preserve intact in every export.

### Calibrated Material Slots (Measured from Approved `.blend`)

| Slot | Roughness | Metallic | Specular | Coat | SSS | Texture / Notes |
|---|---:|---:|---:|---:|---:|---|
| `mat_skin` | `0.50` | `0.0` | `0.30` | `0.0` | `0.12` | `1024 px` warm youthful skin atlas |
| `mat_eye` | `0.08` | `0.0` | `0.50` | `0.35` | `0.0` | `512 px` dark-brown iris + crisp catchlight |
| `mat_hair` | `0.58` | `0.0` | `0.24` | `0.0` | `0.0` | Velvety-satin black `#161418` default |
| `mat_uniform_top` | `0.78` | `0.0` | `0.16` | `0.0` | `0.0` | `1024 px` matte cotton + official VNU-HCM logo |
| `mat_uniform_bottom` | `0.78` | `0.0` | `0.18` | `0.0` | `0.0` | Matte navy long PE pants |
| `mat_accent` | `0.62` | `0.0` | `0.24` | `0.0` | `0.0` | `512 px` collar, stripes, hairbands |
| `mat_shoes` (`shoe_*`) | `0.45–0.60` | `0.0` | `0.50` | `0.0` | `0.0` | White/blue/grey rounded sports sneaker |

> Assign **explicit material slots** — never guess skin/hair regions by RGB thresholds at runtime.

## 7. Budgets & 5-Angle Self-QA Gate

- **Budgets (100-player web lobby):**
  - Hairless student base: `15,000 – 20,000` tris (`~1.0–1.2 MB` uncompressed GLB before Draco; current `18,792` Male / `17,472` Female).
  - Modular sculpted hair asset: **`7,000 – 10,500` tris** (`components = 1` hair mass, `open_edges = 0`, matching `F4`'s `10,124` tris).
  - Combined avatar: `<= 30,000` tris (`<= 2.0 MB` raw / `<= 0.65 MB` Draco-compressed).
- **Mandatory Self-QA Before Showing User:**
  1. **Hairless bases:** Render & inspect via `read_file` across **5 angles** — `Front (-Y)`, `3/4`, `Side`, `Back (+Y)`, `Top-Down (+Z)`. Confirm `0` open edges, billiard-smooth cranium, Pixar eye/cheek/skin appeal, and `Z = 0` grounding.
  2. **Modular hairs:** Render & inspect **Front / Right / Back / Left / Hollow Cavity (`hõm`) / Fitted on Male & Female (`hair_socket`)**. Verify `components = 1` (`hair_mass`), `open_edges = 0`, smooth satin highlight ribbon matching `F4`, zero spiky tube tips, no skull/ear poke-through, and clean silhouette.
  3. **User Delivery:** Present **annotated contact sheets** with clear ID codes (`F4`, `M1`–`M6`, `H6`–`H9`, view labels, tris/KB stats) so the user can pinpoint any tweak quickly.
