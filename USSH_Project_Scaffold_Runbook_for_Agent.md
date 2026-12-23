# USSH Virtual Sports Arena – Project Setup Runbook for AI Coding Agent

**Phiên bản:** 1.0  
**Ngày:** 23/12/2026  
**Mục tiêu:** Giao cho coding agent tự kiểm tra môi trường, thiết lập framework, cấu hình pnpm monorepo, kiểm thử và chuẩn bị tiếp nhận prototype từ Google AI Studio.  
**Phạm vi:** Chỉ thiết lập nền móng kỹ thuật. Chưa phát triển gameplay hoàn chỉnh, chưa tạo sáu môn thể thao, chưa triển khai hệ thống tài khoản hoàn chỉnh và chưa triển khai production.

---

## 0. Chỉ thị quan trọng dành cho Agent

Bạn là Senior Full-stack / Multiplayer Game Engineer phụ trách thiết lập nền tảng kỹ thuật cho dự án **USSH Virtual Sports Arena**.

Hãy tự thực hiện các bước kiểm tra và thiết lập được mô tả trong tài liệu này. Không chỉ đưa ra hướng dẫn; hãy trực tiếp thao tác trong workspace hiện tại khi có đủ quyền. Sau mỗi nhóm thao tác lớn, kiểm tra kết quả trước khi tiếp tục.

### 0.1. Nguồn yêu cầu cần đọc

Trước khi thay đổi bất kỳ file nào:

1. Đọc toàn bộ file `USSH_Virtual_Sports_Arena_Design_Spec.md` nếu file này đã được đặt trong thư mục gốc hoặc `docs/`.
2. Kiểm tra toàn bộ nội dung thư mục dự án hiện tại.
3. Kiểm tra thư mục `prototype-inbox/` nếu đã tồn tại.
4. Đọc `package.json`, lockfile, cấu hình TypeScript, cấu hình Next.js/Colyseus hiện có trước khi thay đổi.

Tài liệu thiết kế sản phẩm là nguồn yêu cầu nghiệp vụ. Tài liệu này là nguồn quy định việc thiết lập framework. Nếu có khác biệt:

- Không tự ý thay đổi yêu cầu sản phẩm đã được người dùng duyệt.
- Không tự ý thay đổi kiến trúc kỹ thuật đã được chốt.
- Ghi nhận xung đột trong báo cáo và chọn phương án ít phá vỡ hệ thống nhất.

### 0.2. Giới hạn phạm vi lần thực hiện này

Được phép:

- Kiểm tra môi trường máy tính và các công cụ đã cài.
- Cài dependency còn thiếu trong phạm vi dự án.
- Cài hoặc cập nhật công cụ Node.js/pnpm khi thực sự cần thiết và không làm hỏng môi trường hiện tại.
- Tạo monorepo, Next.js app, Colyseus server app và shared package.
- Cấu hình TypeScript, lint, scripts, biến môi trường mẫu, Git và tài liệu vận hành.
- Tạo endpoint kiểm tra sức khỏe tối thiểu cho web/server/database nếu cần để nghiệm thu framework.
- Kiểm tra prototype và phân loại file, nhưng chưa tích hợp vào code chính nếu chưa được duyệt.

Không được tự ý:

- Xóa hoặc reset database hiện có.
- Ghi đè một dự án đang tồn tại mà chưa kiểm tra và backup.
- Ghi đè `package.json`, `pnpm-lock.yaml`, `next.config.*`, `tsconfig.json`, `.env` hoặc cấu hình hiện có mà không đọc và đánh giá trước.
- Công khai secret, password, API key hoặc nội dung `.env` trong log/báo cáo.
- Đưa `DATABASE_URL` hoặc secret server vào biến `NEXT_PUBLIC_*`.
- Cài thêm một game engine khác như Three.js/Phaser nếu chưa có lý do và chưa được duyệt.
- Tạo WebSocket server riêng để thay thế chức năng transport mặc định của Colyseus.
- Cài Redis, Supabase, Firebase, ORM hoặc dịch vụ bên ngoài khi chưa có yêu cầu rõ ràng.
- Xây gameplay hoàn chỉnh, luật sáu môn, matchmaking hoàn chỉnh, NPC AI hoặc hệ thống tài khoản trong nhiệm vụ scaffold này.
- Tự ý di chuyển, đổi tên hoặc xóa file gốc trong `prototype-inbox/`.

Nếu thao tác hệ thống cần quyền Administrator hoặc có nguy cơ ảnh hưởng phần mềm khác, hãy dừng tại bước đó, ghi rõ lý do và đưa ra lệnh cần chạy. Không tìm cách vượt quyền.

---

## 1. Kiến trúc công nghệ đã chốt

### 1.1. Sơ đồ thành phần

```text
Browser
  |
  | HTTPS
  v
apps/web – Next.js App Router
  |-- React UI: menu, HUD, profile, chat, trang web
  |-- Babylon.js: canvas 3D, scene, camera, avatar, assets
  |
  | WebSocket (Colyseus SDK)
  v
apps/server – Node.js + Colyseus
  |-- Rooms / session management
  |-- Multiplayer state synchronization
  |-- Matchmaking và game rules (sẽ triển khai ở giai đoạn sau)
  |-- Server-side NPC/match state (sẽ triển khai ở giai đoạn sau)
  |
  | PostgreSQL driver / SQL
  v
PostgreSQL
  |-- user profiles, progression, match records (sẽ triển khai sau)
  |-- không dùng để lưu từng frame hoặc tọa độ di chuyển liên tục

packages/shared
  |-- TypeScript types, constants, message contracts dùng chung
```

