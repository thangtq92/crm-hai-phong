# 7.8: Kiểm soát lỗi ban đêm từng dự án, bạn duyệt mới tạo việc; sửa bước khai báo Vinalift khi đưa lên; kèm 7.7 Phòng phát triển hệ thống sáu bước, 7.6 Điều phối, 7.4 khách từ landing, 7.3 màn Kinh doanh Vinalift

Cần hỏi: có. Phần 7.8 thêm hai bảng ghi kết quả soi và một việc nền chạy 0h tới 5h, chỉ đọc số đo; chỉ người giao việc cho đội xem và duyệt được; không đổi giá, lương, quyền, không xóa dữ liệu đang có, không mở cổng ra ngoài; chủ dự án đồng ý gom và lên lúc 21:56 ngày 30/12/2026. Phần 7.7 chỉ thêm hai màn đọc, đổi tên và xếp lại thẻ, chỉ người giao việc cho đội thấy; không thêm bảng, không đổi quyền. Phần 7.6 thêm một bảng ghi phiếu giao việc, chỉ người giao việc cho đội dùng được; đường đọc việc bằng khóa trả thêm phiếu và thứ tự lên bản; không đổi giá, lương, quyền, không xóa dữ liệu. Phần 7.4 mở một đường nhận dữ liệu từ ngoài (/nhan/, chỉ nhận từ trang đã khai, chưa khai trang nào thì không nhận gì), thêm hai bảng giữ khách từ landing, chỉ Chủ hệ thống và người được chọn xem được; chủ dự án đồng ý gộp và yêu cầu nối landing ngày 30/12/2026. Không đổi giá, lương, không đổi quyền đang có, không xóa dữ liệu. Phần 7.3 đổi khai báo dự án Vinalift: thêm 4 quyền, 2 vai trò, vài bảng dữ liệu, không bỏ quyền của ai, không xóa dữ liệu, không đổi giá, lương, không mở cổng ra ngoài. Chủ dự án đã đồng ý lúc 14:16 ngày 30/12/2026. Phải lên bằng len.cmd kèm --cau-hinh ban-cat/cau-hinh-vinalift-kd.py, sau khi bản 7.2 đã chạy

**Cập nhật**
- Thẻ mới Lỗi soi ban đêm ở bước Kế hoạch: từ 0h tới 5h máy soi từng dự án hai lượt, đối chiếu năm điều, đủ bằng chứng mới đưa cho chủ dự án. Bấm Duyệt thì mới thành việc, bấm Bỏ qua thì ghi lý do. Có việc chờ thì chuông báo từ 7h.
- Phòng Lập Trình đổi thành Phòng phát triển hệ thống, xếp theo sáu bước: Kế hoạch, Giao việc, Thực hiện, Lên bản, Báo cáo, Kinh nghiệm. Mở màn là thấy Điều phối. Đường dẫn cũ vẫn mở đúng.
- Bước Báo cáo: từng tài khoản, từng agent làm xong bao nhiêu, vướng gì, việc phát sinh, cách xử lý, rút ra gì. Lấy thẳng từ Sổ yêu cầu.
- Bước Kinh nghiệm: lỗi đã gặp, vì sao, lần sau làm gì, máy đã tự chặn chưa. Phiên Claude sắp sửa tệp nào thì tự được nhắc bài học của tệp đó.
- Có thẻ Điều phối: mỗi tài khoản một hàng, mỗi việc đi qua sáu chặng, theo đúng GitHub và tự đổi. Đầu màn là việc đang chờ bạn. Giao việc mới có gợi ý giao ai, chuyển việc khi sắp hết token, đổi thứ tự lên bản, bảng cài đặt tự đánh dấu bước đã xong.
- Màn mới Khách từ landing: khách để lại thông tin ở trang giới thiệu tự về CRM, báo chuông, có trạng thái, người phụ trách, ghi chú. Chủ hệ thống tạo nơi nhận cho từng trang rồi dán mã có sẵn. Khách gửi lại trong một ngày thì gộp.
- Kết nối và khóa: dưới mỗi khóa CRM cấp cho Claude thấy máy nào, tài khoản nào vừa dùng, được hay bị từ chối, vì sao, và bốn bước sửa có nút chép sẵn. Hộp Giao cho đội báo trước khi lần gần nhất đội không đọc được việc.
- Phiên Claude trên cloud đọc việc bằng lệnh ban-cat/doc_yeu_cau.py, không đọc được thì in luôn cách sửa.
- Vinalift có màn Kinh doanh: nhận khách từ marketing, cơ hội, báo giá có người duyệt, khách 360, phân tích. Vai trò mới: Nhân viên kinh doanh, Trưởng phòng kinh doanh. Vai Quản lý thấy ngay, người khác được gán vai mới thì mới thấy.
- Thêm bài hướng dẫn Marketing bàn giao cho kinh doanh.

**Đã sửa lỗi**
- Bước khai báo màn Kinh doanh của Vinalift trỏ nhầm dự án, đưa lên sẽ dừng giữa chừng rồi quay về bản cũ.
- Tổng quan: vừa mở lại CRM mà có người xem trước thì số toàn bộ không còn phải chờ tới 5 phút.
- Luồng GitHub và hình 5D của Cấu trúc mã thỉnh thoảng không mở được, do các tệp vẽ chạy sai thứ tự.
- Chat nội bộ: mở lại phòng từ đường dẫn tới tin nhắn, bấm nút trên tin cũ lúc máy chủ vừa khởi động lại không còn hỏng màn. Chủ đề của nhóm thuộc dự án khác không còn hiện.
- Đo dung lượng dữ liệu: máy thiếu công cụ đo từng bảng thì vẫn đếm số dòng, không ghi nhầm là tệp hỏng. Máy chủ thật không gặp lỗi này.

**Lỗi phát hiện, chưa sửa**
- Tiến trình phụ của Trung tâm có lúc kẹt và giữ cổng mạng. Đã biết nguyên nhân (preexec_fn khi chạy nhiều luồng), chưa sửa.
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
