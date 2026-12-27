# Phân tích Art Style v2.0, Quy tắc Thiết kế Nhân vật, Kiểm định Skill & Tối ưu Luồng Agent

**Ngày cập nhật:** 27/12/2026  
**Phiên bản:** Art Bible v2.0 (sau commit `05fe0b5` – hoàn thiện 2 nhân vật gốc không tóc & 9 kiểu tóc đen modular)  
**Trạng thái:** Chuẩn hiện hành duy nhất — thay thế các thông số nhân vật Pixar *Luca* `4.2–4.6` đầu trước đây.

---

## Phần 1: Phân tích Art Style & Lý do Chuyển dịch (v1 → v2)

Trong quá trình tạo và duyệt thực tế các phiên bản nhân vật Nam/Nữ của **USSH Virtual Sports Arena**, dự án phát hiện rõ một điểm lệch thẩm mỹ quan trọng: chuẩn **Pixar *Luca* (`4.2–4.6` đầu)** đặt cạnh **kiến trúc USSH thực tế** (mái vòm thép, vách kính, khán đài thật) tạo cảm giác nhân vật bị **"quá tròn/trẻ con như cục gạch Lego"**, kém tự nhiên với hình tượng sinh viên đại học Việt Nam.

Vì vậy, Art Bible v2.0 khóa chuẩn mới theo đúng 2 mẫu nhân vật được người dùng phê duyệt (`char_student_male_v1.blend` & `char_student_female_v1.blend` → `*_hairless.blend`):

| Tiêu chí | Art Bible v1 (Đã thay thế) | **Art Bible v2.0 (Chuẩn hiện hành)** | Lý do chuyển dịch |
|---|---|---|---|
| **Định danh phong cách** | Pixar *Luca* × *Nintendo Switch Sports* | **Stylized Vietnamese Youth PBR** (*Semi-Realistic Stylized / Modern AA Stylized*) | Khớp hoàn hảo độ tuổi sinh viên đại học & ảnh thật `HinhanhgameUSSH/` |
| **Tỷ lệ đầu / thân** | `4.2 – 4.6` đầu (cỡ `0.38 m`) | **`5.5 – 6.2` đầu** (đo thực tế: Nam **`5.84`**, Nữ **`5.99`**) | Xóa cảm giác lùn/Lego; thanh thoát, trẻ trung nhưng vẫn dễ nhận diện ở camera thứ ba |
| **Hình khối mặt** | Má phúng phính kiểu hoạt hình Pixar | Sọ trái xoan tự nhiên, gò má nhẹ, cằm thon, mắt nâu sáng có `catchlight` | Đúng thần thái sinh viên Việt Nam tươi tắn, không già cũng không quá trẻ con |
| **Vóc dáng & trang phục** | Phóng đại tay/giày `+15%`, nữ mặc quần đùi được | Dáng mảnh khảnh thể thao (nam không đô con); áo polo **buông ngoài quần**; **cả nam & nữ mặc quần dài thể dục** | Gần gũi thực tế học đường USSH, tôn trọng yêu cầu thiết kế đã duyệt |
| **Hệ thống tóc** | Gắn cứng trên mesh nhân vật | **Modular có hõm (`hair_socket`)** + đầu gốc `_hairless` tròn mịn (`0` open edges) | Sẵn sàng mở rộng tính năng tùy chỉnh ngoại hình trong game |
| **Phương pháp tạo nhân vật** | Chưa khóa quy tắc Base-Mesh-First | **Bắt buộc Base-Mesh-First** (cấm AI tự nặn người từ primitive code) | Chấm dứt lỗi mặt chồng lớp, cổ áo đứt mảnh, vai/hông thừa khối |
| **Môi trường** | Real-Photo USSH → Pixar/Nintendo | **Real-Photo USSH → Clean Daylight Stylized PBR** | Giữ nguyên bản sắc 21 ảnh USSH, bevel `0.02–0.06 m`, bóng đổ xanh tím `#7A8FB8`, tỷ lệ kiến trúc khớp sinh viên `1.63–1.69 m` |

### Nguyên tắc hòa sắc Nhân vật ↔ Môi trường

- **Không đối nghịch chất liệu:** Nhân vật dùng `Principled BSDF` PBR dịu nhẹ (`mat_skin` roughness `0.50` + SSS `0.12`, `mat_uniform_*` matte `0.78`, `mat_hair` đen mịn `0.58`), hòa quyện tự nhiên với kiến trúc bê tông kem `#EFECE6`, gạch ấm `#D87D56`, mái xanh USSH `#2B74C7` và ánh nắng ban ngày sạch trong.
- **Tách bạch tiền cảnh/hậu cảnh:** Dùng ánh sáng ban ngày tươi sáng + bóng đổ nhuộm xanh tím `#7A8FB8` + rim light ấm cực nhẹ để avatar nổi bật trên mặt sân xanh mà không cần viền đen anime hay cel-shading cắt bậc.

