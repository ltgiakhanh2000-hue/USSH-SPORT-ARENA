# Bộ Quy Chuẩn Thiết Kế Tóc Thống Nhất — Stylized Pixar Sculpted Velvet Hair (v4.0)

**Ngày chốt:** 01/01/2027  
**Trạng thái:** **Chuẩn sản xuất hiện hành** — áp dụng thống nhất cho toàn bộ tóc Nam (`M1–M4`, `P1–P3`) và Nữ (`F1–F4`), trừ mẫu benchmark gốc `hair_free_04_long_wavy_girl` được bảo tồn nguyên bản.  
**Phạm vi:** `assets-src/blender/pixar_hair/` · `apps/web/public/assets/models/hairs/`  
**Liên kết liên quan:** [05-artstyle-analysis-and-character-pipeline-v2.md](./05-artstyle-analysis-and-character-pipeline-v2.md) · [06-anime-hair-style-and-agent-guide.md](./06-anime-hair-style-and-agent-guide.md) · [ussh-stylized-character](../../.agents/skills/ussh-stylized-character/SKILL.md)

---

## 1. Phong cách thẩm mỹ thống nhất (Unified Aesthetic)

> **Tất cả các kiểu tóc nam và nữ trong USSH Virtual Sports Arena phải đọc được như cùng một bộ sản phẩm từ một họa sĩ tạo hình Pixar/Stylized.**

| Thuộc tính | Thông số chuẩn thống nhất | Lý do / Ghi chú |
| :--- | :--- | :--- |
| **Mặt cắt lọn tóc** | **12-vert fluted smooth cross-section** (`_sculpted_flute_profile`) | Có sống giữa mềm (AO `1.00`), 2 rãnh chải dọc dịu (AO `0.84`), mép vát lông vũ & mặt dưới lõm ôm sọ (AO `0.58–0.65`). |
| **Shading** | **Smooth shading thuần (`f.smooth = True`)** | **Cấm `set_sharp_from_angle` / bevel sắc 54–64°** (thử nghiệm `hair_sculpt_v4` đã bị loại bỏ vì trông như đá tảng/giấy gấp). |
| **Độ dày & độ phồng khối** | `thickness = 0.018–0.030 m` (tóc mái chính/khối sau/đuôi dày); lọn tỉa nhỏ `0.016–0.018 m` | Tạo cảm giác tóc dày mềm, bồng bềnh kiểu Pixar thay vì các dải ruy-băng mỏng. |
| **Hình khối rãnh & sống** | `crest = 0.22–0.27`, `flute = 0.05–0.08`, `mid_swell = 0.22–0.28`, `cup = 0.12–0.18` | Rãnh chải mượt, không cắt khía sắc cạnh; phồng ở giữa thân lọn rồi thu gọn êm. |
| **Đầu lọn (`tip`)** | `soft_tip=True` (`tip_w ≥ 0.22–0.34`, `tip_th ≥ 0.30–0.36`, `taper_pow ≤ 0.78`) | Loại bỏ hoàn toàn đầu nhọn kim đen (răng cưa/chổi lau sàn). |
| **Chất liệu PBR** | `1024×1024` **Velvety Charcoal-Espresso** (`#131216 → #201E25`) | `Roughness 0.45–0.58`, `Specular 0.26`, `Coat 0.0` (không bóng nhựa tím); texture sợi chải dọc + normal map hướng dọc `Strength 0.38`. |
| **Màu phụ kiện (`mat_accent`)** | **Xanh cobalt–navy USSH `#2B5BB8`** (slot `material_index=1`) | Kẹp tóc (F1), dây buộc (F2, F3, F4) tạo nhận diện đồng phục thể thao. |
| **Ambient Occlusion & UV** | Vertex color **`Col`** (AO nướng sẵn) + **`UVMap`** theo hướng sợi | Không dùng alpha card, không để Subsurf chưa bake. |
| **Kỹ thuật tạo hõm** | **Closed Hollow Double-Walled Shell** (manifold kín) | Không lỗ hở, không mặt ngược, ôm sọ và che kín gờ trán khi lắp vào `hair_socket`. |

---

## 2. Giải phẫu sọ & tai đo đạc thực tế (`POSE` mode)

Mọi tọa độ dùng hệ trục gốc: **`+Z` lên trên · `-Y` trước mặt · `+X` bên trái nhân vật (phía phải người xem ở góc `FRONT`) · `±180°` sau đầu**. Tọa độ được lấy trực tiếp từ mesh `_hairless.blend` ở **`POSE` mode**.

