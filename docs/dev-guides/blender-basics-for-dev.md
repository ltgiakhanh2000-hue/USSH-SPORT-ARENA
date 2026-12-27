> **DEV-ONLY — AGENT KHÔNG ĐƯỢC CHỈNH SỬA / XÓA**
>
> Tài liệu này được viết **dành riêng cho Developer (con người)** để tự xem, kiểm tra và chỉnh sửa cơ bản trên Blender 5.3. **Mọi AI Agent tuyệt đối không được chỉnh sửa, ghi đè, tái cấu trúc hoặc xóa file này** trừ khi người dùng ra lệnh trực tiếp trong lượt hiện tại.

---

# Sổ tay Blender Cơ bản & Xem Nhanh Tài nguyên 3D (Dành cho Dev)

**Dự án:** USSH Virtual Sports Arena  
**Phiên bản Blender:** 5.3.x  
**Mục tiêu:** Tra cứu nhanh cách xem tài nguyên, đóng/mở file, dùng tab/công cụ, xoay camera, chỉnh màu, sửa chi tiết nhỏ và soi lỗi toàn cục — không cần đọc tài liệu dài dòng.

---

## 1. Cách xem nhanh tài nguyên 3D của dự án

### Bản đồ thư mục tài nguyên

| Loại tài nguyên | Đường dẫn trong repo |
|---|---|
| Nhân vật gốc & không tóc (`.blend`) | `assets-src/blender/scenes/` (`char_student_*_v1.blend`, `char_student_*_hairless.blend`) |
| 9 kiểu tóc đen modular (`.blend`) | `assets-src/blender/scenes/hairs/` (`hair_01_*.blend` → `hair_09_*.blend`) |
| Model dùng cho Web (`.glb`) | `apps/web/public/assets/models/` và `apps/web/public/assets/models/hairs/` |
| Ảnh preview tổng hợp (`.png`) | `assets-src/blender/previews/hairs/` |
| Kiến trúc & prop sân thể thao | `assets-src/blender/scenes/` và `apps/web/public/assets/models/` |

### "Mở Blender rồi Open từng file có nhanh không?"

- **Không nhanh** nếu bạn chỉ muốn **lướt xem nhiều model**: Blender chỉ hiển thị **1 file `.blend` trên 1 cửa sổ**, mỗi lần mở file lại phải chờ load lại scene.
- **Khuyên dùng 4 cách từ nhanh nhất → sâu nhất:**

