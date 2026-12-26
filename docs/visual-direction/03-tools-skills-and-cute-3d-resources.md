# Đánh giá 3 Kho Công cụ/Skill & Đề xuất Nguồn Tham chiếu Phong cách 3D Dễ Thương

Tài liệu này rà soát 3 repo bạn đã gửi, đồng thời tổng hợp danh sách **đã xác minh** các repo shader, agent skill, thư viện và kho asset CC0 phù hợp với phong cách **game 3D dễ thương / cozy / stylized** để bạn tự kiểm tra.

---

## Phần 1: Đánh giá 3 repo bạn đề xuất

### 1. `arjun988/blender-skills`
- **Link:** https://github.com/arjun988/blender-skills
- **Nội dung:** Bộ **94 skill chuyên biệt cho Blender** kèm bộ điều phối `blender-director` (giấy phép MIT), thiết kế để phối hợp với AI agent & `blender-mcp` xuyên suốt pipeline: modeling, UV unwrapping, PBR material, rigging, animation, baking, QA, low-poly/stylized và xuất file cho game engine.
- **Mức độ phù hợp:** **Rất nên dùng (nhưng phải chọn lọc).**
- **Lưu ý triển khai:** Dự án đã có sẵn pipeline Blender 5.x (`assets-src/blender/build_arena_assets.py`). Tuy nhiên **không nên copy tràn cả 94 skill** vào `.agents/skills/` vì sẽ làm loãng danh sách skill và tốn context không cần thiết. Chỉ nên chọn lọc **8–12 skill đúng trọng tâm**: modeling stylized/low-poly, kiến trúc môi trường, UV/texture atlas, baking AO, rigging/animation nhân vật và export glTF tối ưu cho web.

### 2. `openai/skills` – `screenshot`
- **Link:** https://github.com/openai/skills/tree/main/skills/.curated/screenshot
- **Nội dung:** Skill chụp ảnh màn hình desktop, cửa sổ ứng dụng hoặc vùng pixel đa nền tảng (trên Windows dùng PowerShell `take_screenshot.ps1`) phục vụ debug thị giác.
- **Mức độ phù hợp:** **Hữu ích có điều kiện.**
- **So sánh thực tế với quy trình của dự án:**
  - Khi kiểm tra **web game tại `localhost:3000/play`**: nên ưu tiên trình duyệt tự động (Antigravity **Browser Subagent / Chrome DevTools** hoặc Playwright) hơn chụp màn hình OS, vì cách đó lấy đúng viewport trình duyệt, không bị cửa sổ khác che và đọc luôn được lỗi console/WebGL/FPS.
  - Khi nào `screenshot` phát huy giá trị: khi cần AI nhìn trực tiếp giao diện **Blender GUI** hoặc các cửa sổ ứng dụng desktop khác ngoài trình duyệt.

### 3. `xingkongliang/skills-manager`
- **Link:** https://github.com/xingkongliang/skills-manager
- **Nội dung:** Ứng dụng desktop (Tauri) + CLI Rust giúp gom, gắn tag, tạo preset, sao lưu Git và đồng bộ AI skill sang hơn 50 công cụ lập trình (Claude Code, Cursor, Codex, Gemini CLI, ...).
- **Mức độ phù hợp:** **Tùy chọn cá nhân (chưa bắt buộc cho dự án).**
- **Lưu ý:** Trong repo `USSH-Game`, skill đang được quản lý trực tiếp theo dự án bằng `.agents/skills/` + `skills-lock.json` (hiện có `colyseus`), giúp đồng bộ qua Git rất gọn. Bạn chỉ cần cài `skills-manager` nếu cá nhân bạn dùng rất nhiều skill và muốn đồng bộ chung giữa nhiều IDE hoặc nhiều máy tính.

---

## Phần 2: Đề xuất nguồn tham chiếu cho phong cách game 3D dễ thương (Cute / Cozy / Stylized)

### 2.1. Agent Skills cho 3D & Thế giới Stylized