### 2.1. Thông số sọ & `hair_socket` (`cranium_fit.json`)

| Nhân vật | Chiều cao | Tâm sọ `O` `(x, y, z)` m | Bán kính `(rx, ry, rz)` m | `socket_scale` |
| :--- | :---: | :---: | :---: | :---: |
| **Nam (`char_student_male_hairless.blend`)** | `1.679 m` | `(0.000, -0.020, 1.57325)` | `(0.106, 0.116, 0.10525)` | `(1.0000, 1.0000, 1.0000)` |
| **Nữ (`char_student_female_hairless.blend`)** | `1.633 m` | `(0.000, -0.025, 1.52200)` | `(0.104, 0.120, 0.11000)` | `(0.9811, 1.0345, 1.0451)` |

### 2.2. Tọa độ vành tai thật (`+X`, đối xứng sang `-X`)

| Vùng tai | Nam (`char_student_male_hairless`) | Nữ (`char_student_female_hairless`) |
| :--- | :--- | :--- |
| **Vành trước (Anterior / Tragus)** | `az ≈ 81°–90°` (`el = -42°..+3°`) | `az ≈ 81°–90°` (`el = -42°..0°`; chú ý cong má ở `az 63°–72°` khi `el ≤ -12°`) |
| **Vành trên (Superior Helix)** | `el ≈ +9°..+12°` (`z ≈ +0.018..+0.022 m`, `az 96°–120°`) | `el ≈ +6°..+9°` (`az 96°–114°`, đỉnh `6.2 mm` tại `el=+9°, az=105°`; trống phía trên `el=+12°`) |
| **Vành sau (Posterior Helix)** | `az ≈ 126°–135°` (xuống `el ≈ -45°`) | `az ≈ 123°–132°` (`el = -39°..-6°`, thu gọn `120°` ở `el=0°`, `111°` ở `el=+9°`) |
| **Ghi chú bất đối xứng quan trọng** | Tai hai bên đối xứng chuẩn | **Mắt trái `+X` của nhân vật nữ nhô trước ~`7.9 mm`** hơn mắt `-X` → giữ `clearance ≥ 0.0064–0.0068 m` cho tóc mái phía trước. |

> **Cảnh báo đơn vị cực kỳ quan trọng:** Trong `sculpt_engine.py`, hàm `build_sculpted_crown_shell` nhận `hairline_pts` theo dạng **`(az_abs_deg, z_METERS)`**, **KHÔNG phải góc `el` (độ)**.

---

## 3. Tám quy tắc thiết kế cốt lõi (8 Unified Core Rules)

### Quy tắc 1 — Một luồng chải thống nhất (One Converging Flow)
Mỗi kiểu tóc xác định **1 hướng chảy chính** (ví dụ: vuốt về sau, rẽ 7/3 đổ sang hai bên, hoặc gom về dây buộc). Toàn bộ lọn phụ ở thái dương, sau đầu và gáy phải **hội tụ về hướng chính**, tuyệt đối không chèn dải tóc đi ngược hướng hay gãy khúc tại gáy.

### Quy tắc 2 — Giới hạn 2–3 lọn bản rộng cho mỗi hướng phụ (Broad Clumps First)
Trên cùng một hướng chải, chỉ dùng **2–3 lọn bản rộng (`width 0.056–0.088 m`)** thay vì xé nhỏ thành hàng chục sợi rời rạc. Lọn rộng giữ được hình khối silhouette sạch, mượt và giảm hẳn cảm giác rối/chổi lau sàn.

### Quy tắc 3 — Mái bám chân tóc thật, che kín viền cap (Hairline-Anchored Rim Concealment)
Mái phải đủ **rộng và dài** để che hoàn toàn gờ cắt trước trán của lớp shell nền (`L0`). Khi là kiểu mái dựng/crop (`M1`), xếp theo từng tầng chồng vảy (shingled rows) từ chân tóc lên đỉnh; không để khoảng trống lộ viền hõm đen trên trán.

### Quy tắc 4 — Mái mọc liền mạch từ vòm đỉnh & hàn kín đường ngôi (Continuous Root & Sealed Part Line)
Mọi lọn mái phải bắt đầu **cao trên vòm đỉnh (`skull_pt`)** và cắm gốc `root_embed = 0.0055–0.0068 m` vào trong shell nền, đi sát bề mặt trước khi phồng ra ngoài. Đường ngôi dùng rãnh nông (`part_depth = 0.0022–0.0028 m`) kết hợp **chồng lấn chân lọn hai bên** + lọn nâng đỉnh (`_add_female_crown_lift` / crown crest) để không lộ da đầu hay đứt gãy đường ngôi.

