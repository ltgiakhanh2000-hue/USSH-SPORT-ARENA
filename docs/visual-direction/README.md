# Định hướng Thị giác & Đánh giá Công nghệ 3D – USSH Virtual Sports Arena

**Ngày cập nhật:** 27/12/2026  
**Trạng thái:** Đã chuẩn hóa **Art Bible v2.0** (`always_on` rule), tinh gọn **`21` skill** sạch xung đột (`3` skill dự án + `18` skill kỹ thuật), hoàn thiện **2 nhân vật gốc không tóc (`5.5–6.2` đầu)** + **9 kiểu tóc đen modular (`hair_socket`)**, bật **Blender Lab MCP** và cài bộ gói **Three.js + R3F** trong `@ussh/web`.  
**Thư mục:** `docs/visual-direction/`

---

## Tóm tắt điều hành (Executive Summary)

- **Nguyên nhân xung đột trước đó:** 32 skill cũ kéo AI về 6 art style đánh nhau trực tiếp (`PS1 low-poly`, `SD chibi 1:2`, `AAA realistic 7.5 đầu`, `anime cel-shading`, `Ghibli sakura/bóng nâu`, `Unreal naming`). Đã dọn **10 skill gây xung đột** và thiết lập 1 luật chủ (`always_on`) tại [art-direction-and-workflow.md](../../.agents/rules/art-direction-and-workflow.md).
- **Art Direction đã chốt (v2.0):**
  - **Nhân vật:** **Stylized Vietnamese Youth PBR** — tỷ lệ **`5.5–6.2` đầu** (`1.685 m` Nam / `1.633 m` Nữ), mặt sinh viên Việt Nam trẻ trung, áo buông ngoài quần + cả nam/nữ mặc quần dài thể dục, logo VNU-HCM thật, **1 Armature 23 xương** `arm_student`, đầu trơn `_hairless` + **9 kiểu tóc đen modular có hõm (`hair_socket`)**.
  - **Môi trường:** **Real-Photo USSH → Clean Daylight Stylized PBR** — giữ nhận diện thực tế từ 21 ảnh `HinhanhgameUSSH/`, bevel cạnh mềm, bảng màu làm dịu, bóng đổ xanh tím dịu `#7A8FB8`.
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
   *Bản thiết kế Giai đoạn 0 (26/12/2026): lịch sử dọn 10 skill đầu tiên, plugin Blender MCP, gói Three.js và lộ trình migrate.*
5. [05-artstyle-analysis-and-character-pipeline-v2.md](./05-artstyle-analysis-and-character-pipeline-v2.md)  
   *Art Bible v2.0 (27/12/2026): Phân tích lý do chuyển dịch v1 → v2, thông số nhân vật đo đạc thực tế (`5.5–6.2` đầu + `hair_socket`), kiểm định tinh gọn `25 → 21` skill và playbook tối ưu luồng Agent.*
6. [06-anime-hair-style-and-agent-guide.md](./06-anime-hair-style-and-agent-guide.md)  
   *Hướng dẫn tạo tóc anime v3 (lịch sử trước khi thống nhất sang chuẩn Pixar Sculpted Velvet Hair).*
7. [07-unified-pixar-hair-design-bible.md](./07-unified-pixar-hair-design-bible.md)  
   ***Chuẩn hiện hành (Unified Pixar Hair Bible v4.0 – 01/01/2027):** Tổng hợp toàn bộ phong cách **Stylized Pixar Sculpted Velvet Hair**, giải phẫu sọ/tai đo đạc Nam & Nữ (`POSE` mode), 8 quy tắc thiết kế cốt lõi, bảng DO/DON'T, danh mục 12 GLB sản xuất và quy trình lặp 2 tốc độ.*
