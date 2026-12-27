---
name: ussh-design-qa-workflow
description: >-
  Orchestrates the end-to-end 3D design, Blender authoring (hybrid MCP +
  headless Python), GLB export, Three.js/R3F scene integration (including
  third-person three-mesh-bvh collision), and headless Playwright visual QA
  pipeline for USSH Virtual Sports Arena. Activate when starting a new 3D
  feature, asset batch, visual refactor, migration step, or QA verification.
---

# USSH End-to-End 3D Design & QA Workflow (v2.0)

Single orchestrator connecting reference photos, Blender authoring, modular GLB exports, Three.js/R3F rendering, and automated visual QA so every design pass is fast, reproducible, and consistent.

---

## Core Anti-Fail Engineering Rules (Mandatory for All Agents)

1. **Base-Mesh-First (No Procedural Humans):**
   - NEVER sculpt organic human faces or bodies from raw Blender primitives in Python.
   - Start from approved base files (`assets-src/blender/scenes/char_student_{male,female}_hairless.blend` or `*_v1.blend`) or curated stylized human base meshes.
   - Use headless Python for structured geometric operations: ellipsoid scalp smoothing, double-walled hollow modular hair shells, socket mounting, architecture/props, batch export, and deterministic studio renders.
2. **Non-Destructive Versioning:**
   - NEVER overwrite user-approved `*_v1.blend` files or external reference packs (`HinhanhgameUSSH/`, `human-base-meshes-bundle-v1.4.1/`, `Universal Base Characters[Standard]/`).
   - Save derived work to new versioned slugs (`*_hairless.blend`, `hairs/hair_XX_<slug>.blend`, etc.).
3. **Socket & Metadata-Driven Modularity:**
   - Drive modular accessories (hair, hats, glasses, sports props) from JSON metadata (`assets-src/blender/character_pipeline/cranium_fit.json`) and rig sockets (`hair_socket`), never hardcoded per-character magic offsets.
4. **Mandatory Visual Self-QA Loop Before Delivery:**
   - Always inspect your own rendered PNGs via `read_file` across ALL required angles (Front, 3/4, Side, Back, Top-Down, plus Hollow Cavity & Fitted-on-Avatar for modular hair).
   - Fix defects (inverted normals, open seams, skull poke-through, metallic black hair sheen, cropped framing, clipping) **before** presenting to the user.
5. **Annotated Contact Sheets for User Review:**
   - Compose multi-view labeled contact sheets (`compose_hair_sheets.mjs` / `compose_preview_sheets.mjs`) with explicit ID codes (`H1`–`H9`), angle labels, tris, and KB size so the user can give targeted feedback in one sentence.
6. **Blender 5.3 + Windows PowerShell 5.1 Guardrails:**
   - Write multi-line Blender Python code to `.py` files instead of complex escaped `--python-expr` strings.
   - In Windows PowerShell 5.1, never use `&&` or `||` — chain with `;` and check `$LASTEXITCODE`.
   - When connected to **Blender Lab MCP**, NEVER call `bpy.ops.wm.read_factory_settings()` (it unloads the add-on). Delete/unlink objects instead.
   - After any `bmesh` hole fill on a curved dome/skull, verify outward normals via dot-product against the volume center (`f.normal.dot(f.calc_center_median() - center) < 0: f.normal_flip()`).
7. **Scope Guards for Retained Community Skills:**
   - `threejs-blender-glb-pipeline`: Use ONLY glTF export pitfalls (vertex-color alpha, UV flip, axes, custom normals), Draco/WebP compression, and `Box3` grounding. Ignore single-HTML instructions and procedural human sculpting.
   - `blender-character-rigging` / `blender-animation`: Use technical weighting, IK/FK, NLA, and cycle principles only. **Override** `ARM_` / `AN_` naming with `CONTRACT.md` (`arm_student`, lowercase clips `idle`, `walk`, `run`, etc.).
   - `vegetation-artist`: Use LOD and wind vertex-color techniques only. Follow `ussh-realphoto-stylized-environment` for rounded Vietnamese campus canopy styling.
8. **Git & Workspace Hygiene:**
   - Never run `git add`, `git commit`, `git push`, or `git tag` without explicit user permission in the current turn (`.agents/rules/git-commit-policy.md`).
   - Never stage `__pycache__/`, `*.pyc`, `*.blend1`, temporary `previews/`, or large raw third-party asset packs; always verify `git diff --cached --name-only`.

---

## Universal Fast-Iteration Architecture (Applies to ALL 3D Assets)

Never re-run a full multi-stage build, re-render untouched assets, or regenerate contact sheets on every small tweak. Every asset pipeline (hair, characters, architecture, props, trees) MUST follow this **2-Speed Workflow**:

| Speed Tier | When to use | Command Pattern / Method | Target Turnaround | What runs |
|---|---|---|---|---|
| **Tier 1 — Draft / Tweak (`--fast` or Live MCP)** | Adjusting scale, offset, color, roughness, bevel, placement, silhouette | `--only <slug> --fast` (or live **Blender Lab MCP** viewport check) | **5 – 10 sec** | Single target asset ONLY · config JSON tweak (no Python rewrite) · `480px / 10 spp` · **1–2 affected angles** · skips contact sheet, compression & web sync |
| **Tier 2 — Final Delivery (`--final`)** | ONLY once the user/agent approves the look | `--only <slug> --final` + contact sheet composer | **25 – 45 sec** | Full required views (`Front / 3-4 / Side / Back / Top / Cavity`) · round-trip `.glb` check · Draco/WebP optimization · sync to `scenes/` & `apps/web/public/assets/models/` |

