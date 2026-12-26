# Art Bible & Unified 3D Workflow — USSH Virtual Sports Arena (v2.0)

> **Quy tắc tối cao (Single Source of Truth):** File này ghi đè mọi chỉ dẫn mâu thuẫn trong các skill bên thứ ba (`arjun988/blender-skills`, `nicksonthc/ghibli-threejs`, `CloudAI-X/threejs-skills`). Cập nhật theo thiết kế thực tế đã duyệt ngày 27/12/2026 (`05fe0b5`).

## 1. Thứ tự ưu tiên & Điều bị cấm

1. Khi có xung đột giữa các skill, luôn tuân theo thứ tự: **Rule này → `assets-src/blender/CONTRACT.md` → 3 skill `ussh-*` → skill kỹ thuật cộng đồng**.
2. **Tuyệt đối CẤM:**
   - Nhân vật tròn trịa kiểu **Pixar *Luca* / gạch Lego** (`4.2–4.6` đầu quá lùn, mặt cầu phẳng quá hoạt hình).
   - **Tự nặn đầu/cơ thể người hoàn chỉnh bằng primitive code Python** (khối hộp/cầu rời rạc). Bắt buộc đi theo hướng **Base-Mesh-First**.
   - PS1/PS2 low-poly flat shading, cấm bevel, kiểu *Lethal Company* / *Mouthwashing*.
   - SD Chibi siêu lùn tỷ lệ `1:2 – 1:3` hoặc bàn tay bao tay thô sơ.
   - AAA Realistic tỷ lệ `7.5 – 8` đầu, gương mặt già/hốc hác, hốc mắt lõm người thật, hair cards alpha realistic.
   - Cel-shading 2–3 bậc cắt cứng kiểu anime, viền đen dày (*ink outline* / *Freestyle* / *inverted hull*).
   - Tông màu Ghibli (bóng đổ nâu ấm, sakura hồng, rừng tre, ruộng lúa nước).
   - Quy ước đặt tên Unreal Engine (`SM_`, `ARM_`, `COL_`); luôn dùng chuẩn trong `assets-src/blender/CONTRACT.md` (`char_`, `arm_`, `env_`, `prop_`, `veg_`, `mat_`, `col_`).

## 2. Chuẩn Nhân vật — Stylized Vietnamese Youth PBR (`5.5–6.2` đầu)

Tham chiếu gốc đã duyệt: `assets-src/blender/scenes/char_student_male_v1.blend`, `char_student_female_v1.blend` (KHÔNG ghi đè) và 2 bản đầu trơn `*_hairless.blend` / `.glb`.

- **Tỷ lệ bắt buộc (đo thực tế từ `_hairless.blend`):**
  - **Nam (`char_student_male_hairless`):** cao **`1.685 m`** (khung `1.66–1.72 m`), đầu `0.289 m` (**`5.84` đầu**), sọ ellipsoid tâm `(0.0, -0.020, 1.576)` / bán kính `(0.106, 0.116, 0.108) m`, `pelvis Z = 0.782 m`, `neck Z = 1.289 m`.
  - **Nữ (`char_student_female_hairless`):** cao **`1.633 m`** (khung `1.60–1.66 m`), đầu `0.272 m` (**`5.99` đầu**), sọ ellipsoid tâm `(0.0, -0.025, 1.522)` / bán kính `(0.104, 0.120, 0.110) m`, `pelvis Z = 0.832 m`, `neck Z = 1.290 m`.
  - Gương mặt sinh viên Việt Nam trẻ trung, tươi sáng (sọ trái xoan mềm, gò má nhẹ, cằm thon, mắt nâu đậm có `catchlight`), dáng mảnh khảnh năng động (nam không đô con/thể hình; nữ thanh thoát).
- **Đồng phục & Nhận diện VNU-HCM:**
  - Bám 3 mẫu trong `HinhanhgameUSSH/dongphuc-*.jpg`. Áo polo **mặc buông ngoài quần** (không giả sơ vin), cổ áo & ống tay liền mạch quanh cổ.
  - **Cả nam và nữ đều mặc quần thể dục dài cùng kiểu** (**cấm** cho nhân vật nữ mặc quần đùi).
  - **Logo ngực trái bắt buộc dùng file thật:** `HinhanhgameUSSH/VNUHCM_logo.svg` (nền trắng cho áo trắng) và `HinhanhgameUSSH/logo_vnu.png` (PNG trong suốt cho áo xanh/navy). Cấm tự vẽ logo giả.
