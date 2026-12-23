# Hướng dẫn Agent – USSH Virtual Sports Arena

## Quy tắc Git bắt buộc

Chi tiết xem tại [.agents/rules/git-commit-policy.md](.agents/rules/git-commit-policy.md):

- **Luôn hỏi người dùng xác nhận trước khi chạy `git commit` hoặc `git push`.**
- Sau khi được duyệt, agent được phép commit và push lên GitHub remote.
- **Cú pháp commit message:** tiếng Việt không dấu, VIẾT HOA TOÀN BỘ, dùng gạch dưới `_` để ngăn cách các ý (ví dụ: `KHOI_TAO_NEN_MONG_MONOREPO_WEB_SERVER_SHARED_DOCKER_POSTGRES_VA_AUDIT_PROTOTYPE`).
- Tuyệt đối không commit `.env`, `.env.local`, secret, mật khẩu, `node_modules/`, `.next/`, `build/`, `dist/`.

## Tài liệu tham chiếu

- Đặc tả thiết kế: `docs/USSH_Virtual_Sports_Arena_Design_Spec.md`
- Tổng quan kiến trúc: `docs/architecture/framework-overview.md`
- Kiểm kê môi trường: `docs/setup/environment-inventory.md`
- Audit prototype cũ: `docs/prototype-audit.md`
