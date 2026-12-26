# Bản thiết kế Giai đoạn 0: Chuẩn hóa Three.js & Bộ Skill (Cập nhật lên Art Bible v2.0)

> **Lưu ý cập nhật (27/12/2026):** Tài liệu này ghi nhận mốc **Giai đoạn 0 (26/12/2026)**. Chuẩn mỹ thuật nhân vật, danh mục skill hiện hành (**21 skill**) và quy trình tối ưu luồng Agent mới nhất đã chuyển sang [05-artstyle-analysis-and-character-pipeline-v2.md](./05-artstyle-analysis-and-character-pipeline-v2.md).

**Ngày cập nhật:** 27/12/2026  
**Trạng thái:** Đã chuẩn hóa **Art Bible v2.0 (`always_on` rule)**, tinh gọn còn **`21` skill sạch xung đột**, hoàn thiện **2 nhân vật `_hairless` + 9 kiểu tóc đen modular (`05fe0b5`)**, bật plugin **Blender Lab MCP**, và **cài đặt bộ gói Three.js / R3F** vào `apps/web/package.json`. Route `/play` vẫn chạy Babylon.js 9 cho tới khi bắt đầu Giai đoạn 1.

---

## 1. Tổng quan Quyết định Đã chốt

| Hạng mục | Quyết định hiện hành | Trạng thái |
|---|---|---|
| **Art Style — Nhân vật** | **Stylized Vietnamese Youth PBR** — tỷ lệ **5.5–6.2 đầu** (đo thực tế: Nam `1.685 m` / `5.84` đầu, Nữ `1.633 m` / `5.99` đầu), **Base-Mesh-First**, **1 Armature 23 xương**, đầu trơn `_hairless` + **9 kiểu tóc đen modular (`hair_socket`)** *(thay thế Pixar Luca v1)* | Đã khóa trong [art-direction-and-workflow.md](../../.agents/rules/art-direction-and-workflow.md) & [ussh-stylized-character](../../.agents/skills/ussh-stylized-character/SKILL.md) |
| **Art Style — Môi trường** | **Real-Photo USSH → Clean Daylight Stylized PBR** — giữ kiến trúc thật từ 21 ảnh `HinhanhgameUSSH/`, bevel mềm `0.02–0.06 m`, bảng màu làm dịu, bóng đổ ngoài trời xanh tím `#7A8FB8` | Đã khóa trong [ussh-realphoto-stylized-environment](../../.agents/skills/ussh-realphoto-stylized-environment/SKILL.md) |
| **3D Engine Web** | **Three.js + `@react-three/fiber` (v9) + `@react-three/drei` (v10) + `postprocessing` + `@react-three/postprocessing` + `three-mesh-bvh`** | **Đã cài vào `@ussh/web`** (giữ tạm Babylon.js 9 cho `/play` tới khi migrate Giai đoạn 1) |
| **Quy trình Blender** | **Hybrid:** Plugin chính thức **Blender Lab MCP** (tinh chỉnh & xem viewport trực quan) + Python script headless tái lập | Đã cài plugin **Blender**; hợp đồng kỹ thuật tại [CONTRACT.md](../../assets-src/blender/CONTRACT.md) |
| **Kiểm chứng thị giác Web** | `threejs-headless-visual-verification` + `playwright-core 1.66.1` + Chrome cục bộ | Đã cài sẵn |
| **Chính sách Git** | Tuyệt đối không tự ý `git add`/`commit`/`push`/`tag` khi chưa có lệnh rõ ràng trong lượt hiện tại | Đã siết chặt tại [git-commit-policy.md](../../.agents/rules/git-commit-policy.md) |

---

## 2. Kết quả Kiểm định & Tái cấu trúc Bộ Skill (`.agents/skills/`)

Tổng số skill đang hoạt động (sau đợt kiểm định v2.0 ngày 27/12/2026): **`21` skill** (`18` skill kỹ thuật cộng đồng trong [skills-lock.json](../../skills-lock.json) + `3` Project Skill chuyên biệt cho USSH). Chi tiết đầy đủ lý do gỡ thêm 4 skill và Scope Guard xem tại [05-artstyle-analysis-and-character-pipeline-v2.md](./05-artstyle-analysis-and-character-pipeline-v2.md).

### 2.1. Đã gỡ bỏ **10 skill gây xung đột Art Style / góc nhìn**
| Nhóm | Skill đã gỡ | Lý do |
|---|---|---|
| Blender Style xung đột (6) | `lowpoly-style`, `chibi-style`, `stylized-style`, `character-artist`, `cozy-wholesome-mood`, `genre-racing-sports` | Kéo AI về PS1 flat low-poly, SD chibi 1:2, AAA realistic 7.5–8 đầu, anime/hand-painted hoặc mô tả quá chung chung |
| Three.js Anime/Ghibli & sai góc nhìn (4) | `threejs-ghibli-toon-shading`, `threejs-postprocessing-anime-grade`, `threejs-procedural-vegetation`, `threejs-first-person-bvh-walk` | Ép cel-shading/màu anime/sakura/tre/ruộng lúa Ghibli và controller First-Person (không khớp Third-Person) |