| Mức độ | Cách làm | Thời gian | Dùng khi nào |
|---|---|---:|---|
| **1. Xem lướt toàn bộ** | Mở trực tiếp các ảnh PNG ghép sẵn trong `assets-src/blender/previews/hairs/` bằng trình xem ảnh Windows | ~2 giây | Duyệt nhanh tổng thể 2 nhân vật & 9 kiểu tóc |
| **2. Xoay 360° siêu nhanh (`.glb`)** | Kéo-thả file `.glb` vào **3D Viewer của Windows** hoặc trình xem web như [gltf-viewer.donmccurdy.com](https://gltf-viewer.donmccurdy.com/) | ~3 giây | Kiểm tra dáng, màu, ánh sáng, kích thước file xuất web |
| **3. Mở sửa 1 file `.blend`** | Double-click file `.blend` trong File Explorer, hoặc trong Blender bấm **`Ctrl + O`** và bật chế độ **Display Mode → Thumbnails** để xem trước hình thu nhỏ | ~5 giây | Sửa trực tiếp mesh, vật liệu, shape key hoặc xương |
| **4. Gom nhiều asset vào 1 scene để so sánh / lắp thử** | Mở `char_student_male_hairless.blend` (hoặc `female`), sau đó:<br>• Với **`.glb`** (nhanh nhất để xem nhiều tóc): `File → Import → glTF 2.0 (.glb)` — có thể chọn cùng lúc nhiều file trong `hairs/`<br>• Với **`.blend`**: `File → Append` → chọn file → vào thư mục `Object` → chọn mesh cần thêm<br>Bật/tắt biểu tượng **con mắt** ở góc trên bên phải (**Outliner**) để đổi qua lại từng kiểu tóc. Nếu muốn thử gắn khớp theo đầu, kéo mesh tóc vào trong `hair_socket` (hoặc canh tọa độ trùng tâm `hair_socket`). | ~15 giây | So sánh tỷ lệ, kiểm tra xuyên sọ, duyệt hàng loạt trong cùng 1 góc camera |

---

## 2. Đóng, Mở, Lưu & An toàn File

| Thao tác | Phím tắt / Menu | Lưu ý an toàn |
|---|---|---|
| Mở file `.blend` | `Ctrl + O` | Bật biểu tượng **Thumbnails** góc trên phải hộp thoại để dễ chọn file |
| Lưu đè file hiện tại | `Ctrl + S` | **Cẩn thận** khi đang mở `*_v1.blend` hoặc `*_hairless.blend` |
| **Lưu thành bản mới (Khuyên dùng)** | `Ctrl + Shift + S` | Luôn lưu thành `..._test.blend` hoặc `..._v2.blend` khi thử chỉnh sửa để giữ nguyên file gốc |
| Hoàn tác / Làm lại | `Ctrl + Z` / `Ctrl + Shift + Z` | — |
| Khôi phục về lần lưu gần nhất | `File → Revert` | Dùng khi lỡ sửa hỏng mà chưa lưu |
| Tạo scene trống mới | `Ctrl + N` → `General` | Đóng cảnh cũ không lưu nếu chưa cần |
| Thoát Blender | `Ctrl + Q` | — |
| Mở nhiều file song song | Double-click thêm file `.blend` trong Explorer | Windows mở thành 2 cửa sổ Blender độc lập để nhìn đối chiếu cạnh nhau |
| Xuất file web `.glb` | `File → Export → glTF 2.0 (.glb/.gltf)` | Giữ mặc định **`+Y Up`** bật; tích **`Selected Objects`** nếu chỉ muốn xuất object đang chọn |

> **Về file `.blend1`:** Mỗi lần bạn bấm `Ctrl + S`, Blender tự động lưu bản trước đó thành `<ten>.blend1` để cứu hộ. Nếu cần khôi phục bản cũ, chỉ cần đổi tên `.blend1` → `_backup.blend` rồi mở lại (file `.blend1` đã được `.gitignore` bỏ qua, không bị đẩy lên Git).

---

## 3. Các Tab (Workspaces) & Bố cục Màn hình Chính

### Các tab ở thanh trên cùng (Topbar)

| Tab | Chức năng ngắn gọn | Khi nào bạn nên bấm vào |
|---|---|---|
| **`Layout`** | Sân khấu chính: chọn, di chuyển, xoay camera, kiểm tra tổng thể | **90% thời gian** bạn chỉ cần ở tab này |
| **`Modeling`** | Tự động vào `Edit Mode` để kéo điểm/cạnh/mặt, thêm bevel, sửa dáng | Khi cần sửa chi tiết nhỏ trên mesh |
| **`Sculpting`** | Dùng cọ nắn/kéo/làm mịn như đất sét | Khi muốn nắn tóc, má, nếp vải mềm mại |
| **`UV Editing`** | Trải phẳng lưới 3D để ánh xạ ảnh texture (2D bên trái, 3D bên phải) | Khi logo VNU hoặc họa tiết áo bị lệch/méo |
| **`Shading`** | Bật sẵn `Material Preview` + sơ đồ Node vật liệu ở phía dưới | Khi muốn chỉnh màu/độ bóng hoặc chỉnh tông ảnh texture |
| **`Animation`** | Có thanh thời gian (`Timeline`) để phát thử hoạt ảnh / pose | Khi muốn xem `pose_relaxed`, `walk`, `idle` |

### 3 khu vực quan trọng nhất

1. **3D Viewport (giữa màn hình):** Nơi xem và thao tác trực tiếp với mô hình 3D.
2. **Outliner (góc trên bên phải):** Danh sách toàn bộ object trong file (mesh, xương `arm_student`, `hair_socket`, camera, đèn).
   - Bấm **con mắt** (hoặc chọn object rồi bấm **`H`**) để **ẩn tạm**.
   - Bấm **`Alt + H`** để **hiện lại tất cả**.
   - Click vào tên object trong Outliner giúp chọn chính xác ngay cả khi object nhỏ hoặc bị che khuất.
3. **Properties (góc dưới bên phải):** Các tab icon dọc:
   - **`Material` (quả cầu đỏ):** Đổi màu, độ nhám (`Roughness`), độ bóng (`Coat Weight`).
   - **`Modifier` (cờ-lê xanh):** Xem/tắt tạm modifier (Bevel, Subdivision, Armature...).
   - **`Object Data` (tam giác xanh lá):** Chứa danh sách **Shape Keys** (`Basis`, `blink`, `smile`, `young_face`).

---

## 4. Xoay & Điều khiển Camera (Hỗ trợ cả Laptop không có Numpad)

### Chuột cơ bản (dùng mọi lúc)

| Thao tác | Cách bấm |
|---|---|
| **Xoay camera quanh vật (Orbit)** | Giữ **nút giữa chuột (con lăn `MMB`)** rồi kéo |
| **Trượt camera ngang/dọc (Pan)** | Giữ **`Shift` + `MMB`** rồi kéo |
| **Phóng to / Thu nhỏ (Zoom)** | Lăn con lăn, hoặc giữ **`Ctrl` + `MMB`** rồi kéo |

### Phím "cứu hộ" & Góc nhìn chuẩn

| Phím | Tác dụng |
|---|---|
| **`Numpad .`** (dấu chấm) | Phóng vừa khít **object đang chọn** — cực hữu ích khi lạc camera |
| **`Home`** | Zoom nhìn thấy **toàn bộ scene** |
| **`Numpad 1` / `3` / `7`** | Nhìn thẳng **Trước (`Front -Y`)** / **Phải (`Side`)** / **Trên xuống (`Top`)** |
| **`Ctrl + Numpad 1 / 3 / 7`** | Đảo sang hướng đối diện (**Sau lưng / Trái / Dưới lên**) |
| **`Numpad 5`** | Chuyển **Phối cảnh (Perspective)** ↔ **Trực giao phẳng (Orthographic)** (tốt nhất để soi lệch & tiếp đất) |
| **`~` (phím ngã, trên Tab)** | **Pie Menu góc nhìn** — thay thế toàn bộ Numpad trên laptop |

### Mẹo cho người dùng Laptop / không có chuột giữa

Vào **`Edit → Preferences → Input`** và tích chọn:
- **`Emulate Numpad`:** Dùng hàng phím số `1, 3, 5, 7` trên đầu bàn phím thay cho Numpad.
- **`Emulate 3 Button Mouse`:** Giữ **`Alt` + Chuột trái** để xoay camera như chuột giữa (rất tiện với touchpad).

---

## 5. Thao tác với Object & Chỉnh Chi tiết Nhỏ

### Chọn & cô lập vật thể

- **Chọn 1 object:** Click chuột trái.
- **Chọn thêm object:** Giữ **`Shift` + Click**.
- **Chọn tất cả / Bỏ chọn:** **`A`** / **`Alt + A`**.
- **Cô lập 1 object (`Local View`):** Chọn vật (ví dụ 1 bộ tóc) rồi bấm **`/` (Numpad slash)**. Bấm `/` lần nữa để quay lại cả scene. *(Rất tiện để soi lòng hõm bên trong tóc không bị đầu nhân vật che mất!)*

### Bộ 3 thao tác Transform (Di chuyển / Xoay / Co giãn)

| Phím | Chức năng | Khóa trục & Mẹo |
|---|---|---|
| **`G`** | Di chuyển (**G**rab) | Bấm thêm **`X` / `Y` / `Z`** để khóa theo 1 trục; **`Shift + Z`** để trượt ngang mặt sàn |
| **`R`** | Xoay (**R**otate) | Ví dụ: `R` → `Z` → gõ `90` → `Enter` để xoay đúng 90° |
| **`S`** | Co giãn (**S**cale) | Gõ số trực tiếp (vd `0.95`); **tránh** để `Scale` khác `1` chưa apply khi xuất `.glb` |
| **Hủy thao tác** | Click **chuột phải** hoặc **`Esc`** | Đưa object về đúng chỗ cũ trước khi bấm `Enter`/click trái |
| **Bảng số liệu chuẩn** | Phím **`N`** | Xem/sửa chính xác `Location`, `Rotation`, `Scale` và **`Dimensions`** (tính bằng mét) |

### Chỉnh chi tiết nhỏ trên Mesh

1. **Edit Mode (`Tab`):** Chuyển đổi **Object Mode ↔ Edit Mode**.
   - Phím **`1`** = chọn **Đỉnh (Vertex)** · **`2`** = chọn **Cạnh (Edge)** · **`3`** = chọn **Mặt (Face)**.
   - **Proportional Editing (`O`):** Bật kéo mềm ảnh hưởng vùng xung quanh (lăn chuột để chỉnh bán kính vòng tròn) — giúp chỉnh dáng mũi, hàm, cằm, lọn tóc mượt mà không bị gãy góc.
   - Bấm **`Tab`** lần nữa để thoát về Object Mode.
2. **Sculpt Mode (`Ctrl + Tab` → `Sculpt`):**
   - 3 cọ hữu ích nhất: **`Grab` (`G`)** để kéo dáng, **`Inflate`** để bơm phồng lọn tóc/má, **`Shift` (giữ phím)** để **Smooth làm mịn** chỗ gồ ghề.
   - Bật icon **đối xứng `X`** (góc trên phải viewport) nếu muốn sửa 2 bên trái/phải đều nhau.

---

## 6. Chỉnh sửa Màu sắc & Vật liệu

### Chế độ hiển thị (Phím `Z`)

Bấm **`Z`** để mở menu tròn chọn chế độ nhìn:
- **`Wireframe`:** Khung lưới trong suốt (soi chồng lớp / mật độ tam giác).
- **`Solid`:** Đất sét xám (soi dáng & khối rõ nhất).
- **`Material Preview`:** **Dùng chế độ này khi chỉnh màu** — thấy đúng màu sắc, texture, độ bóng nhẹ mà không bị phụ thuộc đèn scene.
- **`Rendered`:** Mô phỏng ánh sáng render thật (nặng hơn).

### Đổi màu & độ nhám nhanh (Vật liệu màu trơn)

1. Chọn object (ví dụ tóc `char_hair_01_spiky_quiff` hoặc dây buộc tóc).
2. Vào **Properties** (dưới bên phải) → bấm icon **quả cầu đỏ (`Material Properties`)**.
3. Chọn đúng slot vật liệu (`mat_hair`, `mat_accent`, `shoe_white`...) và chỉnh trong mục **Principled BSDF**:
   - **`Base Color`:** Chọn màu mới.
   - **`Roughness`:** `0.0` = bóng gương · `0.58` = tóc đen mịn chuẩn dự án · `0.78` = vải cotton lì (áo/quần).
   - **`Metallic`:** Luôn giữ **`0.0`** cho da, tóc, vải, giày.
   - **`Coat Weight`:** **`0.0`** cho tóc (tránh bóng bạc như kim loại), **`0.35`** cho mắt (`mat_eye`).

### Đổi tông màu cho vật liệu CÓ ảnh texture (an toàn, không làm hỏng PNG)

Nếu `Base Color` hiện là **`Image Texture`** (có chấm vàng gắn dây, ví dụ `mat_uniform_top`, `mat_skin`):
1. Chuyển sang tab **`Shading`**.
2. Giữa node **`Image Texture`** và **`Principled BSDF`**, bấm **`Shift + A`** → `Color` → **`Hue/Saturation/Value`** rồi thả lên sợi dây nối `Color`.
3. Kéo thanh **`Hue`** (đổi sắc độ), **`Saturation`** (độ tươi) hoặc **`Value`** (độ sáng/tối) mà vẫn giữ nguyên logo và chi tiết vẽ gốc.

---

## 7. Kiểm tra Toàn cục (Checklist Soi lỗi Nhanh)

Trước khi chốt một file hoặc nhờ agent xuất/cập nhật vào game, bật các tùy chọn sau trong **Viewport Overlays** (icon **2 hình tròn chồng nhau** ở góc trên phải 3D Viewport):

1. **Đếm số tam giác (`Statistics`):** Tích **`Statistics`** để xem `Tris` ngay góc trên trái viewport.
   - Chuẩn tham khảo: nhân vật `_hairless` **`15k–20k` tris**, mỗi kiểu tóc **`4k–7.5k` tris**.
2. **Soi mặt ngược / hở normal (`Face Orientation`):** Tích **`Face Orientation`**:
   - **Màu xanh dương:** Mặt hướng ra ngoài (**đúng**).
   - **Màu đỏ:** Mặt bị lật ngược (**lỗi** — vào `Edit Mode` → `A` → `Shift + N` để đảo lại).
   - *(Nhớ tắt `Face Orientation` sau khi kiểm tra xong.)*
3. **Chế độ X-Ray (`Alt + Z`):** Nhìn xuyên qua tóc và áo để kiểm tra:
   - Tóc có đâm xuyên vào trán/đầu nhân vật không.
   - Xương `arm_student` và `hair_socket` có nằm đúng giữa tâm đầu không.
4. **Kiểm tra biểu cảm mặt (`Shape Keys`):**
   - Chọn mesh body (`char_m_body` / `char_f_body`) → tab **Object Data** (tam giác xanh lá) → mục **Shape Keys**.
   - Kéo thử `Value` từ `0.0` → `1.0` của `blink`, `smile`, `young_face` xem có mượt không. *(Kéo về giá trị ban đầu trước khi lưu.)*
5. **Kiểm tra tiếp đất (`Z = 0`):** Bấm **`Numpad 1`** (Front) + **`Numpad 5`** (Ortho) để chắc chắn đế giày chạm đúng đường đỏ trục `X` (`Z = 0`), không bay lơ lửng hay chìm xuống sàn.

---

## 8. Bảng Phím tắt Tra cứu Nhanh

| Nhóm | Phím | Tác dụng |
|---|---|---|
| File | `Ctrl + O` / `Ctrl + S` / `Ctrl + Shift + S` | Mở / Lưu / Lưu bản mới |
| Hoàn tác | `Ctrl + Z` / `Ctrl + Shift + Z` | Undo / Redo |
| Camera | `MMB` / `Shift + MMB` / `Scroll` | Xoay / Trượt / Zoom |
| Góc nhìn | `Numpad .` / `Home` / `~` | Zoom vào vật / Toàn cảnh / Pie Menu góc nhìn |
| Chuẩn góc | `Numpad 1` / `3` / `7` / `5` | Trước / Phải / Trên / Phối cảnh↔Trực giao |
| Hiển thị | `Z` / `Alt + Z` / `/` | Chế độ shading / X-Ray / Cô lập vật |
| Ẩn/Hiện | `H` / `Alt + H` | Ẩn vật đang chọn / Hiện lại hết |
| Biến đổi | `G` / `R` / `S` (+ `X/Y/Z`) | Di chuyển / Xoay / Co giãn |
| Chế độ | `Tab` / `Ctrl + Tab` | Object↔Edit / Menu tròn chọn Mode |
| Edit Mode | `1` / `2` / `3` / `O` | Đỉnh / Cạnh / Mặt / Kéo mềm Proportional |
| Bảng phụ | `N` | Thanh tọa độ & kích thước mét |
