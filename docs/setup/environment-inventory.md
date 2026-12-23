# Environment Inventory – USSH Virtual Sports Arena

**Ngày kiểm kê:** 23/12/2026  
**Thư mục gốc workspace:** `d:\USSH-Game`  
**Hệ điều hành:** Microsoft Windows 11 Home Single Language (10.0.26300, 64-bit)  
**Shell:** Windows PowerShell 5.1

## 1. Công cụ hệ thống

| Công cụ | Trạng thái | Phiên bản | Đường dẫn / Ghi chú |
|---|---|---|---|
| Node.js | Có sẵn (tái sử dụng) | `v24.15.0` (LTS) | `C:\Program Files\nodejs\node.exe` |
| npm | Có sẵn (tái sử dụng) | `11.12.1` | `C:\Program Files\nodejs\npm.ps1` |
| pnpm | Có sẵn (tái sử dụng) | `12.18.0` | `C:\Users\GIA KHANH\AppData\Roaming\npm\pnpm.ps1` (ghim vào `packageManager`) |
| Git | Có sẵn (tái sử dụng) | `2.54.0.windows.1` | `C:\Program Files\Git\cmd\git.exe` (đã chạy `git init -b main`) |
| GitHub CLI (`gh`) | Có sẵn | `2.106.1` | — |
| Docker Desktop | Có sẵn (đã bật) | `4.101.0` | Image cache sẵn `postgres:16-alpine` |
| PostgreSQL Server (native Windows) | Chưa cài | — | Sử dụng Docker Compose (`postgres:16-alpine`) theo phê duyệt |
| `psql` CLI (native Windows) | Chưa cài trong PATH | — | Có sẵn bên trong container `ussh-sports-arena-postgres` |
| Blender | Chưa cài | — | Chưa cần ở giai đoạn scaffold framework |

## 2. Container & Cổng mạng

| Thành phần | Cổng | Ràng buộc mạng | Trạng thái |
|---|---:|---|---|
| `@ussh/web` (Next.js App Router) | `3000` | localhost | Sẵn sàng (trống trước khi chạy) |
| `@ussh/server` (Colyseus 0.18) | `2567` | `0.0.0.0` | Sẵn sàng (trống trước khi chạy) |
| PostgreSQL 16 (Docker `ussh-sports-arena-postgres`) | `5432` | `127.0.0.1` | Đang chạy, `healthy`, DB `ussh_sports_arena_dev` |

> Lưu ý: Máy có sẵn một số container Docker của dự án khác (`qlsktt_*`, `lichhoc-*`, v.v.). Toàn bộ các container đó **không bị chạm tới**.

## 3. Cấu hình workspace đặc biệt

- `pnpm-workspace.yaml` thiết lập `autoInstallPeers: false` để tránh pnpm v12 tự tải peer dependency tùy chọn `@colyseus/uwebsockets-transport` (kéo `uWebSockets.js` từ GitHub và bị chặn bởi `blockExoticSubdeps` mặc định của pnpm v12). Dự án sử dụng WebSocket transport mặc định (`@colyseus/ws-transport`) do `colyseus` đã khai báo trực tiếp trong `dependencies`.
- Đã cài Colyseus agent skill cục bộ tại `.agents/skills/colyseus` qua `npx skills add colyseus/skill --project`.

## 4. Rủi ro & Hạn chế ghi nhận

- Chưa có mô hình 3D (`.glb`/`.gltf`), texture, animation hoặc audio; toàn bộ 21 ảnh trong `HinhanhgameUSSH/` là ảnh tham chiếu thực tế.
- Chưa cài Blender; khi bước sang giai đoạn dựng mesh kiến trúc USSH theo ảnh thực tế, cần xác nhận quy trình Blender/GLB hoặc công cụ 3D phù hợp.
- `apps/server` có file `.env` cục bộ (đã gitignore) dùng thông tin dev nội bộ khớp `docker-compose.yml`; trước khi triển khai ngoài local cần đổi sang mật khẩu mạnh và cấu hình TLS/firewall riêng.