**Three Golden Rules for Fast Iteration:**
1. **Declarative JSON Params First:** Put per-asset tweaks (`scale_mul`, `offset_xyz`, `tint_hex`, `roughness`, `max_tris`, placement bounds) in JSON configs (e.g., `hair_presets.json`, `cranium_fit.json`) so tuning never requires modifying core engine code.
2. **Reuse Approved Checkpoints:** Only rebuild derived stages affected by the change (e.g., when adjusting hair tint, never rebuild `*_hairless.blend`; when adjusting a court hoop, never rebuild the arena roof).
3. **Batch Only at Milestones:** Reserve full-batch rebuilds & contact-sheet generation for milestone sign-off.

---

## The 6-Stage Pipeline

### Stage 1 — Brief & Reference Lock
1. Read `.agents/rules/art-direction-and-workflow.md`, `assets-src/blender/CONTRACT.md`, and `docs/visual-direction/05-artstyle-analysis-and-character-pipeline-v2.md`.
2. Activate the matching domain skill:
   - Characters / hair / NPCs / uniforms → `ussh-stylized-character`
   - Buildings / courts / trees / sky / lighting → `ussh-realphoto-stylized-environment`
3. Anchor every asset to real photos in `HinhanhgameUSSH/` (or user-provided 4-view sheets) and record target dimensions, material slots, and triangle/MB budget before modeling.

### Stage 2 — Hybrid Blender Authoring Mode
- **Interactive Blender Lab MCP (when connected):** Inspect hero assets, face/hair silhouettes, and lookdev directly in the viewport. **Never call `read_factory_settings()`.**
- **Headless Blender Python (`assets-src/blender/character_pipeline/*.py`):** Use for reproducible hairless bases, modular hollow hair generation, props, batch exports, and deterministic studio renders. Save `.blend` files under `assets-src/blender/scenes/`.

> Keep **Blender 5.3.1** sources strictly aligned with `assets-src/blender/CONTRACT.md`.

### Stage 3 — Blender Pre-Export QA Gate (Mandatory)
- [ ] Scale applied (`1, 1, 1`), `1 BU = 1 m`, grounded at `min Z = 0` (or cranium origin `(0, 0, 0)` for modular hair), facing `-Y` in Blender.
- [ ] Naming follows `CONTRACT.md` (`char_`, `arm_`, `env_`, `prop_`, `veg_`, `mat_`, `col_`).
- [ ] Triangle count, texture sizes, and material slots meet budget (`CONTRACT.md` Section 3).
- [ ] Self-QA renders inspected via `read_file`:
  - Environment/props: `Front / 3-4 / Back`
  - Character hairless bases: `Front / 3-4 / Side / Back / Top-Down` (`0` open scalp edges)
  - Modular hair: `Front / Right / Back / Left / Hollow Cavity / Fitted on Male & Female`

### Stage 4 — GLB Export (Blender → Three.js)
- Export settings: glTF Binary (`.glb`), `+Y Up` enabled, apply modifiers, include normals & tangents (if normal-mapped), embed textures/palette, include Armature + shape keys + NLA tracks for characters.
- Output paths:
  - Bases & props: `apps/web/public/assets/models/<asset_name>.glb`
  - Modular hair: `apps/web/public/assets/models/hairs/<hair_slug>.glb`
- **Coordinate note:** Three.js is **Y-up Right-Handed**, matching glTF natively (`Blender (x, y, z)` → `Three.js (x, z, -y)`). Never apply legacy Babylon `-X` mirroring to new Three.js scenes.
- Apply Draco / lossless WebP compression (`threejs-blender-glb-pipeline`) only after plain-GLB verification passes.

### Stage 5 — Three.js / React Three Fiber Integration
Follow `threejs-react-three-fiber`, `threejs-fundamentals`, `threejs-lighting`, `threejs-materials`, and `threejs-performance`:
- **Grounding:** Place GLBs using measured `Box3` bounds (`y - box.min.y`), never hard-coded magic offsets.
- **Modular Hair Mounting:** Load hair `.glb` and attach directly under the base avatar's `hair_socket` node.
- **Instancing & Performance (100-player target):** Use `InstancedMesh` for seats, trees, lamps, grass tufts, and repeated props; update transforms/animations inside `useFrame` refs (zero per-frame React `setState`).
- **Third-Person Capsule Controller (`three-mesh-bvh`):** Separate ground support (step-up for stairs/ramps) from horizontal wall sliding; smooth camera collision raycast.
- **Coexistence Rule:** Never mix Babylon.js and Three.js in the same canvas.

### Stage 6 — Automated Web Visual QA
Follow `threejs-headless-visual-verification` using `playwright-core` + local Chrome:
1. Run `pnpm --filter @ussh/web typecheck` and `pnpm build` (must exit 0).
2. Capture deterministic multi-angle screenshots (outdoor facade, open central hallway, indoor court + bleachers + `USSH` 3D sign, curved stair + outdoor courts, character close-up with modular hair attached).
3. Assert **zero** console errors, WebGL warnings, GLSL compile errors, or blank/white canvases.
4. Report screenshots + any remaining visual defect clearly before asking the user to review.
