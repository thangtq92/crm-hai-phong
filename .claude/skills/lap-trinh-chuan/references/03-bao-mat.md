# Bảo mật

## Nguyên tắc
- Mọi thứ từ trình duyệt đều có thể bị sửa: mã bản ghi, giá, vai trò, trường ẩn. Máy chủ tính lại và kiểm lại.
- Mặc định đóng. Đường mới không khai quyền thì phải từ chối, và có phép kiểm liệt kê đường thiếu khai.
- Nhiều lớp: một lớp thủng thì lớp sau còn giữ.

## Danh sách rà cho mỗi đường API
1. Chưa đăng nhập thì 401.
2. Vai không đủ thì 403.
3. Đúng vai nhưng bản ghi của người khác hoặc dự án khác thì 403 hoặc 404. Đây là lỗi hay gặp nhất, thử bằng cách đổi `id`.
4. Trường không được phép sửa (vai trò, người phụ trách, trạng thái duyệt, ngày tạo) gửi kèm thì bị bỏ. Lấy từng trường được phép, không đổ cả gói vào bảng.
5. Kiểu, độ dài, khoảng giá trị kiểm ở máy chủ. Gửi danh sách thay cho chữ, số âm, chữ dài 10 MB đều phải ra 400.
6. Câu trả lời, thông báo, tiêu đề trang, tên tệp xuất không lộ tên nhóm, số khách của nơi khác.

## Từng loại lỗ hổng
- **SQL:** dùng tham số. Tên cột, chiều sắp xếp không truyền tham số được thì lấy từ danh sách trắng. Danh sách `IN` thì sinh đúng số dấu hỏi, hoặc truyền một chuỗi JSON.
- **XSS:** mã hóa mặc định ở hàm vẽ HTML, đủ `< > & " '`. Link do người dùng nhập chỉ nhận `https:`, chặn `javascript:`, `data:`. Thêm CSP.
- **CSRF:** cookie `HttpOnly; Secure; SameSite`, lệnh ghi đòi thêm tiêu đề riêng, GET không bao giờ ghi.
- **SSRF** (máy chủ mở link người dùng đưa): chỉ https, cổng 443, phân giải tên một lần, mọi IP phải là công cộng, nối thẳng vào IP đã kiểm, kiểm lại ở mỗi lần chuyển hướng, có hạn giờ và trần dung lượng. Mẫu: `scripts/mau_tai_ngoai.py`.
- **Tệp tải lên:** kiểm nội dung chứ không tin đuôi tệp, chặn SVG và HTML, đặt tên mới, trả kèm `nosniff`. Ảnh vài KB có thể bung ra hàng trăm triệu điểm, tệp nén có thể phồng ngàn lần: đặt trần cho cỡ sau khi bung.
- **Đường dẫn:** ghép xong thì lấy đường thật và kiểm vẫn nằm trong thư mục cho phép.
- **Xuất Excel, CSV:** ô bắt đầu bằng `= + - @` phải thành chữ, không thành công thức.

## Đăng nhập
- Băm mật khẩu bằng scrypt, argon2 hoặc bcrypt kèm muối riêng. Không MD5, SHA trần.
- Chặn dò theo cả tài khoản lẫn nơi gọi. Cẩn thận: nhiều người chung một địa chỉ mạng, đừng khóa cả văn phòng vì một kẻ phá.
- Câu báo sai và thời gian trả lời như nhau dù tên có tồn tại hay không.
- Mã phiên ngẫu nhiên, lưu dạng băm, có hạn. Đổi mật khẩu hoặc khóa tài khoản thì mất phiên ngay.
- Chủ và quản lý nên có đăng nhập hai lớp.
- Địa chỉ người gọi lấy từ `X-Forwarded-For` chỉ tin phần do máy chủ cửa vào của mình ghi.

## Khóa và bí mật
- Khóa nằm ở biến môi trường hoặc kho khóa, đọc qua một hàm duy nhất. `.gitignore` chặn tệp bí mật từ ngày đầu.
- Khóa đã lộ (dán vào chat, đẩy lên git) thì coi như mất: thu hồi, tạo khóa mới. Xóa dòng đó đi là chưa đủ.
- Xin quyền nhỏ nhất: chỉ đọc nếu chỉ cần đọc, có hạn dùng.
- Trên màn chỉ hiện vài ký tự cuối của khóa.

## Riêng tư
- Nhật ký, sổ lỗi, thông báo đẩy, dữ liệu gửi cho AI: bỏ tên, số điện thoại, địa chỉ, lương khi không thật sự cần.
- Dữ liệu thử là dữ liệu bịa. Không chép dữ liệu thật về máy cá nhân để thử.
- Ghi lại ai xuất tệp, lúc nào, bao nhiêu dòng.

## Cách rà
Đọc theo dòng chảy: dữ liệu vào từ đâu, đi qua đâu, tới chỗ nguy hiểm nào (SQL, HTML, lệnh hệ thống, đường dẫn, mạng). Mỗi phát hiện phải tự phản biện: gọi thật thử được không? Vá xong thì viết phép kiểm giữ lại. Công cụ soi báo nhầm thì viết lại mã cho rõ hơn, không nới công cụ.
