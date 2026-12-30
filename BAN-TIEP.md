# 7.5: Sửa lỗi Chat nội bộ; kèm 7.4: Khách từ landing tự về CRM; thấy máy nào đang dùng khóa và cách sửa; kèm 7.3 màn Kinh doanh Vinalift

Cần hỏi: có. Phần 7.4 mở một đường nhận dữ liệu từ ngoài (/nhan/, chỉ nhận từ trang đã khai, chưa khai trang nào thì không nhận gì), thêm hai bảng giữ khách từ landing, chỉ Chủ hệ thống và người được chọn xem được; chủ dự án đồng ý gộp và yêu cầu nối landing ngày 30/12/2026. Không đổi giá, lương, không đổi quyền đang có, không xóa dữ liệu. Phần 7.3 đổi khai báo dự án Vinalift: thêm 4 quyền, 2 vai trò, vài bảng dữ liệu, không bỏ quyền của ai, không xóa dữ liệu, không đổi giá, lương, không mở cổng ra ngoài. Chủ dự án đã đồng ý lúc 14:16 ngày 30/12/2026. Phải lên bằng len.cmd kèm --cau-hinh ban-cat/cau-hinh-vinalift-kd.py, sau khi bản 7.2 đã chạy

**Cập nhật**
- Màn mới Khách từ landing: khách để lại thông tin ở trang giới thiệu tự về CRM, báo chuông, có trạng thái, người phụ trách, ghi chú. Chủ hệ thống tạo nơi nhận cho từng trang rồi dán mã có sẵn. Khách gửi lại trong một ngày thì gộp.
- Kết nối và khóa: dưới mỗi khóa CRM cấp cho Claude thấy máy nào, tài khoản nào vừa dùng, được hay bị từ chối, vì sao, và bốn bước sửa có nút chép sẵn. Hộp Giao cho đội báo trước khi lần gần nhất đội không đọc được việc.
- Phiên Claude trên cloud đọc việc bằng lệnh ban-cat/doc_yeu_cau.py, không đọc được thì in luôn cách sửa.
- Vinalift có màn Kinh doanh: nhận khách từ marketing, cơ hội, báo giá có người duyệt, khách 360, phân tích. Vai trò mới: Nhân viên kinh doanh, Trưởng phòng kinh doanh. Vai Quản lý thấy ngay, người khác được gán vai mới thì mới thấy.
- Thêm bài hướng dẫn Marketing bàn giao cho kinh doanh.

**Đã sửa lỗi**
- Chat nội bộ: mở lại một phòng từ đường dẫn tới tin nhắn, hoặc bấm nút trên tin cũ lúc máy chủ vừa khởi động lại, không còn báo lỗi (YC-123). Chủ đề của nhóm dự án khác không còn hiện khi mở bằng đường dẫn.
- Đo dung lượng dữ liệu: máy thiếu công cụ đo từng bảng thì vẫn đếm số dòng, không ghi nhầm là tệp hỏng. Máy chủ thật không gặp lỗi này.

**Lỗi phát hiện, chưa sửa**
- Tiến trình phụ của Trung tâm có lúc kẹt và giữ cổng mạng. Đã biết nguyên nhân (preexec_fn khi chạy nhiều luồng), chưa sửa.
- Đổi khóa ngay trong màn của từng dự án vẫn chưa hỏi mật khẩu, và khóa POS ở đó lưu mà chưa thử. Chờ chủ dự án chọn quản lý dự án có được tự đổi hay không.
- Địa chỉ máy chủ còn nằm trong vài lệnh chạy ở máy Windows. Chờ tạo tệp cấu hình ở máy đó rồi mới bỏ được.
- Lịch của đội trên Claude chưa gắn kho mã nên đội mở phiên được mà không đẩy mã lên được. Chủ dự án gắn trong phần sửa lịch.
- Điện thoại: ở chế độ Chọn, nhãn nhà mạng che chữ Thu COD. Tên người dài làm tràn nhãn lọc.
- Sau khi xử lý hàng loạt, câu báo không nhắc lại các đơn đã bỏ qua ở bước xem trước.

**Nguy cơ còn lại**
- Lỗi Chat ở Vinalift dựng lại được và đã sửa, nhưng chưa đối chiếu được với dòng lỗi gốc trong Sổ lỗi. Sau khi lên cần xem Sổ lỗi vài ngày.
- Khách từ landing chưa tự sang màn Khách hàng của dự án bán hàng. Đang bật Chặn ngoài Việt Nam thì khách ở nước ngoài không gửi được form. Mới thử với trang giả, chưa thử trên landing thật.
- Tên máy, tài khoản ở màn khóa do máy gọi tự khai, chỉ để xem.
- Màn Kinh doanh mới thử bằng dữ liệu mẫu, chưa thử với khách thật của Vinalift và chưa mở trên iPhone thật.
