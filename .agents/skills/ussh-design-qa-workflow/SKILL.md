---
name: ussh-design-qa-workflow
description: >-
  Orchestrates the end-to-end 3D design, Blender authoring (hybrid MCP +
  headless Python), GLB export, Three.js/R3F scene integration (including
  third-person three-mesh-bvh collision), and headless Playwright visual QA
  pipeline for USSH Virtual Sports Arena. Activate when starting a new 3D
  feature, asset batch, visual refactor, migration step, or QA verification.
---

# USSH End-to-End 3D Design & QA Workflow

Single orchestrator connecting reference photos, Blender authoring, GLB exports, Three.js/R3F rendering, and automated visual QA so every design pass stays consistent.

## The 6-Stage Pipeline

### Stage 1 — Brief & Reference Lock
1. Read `.agents/rules/art-direction-and-workflow.md` and `assets-src/blender/CONTRACT.md`.
2. Activate the matching domain skill:
   - Characters / NPCs / uniforms → `ussh-pixar-nintendo-character`
   - Buildings / courts / trees / sky / lighting → `ussh-realphoto-stylized-environment`
3. Anchor every asset to real photos in `HinhanhgameUSSH/` and record target dimensions, material slots, and triangle/MB budget before modeling.

### Stage 2 — Hybrid Blender Authoring Mode
Choose the right mode for the task:
- **Interactive Blender Lab MCP (preferred when connected):** Use for hero assets, character faces/hair/proportions, lookdev lighting checks, and quick visual tweaks directly in the user's open Blender viewport.
  - **Safety rule:** NEVER call `bpy.ops.wm.read_factory_settings()` while connected to MCP (it unloads the add-on). Clean scenes by deleting/unlinking objects instead.
- **Headless Blender Python (`assets-src/blender/*.py`):** Use for repeatable modular kits, batch prop rebuilds, and deterministic CI-like regeneration. Save editable `.blend` files under `assets-src/blender/scenes/`.

> Keep **Blender 5.3.1** sources strictly aligned with `assets-src/blender/CONTRACT.md`.

### Stage 3 — Blender Pre-Export QA Gate (Mandatory)
Before exporting any `.glb`, verify:
- [ ] Scale applied (`1, 1, 1`), real-world metres (`1 BU = 1 m`), grounded at `min Z = 0`, facing `-Y` in Blender.
- [ ] Naming follows `CONTRACT.md` (`char_`, `env_`, `prop_`, `veg_`, `mat_`, `arm_`).
- [ ] Triangle count, texture sizes, and material slots meet the 100-player web lobby budget.
- [ ] Preview rendered from **3 angles (Front / 3-4 / Back)** and visually inspected for silhouette, bevels, clipping, and color harmony.

### Stage 4 — GLB Export (Blender → Three.js)
- Export settings: glTF Binary (`.glb`), `+Y Up` enabled, apply modifiers, include normals & tangents (if normal-mapped), embed textures/palette, include Armature + NLA tracks for characters.
- Output path: `apps/web/public/assets/models/<asset_name>.glb`.
- **Coordinate note:** Three.js is **Y-up Right-Handed**, matching glTF natively (`Blender (x, y, z)` → `Three.js (x, z, -y)`). Do **not** apply legacy Babylon `-X` mirroring to new Three.js scenes.
- Combine with `threejs-blender-glb-pipeline` and `export-pipeline` for technical export edge cases (vertex-color alpha, custom normals, Draco compression).

### Stage 5 — Three.js / React Three Fiber Integration
Follow `threejs-react-three-fiber`, `threejs-fundamentals`, `threejs-lighting`, `threejs-materials`, and `threejs-performance`:
- **Grounding:** Place GLBs using measured `Box3` bounds (`y - box.min.y`), never hard-coded magic offsets.
- **Instancing & Performance (100-player target):** Use `InstancedMesh` for seats, trees, lamps, grass tufts, and repeated props; update transforms/animations inside `useFrame` refs (zero per-frame React `setState`).
- **Third-Person Capsule Controller (`three-mesh-bvh`):**
  - Build a static BVH collider for floors, ramps, stairs, walls, and railings.
  - Use a capsule sweep/push-out separating **ground support** (with generous step-up for stairs/ramps) from **horizontal wall sliding** so avatars never snag on stair seams or door frames.
  - Keep camera collision raycast smooth so third-person view never clips behind walls.
- **Coexistence Rule:** Never mix Babylon.js and Three.js in the same canvas. During migration, keep existing Babylon `/play` functional or cleanly replace module-by-module according to the milestone plan.

### Stage 6 — Automated Web Visual QA
Follow `threejs-headless-visual-verification` using installed `playwright-core` + local Chrome:
1. Run `pnpm --filter @ussh/web typecheck` and `pnpm build` (must exit 0).
2. Capture deterministic multi-angle screenshots:
   - Outdoor plaza & twin-wing roof facade (wide)
   - Open central entrance looking into main court
   - Indoor multi-purpose court & bleachers (`USSH` 3D sign)
   - Curved exterior stair & outdoor badminton courts
   - Character close-up (Front & 3/4, checking Pixar/Nintendo proportions & grounding)
3. Assert **zero** console errors, WebGL warnings, GLSL compile errors, or blank/white canvases.
4. Report screenshots + any remaining visual defect clearly before asking the user to review.