---

## Phần 2: Đặc tả Kỹ thuật & Quy tắc Thiết kế Nhân vật v2.0 (Đo đạc thực tế)

### 2.1. Bảng tỷ lệ khóa chuẩn (trích trực tiếp từ `*_hairless.blend`)

| Thông số | Nam (`char_student_male_hairless`) | Nữ (`char_student_female_hairless`) | Ghi chú |
|---|---:|---:|---|
| Tổng chiều cao (`min Z = 0`) | **`1.685 m`** | **`1.633 m`** | Khung chuẩn: Nam `1.66–1.72 m`, Nữ `1.60–1.66 m` |
| Chiều cao đầu (cằm → đỉnh sọ) | **`0.289 m`** | **`0.272 m`** | Chuẩn mục tiêu **`5.5 – 6.2` đầu** |
| **Tỷ lệ thực tế (số đầu)** | **`5.84` đầu** | **`5.99` đầu** | Đo trực tiếp từ evaluated depsgraph |
| Rộng × sâu đầu | `0.245 × 0.265 m` | `0.261 × 0.263 m` | Sọ oval mượt, không lồi lõm |
| Tâm sọ ellipsoid `(x, y, z)` | `(0.0, -0.020, 1.576)` | `(0.0, -0.025, 1.522)` | Lưu trong `cranium_fit.json` |
| Bán kính sọ `(rx, ry, rz)` | `(0.106, 0.116, 0.108) m` | `(0.104, 0.120, 0.110) m` | `open_scalp_edges = 0` |
| Cao xương `pelvis` / `neck_01` | `0.782 m` / `1.289 m` | `0.832 m` / `1.290 m` | Khớp nối thân–chân mượt, không cục nhô |
| Dải xương `head` (`Z`) | `1.407 – 1.700 m` | `1.369 – 1.640 m` | Gắn parent cho node `hair_socket` |
| Scale của `hair_socket` | `(1.0, 1.0, 1.0)` | `(0.9811, 1.0345, 1.0185)` | Dùng chung cả 9 kiểu tóc không xuyên sọ |
| Tam giác / Dung lượng `.glb` | `18,792` tris (`1.075 MB`) | `17,472` tris (`1.019 MB`) | Chưa nén Draco |

### 2.2. Quy tắc Đồng phục & Thương hiệu VNU-HCM

1. **Bám 3 mẫu gốc `HinhanhgameUSSH/dongphuc-*.jpg`:** `polo_blue_collar`, `polo_white_collar`, `pe_navy`.
2. **Dáng áo:** Áo polo mặc **buông tự nhiên ngoài quần** (cấm bóp eo giả sơ vin).
3. **Cổ áo & ống tay:** Phải là dải hình học liền mạch ôm đủ 360° quanh cổ và bắp tay (cấm cắt mảnh trước/sau).
4. **Quần:** **Cả Nam và Nữ đều mặc quần thể dục dài cùng kiểu** (`mat_uniform_bottom`). Cấm cho nhân vật nữ mặc quần đùi.
5. **Logo ngực trái (dùng file thật):**
   - Áo trắng: `HinhanhgameUSSH/VNUHCM_logo.svg` (có nền trắng).
   - Áo xanh/navy: `HinhanhgameUSSH/logo_vnu.png` (PNG trong suốt không dính nền).
   - Tuyệt đối không tự vẽ chữ/biểu tượng giả thay logo.

### 2.3. Hệ thống Xương, Shape Keys & Vật liệu PBR Đã hiệu chuẩn

- **Armature:** 1 bộ khung duy nhất **`arm_student`** gồm **23 xương**: `root`, `pelvis`, `spine_01..03`, `neck_01`, `head`, `clavicle_{l,r}`, `upperarm_{l,r}`, `lowerarm_{l,r}`, `hand_{l,r}`, `thigh_{l,r}`, `calf_{l,r}`, `foot_{l,r}`, `ball_{l,r}`. Tối đa 4 bone/vertex.
- **Shape Keys khuôn mặt (mesh body):** `Basis`, `blink`, `smile`, `young_face`.
- **Material Slots chuẩn:**

