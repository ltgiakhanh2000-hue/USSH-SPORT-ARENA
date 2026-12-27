# Quy Trình Tóc VRoid Studio → Blender Auto-Fit PBR & Luồng Chỉnh Sửa Nhanh 2 Tốc Độ (v4.0)

**Dự án:** USSH Virtual Sports Arena  
**Cập nhật:** 27/12/2026  
**Thay thế:** Pipeline code tay tọa độ tóc cũ (`hair_nam_chan_thuc`, `hair_anime_v2` — giữ lại làm tham chiếu kỹ thuật).

---

## 1. Phân Vai Rõ Ràng: Bạn (VRoid Studio) ↔ Agent (Blender 5.3)

VRoid Studio là phần mềm desktop GUI (không có CLI headless và **không có MCP server**). Do đó sự phối hợp tối ưu nhất là:

| Giai đoạn | Ai làm? | Công cụ | Thời gian |
|---|---|---|---|
| **1. Chọn & chỉnh dáng tóc** (trộn mái / tóc mai / gáy / đuôi ngựa) | **Bạn** *(thao tác trực quan bằng chuột)* | **VRoid Studio** (preset mặc định của Pixiv — miễn phí cho game & thương mại) | ~3–5 phút / kiểu |
| **2. Xuất `.vrm`** thả vào `assets-src/blender/vroid_raw/` | **Bạn** | `Export → Export as VRM` | ~15 giây |
| **3. Tách tóc, khớp sọ USSH (`POSE`), BVH push-out, thêm `scalp_cap`, đổi `MToon → PBR`, tối ưu tris, xuất `.blend`/`.glb`** | **Agent 100% tự động** | `assets-src/blender/vroid_hair_pipeline/fit_vroid_hair.py` (hoặc chỉnh trực quan qua **Blender Lab MCP**) | **6–8 giây (`--fast`)**<br>~25 giây (`--final`) |

> **Lưu ý bản quyền VRoid Studio:** Preset mặc định do Pixiv cung cấp **được phép dùng miễn phí trong game (kể cả thương mại)**. Chỉ **không** tách riêng mesh mặc định để bán lẻ như asset pack độc lập. Nếu dùng thêm asset từ BOOTH của tác giả khác, cần kiểm tra điều khoản riêng của tác giả đó.

---

## 2. Hướng Dẫn Nhanh Xuất File `.vrm` Từ VRoid Studio

1. Mở **VRoid Studio** → tạo nhân vật **Nam** hoặc **Nữ** (không cần chỉnh mặt, mắt hay quần áo).
2. Vào tab **Hairstyle**: tự chọn/trộn **Front Hair**, **Side Hair**, **Back Hair**, **Extensions**.
   - Khuyến nghị chỉnh **Thickness** vừa phải (không mỏng như giấy) và ưu tiên kiểu lọn đặc mượt.
   - Tóc nữ không chọn kiểu tomboy/pixie theo quy ước hiện tại của dự án.
3. Bấm **Export (góc trên phải) → Export as VRM** → lưu vào:
   - `assets-src/blender/vroid_raw/vroid_m01.vrm`
   - `assets-src/blender/vroid_raw/vroid_m02.vrm`
   - `assets-src/blender/vroid_raw/vroid_f01.vrm`
   - `assets-src/blender/vroid_raw/vroid_f02.vrm`
   *(Chi tiết tóm tắt nằm ngay trong `assets-src/blender/vroid_raw/README.md`.)*

---

## 3. Tùy Chỉnh Bằng JSON (Không Cần Sửa Code Python)

Mọi thông số chỉnh sửa được khai báo trong **`assets-src/blender/vroid_hair_pipeline/hair_presets.json`**:

```json
{
  "slug": "hair_vroid_m01",
  "code": "VM1",
  "label": "Nam - VRoid Style 01",
  "gender": "male",
  "vrm": "vroid_m01.vrm",
  "scale_mul": [1.0, 1.0, 1.0],
  "offset_xyz": [0.0, 0.0, 0.0],
  "tint_hex": "#2A2533",
  "roughness": 0.48,
  "specular": 0.25,
  "push_margin_mm": 1.8,
  "add_scalp_cap": true,
  "alpha_mode": "CLIP",
  "max_tris": 15000
}
```