| Repo / Nguồn | Điểm nổi bật & Công dụng cho USSH-Game |
|---|---|
| [nicksonthc/ghibli-threejs](https://github.com/nicksonthc/ghibli-threejs) | Bộ agent skill và module xây dựng thế giới 3D vẽ tay phong cách Ghibli bằng Three.js: tán cây toon dùng *spherical puff normals*, bầu trời painterly, nước stylized và chu kỳ ngày/đêm. |
| [CloudAI-X/threejs-skills](https://github.com/CloudAI-X/threejs-skills) | Bộ skill Three.js hiện đại (r188, React Three Fiber, WebGPU/TSL) chia nhỏ theo mảng: `lighting`, `materials`, `postprocessing`, `loaders`, `animation` — tránh AI viết API cũ. |
| [Curiosity-Ai-BV/Babylonjs-Skill](https://github.com/Curiosity-Ai-BV/Babylonjs-Skill) | Skill cộng đồng cho Babylon.js (tham khảo nếu quyết định giữ **Phương án A**). |

### 2.2. Shader & Hiệu ứng Môi trường Dễ thương / Ghibli (Three.js)

| Repo / Nguồn | Điểm nổi bật & Công dụng cho USSH-Game |
|---|---|
| [craftzdog/ghibli-style-shader](https://github.com/craftzdog/ghibli-style-shader) | Ví dụ kinh điển bằng Three.js & R3F về shader cây/tán lá kiểu Studio Ghibli với gradient color ramp và ánh sáng mềm. |
| [Steve245270533/three-stylized](https://github.com/Steve245270533/three-stylized) | Cảnh đồng cỏ cozy tự chứa: cỏ instanced lay gió, hoa dại ngẫu nhiên có kiểm soát, bóng đổ tính theo từng nhánh cỏ để không bị vệt cắt thô. |
| [James-Smyth/three-grass-demo](https://github.com/James-Smyth/three-grass-demo) | Cỏ stylized tối ưu 5 đỉnh/nhánh đung đưa bằng vertex shader (phong cách *Zelda: Breath of the Wild*), rất nhẹ cho trình duyệt. |
| [fromtheghost/ghibli-grass](https://github.com/fromtheghost/ghibli-grass) | Demo gọn nhẹ về shader thảm cỏ nét mềm Ghibli trong Three.js. |

### 2.3. Shader & Hệ thống Nhân vật Dễ thương / Anime / Chibi

| Repo / Nguồn | Điểm nổi bật & Công dụng cho USSH-Game |
|---|---|
| [mochiya-labs/three-liltoon](https://github.com/mochiya-labs/three-liltoon) | Bản port `lilToon` (rất nổi tiếng bên Unity/VRChat) sang WebGL2/Three.js: hỗ trợ đường viền (outline), rim light, matcap và đổ bóng mềm cho model GLB/VRM dễ thương. |
| [ZaneAtega/Three-js-Anime-Shader](https://github.com/ZaneAtega/Three-js-Anime-Shader) | Shader nhân vật anime/cute trên Three.js + GLSL có face shadow mapping, outline giãn cạnh và rim light. |
| [buggzeth/three-js-toon-shader](https://github.com/buggzeth/three-js-toon-shader) | Cel-shading bằng gradient map kèm phát hiện viền (edge detection) hậu kỳ, dùng được cho cả Vanilla Three.js và R3F. |
| [pixiv/three-vrm](https://github.com/pixiv/three-vrm) | Thư viện `@pixiv/three-vrm` tải avatar VRM dễ thương: có sẵn spring bone (tóc/áo bay mềm khi chạy nhảy) và blendshape biểu cảm khuôn mặt (chớp mắt, cười, cổ vũ). |

### 2.4. Bộ Thư viện Cốt lõi cho Scene Đẹp trên Three.js

| Repo / Nguồn | Vai trò |
|---|---|
| [pmndrs/react-three-fiber](https://github.com/pmndrs/react-three-fiber) | Bộ renderer Three.js tích hợp chặt với React 19 / Next.js. |
| [pmndrs/drei](https://github.com/pmndrs/drei) | Tập hợp helper dựng scene nhanh: `ContactShadows`, `SoftShadows`, `Environment`, `Sky`, `Clouds`, `Outlines`, `Sparkles`, `MeshReflectorMaterial`. |
| [pmndrs/postprocessing](https://github.com/pmndrs/postprocessing) | Hậu kỳ hiệu năng cao: Bloom dịu, ToneMapping, Vignette, AO/N8AO. |
| [gkjohnson/three-mesh-bvh](https://github.com/gkjohnson/three-mesh-bvh) | Tăng tốc raycast & kiểm tra va chạm tam giác cho bộ điều khiển góc nhìn thứ ba trong Three.js (tương đương/nhanh hơn `moveWithCollisions`). |

### 2.5. Kho Asset 3D Stylized / Low-Poly Dễ thương (CC0 – Có thể tham khảo & dùng ngay)

| Nguồn | Đặc điểm & Giấy phép |
|---|---|
| **KayKit** ([GitHub](https://github.com/KayKit-Game-Assets) · [itch.io](https://kaylousberg.itch.io/)) | Chuẩn vàng về nhân vật, rig, hoạt ảnh và prop modular dễ thương, dùng chung gradient texture atlas cực nhẹ cho web. Giấy phép **CC0**. |
| **Quaternius** ([quaternius.com](https://quaternius.com/)) | Kho lớn nhân vật có rig + animation, cây cối, công trình modular và prop stylized sạch sẽ. Giấy phép **CC0**. |
| **Kenney** ([kenney.nl](https://kenney.nl/)) | Rất nhiều bộ kit đồng bộ (nhân vật mini, thiên nhiên, đồ thể thao, UI icon cozy). Giấy phép **CC0**. |
| **Poly Pizza** ([poly.pizza](https://poly.pizza/)) | Công cụ tìm kiếm prop low-poly lẻ (cần lọc kỹ giấy phép **CC0** trước khi đưa vào dự án). |
| [SkywolfGameStudios/CC0Tree](https://github.com/SkywolfGameStudios/CC0Tree) | Repo GitHub tổng hợp asset cây cối & môi trường low-poly nhẹ. Giấy phép **CC0**. |

### 2.6. Game Tham chiếu Thẩm mỹ (Art Direction Benchmarks)

Dùng làm chuẩn đối chiếu khi chốt màu sắc, ánh sáng, độ bo khối và tỷ lệ nhân vật:
- **Nintendo Switch Sports:** Nhà thi đấu thể thao sáng sạch, màu xanh – trắng hiện đại, nhân vật đáng yêu dễ nhận diện.
- **Animal Crossing: New Horizons:** Bảng màu ấm áp dễ chịu, mọi cạnh khối đều bo tròn mềm mại, bóng đổ nhuộm xanh nhẹ ban ngày.
- **Heartopia / Eggy Party:** Không khí sảnh xã hội nhiều người chơi (social hub) đông vui, avatar dễ thương và biểu cảm sinh động.
- **A Short Hike / Lil Gator Game:** Phong cách low-poly nhẹ cấu hình nhưng giàu cảm xúc nhờ phối màu và ánh sáng khéo.

---

## Phần 3: Lộ trình đề xuất sau khi bạn xem xong các nguồn

1. **Bước 1 – Chốt chuẩn thẩm mỹ & ảnh mẫu (Moodboard):** Chọn 1–2 game/repo ở Phần 2 làm chuẩn ánh sáng, cây cỏ và tỷ lệ nhân vật.
2. **Bước 2 – Chốt phương án Engine (`A` / `B` / `C`):** Theo bảng so sánh ở [02-engine-evaluation-threejs-vs-babylonjs.md](./02-engine-evaluation-threejs-vs-babylonjs.md) (khuyến nghị cân nhắc **Phương án C: `/preview-three`** nếu muốn xem thực tế trước khi bỏ code cũ).
3. **Bước 3 – Nạp skill có chọn lọc:** Cài các skill đã chốt vào `.agents/skills/` (cập nhật qua `skills-lock.json` để dễ quản lý phiên bản).
4. **Bước 4 – Dựng thử lát cắt thị giác đầu tiên:** Chỉ nâng cấp **1 góc khuôn viên + mặt tiền + 1 nhân vật mẫu**, chụp kiểm tra bằng Chrome DevTools để duyệt chất lượng ánh sáng/vật liệu trước khi nhân rộng ra toàn bộ nhà thi đấu.