### 1.2. Trách nhiệm của từng thành phần

| Thành phần | Công nghệ | Trách nhiệm |
|---|---|---|
| Web application | Next.js App Router + React + TypeScript | Routing, giao diện website, menu, HUD và vùng chứa game |
| 3D client | Babylon.js | Scene 3D, camera third-person, avatar, hoạt ảnh, input, render và client-side interaction |
| Game server | Node.js + Colyseus | Room, matchmaking, state synchronization, luật chơi authoritative và xử lý phiên chơi |
| Network | WebSocket thông qua Colyseus | Giao tiếp hai chiều thời gian thực giữa browser và Colyseus |
| Database | PostgreSQL | Dữ liệu lâu dài như hồ sơ, thành tích, lịch sử trận và cấu hình |
| Shared package | TypeScript | Kiểu dữ liệu, constants và contracts dùng chung giữa web và server |
| Package manager | pnpm Workspace | Quản lý dependencies và packages trong monorepo |
| Version control | Git | Theo dõi thay đổi và phục hồi phiên bản |

### 1.3. Quy tắc phân tách Next.js và Babylon.js

- Next.js quản lý phần website và React UI.
- Babylon.js chỉ khởi tạo trong trình duyệt.
- Engine, Scene, Canvas và browser APIs không được khởi tạo trong React Server Component.
- Dùng Client Component cho vùng game.
- Nếu cần `dynamic(..., { ssr: false })`, phải đặt việc dynamic import bên trong một Client Component theo quy tắc Next.js hiện hành.
- Quản lý vòng đời Babylon Engine/Scene rõ ràng: khởi tạo khi mount, giải phóng listener, observer, engine và tài nguyên khi unmount.
- Không để React re-render thông thường tạo lại Babylon Engine không cần thiết.
- Không biến Next.js API routes thành game loop hoặc nơi đồng bộ từng frame.

### 1.4. Quy tắc Colyseus và WebSocket

- Colyseus là multiplayer framework và là đầu mối quản lý Room.
- Dùng SDK chính thức `@colyseus/sdk` ở browser.
- Dùng transport WebSocket mặc định của Colyseus trừ khi có yêu cầu kỹ thuật đã được chứng minh.
- Không xây WebSocket server song song chỉ để đồng bộ chuyển động.
- Logic quyết định kết quả trận đấu phải nằm ở server (authoritative server), không tin kết quả do client tự gửi.
- Room là phiên chơi logic; không mặc định đồng nhất Room với một phòng kiến trúc vật lý.
- State visibility phải được thiết kế theo khu vực và vai trò: venue, participant, spectator; không broadcast mọi trạng thái cho mọi người nếu không cần.

### 1.5. Quy tắc PostgreSQL

- Dùng PostgreSQL độc lập, không yêu cầu Supabase.
- Chỉ server được phép giữ thông tin kết nối database.
- Không kết nối PostgreSQL trực tiếp từ browser.
- Có thể dùng `pg` ở giai đoạn scaffold để kiểm tra kết nối; lựa chọn ORM/migration tool để sau khi có thiết kế database.
- Không lưu vị trí nhân vật hoặc trạng thái thay đổi liên tục vào PostgreSQL.
- Chỉ lưu dữ liệu bền vững và sự kiện/kết quả cần truy vấn sau này.
- Không thêm Redis ở giai đoạn scaffold.
- Không tạo schema nghiệp vụ nếu chưa có phê duyệt thiết kế database.

---

## 2. Kiểm tra môi trường trước khi cài đặt

Máy phát triển dự kiến là Windows + VS Code + PowerShell. Nếu workspace đang chạy trong WSL/Linux, hãy nhận diện đúng môi trường và dùng lệnh phù hợp, không trộn đường dẫn Windows với Linux.

### 2.1. Thu thập thông tin hiện có

Kiểm tra các lệnh sau nếu chạy trên Windows PowerShell:

```powershell
node --version
npm --version
pnpm --version
git --version
psql --version
where.exe node
where.exe pnpm
where.exe git
Get-Service *postgres*
```

Nếu một lệnh không tồn tại, ghi nhận là chưa có hoặc chưa nằm trong PATH; không vội kết luận phần mềm server chưa được cài.

Phải phân biệt:

- `psql` là PostgreSQL command-line client.
- PostgreSQL Server là tiến trình/service database.
- Có `psql` không có nghĩa PostgreSQL Server đang chạy.
- Không có `psql` trong PATH cũng không chứng minh PostgreSQL Server chưa được cài.

Nếu cần xác minh PostgreSQL sâu hơn, kiểm tra service/process và khả năng kết nối bằng thông tin xác thực đã được cung cấp. Không in password ra màn hình hoặc báo cáo.

### 2.2. Node.js

