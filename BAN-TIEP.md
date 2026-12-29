# 3.97: Sửa chín lỗi lộ ra khi viết phép kiểm đợt 1

Cần hỏi: không

**Cập nhật**
- Tệp vận đơn, tệp khách cũ Msmile có ô số quá lớn thì báo đúng dòng, đúng cột.
- Mỗi lỗi sửa đều có phép kiểm đi kèm.

**Đã sửa lỗi**
- Báo cáo Chăm khách không còn hiện món của đơn đã hủy cho khách đã nhận hàng hoặc đang có đơn chờ.
- Tệp vận đơn hỏng bên trong thì báo cách xử lý, không còn báo Phần mềm gặp lỗi.
- Đổi mã khớp hàng POS nói rõ có bao nhiêu đơn đang chờ được đổi theo.
- Xóa kênh marketing không tồn tại thì báo không thấy, xóa thật thì ghi nhật ký.
- Hộp Lấy từ mẫu nhận ra skill trùng tên dù khác dấu.
- Ghi chú dài quá 2.000 chữ thì báo, không tự cắt.
- Khóa POS sai kiểu không đè khóa đang chạy, gửi thiếu lịch Google Sheet không tự tắt lịch.
- Không xóa được kịch bản cuối cùng đang chờ duyệt.

**Lỗi phát hiện, chưa sửa**
- Ba chỗ chờ chủ dự án quyết: số Page của kênh đã xóa, vai trò chỉ có màn marketing, ai được duyệt phiếu giảm giá của khách người khác.

**Nguy cơ còn lại**
- Tệp nạp có ô số từ một triệu tỷ trở lên sẽ bị từ chối cả tệp cho tới khi sửa ô đó.
