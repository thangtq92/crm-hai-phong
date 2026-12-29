# 4.6: Lịch sử duyệt, ba cách xem kế hoạch, ghi người phía khách, nhập cập nhật từ bảng cũ

Cần hỏi: khi nhập từ bảng cũ, việc chỉ có người phía khách phụ trách thì khách thấy tên việc, hạn và link ở cổng đối tác. Bản này gồm cả 4.5, nên kèm phần của 4.5: máy chủ được mở link nhân viên dán trong Chat nội bộ và báo do Chủ hệ thống nhập

**Cập nhật**
- Gồm cả nội dung bản 4.4 và 4.5 nếu hai bản đó chưa lên.
- Sổ yêu cầu và màn Chờ duyệt của dự án có thẻ Lịch sử duyệt: ai duyệt, lúc nào, kết quả gì, lọc theo ngày, người, loại.
- Kế hoạch và hạng mục có thêm ba cách xem: Thẻ, Cây việc, Theo người. Kế hoạch theo kỳ chọn được từng ngày.
- Bài đăng và mục sản xuất ghi được người phía khách: ai viết, ai làm, ai duyệt. Lọc được theo họ.
- Nhập bảng cũ: thêm Cập nhật dòng đã có, xem trước giá trị cũ thành mới, khớp theo Mã CRM khi trùng tên.

**Đã sửa lỗi**
- Mở rộng bảng, đổi bộ lọc không còn nhấp nháy: chỉ vẽ lại phần đổi.
- Icon và chữ không còn bị co ở màn nhỏ.

**Lỗi phát hiện, chưa sửa**
- Vài nút trên điện thoại còn nhỏ, phân trang có chỗ rơi thành hai dòng.
- Bảng Kế hoạch phải cuộn ngang ở màn rộng khoảng 900 điểm.

**Nguy cơ còn lại**
- Tệp dùng chung (core.js, phong-to.js, chung.css) đổi nên dự án khác cũng đổi theo. Trọn bộ kiểm đã chạy cho An Cung, Msmile, chưa mở từng màn thật của các dự án đó.
- Dữ liệu có thêm bảng yc_ls và cột dt ở bài, sản xuất. CRM tự sao lưu dữ liệu dự án trước khi thêm cột.
- Lượt duyệt trước bản này lấy lại từ nhật ký nên có thể thiếu.
- Theo lời chủ dự án ngày 29/12, bản tính năng không chạy thử tấn công riêng. Chỉ có lượt tự động của GitHub.
