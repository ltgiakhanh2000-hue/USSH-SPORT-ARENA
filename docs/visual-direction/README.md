# Định hướng Thị giác & Đánh giá Công nghệ 3D – USSH Virtual Sports Arena

**Ngày lập:** 26/12/2026  
**Trạng thái:** Tài liệu phân tích & đề xuất để chủ dự án xem xét (chưa chỉnh sửa code, chưa cài thêm thư viện/skill)  
**Thư mục:** `docs/visual-direction/`

---

## Tóm tắt điều hành (Executive Summary)

- **Nguyên nhân gốc khiến game hiện tại "còn giả":** Vấn đề không nằm ở năng lực của Babylon.js, mà ở cách dựng cảnh hiện tại — thiếu `environmentTexture` (IBL/HDRI), gần như toàn bộ kiến trúc & cây cối chưa đổ bóng (`addShadowCaster` chỉ gắn cho `playerAvatar`), vật liệu thế giới dùng `StandardMaterial` kèm texture Canvas 2D chỉ có kênh màu (không có normal/roughness/AO), hình học nhiều hộp sắc cạnh 90°, không có hậu kỳ (bloom/color grading/AO), và hoạt ảnh nhân vật điều khiển bằng xoay `TransformNode` cứng.
- **Đánh giá Three.js vs Babylon.js:** Babylon.js 9 vẫn làm đẹp được nếu đầu tư đúng pipeline, **nhưng** Three.js (kết hợp React Three Fiber + Drei) có hệ sinh thái shader/hiệu ứng phong cách **dễ thương / cozy / Ghibli** và hệ skill cho AI coding agent phong phú hơn hẳn, đồng thời khớp hệ tọa độ glTF từ Blender (`Y-up Right-Handed`). Vì 6 môn thể thao (`SportVenueRoom`) chưa được triển khai, đây là thời điểm ít tốn chi phí nhất nếu muốn chuyển đổi hoặc làm bản thử nghiệm song song (`/preview-three`).
- **Đánh giá 3 repo bạn đề xuất:**
  - `arjun988/blender-skills`: **Rất nên dùng (chọn lọc 8–12 skill)**, không nên nạp tràn toàn bộ 94 skill vào workspace.
  - `openai/skills` (`screenshot`): **Hữu ích có điều kiện** — hợp để soi cửa sổ Blender/desktop, còn để soi web game `localhost:3000/play` thì công cụ trình duyệt (Chrome DevTools / Playwright) chuẩn xác hơn.
  - `xingkongliang/skills-manager`: **Tùy chọn cá nhân**, chưa bắt buộc vì dự án đã quản lý gọn bằng `.agents/skills/` + `skills-lock.json`.
- **Phong cách 3D dễ thương (Cute / Cozy / Stylized):** Đã tổng hợp danh mục repo shader, skill, thư viện cốt lõi, kho asset CC0 (`KayKit`, `Quaternius`, `Kenney`, `Poly Pizza`) và game tham chiếu thẩm mỹ để bạn kiểm tra trực tiếp.

---

## Mục lục tài liệu

1. [01-visual-audit-and-art-pillars.md](./01-visual-audit-and-art-pillars.md)  
   *Chẩn đoán nguyên nhân từ code thực tế (`createArenaScene.ts`, `createCourtTextures.ts`, `createPackAvatar.ts`, `loadArenaModels.ts`) và lộ trình nâng cấp 3 trụ cột: Môi trường – Kiến trúc – Nhân vật.*
2. [02-engine-evaluation-threejs-vs-babylonjs.md](./02-engine-evaluation-threejs-vs-babylonjs.md)  
   *Đánh giá khách quan Three.js vs Babylon.js, phân tích phần tái sử dụng được 100%, chi phí viết lại và 3 phương án quyết định (A / B / C).*
3. [03-tools-skills-and-cute-3d-resources.md](./03-tools-skills-and-cute-3d-resources.md)  
   *Đánh giá 3 repo bạn nêu + danh sách nguồn repo, shader, skill, asset CC0 đã xác minh cho phong cách game 3D dễ thương.*

4. [04-threejs-migration-and-skills-blueprint.md](./04-threejs-migration-and-skills-blueprint.md)  
   *Bản tổng hợp các quyết định ĐÃ CHỐT: chuyển sang Three.js + R3F, chuẩn thẩm mỹ Nintendo Switch Sports × Animal Crossing, báo cáo giải trình 31 skill đã cài + `playwright-core`, và chiến lược Quaternius/Poly Pizza không phình repo.*

---

## Trạng thái quyết định

Các quyết định kiến trúc & thẩm mỹ đã được chốt trong [04-threejs-migration-and-skills-blueprint.md](./04-threejs-migration-and-skills-blueprint.md) (đã cài xong 31 skill chọn lọc + `playwright-core 1.66.1`, chờ xác nhận để bắt đầu **Giai đoạn 1: chuyển frontend 3D sang Three.js + R3F**).