| Slot | Roughness | Metallic | Specular | Coat | SSS | Ghi chú |
|---|---:|---:|---:|---:|---:|---|
| `mat_skin` | `0.50` | `0.0` | `0.30` | `0.0` | `0.12` | Texture `1024 px` warm youthful skin |
| `mat_eye` | `0.08` | `0.0` | `0.50` | `0.35` | `0.0` | Texture `512 px` mắt nâu đậm + `catchlight` |
| `mat_hair` | `0.58` | `0.0` | `0.24` | `0.0` | `0.0` | Đen mịn mặc định `#161418` (không bóng ánh kim) |
| `mat_uniform_top` | `0.78` | `0.0` | `0.16` | `0.0` | `0.0` | Vải cotton mờ mịn (`1024 px`) |
| `mat_uniform_bottom` | `0.78` | `0.0` | `0.18` | `0.0` | `0.0` | Quần thể dục dài xanh navy |
| `mat_accent` | `0.62` | `0.0` | `0.24` | `0.0` | `0.0` | Cổ áo, sọc chéo, dây buộc tóc (`512 px`) |
| `mat_shoes` / `shoe_*` | `0.45–0.60` | `0.0` | `0.50` | `0.0` | `0.0` | Giày thể thao trắng / xanh / xám |

### 2.4. Danh mục 11 Kiểu tóc Đen Modular Hiện hành (`F4`, `M1`–`M6`, `H6`–`H9`)

Tất cả đặt gốc tại tâm sọ `(0, 0, 0)`, khớp khít `hair_socket` (không ghi đè file gốc). *(Đã tinh gọn bộ thư viện về 11 mẫu đạt chuẩn mượt `F4`.)*

- **Nữ (5 kiểu):** **`F4`** (`hair_free_04_long_wavy_girl` — chuẩn vàng mượt mà) + **`H6`–`H9`** (`hair_06_low_ponytail_short`, `hair_07_high_twintails`, `hair_08_low_twin_buns`, `hair_09_half_up_long` kèm dây buộc `mat_accent`).
- **Nam (6 kiểu đặc trưng barber — v6):** **`M1`** Ivy League (`hair_m01_ivy_league`) · **`M2`** Side Part 7/3 (`hair_m02_side_part`) · **`M3`** Undercut (`hair_m03_undercut`) · **`M4`** Layer Hàn Quốc (`hair_m04_korean_layer`) · **`M5`** Mullet (`hair_m05_mullet`) · **`M6`** Short Quiff (`hair_m06_short_quiff`).

### 2.5. Chuẩn Tóc Điêu Khắc Nguyên Khối & Gợn Lọn Theo Hướng Chải (`F4` Benchmark — v2.2 / v6)

Sau khi người dùng đánh giá `F4` đạt chuẩn thẩm mỹ mượt mà, dự án nâng cấp quy trình lên **v6 (Style-Driven Strand-Flow + Gravity Drape)**:

- **Số liệu đo thật từ `F4` (Chuẩn vàng):** `components = 1`, `open_edges = 0`, `10,124` tris, `avg_edge = 14.97 mm`; độ phồng đỉnh `+3.06 cm`, rộng ôm thái dương/má `4.7–6.9 cm`, độ dày `2.0–3.3 cm`, mở thoáng hốc mặt trước, vật liệu đen mịn `Roughness 0.54`, `Specular 0.25`, `Coat 0.0`.
- **Quy trình 5 bước bắt buộc:**
  1. **Big-to-Small Clay Masses:** Dựng đại khối bằng dome kín nước, dải lọn tròn dày (`tip_roundness`, không mũi kim 1 đỉnh), tấm drape liền mạch và ovoid mềm.
  2. **Voxel Remesh Fusion (`3.2–4.2 mm`):** Hòa tan toàn bộ khối chồng lắp thành **1 khối clay liền mạch** (dùng `3.2 mm` cho fade gọn tóc nam).
  3. **Multi-Pass Smooth:** Làm mịn đa lượt (`SMOOTH` + `CORRECTIVE_SMOOTH`) để đường cong rủ xuống êm như lụa.
  4. **Style-Driven Directional Strand-Flow Carving & Parting Valley:** Thay rãnh múi bí ngô đối xứng (`sin(k*phi)`) bằng **điêu khắc gợn lọn nhẹ (`1.2–2.2 mm`) bám đúng hướng chải/độ rủ từng kiểu tóc** trên cùng 1 khối `components = 1` + rãnh ngôi tóc mềm (`~3–4 mm`).
  5. **Precision Hollow Cavity Boolean + Decimate (`7,000–10,500` tris):** Khoét hốc sọ (`+2.6 mm`), hốc mặt/hàm/cổ và túi tai; đảm bảo fade hai bên gọn (`5–11 mm`), lộ tai rõ cho tóc nam, có độ rủ trọng lực tự nhiên ở mái/đuôi Mullet.
