---
name: ussh-realphoto-stylized-environment
description: >-
  Translates the 21 real USSH campus reference photos into cohesive, softly
  stylized Blender architecture, props, vegetation, and Three.js daylight
  lighting harmonized with Stylized Vietnamese Youth PBR characters.
  Activate whenever the user creates, edits, textures, lights, or verifies
  buildings, courts, bleachers, stairs, trees, grass, sky, or outdoor props.
---

# USSH Real-Photo → Clean Daylight Stylized PBR Environment Standard

Turns real photographs in `HinhanhgameUSSH/` into a bright, inviting, cohesive campus arena that belongs in the same world as our **Stylized Vietnamese Youth PBR (`5.5–6.2` heads)** student avatars.

## 1. Core Philosophy: Real Identity, Softened Craft

- **Keep Real Structure & Landmarks:** Preserve proportions, layout, and signature silhouettes from `HinhanhgameUSSH/`:
  - Twin-wing curved blue roof (`nhathidau-front1..3.jpg`), silver curved steel trusses (`santhidau-*.jpg`).
  - Open central entrance hallway (`WC Nam` / `WC Nữ`, side kiosk, NO blocking barrier wall).
  - Curved exterior concrete stair with blue support posts (`nhathidau-front1.jpg`).
  - 8-tier blue/red bleachers with 3D `USSH` sign (`khandai-1..3.jpg`).
  - Multi-purpose indoor court (blue play zone, green border, Futsal/Badminton/Basketball lines) + 2 outdoor badminton courts + outdoor fitness zone.
- **Harmonize With Stylized Youth Characters:** Simplify noisy real-world grime, soften harsh contrasts, round close-up corners with bevels, and add gentle color warmth so the campus matches our `1.63–1.69 m` (`5.5–6.2` head) student avatars cleanly.
- **Human-Scale Architecture Check:** Size doors (`~2.2 m`), handrails (`~1.0–1.1 m`), stairs, benches, and bleacher steps naturally against the `1.63–1.69 m` student bases.
- **Strictly Forbidden:** Raw un-beveled 90° hero boxes, PS1 flat low-poly retro aesthetics, Ghibli sakura/bamboo/rice paddies, moody dark horror fog, or heavy anime split-tone color grades.

## 2. Geometry & Bevel Standards

| Element | Rule |
|---|---|
| Close-up architecture (stairs, rails, walls, pillars, `USSH` letters) | Bevel `0.02 – 0.06 m` (1–2 segments + weighted/smooth normals) |
| Furniture & props (benches, seats, kiosks, goals, hoops) | Rounded edges, chunky friendly silhouettes (`0.015 – 0.04 m` bevel) |
| Large structural spans (roof shell, distant backdrop blocks) | Clean smooth curves; avoid wasteful micro-bevels |
| Distant horizon ring | Stylized campus tree line + low-tier softened building silhouettes to avoid an abrupt "floating slab" horizon |

## 3. Master Harmonized Color Palette

| Surface | Harmonized Hex | Roughness | Metallic | Usage |
|---|---|---|---|---|
| USSH Roof & Blue Trim | `#2B74C7` | `0.42 – 0.52` | `0.15` | Twin curved roof, blue accents |
| Facade Teal Wall | `#46B3D6` | `0.62 – 0.72` | `0.0` | Exterior/interior mid-wall bands |
| Facade Ice Band | `#BDE6F2` | `0.68 – 0.75` | `0.0` | Upper interior/exterior accent |
| Warm Concrete Cream | `#EFECE6` | `0.78 – 0.88` | `0.0` | Plazas, stairs, columns, louvers |
| Warm Brick Walkway | `#D87D56` | `0.72 – 0.82` | `0.0` | Outdoor tiled approach walkway |
| Bleacher Red | `#C94B4B` | `0.48 – 0.58` | `0.0` | Center VIP seats & `USSH` 3D sign |
| Indoor Court Blue | `#2A72B8` | `0.36 – 0.44` | `0.0` | Main indoor court surface (soft sheen) |
| Court Border / Outdoor Green | `#4FA36A` | `0.45 – 0.55` | `0.0` | Court apron & outdoor courts |
| Campus Lawn Grass | `#6BB863` | `0.85 – 0.92` | `0.0` | Soft lively daylight campus grass |
| Tree Canopy Green | `#4E9A54` – `#78C465` | `0.78 – 0.88` | `0.0` | Broad-leaf Vietnamese campus trees |
| Daylight Shadow Fill | `#7A8FB8` | — | — | Cool-tinted sky shadow fill (never black/grey) |

> Avoid pure `#FFFFFF` on large sunlit walls/floors (caps around `#F0EFEA` so bloom never blows out into white blobs).

## 4. Textures & PBR Discipline

- Never ship diffuse-only shiny plastic surfaces for close-up ground/courts. Pair stylized albedo with subtle procedural **Roughness** (and gentle **Normal/AO** where seen close up).
- Repeat large modular materials via shared **palette/trim atlases** and `InstancedMesh` (e.g., stadium seats, campus lamps, trees, grass tufts) to keep draw calls low for a 100-player lobby.

## 5. Vietnamese Campus Vegetation (No Ghibli Drift)

- **Trees:** Broad tropical/campus canopies built from soft overlapping rounded clusters with blended/spherical vertex normals so sunlight rolls smoothly across the crown (no faceted spheres or sparse sticks).
- **Shrubs & Lawn:** Compact rounded campus hedges, tidy flower beds with warm/cheerful accents, and instanced low-height stylized grass blades near walkway edges.
- **Keep Context Accurate:** Do **not** add sakura cherry blossoms, bamboo groves, torii gates, or flooded rice paddies.

## 6. Three.js Daylight Lighting & Post-Processing Stack

1. **Key Sun (`DirectionalLight`):** Warm daylight (`#FFF3DC`), crisp soft PCF shadows covering the active campus zone. Register **all** architecture, trees, benches, props, and characters as shadow casters (`castShadow = true`).
2. **Sky Fill, Clouds & IBL:** Use `@react-three/drei` (`<Sky>`, `<Clouds>`) or a clean custom daylight gradient dome via `threejs-shaders` (do **not** drift into Ghibli/anime palettes), paired with a blurred sky `<Environment>` IBL + `HemisphereLight` (sky `#CFE8FF`, ground `#94B57A`) so outdoor shadows carry a clean `#7A8FB8` cool-pastel tint instead of dark grey.
3. **Indoor Arena Balance:** Cool bright skylight fill + soft emissive court ceiling lamps so interior matches *Nintendo Switch Sports* clarity.
4. **Post-Processing:** Keep clean and natural:
   - `ACESFilmicToneMapping` (renderer/output pass).
   - Gentle `Bloom` with high linear threshold (`>= 1.05`) so only skylights/sun glints glow softly.
   - Light `N8AO` / half-res `GTAO` or `<ContactShadows>` at feet/props for strong grounding.
   - Anti-aliasing (`SMAA` after tone mapping or MSAA). **No** heavy anime teal/orange film grading.

## 7. Verification Checklist

- [ ] Matches silhouette & layout of `HinhanhgameUSSH/` photos at wide front/interior/bleacher angles.
- [ ] Zero un-beveled harsh 90° boxes in hero/eye-level views.
- [ ] Every building, tree, prop, and avatar casts shadows and sits grounded (no floating).
- [ ] Outdoor shadows read softly cool (`#7A8FB8`), interior looks bright and readable.
- [ ] Characters (`5.5–6.2` head Stylized Vietnamese Youth PBR) stand out clearly against the blue/green courts and red/blue bleachers, with accurate human-scale proportions at doors, stairs, and benches.
