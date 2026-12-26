# Đề Xuất Thiết Kế Lại & Hướng Dẫn Kiểm Thử – USSH Virtual Sports Arena

**Ngày cập nhật:** 23/12/2026  
**Phiên bản:** Sảnh chờ mở 3D (Open-Tour Lobby) + Blender 5.3.1 GLB Pipeline

---

## 1. Phân tích 21 ảnh thực tế & Thay đổi kiến trúc môi trường

Dựa trên toàn bộ ảnh tham chiếu trong `HinhanhgameUSSH/` (`nhathidau-front1..3.jpg`, `nhathidau-back1..2.jpg`, `khandai-1..3.jpg`, `santhidau-1..9.jpg`, `dongphuc-*.jpg`):

| Hạng mục | Prototype cũ (`ai_studio_code.html`) | Thiết kế mới (đã triển khai) |
|---|---|---|
| **Mái nhà thi đấu** | Ribbon công thức toán học thô | Mái cong đôi hình trái tim/cánh bướm màu xanh dương (`#1E6BC2`), viền fascia xanh cobalt, dải lấy sáng skylight và 7 vòm giàn thép cong xám bạc bên trong (xuất từ Blender). |
| **Lối vào trung tâm** | Có vách/rào ngăn ("màn chắn") hạn chế vào sân | **Đã bỏ hoàn toàn màn chắn.** Đi bộ liền mạch từ Sân trước → Bậc đá → Mái đón kính xanh → Hành lang trung tâm (gồm 2 cửa `WC Nam` / `WC Nữ` & kiosk chọn môn gọn sát tường phải) → Sân thi đấu đa năng. |
| **Mặt tiền & Tường bao** | Khối hộp đơn màu thiếu tỷ lệ | Vách kính mặt tiền khung trắng cao đón sáng tự nhiên, tường hai tông xanh ngọc (`#35B4DC`) – xanh băng (`#A8E0F0`), hệ lam chắn nắng đứng trắng hai bên hông và băng rôn *"KHỎE ĐỂ XÂY DỰNG VÀ BẢO VỆ TỔ QUỐC"* ở tường sau. |
| **Khán đài** | Ghế khối hộp rời (hàng trăm draw call) | 8 bậc bê tông, 2 cánh ghế **Xanh dương** + khối trung tâm **Đỏ** phía trên hầm lối vào, chữ **`USSH` 3D đỏ**, render bằng `ThinInstance` từ mô hình ghế công thái học Blender (chỉ 2 draw call). |
| **Mặt sân đa năng** | Vạch sân đơn giản, tối màu | Sân xanh dương bóng – biên xanh lá tươi với đầy đủ vạch Futsal trắng, cầu lông vàng, bóng rổ đỏ; kèm khung thành Futsal, trụ bóng rổ, lưới cầu lông di động, ghế dự bị & máy làm mát không khí. |
| **Ngoại thất & Sân phụ** | Sân phẳng sơ sài | Sân gạch đỏ dẫn vào bậc thang, thảm sân xanh lá nâng cao `0.75m`, **2 sân cầu lông ngoài trời**, **cầu thang cong bê tông** nối lên hành lang tầng trên (có ramp đi được), khu tập thể dục ngoài trời & 18 cây xanh tạo bóng mát. |

---

## 2. Giải trình việc cài đặt & sử dụng Blender

### Tại sao cần Blender 5.3.1 cho dự án này?
1. **Hình học cong & kiến trúc phức tạp không thể đẹp nếu chỉ ghép hộp (`MeshBuilder.CreateBox`) trong code:**
   - Mái cong đôi của Nhà thi đấu USSH + hệ 7 vòm giàn thép cong + mái đón polycarbonate xanh là đặc trưng nhận diện số 1 của công trình.
   - Cầu thang cong ngoài trời (`nhathidau-front1.jpg`) và ghế khán đài đúc cong (`khandai-2.jpg`) cần bề mặt bo mượt (`smooth shading` + `edge split`).
2. **Tối ưu hiệu năng WebGL / trình duyệt (GLB nhẹ + Instancing):**
   - Toàn bộ **8 mô hình `.glb` chỉ nặng ~462 KB**, tải gần như tức thì trên trình duyệt.
   - Riêng `stadium_seat.glb` dùng kỹ thuật `ThinInstance` trong Babylon.js để vẽ hàng trăm ghế Xanh – Đỏ chỉ trong **2 draw call**.
