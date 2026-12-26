# Blender → Three.js Asset Contract (`CONTRACT.md`)

**Dự án:** USSH Virtual Sports Arena  
**Phiên bản:** 2.0 (27/12/2026) — Đồng bộ Art Bible v2.0 (`Stylized Vietnamese Youth PBR`, `5.5–6.2` đầu, hệ tóc modular `hair_socket`)  
**Công cụ:** Blender 5.3.1 (Hybrid: Blender Lab MCP + Headless Python) → `.glb` → Three.js / R3F

Tài liệu này là **hợp đồng kỹ thuật duy nhất** cho mọi mô hình `.blend` / `.glb` đưa vào game. Mọi asset mới hoặc nâng cấp đều phải đạt các điều kiện dưới đây trước khi xuất file.

---

## 1. Đơn vị & Hệ tọa độ

| Thuộc tính | Trong Blender | Sau khi xuất glTF / Three.js (`+Y Up`) |
|---|---|---|
| Đơn vị | `1 BU = 1 mét` (Metric, Scale `1.0`) | `1 unit = 1 mét` |
| Trục lên (Up) | `+Z` | `+Y` |
| Hướng mặt trước (Front) | `-Y` (quay về phía camera mặc định) | `+Z` |
| Quy đổi tọa độ | `(bx, by, bz)` | `(bx, bz, -by)` |
| Grounding (tiếp đất) | Đáy thấp nhất tại **`Z = 0`**, tâm X/Y ở `(0, 0)` | Đặt bằng `Box3` tại `y - box.min.y` |
| Modular Hair (`hairs/*.glb`) | Gốc tọa độ tại **tâm sọ chuẩn `(0, 0, 0)`** | Gắn trực tiếp làm con của node **`hair_socket`** |

> **Lưu ý chuyển đổi từ Babylon.js:** Three.js khớp hệ tọa độ gốc **Right-Handed Y-up** của glTF. Không dùng phép lật trục `-X` của pipeline Babylon cũ cho scene Three.js mới.

---

## 2. Quy ước đặt tên (Cấm tiền tố Unreal `SM_` / `ARM_` / `COL_` / `MAT_` / `AN_`)

| Loại | Tiền tố | Ví dụ |
|---|---|---|
| Nhân vật / bộ phận modular | `char_` | `char_student_male_hairless`, `char_hair_01_spiky_quiff` |
| Khung xương (Armature) | `arm_` | `arm_student` |
| Kiến trúc môi trường | `env_` | `env_arena_roof`, `env_curved_stair`, `env_bleacher_tier` |
| Đạo cụ & thiết bị thể thao | `prop_` | `prop_futsal_goal`, `prop_basketball_hoop`, `prop_stadium_seat` |
| Cây cối / thực vật | `veg_` | `veg_campus_tree`, `veg_campus_bush`, `veg_grass_tuft` |
| Vật liệu (Material) | `mat_` | `mat_skin`, `mat_eye`, `mat_hair`, `mat_uniform_top`, `mat_uniform_bottom`, `mat_accent`, `mat_shoes` |
| Mesh va chạm (nếu tách riêng) | `col_` | `col_stair_ramp`, `col_arena_walls` |
| Animation clip / action | lowercase | `pose_relaxed`, `idle`, `walk`, `run`, `jump`, `sit`, `wave`, `clap`, `cheer`, `dance` |

---

## 3. Ngân sách Hiệu năng (Mục tiêu Sảnh chung 100 người chơi)

| Nhóm Asset | Tam giác tối đa (Tris) | Kích thước `.glb` (chưa Draco) | Ghi chú |
|---|---:|---:|---|
| Nhân vật gốc không tóc (`*_hairless.glb`) | `15,000 – 20,000` | `1.0 – 1.2 MB` | Thực tế: Nam `18,792` (`1.075 MB`), Nữ `17,472` (`1.019 MB`) |
| Kiểu tóc đen modular (`hairs/hair_XX_*.glb`) | `4,000 – 7,500` | `0.12 – 0.18 MB` | Thực tế: `5,216 – 7,064` tris (`125 – 169 KB`) |
| Tổ hợp avatar hoàn chỉnh (body + hair) | `<= 26,000` | `<= 1.5 MB` *(raw)* | `<= 0.5 MB` sau khi nén Draco + WebP |
| NPC trang trí / khán giả xa (LOD1) | `2,500 – 5,000` | `<= 0.8 MB` | Instancing/LOD tick giảm tần suất |
| Kiến trúc hero (mái vòm, cầu thang cong) | `15,000 – 45,000` | `<= 2.0 MB` | Giữ đường cong mượt + bevel hero |
| Prop đơn lẻ (khung thành, trụ rổ, ghế đá) | `500 – 4,000` | `<= 0.5 MB` | Ưu tiên `InstancedMesh` cho vật lặp |
| Ghế khán đài / vật lặp hàng trăm lần | `150 – 600` | `<= 0.1 MB` | Dùng chung 1 mesh qua `InstancedMesh` |
| Cây khuôn viên (instanced 20–40×) | `2,000 – 8,000` | `<= 0.8 MB` | Spherical/blended normals, shadow group |
| Texture tối đa | `512 – 1024 px` | `<= 2048 px` (atlas) | Không nhúng ảnh 4K thừa cho web |

