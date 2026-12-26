# USSH Virtual Sports Arena – Tài liệu mô tả thiết kế

**Phiên bản:** 0.5 – Đồng bộ Art Bible v2.0 (Stylized Vietnamese Youth PBR `5.5–6.2` đầu, hệ tóc modular `hair_socket`), Hybrid Blender Workflow & Three.js  
**Ngày:** 27/12/2026  
**Trạng thái:** Đặc tả chuẩn duy nhất (Single Source of Truth); đã cài gói Three.js/R3F, tinh gọn 21 skill sạch xung đột, hoàn thiện 2 nhân vật `_hairless` + 9 kiểu tóc đen modular (`05fe0b5`); `/play` đang chuyển tiếp từ prototype Babylon.js 9  
**Nền tảng mục tiêu:** Game 3D chạy trực tiếp trên trình duyệt máy tính  
**Phong cách:** Third-person, **Stylized Vietnamese Youth PBR (nhân vật `5.5–6.2` đầu)** + **Real-Photo USSH Clean Daylight Stylized PBR (môi trường)**, Social Multiplayer Sports

---

## 0. Mục đích tài liệu và cách sử dụng

Tài liệu này mô tả sản phẩm, trải nghiệm người chơi, cấu trúc không gian, mô hình multiplayer, luật chơi rút gọn, NPC, xử lý mất kết nối, công nghệ và quy trình thử nghiệm tạo tài sản 3D.

Tài liệu được dùng làm nguồn yêu cầu đầu vào cho Google AI Studio Build mode và làm cơ sở để tiếp tục phát triển, kiểm tra, chỉnh sửa bằng VS Code.

**Nguyên tắc làm việc với AI coding agent:**

- Đọc toàn bộ tài liệu trước khi tạo hoặc sửa dự án.
- Không tự ý thay đổi các quyết định đã được đánh dấu là đã thống nhất.
- Nếu một yêu cầu mâu thuẫn với giới hạn kỹ thuật, phải báo cáo phương án và hệ quả trước khi thay đổi kiến trúc.
- Không xây dựng tất cả tính năng cùng lúc. Thực hiện theo các mốc nghiệm thu trong tài liệu.
- Không tự ý xóa database, reset dữ liệu, thay thế package manager hoặc cài lại phần mềm đang hoạt động.
- Không coi ảnh AI tạo ra là mô hình 3D có thể sử dụng trực tiếp trong game. Phải kiểm tra định dạng, mesh, collision, texture và hiệu năng của tài sản.

### Quy ước trạng thái yêu cầu

- **Đã thống nhất:** Yêu cầu người sở hữu dự án đã chốt.
- **Đề xuất mặc định:** Phương án hợp lý để dùng cho prototype, có thể điều chỉnh sau khi kiểm thử.
- **Cần xác nhận trước Production:** Vấn đề chưa cần giải quyết ở demo nhưng phải chốt trước khi phát hành rộng rãi.

---

# 1. Tổng quan sản phẩm

## 1.1. Ý tưởng cốt lõi

USSH Virtual Sports Arena là một trung tâm thể thao ảo trên trình duyệt. Người chơi điều khiển avatar góc nhìn thứ ba, tự do khám phá khu vực bên ngoài nhà thi đấu, đi vào sảnh, gặp gỡ người khác, tham gia hoạt động thể thao hoặc trở thành khán giả.

Game kết hợp ba nhóm trải nghiệm:

1. **Social World:** Khám phá không gian, di chuyển, trò chuyện, tương tác với người chơi và NPC.
2. **Multiplayer Sports:** Đăng ký các môn thể thao, được ghép vào sân con, thi đấu trong những trận ngắn.
3. **Spectator Experience:** Người xem đi lại trên khán đài, quan sát toàn bộ các sân của môn đang xem, cổ vũ và tham gia hoạt động giải trí.

Người chơi không bắt buộc phải thi đấu. Việc vào game chỉ để gặp bạn bè, xem trận đấu, ngồi nghỉ, uống nước hoặc nhảy cùng mọi người cũng là trải nghiệm hợp lệ.

## 1.2. Mục tiêu của bản demo

Bản demo cần chứng minh được các yếu tố sau:

- Game chạy trong trình duyệt, không yêu cầu cài game riêng.
- Người chơi điều khiển nhân vật bằng WASD và chuột ở góc nhìn thứ ba.
- Một sảnh chung có thể tiếp nhận mục tiêu tối đa 100 người chơi.
- Người chơi ở sảnh chung không nhìn thấy avatar của người đang ở khu vực thể thao riêng.
- Mỗi môn thể thao là một khu vực lớn, có nhiều sân con ở bên trong.
- Khán giả vào khu vực của môn thể thao và nhìn được toàn bộ sân con của môn đó.
- Người tham gia chọn một sân con cụ thể; chỉ nhìn thấy người thi đấu ở sân mình, cùng khán đài và khán giả.
- Có NPC trang trí, NPC tương tác và NPC trọng tài.
- Có hệ thống chờ, ghép trận, thi đấu, kết quả và giải phóng sân.
- Mất kết nối của một người không tự động kết thúc trận đấu của cả đội; NPC có thể thay thế sau thời gian chờ kết nối lại.

## 1.3. Ngoài phạm vi của bản demo đầu tiên

Chưa cần triển khai ngay:

- Đăng nhập bằng nhiều nhà cung cấp hoặc hệ thống tài khoản phức tạp.
- Kinh tế trong game, tiền tệ, cửa hàng vật phẩm và giao dịch.
- Hệ thống xếp hạng cạnh tranh chuyên sâu.
- Mô phỏng đầy đủ mọi điều khoản luật thi đấu chuyên nghiệp.
- NPC có AI hội thoại liên tục hoặc tự điều khiển toàn bộ trận đấu.
- Tái tạo chính xác tuyệt đối tòa nhà USSH.
- Hỗ trợ tối ưu đồng thời mọi loại điện thoại và máy tính cấu hình thấp.

---

# 2. Trải nghiệm người chơi và vai trò

## 2.1. Góc nhìn và điều khiển

**Góc nhìn:** Third-person, camera ở phía sau nhân vật và có thể xoay bằng chuột.

**Điều khiển mặc định:**

| Phím / thao tác | Chức năng |
|---|---|
| W | Di chuyển về phía trước theo hướng camera |
| A | Di chuyển sang trái |
| S | Di chuyển lùi |
| D | Di chuyển sang phải |
| Chuột | Xoay camera |
| Shift | Chạy nhanh |
| Space | Nhảy (chỉ khi khu vực cho phép) |
| E | Tương tác với vật thể/NPC |
| Q | Mở vòng tròn biểu cảm (Emote Wheel) |
| Esc | Mở menu hoặc giải phóng con trỏ chuột |

Pointer Lock chỉ được kích hoạt sau thao tác chủ động của người chơi trên khu vực game. Khi mở menu giao diện, người chơi có thể đưa chuột ra khỏi vùng điều khiển camera.

## 2.2. Vai trò trong khu vực thể thao

Cần phân biệt rõ ba vai trò:

| Vai trò | Quyền hạn |
|---|---|
| **Participant – Người tham gia** | Đăng ký một sân con cụ thể và thi đấu tại sân đó |
| **Spectator – Khán giả** | Vào khu vực môn thể thao, đi lại trên khán đài, quan sát tất cả sân con và cổ vũ |
| **Referee – Trọng tài** | NPC do hệ thống quản lý, theo dõi luật và điều phối trận đấu |

Người chơi thông thường chỉ cần chọn **Tham gia** hoặc **Xem và cổ vũ**. Trọng tài không phải lựa chọn mặc định cho người chơi trong bản demo; có thể bổ sung vai trò trọng tài do người chơi điều khiển ở phiên bản sau.

Khán giả không cần chọn sân con. Khi vào một môn, họ xem toàn bộ khu vực thi đấu của môn đó.

## 2.3. Vòng lặp trải nghiệm chính

1. Người chơi xuất hiện tại Outdoor Plaza – sân phía trước nhà thi đấu.
2. Tự do khám phá khu vực, gặp NPC hoặc người chơi khác đang ở sảnh chung.
3. Đi qua cổng chính để vào sảnh bên trong.
4. Tiếp cận khu vực quan sát hoặc bảng chọn môn thể thao.
5. Chọn một trong sáu môn: bóng đá trong nhà, bóng chuyền, cầu lông, bóng bàn, bóng rổ hoặc Aerobic.
6. Chọn **Tham gia** hoặc **Xem và cổ vũ**.
7. Nếu tham gia, chọn sân con còn chỗ và vào hàng chờ của sân đó.
8. Nếu xem, vào khán đài chung của môn thể thao và có thể nhìn toàn bộ các sân con.
9. Sau khi trận đấu/hoạt động kết thúc, người chơi có thể tiếp tục xem, chọn sân khác hoặc quay lại khu vực chung.

---

# 3. Thiết kế bản đồ và kiến trúc không gian

## 3.1. Cấu trúc tổng thể

Bản đồ lấy cảm hứng từ nhà thi đấu đa năng của trường đại học, không yêu cầu tái tạo chính xác từng kích thước hoặc chi tiết của USSH.

Không gian được chia thành ba lớp trải nghiệm chính:

1. **Outdoor Plaza:** Khu vực ngoài trời và sân trước tòa nhà.
2. **Entrance & Viewing Hall:** Cổng vào, sảnh và không gian quan sát các khu thể thao.
3. **Sport Venues:** Các khu vực lớn dành riêng cho từng môn thể thao, mỗi khu vực có các sân con hoặc khu hoạt động bên trong.

