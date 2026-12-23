# Framework Overview – USSH Virtual Sports Arena

## 1. Cấu trúc monorepo

```text
d:\USSH-Game/
├─ apps/
│  ├─ web/                 # @ussh/web – Next.js App Router + React 19 + Tailwind CSS v4 + Babylon.js 9
│  │  ├─ public/assets/    # models/, textures/, audio/, animations/ (.gitkeep)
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
├─ packages/
│  └─ shared/              # @ussh/shared – ESM NodeNext types, constants, message contracts
├─ docs/
│  ├─ setup/environment-inventory.md
│  ├─ architecture/framework-overview.md
│  ├─ prototype-audit.md
│  └─ USSH_Virtual_Sports_Arena_Design_Spec.md
├─ HinhanhgameUSSH/        # 21 ảnh thực tế tham chiếu kiến trúc, khán đài, sân và đồng phục
├─ prototype-inbox/        # Prototype cũ đã cô lập để tham khảo (không nằm trong workspace build)
├─ docker-compose.yml      # PostgreSQL 16 Alpine cục bộ (127.0.0.1:5432)
├─ pnpm-workspace.yaml
├─ pnpm-lock.yaml          # Lockfile duy nhất ở root
└─ package.json
```

## 2. Ranh giới trách nhiệm

| Workspace | Công nghệ | Trách nhiệm |
|---|---|---|
| `@ussh/web` | Next.js 16.5.3 (App Router), React 19.3.1, Tailwind CSS 4.3.3, Babylon.js 9.40.0, `@colyseus/sdk` 0.18.x | Website, UI/HUD, canvas 3D client-only, gọi WebSocket Colyseus |
| `@ussh/server` | Colyseus 0.18.x, `@colyseus/schema` 5.x, Express 5, `pg` 8.x | Room authoritative, đồng bộ WebSocket mặc định, `/health`, kết nối PostgreSQL |
| `@ussh/shared` | TypeScript 5.9 (ESM `NodeNext`) | Types (`SportId`, `ParticipantRole`, `MatchLifecycleStatus`, `ServerHealthResponse`), constants (`SPORTS_CATALOG`, `DEFAULT_PORTS`, `SMOKE_ROOM_NAME`) |

## 3. Quy tắc kỹ thuật quan trọng

### Next.js & Babylon.js
- Babylon.js chỉ chạy trong browser.
- `apps/web/src/components/game/PlayWorkspaceClient.tsx` (`"use client"`) thực hiện `dynamic(() => import("./BabylonSmokeCanvas"), { ssr: false })`.
- `createBabylonApp.ts` quản lý khởi tạo, `resize`, `webglcontextlost`/`webglcontextrestored`, và `dispose()` đầy đủ để an toàn dưới React Strict Mode.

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