- Ưu tiên Node.js thuộc nhánh LTS được Node.js Project hỗ trợ tại thời điểm thực hiện.
- Tại ngày lập tài liệu, Node.js 26 và 24 thuộc LTS; Node.js 27 đang ở Current/Alpha, không chọn bản Current/Alpha cho nền tảng dự án.
- Ưu tiên Node.js 26 LTS nếu Next.js, Colyseus và dependencies thực tế đều tương thích; nếu gặp vấn đề tương thích đã xác minh, chọn Node.js 24 LTS.
- Nếu máy đã có Node.js 24 hoặc 26 và các lệnh build/test đều chạy, không nâng cấp chỉ vì có bản mới hơn.
- Không tự downgrade Node.js.
- Next.js hiện yêu cầu tối thiểu Node.js 20.9; kiểm tra lại yêu cầu chính thức của phiên bản Next.js được cài.
- Ghi phiên bản chính xác vào báo cáo và tạo `.nvmrc` hoặc `.node-version` nếu phù hợp với cách quản lý Node.js trên máy.

### 2.3. pnpm

- Dùng pnpm làm package manager duy nhất của repository.
- Ưu tiên pnpm 12 stable nếu tương thích với Node.js đang chọn.
- Kiểm tra `pnpm --version` trước khi cài.
- Nếu đã có pnpm tương thích, giữ nguyên.
- Nếu chưa có hoặc quá cũ/không tương thích, cài pnpm 12 theo tài liệu chính thức. Trên Windows, tài liệu pnpm khuyến nghị cài qua npm để tránh một số vấn đề Windows Defender với standalone binary.
- Ghim đúng phiên bản pnpm thực tế vào trường `packageManager` của root `package.json`; không ghi placeholder như `12.x.x`.
- Không sử dụng npm/yarn để cài dependency cho các workspace sau khi pnpm đã được thiết lập.

Lệnh cài pnpm trên Windows khi thực sự cần:

```powershell
npm install -g pnpm@12
```

Sau đó mở terminal mới và kiểm tra lại `pnpm --version`.

### 2.4. Git

- Nếu Git đã có, sử dụng phiên bản hiện tại.
- Nếu thư mục đã là Git repository, kiểm tra `git status` và branch trước khi thay đổi.
- Không chạy `git init` mù quáng trong repository đã tồn tại.
- Không commit file `.env`, secrets, database dump hoặc tài sản có quyền sử dụng chưa rõ.

### 2.5. PostgreSQL

- Kiểm tra PostgreSQL Server đã cài và service đang chạy chưa.
- Nếu đang hoạt động, tái sử dụng thay vì cài một PostgreSQL Server thứ hai.
- Không restart service đang phục vụ database khác nếu chưa có lý do và chưa được phép.
- Tạo database phát triển riêng tên dự kiến `ussh_sports_arena_dev` chỉ khi chưa tồn tại và có đủ quyền.
- Nếu database cùng tên đã tồn tại, không drop, recreate, truncate hoặc reset. Kiểm tra metadata và báo cáo.
- Nếu không có quyền tạo database, không reset hoặc đổi password; ghi rõ thao tác cần chủ máy cấp quyền.
- Kiểm tra kết nối bằng `SELECT 1` khi có credentials hợp lệ.
- Không tạo bảng nghiệp vụ ở nhiệm vụ scaffold này.

### 2.6. Blender và công cụ asset

- Không cần cài Blender chỉ để tạo framework.
- Nếu Blender đã có, ghi nhận phiên bản.
- Nếu chưa có, không cài trong nhiệm vụ scaffold trừ khi agent cần chuyển đổi/kiểm tra asset và người dùng đã yêu cầu.
- Không cài thêm công cụ tạo mesh/AI không cần thiết.

---

## 3. Cấu trúc monorepo mục tiêu

Dựng cấu trúc gần với sau đây. Có thể điều chỉnh chi tiết sau khi kiểm tra template chính thức, nhưng phải giữ ranh giới kiến trúc:

```text
USSH-Sports-Arena/
├─ apps/
│  ├─ web/                         # Next.js App Router + Babylon.js
│  │  ├─ public/
│  │  │  └─ assets/
│  │  │     ├─ models/
│  │  │     ├─ textures/
│  │  │     ├─ audio/
│  │  │     └─ animations/
│  │  └─ src/
│  │     ├─ app/                   # Next.js routes/layouts
│  │     ├─ components/            # React UI components
│  │     ├─ game/                  # Babylon.js integration
│  │     │  ├─ core/
│  │     │  ├─ scenes/
│  │     │  ├─ camera/
│  │     │  ├─ characters/
│  │     │  ├─ controls/
│  │     │  ├─ interactions/
│  │     │  └─ assets/
│  │     ├─ lib/
│  │     ├─ hooks/
│  │     └─ styles/
│  │
│  └─ server/                      # Node.js + Colyseus
│     └─ src/
│        ├─ rooms/
│        ├─ state/
│        ├─ services/
│        ├─ database/
│        ├─ config/
│        └─ index.ts
│
├─ packages/
│  └─ shared/                      # Shared TypeScript contracts/types
│     └─ src/
│        ├─ types/
│        ├─ constants/
│        └─ index.ts
│
├─ docs/
│  ├─ USSH_Virtual_Sports_Arena_Design_Spec.md
│  └─ architecture/
├─ prototype-inbox/                # Raw exports from Google AI Studio; do not overwrite
├─ .env.example                    # Root-level example only if required
├─ .gitignore
├─ package.json
├─ pnpm-workspace.yaml
├─ pnpm-lock.yaml
└─ README.md
```

