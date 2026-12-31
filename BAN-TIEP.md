# 8.5: Dọn mã thừa, màn Cấu trúc mã hết báo oan; kèm 8.4: chỉ Chủ hệ thống đổi được khóa kết nối trong các dự án

Cần hỏi: có, đổi quyền: quản lý dự án không còn đặt, đổi, bỏ được khóa. Chủ dự án đã quyết ngày 31/12/2026

**Cập nhật**
- Bỏ các hàm, kiểu giao diện và đường API không còn nơi dùng. Màn hình, nút và số liệu giữ nguyên.
- Khóa POS Cake, Facebook, Page Pancake, Claude, ChatGPT, Gemini và khóa phiên Claude Code: trong dự án chỉ Chủ hệ thống thấy ô dán, nút đổi, nút bỏ. Máy chủ cũng chặn, không chỉ ẩn nút. Quản lý dự án vẫn bật, tắt, chọn cửa hàng, chọn tài khoản quảng cáo, đặt mức tiền AI như cũ.
- Khách từ landing: nút Chuyển sang dự án đưa khách sang màn Khách hàng của dự án bán hàng gắn ở nơi nhận. Số đã có thì ghi thêm vào hồ sơ cũ, không tạo khách trùng. Chuyển rồi có nút mở khách ở dự án.
- Nơi nhận có công tắc Tự chuyển khách mới, mặc định tắt.

**Đã sửa lỗi**
- Cấu trúc mã: danh sách thừa không còn báo cả đường API và tệp đang dùng. Chỗ cố ý giữ có ghi lý do.
- Phần soi bảo mật đọc thêm bốn tệp trước đây bị bỏ sót.
- Khách landing không còn phải nhập lại bằng tay ở dự án.

**Lỗi phát hiện, chưa sửa**
- Phòng Media: mở lại kịch bản, bỏ kịch bản, giao video đã có xử lý nhưng chưa có nút. Chờ chủ dự án chọn thêm nút hay bỏ.
- Chủ hệ thống đổi khóa ngay trong dự án thì chưa phải nhập mật khẩu, và khóa POS ở đó lưu mà chưa thử. Đổi ở màn Kết nối và khóa thì có đủ cả hai.
- Link và khóa Google Sheet vẫn do người nạp dữ liệu tự nối, chưa nằm trong phần chỉ Chủ đổi.
- Địa chỉ máy chủ còn nằm trong vài lệnh chạy ở máy Windows. Chờ tạo tệp cấu hình ở máy đó rồi mới bỏ được.
- Lịch của đội trên Claude chưa gắn kho mã nên đội mở phiên được mà không đẩy mã lên được. Chủ dự án gắn trong phần sửa lịch.
- Điện thoại: ở chế độ Chọn, nhãn nhà mạng che chữ Thu COD. Tên người dài làm tràn nhãn lọc.
- Sau khi xử lý hàng loạt, câu báo không nhắc lại các đơn đã bỏ qua ở bước xem trước.

**Nguy cơ còn lại**
- Khóa từng Page và khóa phiên Claude Code chỉ đổi được trong dự án, nên Chủ hệ thống phải là thành viên có vai quản lý của dự án đó.
- Kiểm soát lỗi ban đêm mới thử bằng dữ liệu dựng sẵn, chưa chạy đêm nào trên máy chủ thật. Phần soát là máy đối chiếu số đo, chưa đọc hiểu mã.
- Báo cáo: hơn 600 việc cũ không ghi ai làm nên để riêng một nhóm. Báo cáo của agent còn trống tới khi các phiên bắt đầu ghi.
- Thẻ Điều phối không đo được token và không tự mở phiên của tài khoản khác. Tên việc cập nhật chậm hơn chặng, tối đa khoảng 5 phút.
- Lỗi Chat ở Vinalift sửa theo hai chỗ dựng lại được, chưa đối chiếu với dòng lỗi gốc trong Sổ lỗi.
- Tên máy, tài khoản ở màn khóa do máy gọi tự khai, chỉ để xem.
- Màn Kinh doanh mới thử bằng dữ liệu mẫu, chưa thử với khách thật của Vinalift và chưa mở trên iPhone thật.
