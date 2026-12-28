# CRM An Cung: hướng dẫn nhanh

## Mở phần mềm
1. Trên máy này, bấm đúp **MO-CRM.bat**. Trình duyệt tự mở `http://localhost:8686`.
2. Lần đầu: tự đặt tên đăng nhập và mật khẩu quản lý. Chỉ tạo được trên máy này.
3. Để cửa sổ đen mở trong giờ làm. Đóng cửa sổ hoặc tắt máy là cả đội không vào được.

## Cho máy khác cùng wifi vào (làm 1 lần)
1. Bấm chuột phải **CHO-MAY-KHAC-VAO.bat** → Run as administrator. Tệp này mở cổng 8686, chỉ cho máy trong mạng nội bộ.
2. Máy khác mở trình duyệt, gõ địa chỉ "Máy cùng wifi" hiện trong cửa sổ đen, ví dụ `http://192.168.102.6:8686`.
3. Địa chỉ có thể đổi khi khởi động lại bộ phát wifi. Muốn cố định, đặt IP tĩnh cho máy này trong bộ phát.

Chỉ dùng trên wifi công ty có mật khẩu, không dùng trên wifi khách: dữ liệu đi trong mạng nội bộ chưa được mã hóa.

## Dùng trên điện thoại
1. Điện thoại vào cùng wifi, mở trình duyệt, gõ đúng địa chỉ "Máy cùng wifi" như trên.
2. Ghim ra màn hình chính để mở như ứng dụng. iPhone (Safari): nút Chia sẻ → Thêm vào MH chính. Android (Chrome): nút ba chấm → Thêm vào màn hình chính.
3. Thanh dưới cùng có 4 màn hay dùng, bấm **Thêm** để thấy đủ các màn. Bấm nút gọi là điện thoại gọi luôn, xong quay lại ghi kết quả.

## Thiết lập trước khi dùng thật
1. **Cài đặt → Giá và chính sách**: sửa giá, bật "Giá đã duyệt", đặt mức sale được tự giảm (đang là 0đ), nhập chính sách ưu đãi, đổi trả, giao hàng.
2. **Cài đặt → Nhân viên**: tạo tài khoản cho từng người và chọn vai trò.
3. **Cài đặt → Dữ liệu và sao lưu**: có thể tạo dữ liệu mẫu để tập (khoảng 670 khách giả, đủ mọi tình huống; nên tạo sau 10:30 và tránh ngày mùng 1), tập xong bấm xóa dữ liệu mẫu.
4. **Khách hàng → Nhập từ Excel**: đưa danh sách khách vào và chia đều cho sale.

## Phân quyền theo vai trò
**Cài đặt → Phân quyền**, chỉ tài khoản Quản lý thấy.
- Có sẵn 5 vai trò: Quản lý (đủ quyền, không sửa được), Giám đốc (xem mọi số liệu, không sửa), Trưởng nhóm, Nhân viên sale, Chăm sóc khách.
- Chọn một vai trò rồi bật, tắt từng màn hình, báo cáo và thao tác. Bấm **Xem thử** để biết người vai trò đó thấy menu nào, xong bấm Lưu. Người đang mở phần mềm sẽ tự đổi theo.
- **Thêm vai trò** để tạo vai trò riêng, **So sánh** để đặt các vai trò cạnh nhau.
- Hai quyền nên cân nhắc: "Xem khách và số liệu cả đội" (tắt thì chỉ thấy phần mình phụ trách) và quyền quản lý nhân viên (người có quyền này đặt lại được mật khẩu của tài khoản có quyền thấp hơn hoặc bằng mình).

## Một ngày của sale
1. Mở **Việc hôm nay**, làm từ trên xuống: phần mềm đã xếp khách đến giờ hẹn, sự cố và việc quá hạn lên trước.
2. Mở **Trợ lý cuộc gọi** khi cần kịch bản: mỗi lúc một câu, ghi câu trả lời ngay cạnh (tự lưu), bấm **Tiếp** để sang bước.
3. Xong cuộc gọi thì **Ghi kết quả**, hoặc **Lên đơn**.
4. Phím `/` để tìm khách ở bất cứ đâu.

## Dashboard cho CEO và quản lý
- Mục **Dashboard** trong menu, ai có quyền này mới thấy. Chọn 7 ngày, tháng này, tháng trước hoặc quý này; phần mềm tự so với kỳ trước.
- Khung **Cần xử lý ngay**: bấm vào dòng nào mở đúng danh sách đó. Màn tự lấy số mới mỗi 5 phút.

## Báo cáo
Mục **Báo cáo** có 7 trang, mỗi trang bật tắt riêng được cho từng vai trò. Chọn kỳ và nhân viên ở đầu trang, phần mềm tự so với kỳ trước.
- **Tổng quan**: tóm tắt cả kỳ, bấm sang báo cáo chi tiết.
- **Doanh số**: doanh thu, tiền đã thu, nguồn, cách trả tiền, đơn chưa thu, giảm giá, hủy hoàn.
- **Khách hàng**: khách mới, nhóm khách tốt / sắp mất / đã nguội, tỷ lệ mua lại, lý do chưa mua.
- **Sản phẩm**: chai bán ra, bộ ba so với mua lẻ, món hay mua cùng, sự cố theo sản phẩm.
- **Hiệu quả**: khách rơi ở bước nào, gọi giờ nào dễ được, làm đúng hẹn.
- **Nhân sự**: xếp hạng, mạnh yếu từng người, cần để ý ai.
- **Hội thoại**: số lần liên hệ, lý do từ chối, chủ đề khách hay nhắc, tiêu chí hay mất điểm.

