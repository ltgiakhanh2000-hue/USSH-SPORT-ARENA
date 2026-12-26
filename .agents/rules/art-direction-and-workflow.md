---
trigger: always_on
description: Hien phap my thuat (Pixar Luca x Nintendo Switch Sports + Real-Photo USSH) va quy trinh Blender/Three.js dong nhat cho USSH Virtual Sports Arena.
---

# Art Bible & Unified 3D Workflow — USSH Virtual Sports Arena

> **Quy tắc tối cao (Single Source of Truth):** File này ghi đè mọi chỉ dẫn mâu thuẫn trong các skill bên thứ ba (`arjun988/blender-skills`, `nicksonthc/ghibli-threejs`).

## 1. Thứ tự ưu tiên & Điều bị cấm

1. Khi có xung đột giữa các skill, luôn tuân theo thứ tự: **Rule này → `assets-src/blender/CONTRACT.md` → 3 skill `ussh-*` → skill kỹ thuật cộng đồng**.
2. **Tuyệt đối CẤM:**
   - PS1/PS2 low-poly flat shading, cấm bevel, kiểu *Lethal Company* / *Mouthwashing*.
   - SD Chibi siêu lùn tỷ lệ `1:2 – 1:3` hoặc bỏ ngón tay thô sơ.
   - AAA Realistic tỷ lệ `7.5 – 8` đầu, hốc mắt lõm người thật, hair cards realistic.
   - Cel-shading 2–3 bậc cắt cứng kiểu anime, viền đen dày (*ink outline* / *Freestyle* / *inverted hull*).
   - Tông màu Ghibli (bóng đổ nâu ấm, sakura hồng, rừng tre, ruộng lúa nước).
   - Quy ước đặt tên Unreal Engine (`SM_`, `ARM_`, `COL_`); luôn dùng chuẩn trong `assets-src/blender/CONTRACT.md` (`char_`, `env_`, `prop_`, `veg_`, `mat_`, `arm_`).

## 2. Chuẩn Nhân vật — Pixar *Luca* × *Nintendo Switch Sports* (Stylized PBR)

- **Tỷ lệ bắt buộc:** **4.2 – 4.6 đầu** (tổng chiều cao `~1.68 m`, đầu `~0.38 m` chiếm `22–24%` chiều cao, dáng sinh viên thể thao năng động, mặt bầu bĩnh mềm mại, mắt to sáng có `catchlight`, bàn tay và giày thể thao phóng đại nhẹ `+15%` để đọc rõ ở góc nhìn thứ ba).
- **Vật liệu (Soft Stylized PBR):** Dùng `Principled BSDF` trong Blender → `MeshStandardMaterial` / `MeshPhysicalMaterial` trong Three.js:
  - Da: mềm ấm, `roughness 0.55–0.65`, `subsurface/wrap` dịu nhẹ.
  - Vải đồng phục USSH: mờ mịn `roughness 0.72–0.85`, `metallic 0`.
  - Rim light ấm nhẹ phía sau để tách nhân vật khỏi mặt sân xanh. **Không** viền đen anime, **không** cắt bậc cel-shading.
- **Rigging & Animation:** Bắt buộc **1 Armature xương chuẩn** (Blender Rigify / humanoid tương thích Mixamo & Quaternius), weight paint mượt (tối đa 4 bone/vertex), quad edge loop tại mặt/khớp. **Cấm** xoay các node mesh rời rạc để giả lập chuyển động.
- **Đồng phục:** Bám sát 3 mẫu thực tế trong `HinhanhgameUSSH/dongphuc-*.jpg`; tách **material slot rõ ràng** (cấm đoán màu da/tóc bằng ngưỡng RGB khi runtime).

## 3. Chuẩn Môi trường — Real-Photo USSH → Pixar/Nintendo Harmonization

- **Bám ảnh thực tế:** Giữ đúng tỷ lệ, hình khối nhận diện từ 21 ảnh `HinhanhgameUSSH/` (mái cong đôi xanh dương, vách kính, cầu thang cong ngoài trời, lối vào mở, khán đài ghế xanh–đỏ, chữ `USSH` 3D, sân cầu lông ngoài trời).
- **Hòa sắc & bo mềm đồng bộ nhân vật:**
  - Mọi khối tầm mắt phải có **bevel `0.02–0.06 m`** (cấm hộp vuông 90° trần trụi).
  - Làm dịu độ gắt của ảnh gốc, hướng tới ánh sáng ban ngày tươi sạch kiểu *Nintendo Switch Sports*.
  - Bóng đổ ngoài trời nhuộm xanh tím dịu `#7A8FB8` (cấm bóng đen/xám đục). Bloom chỉ dùng nhẹ trên skylight và điểm sáng cao.
- **Bảng màu chuẩn (Master Harmonized Palette):**
  - USSH Blue: `#2B74C7` | Sky Teal: `#46B3D6` | Warm Concrete Cream: `#EFECE6`
  - Warm Brick: `#D87D56` | Campus Grass: `#6BB863` | Bleacher Red: `#C94B4B`
  - Daylight Shadow Tint: `#7A8FB8`

## 4. Kiến trúc 3D & Quy trình Hybrid Blender

- **Engine web mục tiêu:** **Three.js + `@react-three/fiber` (v9) + `@react-three/drei` (v10) + `postprocessing` + `@react-three/postprocessing` + `three-mesh-bvh`**.
  - Lưu ý chuyển tiếp: Route `/play` hiện vẫn đang chạy prototype **Babylon.js 9** cho đến khi triển khai Giai đoạn 1 migration. **Tuyệt đối không trộn Babylon.js và Three.js trong cùng một canvas.**
- **Quy trình Hybrid Blender (Blender 5.3.1):**
  - **Blender Lab MCP (khi đã kết nối):** Dùng cho nặn/tinh chỉnh nhân vật, kiến trúc hero, kiểm tra viewport và lookdev trực quan. **Tuyệt đối KHÔNG gọi `bpy.ops.wm.read_factory_settings()` khi đang kết nối MCP** (sẽ gỡ add-on MCP).
  - **Python Script Headless (`assets-src/blender/`):** Dùng cho sinh prop lặp lại và batch export `.glb` tái lập.
  - Chuẩn xuất `.glb`: `1 unit = 1 m`, Blender `Z-up / Front -Y / min Z = 0` → glTF/Three.js `Y-up / Front +Z` (không lật `-X` như Babylon.js).
- **Cổng QA bắt buộc trước khi bàn giao:**
  - Với mọi asset Blender: xem trước **3 góc (Front / 3-4 / Back)** và kiểm tra `CONTRACT.md` trước khi export `.glb`.
  - Với mọi thay đổi web scene Three.js: chạy kiểm chứng thị giác headless bằng `playwright-core` + Chrome cục bộ (`threejs-headless-visual-verification`), xác nhận không có lỗi console/WebGL/shader.
