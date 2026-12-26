# Phân tích Hiện trạng Thị giác & 3 Trụ cột Phát triển (Môi trường – Kiến trúc – Nhân vật)

Tài liệu này chẩn đoán chính xác nguyên nhân khiến giao diện 3D hiện tại của **USSH Virtual Sports Arena** còn cảm giác "giả / nhựa", dựa trực tiếp trên mã nguồn hiện có, sau đó đề xuất định hướng nâng cấp rõ ràng theo 3 trụ cột.

---

## Phần 1: Chẩn đoán nguyên nhân gốc từ mã nguồn (Root-Cause Audit)

### 1.1. Ánh sáng, bóng đổ & hậu kỳ (Lighting, Shadows & Post-processing)

- **Thiếu IBL / HDRI (`environmentTexture`):** Qua rà soát toàn bộ `apps/web/src/game/**/*.ts`, dự án hiện **không thiết lập `scene.environmentTexture`**. Trong khi đó, các mô hình Blender GLB (`character_pack.glb`, `arena_roof_and_trusses.glb`, ...) sử dụng `PBRMaterial`, còn hình khối thế giới trong `apps/web/src/game/scenes/createArenaScene.ts` lại dùng `StandardMaterial` (mô hình Blinn-Phong cũ). Thiếu ánh sáng môi trường IBL khiến bề mặt PBR (kim loại, kính, da) phẳng hoặc xỉn, còn `StandardMaterial` trông giống nhựa.
- **Gần như không có bóng đổ kiến trúc & cây cối:** `ShadowGenerator(2048, sun)` được khởi tạo trong `createArenaScene.ts`, nhưng lệnh `addShadowCaster(...)` hiện **chỉ được gọi bên trong `apps/web/src/game/characters/createPackAvatar.ts`** (cho `playerAvatar`, không truyền `shadowGen` cho `npcGroup` và cũng không đăng ký `campusTree`, `curvedStair`, `playerBench`, tường, cột, mái nhà). Hệ quả là vật thể và nhân vật trông như bị "dán nổi" lên mặt sàn.
- **Thiếu Ambient Occlusion (SSAO / Contact Shadows):** Không có bóng tiếp xúc ở chân tường, chân ghế, gốc cây, kẽ bậc thang. Đây là yếu tố quyết định độ "bám mặt đất" của game stylized.
- **Thiếu hậu kỳ (Post-processing):** Chưa có `DefaultRenderingPipeline` (ACES/AgX tone mapping đầy đủ, bloom nhẹ cho ánh nắng & cửa lấy sáng skylight, khử răng cưa mượt MSAA/FXAA, color grading ấm áp). Ngoài ra, mây trời trong `addStaticSkyClouds` là các khối cầu phẳng tắt ánh sáng (`disableLighting = true`), không có chuyển sắc hay trôi nhẹ.

### 1.2. Texture chỉ có kênh màu (Diffuse-only)

- Các hàm tạo texture thủ công trong `apps/web/src/game/scenes/createCourtTextures.ts` (đá granite, gạch lát, cỏ, vạch sân trong nhà/ngoài trời) chỉ xuất ra texture màu **Diffuse Canvas 2D**, không đi kèm **Normal map**, **Roughness map** hay **AO map**. Vì vậy mặt gạch, bê tông và mặt sân bóng thiếu độ nhám vi mô và không bắt sáng tự nhiên khi xoay camera.

### 1.3. Hình học sắc cạnh & thế giới cụt chân trời

- Tường bao, bó vỉa, lan can, bồn hoa và chữ 3D (`buildUssh3DSign`) chủ yếu dựng bằng `MeshBuilder.CreateBox` cạnh vuông 90° sắc lẹm — trong đời thực và game stylized đẹp, các cạnh phải có **bevel/bo nhẹ** để bắt vệt sáng mềm (rim highlight).
- Bên ngoài tấm nền cỏ phẳng `126×126m` (`campusLawn`), cảnh quan kết thúc đột ngột vào sương mù/bầu trời, thiếu lớp đường chân trời (hàng cây xa, khối nhà đại học cách điệu thấp tầng, gò đất mềm).

### 1.4. Nhân vật & Hoạt ảnh còn cứng

- `apps/web/src/game/characters/createPackAvatar.ts` tải `character_pack.glb` (~3.67 MB / 3,846,868 bytes) và tạo chuyển động bằng cách xoay các node `TransformNode` rời rạc (`leftArm`, `rightArm`, `leftLegPivot`, `rightLegPivot`).
- Thiếu hệ xương chuẩn (Armature skeletal animation) với animation clip mượt + crossfade blending + squash-and-stretch + chớp mắt/đổi biểu cảm khuôn mặt + chuyển động phụ (tóc/ba lô rung nhẹ).