### 2.2. Đã tự biên soạn **3 Project Skill USSH** (Ưu tiên cao nhất sau Art Bible Rule)
| Skill | Vai trò |
|---|---|
| `ussh-stylized-character` *(thay thế `ussh-pixar-nintendo-character`)* | Bảng tỷ lệ thực tế `5.5–6.2` đầu, Base-Mesh-First, đồng phục áo buông + quần dài nam/nữ + logo VNU-HCM thật, `hair_socket` + tóc đen modular có hõm, `arm_student` 23 xương + 4 shape keys, QA 5–6 góc |
| `ussh-realphoto-stylized-environment` | Chuyển đổi 21 ảnh `HinhanhgameUSSH/` → bảng màu hòa sắc, tiêu chuẩn bevel, cây khuôn viên Việt Nam bo tròn mềm, lighting ban ngày & post-processing sạch |
| `ussh-design-qa-workflow` | Điều phối 6 giai đoạn từ Brief/Contract → Hybrid Blender MCP/Python → QA 3 góc → GLB Y-up → Three.js/R3F + Third-Person BVH → Playwright Visual QA |

### 2.3. Giữ lại **18 skill kỹ thuật thuần** (đã gỡ thêm 4 skill ở v2.0)
- **Backend (1):** `colyseus`.
- **Three.js Core từ `CloudAI-X/threejs-skills` (10):** `threejs-fundamentals`, `threejs-react-three-fiber`, `threejs-lighting`, `threejs-materials`, `threejs-textures`, `threejs-loaders`, `threejs-animation`, `threejs-shaders`, `threejs-postprocessing`, `threejs-performance`.
- **Pipeline, Ánh sáng & QA từ `nicksonthc/ghibli-threejs` (4):** `threejs-blender-glb-pipeline` *(Scope Guard)*, `threejs-headless-visual-verification`, `threejs-webgl-performance-profiling`, `threejs-day-cycle-lighting`. *(Đã gỡ `threejs-ghibli-sky-clouds` ở v2.0.)*
- **Blender Kỹ thuật từ `arjun988/blender-skills` (3):** `rigging`, `animation`, `vegetation-artist` *(tất cả đều có Scope Guard; đã gỡ `environment-artist`, `asset-optimization`, `export-pipeline` ở v2.0).*

---

## 3. Chiến lược Asset & Rigging (Không phình Repo)

1. **Hợp đồng kỹ thuật duy nhất:** Mọi asset bám [assets-src/blender/CONTRACT.md](../../assets-src/blender/CONTRACT.md) (`1 unit = 1 m`, `Z-up / Front -Y` → glTF `Y-up / Front +Z`, không lật `-X`, không dùng tiền tố Unreal).
2. **Xương & Animation:** Ưu tiên **Blender Rigify** hoặc bộ khung humanoid chuẩn tương thích **Quaternius Universal Animation Library (CC0)** / **Mixamo** retargeting. Không xoay node mesh rời rạc.
3. **Tải lẻ theo nhu cầu (On-Demand):** Khi cần prop lẻ từ Poly Pizza (lọc **CC0**), chuẩn hóa bevel + palette atlas trong Blender trước khi xuất `.glb` vào `apps/web/public/assets/models/`.

---

## 4. Lộ trình Chuyển đổi Sang Three.js

| Giai đoạn | Hạng mục chính | Kết quả nghiệm thu |
|---|---|---|
| **Giai đoạn 0 (Hoàn tất)** | Dọn skill xung đột (còn 21 skill sạch), chốt Art Bible v2.0 + 3 skill USSH + `CONTRACT.md`, cài plugin Blender MCP, cài gói NPM Three.js/R3F, đồng bộ docs | `typecheck` & `build` xanh, 21 skill sạch xung đột |
| **Giai đoạn 1 — Foundation & Visual Slice** | Dựng scene lõi R3F + ánh sáng ban ngày kiểu Nintendo, IBL bầu trời, bóng nhuộm `#7A8FB8`, bloom dịu + AA, vòng cây chân trời, nạp lại `.glb` theo trục `Y-up Right-Handed` | `/play` hiển thị nền Three.js sạch sáng, tiếp đất chuẩn |
| **Giai đoạn 2 — Camera, Controller & Multiplayer** | Camera Third-person, di chuyển WASD + leo cầu thang/ramp bằng `three-mesh-bvh`, giữ nguyên `[E]`, `[M]`, `[Q]`, `[U]` và kết nối Colyseus 0.18 | Di chuyển mượt không kẹt mép, đồng bộ server OK |
| **Giai đoạn 3 — Tích hợp Nhân vật Stylized Youth PBR & Cảnh vật** | Tích hợp 2 nhân vật `_hairless.glb` (`5.5–6.2` đầu, `arm_student` 23 xương) + gắn động 9 kiểu tóc đen qua `hair_socket`, bổ sung animation clips & nâng cấp bevel/roughness cho kiến trúc | Đạt chuẩn Art Bible v2.0 đồng nhất |
| **Giai đoạn 4 — Automated Visual QA** | Script chụp đa góc bằng `playwright-core` + `threejs-headless-visual-verification` sau mỗi đợt chỉnh sửa | Zero lỗi console/shader, FPS ổn định |