## 3.2. Outdoor Plaza – Sân trước nhà thi đấu

Thành phần kiến trúc:

- Khoảng sân trước nhà thi đấu.
- Bậc thang dẫn lên khu vực cửa ra vào.
- Vỉa hè và lối đi xung quanh.
- Hàng cây dọc khu vực vỉa hè.
- Dụng cụ tập thể dục ngoài trời, ví dụ xà đơn và xe đạp tập.
- Mặt tiền tòa nhà và biển hiệu.

Tương tác:

- Đi bộ, chạy, nhảy.
- Sử dụng một số dụng cụ tập thể dục bằng animation đơn giản.
- Trò chuyện với người chơi/NPC đang ở cùng khu vực.
- Đi vào nhà thi đấu qua cổng chính.

## 3.3. Entrance & Viewing Hall – Sảnh nhà thi đấu (Cập nhật: Lối vào mở hoàn toàn)

> **Cập nhật đã thống nhất (23/12/2026):** Đã **bỏ hoàn toàn "màn chắn" (tường/vách kính/rào ngăn)** tại lối vào sân thi đấu trung tâm để sảnh chờ trở thành không gian mở, cho phép người chơi tự do đi bộ tham quan cả khuôn viên bên ngoài lẫn bên trong nhà thi đấu.

Thành phần:

- Cổng chính và hành lang trung tâm **mở hoàn toàn** đi thẳng từ sân trước vào mặt sân đa năng (không có rào chắn vật lý).
- Hai cửa dẫn đến khu vực WC bố trí gọn ở hai bên vách hầm lối vào (`WC Nam` / `WC Nữ`).
- Bảng thông tin / kiosk chọn môn thể thao đặt sát vách phải hành lang (không cản lối đi giữa).
- Hai cầu thang trong nhà hai bên hầm lối vào dẫn trực tiếp lên khán đài ghế xanh – đỏ và hành lang tầng trên (có chữ `USSH` 3D).
- Mặt sân đa năng bên trong được tham quan tự do ở sảnh chờ chung; quy tắc tách biệt hiển thị (`StateView`) chỉ áp dụng khi người chơi đăng ký và chuyển vào các `SportVenueRoom` riêng của từng môn.

Khi đến kiosk hoặc mở phím tắt `[M]`, người chơi vẫn có thể mở nhanh menu chọn môn thể thao mà không bắt buộc đi xuyên hết mặt sân.

## 3.4. Sport Venue – Khu vực lớn theo từng môn

**Quy tắc kiến trúc quan trọng:** Một môn thể thao có một khu vực lớn chung, bên trong có nhiều sân con. Khán đài là không gian dùng chung của toàn bộ khu vực môn đó.

Khán giả vào khu vực môn thể thao một lần, không phải chọn một sân con để làm khán giả. Từ khán đài, khán giả có thể nhìn thấy tất cả sân con của môn đang xem.

Người đăng ký thi đấu phải chọn một sân con. Người chơi ở sân A chỉ nhìn thấy:

- Những người thi đấu ở sân A.
- Trọng tài NPC của sân A.
- Khán đài và các khán giả trong phạm vi nhìn phù hợp.
- Các vật thể/thiết bị chung mà sân A cần.

Người chơi ở sân A **không nhận trạng thái avatar thi đấu của sân B**, và ngược lại. Đây là quy tắc hiển thị và đồng bộ trạng thái theo vai trò, không nhất thiết phải là một bức tường vật lý giữa các sân.

Khán giả có thể nhìn tất cả sân con trong khu vực thể thao đó, kể cả khi họ không trực tiếp tham gia trận nào.

### 3.4.1. Phân bổ số sân

| Môn | Quy mô không gian | Số sân/khu hoạt động | Sức chứa người tham gia mặc định |
|---|---|---:|---:|
| Bóng đá trong nhà (Futsal/mini futsal) | Rộng | 2 sân | 10 người/sân, 5v5 |
| Bóng chuyền | Rộng | 2 sân | 10 người/sân, 5v5 tùy biến |
| Bóng rổ | Rộng | 2 sân | 10 người/sân, 5v5 |
| Cầu lông đơn | Vừa/nhỏ | 2 sân | 2 người/sân |
| Cầu lông đôi | Vừa/nhỏ | 2 sân | 4 người/sân |
| Bóng bàn | Nhỏ | 4 bàn/sân chơi | 2 người mặc định; có thể cấu hình 4 người cho đánh đôi |
| Aerobic | Studio nhóm | 1 studio, chia tối đa 4 vùng hoạt động/lớp | Đề xuất tối đa 10 người/vùng trong demo; cần kiểm thử lại |

**Lưu ý về Aerobic:** Aerobic là hoạt động nhảy theo nhóm, không phải môn đối kháng có các sân độc lập. Để giữ tinh thần “bốn khu hoạt động” của nhóm môn nhỏ, studio có thể chia thành bốn vùng tập/nhóm người. Các vùng này cùng sử dụng một bài nhạc và một phiên hướng dẫn, không vận hành như bốn trận đấu riêng.

### 3.4.2. Khán đài và hoạt động giải trí

Khán đài cần có:

- Hàng ghế ngồi và lối đi.
- Tầm nhìn hướng xuống tất cả sân con.
- Quầy nước.
- Quầy bắp rang hoặc quầy đồ ăn trang trí.
- Khu vực đứng cổ vũ.
- Bảng điểm lớn hiển thị kết quả các sân.
- Màn hình hoặc bảng chọn góc quan sát nếu cần.
- NPC khán giả và nhân viên.

Hoạt động của người chơi:

- Đi dọc khán đài.
- Ngồi ghế.
- Đứng quan sát.
- Uống nước/nhận đồ ăn theo animation.
- Cổ vũ, vỗ tay, vẫy tay, nhảy ăn mừng.
- Trò chuyện và sử dụng Emote Wheel.
- Theo dõi bảng tỷ số của từng sân.

## 3.5. Mẫu sân đa năng tái sử dụng

Các sân bóng đá, bóng chuyền và bóng rổ có thể dùng chung một bộ khung kiến trúc:

- Kích thước mặt sân theo cấu hình.
- Sàn thi đấu.
- Hệ thống đèn.
- Khán đài và lối đi.
- Vách/tường bao.
- Vị trí khởi động và vị trí trọng tài.

Các thành phần thay đổi theo môn:

| Môn | Tài sản/thiết bị riêng |
|---|---|
| Bóng đá | Khung thành, vạch sân, khu cầu môn |
| Bóng chuyền | Lưới, cột lưới, vạch sân |
| Bóng rổ | Trụ rổ, bảng rổ, vành rổ, vạch ném |

Dùng chung bộ asset không có nghĩa là nhiều môn có thể thi đấu đồng thời trên cùng một mặt sân vật lý. Mỗi sân con đang hoạt động chỉ có một cấu hình môn thể thao.

Các khu vực có kích thước nhỏ hơn như cầu lông và bóng bàn dùng mẫu tài sản/khung riêng, nhưng vẫn có thể tái sử dụng vật liệu, ánh sáng, khán đài và hệ thống bảng điểm.

---

# 4. Cấu trúc multiplayer và nguyên tắc hiển thị

## 4.1. Quy mô demo

| Loại khu vực | Mục tiêu sức chứa |
|---|---:|
| Venue chung: Outdoor Plaza + Entrance Hall | Tối đa 100 người chơi |
| Mỗi trận đấu | Tối đa 10 người tham gia đối với các môn sân rộng trong cấu hình demo |
| NPC trang trí | Khoảng 5 NPC cho mỗi khu vực lớn, không tính vào số người chơi |
| Trọng tài NPC | Một NPC cho mỗi sân đang thi đấu, không tính vào số người chơi |

Sức chứa tổng của một Sport Venue (bao gồm khán giả, người thi đấu và NPC) chưa cần chốt bằng một con số cố định trước khi kiểm thử. Cần tách giới hạn người tham gia thi đấu khỏi giới hạn tổng client kết nối vào khu vực.

## 4.2. Định nghĩa Room

Trong Colyseus, Room là một phiên chơi/phiên đồng bộ trạng thái trên server, không nhất thiết là một căn phòng kiến trúc trong bản đồ.

Mô hình đề xuất:

| Room logic | Vai trò | Nội dung |
|---|---|---|
| `VenueRoom` | Khu vực chung | Outdoor Plaza và Entrance Hall; tối đa 100 người |
| `FutsalVenueRoom` | Khu vực bóng đá | Khán đài chung, hai sân con, hai hàng chờ và trạng thái trận riêng |
| `VolleyballVenueRoom` | Khu vực bóng chuyền | Khán đài chung, hai sân con |
| `BasketballVenueRoom` | Khu vực bóng rổ | Khán đài chung, hai sân con |
| `BadmintonVenueRoom` | Khu vực cầu lông | Khán đài chung, hai sân đơn và hai sân đôi |
| `TableTennisVenueRoom` | Khu vực bóng bàn | Khán đài chung và bốn bàn chơi |
| `AerobicsVenueRoom` | Studio Aerobic | Sàn nhảy nhóm và tối đa bốn vùng tập |

Các sân con trong cùng một Sport Venue là các đối tượng/phiên trận riêng bên trong Room đó; không mặc định tạo thêm một khán đài và một Room khán giả cho từng sân.

**Lý do chọn mô hình này:** Nó phản ánh đúng yêu cầu rằng khán giả quan sát toàn bộ khu vực một môn, trong khi người thi đấu chỉ đồng bộ trạng thái thi đấu ở sân được gán.

