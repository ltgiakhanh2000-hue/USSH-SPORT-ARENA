# Framework Overview – USSH Virtual Sports Arena

## 1. Cấu trúc monorepo

```text
d:\USSH-Game/
├─ .agents/
│  ├─ rules/               # git-commit-policy.md, art-direction-and-workflow.md (always_on)
│  └─ skills/              # 25 skill đồng nhất (3 skill dự án ussh-* + 22 skill kỹ thuật)
├─ apps/
│  ├─ web/                 # @ussh/web – Next.js App Router + React 19 + Tailwind CSS v4 + Three.js/R3F (đang chuyển tiếp từ Babylon.js 9)
│  │  ├─ public/assets/    # models/ (14 GLB), textures/, audio/, animations/
│  │  └─ src/
│  │     ├─ app/           # /, /play
│  │     ├─ components/game/
│  │     └─ game/          # core/, scenes/, camera/, characters/, controls/, interactions/, networking/, assets/
│  └─ server/              # @ussh/server – Node.js + Colyseus 0.18 (server-only) + pg
│     └─ src/
│        ├─ config/        # env.ts
│        ├─ database/      # pool.ts (pg.Pool + SELECT 1 health check)
│        ├─ rooms/         # SmokeRoom.ts
│        ├─ services/      # Placeholder
│        ├─ state/         # SmokeState.ts (@colyseus/schema v5 builder API)
│        ├─ app.config.ts  # defineServer, /health, /monitor & playground (dev only)
│        └─ index.ts       # dotenv + @colyseus/tools listen()
├─ assets-src/
│  └─ blender/             # CONTRACT.md, build_arena_assets.py, scenes/*.blend
├─ packages/
│  └─ shared/              # @ussh/shared – ESM NodeNext types, constants, message contracts
├─ docs/
│  ├─ setup/environment-inventory.md
│  ├─ architecture/framework-overview.md
│  ├─ design/arena-redesign-proposal.md
│  ├─ visual-direction/    # Đánh giá engine, Art Bible & lộ trình Three.js
│  ├─ prototype-audit.md
│  └─ USSH_Virtual_Sports_Arena_Design_Spec.md  # Nguồn đặc tả duy nhất
├─ HinhanhgameUSSH/        # 21 ảnh thực tế tham chiếu kiến trúc, khán đài, sân và đồng phục
├─ prototype-inbox/        # Prototype cũ đã cô lập để tham khảo (không nằm trong workspace build)
├─ docker-compose.yml      # PostgreSQL 16 Alpine cục bộ (127.0.0.1:5432)
├─ pnpm-workspace.yaml
├─ pnpm-lock.yaml          # Lockfile duy nhất ở root
├─ skills-lock.json        # Theo dõi 22 skill cộng đồng đã chọn lọc
└─ package.json
```

## 2. Ranh giới trách nhiệm

| Workspace | Công nghệ | Trách nhiệm |
|---|---|---|
| `@ussh/web` | Next.js 16.5.3 (App Router), React 19.3.1, Tailwind CSS 4.3.3, **Three.js + R3F v9 + Drei v10 + Postprocessing + `three-mesh-bvh`** *(đã cài gói; `/play` tạm chạy Babylon.js 9.40.0 tới khi migrate Giai đoạn 1)*, `@colyseus/sdk` 0.18.x | Website, UI/HUD, canvas 3D client-only, gọi WebSocket Colyseus |
| `@ussh/server` | Colyseus 0.18.x, `@colyseus/schema` 5.x, Express 5, `pg` 8.x | Room authoritative, đồng bộ WebSocket mặc định, `/health`, kết nối PostgreSQL |
| `@ussh/shared` | TypeScript 5.9 (ESM `NodeNext`) | Types (`SportId`, `ParticipantRole`, `MatchLifecycleStatus`, `ServerHealthResponse`), constants (`SPORTS_CATALOG`, `DEFAULT_PORTS`, `SMOKE_ROOM_NAME`) |

## 3. Quy tắc kỹ thuật & mỹ thuật quan trọng

### Art Direction & Quy trình Blender Hybrid
- **Nguồn chuẩn duy nhất:** [.agents/rules/art-direction-and-workflow.md](../../.agents/rules/art-direction-and-workflow.md) và [assets-src/blender/CONTRACT.md](../../assets-src/blender/CONTRACT.md).
- **Nhân vật:** Pixar *Luca* × *Nintendo Switch Sports* (`4.2–4.6` đầu, Soft Stylized PBR, 1 Armature xương chuẩn).
- **Môi trường:** Real-Photo USSH → Pixar/Nintendo Harmonization (bám `HinhanhgameUSSH/`, bevel mềm, bóng đổ xanh tím `#7A8FB8`).
- **Blender 5.3.1 Hybrid:** Kết hợp plugin chính thức **Blender Lab MCP** (tinh chỉnh & quan sát trực quan viewport; không gọi `read_factory_settings()` khi nối MCP) và script Python tái lập.

### Next.js & 3D Engine (Chuyển tiếp Babylon.js → Three.js/R3F)
- Mọi canvas 3D chỉ chạy ở client (`"use client"`, `dynamic(..., { ssr: false })`).
- **Tuyệt đối không trộn Babylon.js và Three.js trong cùng một canvas.** Route `/play` hiện dùng Babylon.js 9 cho tới khi triển khai Giai đoạn 1 migration sang R3F.
- Khi viết scene R3F: toàn bộ di chuyển, camera, nội suy Colyseus và animation 100 người chơi chạy trong `useFrame` qua refs/`InstancedMesh` (không `setState` mỗi frame).

### Colyseus 0.18
- Sử dụng API mới của Colyseus 0.18 (`defineServer`, `defineRoom`, `schema({ ... })` với `t.*`, `messages = { ... }`, `CloseCode`).
- Dùng transport WebSocket mặc định (`@colyseus/ws-transport`). Không dựng WebSocket server riêng.
- `smoke_room` chỉ dùng để nghiệm thu kết nối client-server; không chứa gameplay.
- Dev mode bật sẵn `/monitor` và `/` (Colyseus Playground) khi `NODE_ENV !== "production"`.

### PostgreSQL (Docker)
- Chạy qua `docker-compose.yml` (`postgres:16-alpine`), bind loopback `127.0.0.1:5432`, volume bền vững `ussh_sports_arena_pgdata`.
- Chỉ `@ussh/server` được kết nối DB qua `pg.Pool`.
- Chưa tạo bảng nghiệp vụ trong bước scaffold; `/health` chỉ chạy `SELECT 1`.

## 4. Biến môi trường & Cổng

- `apps/web/.env.example`: `NEXT_PUBLIC_COLYSEUS_URL=ws://localhost:2567`
- `apps/server/.env.example`: `PORT`, `HOST`, `DATABASE_URL`, `CLIENT_ORIGIN`
- Không đưa `DATABASE_URL` hoặc secret server vào `NEXT_PUBLIC_*`.
- Cổng dev: Web `3000`, Colyseus `2567`, PostgreSQL `5432`.
