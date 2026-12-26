# CRM Hải Phong dùng công nghệ gì

Viết cho người không rành kỹ thuật. Số đo lấy ngày 25/12/2026, trên dữ liệu thử.

## Tóm tắt
Phần mềm gồm bốn lớp, đều miễn phí và có tài liệu chính thức:

| Lớp | Dùng gì | Việc nó làm |
|---|---|---|
| Cửa vào | Caddy | Nhận người dùng từ mạng, lo khóa bảo mật (https), tự gia hạn chứng chỉ |
| Phần xử lý | Python, chỉ dùng thư viện đi kèm | Kiểm quyền, tính toán, trả số liệu |
| Dữ liệu | SQLite | Cất khách, đơn, lịch gọi, báo cáo |
| Giao diện | HTML, CSS, JavaScript thuần | Những gì bạn thấy và bấm trên máy tính, điện thoại |

Đường đi của một cú bấm: điện thoại → Caddy → Trung tâm (kiểm đăng nhập) → đúng dự án → dữ liệu của dự án đó → quay lại màn hình.

## Vì sao chọn như vậy

**Python, thư viện đi kèm.** Không phải cài thêm gói của bên thứ ba, nên ít thứ phải cập nhật. Người biết Python đọc được ngay.

**SQLite.** Mỗi dự án là một tệp dữ liệu, chép đi là chuyển được. Tài liệu SQLite nói loại này hợp với đa số trang web lượng truy cập thấp và vừa, và trang dưới 100.000 lượt mỗi ngày thì dùng tốt.

**Chế độ WAL của SQLite.** Người đang xem không phải chờ người đang lưu, và ngược lại. Mỗi lúc chỉ một người được ghi, mỗi lần ghi rất ngắn.

**Caddy.** Tự xin và tự gia hạn chứng chỉ https, tự chuyển người dùng sang đường có khóa.

**Không dùng framework giao diện.** Toàn bộ mã giao diện được gộp thành một gói, nén lại trước khi gửi.

## Dữ liệu nằm ở đâu
- Mỗi dự án có tệp dữ liệu riêng và chạy ở tiến trình riêng.
- Trung tâm có tệp riêng, giữ tài khoản, quyền vào dự án và số tổng hợp theo ngày.
- Mật khẩu không lưu dạng đọc được. Phần mềm chỉ lưu bản đã băm bằng scrypt kèm chuỗi ngẫu nhiên.

## An toàn dữ liệu
Bộ thử tấn công tự viết có 57 phép thử, chạy lại trước mỗi lần cập nhật. Kết quả ngày 25/12/2026: 57/57 đạt, thử trên bản sao với dữ liệu mẫu, không phải trên máy chủ thật.

| Lớp bảo vệ | Nghĩa là gì |
|---|---|
| https | Dữ liệu trên đường truyền được mã hóa |
| Chặn dò mật khẩu | Sai 8 lần cùng tên, cùng nơi thì bị chặn. Sai quá 20 lần trong 15 phút từ nhiều nơi thì nơi lạ chỉ còn một lần thử |
| Hết hạn đăng nhập | Sau 7 ngày phải đăng nhập lại |
| Phân quyền ở máy chủ | Sale chỉ nhận khách mình phụ trách. Ẩn nút chỉ là phần nhìn thấy, máy chủ vẫn kiểm lại từng yêu cầu |
| Tách dự án | An Cung và Msmile khác tệp dữ liệu, khác tiến trình; người của dự án này không đọc được dự án kia |
| Nhật ký | Ghi lượt đăng nhập sai và thao tác quan trọng |

Còn phải làm: bản sao lưu mã hóa để ngoài máy chủ, mã 6 số khi đăng nhập.
## Sao lưu
- Mỗi dự án tự sao lưu trong ngày, làm mới khoảng 2 giờ một lần.
- Giữ 14 bản theo ngày và 8 bản theo tuần.
- Mỗi bản được kiểm đọc lại được rồi mới thay bản cũ. Bản hỏng không đè lên bản tốt.
- Trung tâm sao lưu mỗi ngày một bản, giữ 30 bản.
- Sao lưu chạy được trong lúc mọi người đang làm việc.

## Vì sao mở nhanh
- Lần đầu mở, trình duyệt tải khoảng 250 KB (An Cung) hoặc 300 KB (Msmile) mã giao diện.
- Những lần sau, máy dùng lại bản đã tải. Khi có bản mới, tên gói đổi nên trình duyệt tự lấy bản mới.
- Số liệu gửi về cũng được nén.

## Sức chứa và khi nào cần nâng cấp
Đã thử với 100.000 khách và khoảng 200.000 đơn mỗi dự án:
- Mở hồ sơ khách, tìm theo đủ số điện thoại: dưới 0,02 giây trên máy chủ.
- Danh sách khách, danh sách việc: khoảng 0,1 giây hoặc nhanh hơn.
- Sau đợt tối ưu 25/12/2026, ở cỡ dữ liệu này (đo trên máy thử): màn Tiến trình An Cung 3,2 còn 1,4 giây, báo cáo nhân sự 2,0 còn 0,6 giây, doanh số tháng Msmile 1,7 còn 0,4 giây. Dữ liệu thật hiện nhỏ hơn nhiều nên hôm nay chưa thấy khác rõ.
- Báo cáo của cả một năm: nhiều giây. Đây là phần sẽ chậm trước tiên khi dữ liệu lớn lên.

| Dấu hiệu | Nên làm |
|---|---|
| Báo cáo cả năm chậm, các màn khác vẫn nhanh | Tối ưu phần báo cáo, chưa cần đổi máy |
| Tệp dữ liệu một dự án vượt vài trăm MB | Xem lại dung lượng đĩa cho bản sao lưu |
| Thêm dự án lớn, bộ nhớ gần đầy | Nâng RAM máy chủ |
| Cần nhiều máy chủ cùng ghi vào một dữ liệu | Lúc đó mới tính sang loại như PostgreSQL |

## Tài liệu chính thức để tham chiếu
**SQLite**
- Khi nào nên dùng: https://www.sqlite.org/whentouse.html
- Chế độ WAL: https://www.sqlite.org/wal.html
- Sao lưu khi đang chạy: https://www.sqlite.org/backup.html
- Tự chọn đường tìm nhanh: https://www.sqlite.org/lang_analyze.html

**Python**
- Làm việc với SQLite: https://docs.python.org/3/library/sqlite3.html
- Máy chủ web đi kèm: https://docs.python.org/3/library/http.server.html
- Băm mật khẩu: https://docs.python.org/3/library/hashlib.html

**Caddy**
- Tự động https: https://caddyserver.com/docs/automatic-https
- Nén dữ liệu: https://caddyserver.com/docs/caddyfile/directives/encode

**Trình duyệt**
- Cách trình duyệt giữ lại tệp đã tải (MDN): https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching
