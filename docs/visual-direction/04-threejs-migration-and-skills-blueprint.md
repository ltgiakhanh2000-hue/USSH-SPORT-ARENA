# Bản thiết kế Tổng hợp: Chuyển đổi Three.js, Bộ Skill Đã cài & Định hướng Thẩm mỹ Nintendo / Animal Crossing

**Ngày lập:** 26/12/2026  
**Trạng thái:** Đã chốt định hướng & hoàn tất cài đặt bộ **31 Agent Skills mới** (tổng **32 skill** trong `.agents/skills/`) + **`playwright-core 1.66.1`**. Chưa viết lại mã nguồn `apps/web/src/game/`.  
**Tài liệu này gom toàn bộ quyết định và giải trình của bạn vào một file duy nhất.**

---

## 1. Tổng quan Quyết định Đã chốt (Executive Decisions)

| Hạng mục | Quyết định đã chốt | Trạng thái |
|---|---|---|
| **3D Engine** | Chuyển `@ussh/web` sang **Three.js + React Three Fiber (R3F v9) + `@react-three/drei` (v10) + `postprocessing` + `three-mesh-bvh`** | Đã chốt (chưa migrate code trong lượt này). Giữ nguyên 100% `apps/server` (Colyseus 0.18 + PostgreSQL), `packages/shared` và 14 file `.glb`/`.blend`. |
| **Chuẩn thẩm mỹ (Art Direction)** | **Nintendo Switch Sports × Animal Crossing: New Horizons** | Sáng rực ban ngày ấm áp, hình khối bo tròn thân thiện (bevel/chunky silhouettes), bảng màu tươi dịu (USSH blue `#1E6BC2` + xanh ngọc + kem bê tông + đỏ khán đài), bóng đổ nhuộm xanh tím nhạt thay vì đen xám, nhân vật Semi-Chibi biểu cảm có rim light ấm. |
| **Skill Blender (`arjun988/blender-skills`)** | Cài chọn lọc **12 / 94 skill** | Đã cài xong vào `.agents/skills/` & ghi nhận trong `skills-lock.json`. |
| **Skill Three.js & Stylized** | Cài chọn lọc từ **`nicksonthc/ghibli-threejs` (9 / 32)** và **`CloudAI-X/threejs-skills` (10 / 18)** | Đã cài xong vào `.agents/skills/` & ghi nhận trong `skills-lock.json`. |
| **Công cụ soi lỗi thị giác** | Dùng **`threejs-headless-visual-verification` + `playwright-core` + Chrome cục bộ**; **không cài** `openai/skills` (`screenshot`) | Đã cài `playwright-core 1.66.1` ở root `devDependencies` (tận dụng sẵn `C:\Program Files\Google\Chrome\Application\chrome.exe`, không tải thêm Chromium ~300 MB). |
| **Quản lý skill (`xingkongliang/skills-manager`)** | **Bỏ qua** | Tiếp tục dùng `.agents/skills/` + `skills-lock.json` (`npx skills`) theo đúng cấu trúc repo. |
| **Tài nguyên 3D (`Quaternius` + `Poly Pizza`)** | **Template-First & On-Demand** (chỉ lấy mẫu/xương/prop lẻ thật sự dùng) | Không tải hàng loạt asset nặng vào Git. |

---

## 2. Giải trình Chi tiết Bộ Skill Đã cài vào `.agents/skills/`

Tổng cộng: **32 skill** (1 skill `colyseus` có sẵn + **31 skill mới** cài qua `npx skills add -p -a antigravity`). Toàn bộ được theo dõi trong [skills-lock.json](../../skills-lock.json).