### Quy tắc 5 — Tầng phủ liền mạch Đỉnh → Sau đầu → Gáy (Full Crown-to-Nape Carpet)
Không để cảnh "sau gáy nhiều lọn nhưng đỉnh đầu tròn trơn" hoặc ngược lại. Luôn chạy dải lọn dài liên tục từ vùng đỉnh sau (`el 66°–78°`) kéo xuyên qua gáy (`el -18°..-32°` hoặc tới vai với tóc nữ), kết hợp lớp đệm `add_under_curtain` bên dưới để triệt tiêu mọi khe hở.

### Quy tắc 6 — Ôm sát giải phẫu vành tai (Snug Anatomical Ear Hugging)
- **Nam:** Tóc mai (`add_pixar_sideburns`) đặt đúng tại `az_top=73° → az_bot=81°` (`el 16° → -26°`) sát tragus, cộng cầu tóc vòng sau tai (`az 108° → 166°`) hòa vào gáy. Không đặt lơ lửng phía trước má (`az 50°–60°`).
- **Nữ:** Tóc mai ôm má (`D`) và dải vén tai (`F1`) uốn sát vành tai đo đạc (`az 81°–90°` phía trước, vượt trên `el +6°..+9°`, bọc sau `az 123°–132°`) để tai lộ tự nhiên (khi vén) hoặc được che mềm (khi xõa/buộc) mà không hở khe má hay xuyên vành tai.

### Quy tắc 7 — Nếp gấp phân đoạn Pixar (Segmented Folds `fold_tension`)
Các lọn uốn mạnh hoặc vuốt dựng không nên là một cung tròn hoàn hảo đều đặn; sử dụng `_piecewise_fold_spine(..., tension=fold_tension)` để bẻ nếp gấp có độ căng dứt khoát tại các điểm điều khiển (`pts[k]`):
- **Lọn dấu phẩy rủ (`comma wisp`):** 1 lọn mảnh duy nhất mỗi bên (`width 0.044–0.046 m`, `fold_tension = 0.64–0.78`).
- **Lọn vuốt ngược/đổ bên chính:** 2–3 lọn bản to tách bạch rõ vai trò (`width 0.062–0.078 m`, `fold_tension = 0.56–0.76`).
- **Dải gom về dây buộc / sóng sau đầu:** nếp mềm hơn (`fold_tension = 0.42–0.48`) để giữ độ uyển chuyển.

### Quy tắc 8 — Bất đối xứng có chủ đích & Giữ nét nữ tính (Asymmetry & Female Rules)
- Kiểu rẽ ngôi lệch (`M2`, `M4`, `F1`, `F4`) ưu tiên tỷ lệ **`6/4` hoặc `7/3`** — tuyệt đối tránh chia hai khối giống hệt nhau cứng nhắc khi mẫu gốc bất đối xứng.
- **Tóc nữ (`F1–F4`):** Tuyệt đối không đưa kiểu tomboy; luôn dùng `soft_tip=True`, đuôi/búi dày tròn đầy (`lock_thickness = 0.017–0.0185 m`, `crest = 0.22–0.23`), và giữ phụ kiện xanh cobalt–navy `#2B5BB8` (`mat_accent`).

### Thứ tự xếp lớp hướng tâm chuẩn (`LAYER_LOFT`)

| Lớp | Vai trò | Phạm vi `loft` | Quy tắc chồng lớp |
| :---: | :--- | :---: | :--- |
| **`L0_SHELL`** | Vỏ sọ rỗng kín + under-curtain | `0.006 m` | Luôn thấp nhất, che nền cổ và gáy |
| **`L1_BACK_MASS`** | Mảng phủ đỉnh → sau đầu → gáy / sóng dài | `0.014–0.022 m` | Nối dài liên mạch, không ngắt giữa đầu |
| **`L2_SIDE_BLEND`** | Tóc mang tai (E), mai ôm má (D), dải gom (gather) | `0.020–0.026 m` | Ôm sát vành tai, vuốt hòa vào `L1` |
| **`L3_CROWN_BANGS`** | Mái trước (C), sóng ngôi (B), khối đỉnh (A) | `0.024–0.036 m` | Che kín gờ cap, `root_embed ≥ 0.0055 m` |
| **`L4_ACCENT_TOP`** | Lọn nâng đỉnh, sợi nhấn bay trên bề mặt | `0.032–0.042 m` | Nằm trên cùng, tuyệt đối không xuyên `L1/L2` |