Đọc số cho đúng: tỷ lệ chốt tháng này thường thấp hơn tháng trước, vì khách mới chưa đủ thời gian mua. Dòng ghi "ít dữ liệu" thì chưa nên kết luận.

## Hiệu quả chăm lại
Mục **Hiệu quả chăm lại** trong menu, ai có quyền này mới thấy. Màn này cho biết gọi, nhắn lại khách có ra đơn không: theo từng nhóm khách, mốc chăm, lý do chưa mua, nguồn, nhân viên; có so với kỳ trước và với data mới.

Ba nhóm khách, xem riêng từng nhóm, không cộng chung tỷ lệ chốt:
- **Đang theo**: đã nói chuyện, chưa mua, lần liên hệ trước chưa tới 30 ngày.
- **Data nguội**: chưa mua, từ 30 ngày trở lên không ai liên hệ, nay chăm lại. Mỗi lần để nguội rồi chăm lại tính là một đợt mới.
- **Khách cũ**: đã nhận hàng, chăm để mua lại.

Đọc số cho đúng:
- Đơn được tính cho lần nói chuyện được gần nhất, nếu khách đặt trong vòng 15 ngày từ hôm đó. Đơn tính vào tháng chăm khách, không phải tháng lên đơn.
- Tỷ lệ chốt của tháng này còn có thể tăng, vì có khách chăm chưa đủ 15 ngày. Muốn so các tháng, chờ đến ngày 16 tháng sau.
- Doanh thu chỉ gồm đơn đã giao thành công.
- Dòng nào dưới 30 khách thì tỷ lệ chỉ để tham khảo, chưa đủ để kết luận.

Để số đúng, nhắc sale:
1. Ghi kết quả sau mỗi cuộc gọi hoặc tin nhắn, kể cả khi khách không nghe máy. Không ghi thì phần mềm không biết là đã chăm.
2. Khách chưa mua thì chọn **Lý do chưa mua** trong phiếu ghi của Trợ lý cuộc gọi hoặc trong hồ sơ khách. Bỏ trống thì khách thường nằm ở dòng "Chưa ghi lý do".

## Phần mềm tự làm
- Khách còn chăm được luôn có việc tiếp theo, không ai bị bỏ quên.
- Chưa mua: lịch ngày 1, 3, 7, 15, 30 tính từ lần tư vấn đầu tiên. Trễ nhiều mốc thì gộp lại, chỉ gọi mốc mới nhất.
- Đã nhận hàng: lịch ngày 0, 7, 15, 30, 45, 90 tính từ ngày nhận thực tế.
- Khách không nhu cầu hoặc từ chối liên hệ: bấm chọn một lý do rồi mới lưu được. Xem lại ở Báo cáo > **Vì sao mất khách**.
- Khách từ chối liên hệ: dừng mọi lịch chăm sóc và nhớ số để không thêm lại. Đơn đang giao vẫn giao nốt. Chỉ quản lý mở lại được và phải ghi lý do.
- Da đầu viêm, có dấu hiệu cần khám hoặc đang có sự cố: không cho tạo đơn.
- Báo kích ứng: tạm dừng lịch, chuyển quản lý xử lý.
- Không nghe máy nhiều ngày liền: tự giãn ngày gọi, nhắc thử kênh khác.
- Giá chưa được quản lý duyệt: sale chưa tạo đơn được. Đổi giá thì phải duyệt lại.
- Sale giảm quá mức cho phép: gửi quản lý duyệt ngay trong phần mềm.

## Dữ liệu
- Nằm trong `du-lieu/crm.db`. Tự sao lưu vào `du-lieu/sao-luu` trong lúc phần mềm mở: bản mỗi ngày (giữ 14) và bản mỗi tuần (giữ 8), nén sẵn đuôi `.db.xz`. `KHOI-PHUC.bat` đọc được cả bản nén và bản cũ chưa nén. Thỉnh thoảng chép thư mục này ra USB hoặc ổ khác, vì hỏng ổ cứng là mất cả bản sao.
- Khôi phục: tắt CRM, bấm đúp **KHOI-PHUC.bat**, chọn bản cần lấy lại.

## Kiểm tra kỹ thuật
Gắn thêm việc cho CRM làm thay: xem `TU-LAM.md`.

`python kiem_tra.py` chạy toàn bộ kiểm tra trên dữ liệu tạm (khoảng nửa phút), không đụng dữ liệu thật. Chạy riêng một nhóm: `python kiem_tra.py don`. Lỗi lúc chạy ghi ở `du-lieu/loi.log`.
