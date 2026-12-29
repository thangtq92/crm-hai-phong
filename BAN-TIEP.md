# 5.9: Sổ yêu cầu và Đầu vào tự cập nhật, tự lấy tài liệu mỗi 10 phút; Đơn hàng thêm nút xử lý hàng loạt; hướng dẫn đánh số mục

Cần hỏi: có, dự án lấy đơn từ POS Cake như MSmile nay hiện đủ nút xử lý nhiều đơn cho sale, trưởng nhóm và quản lý (quyền từng đơn không đổi, đơn của POS Cake vẫn bị khóa). Kèm hai chỗ sửa trong phần lõi chưa có mã duyệt YC: chặn ghi Đã thu tiền với đơn đang chờ sang POS Cake, và hàm tạo dữ liệu mẫu dự án Dịch vụ của bản 5.8

**Cập nhật**
- Sổ yêu cầu tự lấy tài liệu yêu cầu mỗi 10 phút, không cần bấm Tổng hợp yêu cầu. Lần nào không lấy được thì màn ghi giờ và lý do.
- Thẻ Đầu vào và Duyệt việc tự đổi trong khoảng 3 giây, không mất dấu tick, chỗ cuộn hay hộp đang mở. Mất mạng thì ghi rõ số có từ lúc nào.
- Đầu vào xếp việc theo dải luồng từ Chờ bạn duyệt tới Xong, tách Đang vướng và Chờ đưa lên khỏi Đội đang làm.
- Hộp Giao cho biết việc nào làm chung, việc nào chưa rõ chỗ sửa. Ở Duyệt việc, Lưu tạm, Loại trừ, Sửa, Xóa nằm trong nút ba chấm.
- Bấm Giao: CRM chờ Claude lâu hơn, từ 20 lên 45 giây. Chưa biết kết quả thì ghi rõ vì sao.
- Đơn hàng: ID quảng cáo nằm ngay dưới tên Page ở cột Nguồn, vẫn bấm để chép đủ mã.
- Đơn hàng: ô Tất cả nhân viên có mọi người đang làm, ghi tên kèm chức vụ.
- Đơn hàng: tích đơn là có đủ nút xử lý hàng loạt kể cả khi chưa bật Đẩy đơn. Đơn của POS Cake được bỏ qua kèm lý do.
- Chat nội bộ hiện tên nút ngay khi rê chuột. Màn Tin nhắn khách không còn báo AI dừng khi AI tắt có chủ ý.
- Hướng dẫn: mỗi mục trong bài có số thứ tự, giống nhau ở mục lục và trong bài. Link cũ vẫn mở đúng.
- Các việc đã làm xong từ trước trong Sổ yêu cầu chuyển sang Đã xong.

**Đã sửa lỗi**
- Đơn thu hộ đang chờ sang POS Cake mà ghi Đã thu tiền lúc tắt Đẩy đơn thì mất dấu đã thu, khách có thể bị đòi tiền hai lần. Nay CRM không cho ghi và báo lý do.
- Hộp Nối đội bị trình duyệt điền nhầm tên đăng nhập.
- Dự án Dịch vụ: tạo dữ liệu mẫu lần hai không còn báo lỗi trùng và không nhân đôi số liệu.

**Lỗi phát hiện, chưa sửa**
- Lịch của đội trên Claude chưa gắn kho mã nên đội mở phiên được mà không đẩy mã lên được. Chủ dự án gắn trong phần sửa lịch.
- Màn Chat nội bộ ở Vinalift từng báo lỗi 2 lần (YC-123), đang tìm nguyên nhân.
- Điện thoại: ở chế độ Chọn, nhãn nhà mạng che chữ Thu COD. Tên người dài làm tràn nhãn lọc.
- Sau khi xử lý hàng loạt, câu báo không nhắc lại các đơn đã bỏ qua ở bước xem trước.

**Nguy cơ còn lại**
- Phần tự lấy tài liệu mới thử bằng tài liệu giả, vì máy viết mã không vào được Google. Đường lấy là đường của nút Tổng hợp yêu cầu đang chạy.
- Chưa rõ vì sao lần bấm Giao 30 việc không có trả lời. Bản này để CRM ghi lại nguyên nhân cho lần sau.
- AI đã tự dừng từ trước bản này thì không còn dải báo. Nên xem ở Cài đặt AI còn bật không.
- Đang đứng cuối trang Duyệt việc mà có việc mới ở đầu danh sách thì dòng đang xem có thể xê dịch.
- Chưa thử trên Safari và điện thoại thật.