Không cần tạo trước mọi thư mục rỗng nếu chưa có nội dung. Tuy nhiên, phải tạo đúng các workspace ứng dụng `apps/web`, `apps/server` và package dùng chung `packages/shared`.

### 3.1. Root workspace

Root `package.json` phải:

- Có `private: true`.
- Có trường `packageManager` ghim đúng phiên bản pnpm.
- Có `engines` phù hợp với Node.js đã chọn.
- Chứa scripts điều phối workspace ở mức root khi có thể.
- Không chứa dependency runtime của web/server nếu dependency chỉ được dùng ở workspace con.

`pnpm-workspace.yaml` tối thiểu:

```yaml
packages:
  - "apps/*"
  - "packages/*"
```

Không tạo nhiều `pnpm-lock.yaml` trong từng app. Dùng một lockfile ở root.

### 3.2. Quy tắc workspace package

- Tên package nên dùng namespace `@ussh/*`.
- Web package: `@ussh/web`.
- Server package: `@ussh/server`.
- Shared package: `@ussh/shared`.
- Khi web/server phụ thuộc package nội bộ, dùng giao thức `workspace:*`.
- Đảm bảo package shared có cách export TypeScript hợp lệ cho cả Next.js và server; chạy typecheck/build thực tế để kiểm chứng.
- Không dùng alias đường dẫn chỉ hoạt động trong một app để thay thế package shared mà server không resolve được.

---

## 4. Tạo ứng dụng Web bằng Next.js

### 4.1. Quyết định đã chốt

- Framework: Next.js.
- Router: App Router.
- Language: TypeScript.
- UI: React.
- 3D: Babylon.js.
- Không chuyển sang Vite làm frontend chính.
- Không dùng Three.js hoặc React Three Fiber thay Babylon.js nếu chưa được duyệt.

### 4.2. Khởi tạo

Dùng `create-next-app` chính thức với pnpm. Tham khảo cú pháp hiện hành:

```powershell
pnpm create next-app@latest apps/web
```

Khi CLI hỏi, chọn hoặc cấu hình:

- TypeScript: Yes.
- ESLint: Yes.
- App Router: Yes.
- `src/` directory: Yes.
- Import alias: `@/*`.
- Package manager: pnpm.
- Tailwind CSS: chỉ bật nếu prototype hiện có sử dụng Tailwind hoặc có lý do giao diện rõ ràng; nếu không, ưu tiên CSS Modules/global CSS để tránh thêm một hệ styling không cần thiết.
- React Compiler/cache options: chọn theo mặc định ổn định của template hiện tại, không bật tính năng experimental nếu không cần.
- Agent instructions (`AGENTS.md`): bật nếu CLI hỗ trợ.

Nếu CLI yêu cầu một tên package khác, điều chỉnh package name thành `@ussh/web` sau khi scaffold.

### 4.3. Dependency Babylon.js và Colyseus SDK

Cài trong `apps/web`, không cài ở root nếu chỉ web sử dụng:

- `@babylonjs/core`
- `@babylonjs/loaders`
- `@colyseus/sdk`

Không cài thêm các thư viện 3D trùng vai trò.

### 4.4. Cấu trúc game client

Tạo cấu trúc tối thiểu có thể mở rộng:

```text
src/game/
├─ core/             # Engine lifecycle, game bootstrap
├─ scenes/           # Scene composition
├─ camera/           # Third-person camera
├─ characters/       # Avatar, animation controller
├─ controls/         # WASD, mouse, pointer lock
├─ interactions/     # Interaction contracts/registry
├─ networking/       # Colyseus client adapter
└─ assets/           # Asset registry/loaders
```

Chỉ tạo skeleton và một màn hình test tối thiểu; chưa dựng nhà thi đấu hoàn chỉnh.

### 4.5. Quy tắc React/Babylon lifecycle

- Babylon Engine chỉ được tạo trong browser.
- Dùng một Client Component làm host cho canvas/game.
- Tách React UI khỏi Babylon scene.
- Khởi tạo engine sau khi canvas đã mount.
- Xử lý resize.
- Xử lý lỗi WebGL/context loss ở mức cơ bản nếu có thể.
- Dispose scene/engine và remove event listeners khi component unmount.
- Không tạo nhiều engine do React Strict Mode hoặc do re-render ngoài ý muốn.
- Không dùng `window`, `document`, `navigator`, WebGL hoặc localStorage trong Server Component.
- Không đặt toàn bộ game thành một component React khổng lồ.
- Không để Babylon.js phụ thuộc trực tiếp vào cấu trúc DOM bên ngoài canvas trừ khi có adapter được quản lý rõ.

### 4.6. Giao diện web tối thiểu

Chỉ cần có:

- Trang `/` hoặc trang landing đơn giản.
- Trang `/play` chứa game canvas placeholder/test scene.
- Loading/error state cơ bản.
- Layout responsive đủ để không phá vỡ canvas trên desktop.

Chưa cần login/register thực sự, profile, leaderboard hoặc shop.

---

## 5. Tạo Colyseus Server

### 5.1. Khởi tạo server

Đọc hướng dẫn Colyseus mới nhất trước khi chạy generator. Phiên bản tài liệu hiện tại là Colyseus v0.18.