3. **Quy trình chuyên nghiệp, dễ chỉnh sửa về sau:**
   - Script `assets-src/blender/build_arena_assets.py` tự động sinh file `.blend` chỉnh sửa được (lưu tại `assets-src/blender/scenes/`) và xuất `.glb` sang `apps/web/public/assets/models/`.
   - Khi muốn chỉnh tỷ lệ/màu sắc, bạn có thể mở trực tiếp `.blend` trong Blender GUI hoặc sửa thông số trong script Python rồi chạy lại headless.

### Danh sách 8 asset `.glb` đã tạo

| File GLB | Dung lượng | Công dụng |
|---|---:|---|
| `arena_roof_and_trusses.glb` | 274.3 KB | Mái cong đôi xanh dương, viền cobalt, skylight, 7 vòm giàn thép & mái đón xanh |
| `curved_exterior_stair.glb` | 69.1 KB | Cầu thang cong bê tông ngoài trời + lan can kim loại + trụ đỡ xanh |
| `campus_tree.glb` | 42.1 KB | Cây xanh khuôn viên cách điệu nhiều tầng tán |
| `basketball_hoop.glb` | 22.0 KB | Trụ bóng rổ di động (đế đệm, bảng kính, vành cam, lưới) |
| `outdoor_fitness.glb` | 16.3 KB | Tổ hợp xà đơn/xà kép & xe đạp tập ngoài trời |
| `stadium_seat.glb` | 13.0 KB | Ghế khán đài đúc cong (dùng cho `ThinInstance` Xanh/Đỏ) |
| `futsal_goal.glb` | 8.7 KB | Khung thành Futsal trắng kèm lưới |
| `badminton_net.glb` | 6.7 KB | Lưới cầu lông di động chân xanh |

---

## 3. Đề xuất & Cải tiến UX/UI (Sáng sủa, thân thiện hơn)

Thay vì giao diện tối `glassmorphism` dày đặc và lẫn nút debug kỹ thuật như prototype cũ, giao diện mới dùng tông **ánh sáng ban ngày (Daylight Campus)**:

- **Tầm nhìn 3D tối đa:** Chỉ giữ 2 cụm pill nhỏ gọn góc trên + dải phím tắt thu gọn góc dưới trái.
- **Góc trên trái:** Nút quay về trang chủ + **Zone Indicator** tự động đổi tên/màu theo vị trí bạn đang đứng (`Quảng trường Sân trước`, `Sảnh & Lối vào Trung tâm`, `Sân Thi Đấu Đa Năng`, `Khán đài Ghế Xanh – Đỏ`, `Hành lang Tầng trên (USSH)`, `Sân Cầu Lông Ngoài Trời`, `Khu Dụng Cụ Tập Ngoài Trời`).
- **Góc trên phải:**
  - `Môn thể thao (M)`: Bảng chọn 6 môn từ `@ussh/shared` với 2 chế độ **Tham gia thi đấu (chọn sân con)** và **Xem & cổ vũ (khán đài chung)**.
  - `Tham quan (T)`: Menu 6 điểm dịch chuyển nhanh để kiểm tra mọi góc độ kiến trúc.
  - `Đồng phục (U)`: Đổi nhanh 3 mẫu đồng phục VNU-HCM/USSH.
  - `Biểu cảm (Q)`: Vẫy tay, Cổ vũ, Vỗ tay, Nhảy Aerobic.
  - `Hệ thống`: Gộp thông tin Babylon.js, số lượng GLB đã tải, nút khóa chuột xoay góc nhìn (`L`) và nút **Test kết nối Colyseus + PostgreSQL** vào popover riêng (không làm rối HUD người chơi).
- **Tương tác theo ngữ cảnh (`[E]`):** Chỉ hiện khi bạn đứng gần NPC, kiosk chọn môn, ghế khán đài hoặc dụng cụ tập ngoài trời.

---

## 4. Nhân vật sinh viên & 6 NPC khuôn viên

- **3 bộ đồng phục bám sát ảnh thực tế (`dongphuc-*.jpg` & `santhidau-*.jpg`):**
  1. **Polo VNU-HCM (Cổ xanh):** áo trắng, cổ xanh dương, sọc chéo navy & xanh da trời.
  2. **Polo VNU-HCM (Cổ trắng):** áo trắng tối giản, họa tiết sọc xéo hai bên hông.
  3. **Thể dục USSH (Xanh than):** áo xanh than VNU-HCM kết hợp quần thể thao sọc xanh – trắng.
