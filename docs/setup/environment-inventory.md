# Environment Inventory – USSH Virtual Sports Arena

**Ngày cập nhật:** 26/12/2026  
**Thư mục gốc workspace:** `d:\USSH-Game`  
**Hệ điều hành:** Microsoft Windows 11 Home Single Language (10.0.26300, 64-bit)  
**Shell:** Windows PowerShell 5.1

## 1. Công cụ hệ thống

| Công cụ | Trạng thái | Phiên bản | Đường dẫn / Ghi chú |
|---|---|---|---|
| Node.js | Có sẵn (tái sử dụng) | `v24.15.0` (LTS) | `C:\Program Files\nodejs\node.exe` |
| npm | Có sẵn (tái sử dụng) | `11.12.1` | `C:\Program Files\nodejs\npm.ps1` |
| pnpm | Có sẵn (tái sử dụng) | `12.18.0` | `C:\Users\GIA KHANH\AppData\Roaming\npm\pnpm.ps1` (ghim vào `packageManager`) |
| Git | Có sẵn (tái sử dụng) | `2.54.0.windows.1` | `C:\Program Files\Git\cmd\git.exe` (branch `main`) |
| GitHub CLI (`gh`) | Có sẵn | `2.106.1` | — |
| Docker Desktop | Có sẵn (đã bật) | `4.101.0` | Image cache sẵn `postgres:16-alpine` |
| PostgreSQL Server (native Windows) | Chưa cài | — | Sử dụng Docker Compose (`postgres:16-alpine`) theo phê duyệt |
| `psql` CLI (native Windows) | Chưa cài trong PATH | — | Có sẵn bên trong container `ussh-sports-arena-postgres` |
| Blender | Đã cài đặt (`winget`) | `5.3.1` | `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` — kết hợp plugin chính thức **Blender Lab MCP** (chỉnh & xem trực quan) và script headless `assets-src/blender/build_arena_assets.py` theo `assets-src/blender/CONTRACT.md` |
| Chrome (Local Visual QA) | Có sẵn | — | Dùng kèm `playwright-core` (`devDependencies` ở root) cho kiểm chứng WebGL headless |

## 2. Container & Cổng mạng

| Thành phần | Cổng | Ràng buộc mạng | Trạng thái |
|---|---:|---|---|
| `@ussh/web` (Next.js App Router) | `3000` | localhost | Sẵn sàng |
| `@ussh/server` (Colyseus 0.18) | `2567` | `0.0.0.0` | Sẵn sàng |
| PostgreSQL 16 (Docker `ussh-sports-arena-postgres`) | `5432` | `127.0.0.1` | `healthy`, DB `ussh_sports_arena_dev` |

> Lưu ý: Máy có sẵn một số container Docker của dự án khác (`qlsktt_*`, `lichhoc-*`, v.v.). Toàn bộ các container đó **không bị chạm tới**.

## 3. Cấu hình workspace, Plugins & Agent Skills

- `pnpm-workspace.yaml` thiết lập `autoInstallPeers: false` để tránh pnpm v12 tự tải peer dependency tùy chọn `@colyseus/uwebsockets-transport`. Dự án dùng `@colyseus/ws-transport` mặc định.
- **Plugin Antigravity đã cài:** **Blender** (`antigravity-plugins-official/plugin/blender` — kết nối add-on chính thức Blender Lab MCP khi mở Blender Desktop).
- **Rules (`always_on`):**
  - `.agents/rules/git-commit-policy.md` — cấm tự ý `git add`/`commit`/`push`/`tag` khi chưa có lệnh rõ ràng.
  - `.agents/rules/art-direction-and-workflow.md` — Hiến pháp mỹ thuật Pixar *Luca* × *Nintendo Switch Sports* + Real-Photo USSH & workflow thống nhất.
- **Skills (`.agents/skills/`):** Tổng **25 skill** (`3` skill dự án `ussh-*` + `22` skill kỹ thuật trong `skills-lock.json`; đã gỡ 10 skill gây xung đột Art Style/góc nhìn).
- **Thư viện 3D trong `@ussh/web`:** Đã cài **Three.js + `@react-three/fiber` + `@react-three/drei` + `postprocessing` + `@react-three/postprocessing` + `three-mesh-bvh`** (giữ tạm `@babylonjs/core` & `@babylonjs/loaders` cho `/play` tới khi migrate Giai đoạn 1).

## 4. Assets & Hạn chế ghi nhận

- Hiện có **14 mô hình 3D (`.glb`)** tại `apps/web/public/assets/models/`:
  - 13 asset môi trường/đạo cụ sinh từ `assets-src/blender/build_arena_assets.py` (`.blend` lưu tại `assets-src/blender/scenes/`): `arena_roof_and_trusses.glb`, `stadium_seat.glb`, `player_bench.glb`, `air_cooler.glb`, `curved_exterior_stair.glb`, `futsal_goal.glb`, `basketball_hoop.glb`, `badminton_net.glb`, `campus_tree.glb`, `campus_bush.glb`, `campus_lamp.glb`, `stone_bench.glb`, `outdoor_fitness.glb`.
  - 1 asset nhân vật cũ: `character_pack.glb` *(chưa có Armature xương chuẩn; dự kiến thay thế bằng avatar Pixar *Luca* có Armature chuẩn ở Giai đoạn 3)*.
- Chưa có file audio riêng.
- `apps/server` có file `.env` cục bộ (đã gitignore) dùng thông tin dev nội bộ khớp `docker-compose.yml`; trước khi triển khai ngoài local cần đổi sang mật khẩu mạnh và cấu hình TLS/firewall riêng.