- **Tóc đen Modular có hõm (`hair_socket` + `cranium_fit.json`):**
  - 2 bản `_hairless` giữ đầu tròn mịn (`0` open scalp edges), có node Empty `hair_socket` gắn xương `head` (Nam `scale=(1.0, 1.0, 1.0)`, Nữ `scale=(0.9811, 1.0345, 1.0185)`).
  - Mỗi kiểu tóc là file `.blend`/`.glb` độc lập (`hairs/hair_XX_<slug>`), gốc tọa độ tại tâm sọ `(0, 0, 0)`, có **lòng hõm đôi (`+2.6 mm`) như nón đội đầu**, màu đen mịn mặc định `#161418` (`Roughness 0.58`, `Specular 0.24`, `Coat 0.0` — không bóng ánh kim/bạc).
- **Rigging, Shape Keys & Vật liệu:**
  - **1 Armature 23 xương** `arm_student` (max 4 bone/vertex, weight mượt, action nghỉ `pose_relaxed`). **Cấm** xoay mesh rời giả lập hoạt ảnh.
  - **4 shape key khuôn mặt:** `Basis`, `blink`, `smile`, `young_face`.
  - **Material slot tường minh** (`mat_skin` R `0.50` SSS `0.12`, `mat_eye` R `0.08` Coat `0.35`, `mat_hair` R `0.58`, `mat_uniform_top`/`bottom` R `0.78`, `mat_accent` R `0.62`, `mat_shoes`/`shoe_*` R `0.45–0.60`).

## 3. Chuẩn Môi trường — Real-Photo USSH → Clean Daylight Stylized PBR

- **Bám ảnh thực tế:** Giữ đúng tỷ lệ, hình khối nhận diện từ 21 ảnh `HinhanhgameUSSH/` (mái cong đôi xanh dương, vách kính, cầu thang cong ngoài trời, lối vào mở, khán đài ghế xanh–đỏ, chữ `USSH` 3D, sân cầu lông ngoài trời), đối chiếu nhân kích thước thật với sinh viên `1.63–1.69 m` (cửa `~2.2 m`, lan can `~1.0–1.1 m`).
- **Hòa sắc & bo mềm đồng bộ nhân vật:**
  - Mọi khối tầm mắt phải có **bevel `0.02–0.06 m`** (cấm hộp vuông 90° trần trụi).
  - Ánh sáng ban ngày tươi sạch kiểu *Nintendo Switch Sports*, bóng đổ ngoài trời nhuộm xanh tím dịu `#7A8FB8` (cấm bóng đen/xám đục). Bloom chỉ dùng nhẹ (`threshold >= 1.05`).
- **Bảng màu chuẩn (Master Harmonized Palette):**
  - USSH Blue: `#2B74C7` | Sky Teal: `#46B3D6` | Warm Concrete Cream: `#EFECE6`
  - Warm Brick: `#D87D56` | Campus Grass: `#6BB863` | Bleacher Red: `#C94B4B`
  - Daylight Shadow Tint: `#7A8FB8`

## 4. Kiến trúc 3D, Quy trình Hybrid Blender & Tối ưu Luồng Agent

- **Engine web mục tiêu:** **Three.js + `@react-three/fiber` (v9) + `@react-three/drei` (v10) + `postprocessing` + `@react-three/postprocessing` + `three-mesh-bvh`**. Route `/play` hiện chạy tạm Babylon.js 9 cho tới Giai đoạn 1 migration — **tuyệt đối không trộn Babylon.js và Three.js trong cùng một canvas.**
- **Chuẩn xuất `.glb`:** `1 unit = 1 m`, Blender `Z-up / Front -Y / min Z = 0` → glTF/Three.js `Y-up / Front +Z` (không lật `-X`).
- **5 Quy tắc tối ưu luồng Agent (chi tiết trong `ussh-design-qa-workflow`):**
  1. **Base-Mesh-First & Non-Destructive:** Bắt đầu từ base `.blend` đã duyệt; **không** ghi đè `*_v1.blend`.
  2. **Blender Hybrid Safety:** Dùng **Blender Lab MCP** khi cần nhìn viewport trực quan (tuyệt đối **không** gọi `read_factory_settings()` khi đang nối MCP); dùng Python file script (không nhồi chuỗi `--python-expr` dài) cho batch build/export/render.
  3. **Socket & Metadata Driven:** Gắn phụ kiện modular qua `hair_socket` và `cranium_fit.json`.
  4. **Self-QA đa góc trước khi bàn giao:** Tự mở xem ảnh render bằng `read_file` (Front / 3-4 / Side / Back / Top-Down + Cavity + Fitted cho tóc) và sửa lỗi trước khi trình bày.
  5. **Annotated Contact Sheets:** Ghép bảng ảnh có nhãn mã vùng/kiểu (`H1`–`H9`, góc nhìn, tris/KB) để người dùng góp ý chính xác trong 1 câu.
