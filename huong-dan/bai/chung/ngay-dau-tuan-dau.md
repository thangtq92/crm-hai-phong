---
ten: Ngày đầu và tuần đầu dùng CRM
hoi: Công ty vừa mở CRM thì làm gì trước, sau một tuần xem gì?
tom: Dashboard của chủ công ty có sẵn năm việc ngày đầu, làm xong việc nào thì việc đó tự đánh dấu. Từ ngày thứ 7 có trang kết quả tuần đầu.
ai: quanly
man: tuan-dau
tep: loi/web/js/ngay-dau.js, loi/web/js/dashboard.js, loi/crm/ngay_dau.py, loi/crm/tuan_dau.py, loi/crm/api_ngay_dau.py
tiep: nap-du-lieu-cu, len-don-dung, doc-so-moi-sang
---
Phần này chỉ hiện cho chủ công ty thuê phần mềm, ở dự án bán hàng. Nhân viên không thấy.

## Năm việc ngày đầu

:::hinh nd-nam-viec Làm từ trên xuống, chạm vào việc nào là sang đúng màn đó
nguoi | [[Thêm người]] | Mở màn Tài khoản để tạo tài khoản cho nhân viên.
khach | [[Nạp khách cũ]] | Mở hộp Nhập khách, chọn tệp Excel hoặc Google Sheet.
hang | [[Thêm sản phẩm]] | Mở màn Sản phẩm, bấm Thêm, điền tên, giá rồi bật Giá đã duyệt.
don | [[Lên đơn đầu tiên]] | Mở hộp Lên đơn.
viec | [[Xem việc hôm nay]] | Mở danh sách khách cần gọi trong ngày.
an | Dấu đóng | Ẩn danh sách. Bấm [[Hiện lại]] ngay sau đó nếu lỡ tay.
:::

1. Thêm người trước, để lúc nạp khách chia được luôn cho nhân viên.
2. Nạp khách cũ. Ít khách thì gõ tay cũng được, đủ {{loi/crm/ngay_dau.py:TAY}} khách là tính xong.
3. Thêm sản phẩm và duyệt giá, rồi lên một đơn thật. Hàng chưa duyệt giá thì nhân viên chưa lên đơn được, nên danh sách ghi [[Đã có hàng, còn chờ duyệt giá]] và chưa tính là xong.
4. Mở Việc hôm nay để xem ai cần gọi.

Không có nút tự đánh dấu. CRM nhìn vào dữ liệu thật của công ty, việc nào có rồi thì chuyển lên dòng [[Đã xong]]. Đủ năm việc thì danh sách tự ẩn. Không làm theo thứ tự cũng được, và danh sách không chặn bạn làm việc khác.

:::luu-y
Dữ liệu mẫu không tính. Đơn cũ nạp từ tệp cũng không tính là đơn đầu tiên. Việc hôm nay chỉ được đánh dấu khi công ty đã có ít nhất một khách thật.
:::

## Sau bảy ngày xem kết quả

Từ ngày thứ {{loi/crm/ngay_dau.py:TUAN}}, Dashboard có nút [[Xem tuần đầu]]. Ngày thứ nhất là ngày dự án được tạo. Lúc này danh sách năm việc thu lại một dòng, bấm mũi tên để mở ra.

| Con số | Nghĩa là gì |
|---|---|
| [[Khách đã được gọi]] | Khách vào trong bảy ngày đầu đã có ít nhất một lần gọi, nhắn |
| [[Đơn đã lên]] | Đơn bán trong bảy ngày đó, không tính đơn hủy, hoàn |
| [[Khách chưa ai gọi]] | Khách vào trong bảy ngày đó mà tới giờ chưa ai gọi, nhắn |

Các số này lấy từ màn Báo cáo. Bấm [[Mở Báo cáo đúng tuần này]] để đối chiếu. Chưa có khách, chưa có đơn thì trang ghi [[Chưa có số]].

Phần [[Khách còn chưa ai gọi]] xếp người [[Chưa có lịch hẹn]] lên đầu, vì không ai được nhắc gọi họ. Bấm vào một khách để mở hồ sơ rồi đặt việc.

Qua ngày thứ {{loi/crm/ngay_dau.py:THOI_NHAC}}, Dashboard thôi hiện cả năm việc lẫn lời mời xem tuần đầu.