---

## Phần 2: Trụ cột 1 – Phát triển Môi trường (Environment & Atmosphere)

Mục tiêu: cảm giác **khuôn viên đại học Việt Nam buổi sáng/chiều nắng ấm, tươi sáng, thân thiện và có sức sống**.

1. **Ánh sáng theo tâm trạng (Daylight Campus Cozy Mood):**
   - Ánh sáng chính (Key Sun) màu nắng ấm nhẹ + ánh sáng bầu trời (Sky Fill) mát lạnh.
   - Gắn bản đồ môi trường IBL/HDRI bầu trời pastel để kính, mái xanh, sàn thể thao và kim loại có độ phản xạ tự nhiên.
   - **Bí quyết của game dễ thương:** Dùng **bóng đổ nhuộm xanh tím nhạt (cool-tinted shadows)** thay vì bóng đen/xám đục, giúp cảnh vừa sạch vừa có chiều sâu điện ảnh.
2. **Bố cục chiều sâu 3 lớp (Foreground – Midground – Background):**
   - *Tiền cảnh:* Bó vỉa bo góc, bồn hoa nhiều tầng lá, cụm cỏ mọc quanh mép gạch, ghế đá, cột đèn, sỏi/vệt mòn nhẹ trên lối đi.
   - *Trung cảnh:* Khối nhà thi đấu USSH, 2 sân cầu lông ngoài trời, cầu thang cong, khu dụng cụ tập.
   - *Hậu cảnh:* Vòng cây xanh cách điệu bao quanh, bóng dáng mờ của các tòa nhà khuôn viên/hàng rào xa, sương mù chiều sâu (`height fog` nhẹ) hòa vào bầu trời.
3. **Thảm thực vật & sức sống vi mô (Foliage & Micro-life):**
   - Tán cây stylized tròn đầy dùng **spherical / transferred vertex normals** (phong cách *Ghibli / Animal Crossing*) để ánh nắng đổ mảng mượt trên từng chùm lá thay vì lộ mặt tam giác sắc.
   - Cỏ lùn & hoa dại instanced đung đưa theo gió quanh mép sân cỏ.
   - Mây stylized có shading mềm (mặt dưới ám xanh trời, đỉnh đón nắng kem ấm) và trôi rất chậm.
   - Tia sáng nhẹ (god rays/sunbeams giả lập giá rẻ) xuyên qua vách kính/skylight bên trong nhà thi đấu, kèm vài hạt bụi nắng li ti.
4. **Bóng tiếp xúc & AO (Grounding):**
   - Đảm bảo 100% cây, ghế, khung thành, cột đèn, bồn hoa và nhân vật có Contact Shadow mềm hoặc SSAO/baked AO ở điểm chạm đất.

---

## Phần 3: Trụ cột 2 – Phát triển Kiến trúc (Architecture & Prop Craft)

1. **Quy tắc Bevel & Silhouette:**
   - Hạn chế tối đa hộp 90° trần trụi ở các chi tiết người chơi nhìn gần. Thêm vát cạnh (bevel), gờ chỉ, phào mái, khung cửa nhiều lớp và chữ `USSH` 3D bo khối trong Blender để bắt sáng mềm.
   - Tham khảo độ sạch gọn của *Nintendo Switch Sports* và độ mềm mại thân thiện của *Animal Crossing*.
2. **Tách rõ không khí Ngoại thất vs Nội thất:**
   - *Ngoài trời:* Nắng vàng tươi, cỏ xanh ấm, gạch nung dịu mắt, tương phản rõ với bầu trời xanh ngọc.
   - *Trong nhà thi đấu:* Thoáng sáng kiểu ban ngày dịu mát, nổi bật ánh sáng hắt từ skylight trên mái cong đôi, đèn trần thể thao phát sáng nhẹ (bloom tinh tế), mặt sân xanh dương – xanh lá có phản xạ mềm (roughness map biến thiên thay vì bóng nhựa đều).
   - **Điều tiết bảng màu (Color Harmony):** Giữ bản sắc xanh dương USSH (`#1E6BC2`), xanh ngọc, kem bê tông và điểm nhấn đỏ đô khán đài, nhưng hạ bớt độ gắt neon ở các mảng lớn để mắt không mỏi khi chơi lâu.