Nếu sau này một Sport Venue có lượng người xem quá lớn hoặc lượng dữ liệu trạng thái quá nhiều, có thể tách tầng quản lý khán giả và Match Room thành các dịch vụ/room riêng. Đây là phương án mở rộng, không phải việc cần làm trong prototype ban đầu.

## 4.3. Quy tắc hiển thị theo vai trò

| Vị trí/role | Avatar người chơi nhìn thấy |
|---|---|
| Người ở VenueRoom | Người chơi khác cùng VenueRoom trong phạm vi nhìn; không thấy avatar trong Sport Venue |
| Khán giả trong Sport Venue | Khán giả cùng khu vực và người đang thi đấu ở tất cả sân con của môn đó |
| Người tham gia Court A | Người chơi ở Court A, trọng tài Court A và khán giả trên khán đài |
| Người tham gia Court B | Người chơi ở Court B, trọng tài Court B và khán giả trên khán đài |
| Người tham gia Aerobic | Người cùng vùng/phiên tập và khán giả trong studio |

Không truyền danh sách vị trí hoặc trạng thái thi đấu của người ở các môn khác về client của VenueRoom. Sảnh chung chỉ được phép hiển thị thông tin công khai như tên môn, trạng thái trống/đang hoạt động và số lượng ghế chờ nếu cần; không hiển thị avatar của người đang ở khu vực riêng.

## 4.4. Lọc trạng thái và tối ưu render

Cần phân biệt hai lớp:

1. **Network Interest Management:** Server quyết định dữ liệu nhân vật nào được gửi đến client.
2. **Render Culling/LOD:** Client quyết định đối tượng nào được vẽ chi tiết, đơn giản hóa hoặc ẩn đi.

Hai lớp này hỗ trợ nhau nhưng không thay thế nhau. Ẩn avatar ở client không đồng nghĩa đã giảm dữ liệu mạng nếu server vẫn gửi toàn bộ trạng thái.

### 4.4.1. Bán kính khởi điểm cho sảnh chung

Quy ước 1 đơn vị thế giới game xấp xỉ 1 mét. Các con số bên dưới chỉ là cấu hình thử nghiệm ban đầu, phải đo lại bằng profiling trên máy thật.

| Khoảng cách đến người chơi | Cách hiển thị đề xuất |
|---|---|
| 0–12 m | Hiển thị avatar đầy đủ, animation và tên trong điều kiện phù hợp |
| 12–25 m | Hiển thị avatar với LOD thấp hơn, giảm tần suất animation/chi tiết |
| Trên 25–30 m | Không cần nhận đầy đủ trạng thái di chuyển; có thể fade/hide avatar động |
| Kiến trúc tĩnh | Có thể hiển thị xa hơn, khoảng 60–80 m hoặc theo camera/frustum |

Nên có vùng đệm khoảng 3–5 m giữa ngưỡng bật/tắt để avatar không liên tục xuất hiện/biến mất khi người chơi đứng gần ranh giới.

### 4.4.2. Quy tắc riêng trong Sport Venue

- Khán giả được xem tất cả sân con; không áp một bán kính ngắn khiến một sân hoàn toàn biến mất khỏi tầm quan sát nếu nó nằm trong bố cục khán đài.
- Với khán giả, ưu tiên camera frustum, vật cản kiến trúc và LOD; các sân con vẫn có thể được nhìn thấy đồng thời.
- Người thi đấu chỉ nhận trạng thái nhân vật thuộc sân của mình và trạng thái khán giả cần thiết.
- Người ở sân A không nhận trạng thái avatar thi đấu ở sân B.
- Đồ vật tĩnh, vạch sân và thiết bị dùng chung có thể được render trên cùng scene, không cần đồng bộ qua mạng nếu chúng không thay đổi.

### 4.4.3. Colyseus StateView

Có thể xem xét `StateView` của Colyseus để lọc phần state được nhìn thấy theo từng client/role, ví dụ người ở Court A nhận state của Court A và khán đài, còn khán giả nhận state của tất cả sân.

Tuy nhiên, tài liệu Colyseus lưu ý StateView làm phát sinh bước encode riêng và không nên lạm dụng cho tập dữ liệu lớn. Cần nhóm các client có cùng góc nhìn để tái sử dụng view phù hợp, đo chi phí serialization và chỉ lọc những đối tượng thực sự cần thiết.