Dùng generator chính thức, ưu tiên layout server-only để không tạo một frontend thứ hai:

```powershell
pnpm create colyseus-app@latest apps/server --ts --layout server --preset minimal --no-install
```

Nếu cú pháp hoặc tùy chọn generator thay đổi, chạy `--help` và dùng cú pháp được phiên bản đang cài hỗ trợ. Không dùng hướng dẫn Colyseus cũ nếu khác API hiện tại.

Sau khi scaffold:

- Đặt tên package thành `@ussh/server`.
- Đưa dependencies về quản lý bằng pnpm workspace ở root.
- Xóa lockfile con chỉ khi đã xác nhận đó là lockfile phát sinh ngoài ý muốn và không chứa trạng thái cần giữ.
- Không tạo client Vite trong server app.

### 5.2. Các dependency

- Giữ dependencies do Colyseus generator tạo ra nếu phù hợp.
- Dùng TypeScript.
- Dùng WebSocket transport mặc định của Colyseus.
- Thêm `pg` và `@types/pg` để có thể kết nối PostgreSQL.
- Chỉ thêm `dotenv` nếu cần cho cách chạy/Node.js hiện dùng; tránh thêm dependency trùng với cơ chế env đã có.
- Không tự thêm ORM hoặc migration framework ở bước này.

### 5.3. Skeleton server

Tạo hoặc giữ các module tối thiểu:

```text
src/
├─ rooms/
├─ state/
├─ services/
├─ database/
├─ config/
└─ index.ts
```

Yêu cầu:

- Server có thể khởi động độc lập.
- Có log startup rõ ràng.
- Có endpoint health/status nếu phù hợp với cấu hình Colyseus hiện tại.
- Có thể kiểm tra trạng thái PostgreSQL mà không làm lộ credentials.
- Không cần triển khai các Room thể thao thật.
- Có thể tạo một health/test room tối thiểu nếu đó là cách đơn giản và an toàn nhất để xác minh SDK Client kết nối thành công; ghi rõ đây chỉ là smoke-test room, không phải gameplay.

### 5.4. Colyseus API và Agent Skill

- Kiểm tra đúng phiên bản Colyseus đã cài trước khi viết code.
- Không dùng import/API của các phiên bản Colyseus cũ.
- Đọc tài liệu v0.18 và skill chính thức nếu coding agent hỗ trợ.
- Có thể cài project skill theo hướng dẫn chính thức:

```powershell
npx skills add colyseus/skill
```

- Không tự viết Room/Schema dựa trên trí nhớ của model nếu tài liệu API hiện hành có khác biệt.

---

## 6. Shared package

Tạo package `@ussh/shared` để chứa những thứ thực sự được web và server dùng chung.

Ở giai đoạn scaffold, chỉ cần chuẩn bị:

- Các type cơ bản cho PlayerId, RoomId, CourtId, SportId và Role nếu cần.
- Constants không nhạy cảm, ví dụ các sport identifiers.
- Message contracts ở mức khung.
- Không chứa Babylon Mesh, Scene, DOM types hoặc code chỉ chạy ở browser.
- Không chứa database implementation.
- Không chứa business logic chỉ server được quyền quyết định.

Chọn cơ chế build/export phù hợp để cả Next.js và Node.js/Colyseus resolve được. Sau đó chạy typecheck/build cho từng app. Không để `shared` hoạt động trong editor nhưng lỗi lúc production build.

---

## 7. PostgreSQL – thiết lập an toàn

### 7.1. Phạm vi hiện tại

- PostgreSQL là database chính.
- Không sử dụng Supabase làm điều kiện bắt buộc.
- Không sử dụng SQLite làm database production thay thế.
- Chưa tạo bảng nghiệp vụ ở bước scaffold.
- Chỉ kiểm tra kết nối `SELECT 1` nếu credentials và server đã sẵn sàng.

### 7.2. Database phát triển

Tên database đề xuất:

```text
ussh_sports_arena_dev
```

Quy tắc:

1. Kiểm tra database có tồn tại chưa.
2. Nếu chưa tồn tại và có quyền, tạo database riêng này.
3. Nếu đã tồn tại, tuyệt đối không drop/recreate.
4. Không đụng vào database khác trên máy.
5. Không thay đổi cấu hình PostgreSQL global nếu không cần.
6. Không mở PostgreSQL port ra Internet.
7. Không ghi password thật vào file được Git theo dõi.

### 7.3. Driver và kết nối

- Dùng `pg` ở `apps/server`.
- Tạo module pool/connection riêng, không tạo kết nối database trong từng request/game tick.
- Có graceful shutdown cho pool khi server dừng.
- Có timeout/error logging nhưng không log connection string hoặc password.
- Nếu chưa có credentials, tạo `.env.example` và ghi rõ người dùng cần cung cấp giá trị trong `.env` cục bộ; không tự reset password.

---

## 8. Biến môi trường và bảo mật

### 8.1. Ví dụ biến môi trường

`apps/web/.env.example`:

```env
NEXT_PUBLIC_COLYSEUS_URL=ws://localhost:2567
```

`apps/server/.env.example`:

```env
PORT=2567
HOST=0.0.0.0
DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/ussh_sports_arena_dev
CLIENT_ORIGIN=http://localhost:3000
```

