# Prototype Audit – USSH Virtual Sports Arena

**Ngày kiểm kê:** 23/12/2026  
**Thư mục lưu trữ (đã cô lập, giữ nguyên nội dung gốc):** `prototype-inbox/`  
**Ảnh tham chiếu thực tế (giữ nguyên):** `HinhanhgameUSSH/`

> Toàn bộ file prototype cũ đã được di chuyển nguyên trạng vào `prototype-inbox/` để tránh ảnh hưởng tới build/lint/typecheck của monorepo chính. Không file gốc nào bị sửa hoặc xóa.

## 1. Phân loại file trong `prototype-inbox/`

| File | Phân loại | Lý do & Định hướng |
|---|---|---|
| `prototype-inbox/ai_studio_code.html` (1.087 dòng) | **REBUILD** | File HTML đơn tải Babylon.js qua CDN, trộn toàn bộ scene khối hộp sơ sài, glassmorphism HUD dày đặc và mock logic client-side. Cần viết lại hoàn toàn theo kiến trúc `@ussh/web` (Next.js + Tailwind CSS + Babylon.js modular) và bám sát 21 ảnh thực tế. Chỉ **tham khảo nhỏ** bảng màu đồng phục VNU-HCM/USSH (`polo1`, `polo2`, `navy`) và ý tưởng role-switch test. |
| `prototype-inbox/prototype/rooms/VenueRoom.ts` | **ADAPT** | Ý tưởng `VenueRoom` (`maxClients = 100`, đồng bộ tọa độ sảnh chung) đúng đặc tả, nhưng dùng API Colyseus cũ (`Room<VenueState>`, `@type(...)`, `this.onMessage`). Khi triển khai Mốc 2 cần chuyển sang Colyseus 0.18 (`Room<{ state: VenueState }>`, `schema({ ... })`, `messages = { ... }`, thêm rate-limit/validation server-side). |
| `prototype-inbox/prototype/rooms/SportVenueRoom.ts` | **ADAPT** | Ý tưởng tách `participant` / `spectator` theo `courtId` bằng `StateView` và máy trạng thái trận (`AVAILABLE` → `WAITING` → `READY` → `PLAYING` → `RESULT`) rất khớp Design Spec v0.3. Tuy nhiên dùng API cũ nghiêm trọng (`async onLeave(client, consented)` và `this.allowReconnection(client, 20)` đã lỗi thời ở Colyseus 0.18 vì tham số thứ 2 nay là `CloseCode` — `4000` là truthy nên điều kiện `!consented` sẽ không bao giờ chạy!). Cần viết lại theo hook reconnection của Colyseus 0.18 và thêm `allowReconnection`/auth/authoritative ball logic. |
| `prototype-inbox/prototype/database/migration/001_init.sql` | **ADAPT** | Schema mẫu 2 bảng `players` và `match_history` quá sơ lược (chưa có constraint điểm, FK, danh sách người chơi từng trận, hay công cụ migration). Chưa áp dụng ở bước scaffold; giữ làm tài liệu tham khảo cho bước thiết kế database chính thức. |

## 2. Phân tích lỗi UX/UI và kiến trúc của `ai_studio_code.html`

1. **Môi trường 3D chưa đúng ảnh thực tế:** Các khối hộp `makeBox` và mái ribbon công thức toán học quá thô, không tái hiện được đúng tỷ lệ mái cong xanh dương, hệ giàn thép, vách kính lớn, cầu thang ngoài trời, và khán đài ghế xanh–đỏ kèm hầm lối vào như trong `HinhanhgameUSSH/`.
2. **UX/UI dày đặc & che khuất tầm nhìn:** Quá nhiều bảng glassmorphism nổi cố định (`hud-left`, `hud-right` 3 card, `scoreboard-bar`, `bottom-bar`) chiếm diện tích lớn ở các cạnh màn hình, lẫn nút debug kỹ thuật (`Test Mất kết nối`, `Mốc 3/4/5/8`) chung với giao diện người chơi.
3. **Trộn logic & render:** Mọi vật lý bóng, bộ đếm trận đấu, input, animation nhân vật và thao tác DOM nằm chung trong một thẻ `<script>` duy nhất; client tự quyết định bàn thắng (`scoreHome++`) — vi phạm nguyên tắc authoritative server.
4. **Rủi ro vòng đời & hiệu năng:** Nhiều mesh rời (hàng trăm box ghế khán đài không instancing), tạo `DynamicTexture` trong code runtime, và thiếu kiến trúc asset GLB/collision proxy tách biệt.

## 3. Kiểm kê tài nguyên thực tế (`HinhanhgameUSSH/`)

Hiện tại dự án có **0 file mô hình 3D (`.glb`/`.gltf`/`.bin`)**, **0 file audio**, **0 file animation**. Toàn bộ tài nguyên hiện có là **21 ảnh `.jpg` thực tế**:

- **Ngoại thất (5 ảnh):** `nhathidau-front1..3.jpg`, `nhathidau-back1..2.jpg` — mái cong xanh dương đặc trưng, mặt tiền kính cao, mái đón xanh, cầu thang ngoài trời và sân xanh lá bao quanh.
- **Khán đài (3 ảnh):** `khandai-1..3.jpg` — khán đài bậc thang ghế xanh dương hai bên + khối đỏ giữa, biển `USSH`, hầm lối vào trung tâm phía dưới, giàn thép mái và tường kính bao quanh.
- **Sân thi đấu (9 ảnh):** `santhidau-1..9.jpg` — mặt sân xanh dương bóng viền xanh lá, cầu môn futsal, trụ bóng rổ, tường 2 tông xanh.
- **Đồng phục (4 ảnh):** `dongphuc-ao.jpg`, `dongphuc-ao2..3.jpg`, `dongphuc-quan.jpg`.

> Lưu ý: Ảnh tham chiếu không tự sinh hình học 3D hay collision. Cần dựng lại mesh theo phong cách Stylized Low-poly (bằng Blender hoặc công cụ 3D phù hợp + Babylon.js modular) từ bộ ảnh này.

## 4. Kế hoạch tích hợp / xây dựng lại đề xuất

1. **Bước tiếp theo (Mốc 1 – Môi trường & Graybox chuẩn ảnh thực tế):**
   - Dùng 21 ảnh `HinhanhgameUSSH/` làm bảng tham chiếu để phác thảo layout chính xác (tỷ lệ mái, cầu thang, mặt tiền kính, sân ngoài trời, khán đài ghế xanh–đỏ + hầm giữa).
   - Thiết kế lại UX/UI sạch sẽ trên Tailwind CSS v4 (ẩn panel debug khỏi UI chính, tối giản HUD).
   - Tách module nhân vật, camera third-person, input WASD/chuột vào `apps/web/src/game/{camera,characters,controls}/`.
2. **Mốc 2–4 (Multiplayer & Visibility):**
   - Chuyển đổi `VenueRoom` và `SportVenueRoom` từ `prototype-inbox/` sang chuẩn Colyseus 0.18 (`schema` v5, `StateView`, reconnection hooks mới).
3. **Mốc 5+ (Mini-game, NPC, Database):**
   - Thiết kế migration PostgreSQL chính thức dựa trên `001_init.sql` mở rộng và chọn công cụ migration.
