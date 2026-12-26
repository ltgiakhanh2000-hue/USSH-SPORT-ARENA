# Hướng dẫn Agent – USSH Virtual Sports Arena

## 1. Quy tắc Git bắt buộc

Chi tiết xem tại [.agents/rules/git-commit-policy.md](.agents/rules/git-commit-policy.md):

- **Chỉ chạy `git add`, `git commit`, `git push` hoặc `git tag` khi có lệnh hoặc xác nhận rõ ràng của người dùng trong lượt hiện tại.** Agent được phép hỏi người dùng có muốn commit/push hay không, nhưng tuyệt đối không tự ý thực hiện.
- **Cú pháp commit message:** tiếng Việt không dấu, VIẾT HOA TOÀN BỘ, dùng gạch dưới `_` để ngăn cách các ý (ví dụ: `KHOI_TAO_NEN_MONG_MONOREPO_WEB_SERVER_SHARED_DOCKER_POSTGRES_VA_AUDIT_PROTOTYPE`).
- Tuyệt đối không commit `.env`, `.env.local`, secret, mật khẩu, `node_modules/`, `.next/`, `build/`, `dist/`.

## 2. Art Bible & Quy trình thiết kế 3D thống nhất

Chi tiết bắt buộc (always-on) xem tại [.agents/rules/art-direction-and-workflow.md](.agents/rules/art-direction-and-workflow.md):

- **Nhân vật:** **Pixar *Luca* × *Nintendo Switch Sports*** — tỷ lệ `4.2–4.6` đầu, **Soft Stylized PBR**, 1 Armature xương chuẩn, 3 đồng phục VNU-HCM/USSH từ `HinhanhgameUSSH/dongphuc-*.jpg`.
- **Môi trường:** **Real-Photo USSH → Pixar/Nintendo Harmonization** — bám 21 ảnh `HinhanhgameUSSH/`, bevel mềm, bảng màu làm dịu, bóng đổ xanh tím `#7A8FB8`.
- **Workflow 3 skill dự án (luôn ưu tiên trước skill cộng đồng):**
  - `.agents/skills/ussh-pixar-nintendo-character/SKILL.md`
  - `.agents/skills/ussh-realphoto-stylized-environment/SKILL.md`
  - `.agents/skills/ussh-design-qa-workflow/SKILL.md`
- **Hợp đồng asset Blender ↔ Three.js:** `assets-src/blender/CONTRACT.md`
- **Engine web:** Đang chuyển sang **Three.js + R3F v9 + Drei v10 + Postprocessing + three-mesh-bvh** (đã cài gói trong `@ussh/web`; route `/play` còn chạy Babylon.js 9 cho tới khi migrate Giai đoạn 1).

## 3. Tài liệu tham chiếu

- Đặc tả thiết kế (nguồn duy nhất): `docs/USSH_Virtual_Sports_Arena_Design_Spec.md`
- Bản thiết kế chuyển đổi Three.js & Skills: `docs/visual-direction/04-threejs-migration-and-skills-blueprint.md`
- Tổng quan kiến trúc: `docs/architecture/framework-overview.md`
- Kiểm kê môi trường: `docs/setup/environment-inventory.md`
- Audit prototype cũ: `docs/prototype-audit.md`