- **Tự kiểm định Gương mặt Pixar (bước cải tiến tiếp theo):** Áp dụng rubric `scenario-blender-sculpting` + `scenario-blender-texturing-shading`: mí trên che nhẹ ~12–15% đỉnh tròng đen (tránh ánh mắt trợn), tinh gọn mũi/tầng mặt dưới/tai, thêm sắc hồng ấm giải phẫu ở má–mũi–tai–môi.
- **Hệ sinh thái Skill hiện hành (`45` skill):** **`3` skill dự án `ussh-*` (ưu tiên cao nhất)** + **`42` skill kỹ thuật cộng đồng** (gồm bộ `EL4CTEO/blender-skills` Blender 5.3 headless QA/export & 7 skill `scenario-labs/skills` Blender Expert cho phê bình thẩm mỹ sculpting/hair/shading/lookdev).

---

## Phần 3: Kiểm định Toàn diện Bộ Skill (25 → 21 Skill)

Sau đợt rà soát toàn bộ `SKILL.md` và `skills-lock.json`, phát hiện thêm **4 skill bên thứ ba gây xung đột / trùng lặp / lỗi liên kết** và **1 skill dự án đã lỗi thời**:

### 3.1. Đã gỡ bỏ / Thay thế (5 skill)

| Skill | Nguồn | Hành động | Lý do cụ thể |
|---|---|---|---|
| `ussh-pixar-nintendo-character` | Dự án | **Thay thế** → `ussh-stylized-character` | Khóa tỷ lệ cũ `4.2–4.6` đầu kiểu Pixar *Luca*, thiếu quy tắc Base-Mesh-First, quần dài nữ, logo VNU thật và `hair_socket` |
| `threejs-ghibli-sky-clouds` | `nicksonthc/ghibli-threejs` | **Gỡ bỏ** | Ép bầu trời/mây Ghibli tím–kem–ngọc anime, còn trỏ tới các skill Ghibli đã bị xóa (`threejs-ghibli-toon-shading`, `threejs-postprocessing-anime-grade`) |
| `environment-artist` | `arjun988/blender-skills` | **Gỡ bỏ** | Bắt đặt tên Unreal `SM_Env_*`, gợi ý *horror/peeling paint/barricades*, trùng chức năng với `ussh-realphoto-stylized-environment` |
| `asset-optimization` | `arjun988/blender-skills` | **Gỡ bỏ** | Bắt dùng tiền tố `SM_`, `MAT_`, `COL_Collision`; chứa link hỏng `../references/*`; đã được thay bằng `CONTRACT.md` + `ussh-design-qa-workflow` |
| `export-pipeline` | `arjun988/blender-skills` | **Gỡ bỏ** | Thiên về FBX/Unreal/Unity (`SM_Asset_COL`), link hỏng `../references/validation-checklist.md`; đã được thay bằng `CONTRACT.md` + `threejs-blender-glb-pipeline` |

### 3.2. Giữ lại có Giới hạn phạm vi / Scope Guard (4 skill)

| Skill | Nguồn | Phần ĐƯỢC dùng | Phần BỊ ghi đè bởi Art Bible / `CONTRACT.md` |
|---|---|---|---|
| `threejs-blender-glb-pipeline` | `nicksonthc/ghibli-threejs` | Pitfalls glTF (vertex-color alpha, UV flip, custom normals), nén Draco/WebP, `Box3` grounding | Bỏ kiến trúc single-HTML, bỏ gợi ý tự nặn nhân vật procedural bằng script |
| `rigging` | `arjun988/blender-skills` | Nguyên lý weight paint (max 4 bone/vertex), IK/FK, kiểm tra biến dạng | **Ghi đè** tiền tố `ARM_` → **`arm_student`** |
| `animation` | `arjun988/blender-skills` | Chu kỳ walk/run/idle, NLA, graph editor, root motion | **Ghi đè** tiền tố `AN_` → **lowercase** (`idle`, `walk`, `run`, ...) |
| `vegetation-artist` | `arjun988/blender-skills` | Tối ưu LOD tán cây, vertex color gió | Tán cây bo tròn kiểu Việt Nam theo `ussh-realphoto-stylized-environment` |

### 3.3. Giữ nguyên Kỹ thuật thuần (14 skill)