- **Hoạt ảnh mượt:** `idle`, `walk`, `run`, `jump`, `sit`, `wave`, `cheer`, `clap`, `dance`, `exercise`.
- **6 NPC tương tác bằng `[E]`:** Hướng dẫn viên Minh Anh (sân trước), Điều phối viên Thầy Hoàng (hành lang mở), VĐV cầu lông Gia Bảo (sân chính), Khán giả Khánh Vy (ghế đỏ VIP), Cổ động viên Tuấn Kiệt (ghế xanh), Sinh viên Thảo Nguyên (sân cầu lông ngoài trời).

---

## 5. Quy hoạch các khu vực riêng biệt

- **Khu vực hiện tại (`VenueRoom` – Sảnh chờ mở):** Cho phép tối đa 100 người tự do tham quan sân trước, hầm lối vào mở, sân thi đấu đa năng, khán đài, hành lang tầng trên, sân cầu lông ngoài trời và khu dụng cụ tập.
- **6 Khu vực thể thao riêng (`SportVenueRoom` – Mốc 2–5):**
  1. **Futsal** – 2 sân 5v5, dùng chung khán đài.
  2. **Bóng chuyền** – 2 sân 5v5 arcade, tối đa 3 chạm.
  3. **Bóng rổ** – 2 sân 5v5, luật 2/3 điểm rút gọn.
  4. **Cầu lông** – 2 sân đơn (2 người) + 2 sân đôi (4 người).
  5. **Bóng bàn** – 4 bàn đơn/đôi.
  6. **Aerobic Studio** – 1 studio lớn chia 4 vùng nhảy nhóm theo nhịp nhạc.

---

## 6. Hướng dẫn cách chạy & test game trên máy local

### Bước 1: Bật PostgreSQL (Docker)
Mở terminal tại `d:\USSH-Game`:
```powershell
pnpm db:up
```

### Bước 2: Chạy đồng thời Web (Next.js) & Game Server (Colyseus)
```powershell
pnpm dev
```
- **Web / Game 3D:** http://localhost:3000 (nhấn nút vào `/play` hoặc mở trực tiếp http://localhost:3000/play)
- **Colyseus Server:** http://localhost:2567 (`/health`, `/monitor`)

### Bước 3: Checklist kiểm thử trải nghiệm
1. **Kiểm tra mặt tiền & ngoại thất:** Quan sát mái cong xanh dương, mái đón xanh, vách kính lớn, 2 sân cầu lông ngoài trời và cầu thang cong bên trái.
2. **Kiểm tra lối vào mở (đã bỏ màn chắn):** Giữ phím **`W`** đi thẳng từ sân trước lên bậc đá, qua hành lang giữa (có cửa `WC Nam` / `WC Nữ`) vào thẳng mặt sân xanh dương – xanh lá bóng sáng.
3. **Leo cầu thang & khán đài:**
   - Đi sang hai bên lối vào, giữ **`W`** leo cầu thang trong nhà lên khán đài ghế xanh – đỏ và hành lang chữ **`USSH`** tầng trên.
   - Đứng gần ghế khán đài VIP đỏ/xanh và nhấn **`E`** để ngồi xuống xem sân (`Space` để đứng dậy).
   - Đi ra sân xanh bên hông trái và leo thử **cầu thang cong ngoài trời** lên ban công.
4. **Thử nhân vật, NPC & đồng phục:**
   - Nhấn **`U`** đổi cả 3 mẫu đồng phục VNU-HCM/USSH.
   - Nhấn **`Q`** thử biểu cảm Vẫy tay, Cổ vũ, Vỗ tay, Nhảy Aerobic.
   - Lại gần NPC và nhấn **`E`** để trò chuyện.
5. **Thử điều khiển góc nhìn:** Kéo chuột để xoay camera, cuộn chuột để zoom, nhấn **`L`** nếu muốn bật/tắt chế độ khóa chuột (Pointer Lock).
6. **Kiểm tra kết nối Colyseus & DB:** Nhấn nút **Hệ thống** góc trên phải → chọn **Test kết nối Colyseus**, xác nhận hiện `WS OK (...ms)` và `DB OK (...ms)`. Đồng thời thấy trạng thái `GLB 8/8`.

### Bước 4: (Tùy chọn) Tái tạo lại mô hình 3D từ Blender
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python "d:\USSH-Game\assets-src\blender\build_arena_assets.py"
```
