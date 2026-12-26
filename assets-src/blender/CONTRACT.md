# Blender → Three.js Asset Contract (`CONTRACT.md`)

**Dự án:** USSH Virtual Sports Arena  
**Phiên bản:** 1.0 (26/12/2026)  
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
| Grounding (tiếp đất) | Đáy thấp nhất tại **`Z = 0`**, tâm X/Y ở gốc `(0, 0)` | Đặt bằng `Box3` tại `y - box.min.y` |

> **Lưu ý chuyển đổi từ Babylon.js:** Three.js khớp hệ tọa độ gốc **Right-Handed Y-up** của glTF. Không dùng phép lật trục `-X` của pipeline Babylon cũ cho scene Three.js mới.

---

## 2. Quy ước đặt tên (Cấm tiền tố Unreal `SM_` / `ARM_` / `COL_`)

| Loại | Tiền tố | Ví dụ |
|---|---|---|
| Nhân vật / bộ phận modular | `char_` | `char_student_base`, `char_hair_m01`, `char_uniform_polo_blue` |
| Khung xương (Armature) | `arm_` | `arm_student` |
| Kiến trúc môi trường | `env_` | `env_arena_roof`, `env_curved_stair`, `env_bleacher_tier` |
| Đạo cụ & thiết bị thể thao | `prop_` | `prop_futsal_goal`, `prop_basketball_hoop`, `prop_stadium_seat` |
| Cây cối / thực vật | `veg_` | `veg_campus_tree`, `veg_campus_bush`, `veg_grass_tuft` |
| Vật liệu (Material) | `mat_` | `mat_skin`, `mat_uniform_top`, `mat_ussh_blue`, `mat_concrete_warm` |
| Mesh va chạm (nếu tách riêng) | `col_` | `col_stair_ramp`, `col_arena_walls` |

---

## 3. Ngân sách Hiệu năng (Mục tiêu Sảnh chung 100 người chơi)

| Nhóm Asset | Tam giác tối đa (Tris) | Kích thước `.glb` (chưa Draco) | Ghi chú |
|---|---:|---:|---|
| Nhân vật sinh viên (full body + hair) | `8,000 – 15,000` | `<= 2.5 MB` | Dùng chung Armature & texture atlas |
| NPC trang trí / khán giả xa (LOD1) | `2,500 – 5,000` | `<= 0.8 MB` | Instancing/LOD tick giảm tần suất |
| Kiến trúc hero (mái vòm, cầu thang cong) | `15,000 – 45,000` | `<= 2.0 MB` | Giữ đường cong mượt + bevel hero |
| Prop đơn lẻ (khung thành, trụ rổ, ghế đá) | `500 – 4,000` | `<= 0.5 MB` | Ưu tiên `InstancedMesh` cho vật lặp |
| Ghế khán đài / vật lặp hàng trăm lần | `150 – 600` | `<= 0.1 MB` | Dùng chung 1 mesh qua `InstancedMesh` |
| Cây khuôn viên (instanced 20–40×) | `2,000 – 8,000` | `<= 0.8 MB` | Spherical/blended normals, shadow group |
| Texture tối đa | `512–1024 px` (prop) | `<= 2048 px` (hero/atlas) | Không nhúng ảnh 4K thừa cho web |

---

## 4. Hợp đồng Slot Vật liệu bắt buộc cho Nhân vật

Mọi file `.glb` nhân vật sinh viên phải tách rõ tên material (không dùng ngưỡng RGB đoán màu khi runtime):

- `mat_skin` — da mặt, tay, chân (`roughness 0.55–0.65`)
- `mat_eye` — nhãn cầu bóng có catchlight (`roughness 0.08–0.14`)
- `mat_hair` — khối tóc cách điệu (`roughness 0.42–0.55`)
- `mat_uniform_top` — áo đồng phục (hỗ trợ 3 biến thể VNU-HCM/USSH)
- `mat_uniform_bottom` — quần thể dục / quần short
- `mat_shoes` — giày thể thao bo tròn
- `mat_accent` — cổ áo, sọc chéo, dây buộc, phụ kiện

---

## 5. Checklist Nghiệm thu 3 Góc (Pre-Export Gate)

- [ ] `Transform` đã Apply (`Location` đúng pivot, `Rotation 0,0,0`, `Scale 1,1,1`).
- [ ] Không có face lật normal, loose vertices, hay z-fighting.
- [ ] Đúng chuẩn màu **Master Harmonized Palette** trong `.agents/rules/art-direction-and-workflow.md`.
- [ ] Đã kiểm tra **3 góc render trong Blender**: Front (`-Y`), Three-Quarter (`45°`), Back (`+Y`).
- [ ] Lưu file nguồn `.blend` tại `assets-src/blender/scenes/<slug>.blend`.
- [ ] Xuất `.glb` tại `apps/web/public/assets/models/<slug>.glb`.
