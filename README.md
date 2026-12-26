# USSH Virtual Sports Arena

Nền móng monorepo (pnpm Workspace) cho game 3D xã hội & thể thao nhiều người chơi chạy trên trình duyệt.

## Định hướng Mỹ thuật & Kiến trúc

- **Phong cách (Art Bible):** **Pixar *Luca* × *Nintendo Switch Sports*** cho nhân vật (`4.2–4.6` đầu, Soft Stylized PBR, 1 Armature chuẩn) + **Real-Photo USSH Stylized Harmonization** cho môi trường (bám 21 ảnh thực tế `HinhanhgameUSSH/`, bo cạnh mềm, bóng đổ xanh tím dịu `#7A8FB8`). Chi tiết tại [.agents/rules/art-direction-and-workflow.md](.agents/rules/art-direction-and-workflow.md).
- **`apps/web` (`@ussh/web`)**: Next.js 16 (App Router) + React 19 + Tailwind CSS v4 + **Three.js / R3F v9 / Drei v10 / Postprocessing / `three-mesh-bvh`** *(đang chuyển tiếp từ prototype Babylon.js 9 ở `/play`)* + `@colyseus/sdk` 0.18
- **`apps/server` (`@ussh/server`)**: Node.js + Colyseus 0.18 (server-only, WebSocket mặc định) + PostgreSQL (`pg`)
- **`packages/shared` (`@ussh/shared`)**: TypeScript types, constants và message contracts dùng chung (ESM `NodeNext`)
- **`assets-src/blender/`**: Quy trình **Blender 5.3.1 Hybrid** (Blender Lab MCP + Python scripts tái lập) theo [CONTRACT.md](assets-src/blender/CONTRACT.md)
- **`docker-compose.yml`**: PostgreSQL 16 Alpine cục bộ (chỉ bind `127.0.0.1:5432`)
- **`prototype-inbox/`**: Lưu trữ prototype cũ để tham khảo (không nằm trong build chính)
- **`HinhanhgameUSSH/`**: 21 ảnh tham chiếu thực tế của nhà thi đấu & đồng phục USSH

## Cổng mặc định (Development)

| Thành phần | Địa chỉ / Cổng |
|---|---|
| Web (`@ussh/web`) | `http://localhost:3000` (trang game tại `/play`) |
| Colyseus Server (`@ussh/server`) | `http://localhost:2567` · `ws://localhost:2567` (`/health`, `/monitor`, `/` playground ở dev) |
| PostgreSQL (Docker) | `127.0.0.1:5432` (DB: `ussh_sports_arena_dev`) |

## Bắt đầu nhanh

1. **Khởi động PostgreSQL (cần mở Docker Desktop):**
   ```powershell
   pnpm db:up
   ```
2. **Thiết lập biến môi trường cục bộ (nếu chưa có):**
   - Sao chép `apps/web/.env.example` → `apps/web/.env.local`
   - Sao chép `apps/server/.env.example` → `apps/server/.env` (điền thông tin kết nối DB cục bộ)
3. **Cài dependencies & build shared package:**
   ```powershell
   pnpm install
   pnpm --filter @ussh/shared build
   ```
4. **Chạy đồng thời Web và Colyseus Server:**
   ```powershell
   pnpm dev
   ```

## Scripts chính ở root

| Lệnh | Chức năng |
|---|---|
| `pnpm dev` | Chạy song song `@ussh/web` và `@ussh/server` |
| `pnpm dev:web` | Chỉ chạy Next.js |
| `pnpm dev:server` | Chỉ chạy Colyseus server |
| `pnpm build` | Build `@ussh/shared` → `@ussh/server` → `@ussh/web` |
| `pnpm typecheck` | TypeScript check tất cả workspace |
| `pnpm lint` | ESLint tất cả workspace có cấu hình lint |
| `pnpm test` | Chạy test (Colyseus smoke room test) |
| `pnpm db:up` / `pnpm db:down` | Bật/tắt PostgreSQL container cục bộ |

## Tài liệu

- [Đặc tả thiết kế v0.4 (nguồn duy nhất)](docs/USSH_Virtual_Sports_Arena_Design_Spec.md)
- [Bản thiết kế Art Bible, 25 Skill & Lộ trình Three.js](docs/visual-direction/04-threejs-migration-and-skills-blueprint.md)
- [Hợp đồng asset Blender → Three.js](assets-src/blender/CONTRACT.md)
- [Kiểm kê môi trường](docs/setup/environment-inventory.md)
- [Tổng quan kiến trúc framework](docs/architecture/framework-overview.md)
- [Báo cáo audit prototype cũ](docs/prototype-audit.md)