Các biến có thể thay đổi theo cấu hình thực tế. Không được commit `.env` thật.

### 8.2. Quy tắc bảo mật

- `NEXT_PUBLIC_*` chỉ dành cho dữ liệu có thể công khai trong browser.
- `DATABASE_URL`, Gemini API key, server secret và credentials chỉ tồn tại phía server.
- Không để client gọi PostgreSQL trực tiếp.
- Không đưa API key vào source code.
- `.gitignore` phải loại trừ `.env`, `.env.*` nhưng cho phép `.env.example`.
- Không đưa token, password hoặc secret vào screenshot/log/báo cáo.
- CORS/origin phải cấu hình rõ cho môi trường development.
- Không bind PostgreSQL ra public interface nếu không có yêu cầu triển khai riêng.

---

## 9. Root scripts và cách chạy toàn dự án

Cần tạo các scripts thống nhất ở root sau khi xác minh script con thực tế:

- `dev`: chạy Next.js và Colyseus cùng lúc.
- `build`: build những workspace có build script.
- `lint`: lint những workspace có lint script.
- `typecheck`: typecheck các package có script.
- `test`: chạy test ở workspace có test script.

Có thể dùng `pnpm --parallel --filter @ussh/web --filter @ussh/server dev` hoặc một công cụ điều phối tương đương nếu phù hợp. Không đoán tên script của Colyseus generator; kiểm tra `apps/server/package.json` trước.

Mục tiêu chạy cuối cùng:

```powershell
pnpm dev
```

Lệnh này cần khởi động cả web và game server với log phân biệt được từng process. Nếu chưa thể có một lệnh chung ổn định, cung cấp hai lệnh riêng và giải thích rõ.

Cổng development đề xuất:

| Thành phần | Cổng |
|---|---:|
| Next.js | 3000 |
| Colyseus | 2567 |
| PostgreSQL | 5432 |

Nếu cổng đang được sử dụng, kiểm tra process trước khi chọn cổng khác. Không tự tắt process không rõ nguồn gốc.

---

## 10. Tích hợp prototype Google AI Studio – chỉ sau khi framework chạy ổn

### 10.1. Nguyên tắc

Prototype từ Google AI Studio có thể có lỗi giao diện, dependency không cần thiết, code React lẫn với Babylon.js, hoặc config riêng. Không được copy toàn bộ prototype rồi ghi đè ứng dụng Next.js.

Đầu tiên giữ nguyên file gốc trong:

```text
prototype-inbox/
```

Nếu thư mục chưa tồn tại, tạo nó. Không sửa file gốc trong giai đoạn audit.

### 10.2. Phân loại file

Mỗi file phải được phân loại:

- `KEEP`: có thể sử dụng sau khi kiểm tra.
- `ADAPT`: có giá trị nhưng phải chỉnh sửa để phù hợp Next.js/monorepo.
- `REBUILD`: nên viết lại vì kiến trúc hoặc chất lượng không đạt.
- `IGNORE`: không cần cho dự án.

Đặc biệt không tự ghi đè:

- `package.json`
- `pnpm-lock.yaml`
- `next.config.*`
- `tsconfig.json`
- `eslint.config.*`
- `.env*`
- `pnpm-workspace.yaml`

### 10.3. Phân loại asset

| Loại file | Vị trí đích đề xuất |
|---|---|
| `.glb`, `.gltf`, `.bin` | `apps/web/public/assets/models/` |
| `.png`, `.jpg`, `.webp` | `apps/web/public/assets/textures/` hoặc images phù hợp |
| `.mp3`, `.wav`, `.ogg` | `apps/web/public/assets/audio/` |
| Animation files | `apps/web/public/assets/animations/` hoặc models tùy định dạng |
| React/TSX/TS components | Chỉ chuyển sau khi audit và điều chỉnh cho App Router |
| CSS/CSS Modules | Chỉ chuyển sau khi kiểm tra xung đột selector và global styles |
| Config và manifest | Không ghi đè; so sánh rồi hợp nhất thủ công |

### 10.4. Kiểm tra asset 3D

Không coi file có đuôi `.glb` là tự động dùng được. Kiểm tra:

- Có load được trong Babylon.js không.
- Có texture/material bị thiếu không.
- Tỷ lệ và hướng trục có hợp lý không.
- Mesh có quá nặng không.
- Có cần collision proxy riêng không.
- License/quyền sử dụng của asset có rõ không.

Ảnh concept không phải mesh 3D. Ảnh đơn không tự cung cấp hình học, collision, topology hay dữ liệu di chuyển.

### 10.5. Báo cáo audit trước khi tích hợp

Tạo `docs/prototype-audit.md` với:

1. Danh sách file.
2. Phân loại KEEP/ADAPT/REBUILD/IGNORE.
3. Dependency đề xuất.
4. Lỗi giao diện và nguyên nhân có thể.
5. Asset 3D có thể sử dụng.
6. Asset cần chỉnh sửa hoặc dựng lại.
7. Kế hoạch tích hợp từng nhóm.

Không chỉnh sửa file gốc trong `prototype-inbox/`.

---

## 11. Chất lượng code và quy tắc kiến trúc

