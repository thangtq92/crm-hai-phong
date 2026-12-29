# 5.0: Màn Trợ lý chuyên môn dùng bộ skill của dự án, có kiểm chéo, và bộ nhận diện riêng từng dự án

Cần hỏi: có, bản này mở đường cho phiên Claude Code lấy việc và gửi kết quả bằng khóa riêng, mặc định đóng tới khi quản lý tạo khóa

**Cập nhật**
- Dự án Dịch vụ có màn Trợ lý chuyên môn, 6 tab: Dùng skill, Đang chạy và lịch sử, Chờ duyệt, Kho bối cảnh, Bộ skill, Cổng AI.
- Mỗi việc luôn có một AI làm và một hoặc hai AI kiểm chéo không thấy bài của nhau, rồi sửa thành bản chốt, CRM tự soi từ cấm và con số lạ, sau cùng người thật duyệt.
- Bốn cổng: khóa Claude, khóa ChatGPT hoặc Gemini, phiên Claude Code tự lấy việc, và chép lệnh rồi dán kết quả khi chưa có khóa. Có trần lượt và trần tiền mỗi ngày, hiện chi phí ước tính trước khi chạy.
- Tệp bối cảnh đánh dấu Nội bộ không gửi cho AI ở cổng nào, trừ khi quản lý tự bật đúng tệp đó.
- Nhập cả bộ skill và bối cảnh bằng một gói, xem trước rồi mới ghi. Sửa skill thì giữ bản cũ.
- Cài đặt của dự án có mục Bộ nhận diện: 8 bộ dùng ngay, khác nhau về màu, nền, độ bo góc, kiểu chữ, thanh bên sáng hay tối. Chưa chọn thì dự án giữ bộ Hải Phong như cũ.
- Tạo bộ riêng từ logo và bảng màu của khách: tải ảnh, PDF hoặc dán mã màu, chọn màu chính, màu nhấn, màu phụ. Mỗi dự án giữ tối đa 10 bộ riêng.
- CRM tự tính đủ các sắc độ, chỉnh đậm màu quá nhạt để chữ vẫn đọc được và nói rõ đã chỉnh gì. Màu đỏ báo trễ, xanh lá báo đạt, cam nhắc việc không đổi ở bộ nào.
- Xem thử trên màn thật chỉ mình thấy, ưng mới bấm Dùng cho dự án. Bộ đang dùng áp cho cả trang đăng nhập và cổng đối tác. Chỉ vai Quản lý của dự án đổi được, có ghi nhật ký.

**Đã sửa lỗi**
- Màu xanh viết cứng ở nhiều màn nay đi theo bộ nhận diện, nên đổi bộ không còn sót màu cũ. Bộ mặc định nhìn như trước.

**Lỗi phát hiện, chưa sửa**
- Vài nút trên điện thoại còn nhỏ, phân trang có chỗ rơi thành hai dòng.
- Bảng Kế hoạch phải cuộn ngang ở màn rộng khoảng 900 điểm.
- Lúc xem thử, vài biểu tượng trong ô lọc còn màu cũ, tải lại trang sau khi dùng bộ thì đúng.

**Nguy cơ còn lại**
- Các cổng AI mới thử với máy giả, chưa thử bằng khóa thật. Lượt đầu nên chạy việc nhỏ.
- ChatGPT, Gemini chưa nhập giá thì trần tiền không chặn được, chỉ trần số lượt chặn.
- Khóa phiên Claude Code lộ ra thì người lạ đọc được các việc đang chờ ở cổng đó. Khóa hết hạn sau 90 ngày, bỏ được ngay trong tab Cổng AI.
- PDF chỉ có ảnh chụp thì không đọc được màu, phải tải ảnh trang bảng màu hoặc dán mã.
- Kiểu chữ lấy từ phông có sẵn trong máy, nên mỗi máy có thể hơi khác nhau.
- Theo lời chủ dự án ngày 29/12, bản tính năng không chạy thử tấn công riêng. Chỉ có lượt tự động của GitHub.
