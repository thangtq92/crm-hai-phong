# 8.3: Dọn mã thừa, màn Cấu trúc mã hết báo oan; kèm 8.2: đội agent theo nhận diện Hải Phong, Msmile hết việc đã xử lý còn nằm lại

Cần hỏi: không

**Cập nhật**
- Bỏ các hàm, kiểu giao diện và đường API không còn nơi dùng. Màn hình, nút và số liệu giữ nguyên.
- Đội agent và Văn phòng 5D dùng màu và logo theo bộ nhận diện Hải Phong. Thêm hai phó dự án chia việc với Trưởng dự án. Màn tính quân số từng vị trí theo số việc thật.
- Sổ yêu cầu: 16 việc cũ đã làm xong được nối đúng mã, không còn nằm ở Đã giao đội.

**Đã sửa lỗi**
- Cấu trúc mã: danh sách thừa không còn báo cả đường API và tệp đang dùng. Chỗ cố ý giữ có ghi lý do.
- Phần soi bảo mật đọc thêm bốn tệp trước đây bị bỏ sót.
- Việc hôm nay: gọi xác nhận đơn và bấm Đã xác nhận thì việc cập nhật giao hàng của đơn đó rời danh sách hôm nay, mai hiện lại nếu đơn vẫn chưa giao. Có ở mọi dự án bán hàng.
- Tiến trình phụ của Trung tâm không còn bị kẹt và giữ cổng mạng.

**Lỗi phát hiện, chưa sửa**
- Phòng Media: mở lại kịch bản, bỏ kịch bản, giao video đã có xử lý nhưng chưa có nút. Chờ chủ dự án chọn thêm nút hay bỏ.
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