- **Đổi màu / độ bóng:** sửa `tint_hex`, `roughness`, `specular`.
- **Dịch cao/thấp/trước/sau hoặc phóng to/nhỏ nhẹ:** sửa `offset_xyz` (m) hoặc `scale_mul`.
- **Phối hợp trực tiếp Blender Lab MCP:** mở file `vroid_hair_pipeline/out/<slug>.blend` (hoặc base có gắn tóc) trong Blender GUI để xoay/kéo/kiểm tra trực quan theo thời gian thực (**không** gọi `read_factory_settings()`).

---

## 4. Lệnh Chạy 2 Tốc Độ (Áp Dụng Cho Tóc & Mọi Asset 3D)

```powershell
cd d:\USSH-Game\assets-src\blender\vroid_hair_pipeline
$b = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"

# 1) Kiểm tra môi trường pipeline (không cần file .vrm)
& $b -b --python fit_vroid_hair.py -- --self-test

# 2) TỐC ĐỘ 1 — Tinh chỉnh nhanh (--only --fast: ~6–8 giây, chỉ front + q34, 480px/10spp)
& $b -b --python fit_vroid_hair.py -- --only hair_vroid_m01 --fast

# 3) TỐC ĐỘ 2 — Chốt nghiệm thu (--final: 5 góc + cavity + round-trip GLB + sync sang scenes/hairs & apps/web)
& $b -b --python fit_vroid_hair.py -- --only hair_vroid_m01 --final
node compose_vroid_sheet.mjs

# Hoặc chạy nhanh 1 file .vrm bất kỳ không cần sửa JSON:
& $b -b --python fit_vroid_hair.py -- --vrm "..\vroid_raw\test.vrm" --gender female --slug hair_test_01 --fast
```

### Quy ước Tốc độ 2 Tầng cho TOÀN BỘ Model/Object trong Dự án
1. **Không rebuild dây chuyền:** chỉnh tóc không rebuild `*_hairless.blend`; chỉnh khung thành/ghế không rebuild mái vòm.
2. **Sửa 1 asset → chỉ render 1 asset (`--only <slug> --fast`):** duyệt mắt nhanh ở `480px / 10 spp` (1–2 góc chịu tác động) hoặc dùng live **Blender Lab MCP**.
3. **Chỉ chạy `--final` + contact sheet + Draco/WebP** một lần duy nhất khi đã duyệt hình dáng & vật liệu.

---

## 5. Thông Số Chuẩn `POSE` Mode Hiện Tại (`cranium_fit.json`)

| Bản nhân vật | `hair_socket` world | Bán kính sọ `(rx, ry, rz)` | `socket_scale` | Đỉnh sọ / Đầu / Mắt→Cằm |
|---|---|---|---|---|
| **Nam** *(mặt gọn v2.3)* | `(0.0, -0.020, 1.57325)` | `(0.106, 0.116, 0.10525) m` | `(1.0, 1.0, 1.0)` | `1.679 m` / `0.264 m` / `0.132 m` |
| **Nữ** | `(0.0, -0.025, 1.522)` | `(0.104, 0.120, 0.110) m` | `(0.9811, 1.0345, 1.0451)` | `1.633 m` / `0.267 m` / `0.125 m` |

---

## 6. Trạng Thái Hệ Thống Skill Sau Khi Dọn Dẹp (**35 Skill Sạch Xung Đột**)

- **Đã xóa thư mục tạm:** `blender-hair-modeling-antigravity-skill/` (checklist trùng lặp, không chứa thuật toán mới).
- **Đã xóa 10 skill trùng lặp/xung đột trong `.agents/skills/`:** `blender-hair-grooming`, `scenario-blender-hair`, `animation`, `rigging`, `blender-core`, `blender-sculpting`, `blender-pbr-materials`, `blender-lighting-lookdev`, `blender-hardsurface-modeling`, `blender-retopology-uv`.
- **Giữ lại 35 skill sạch:** `3` `ussh-*` · `6` `scenario-blender-*` · `10` `blender-*` chuyên biệt · `1` `vegetation-artist` · `14` `threejs-*` · `1` `colyseus`.
