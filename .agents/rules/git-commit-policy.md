---
trigger: always_on
description: Quy tac hoi xac nhan va cu phap commit/push Git cho du an USSH Virtual Sports Arena.
---

# Quy tắc Git Commit & Push

1. **Luôn hỏi trước khi commit hoặc push:** Không tự ý chạy `git commit` hoặc `git push` khi chưa có sự xác nhận rõ ràng của người dùng trong lượt hiện tại.
2. **Quyền thực hiện sau khi được duyệt:** Sau khi người dùng đồng ý, agent được phép tạo commit và push lên GitHub remote.
3. **Cú pháp commit message bắt buộc:**
   - Viết bằng **tiếng Việt không dấu**, **VIẾT HOA TOÀN BỘ**, dùng dấu gạch dưới **`_`** để ngăn cách các từ/ý để dễ theo dõi trên GitHub.
   - Ví dụ:
     - `KHOI_TAO_NEN_MONG_MONOREPO_WEB_SERVER_SHARED_DOCKER_POSTGRES_VA_AUDIT_PROTOTYPE`
     - `CAP_NHAT_GIAO_DIEN_SANH_CHUNG_VA_CAMERA_GOC_NHIN_THU_BA`
     - `SUA_LOI_KET_NOI_COLYSEUS_SMOKE_ROOM`
4. **An toàn trước khi commit:**
   - Luôn kiểm tra danh sách file staged (`git diff --cached --name-only`).
   - Tuyệt đối không commit `.env`, `.env.local`, mật khẩu, token, API key, `node_modules/`, `.next/`, `build/`, `dist/`.
