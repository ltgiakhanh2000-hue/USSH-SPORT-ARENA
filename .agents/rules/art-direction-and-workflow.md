# Art Bible & Unified 3D Workflow — USSH Virtual Sports Arena (v2.3)

> **Quy tắc tối cao (Single Source of Truth):** File này ghi đè mọi chỉ dẫn mâu thuẫn trong các skill bên thứ ba. Cập nhật ngày 27/12/2026 theo pipeline tóc **VRoid Studio → Blender Auto-Fit PBR**, base nam mặt gọn, và bộ **35 skill sạch xung đột**.

## 1. Thứ tự ưu tiên & Điều bị cấm

1. Khi có xung đột giữa các skill, luôn tuân theo thứ tự: **Rule này → `assets-src/blender/CONTRACT.md` → 3 skill `ussh-*` → 32 skill kỹ thuật cộng đồng** (bộ `scenario-blender-*`, các skill `blender-*` chuyên biệt không trùng, `vegetation-artist`, `threejs-*`, `colyseus`).
   - *Đã gỡ bỏ 10 skill trùng lặp/xung đột:* `blender-hair-grooming`, `scenario-blender-hair`, `animation`, `rigging`, `blender-core`, `blender-sculpting`, `blender-pbr-materials`, `blender-lighting-lookdev`, `blender-hardsurface-modeling`, `blender-retopology-uv`.
2. **Tuyệt đối CẤM:**
   - Nhân vật tròn trịa kiểu **Pixar *Luca* / gạch Lego** (`4.2–4.6` đầu quá lùn, mặt cầu phẳng quá hoạt hình).
   - **Tự nặn đầu/cơ thể người hoàn chỉnh bằng primitive code Python** (khối hộp/cầu rời rạc). Bắt buộc đi theo hướng **Base-Mesh-First**.
   - PS1/PS2 low-poly flat shading, cấm bevel, kiểu *Lethal Company* / *Mouthwashing*.
   - SD Chibi siêu lùn tỷ lệ `1:2 – 1:3` hoặc bàn tay bao tay thô sơ.
   - AAA Realistic tỷ lệ `7.5 – 8` đầu, gương mặt già/hốc hác, hốc mắt lõm người thật, **hair cards lưới alpha realistic tóc mảnh kiểu AAA**. *(Riêng tóc stylized từ VRoid Studio / asset họa sĩ điêu khắc / ribbon đặc/clip PBR được phép và khuyến khích.)*
   - Cel-shading 2–3 bậc cắt cứng kiểu anime, viền đen dày (*ink outline* / *Freestyle* / *inverted hull*).
   - Tông màu Ghibli (bóng đổ nâu ấm, sakura hồng, rừng tre, ruộng lúa nước).
   - Quy ước đặt tên Unreal Engine (`SM_`, `ARM_`, `COL_`); luôn dùng chuẩn trong `assets-src/blender/CONTRACT.md` (`char_`, `arm_`, `env_`, `prop_`, `veg_`, `mat_`, `col_`).

## 2. Chuẩn Nhân vật — Stylized Vietnamese Youth PBR (`5.8–6.2` đầu)

Tham chiếu gốc đã duyệt: `assets-src/blender/scenes/char_student_male_v1.blend`, `char_student_female_v1.blend` (CHỈ ĐỌC, không ghi đè) và 2 bản đầu trơn dẫn xuất `*_hairless.blend` / `.glb`.

- **Tỷ lệ bắt buộc (đo thực tế từ `_hairless.blend` ở `POSE` mode):**
  - **Nam (`char_student_male_hairless` — đã thu gọn mặt trẻ trung):** đỉnh `1.679 m`, đầu `0.264 m`, tâm mắt → cằm `0.132 m` (đã rút gọn từ `0.147 m`), sọ tâm **`(0.0, -0.020, 1.57325)`** / bán kính **`(0.106, 0.116, 0.10525) m`**, `hair_socket scale = (1.0, 1.0, 1.0)`, `open_scalp_edges = 0`.
  - **Nữ (`char_student_female_hairless`):** đỉnh `1.633 m`, đầu `0.267 m`, tâm mắt → cằm `0.125 m`, sọ tâm **`(0.0, -0.025, 1.522)`** / bán kính **`(0.104, 0.120, 0.110) m`**, `hair_socket scale = (0.9811, 1.0345, 1.0451)`, `open_scalp_edges = 0`.
  - Gương mặt sinh viên Việt Nam trẻ trung, tươi sáng (nam vẫn giữ lông mày thẳng, hàm rộng hơn và vai thể thao để phân biệt rõ với nữ).
- **Đồng phục & Nhận diện VNU-HCM:**
  - Bám 3 mẫu trong `HinhanhgameUSSH/dongphuc-*.jpg`. Áo polo **mặc buông ngoài quần** (không giả sơ vin), cổ áo & ống tay liền mạch.
  - **Cả nam và nữ đều mặc quần thể dục dài cùng kiểu** (**cấm** cho nhân vật nữ mặc quần đùi).
  - **Logo ngực trái bắt buộc dùng file thật:** `HinhanhgameUSSH/VNUHCM_logo.svg` (áo trắng) và `HinhanhgameUSSH/logo_vnu.png` (áo xanh/navy). Cấm tự vẽ logo giả.