| Nguồn Repo | Đã cài / Tổng | Trạng thái |
|---|---|---|
| `colyseus/skill` *(có sẵn)* | 1 | Đang hoạt động |
| [nicksonthc/ghibli-threejs](https://github.com/nicksonthc/ghibli-threejs) | **9 / 32** | Đã cài (`EXIT=0`) |
| [CloudAI-X/threejs-skills](https://github.com/CloudAI-X/threejs-skills) | **10 / 18** | Đã cài (`EXIT=0`) |
| [arjun988/blender-skills](https://github.com/arjun988/blender-skills) | **12 / 94** | Đã cài (`EXIT=0`) |

> **Lưu ý kiểm tra bảo mật tự động (skills.sh audit khi cài):**
> - **28 / 31** skill mới đạt mức **Gen: Safe · Socket: 0 alerts · Snyk: Low**.
> - **3 skill có cờ `Medium`** (không có `High`/`Critical`, 0 alerts từ Socket):
>   - `threejs-headless-visual-verification` (Gen `Medium`, Snyk `Low`) — do hướng dẫn chạy Playwright headless & đọc `window.__app` để chụp canvas.
>   - `threejs-first-person-bvh-walk` (Gen `Safe`, Snyk `Medium` · 1 issue) và `threejs-loaders` (Gen `Safe`, Snyk `Medium` · 1 issue) — chỉ là cảnh báo tĩnh để rà soát khi áp dụng code mẫu vào dự án.
> - Lưu ý upstream: `blender-director` trong `arjun988/blender-skills` bị CLI tự bỏ qua vì lỗi trùng khóa YAML `role:` ở file gốc — dự án cũng không chọn skill này nên không ảnh hưởng.

### 2.1. Nhóm A — `nicksonthc/ghibli-threejs` (9 skill đã cài)

| Skill đã cài | Lý do chọn cho USSH Virtual Sports Arena |
|---|---|
| `threejs-headless-visual-verification` | Tự động chụp đa góc màn hình WebGL bằng Playwright headless Chrome, dừng loop & step frame cố định, đọc thẳng `canvas.toDataURL` và bắt lỗi console/canvas trắng. |
| `threejs-ghibli-toon-shading` | Vá `onBeforeCompile` cho vật liệu chuẩn Three.js: toon ramp mềm (giữ nguyên bóng PCF mượt), *spherical puff normals* cho tán lá, rim light, warm shadow fill và gió lay. |
| `threejs-ghibli-sky-clouds` | Bầu trời chuyển sắc vẽ tay + sương mù chân trời hòa vào fog + mây cụm puff 3 tông sáng thay cho khối cầu phẳng tắt sáng hiện tại. |
| `threejs-day-cycle-lighting` | Gom toàn bộ ánh sáng mặt trời, màu trời, fog và uniform shader vào một hàm `applySun(az, el)` — dễ chỉnh nắng sáng/chiều ấm kiểu *Animal Crossing*. |
| `threejs-procedural-vegetation` | Xây tán cây, bụi rậm, cỏ/hoa dại số lượng lớn bằng `InstancedMesh` kèm LOD/culling tối ưu cho WebGL. |
| `threejs-postprocessing-anime-grade` | Chuỗi `EffectComposer` chuẩn (RenderPass → GTAO nửa độ phân giải → Bloom ngưỡng HDR → Split-tone ấm/mát → OutputPass → SMAA). |
| `threejs-blender-glb-pipeline` | Quy trình xuất `.glb` từ Blender sang Three.js chuẩn trục/đơn vị, grounding, kiểm tra bounding box và nén Draco. |
| `threejs-first-person-bvh-walk` | Kỹ thuật `three-mesh-bvh` capsule controller giúp leo cầu thang/ramp không bị kẹt mép tường — dùng lại trực tiếp cho camera góc nhìn thứ ba. |
| `threejs-webgl-performance-profiling` | Đo chi phí từng pass, draw call, tam giác và sưởi ấm shader để giữ FPS ổn định khi sảnh có tới 100 người chơi. |

**Lý do bỏ 23 skill còn lại:** Chuyên cho bối cảnh đảo nổi, biển, dưới nước, thuyền, bầy cá, thác nước, mưa, chế độ đêm sâu, bướm GPU, lông thú shell-fur, âm thanh generative, hoặc `threadbound-tales` — không liên quan tới trung tâm thể thao đại học ban ngày.

### 2.2. Nhóm B — `CloudAI-X/threejs-skills` (10 skill đã cài)

> **Giải đáp băn khoăn "trên repo thấy ghi phù hợp cho Claude hơn":**  
> Mình đã kiểm tra trực tiếp nội dung `SKILL.md` trước khi cài. Tất cả chỉ là **file Markdown chuẩn chung** (không khóa vào công cụ riêng của Claude hay Anthropic) và hoạt động trực tiếp trong Antigravity. Quan trọng hơn, bộ này nhắm đúng **Three.js r188 + `@react-three/fiber` 9.8 + React 19 + `@react-three/drei` 10.7** — **trùng khớp phiên bản React 19.3.1** hiện tại của `apps/web`, giúp AI tránh viết API Three.js cũ lỗi thời.

| Skill đã cài | Lý do chọn |
|---|---|
| `threejs-fundamentals` | Chuẩn khởi tạo scene, camera, renderer, tone mapping, cleanup tài nguyên. |
| `threejs-react-three-fiber` | Mẫu chuẩn R3F + Drei với React 19, `useFrame` và tối ưu re-render. |
| `threejs-lighting` | Đơn vị vật lý ánh sáng, shadow map sắc nét không acne, IBL/HDR environment. |
| `threejs-materials` | Chọn & tinh chỉnh PBR, toon, material cho sân bóng, kính, tường, đồng phục. |
| `threejs-textures` | Color space (sRGB/linear), UV, canvas texture, normal/roughness/AO map. |
| `threejs-loaders` | Nạp GLB/glTF, Draco, clone an toàn và giải phóng bộ nhớ. |
| `threejs-animation` | Skeletal animation, `AnimationMixer`, crossfade blending mượt cho nhân vật. |
| `threejs-shaders` | GLSL custom shader / mở rộng material cho cỏ, rim light, hiệu ứng mặt sân. |
| `threejs-postprocessing` | Cấu hình pass chain sạch sẽ, không cháy sáng hay mất màu. |
| `threejs-performance` | Instancing, gộp draw call, culling, tối ưu GPU/CPU cho 100 avatar. |

**Lý do bỏ 8 skill còn lại:** `threejs-webxr`, `threejs-audio`, `threejs-exporters`, `threejs-geometry`, `threejs-interaction`, `threejs-labels`, `threejs-physics`, `threejs-asset-pipeline` — hiện chưa cần (hoặc đã có bản chuyên sâu hơn bên `ghibli-threejs` / `blender-skills`); sau này nếu làm vật lý bóng thể thao thì mới bổ sung.

### 2.3. Nhóm C — `arjun988/blender-skills` (12 skill đã cài)

| Skill đã cài | Lý do chọn |
|---|---|
| `cozy-wholesome-mood` | Ánh sáng ấm, hình khối bo tròn thân thiện, cảm giác dễ chịu — lõi tinh thần *Animal Crossing*. |
| `stylized-style` | Ngôn ngữ hình khối cách điệu, phối màu hài hòa cho kiến trúc & prop. |
| `chibi-style` | Quy tắc tỷ lệ đầu/thân dễ thương, đơn giản hóa giải phẫu để silhouette rõ từ góc nhìn thứ ba. |
| `lowpoly-style` | Giữ silhouette dễ đọc, polycount nhẹ tối ưu cho trình duyệt. |
| `genre-racing-sports` | Art direction cho sân thể thao, khán đài và landmark nhận diện rõ khi di chuyển nhanh. |
| `character-artist` | Dựng nhân vật game, tóc, quần áo đồng phục và khuôn mặt có biểu cảm. |
| `rigging` | Tạo Armature xương, IK/FK và weight paint chuẩn trước khi xuất animation. |
| `animation` | Chu trình `idle`, `walk`, `run`, `jump`, động tác thể thao và NLA clips. |
| `environment-artist` | Dựng kiến trúc modular, sân bãi và bố cục khuôn viên. |
| `vegetation-artist` | Tán cây, bụi cỏ, lá card thân thiện hiệu năng WebGL. |
| `asset-optimization` | Kiểm tra polycount, UV, material, naming và collection trước khi xuất. |
| `export-pipeline` | Xuất `.glb` chuẩn scale, pivot, trục, normals, animation và collision. |

**Lý do bỏ 82 skill còn lại:** Toàn bộ mảng horror/sci-fi/punk/retro 8-16bit/PSX/voxel/realistic/Unity/Unreal/Godot/sculpting/cloth-sim/fluid không khớp mục tiêu game thể thao đại học dễ thương chạy web.

### 2.4. Nhóm D — Công cụ soi lỗi thị giác đã cài (`threejs-headless-visual-verification` + `playwright-core`)

**Vì sao vượt trội hơn `openai/skills` (`screenshot`) cho dự án này:**
- `openai/skills` (`screenshot`) chụp toàn màn hình desktop/cửa sổ OS → dễ bị cửa sổ khác che, không kiểm soát được frame WebGL, không đọc được lỗi console/shader.
- **`threejs-headless-visual-verification` + `playwright-core` + Chrome cục bộ**:
  - Chạy headless đúng viewport trình duyệt (không cướp focus màn hình khi bạn đang làm việc).
  - Cố định góc camera, dừng render loop và bước `frame(t)` xác định trước khi đọc `canvas.toDataURL` → ảnh rõ nét, so sánh trước/sau chính xác.
  - Bắt trọn lỗi JavaScript, lỗi biên dịch GLSL shader, cảnh báo WebGL và hiện tượng canvas trắng/đen.
  - Đã kiểm chứng máy bạn có sẵn `C:\Program Files\Google\Chrome\Application\chrome.exe`, nên cài `playwright-core` (1.66.1) **không tốn ~300 MB tải thêm Chromium**.
  - *(Tùy chọn)* Khi cần soi tương tác trực tiếp trên Chrome mở sẵn, bạn cũng có thể cài thêm plugin **Chrome DevTools** chính thức từ Antigravity Marketplace bằng 1 click.

---

## 3. Phân loại & Giải đáp Các Mục `(cân nhắc)` Khác

Để tránh nhầm lẫn giữa **Agent Skill**, **gói NPM chạy trong game** và **Repo shader tham khảo**:

### 3.1. Gói NPM Runtime (sẽ cài vào `apps/web/package.json` khi bắt đầu migrate Three.js)
- **Cài chính thức ở Giai đoạn 1:** `three`, `@types/three`, `@react-three/fiber`, `@react-three/drei`, `postprocessing`, `@react-three/postprocessing`, `three-mesh-bvh`.
- **Tạm CHƯA cài (`cân nhắc`):** **`@pixiv/three-vrm`** (`three-vrm`).
  - *Lý do:* VRM tối ưu cho avatar phong cách Anime/VTuber (từ VRoid Studio) kèm spring-bone và nhiều blendshape nên nặng hơn khi render **100 người chơi đồng thời**. Với phong cách **Nintendo Switch Sports × Animal Crossing**, dùng nhân vật `.glb` dựng trong Blender + **Armature dùng chung** + **texture atlas** vừa nhẹ vừa đồng bộ dễ dàng 3 mẫu đồng phục VNU-HCM/USSH. Chỉ quay lại `three-vrm` nếu sau này muốn cho người chơi tự import avatar VRM bên ngoài.

### 3.2. Repo Shader Tham khảo (KHÔNG phải skill, KHÔNG cài thành package)
- **[craftzdog/ghibli-style-shader](https://github.com/craftzdog/ghibli-style-shader)** — *Giải đáp băn khoăn "game 3D nên sợ không hợp"*:  
  Xác nhận **đây là shader 3D chạy trên Three.js** (dựng tán cây/lá 3D mềm với ramp ánh sáng nhiều lớp, không phải 2D!). Tuy nhiên kỹ thuật cốt lõi đã được tích hợp đầy đủ và mới hơn trong skill `threejs-ghibli-toon-shading` vừa cài, nên chỉ giữ làm nguồn tham khảo phụ khi cần.
- **[Steve245270533/three-stylized](https://github.com/Steve245270533/three-stylized)** — Giữ làm mẫu tham khảo code cho thảm cỏ `InstancedMesh` lay gió, hoa dại và kỹ thuật đổ bóng mềm theo từng nhánh cỏ. *(Lưu ý: 10 file skill nằm trong repo này là bản sao của `CloudAI-X/threejs-skills` mà chúng ta đã cài trực tiếp từ repo gốc.)*
- **[ZaneAtega/Three-js-Anime-Shader](https://github.com/ZaneAtega/Three-js-Anime-Shader)** & **[buggzeth/three-js-toon-shader](https://github.com/buggzeth/three-js-toon-shader)** — Tham khảo **có chọn lọc**: theo chuẩn thẩm mỹ **Nintendo / Animal Crossing**, **tránh viền đen anime dày và cel-shading cắt gắt**, chỉ mượn kỹ thuật **soft toon ramp + warm rim light** để nhân vật nổi bật nhẹ nhàng trên nền sân xanh.

---

## 4. Chiến lược Asset 3D Không Phình Repo (Quaternius + Poly Pizza)

Hoàn toàn thống nhất với ưu tiên của bạn: **tái sử dụng mẫu + skill thay vì tải cả gói tài nguyên về để không rồi tốn dung lượng**.

1. **Tạo Master Template & Color Palette Atlas trong Blender (`assets-src/blender/templates/`):**  
   Một file chuẩn chứa thang tỷ lệ nhân vật Semi-Chibi, mức bo cạnh (bevel) kiến trúc, bảng màu pastel-tươi chuẩn USSH và thiết lập xuất `.glb` nhất quán.
2. **Quaternius (CC0) — Chỉ lấy làm mẫu khung xương & hoạt ảnh gốc:**  
   Tải lẻ 1 mẫu nhân vật chuẩn + clip animation cơ bản (`idle/walk/run/jump/wave/cheer/dance`) hoặc 1–2 mẫu cây để học tỷ lệ, retarget khung xương dùng chung cho đồng phục VNU-HCM/USSH rồi tái thiết kế theo bản sắc trường.
3. **Poly Pizza (bắt buộc lọc CC0) — Tải lẻ đúng prop còn thiếu (On-Demand):**  
   Khi cần bổ sung chi tiết (bóng, vợt, bình nước, máy bán nước, ghế, chậu hoa, cúp...), chỉ tải đúng 1 file `.glb`, đưa qua Blender chuẩn hóa tỷ lệ + bevel + gộp palette atlas trước khi xuất nhẹ vào `apps/web/public/assets/models/`.
4. **Giữ Git sạch sẽ:**  
   Mọi file gốc tải về chỉ để học/thử nghiệm lưu ngoài Git (hoặc trong thư mục ignored cục bộ như `assets-src/references-local/`). Chỉ commit những file `.glb`/`.blend` tối ưu thực sự được dùng trong game.

---

## 5. Lộ trình Chuyển đổi Sang Three.js (Bước tiếp theo)

| Giai đoạn | Hạng mục chính | Kết quả nghiệm thu |
|---|---|---|
| **Giai đoạn 1 — Foundation & Visual Slice** | Cài bộ NPM Three.js (`three`, `@react-three/fiber`, `@react-three/drei`, `postprocessing`, `@react-three/postprocessing`, `three-mesh-bvh`) vào `apps/web`. Dựng scene lõi R3F, ánh sáng ban ngày kiểu Nintendo, IBL bầu trời, bóng mềm nhuộm xanh tím nhạt, Bloom dịu + AA, vòng cây chân trời, nạp lại 14 `.glb` hiện có (khớp trục Blender gốc `Y-up Right-Handed`, bỏ lật `-X`). | Vào `/play` thấy ngay sự nâng cấp ánh sáng, bóng đổ và độ bám đất. |
| **Giai đoạn 2 — Camera, Controller & Gameplay Shell** | Chuyển camera góc nhìn thứ ba, điều khiển WASD + leo cầu thang/ramp bằng `three-mesh-bvh`, giữ nguyên tương tác `[E]`, kiosk `[M]`, emote `[Q]`, đổi đồng phục `[U]` và kết nối Colyseus 0.18. | Đi lại mượt toàn bộ khuôn viên, không kẹt mép bậc thang, đồng bộ được server. |
| **Giai đoạn 3 — Nâng cấp Môi trường & Nhân vật Cute** | Thêm cỏ lay gió instanced, tán cây *puff-normal*, mây painterly trôi chậm, bevel các khối kiến trúc anh hùng, nâng cấp nhân vật Semi-Chibi có Armature + animation blending + chớp mắt + rim light ấm. | Đạt đúng tinh thần *Nintendo Switch Sports × Animal Crossing*. |
| **Giai đoạn 4 — Automated Visual QA** | Viết script chụp đa góc bằng `playwright-core` + `threejs-headless-visual-verification` (sân trước, sảnh mở, mặt sân, khán đài, cận cảnh nhân vật) chạy sau mỗi đợt chỉnh sửa. | Zero lỗi console/shader, FPS ổn định, kiểm chứng thị giác lặp lại được. |
