# Đánh giá Công nghệ 3D: Chuyển sang Three.js hay Tối ưu Babylon.js?

Tài liệu này phân tích khách quan câu hỏi: *"Có nên đưa Three.js vào để code tối ưu hơn và dễ thích nghi với mô tả thẩm mỹ của chủ dự án hay không?"*

---

## Phần 1: Đính chính kỹ thuật quan trọng

**Babylon.js 9 KHÔNG thiếu năng lực làm đồ họa 3D dễ thương đẹp.** Engine hiện tại hoàn toàn hỗ trợ PBRMaterial, IBL/HDRI, Cascaded Shadow Maps (CSM), SSAO2, Node Material (shader trực quan), `DefaultRenderingPipeline` và cả WebGPU.

Lý do bản demo hiện tại trông "còn giả" là do cách dựng scene, thiếu IBL, thiếu shadow caster cho môi trường, dùng `StandardMaterial` + texture Canvas 2D diffuse-only và hoạt ảnh node cứng — những điểm đã chỉ rõ ở [01-visual-audit-and-art-pillars.md](./01-visual-audit-and-art-pillars.md).

---

## Phần 2: Vì sao vẫn rất đáng cân nhắc Three.js (+ React Three Fiber / Drei)?

Dù Babylon.js đủ mạnh, **Three.js vẫn mang lại lợi thế thực tế rõ rệt** đối với đúng nhu cầu của bạn:

1. **Hệ sinh thái phong cách Cute / Cozy / Ghibli phong phú nhất trên web:**
   - Rất nhiều thư viện và shader nguồn mở dựng sẵn cho Three.js: `@react-three/drei` (`ContactShadows`, `SoftShadows`, `Environment`, `Sky`, `Clouds`, `Outlines`, `Sparkles`, `MeshReflectorMaterial`), `postprocessing` (`Bloom`, `N8AO`, `ToneMapping`), `three-liltoon`, `@pixiv/three-vrm`, và hàng loạt repo cỏ/cây Ghibli.
2. **Độ thành thạo của AI coding agent & hệ skill vượt trội:**
   - Số lượng tài liệu, ví dụ chuẩn và **Agent Skills** (`CloudAI-X/threejs-skills`, `nicksonthc/ghibli-threejs`) cho Three.js/R3F lớn hơn nhiều so với Babylon.js. Điều này trực tiếp giải quyết mong muốn *"dễ thích nghi với những mô tả của tôi"* khi làm việc cùng AI agent.
3. **Khớp hệ tọa độ với Blender glTF một cách tự nhiên:**
   - Blender xuất `.glb` theo chuẩn `Y-up, Right-Handed` — trùng khớp trực tiếp với Three.js.
   - Ở Babylon.js (`Y-up, Left-Handed`), hiện dự án phải lật trục `-X` thủ công trong code (`getRoofUndersideY` trong `createArenaScene.ts` và quy ước chuyển đổi trong docstring của `assets-src/blender/build_arena_assets.py`), dễ gây nhầm hướng khi thêm prop/cầu thang/tương tác mới.

### Lưu ý khi chọn Vanilla Three.js hay React Three Fiber (R3F) cho game 100 người chơi

- **R3F + Drei** rất gọn và trực quan để quản lý bố cục ánh sáng, hậu kỳ, HUD, modal tùy biến nhân vật trong dự án Next.js + React 19 hiện tại.
- **Quy tắc hiệu năng bắt buộc:** Toàn bộ vòng lặp di chuyển, camera, nội suy vị trí mạng Colyseus và animation của 100 người chơi **phải chạy trong `useFrame` (cập nhật trực tiếp ref / `InstancedMesh` / `AnimationMixer`)**, tuyệt đối không gọi React `setState` mỗi khung hình.

---

## Phần 3: Chi phí chuyển đổi & Tài sản tái sử dụng

### Phần TÁI SỬ DỤNG 100% (không phải làm lại)
- Toàn bộ backend `apps/server` (Colyseus 0.18 + PostgreSQL).
- Toàn bộ package hợp đồng dữ liệu `packages/shared`.
- Giao diện Next.js App Router, Tailwind CSS v4, cấu trúc HUD/modal chọn môn/tùy biến nhân vật.
- Toàn bộ **14 file `.glb`** trong `apps/web/public/assets/models/` và toàn bộ file nguồn `.blend` + script Blender trong `assets-src/blender/`.

