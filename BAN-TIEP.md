# 8.5: Vinalift có phiếu thông số kỹ thuật và sổ bằng chứng; kèm 8.4: chỉ Chủ hệ thống đổi được khóa kết nối trong các dự án

Cần hỏi: có, chủ dự án muốn xem và duyệt trước khi lên. Kèm 8.4 đổi quyền: quản lý dự án không còn đặt, đổi, bỏ được khóa. Chủ dự án đã quyết ngày 31/12/2026

**Cập nhật**
- Vinalift, màn Kinh doanh: mỗi cơ hội có Phiếu thông số kỹ thuật theo loại thiết bị. Máy đếm mục còn thiếu, nhắc từ bước Giải pháp kỹ thuật, báo đỏ khi đã báo giá. Có nút chép câu cần hỏi khách bằng tiếng Việt hoặc tiếng Anh.
- Vinalift: tab Bằng chứng giữ chứng chỉ, dự án đã làm, biên bản thử. Trưởng phòng kinh doanh cho dùng, đủ chứng từ mới công khai được. Sắp hết hạn thì nhắc người giữ.
- Vinalift: tab Phân tích có bảng khách nào đã vào danh sách nhà cung cấp (AVL), theo hạng. Thêm Canada, Campuchia, Lào và tiền CAD.
- Khóa POS Cake, Facebook, Page Pancake, Claude, ChatGPT, Gemini và khóa phiên Claude Code: trong dự án chỉ Chủ hệ thống thấy ô dán, nút đổi, nút bỏ. Máy chủ cũng chặn, không chỉ ẩn nút. Quản lý dự án vẫn bật, tắt, chọn cửa hàng, chọn tài khoản quảng cáo, đặt mức tiền AI như cũ.
- Khách từ landing: nút Chuyển sang dự án đưa khách sang màn Khách hàng của dự án bán hàng gắn ở nơi nhận. Số đã có thì ghi thêm vào hồ sơ cũ, không tạo khách trùng. Chuyển rồi có nút mở khách ở dự án.
- Nơi nhận có công tắc Tự chuyển khách mới, mặc định tắt.

**Đã sửa lỗi**
- Khách landing không còn phải nhập lại bằng tay ở dự án.

**Lỗi phát hiện, chưa sửa**
- Chạy riêng bộ kiểm lõi cho Vinalift thì hai phép quyen_noi_bo, ram hỏng vì mở dữ liệu trống thiếu bảng dv_abm. Lỗi có từ trước bản này, GitHub không chạy bộ đó. Mở Vinalift cả hệ thống thì bình thường.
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
- Phiếu thông số chỉ nhắc, không chặn chuyển bước. Danh sách mục cần hỏi soạn theo tài liệu dự án, kỹ thuật Vinalift chưa rà.
- Màn Kinh doanh mới thử bằng dữ liệu mẫu, chưa thử với khách thật của Vinalift và chưa mở trên iPhone thật.