- TypeScript strict mode bật ở web/server/shared nếu dependency/template cho phép.
- Tránh `any`; nếu buộc phải dùng phải có lý do và comment.
- Phân chia module theo trách nhiệm.
- Không để một file/component quản lý toàn bộ game.
- Không đặt game rules ở UI React.
- Không để client tự quyết định điểm số hoặc kết quả trận.
- Không để code server import các package browser-only.
- Không để code browser import `pg` hoặc server secret.
- Giữ dependency ở đúng workspace.
- Dùng workspace protocol cho package nội bộ.
- Không cài thư viện trùng chức năng.
- Không tạo abstraction quá mức cho tính năng chưa có.
- Không xây sáu hệ thống thi đấu riêng nếu có thể chia thành shared match lifecycle và sport-specific rules.
- Tài liệu kỹ thuật quan trọng phải được cập nhật khi cấu trúc thay đổi.

---

## 12. Kiểm thử và tiêu chí nghiệm thu

### 12.1. Environment

- [ ] Đã ghi nhận phiên bản Node.js.
- [ ] Đã ghi nhận phiên bản pnpm.
- [ ] Đã ghi nhận phiên bản Git.
- [ ] Đã kiểm tra PostgreSQL service/client riêng biệt.
- [ ] Không cài trùng công cụ đã có.

### 12.2. Monorepo

- [ ] Root `package.json` hợp lệ và `private: true`.
- [ ] `pnpm-workspace.yaml` khai báo `apps/*`, `packages/*`.
- [ ] Có một `pnpm-lock.yaml` tại root.
- [ ] `pnpm install` chạy thành công.
- [ ] Workspace packages được pnpm nhận diện.

### 12.3. Web

- [ ] Next.js App Router chạy được.
- [ ] TypeScript hoạt động.
- [ ] Có trang cơ bản.
- [ ] Có route `/play` hoặc tương đương.
- [ ] Babylon.js được khởi tạo client-only.
- [ ] Có thể render một scene 3D test đơn giản hoặc có kế hoạch smoke test rõ ràng.
- [ ] Dispose engine/scene đúng vòng đời.

### 12.4. Server

- [ ] Colyseus server khởi động được độc lập.
- [ ] Đang dùng API đúng với phiên bản cài đặt.
- [ ] WebSocket transport hoạt động.
- [ ] Có health/status check hoặc cách kiểm tra tương đương.
- [ ] Có thể xác minh web client kết nối Colyseus nếu đã tạo smoke-test room.

### 12.5. Database

- [ ] PostgreSQL service được nhận diện.
- [ ] Không tác động database khác.
- [ ] Có `.env.example` và `.gitignore` phù hợp.
- [ ] Kết nối thử `SELECT 1` thành công nếu có credentials.
- [ ] Không có secret trong client bundle hoặc Git.
- [ ] Chưa tạo schema nghiệp vụ ngoài phạm vi.

### 12.6. Build và code quality

- [ ] Web build thành công.
- [ ] Server typecheck/build thành công nếu template có scripts tương ứng.
- [ ] Shared package typecheck/build thành công.
- [ ] ESLint không có lỗi nghiêm trọng.
- [ ] Không có lỗi import/runtime rõ ràng.
- [ ] `pnpm dev` khởi động được cả web và server hoặc có hai lệnh dev độc lập được ghi rõ.

### 12.7. Git và bảo mật

- [ ] `.gitignore` loại trừ secrets và artifacts.
- [ ] Không commit `.env` thật.
- [ ] Có README hướng dẫn setup/run.
- [ ] Có kiểm tra `git status` trước khi kết thúc.
- [ ] Không mất file prototype gốc.

---

## 13. Quy trình thực hiện bắt buộc

Thực hiện theo đúng thứ tự sau:

### Phase 0 – Inventory

1. Xác định thư mục gốc và hệ điều hành/shell.
2. Kiểm tra trạng thái Git.
3. Đọc file hiện có.
4. Kiểm tra Node/npm/pnpm/Git/PostgreSQL.
5. Ghi nhận dependency và service hiện có.
6. Chỉ ra những rủi ro trước khi thay đổi.

**Output:** `docs/setup/environment-inventory.md`.

### Phase 1 – Workspace foundation

1. Tạo hoặc chuẩn hóa root package.
2. Tạo `pnpm-workspace.yaml`.
3. Cấu hình `.gitignore`.
4. Ghim package manager.
5. Tạo thư mục apps/packages/docs/prototype-inbox.
6. Chạy `pnpm install`.

### Phase 2 – Web application

1. Scaffold Next.js App Router trong `apps/web`.
2. Kiểm tra cấu hình TypeScript/ESLint.
3. Cài Babylon core/loaders và Colyseus SDK.
4. Tạo game canvas client-only và scene smoke-test tối thiểu.
5. Kiểm tra `next dev` và `next build`.

### Phase 3 – Game server

1. Scaffold Colyseus server-only trong `apps/server` bằng generator chính thức.
2. Kiểm tra API version và cập nhật scripts.
3. Cài `pg` và typings trong đúng workspace.
4. Tạo health check và smoke test nếu khả thi.
5. Kiểm tra server start/build/typecheck.

### Phase 4 – Shared package

1. Tạo `@ussh/shared`.
2. Cấu hình exports/build/typecheck.
3. Kết nối web/server với package bằng `workspace:*` nếu có sử dụng.
4. Chứng minh cả hai app resolve được shared package.