### Phần CẦN VIẾT LẠI nếu chuyển sang Three.js
Khoảng ~2.500–3.000 dòng mã trong `apps/web/src/game/`:
- Trình dựng cảnh (`createArenaScene.ts`), bầu trời, ánh sáng, texture loader.
- Camera góc nhìn thứ ba (`createThirdPersonCamera.ts`) và bộ điều khiển di chuyển (`createPlayerController.ts`).
- **Xử lý va chạm & bước cầu thang:** Three.js không có sẵn `moveWithCollisions` như Babylon.js, nên cần thêm **`three-mesh-bvh`** (nhẹ, raycast/va chạm nhanh với mesh tĩnh) hoặc **`@dimforge/rapier3d-compat`** (nếu sau này cần vật lý bóng nảy thật cho Futsal/Bóng rổ/Bóng chuyền).
- Bộ tải & điều phối nhân vật (`createPackAvatar.ts`, `createCampusNpcs.ts`) và ghép ghế khán đài `InstancedMesh` (`loadArenaModels.ts`).

### Thời điểm vàng
Vì 6 phòng thể thao thi đấu riêng (`SportVenueRoom`) **chưa được lập trình**, nếu quyết định chuyển sang Three.js thì làm ở giai đoạn này sẽ tốn chi phí nhỏ hơn rất nhiều so với khi đã viết xong toàn bộ gameplay.

---

## Phần 4: So sánh 3 phương án quyết định

| Tiêu chí | Phương án A: Giữ Babylon.js 9 & Nâng cấp Visual | Phương án B: Chuyển sang Three.js (R3F + Drei) | Phương án C: Thử nghiệm song song `/preview-three` |
|---|---|---|---|
| **Chi phí chuyển đổi ngay** | Không (0 dòng phải viết lại) | 1 cột mốc chuyển đổi (~2.500–3.000 dòng `apps/web/src/game`) | Thấp (giữ nguyên `/play`, chỉ dựng 1 lát cắt nhỏ) |
| **Nguồn shader / mẫu game dễ thương** | Ít hơn, phải tự viết nhiều bằng Node Material | Rất phong phú (Ghibli, lilToon, Drei, postprocessing) | Kiểm chứng thực tế bằng mắt trước khi cam kết |
| **Hiệu quả làm việc với AI agent** | Khá (cần nạp thêm skill Babylon.js) | Rất tốt (skill & mẫu chuẩn mới nhất dồi dào) | Đánh giá trực tiếp tốc độ chỉnh sửa |
| **Khớp trục tọa độ Blender** | Lệch hệ trái/phải (`-X` mirroring) | Khớp gốc `Y-up Right-Handed` | Kiểm chứng trực tiếp ngay trên `.glb` hiện có |
| **Va chạm & vật lý** | Có sẵn `moveWithCollisions` (cơ bản) | Tích hợp `three-mesh-bvh` hoặc `Rapier` | Dùng thử `three-mesh-bvh` trên bậc thang & sân |
| **Rủi ro** | Vẫn tốn công chỉnh shader thủ công nếu muốn kiểu anime/cozy | Phải đầu tư 1 giai đoạn migrate trước Mốc 2 | Tốn 1 bước spike nhỏ trước khi chọn A hoặc B |

### Gợi ý thực dụng
Nếu bạn muốn **chắc chắn 100% trước khi bỏ code Babylon.js cũ**, **Phương án C (`/preview-three`)** là bước đi an toàn nhất: dựng 1 góc sân trước + mặt tiền nhà thi đấu + 1 nhân vật dễ thương + ánh sáng/cỏ/ContactShadows/bloom bằng Three.js + R3F để mở song song với `/play` và chấm điểm trực tiếp bằng mắt.

---

## Phần 5: Tuân thủ Đặc tả Thiết kế

Theo quy ước trong [USSH_Virtual_Sports_Arena_Design_Spec.md](../USSH_Virtual_Sports_Arena_Design_Spec.md), việc thay đổi 3D engine là một quyết định kiến trúc lớn. Do đó, **mã nguồn dự án sẽ giữ nguyên Babylon.js 9 cho đến khi chủ dự án chính thức chốt Phương án A, B hoặc C.**
