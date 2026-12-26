# Định hướng Thị giác & Đánh giá Công nghệ 3D – USSH Virtual Sports Arena

**Ngày cập nhật:** 26/12/2026  
**Trạng thái:** Đã chuẩn hóa Art Bible (`always_on` rule), tinh gọn **25 skill** đồng nhất, cài plugin **Blender Lab MCP** và cài đặt bộ gói **Three.js + R3F** trong `@ussh/web`.  
**Thư mục:** `docs/visual-direction/`

---

## Tóm tắt điều hành (Executive Summary)

- **Nguyên nhân xung đột trước đó:** 32 skill cũ kéo AI về 6 art style đánh nhau trực tiếp (`PS1 low-poly`, `SD chibi 1:2`, `AAA realistic 7.5 đầu`, `anime cel-shading`, `Ghibli sakura/bóng nâu`, `Unreal naming`). Đã dọn **10 skill gây xung đột** và thiết lập 1 luật chủ (`always_on`) tại [art-direction-and-workflow.md](../../.agents/rules/art-direction-and-workflow.md).
- **Art Direction đã chốt:**
  - **Nhân vật:** **Pixar *Luca* × *Nintendo Switch Sports*** — tỷ lệ `4.2–4.6` đầu (`~1.68 m`), **Soft Stylized PBR**, 1 Armature chuẩn, tách material slot rõ ràng cho 3 đồng phục VNU-HCM/USSH.
  - **Môi trường:** **Real-Photo USSH → Pixar/Nintendo Harmonization** — giữ nhận diện thực tế từ 21 ảnh `HinhanhgameUSSH/`, bevel cạnh mềm, bảng màu làm dịu, bóng đổ xanh tím dịu `#7A8FB8`.
- **Workflow Blender & Three.js:**
  - **Blender 5.3.1 Hybrid:** Plugin chính thức **Blender Lab MCP** (tinh chỉnh & quan sát trực quan viewport) + script Python tái lập theo [CONTRACT.md](../../assets-src/blender/CONTRACT.md).
  - **Three.js Stack:** Đã cài `three`, `@react-three/fiber`, `@react-three/drei`, `postprocessing`, `@react-three/postprocessing`, `three-mesh-bvh` vào `@ussh/web` (route `/play` hiện vẫn chạy prototype Babylon.js 9 cho tới khi migrate Giai đoạn 1).

---

## Mục lục tài liệu

1. [01-visual-audit-and-art-pillars.md](./01-visual-audit-and-art-pillars.md)  
   *Chẩn đoán nguyên nhân gốc từ code Babylon.js cũ (`createArenaScene.ts`, `createCourtTextures.ts`, `createPackAvatar.ts`).*
2. [02-engine-evaluation-threejs-vs-babylonjs.md](./02-engine-evaluation-threejs-vs-babylonjs.md)  
   *Đánh giá Three.js vs Babylon.js và chi phí chuyển đổi.*
3. [03-tools-skills-and-cute-3d-resources.md](./03-tools-skills-and-cute-3d-resources.md)  
   *Tham khảo công cụ, shader và kho asset CC0.*
4. [04-threejs-migration-and-skills-blueprint.md](./04-threejs-migration-and-skills-blueprint.md)  
   *Bản thiết kế chuẩn hóa hiện hành: Art Bible Pixar/Nintendo, danh mục 25 skill sạch xung đột, plugin Blender MCP, gói Three.js đã cài và lộ trình migrate.*