Tài liệu kỹ thuật: [Colyseus – State View](https://docs.colyseus.io/state/view) và [Colyseus – Optimizing State](https://docs.colyseus.io/state/optimization).

---

# 5. Quy trình tham gia, hàng chờ và vòng đời trận đấu

## 5.1. Quy trình tham gia

1. Người chơi chọn môn thể thao.
2. Chọn **Tham gia** hoặc **Xem và cổ vũ**.
3. Nếu chọn xem: vào Sport Venue và xuất hiện tại khu vực khán đài; không phải chọn Court A/B.
4. Nếu chọn tham gia: giao diện hiển thị danh sách sân con, sức chứa, số người đã đăng ký, thời gian chờ và trạng thái trận.
5. Người chơi chọn sân còn slot.
6. Server xác nhận slot và đưa người chơi vào hàng chờ.
7. Khi đủ số lượng tối thiểu hoặc hết thời gian chờ, server bắt đầu trận theo cấu hình môn.

## 5.2. Trạng thái dùng chung của từng sân con

| Trạng thái | Ý nghĩa |
|---|---|
| `AVAILABLE` | Sân trống, có thể đăng ký |
| `WAITING` | Đang nhận đăng ký, thời gian chờ tối đa 120 giây |
| `READY` | Chốt danh sách, chia đội/đặt vị trí, đếm ngược ngắn |
| `PLAYING` | Đang diễn ra trận/hoạt động, mặc định 180 giây |
| `RESULT` | Hiển thị kết quả và thống kê |
| `RESET` | Giải phóng sân, dọn trạng thái trận cũ |

Cơ chế chờ, quản lý slot, timer và lưu kết quả dùng chung cho mọi môn. Luật ghi điểm, lỗi, hành động và điều kiện thắng là module riêng theo từng môn.

## 5.3. Quy tắc hàng chờ

- Thời gian chờ tối đa mặc định: 120 giây.
- Đủ đội hình sớm: chuyển sang READY ngay.
- Hết thời gian nhưng thiếu người: áp dụng chính sách riêng theo môn; ưu tiên bổ sung NPC nếu chế độ cho phép hoặc hủy lượt nếu không thể tạo trận cân bằng.
- Một người không được chiếm nhiều slot cùng lúc.
- Khi người chơi chủ động rời hàng chờ, slot được giải phóng.
- Không cho người mới chiếm slot thi đấu trong khi trận đang diễn ra.
- Toàn bộ timer và quyết định bắt đầu/kết thúc trận do server kiểm soát, không dựa vào đồng hồ trình duyệt của người chơi.

## 5.4. Thời gian trận đấu

- Thời gian chờ: 120 giây.
- Thời gian chơi mặc định: 180 giây.
- READY countdown đề xuất: 5 giây.
- Kết quả hiển thị: 8–12 giây, sau đó reset sân.

180 giây là thời lượng arcade được thiết kế cho game, không phải thời lượng thi đấu chính thức của các môn thể thao.

## 5.5. Vai trò của NPC trong ghép trận

NPC có thể được dùng để:

- Thay thế người mất kết nối sau thời gian chờ reconnect.
- Bổ sung đội hình thiếu người khi chế độ của môn cho phép.
- Làm đối thủ trong chế độ luyện tập với NPC.

NPC thi đấu phải là thực thể do server quản lý, có hành vi và giới hạn rõ ràng. Không để client tự quyết định kết quả hành động của NPC.

---

# 6. Luật chơi và cấu hình riêng từng môn

## 6.1. Nguyên tắc chung

Các môn thể thao dùng chung hệ thống hàng chờ, chọn sân, timer và quản lý kết quả. Mỗi môn có bộ luật riêng.

Bản demo ưu tiên luật arcade dễ hiểu, trận ngắn và thao tác đơn giản. Những cấu hình khác với luật chính thức phải được ghi rõ là **luật rút gọn của game**, không quảng bá như một trận đấu chuẩn liên đoàn.

Mỗi sân đang thi đấu có một **NPC Referee** phụ trách thông báo bắt đầu/kết thúc, theo dõi lỗi cơ bản và phát tín hiệu. Trọng tài không cần dùng AI để tự suy luận mọi tình huống; các sự kiện luật nên được xác định bởi game server dựa trên trạng thái bóng, vị trí và hành động hợp lệ.

## 6.2. Bóng đá trong nhà (Futsal/mini futsal)

**Cấu hình khu vực:** 2 sân con trong cùng một khu thể thao, dùng chung khán đài.

**Sức chứa:** 10 người/sân, 5 người mỗi đội, gồm thủ môn.

**Luật tham chiếu:** Futsal chính thức có tối đa 5 cầu thủ mỗi đội trên sân, trong đó có thủ môn; trận không được bắt đầu nếu một đội có ít hơn 3 cầu thủ. Thời lượng tiêu chuẩn dài hơn nhiều so với trận arcade 3 phút. Nguồn tham khảo: [The FA – Futsal Law 3: Number of Players](https://www.thefa.com/football-rules-governance/lawsandrules/laws/futsal/law-3---the-number-of-players) và [The FA – Futsal Law 7: Duration of the Match](https://www.thefa.com/football-rules-governance/lawsandrules/laws/futsal/law-7---the-duration-of-the-match).

**Luật arcade đề xuất:**

- Trận kéo dài 3 phút.
- Đội ghi nhiều bàn thắng hơn khi hết giờ sẽ thắng.
- Bóng ra ngoài biên: dừng bóng và khởi động lại bằng kick-in đơn giản.
- Bóng vào cầu môn hợp lệ: cộng 1 điểm.
- Có thể triển khai thủ môn do người chơi đảm nhiệm; nếu thiếu người và chế độ cho phép, NPC có thể làm thủ môn/đá thay.
- Trọng tài NPC xử lý bàn thắng, bóng ngoài sân, lỗi va chạm cơ bản và phát tín hiệu bắt đầu/kết thúc.
- Chưa cần mô phỏng đầy đủ lỗi cộng dồn, thẻ phạt, thay người chuyên nghiệp hoặc mọi tình huống luật Futsal.

**Điều kiện tối thiểu:** Đề xuất cho phép bắt đầu với đội hình rút gọn từ 3 người mỗi đội trở lên; nếu không cân bằng, dùng NPC bổ sung hoặc hủy lượt.

## 6.3. Bóng chuyền

**Cấu hình khu vực:** 2 sân con trong một nhà thi đấu bóng chuyền lớn.

**Sức chứa demo:** 10 người/sân, 5v5.

**Lưu ý luật:** Bóng chuyền trong nhà tiêu chuẩn có 6 người mỗi đội trên sân. FIVB mô tả mỗi bên được chạm bóng tối đa ba lần trước khi đưa bóng qua lưới và set tiêu chuẩn thường kết thúc ở 25 điểm với cách biệt tối thiểu 2 điểm. Nguồn: [FIVB – Basic Rules](https://www.fivb.com/volleyball/the-game/basic-rules/) và [FIVB – Official Volleyball Rules 2025–2028](https://www.fivb.com/volleyball/the-game/official-volleyball-rules/).

**Luật arcade đề xuất:**

- Chế độ 5v5 là thể thức rút gọn để giữ giới hạn 10 người/sân.
- Mỗi pha bóng: giao bóng, đỡ/chuyền, tấn công và đưa bóng sang sân đối phương.
- Mỗi đội tối đa 3 lần chạm trước khi đưa bóng qua lưới.
- Không được giữ hoặc ném bóng như bóng đá/bóng rổ.
- Đội thắng pha bóng được cộng 1 điểm (rally point).
- Trận kéo dài 3 phút; đội có điểm cao hơn thắng.
- Nếu hòa khi hết giờ, áp dụng sudden-death: đội ghi điểm hợp lệ tiếp theo thắng.
- Có thể đơn giản hóa vị trí xoay vòng trong bản demo; nếu làm vậy phải ghi rõ đây là biến thể arcade.

Trọng tài NPC kiểm tra bóng chạm sàn, bóng ra ngoài, số lần chạm, chạm lưới cơ bản và phát tín hiệu giao bóng.

## 6.4. Bóng rổ

**Cấu hình khu vực:** 2 sân con trong một nhà thi đấu bóng rổ lớn.

**Sức chứa:** 10 người/sân, 5v5.

**Luật tham chiếu:** Bóng rổ tiêu chuẩn FIBA có 5 cầu thủ mỗi đội trên sân. Luật FIBA 2026 có hiệu lực từ ngày 01/10/2026. Nguồn: [FIBA – Basketball](https://about.fiba.basketball/en/our-sport/basketball) và [FIBA – Official Rules Downloads](https://about.fiba.basketball/en/services/resource-hub/downloads).

**Luật arcade đề xuất:**

- Trận kéo dài 3 phút.
- Ném trong vạch ba điểm: 2 điểm.
- Ném ngoài vạch ba điểm: 3 điểm.
- Ném phạt (nếu được triển khai): 1 điểm.
- Bóng ra ngoài biên: chuyển quyền kiểm soát cho đội còn lại.
- Xử lý các lỗi cơ bản như chạy bước (traveling), dẫn bóng hai lần (double dribble) và va chạm trái phép ở mức đơn giản.
- Đội có tổng điểm cao hơn khi hết giờ thắng.
- Nếu hòa, có một pha quyết định hoặc khoảng thời gian phụ ngắn.

Không cần triển khai toàn bộ hệ thống lỗi và tình huống trọng tài chuyên nghiệp trong phiên bản đầu.

## 6.5. Cầu lông

**Cấu hình khu vực:** 4 sân con trong một khu vực lớn và chung khán đài.

- Court 01: Đánh đơn, 2 người.
- Court 02: Đánh đơn, 2 người.
- Court 03: Đánh đôi, 4 người.
- Court 04: Đánh đôi, 4 người.

**Luật tham chiếu:** Hệ thống tính điểm BWF thông thường là best-of-three games; mỗi game đến 21 điểm, mỗi pha thắng được cộng điểm, phải hơn 2 điểm khi tỷ số 20 đều và điểm tối đa của game là 30. Nguồn: [BWF – Laws of Badminton](https://system.bwfbadminton.com/documents/folder_1_81/Statutes/CHAPTER-4---RULES-OF-THE-GAME/SECTION%204.1-%20Laws%20of%20Badminton.pdf).

**Luật arcade đề xuất:**

- Thời lượng mỗi lượt tối đa 3 phút.
- Có thể đặt mục tiêu 7 điểm để trận ngắn; nếu hết giờ, người dẫn điểm thắng.
- Nếu hòa khi hết giờ, chơi một điểm quyết định.
- Cầu phải qua lưới và rơi trong phạm vi sân hợp lệ.
- Cầu chạm đất ngoài sân, chạm lưới không hợp lệ hoặc lỗi giao cầu cơ bản sẽ mất điểm.
- Sân đơn và sân đôi dùng vạch biên khác nhau.
- Người chơi đôi được phân vị trí trái/phải; đồng đội không được cùng đánh một cú cầu.

Trọng tài NPC kiểm tra cầu trong/ngoài sân, giao cầu và điểm kết thúc pha bóng. Vật lý cầu cần được tối ưu theo hướng gameplay dễ điều khiển, không nhất thiết mô phỏng khí động học thực tế hoàn toàn.

## 6.6. Bóng bàn

**Cấu hình khu vực:** 4 bàn chơi trong một khu vực lớn và chung khán đài.

**Chế độ:**

- Đánh đơn: 2 người/bàn.
- Đánh đôi: 4 người/bàn; có thể bật sau khi chế độ đơn hoạt động ổn định.

**Luật tham chiếu:** Một game bóng bàn tiêu chuẩn được thắng bởi người/đôi đầu tiên đạt 11 điểm; khi 10–10, cần dẫn trước 2 điểm. Giao bóng đổi sau mỗi 2 điểm, và đổi sau mỗi điểm khi 10–10. Nguồn: [ITTF Statutes 2025 – Laws of Table Tennis](https://db.ittf.com/sites/default/files/public/2025-02/2025_ITTF_Statutes_clean_version.pdf) và [USA Table Tennis – Basic Rules](https://www.usatt.org/officials/basic-rules-of-table-tennis).

**Luật arcade đề xuất:**

- Trận tối đa 3 phút.
- Mục tiêu mặc định có thể là 7 điểm để phù hợp nhịp độ ngắn; hoặc 11 điểm khi người chơi muốn luật gần tiêu chuẩn hơn.
- Mỗi pha bóng hợp lệ được cộng điểm cho người thắng pha.
- Bóng phải nảy trên phần bàn đối phương sau khi qua lưới.
- Bóng ra ngoài, không qua lưới hoặc nảy sai phần bàn sẽ mất điểm.
- Giao bóng luân phiên theo chu kỳ đơn giản; ở chế độ rút gọn có thể ưu tiên dễ chơi hơn là mô phỏng toàn bộ kỹ thuật giao bóng chuyên nghiệp.
- Nếu hết giờ mà hòa, chơi điểm quyết định.

Trọng tài NPC theo dõi điểm, bóng chạm bàn/ra ngoài và lượt giao bóng.

## 6.7. Aerobic – Studio nhảy nhóm

Aerobic không phải trận đấu đối kháng. Đây là hoạt động cộng đồng trong một studio lớn, chia tối đa bốn vùng tập để nhóm người có thể đứng thành hàng hoặc cụm.

**Trải nghiệm:**

- Người chơi vào studio và chọn tham gia buổi nhảy.
- NPC hướng dẫn động tác hoặc hiển thị chuỗi động tác trên màn hình.
- Người chơi thực hiện động tác theo nhịp nhạc.
- Có thể hiển thị điểm đồng bộ/độ chính xác nhịp cho từng người hoặc nhóm.
- Khán giả có thể đứng ở khu quan sát và xem tất cả vùng tập.
- Không có thắng/thua đối kháng; mục tiêu là hoàn thành bài nhảy và vui chơi cùng nhau.

**Cơ chế gameplay:**

- Mỗi phiên nhảy mặc định dài 3 phút.
- Bài nhảy được chia thành các đoạn động tác ngắn.
- UI hiển thị gợi ý động tác hoặc phím cần nhấn theo nhịp.
- Điểm cá nhân dựa trên thời điểm thực hiện và mức độ hoàn thành, không dựa trên hình thể người chơi.
- Có thể có bảng xếp hạng vui theo độ đồng bộ nhưng không cần biến hoạt động thành cạnh tranh gay gắt.

**Âm nhạc K-pop/V-pop:**

- Prototype dùng nhạc tự sáng tác, nhạc được cấp phép hoặc nhạc royalty-free có giấy phép phù hợp.
- Không lấy file nhạc thương mại từ nguồn không được phép.
- Muốn phát hành bài K-pop/V-pop nổi tiếng trong game cần xin quyền sử dụng bản ghi âm và quyền liên quan đến tác phẩm/khai thác công khai theo phạm vi cần thiết.
- Có thể thử cơ chế nhảy trước bằng một bản nhạc placeholder có nhịp rõ ràng; sau đó mới thay bằng bài đã được cấp quyền.

---

# 7. NPC và tương tác xã hội

## 7.1. Nhóm NPC

| Nhóm | Vai trò | Cách vận hành |
|---|---|---|
| NPC trang trí | Tạo cảm giác nhà thi đấu có đời sống | State machine, waypoint, animation có sẵn |
| NPC giao tiếp | Chào hỏi, chỉ đường, nói về thể thao/sở thích | Bộ hội thoại viết sẵn; AI có thể bổ sung sau |
| NPC trọng tài | Điều hành luật cơ bản của từng sân | Logic server, sự kiện và animation |
| NPC thi đấu | Thay thế người chơi hoặc bổ sung đội hình | AI gameplay đơn giản do server kiểm soát |
| NPC hướng dẫn Aerobic | Dẫn động tác | Chuỗi animation/beat cues định trước |

## 7.2. Số lượng NPC

Mục tiêu khoảng 5 NPC trang trí/tương tác cho mỗi khu vực lớn. NPC không phải client kết nối và không tính vào sức chứa người chơi.

NPC trọng tài được xem là thực thể gameplay riêng, có thể có một NPC cho mỗi sân đang thi đấu. Cần tính tổng số NPC và chi phí animation khi kiểm thử để tránh vượt mục tiêu hiệu năng.

## 7.3. Hành vi cơ bản

- Idle: Đứng/chờ.
- Walking: Đi theo waypoint.
- Talking: Quay về phía người chơi hoặc NPC khác.
- Sitting: Ngồi nghỉ.
- Cheer: Cổ vũ.
- Exercising: Tập luyện.
- RefereeSignal: Phát tín hiệu bắt đầu, lỗi hoặc kết thúc.
- Dancing: Thực hiện chuỗi động tác Aerobic.

## 7.4. Hội thoại NPC

Các nhóm câu thoại định sẵn:

- Chào hỏi.
- Chỉ đường.
- Giới thiệu môn thể thao.
- Bình luận trận đấu ở mức chung, không can thiệp kết quả.
- Cổ vũ.
- Sở thích cá nhân vui nhộn.

Gemini API chỉ nên được gọi khi người chơi chủ động tương tác hoặc có một sự kiện hội thoại có ý nghĩa. Không gọi AI liên tục cho mọi NPC ở mọi khung hình.

Trong phiên bản đầu, bộ thoại viết sẵn giúp phản hồi nhanh, không tốn API và dễ kiểm soát nội dung. AI hội thoại là module mở rộng.

---

# 8. Xử lý mất kết nối và rời trận

## 8.1. Quy tắc chung

Mất kết nối của một người không được tự động kết thúc trận đấu của cả đội.

**Thời gian chờ kết nối lại đề xuất:** 20 giây cho bản demo.

Luồng xử lý:

1. Server phát hiện client mất kết nối.
2. Trạng thái người chơi chuyển thành `RECONNECTING`.
3. Client còn lại thấy thông báo “Người chơi X đang mất kết nối”.
4. Server giữ slot và trạng thái nhân vật trong thời gian chờ.
5. Nếu người chơi kết nối lại trong 20 giây, khôi phục phiên và tiếp tục trận.
6. Nếu hết 20 giây, chuyển trạng thái thành `DISCONNECTED`/`ABANDONED` và NPC tiếp quản slot nếu môn đó hỗ trợ.
7. Trận tiếp tục với đội hình có NPC thay thế.

Colyseus có cơ chế cho phép giữ chỗ và kết nối lại client bằng reconnection token. Thời gian 20 giây là cấu hình sản phẩm đề xuất, không phải một con số bắt buộc của framework.

Tài liệu: [Colyseus – Reconnection Handling](https://docs.colyseus.io/room/reconnection) và [Colyseus FAQ](https://docs.colyseus.io/faq).

## 8.2. NPC thay thế

- Trong môn đồng đội, NPC điều khiển vị trí của người mất kết nối và tiếp tục chơi ở mức đơn giản.
- Trong cầu lông/bóng bàn đơn, NPC có thể tiếp tục đóng vai đối thủ để người còn lại không bị bỏ dở phiên chơi.
- Trong đánh đôi, NPC thay đúng vị trí bị trống.
- Trong Aerobic, có thể bỏ qua vị trí người mất kết nối; nhóm tiếp tục nhảy.

NPC thay thế không được tính là người chơi thật và không làm tăng số lượng client.

## 8.3. Thống kê và công bằng

- Người mất kết nối quá thời gian giữ chỗ được đánh dấu `ABANDONED`.
- Kết quả trận được lưu kèm thông tin có NPC thay thế.
- Không tự động ghi nhận người bị mất kết nối là người thắng.
- Trong prototype, có thể không tính thay đổi xếp hạng cạnh tranh cho trận có NPC thay thế; chỉ ghi nhận trận hoàn thành và điểm số.
- Nếu người chơi chủ động rời trận, server xử lý như bỏ cuộc và giải phóng slot theo quy tắc tương ứng.

---

# 9. Kiến trúc công nghệ

## 9.1. Stack đã thống nhất

| Lớp | Công nghệ | Trách nhiệm |
|---|---|---|
| 3D Game Client | **Three.js + React Three Fiber (v9) + Drei (v10) + Postprocessing + `three-mesh-bvh`** *(đang chuyển tiếp từ prototype Babylon.js 9 tại `/play`)* | Scene, camera góc nhìn thứ ba, nhân vật Armature, hoạt ảnh, vật liệu Soft Stylized PBR, va chạm BVH và render |
| Ngôn ngữ | TypeScript | Logic client/server có kiểu dữ liệu |
| Frontend tooling | Next.js 16 (App Router) + React 19 + Tailwind CSS v4 (Turbopack) | Build và chạy ứng dụng web |
| Backend runtime | Node.js | Chạy logic server |
| Multiplayer | Colyseus | Room, matchmaking, state synchronization, reconnection |
| Network transport | WebSocket thông qua Colyseus | Giao tiếp thời gian thực hai chiều |
| Database | PostgreSQL | Lưu dữ liệu bền vững |
| 3D asset creation | Blender 5.3.1 (Hybrid: **Blender Lab MCP** + Python scripts headless) | Dựng/chỉnh sửa mô hình 3D theo `assets-src/blender/CONTRACT.md` và xuất GLB/GLTF |
| Source control | Git + GitHub | Lịch sử thay đổi, backup mã nguồn và trao đổi giữa AI Studio/VS Code |

Không cần dựng một WebSocket server độc lập khác chỉ để đồng bộ nhân vật. Colyseus đã sử dụng WebSocket làm transport mặc định và quản lý phần room/state ở tầng cao hơn.

## 9.2. Phân chia trách nhiệm

### Three.js / React Three Fiber – Client *(mục tiêu; Babylon.js 9 đang ở `/play` chờ Giai đoạn 1 migration)*

- Hiển thị bản đồ và nhân vật.
- Điều khiển camera Third-person.
- Đọc input WASD/chuột.
- Hiển thị animation.
- Phát âm thanh và hiệu ứng.
- Hiển thị UI, menu chọn môn và bảng tỷ số.
- Tạo collision cho nhân vật và vật thể.
- Render/culling/LOD theo khoảng cách và camera.

Client không có quyền tự quyết định kết quả chính thức của trận đấu.

### Node.js + Colyseus – Game Server

- Quản lý VenueRoom và các SportVenueRoom.
- Xác nhận người chơi được vào khu vực/sân nào.
- Quản lý hàng chờ và slot thi đấu.
- Quản lý timer trận đấu.
- Xử lý luật, điểm số và trạng thái trận.
- Quản lý NPC gameplay và NPC thay thế.
- Đồng bộ trạng thái người chơi được phép nhìn thấy.
- Xử lý mất kết nối/reconnection.
- Ghi kết quả cuối trận vào database.

Server là nguồn sự thật chính thức (authoritative server). Client gửi ý định/hành động; server xác minh và cập nhật state.

### PostgreSQL – Database

Lưu dữ liệu cần tồn tại sau khi game đóng:

- Tài khoản và định danh người chơi.
- Hồ sơ/tuỳ chỉnh avatar.
- Trang phục hoặc vật phẩm đã sở hữu nếu có.
- Lịch sử trận đấu.
- Kết quả và thành tích.
- Thống kê thắng/thua/điểm.
- Danh sách bạn bè hoặc dữ liệu xã hội nếu được triển khai.

Không ghi vị trí nhân vật liên tục vào PostgreSQL. Vị trí, animation state, bóng và timer tạm thời thuộc state của game server. Chỉ lưu sự kiện/kết quả quan trọng khi cần.

## 9.3. PostgreSQL độc lập thay vì phụ thuộc Supabase

Dự án chọn PostgreSQL độc lập để chủ động quản lý database và tránh bị ràng buộc vào cơ chế tạm dừng của một gói dịch vụ miễn phí.

Môi trường phát triển:

- PostgreSQL chạy trực tiếp trên máy cá nhân hoặc trong môi trường local được quản lý.
- Node.js/Colyseus kết nối qua cấu hình môi trường.
- Dữ liệu database nằm trên ổ đĩa và vẫn tồn tại sau khi tắt service nếu service được dừng đúng cách.

Môi trường demo công khai/Production:

- Dùng PostgreSQL trên VPS hoặc dịch vụ database có uptime phù hợp.
- Không để trình duyệt kết nối trực tiếp PostgreSQL.
- Không mở cổng database công khai nếu không thực sự cần.
- Có backup định kỳ và migration có phiên bản.

PostgreSQL không tự biến thành database online chỉ vì đã cài trên máy cá nhân. Nếu máy cá nhân tắt hoặc không có kết nối mạng, người chơi bên ngoài sẽ không truy cập được server/database đó.

## 9.4. Dữ liệu thời gian thực và dữ liệu bền vững

| Dữ liệu | Nơi quản lý |
|---|---|
| Vị trí nhân vật | Colyseus state |
| Hướng quay/animation state | Colyseus state khi cần đồng bộ |
| Trạng thái bóng | Server game state |
| Timer trận | Server game state |
| Điểm trận hiện tại | Server game state |
| Hàng chờ hiện tại | Server game state |
| Tài khoản | PostgreSQL |
| Hồ sơ nhân vật | PostgreSQL |
| Lịch sử trận | PostgreSQL |
| Thành tích đã chốt | PostgreSQL |

## 9.5. Database migration và backup

Phải có cơ chế migration để theo dõi thay đổi cấu trúc database qua từng phiên bản. Không được giải quyết thay đổi schema bằng cách xóa database và tạo lại.

Agent có thể đề xuất một công cụ migration phù hợp với Node.js/PostgreSQL, nhưng phải chọn một công cụ thống nhất, ghi rõ cách backup/restore và không tự động reset dữ liệu.

---

# 10. Quy trình tạo tài sản 3D và dùng ảnh thực tế

## 10.1. Đánh giá Google AI Studio

**Đề xuất: Có thể dùng Google AI Studio để tạo prototype và thử nghiệm hình ảnh, nhưng không xem đây là công cụ tự động tái dựng chính xác toàn bộ công trình thành mesh 3D hoàn chỉnh.**

Google AI Studio Build mode hiện hỗ trợ tạo ứng dụng web full-stack bằng prompt, có frontend (React là mặc định), runtime Node.js phía server và khả năng sử dụng npm packages. Có thể xem source code, đồng bộ hai chiều với GitHub và xuất ZIP để phát triển tiếp trong IDE. Nguồn: [Google AI Studio – Build Apps](https://ai.google.dev/gemini-api/docs/aistudio-build-mode).

Điều này phù hợp với việc dựng một prototype Babylon.js và giao diện ban đầu. Tuy nhiên, cần kiểm tra package, server runtime và khả năng chạy Colyseus trong môi trường mục tiêu; không mặc định rằng prototype chạy trong AI Studio đồng nghĩa game server đã sẵn sàng phục vụ 100 người.

## 10.2. Phân biệt ba công việc khác nhau

| Công việc | AI phù hợp | Đầu ra |
|---|---|---|
| Phân tích ảnh tham chiếu | Gemini đa phương thức | Mô tả bố cục, vật liệu, màu sắc và các thành phần nhìn thấy |
| Tạo concept art/ảnh tham khảo | Công cụ tạo/chỉnh sửa ảnh | Ảnh concept hoặc hình ảnh định hướng phong cách |
| Tạo mesh 3D có thể dùng trong game | Blender hoặc công cụ image-to-3D/photogrammetry chuyên biệt | Mesh/GLB/GLTF cần kiểm tra và tối ưu |

Một bức ảnh đơn không cung cấp đủ thông tin về phía sau công trình, kích thước thật, mặt bằng hoặc các góc không được chụp. AI có thể suy đoán phần bị thiếu; kết quả có thể hợp lý về thẩm mỹ nhưng không chính xác về kiến trúc.

## 10.3. Reference Pack – Bộ ảnh đầu vào nên chuẩn bị

Nên gom ảnh thành thư mục theo nhóm, thay vì gửi một ảnh lẻ.

**Nhóm A – Ngoại thất:**

- Ảnh chính diện toàn bộ mặt tiền.
- Ảnh từ góc chéo trái và phải.
- Ảnh phần bậc thang/cửa chính.
- Ảnh hai cửa WC.
- Ảnh sân trước và vỉa hè.
- Ảnh hàng cây, xà đơn, xe đạp tập và dụng cụ ngoài trời.

**Nhóm B – Nội thất:**

- Ảnh nhìn từ cửa chính vào trong.
- Ảnh khán đài từ nhiều góc.
- Ảnh mái, đèn, tường và sàn.
- Ảnh khu vực sân chính.
- Ảnh bảng điểm và thiết bị thể thao.

**Nhóm C – Bản vẽ/tỷ lệ:**

- Bản vẽ mặt bằng nếu có.
- Chiều dài/rộng ước tính của sân và công trình.
- Chiều cao khán đài, cửa, mái nếu có dữ liệu.
- Ghi chú vùng nào là lối đi, vùng nào không cho người chơi vào.

Ảnh nên có độ chồng lấp góc nhìn khi dùng cho photogrammetry. Nếu chỉ dùng Gemini để phân tích concept, vẫn nên gắn nhãn ảnh theo vị trí và góc chụp để tránh AI nhầm mặt tiền với nội thất.

## 10.4. Quy trình thử nghiệm khuyến nghị

1. Đưa Reference Pack vào Google AI Studio để yêu cầu phân tích kiến trúc và tạo bản mô tả môi trường.
2. Yêu cầu tạo concept art ngoại thất, nội thất và nhân vật theo phong cách Stylized Low-poly thống nhất.
3. Duyệt thiết kế bằng mắt; sửa những chi tiết sai như cửa, số bậc, vị trí khán đài, tỷ lệ sân và thiết bị.
4. Tạo bản Graybox trong Babylon.js hoặc Blender để xác nhận không gian và lối đi.
5. Dựng/chỉnh sửa mesh thật trong Blender hoặc dùng công cụ 3D chuyên biệt.
6. Xuất GLB/GLTF và nhập vào Babylon.js.
7. Tạo collision mesh đơn giản, kiểm tra kích thước, số polygon, texture và hiệu năng.

**Không nên** yêu cầu Google AI Studio tạo một bản đồ 3D hoàn chỉnh, sáu môn thể thao, multiplayer, NPC và toàn bộ luật trong một prompt duy nhất. Điều đó làm tăng nguy cơ tạo ra mã nguồn khó kiểm soát, asset không đúng định dạng hoặc tính năng chỉ hoạt động trong preview.

## 10.5. Phân công công cụ

| Công cụ | Nhiệm vụ phù hợp |
|---|---|
| Google AI Studio / Gemini | Phân tích ảnh, concept art, đề xuất asset, tạo prototype và hỗ trợ code |
| Blender | Dựng/chỉnh sửa kiến trúc, mesh, collision proxy, xuất GLB |
| Babylon.js | Hiển thị scene, nhân vật, camera, ánh sáng, vật lý và tương tác |
| Công cụ Photogrammetry/Image-to-3D | Tái tạo mesh từ nhiều ảnh hoặc tạo asset đơn lẻ; kết quả phải kiểm tra thủ công |
| VS Code | Phát triển, debug, kiểm thử và hoàn thiện source code |

---

# 11. Thiết lập môi trường và yêu cầu cho AI coding agent

## 11.1. Không cài đặt trước khi kiểm tra

Agent phải thực hiện kiểm kê môi trường trước khi thay đổi máy:

| Thành phần | Nội dung cần kiểm tra | Hành động nếu thiếu |
|---|---|---|
| Hệ điều hành | Phiên bản và kiến trúc máy | Ghi nhận để chọn hướng dẫn phù hợp |
| Node.js | Đã cài chưa, phiên bản, chạy được không | Đề xuất cài phiên bản LTS tương thích |
| npm/pnpm | Package manager có sẵn và lockfile hiện tại | Ưu tiên công cụ/lockfile đang dùng |
| TypeScript | Phiên bản dự án | Thêm dependency nếu cần |
| Babylon.js | Dependency hiện có | Cài trong đúng workspace nếu thiếu |
| Colyseus | Server và client SDK | Cài phiên bản tương thích, thống nhất |
| PostgreSQL Server | Đã cài chưa, phiên bản, service có chạy không | Chỉ cài nếu thật sự chưa có |
| PostgreSQL CLI | Có công cụ kiểm tra kết nối không | Bổ sung nếu thiếu; không nhầm CLI với server |
| Database | Có database riêng của dự án chưa | Tạo database riêng, không đụng dữ liệu khác |
| Git | Có Git và repository chưa | Cài/khởi tạo khi cần |
| Blender | Có phần mềm dựng 3D chưa | Chưa bắt buộc ở bước prototype code |

## 11.2. Kiểm tra PostgreSQL

Phải kiểm tra riêng:

- PostgreSQL Server đã được cài đặt hay chưa.
- Service đang chạy hay dừng.
- Phiên bản server.
- Công cụ `psql` có sẵn hay không.
- Cổng đang lắng nghe.
- Kết nối thực tế có thành công không.
- Có database riêng cho dự án chưa.
- Người dùng database có quyền tối thiểu cần thiết không.

Có `psql` không có nghĩa PostgreSQL Server chắc chắn đang hoạt động. Thiếu `psql` cũng không có nghĩa database server chưa được cài.

## 11.3. Cổng mặc định tham khảo

| Thành phần | Cổng thường gặp |
|---|---:|
| Vite dev server | 5173 |
| Colyseus server | 2567 |
| PostgreSQL | 5432 |

Các cổng có thể thay đổi. Agent phải kiểm tra cổng đang sử dụng và cấu hình môi trường thực tế, không cố chiếm cổng đang có ứng dụng khác.

## 11.4. Quy tắc an toàn khi thao tác môi trường

- Không tự ý gỡ hoặc cài lại phần mềm đã có.
- Không tự ý cập nhật hàng loạt phiên bản.
- Không xóa thư mục project hoặc database hiện có.
- Không chạy lệnh reset database khi chưa được cho phép rõ ràng.
- Không ghi mật khẩu, token hoặc API key vào source code.
- Đưa cấu hình nhạy cảm vào biến môi trường server-side.
- Không để trình duyệt truy cập trực tiếp PostgreSQL.
- Ghi lại package và phiên bản đã cài.
- Nếu cần thay đổi cấu trúc, phải tạo migration.
- Sau mỗi thay đổi lớn, chạy build/test và báo cáo kết quả.

## 11.5. Phân biệt cài phần mềm và dependency dự án

Một số công cụ được cài ở cấp máy tính như Node.js, PostgreSQL, Git và Blender. Một số thư viện được cài trong project như Babylon.js, Colyseus SDK, Colyseus server và thư viện giao diện.

Agent không được cài lại phần mềm cấp hệ thống chỉ vì dependency của project chưa có.

---

# 12. Đề xuất cấu trúc source code

Cấu trúc dưới đây là hướng tổ chức tham khảo. AI Studio/agent có thể điều chỉnh dựa trên framework mà nền tảng tạo ra, nhưng phải giữ sự phân tách trách nhiệm.

```text
USSH-Virtual-Sports-Arena/
├── client/
│   ├── scenes/          # Scene, map và từng khu vực
│   ├── characters/      # Avatar và animation
│   ├── camera/          # Third-person camera
│   ├── controls/        # WASD, chuột, Pointer Lock
│   ├── ui/              # Menu, scoreboard, chat, emotes
│   ├── interactions/    # Ghế, quầy nước, cửa, bảng môn
│   ├── sports/          # Hiển thị riêng từng môn
│   └── networking/      # Kết nối Colyseus
├── server/
│   ├── rooms/           # VenueRoom và SportVenueRoom
│   ├── matchmaking/     # Hàng chờ và chọn sân
│   ├── sports/          # Luật riêng từng môn
│   ├── npc/             # NPC ambience, referee, bot player
│   ├── database/        # PostgreSQL và migration
│   └── services/        # Hồ sơ, lịch sử, kết quả
├── shared/
│   ├── contracts/       # Giao thức client/server
│   ├── types/           # Kiểu dữ liệu dùng chung
│   └── constants/       # Các cấu hình chung
├── assets/
│   ├── models/          # GLB/GLTF
│   ├── textures/        # Texture
│   ├── animations/      # Animation
│   └── audio/           # Âm thanh được phép sử dụng
├── docs/
├── .env.example
├── README.md
└── package.json / workspace configuration
```

Nếu AI Studio khởi tạo React mặc định, Babylon.js vẫn có thể được tích hợp vào frontend React. Agent phải bảo đảm vòng đời tạo/hủy Babylon Engine và Scene đúng cách, không tạo nhiều engine trùng lặp khi component render lại.

---

# 13. Lộ trình phát triển và tiêu chí nghiệm thu

## Mốc 0 – Khảo sát môi trường và kiến trúc

**Công việc:**

- Kiểm kê Node.js, package manager, PostgreSQL, Git và Blender.
- Đề xuất cấu trúc workspace.
- Tạo GitHub repository hoặc đồng bộ repository có sẵn.
- Kiểm tra package Babylon.js, Colyseus và kết nối PostgreSQL trong môi trường thử nghiệm.

**Nghiệm thu:** Có báo cáo môi trường, sơ đồ kiến trúc và kế hoạch cài đặt; chưa xóa hoặc reset dữ liệu của người dùng.

## Mốc 1 – Graybox và điều khiển nhân vật

**Công việc:**

- Dựng Outdoor Plaza bằng khối đơn giản.
- Dựng mặt tiền và sảnh sơ bộ.
- Tạo avatar tạm.
- Hoàn thiện camera Third-person, WASD, chuột và collision.

**Nghiệm thu:** Một người chơi đi được quanh sân trước, lên bậc thang, vào sảnh và không xuyên qua các vật cản.

## Mốc 2 – Multiplayer VenueRoom

**Công việc:**

- Kết nối nhiều trình duyệt vào VenueRoom.
- Hiển thị người chơi trong cùng khu vực.
- Tách dữ liệu của người trong Sport Venue khỏi VenueRoom.
- Kiểm thử 2, 5, 10 người trước khi tăng dần.

**Nghiệm thu:** Hai máy tính nhìn thấy nhau và di chuyển đồng bộ; người trong khu vực thể thao không xuất hiện ở sảnh chung.

## Mốc 3 – Sport Venue và visibility theo vai trò

**Công việc:**

- Dựng một Sport Venue mẫu có hai sân con.
- Tạo khán đài dùng chung.
- Tạo role Spectator và Participant.
- Spectator nhìn cả hai sân.
- Participant Court A không nhận avatar người chơi Court B.

**Nghiệm thu:** Ba trường hợp hiển thị khác nhau (khán giả, người chơi A, người chơi B) đúng như đặc tả.

## Mốc 4 – Hàng chờ và Match State Machine

**Công việc:**

- Tạo trạng thái AVAILABLE/WAITING/READY/PLAYING/RESULT/RESET.
- Timer chờ 120 giây.
- Timer chơi 180 giây.
- Chống đăng ký trùng và tranh chấp slot.

**Nghiệm thu:** Người chơi có thể vào hàng chờ, trận bắt đầu/kết thúc theo server và sân được giải phóng đúng lúc.

## Mốc 5 – Một mini-game thể thao hoàn chỉnh

**Đề xuất chọn đầu tiên:** Bóng rổ hoặc cầu lông đơn.

Lý do: Cấu trúc đối tượng và điều kiện ghi điểm có thể thu gọn hơn so với bóng chuyền hoặc Futsal nhiều người.

**Nghiệm thu:** Có thao tác chơi, tính điểm do server xác nhận, trọng tài NPC, kết quả và lưu lịch sử trận.

## Mốc 6 – Khán giả, NPC và hoạt động giải trí

**Công việc:**

- Ghế ngồi, quầy nước, quầy đồ ăn.
- Emote Wheel.
- NPC đi lại, chào hỏi và cổ vũ.
- Bảng điểm tổng hợp các sân.

**Nghiệm thu:** Khán giả có thể đi lại trên khán đài, xem nhiều sân và thực hiện tương tác cơ bản.

## Mốc 7 – Bổ sung các môn còn lại và Aerobic

Thực hiện từng module, không viết lại hệ thống matchmaking dùng chung.

**Nghiệm thu:** Mỗi môn có cấu hình sân, luật, điều kiện kết thúc và trọng tài riêng.

## Mốc 8 – NPC thay thế và xử lý mạng

**Công việc:**

- Giữ chỗ reconnect 20 giây.
- Hiển thị cảnh báo cho đồng đội.
- NPC tiếp quản slot khi hết thời gian.
- Lưu kết quả có đánh dấu NPC substitution.

**Nghiệm thu:** Một người ngắt mạng trong trận không khiến toàn trận bị hủy ngay lập tức.

## Mốc 9 – Tối ưu và demo công khai

**Công việc:**

- Kiểm thử khoảng cách hiển thị.
- LOD và culling.
- Đo CPU, GPU, memory, network và server tick.
- Kiểm thử tải tăng dần.
- Triển khai server/database có thể truy cập Internet.

**Nghiệm thu:** Có báo cáo hiệu năng và giới hạn người chơi đã được kiểm thử. Không tuyên bố hỗ trợ 100 người nếu chưa stress-test thực tế.

---

# 14. Tiêu chí chất lượng và bảo mật

## 14.1. Hiệu năng

- Ưu tiên máy tính để bàn/laptop trước.
- Dùng mô hình Low-poly và texture có kích thước phù hợp.
- Tách mesh hiển thị và collision mesh.
- Dùng LOD cho avatar và vật thể ở xa.
- Không đồng bộ qua mạng các đối tượng tĩnh không thay đổi.
- Giảm tần suất cập nhật của thực thể xa nếu không ảnh hưởng gameplay.
- Đo tải server khi có nhiều người và NPC cùng hoạt động.

## 14.2. Tính đúng đắn của multiplayer

- Server là nơi xác nhận điểm số và kết quả.
- Server kiểm tra người chơi có quyền vào sân không.
- Server kiểm tra slot và chặn đăng ký trùng.
- Server điều khiển timer.
- Client không được tự gửi kết quả thắng/thua.
- Client không được tự sửa state chính thức.

## 14.3. Bảo mật và an toàn cộng đồng

- Không để lộ database password hoặc Gemini API key trong client.
- Kiểm tra dữ liệu đầu vào và giới hạn tần suất chat/hành động.
- Có thể bổ sung chặn người chơi, báo cáo và lọc nội dung chat.
- Không lưu thông tin cá nhân không cần thiết.
- Tách dữ liệu tài khoản khỏi state chuyển động thời gian thực.

---

# 15. Những quyết định đã thống nhất và các điểm còn mở

## 15.1. Đã thống nhất

- Game 3D chạy trên trình duyệt.
- Phong cách Third-person.
- Điều khiển WASD + chuột.
- **Three.js + React Three Fiber (v9) + Drei (v10) + Postprocessing + `three-mesh-bvh`** (đã cài gói trong `@ussh/web`, chuyển đổi từ prototype Babylon.js 9), Node.js, Colyseus, WebSocket thông qua Colyseus và PostgreSQL.
- **Chuẩn mỹ thuật thống nhất (Art Bible v2.0 – `.agents/rules/art-direction-and-workflow.md`):** Nhân vật theo tỷ lệ **`5.5–6.2` đầu** phong cách **Stylized Vietnamese Youth PBR** (`1.685 m` Nam / `1.633 m` Nữ, áo buông ngoài quần, nam & nữ cùng mặc quần dài thể dục, logo VNU-HCM thật, `arm_student` 23 xương + 4 shape keys, hệ **tóc đen modular có hõm** qua `hair_socket`); môi trường bám 21 ảnh thực tế `HinhanhgameUSSH/` theo hướng **Clean Daylight Stylized PBR**, bo cạnh mềm và bóng đổ ngoài trời nhuộm xanh tím `#7A8FB8`.
- **Quy trình Blender Hybrid:** Blender 5.3.1 kết hợp plugin **Blender Lab MCP** (tinh chỉnh & kiểm tra trực quan viewport) và script Python headless tái lập theo `assets-src/blender/CONTRACT.md`.
- Sảnh chung tối đa 100 người trong demo.
- Người ở sảnh không thấy avatar người trong khu thể thao riêng.
- Mỗi môn có một khu vực lớn, bên trong nhiều sân con.
- Các môn diện tích lớn (bóng đá, bóng chuyền, bóng rổ) có tối đa 2 sân con.
- Các môn không gian vừa/nhỏ (cầu lông, bóng bàn) có 4 sân/bàn chơi.
- Aerobic là studio nhảy nhóm, không phải trận đấu đối kháng.
- Khán giả vào khu vực môn thể thao và xem toàn bộ sân con, không phải chọn sân để làm khán giả.
- Người thi đấu chọn một sân con và không thấy người thi đấu ở sân khác.
- Mỗi sân có thể có NPC trọng tài.
- Thời gian chờ tối đa mục tiêu 120 giây; thời gian trận arcade mặc định 180 giây.
- Có reconnect grace period; NPC thay thế nếu người chơi không quay lại.
- Bản đồ lấy cảm hứng từ USSH, không cần tái tạo chính xác.
- Dùng AI Studio để thử nghiệm prototype và hình ảnh; chuyển source sang VS Code để phát triển tiếp.

## 15.2. Đề xuất mặc định cần kiểm thử

- Bán kính avatar đầy đủ trong sảnh: 0–12 m.
- Avatar LOD thấp: khoảng 12–25 m.
- Ẩn/không đồng bộ avatar xa hơn khoảng 25–30 m trong sảnh.
- Reconnect grace period: 20 giây.
- Số NPC trang trí: khoảng 5 NPC mỗi khu vực lớn.
- Mỗi sân đang hoạt động có một NPC trọng tài.
- Aerobic chia bốn vùng tập trong cùng một studio.
- Thử mini-game đầu tiên bằng bóng rổ hoặc cầu lông đơn.

## 15.3. Cần xác nhận trước khi Production

- Giới hạn tổng khán giả trong mỗi Sport Venue.
- Có cho phép NPC bổ sung đội hình ngay sau khi hết 120 giây chờ hay chỉ dùng NPC thay người mất kết nối.
- Cách tính thành tích/xếp hạng cho trận có NPC thay thế.
- Có cho người chơi tự chọn đội hay server tự chia đội.
- Có cho phép người chơi vào lại sân đang diễn ra trận dưới vai trò khán giả hay không.
- Bài nhạc Aerobic nào đã có quyền sử dụng.
- Có cần hỗ trợ mobile hay chỉ desktop trong giai đoạn đầu.
- Kích thước thực tế/ước tính của nhà thi đấu và từng khu vực.

---

# 16. Hướng dẫn sử dụng tài liệu với Google AI Studio

## 16.1. Chiến lược khuyến nghị

Không yêu cầu AI Studio triển khai toàn bộ game trong một lần. Hãy dùng nó theo các bước:

1. Nạp tài liệu này và Reference Pack hình ảnh.
2. Yêu cầu phân tích thiết kế, tạo concept và asset checklist; chưa viết toàn bộ game.
3. Duyệt ngoại thất, nội thất, nhân vật và phong cách đồ họa.
4. Tạo prototype một khu vực nhỏ bằng Babylon.js.
5. Kiểm tra điều khiển, collision và khả năng tải asset GLB.
6. Sau khi prototype đạt yêu cầu, mới thêm Colyseus và database.
7. Đồng bộ GitHub ngay từ giai đoạn đầu; giữ repository làm nguồn mã nguồn chính.
8. Xuất ZIP như phương án backup/phát triển local bổ sung.

## 16.2. Prompt mở đầu đề xuất cho Google AI Studio

Có thể gửi prompt sau cùng với file thiết kế này và bộ ảnh tham chiếu:

> Hãy đọc toàn bộ tài liệu USSH Virtual Sports Arena – Tài liệu mô tả thiết kế và phân tích tất cả yêu cầu. Trước tiên, KHÔNG triển khai toàn bộ game và KHÔNG tự ý viết lại kiến trúc.
>
> Nhiệm vụ đầu tiên là tạo một báo cáo thiết kế prototype gồm:
> 1. Phân tích các khu vực bản đồ và luồng trải nghiệm.
> 2. Phân tích bộ ảnh tham chiếu: chỉ ra chi tiết nào nhìn thấy rõ, chi tiết nào AI phải suy đoán và dữ liệu/bản vẽ nào còn thiếu.
> 3. Đề xuất phong cách Stylized Low-poly thống nhất cho ngoại thất, nội thất, avatar, NPC và vật dụng thể thao.
> 4. Tạo concept hình ảnh riêng cho Outdoor Plaza, mặt tiền, Entrance Hall, khán đài và một Sport Venue mẫu.
> 5. Đề xuất danh sách asset 3D cần tạo, định dạng đầu ra, collision cần có và asset nào có thể tái sử dụng.
> 6. Đề xuất một prototype nhỏ bằng Babylon.js, TypeScript và cấu trúc ứng dụng phù hợp; nếu dùng React mặc định của AI Studio, phải giải thích cách tích hợp Babylon.js và quản lý vòng đời Engine/Scene.
> 7. Đánh dấu những phần không thể suy ra chính xác từ ảnh và tuyệt đối không khẳng định đã tái tạo chính xác nếu chưa có dữ liệu đo đạc.
>
> Sau báo cáo, chỉ đề xuất thứ tự thực hiện prototype đầu tiên. Chờ người dùng duyệt trước khi triển khai các module tiếp theo. Giữ nguyên các quyết định đã thống nhất trong tài liệu. Không thay Colyseus bằng một công nghệ multiplayer khác nếu chưa nêu lý do và xin duyệt.

## 16.3. Lưu ý về Google AI Studio và triển khai trực tuyến

AI Studio Build mode hỗ trợ tạo app, xem code, đồng bộ GitHub và tải source ZIP. Đây là lợi thế lớn cho việc thử nghiệm nhanh.

Tuy nhiên:

- Môi trường preview không thay thế stress test multiplayer.
- Cấu hình deploy miễn phí/starter có thể có giới hạn instance và scale-to-zero; không coi đó là hạ tầng production cho game có kết nối thời gian thực liên tục.
- Khi xuất ZIP để chạy ở nơi khác, biến môi trường và secret phải cấu hình lại ở môi trường mới.
- PostgreSQL bên ngoài chỉ kết nối được nếu mạng, firewall và quyền truy cập cho phép.
- Colyseus server cần được triển khai ở môi trường phù hợp với WebSocket và kết nối dài hạn.

Tài liệu chính thức: [Google AI Studio – Build Apps](https://ai.google.dev/gemini-api/docs/aistudio-build-mode).

---

# 17. Nguồn tham khảo chính

## Công nghệ

- [Google AI Studio – Build Apps](https://ai.google.dev/gemini-api/docs/aistudio-build-mode)
- [Colyseus – State View](https://docs.colyseus.io/state/view)
- [Colyseus – Optimizing State](https://docs.colyseus.io/state/optimization)
- [Colyseus – FAQ](https://docs.colyseus.io/faq)
- [Babylon.js Documentation](https://doc.babylonjs.com/)
- [Blender Manual](https://docs.blender.org/manual/en/latest/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/current/)

## Luật thể thao

- [The FA – Futsal Law 3: Number of Players](https://www.thefa.com/football-rules-governance/lawsandrules/laws/futsal/law-3---the-number-of-players)
- [The FA – Futsal Law 7: Duration of the Match](https://www.thefa.com/football-rules-governance/lawsandrules/laws/futsal/law-7---the-duration-of-the-match)
- [FIVB – Basic Rules](https://www.fivb.com/volleyball/the-game/basic-rules/)
- [FIVB – Official Volleyball Rules 2025–2028](https://www.fivb.com/volleyball/the-game/official-volleyball-rules/)
- [FIBA – Basketball](https://about.fiba.basketball/en/our-sport/basketball)
- [FIBA – Official Rules Downloads](https://about.fiba.basketball/en/services/resource-hub/downloads)
- [BWF – Laws of Badminton](https://system.bwfbadminton.com/documents/folder_1_81/Statutes/CHAPTER-4---RULES-OF-THE-GAME/SECTION%204.1-%20Laws%20of%20Badminton.pdf)
- [ITTF – Statutes 2025](https://db.ittf.com/sites/default/files/public/2025-02/2025_ITTF_Statutes_clean_version.pdf)
- [USA Table Tennis – Basic Rules](https://www.usatt.org/officials/basic-rules-of-table-tennis)

---

**Kết thúc tài liệu – USSH Virtual Sports Arena Design Specification v0.3**