---

## 4. Bảng kiểm ĐƯỢC LÀM / CẤM LÀM (Master DO / DON'T)

| Hạng mục | NÊN LÀM (DO) | CẤM LÀM (DON'T) |
| :--- | :--- | :--- |
| **Hình khối & Mũi lọn** | Dùng mặt cắt `12-vert` mịn, `soft_tip=True`, `thickness 0.018–0.030 m`, `crest 0.22–0.27`, `flute 0.05–0.08`. | Dùng `set_sharp_from_angle`, mảng mỏng dẹt như giấy, hoặc mũi nhọn kim đen (`tip_w < 0.14`). |
| **Số lượng lọn** | Gom `2–3` lọn bản rộng cho mỗi hướng phụ, giữ silhouette gọn gàng. | Rải `6–10` sợi nhỏ rời rạc cùng hướng gây cảm giác răng cưa / chổi lau sàn. |
| **Nếp uốn mái** | Dùng `fold_tension 0.50–0.78` để tách nếp gấp bẻ đoạn rõ ràng; phân biệt `1` lọn comma nhỏ với `2–3` lọn vuốt lớn. | Uốn mọi lọn theo cung tròn trơn giống nhau hoặc cho cả khối mái to rủ xuống mặt. |
| **Chân tóc & Ngôi** | Cắm gốc `root_embed 0.0055–0.0068 m` lên vòm `skull_pt`, kéo chồng chân hai bên đường ngôi (`part_depth 0.0022–0.0028 m`). | Đặt điểm đầu lọn mái lơ lửng trước trán ("râu ăng-ten") hoặc để hở khe trắng/đứt đường ngôi. |
| **Vùng sau đầu & Gáy** | Phủ liên tục từ đỉnh sau xuống gáy (`under_curtain` + lọn full-length cùng chiều chảy). | Để đỉnh đầu tròn trơn như bóng bowling trong khi gáy dán dải lọn ngang/ngược hướng. |
| **Tai & Tóc mai** | Đo trực tiếp vành tai ở `POSE` mode; nam `az 73°–81°` + bọc sau `108°–166°`; nữ ôm cong sát trước/trên tai. | Đặt tóc mai lệch xa ra giữa má hoặc để khoảng hở giữa tóc mang và vành tai. |
| **Phụ kiện & Slot vật liệu** | Giữ `mat_hair` slot `0`, `mat_accent #2B5BB8` slot `1`; giữ `hair_free_04_long_wavy_girl` nguyên bản. | Gọi `me.materials.clear()` sau `bm.to_mesh(me)` (làm mất slot `mat_accent` về `0`). |
| **Chất liệu PBR** | `1024px` charcoal-espresso mờ mịn (`Roughness 0.45–0.58`, `Specular 0.26`, `Coat 0.0`), nướng AO vào `Col`. | Dùng alpha card, sheen nhựa bóng loáng, `Coat > 0` hoặc bỏ quên vertex color `Col`. |
| **Kỹ thuật Export & Ngân sách** | Đạt **`≤ 14,500 tris`**, **`NM: 0`**, **`Open: 0`**, có đủ `UVMap` + `Col`, round-trip GLB pass. | Xuất file vượt ngân sách tam giác, dính cạnh hở/non-manifold hoặc chưa kiểm chứng GLB. |

---

## 5. Danh mục 12 GLB sản xuất hiện hành

Thư mục xuất: `apps/web/public/assets/models/hairs/` · File `.blend` nguồn: `assets-src/blender/scenes/hairs/`

### 5.1. Bộ Nam Pixar (7 mẫu — `assets-src/blender/pixar_hair/styles_male.py`)

| Mã | Slug GLB | Phong cách đặc trưng | Tris | GLB (KB) |
| :---: | :--- | :--- | :---: | :---: |
| **P1** | `hair_p01_dinsai_quiff.glb` | Quiff gọn vuốt dựng năng động, bám sát vành tai | `7,984` | `979.4` |
| **P2** | `hair_p02_pixar_hero_part.glb` | Rẽ ngôi Pixar bồng bềnh liền mạch vòm đỉnh | `8,200` | `985.2` |
| **P3** | `hair_p03_wavy_tousled.glb` | Sóng rối tự nhiên dày dặn phủ kín đỉnh → gáy | `8,272` | `987.1` |
| **M1** | `hair_m01_crop_textured.glb` | Crop xếp 3 tầng bám chân tóc dựng phồng | `9,712` | `1,027.2` |
| **M2** | `hair_m02_wavy_comma_perm.glb` | Rẽ 7/3 vuốt sóng comma perm uốn phồng | `9,232` | `1,013.6` |
| **M3** | `hair_m03_swept_pompadour.glb` | Pompadour vuốt ngược động năng | `7,936` | `978.1` |
| **M4** | `hair_m04_middle_part_comma.glb` | Ngôi 6/4 bất đối xứng: `1` comma mảnh + `3` lọn vuốt gấp nếp/bên | `8,992` | `1,007.0` |

### 5.2. Bộ Nữ Pixar Thống Nhất v4 (4 mẫu — `assets-src/blender/pixar_hair/styles_female.py`) + 1 Benchmark gốc

| Mã | Slug GLB | Phong cách đặc trưng | Tris | GLB (KB) | Phụ kiện `mat_accent` |
| :---: | :--- | :--- | :---: | :---: | :--- |
| **F1** | `hair_f01_side_tucked_silky.glb` | Rẽ 7/3 vén 1 bên ôm tai + sóng dài chữ C bản rộng dày | `8,192` | `988.8` | Kẹp tóc xanh cobalt–navy bên `+X` |
| **F2** | `hair_f02_fluffy_twintails.glb` | Mái curtain đối xứng gấp nếp + hai chùm bồng bềnh | `13,460` | `1,175.7` | 2 dây buộc xanh cobalt–navy |
| **F3** | `hair_f03_low_twin_buns.glb` | Mái curtain đối xứng gấp nếp + 2 búi thấp xoáy tròn dày | `12,588` | `1,151.6` | 2 dây buộc xanh cobalt–navy |
| **F4** | `hair_f04_half_up_layered.glb` | Rẽ 7/3 gấp nếp + buộc nửa đầu dày + sóng vai mềm | `12,116` | `1,117.7` | 1 dây buộc xanh cobalt–navy |
| **REF** | `hair_free_04_long_wavy_girl.glb` | Mẫu chuẩn gốc (bảo tồn nguyên vẹn, **không sửa**) | — | `813.6` | — |

---

## 6. Quy trình lặp 2 tốc độ (2-Speed Build & Visual QA)

1. **Vòng nháp nhanh (`--fast` — `520–560px · 16–18 samples`):**
   - Nam: `blender --background --python assets-src/blender/pixar_hair/build_pixar_hairs.py -- --gender male --fast`
   - Nữ: `blender --background --python assets-src/blender/pixar_hair/build_pixar_hairs.py -- --gender female --fast`
   - Ghép sheet chấm điểm:
     - `node assets-src/blender/pixar_hair/compose_male_sheets.mjs`
     - `node assets-src/blender/pixar_hair/compose_female_sheet.mjs`
2. **Kiểm tra chéo thị giác (`read_file` ở độ phân giải cao):**
   - Đối chiếu `assets-src/blender/pixar_hair/previews/sheet_female_4_hairs_annotated.png` song song với `assets-src/blender/pixar_hair/previews/sheet_male_pixar_new_4.png` về độ dày lọn, độ mượt nếp gấp, bóng mờ PBR, vùng tai và khe cổ/trán.
3. **Vòng xuất cuối (bỏ `--fast` — 5 góc gồm `HOLLOW CAVITY`, `640px · 28 samples` + Round-trip GLB):**
   - Chạy `blender --background --python assets-src/blender/pixar_hair/build_pixar_hairs.py` (hoặc thêm `--only M1,F4`) để xuất toàn bộ `.blend` + `.glb`, xác thực tự động `NM: 0 · Open: 0 · UV + Col · tris ≤ 14,500 · Tex: 3–4 · mat_hair (+ mat_accent)`.
4. **Quy tắc an toàn:** Chỉ tạo/sửa file trong phạm vi kiểu tóc yêu cầu; không tự ý động vào `char_student_*_v1.blend`, `hair_free_04_long_wavy_girl`, `SKILL.md`, `character_hair.blend` hoặc `docs/dev-guides/blender-basics-for-dev.md`.