---

## 4. Hợp đồng Khung xương, Shape Keys & Attachment Modular (`hair_socket`)

### 4.1. Khung xương `arm_student` (23 xương chuẩn)
`root`, `pelvis`, `spine_01`, `spine_02`, `spine_03`, `neck_01`, `head`, `clavicle_{l,r}`, `upperarm_{l,r}`, `lowerarm_{l,r}`, `hand_{l,r}`, `thigh_{l,r}`, `calf_{l,r}`, `foot_{l,r}`, `ball_{l,r}`.
- Tối đa **4 bone influences / vertex**, trọng số đã chuẩn hóa.
- Action mặc định hiện tại: `pose_relaxed`.

### 4.2. Shape Keys khuôn mặt (trên mesh body)
- Bắt buộc giữ nguyên: **`Basis`**, **`blink`**, **`smile`**, **`young_face`**.
- Mọi thao tác làm mịn sọ trên bản `_hairless` phải đồng bộ tọa độ đỉnh vùng sọ trên **cả 4 shape keys**.

### 4.3. Socket & Thông số khớp sọ (`assets-src/blender/character_pipeline/cranium_fit.json`)

| Bản nhân vật | Tâm sọ `(x, y, z)` | Bán kính `(rx, ry, rz)` | `hair_socket` (gắn xương `head`) Scale | `open_scalp_edges` |
|---|---|---|---|---:|
| Nam (`char_student_male_hairless`) | `(0.0, -0.020, 1.576)` | `(0.106, 0.116, 0.108) m` | `(1.0, 1.0, 1.0)` | **`0`** |
| Nữ (`char_student_female_hairless`) | `(0.0, -0.025, 1.522)` | `(0.104, 0.120, 0.110) m` | `(0.9811, 1.0345, 1.0185)` | **`0`** |

- Mọi tóc modular (`hairs/hair_XX_<slug>.glb`) phải có **lòng hõm đôi (`+2.6 mm`)** khớp sọ chuẩn Nam (`1.0×`). Khi gắn lên Nữ, node `hair_socket` tự động scale khớp sọ mà không xuyên mesh.

---

## 5. Hợp đồng Slot Vật liệu & Giá trị PBR Đã Hiệu chuẩn

Mọi file `.glb` nhân vật phải tách rõ tên material (không dùng ngưỡng RGB đoán màu khi runtime):

| Slot | Roughness | Metallic | Specular | Coat | SSS | Mô tả |
|---|---:|---:|---:|---:|---:|---|
| `mat_skin` | `0.50` | `0.0` | `0.30` | `0.0` | `0.12` | Da mặt, tay, chân (`1024 px`) |
| `mat_eye` | `0.08` | `0.0` | `0.50` | `0.35` | `0.0` | Nhãn cầu nâu đậm có `catchlight` (`512 px`) |
| `mat_hair` | `0.58` | `0.0` | `0.24` | `0.0` | `0.0` | Tóc đen mịn mặc định `#161418` (không bóng bạc) |
| `mat_uniform_top` | `0.78` | `0.0` | `0.16` | `0.0` | `0.0` | Áo polo buông ngoài quần + logo VNU-HCM thật |
| `mat_uniform_bottom` | `0.78` | `0.0` | `0.18` | `0.0` | `0.0` | Quần thể dục dài (áp dụng cho cả Nam & Nữ) |
| `mat_accent` | `0.62` | `0.0` | `0.24` | `0.0` | `0.0` | Cổ áo, sọc chéo, dây cột tóc |
| `mat_shoes` / `shoe_*` | `0.45–0.60` | `0.0` | `0.50` | `0.0` | `0.0` | Giày thể thao bo tròn (trắng / xanh / xám) |

---

## 6. Checklist Nghiệm thu Trước khi Xuất (Pre-Export Gate)

- [ ] `Transform` đã Apply (`Location` đúng pivot, `Rotation 0,0,0`, `Scale 1,1,1`).
- [ ] Không có face lật normal (kiểm tra dot-product hướng ra ngoài đối với vòm sọ lấp bằng `bmesh`), loose vertices, hay z-fighting.
- [ ] Đúng chuẩn màu **Master Harmonized Palette** trong `.agents/rules/art-direction-and-workflow.md`.
- [ ] Đã tự mở kiểm tra ảnh render bằng `read_file`:
  - Kiến trúc & prop: **3 góc** (`Front -Y`, `3/4`, `Back +Y`).
  - Nhân vật `_hairless`: **5 góc** (`Front`, `3/4`, `Side`, `Back`, `Top-Down`) + xác nhận `open_scalp_edges = 0`.
  - Tóc modular: **6 góc** (`Front`, `Right`, `Back`, `Left`, `Hollow Cavity / hõm`, `Fitted trên Nam & Nữ`).
- [ ] Ghép **annotated contact sheet** (ghi rõ mã `H1`–`H9`, góc nhìn, tris, KB) trước khi trình bày.
- [ ] Lưu file nguồn `.blend` tại `assets-src/blender/scenes/` (hoặc `scenes/hairs/`).
- [ ] Xuất `.glb` tại `apps/web/public/assets/models/` (hoặc `models/hairs/`).
