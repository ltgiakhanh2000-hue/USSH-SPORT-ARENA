---
trigger: always_on
description: Quy tac bat buoc khong tu y git add/commit/push/tag va cu phap commit message cho USSH Virtual Sports Arena.
---

# Quy tắc Git Commit & Push

1. **Chỉ thực hiện khi có lệnh rõ ràng của người dùng:**
   - **Tuyệt đối không tự ý chạy `git add`, `git commit`, `git push` hoặc `git tag`** khi chưa có **lệnh hoặc sự xác nhận rõ ràng của người dùng trong lượt hiện tại**.
   - Agent **được phép hỏi** người dùng có muốn commit/push sau khi hoàn thành công việc hay không, nhưng phải dừng lại chờ người dùng ra lệnh/đồng ý rồi mới thực hiện.
   - Sự đồng ý ở lượt trước **không** tự động cấp quyền cho các lượt sau.
2. **Quyền thực hiện sau khi được duyệt:** Sau khi người dùng ra lệnh hoặc xác nhận rõ ràng trong lượt hiện tại, agent được phép stage, tạo commit và push lên GitHub remote.
3. **Cú pháp commit message bắt buộc:**
   - Viết bằng **tiếng Việt không dấu**, **VIẾT HOA TOÀN BỘ**, dùng dấu gạch dưới **`_`** để ngăn cách các từ/ý để dễ theo dõi trên GitHub.
   - Ví dụ:
     - `KHOI_TAO_NEN_MONG_MONOREPO_WEB_SERVER_SHARED_DOCKER_POSTGRES_VA_AUDIT_PROTOTYPE`
     - `CAP_NHAT_GIAO_DIEN_SANH_CHUNG_VA_CAMERA_GOC_NHIN_THU_BA`
     - `SUA_LOI_KET_NOI_COLYSEUS_SMOKE_ROOM`
4. **An toàn trước khi commit:**
   - Luôn kiểm tra danh sách file staged (`git diff --cached --name-only`).
   - Tuyệt đối không commit `.env`, `.env.local`, mật khẩu, token, API key, `node_modules/`, `.next/`, `build/`, `dist/`.
