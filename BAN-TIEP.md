# 8.1: Bật màn Kinh doanh của Vinalift và tạo dự án Hải Phong Global ngay trong CRM

Cần hỏi: không

**Cập nhật**
- Màn Dự án: thẻ Vinalift có nút Xem và bật cho màn Kinh doanh. Bấm vào thấy trước hai vai trò, bốn quyền sẽ thêm, nhập mật khẩu là bật. Chưa gán cho ai, chỉ người giao việc cho đội bấm được. Chủ dự án đồng ý ngày 31/12/2026.
- Màn Dự án có sẵn bản soạn đủ của dự án Hải Phong Global: 3 giai đoạn, 8 hạng mục. Bấm Xem và tạo, xem lại rồi tạo.
- Bật rồi thì thẻ dự án có lối vào nhanh Kinh doanh.

**Đã sửa lỗi**
- Khai thêm tính năng cho dự án không còn phải chạy lệnh từ máy Windows. Dự án không mở được thì tự trả thiết lập cũ.

**Lỗi phát hiện, chưa sửa**
- Tiến trình phụ của Trung tâm có lúc kẹt và giữ cổng mạng. Đã biết nguyên nhân (preexec_fn khi chạy nhiều luồng), chưa sửa.
- Đổi khóa ngay trong màn của từng dự án vẫn chưa hỏi mật khẩu, và khóa POS ở đó lưu mà chưa thử. Chờ chủ dự án chọn quản lý dự án có được tự đổi hay không.
- Địa chỉ máy chủ còn nằm trong vài lệnh chạy ở máy Windows. Chờ tạo tệp cấu hình ở máy đó rồi mới bỏ được.
- Lịch của đội trên Claude chưa gắn kho mã nên đội mở phiên được mà không đẩy mã lên được. Chủ dự án gắn trong phần sửa lịch.
- Điện thoại: ở chế độ Chọn, nhãn nhà mạng che chữ Thu COD. Tên người dài làm tràn nhãn lọc.
- Sau khi xử lý hàng loạt, câu báo không nhắc lại các đơn đã bỏ qua ở bước xem trước.

**Nguy cơ còn lại**
- Kiểm soát lỗi ban đêm mới thử bằng dữ liệu dựng sẵn, chưa chạy đêm nào trên máy chủ thật. Phần soát là máy đối chiếu số đo, chưa đọc hiểu mã.
- Báo cáo: hơn 600 việc cũ không ghi ai làm nên để riêng một nhóm. Báo cáo của agent còn trống tới khi các phiên bắt đầu ghi.
- Thẻ Điều phối không đo được token và không tự mở phiên của tài khoản khác. Tên việc cập nhật chậm hơn chặng, tối đa khoảng 5 phút.
- Dự án bán hàng đã nhận được khách từ landing ở phía trong, nhưng nút chuyển ở màn Khách từ landing chưa làm.
- Lỗi Chat ở Vinalift sửa theo hai chỗ dựng lại được, chưa đối chiếu với dòng lỗi gốc trong Sổ lỗi.
- Khách từ landing chưa tự sang màn Khách hàng của dự án bán hàng. Đang bật Chặn ngoài Việt Nam thì khách ở nước ngoài không gửi được form. Mới thử với trang giả, chưa thử trên landing thật.
- Tên máy, tài khoản ở màn khóa do máy gọi tự khai, chỉ để xem.
- Màn Kinh doanh mới thử bằng dữ liệu mẫu, chưa thử với khách thật của Vinalift và chưa mở trên iPhone thật.
