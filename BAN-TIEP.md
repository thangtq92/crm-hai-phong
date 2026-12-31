# 8.4: Dọn mã thừa, màn Cấu trúc mã hết báo oan; kèm 8.3: khách từ landing chuyển sang màn Khách hàng của dự án bằng một nút, hoặc tự chuyển

Cần hỏi: không

**Cập nhật**
- Bỏ các hàm, kiểu giao diện và đường API không còn nơi dùng. Màn hình, nút và số liệu giữ nguyên.
- Khách từ landing: nút Chuyển sang dự án đưa khách sang màn Khách hàng của dự án bán hàng gắn ở nơi nhận. Số đã có thì ghi thêm vào hồ sơ cũ, không tạo khách trùng. Chuyển rồi có nút mở khách ở dự án.
- Nơi nhận có công tắc Tự chuyển khách mới, mặc định tắt.

**Đã sửa lỗi**
- Cấu trúc mã: danh sách thừa không còn báo cả đường API và tệp đang dùng. Chỗ cố ý giữ có ghi lý do.
- Phần soi bảo mật đọc thêm bốn tệp trước đây bị bỏ sót.
- Khách landing không còn phải nhập lại bằng tay ở dự án.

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
- Lỗi Chat ở Vinalift sửa theo hai chỗ dựng lại được, chưa đối chiếu với dòng lỗi gốc trong Sổ lỗi.
- Tên máy, tài khoản ở màn khóa do máy gọi tự khai, chỉ để xem.
- Màn Kinh doanh mới thử bằng dữ liệu mẫu, chưa thử với khách thật của Vinalift và chưa mở trên iPhone thật.