- **Tóc Modular (`hair_socket` + `cranium_fit.json`) — Pipeline Ưu Tiên: VRoid Studio → Blender Auto-Fit PBR:**
  - Không cố code tay tọa độ tóc phức tạp từ con số 0. Chọn/chỉnh mẫu tóc mượt bằng **VRoid Studio** (preset mặc định Pixiv — miễn phí cho game & thương mại; cấm bán lẻ thành asset pack) hoặc asset họa sĩ CC0/CC-BY (như chuẩn vàng **`F4` `hair_free_04_long_wavy_girl`**).
  - Xuất `.vrm` vào `assets-src/blender/vroid_raw/` → khai báo trong `assets-src/blender/vroid_hair_pipeline/hair_presets.json` → chạy **`fit_vroid_hair.py`** để tự động tách tóc, khớp sọ `POSE` mode, đẩy `BVH`, ghép `scalp_cap` hõm kín, chuyển shader `MToon` → `Principled BSDF` (`mat_hair`), giữ texture sớ tóc mịn + nhuộm đen than (`#2A2533`, `Roughness 0.48`, `Specular 0.25`, `Coat 0.0`, `CLIP`), tối ưu `<= 15,000` tris và xuất `.blend` + `.glb`.
  - **Tóc nữ:** không đưa kiểu tomboy/pixie vào bộ mẫu hiện tại.
- **Rigging, Shape Keys & Vật liệu:**
  - **1 Armature 23 xương** `arm_student` (max 4 bone/vertex, action nghỉ `pose_relaxed`).
  - **4 shape key khuôn mặt:** `Basis`, `blink`, `smile`, `young_face`.
  - **Material slot tường minh:** `mat_skin` R `0.50` SSS `0.12`, `mat_eye` R `0.08` Coat `0.35`, `mat_hair` R `0.48–0.54`, `mat_uniform_top`/`bottom` R `0.78`, `mat_accent` R `0.56–0.62`, `mat_shoes`/`shoe_*` R `0.45–0.60`.

## 3. Chuẩn Môi trường — Real-Photo USSH → Clean Daylight Stylized PBR

- **Bám ảnh thực tế:** Giữ đúng tỷ lệ, hình khối từ 21 ảnh `HinhanhgameUSSH/`, đối chiếu sinh viên `1.63–1.68 m` (cửa `~2.2 m`, lan can `~1.0–1.1 m`).
- **Hòa sắc & bo mềm:** Bevel `0.02–0.06 m` cho mọi khối tầm mắt; bóng đổ ngoài trời nhuộm xanh tím dịu `#7A8FB8`; Bloom nhẹ (`threshold >= 1.05`).
- **Bảng màu chuẩn:** USSH Blue `#2B74C7` | Sky Teal `#46B3D6` | Warm Concrete Cream `#EFECE6` | Warm Brick `#D87D56` | Campus Grass `#6BB863` | Bleacher Red `#C94B4B` | Shadow Tint `#7A8FB8`.

## 4. Kiến trúc 3D & Luồng Chỉnh Sửa Nhanh 2 Tốc Độ (Cho Mọi Asset)

- **Engine web mục tiêu:** **Three.js + R3F v9 + Drei v10 + Postprocessing + `three-mesh-bvh`** (`Z-up / Front -Y / min Z = 0` trong Blender → `Y-up / Front +Z` trong glTF/Three.js, không lật `-X`).
- **6 Quy tắc tối ưu luồng Agent:**
  1. **Base-Mesh-First & Non-Destructive:** Bắt đầu từ base `.blend` đã duyệt; không ghi đè `*_v1.blend`.
  2. **Blender Hybrid Safety:** Dùng **Blender Lab MCP** khi chỉnh trực quan/viewport (CẤM gọi `read_factory_settings()`); dùng file `.py` cho batch/export.
  3. **Socket & Config-Driven:** Điều chỉnh tỷ lệ, vị trí, màu sắc qua JSON (`cranium_fit.json`, `hair_presets.json`), không sửa hardcode trong script Python.
  4. **Chế độ nhanh `--only <slug> --fast` (hoặc MCP):** Khi tinh chỉnh 1 asset bất kỳ (tóc, nhân vật, tòa nhà, đạo cụ), chỉ xử lý đúng asset đó, render nháp `480px / 10 spp` (1–2 góc bị ảnh hưởng), bỏ qua contact sheet/sync để xem kết quả trong **5–10 giây**.
  5. **Chốt nghiệm thu `--final` MỘT lần duy nhất:** Sau khi duyệt xong mới render đủ bộ góc nhìn, ghép annotated contact sheet, kiểm chứng round-trip `.glb`, nén và đồng bộ sang `apps/web/public/assets/models/`.
  6. **Tự kiểm tra ảnh bằng `read_file` trước khi giao:** Luôn tự phát hiện & sửa lỗi normal, xuyên mesh, framing trước khi gửi người dùng.