### Phase 5 – Environment and database safety

1. Tạo `.env.example` cho web/server.
2. Kiểm tra `.gitignore`.
3. Kiểm tra PostgreSQL service.
4. Tạo database dev riêng chỉ khi đủ quyền và chưa tồn tại.
5. Kiểm tra `SELECT 1` nếu có credentials.
6. Không tạo schema nghiệp vụ.

### Phase 6 – Root scripts and docs

1. Chuẩn hóa scripts root.
2. Tạo README.
3. Ghi ports và env vars.
4. Ghi các lệnh dev/build/typecheck/lint/test.
5. Ghi các hạn chế còn lại.

### Phase 7 – Prototype audit

1. Kiểm kê `prototype-inbox/`.
2. Phân loại file.
3. Tạo `docs/prototype-audit.md`.
4. Không tích hợp hoặc xóa file trước khi có báo cáo.

### Phase 8 – Final verification

1. Chạy toàn bộ checks trong mục 12.
2. Kiểm tra `git status`.
3. Kiểm tra lockfile và dependency tree.
4. Đảm bảo không có secret bị lộ.
5. Tạo báo cáo nghiệm thu cuối.

---

## 14. Đầu ra bắt buộc sau khi hoàn thành

Agent phải tạo hoặc cập nhật:

```text
docs/
├─ setup/
│  └─ environment-inventory.md
├─ architecture/
│  └─ framework-overview.md
├─ prototype-audit.md             # nếu có prototype-inbox
└─ USSH_Virtual_Sports_Arena_Design_Spec.md  # giữ nguyên tài liệu thiết kế gốc nếu được cung cấp

README.md
.env.example hoặc các file app-level .env.example
```

Báo cáo cuối cùng phải có:

1. Cấu trúc dự án cuối cùng.
2. Phiên bản Node.js, pnpm, Next.js, Babylon.js, Colyseus và PostgreSQL client/server đã phát hiện/cài.
3. Những phần mềm đã có sẵn và được tái sử dụng.
4. Những phần mềm/dependency mới đã cài.
5. Những file cấu hình đã tạo hoặc chỉnh sửa.
6. Những lệnh đã chạy và kết quả.
7. Trạng thái build/lint/typecheck/smoke tests.
8. Trạng thái kết nối PostgreSQL; không kèm secret.
9. Cổng và lệnh chạy ứng dụng.
10. Kết quả audit prototype.
11. Vấn đề chưa giải quyết và nguyên nhân.
12. Các bước cần người dùng duyệt tiếp theo.

Không được tuyên bố hoàn thành nếu chỉ scaffold thư mục mà chưa chạy kiểm tra thực tế.

---

## 15. Prompt thực thi ngắn gọn

> Hãy thực hiện toàn bộ **USSH Project Setup Runbook** này trong workspace hiện tại. Tự kiểm tra môi trường trước, tái sử dụng phần mềm đã có, chỉ cài những gì còn thiếu và tương thích. Thiết lập pnpm monorepo gồm `apps/web` (Next.js App Router + React + TypeScript + Babylon.js), `apps/server` (Node.js + Colyseus), và `packages/shared`. Dùng PostgreSQL độc lập; không dùng Supabase làm yêu cầu bắt buộc. WebSocket phải thông qua Colyseus, không tạo transport song song. Giữ Babylon.js client-only trong Next.js. Không phát triển gameplay ở giai đoạn này. Không reset database, không làm lộ secret, không ghi đè prototype hoặc config mà chưa kiểm tra. Nếu có file trong `prototype-inbox/`, chỉ audit và phân loại trước, chưa tích hợp cho đến khi có báo cáo. Thực hiện tất cả kiểm thử, tạo tài liệu inventory/architecture/prototype audit và báo cáo trung thực các kết quả. Tự xử lý các quyết định kỹ thuật nhỏ trong phạm vi đã chốt; nếu gặp thao tác phá hủy dữ liệu, yêu cầu quyền hệ thống hoặc thay đổi kiến trúc lớn, hãy dừng thao tác đó và báo cáo thay vì tự quyết.

---

## 16. Tài liệu kỹ thuật chính thức

Ưu tiên tài liệu chính thức và tài liệu đúng phiên bản đang cài:

- Next.js Installation: https://nextjs.org/docs/app/getting-started/installation
- Next.js Server and Client Components: https://nextjs.org/docs/app/getting-started/server-and-client-components
- Next.js `create-next-app` CLI: https://nextjs.org/docs/app/api-reference/cli/create-next-app
- pnpm Workspaces: https://pnpm.io/workspaces
- pnpm Installation: https://pnpm.io/installation
- Node.js Release Schedule: https://nodejs.org/en/about/previous-releases
- Colyseus Getting Started: https://docs.colyseus.io/getting-started
- Colyseus Create Server: https://docs.colyseus.io/getting-started/server
- Colyseus AI Coding Agent Skill: https://docs.colyseus.io/getting-started
- Babylon.js Documentation: https://doc.babylonjs.com/
- PostgreSQL Documentation: https://www.postgresql.org/docs/

**Quy tắc cuối:** Luôn xác minh API theo phiên bản thực tế đã cài. Không dựa vào trí nhớ của AI hoặc snippet từ phiên bản thư viện cũ.