3. **Quy trình Blender Modular & Texture Atlas dùng chung:**
   - Đưa thêm các khối kiến trúc anh hùng (cổng vào có chiều sâu, cửa vòm/khung kính bo, bảng điểm điện tử, bảng chỉ dẫn, chữ `USSH` bevel) và props đời sống (máy bán nước, bình nước uống, giá để bóng/vợt, thùng rác phân loại, ghế băng, cờ phướn thể thao) vào Blender.
   - Dùng **gradient color palette atlas** hoặc **trim sheet + baked AO** (giống cách KayKit/Kenney làm) để giảm tối đa draw call khi sảnh chứa tới 100 người chơi.
4. **Kể chuyện bằng chi tiết tầm mắt (Human-scale storytelling):**
   - Bố trí cụm props tự nhiên ở sảnh, khu khởi động, khán đài và sân ngoài trời để không gian giống một trung tâm thể thao đại học đang hoạt động thật, không bị trống trải như mô hình kiến trúc mẫu.

---

## Phần 4: Trụ cột 3 – Phát triển Nhân vật (Character Design – Cute Stylized 3D)

1. **Tỷ lệ hình thể dễ thương (Semi-Chibi / Stylized Proportions):**
   - Mục tiêu đề xuất: tỷ lệ đầu/thân khoảng **1:3.8 đến 1:4.5**, tay chân bo tròn gọn gàng, mắt to sáng có đốm phản quang (eye catchlight), má hồng nhẹ.
   - Thiết kế đồng phục VNU-HCM/USSH thành mảng khối lớn, rõ nét (cổ áo, sọc chéo, giày thể thao) để vẫn nhận diện tốt từ góc nhìn thứ ba cách 4–8m.
2. **Shader nhân vật (Stylized PBR hoặc Soft Toon):**
   - Dùng shader toon/ramp mềm hoặc PBR độ nhám cao cho vải/da (bỏ vệt bóng nhựa specular cứng).
   - Bổ sung **viền sáng ấm (warm rim light)** để tách nhân vật rõ khỏi mặt sân xanh và đám đông khán đài phía sau.
3. **Rigging & Animation có hồn:**
   - Chuyển sang mô hình có **Armature xương chuẩn** (dựng trong Blender, retarget Mixamo hoặc tương thích bộ KayKit) và các clip animation xuất thẳng trong `.glb`.
   - Bổ sung crossfade blending mượt giữa các trạng thái (`idle` thở nhẹ, `walk`/`run` hơi nghiêng người + nhún nhịp, `jump` có squash-and-stretch, `sit`, `wave`, `cheer`, `clap`, `dance`, vung vợt/đá bóng).
   - Thêm chi tiết nhỏ tạo thiện cảm: **chớp mắt tự động**, đổi biểu cảm mặt khi biểu cảm/ăn mừng, rung nhẹ phụ kiện (tóc đuôi gà, ba lô).
4. **Tối ưu hiệu năng cho 100 người chơi trong sảnh:**
   - Dùng chung bộ xương (skeleton) và texture atlas cho toàn bộ avatar.
   - Giảm tần suất cập nhật animation (LOD tick) hoặc đơn giản hóa phụ kiện với người chơi ở xa.
   - Đa dạng hóa bằng phụ kiện nhẹ: mũ lưỡi trai, băng đô thể thao, kính tròn, ba lô, vợt cầu lông, bóng rổ.

---

## Phần 5: Ma trận Ưu tiên Tác động Thị giác (Impact vs Effort)

| Mức độ | Hạng mục | Tác động thị giác | Công sức |
|---|---|---|---|
| **Làm ngay (Quick Wins)** | Gắn IBL/HDRI bầu trời + bật đổ bóng cho kiến trúc/cây/NPC + bóng nhuộm xanh nhẹ | Rất cao | Thấp |
| **Làm ngay (Quick Wins)** | Bật hậu kỳ (ACES/AgX tone mapping, bloom nhẹ, FXAA/MSAA) + mây có shading trôi chậm | Cao | Thấp |
| **Làm ngay (Quick Wins)** | Vòng cây & silhouette tòa nhà ở đường chân trời để xóa cảm giác "bãi đất cụt" | Cao | Thấp–Trung bình |
| **Trung hạn** | Tán cây stylized spherical-normal + thảm cỏ/hoa đung đưa instanced | Rất cao | Trung bình |
| **Trung hạn** | Bevel chi tiết kiến trúc chính + props đời sống thể thao + Roughness/Normal/AO map (hoặc baked AO atlas) | Cao | Trung bình |
| **Dài hạn** | Nâng cấp nhân vật có Armature/rig chuẩn + Soft Toon/Rim shader + squash-and-stretch + chớp mắt | Rất cao | Cao |