- **Backend (1):** `colyseus`.
- **Three.js Core (10):** `threejs-fundamentals`, `threejs-react-three-fiber`, `threejs-lighting`, `threejs-materials`, `threejs-textures`, `threejs-loaders`, `threejs-animation`, `threejs-shaders`, `threejs-postprocessing`, `threejs-performance`.
- **Three.js QA / Lighting / Profiling (3):** `threejs-headless-visual-verification`, `threejs-webgl-performance-profiling`, `threejs-day-cycle-lighting`.

**Tổng cộng hiện hành:** **`21` skill** (`3` skill dự án `ussh-*` + `18` skill kỹ thuật bên thứ ba khớp 1-1 với `skills-lock.json`).

---

## Phần 4: Tối ưu Luồng làm việc cho Agent (Workflow Playbook v2.0)

```mermaid
flowchart TD
    A["Brief & Reference Lock (HinhanhgameUSSH / 4-view sheets)"] --> B["Read Rules & Contract (Art Bible v2.0 + CONTRACT.md)"]
    B --> C{"Loại asset?"}
    C -->|"Nhân vật / Tóc / Đồng phục"| D["Base-Mesh-First (_hairless.blend / _v1.blend)"]
    C -->|"Kiến trúc / Prop / Cây"| E["Hybrid Blender (MCP + Python Scripts)"]
    D --> F["Modular Socket Build (cranium_fit.json + hair_socket)"]
    E --> G["Bevel & Palette Check (Master Harmonized Palette)"]
    F --> H["Self-QA Render & Inspect via read_file (5-6 góc + Cavity/Fitted)"]
    G --> H
    H -->|"Phát hiện lỗi"| I["Tự sửa (normal, khe hở, clipping, sheen)"]
    I --> H
    H -->|"Đạt"| J["Ghép Annotated Contact Sheet (mã H1..H9, tris, KB)"]
    J --> K["Export GLB Y-up + Nén Draco/WebP -> Three.js / Playwright QA"]
```

### 7 Bài học thực chiến đã chuẩn hóa thành quy tắc cho Agent

1. **Base-Mesh-First thay vì procedural humans:** Tách rõ vai trò — nghệ thuật/dáng người đi từ base `.blend` chuẩn (giúp giảm 90% số lượt sửa lỗi vô ích); Python headless làm giỏi khâu cấu trúc hóa (làm mịn ellipsoid sọ, vỏ tóc rỗng đôi, gắn socket, dựng kiến trúc/prop, export hàng loạt).
2. **Non-Destructive Versioning:** Không bao giờ ghi đè `*_v1.blend` hoặc thư mục tài nguyên gốc (`HinhanhgameUSSH/`, `human-base-meshes-bundle-v1.4.1/`, `Universal Base Characters[Standard]/`).
3. **Metadata & Socket Contract:** Dùng `cranium_fit.json` + `hair_socket` thay vì hardcode offset riêng cho từng nhân vật — mọi kiểu tóc mới tự động vừa cả Nam lẫn Nữ.
4. **Vòng lặp Self-QA bắt buộc trước khi trả kết quả:** Agent phải tự mở PNG render (kể cả góc sau lưng, đỉnh đầu, lòng hõm và lắp thử lên base) bằng `read_file` để phát hiện sớm normal ngược, khe hở viền trán, tóc bóng bạc hoặc ảnh cắt mất đỉnh đầu.
5. **Annotated Contact Sheet cho người dùng:** Luôn xuất bảng ảnh tổng hợp ghi rõ mã (`H1`–`H9`), góc nhìn, tris và KB để người dùng phản hồi chính xác trong một câu (ví dụ: *"giảm độ nhọn mái H1, tăng độ phồng búi H8"*).
6. **Guardrail kỹ thuật Blender 5.3 + Windows PowerShell 5.1:**
   - Viết logic Python nhiều dòng vào file `.py` thay vì truyền chuỗi thoát dấu dài trong `--python-expr`.
   - Trong Windows PowerShell 5.1 không dùng `&&`/`||` (dùng `;` và kiểm tra `$LASTEXITCODE`).
   - Khi nối **Blender Lab MCP**, tuyệt đối không gọi `bpy.ops.wm.read_factory_settings()`.
   - Sau khi lấp lỗ cong bằng `bmesh`, luôn kiểm tra normal hướng ra ngoài bằng tích vô hướng với tâm khối.
7. **Vệ sinh Git & Workspace:** Đã bổ sung `__pycache__/` và `*.pyc` vào `.gitignore`; không bao giờ stage ảnh preview tạm hay gói tài nguyên bên thứ ba lớn khi chưa có chỉ định; luôn chạy `git diff --cached --name-only` trước mỗi commit.
