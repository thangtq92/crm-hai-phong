---
ten: Đọc quảng cáo tới từng mã hàng
hoi: Mã nào, trang nào đang ra tiền, chỗ nào đang đốt tiền?
tom: Xem bốn số lớn, tìm tiền lãng phí, rồi đi từ chiến dịch vào từng mã hàng.
ai: marketing, quanly, giam_doc
man: ads-pos, phan-tich
tep: du_an/msmile/web/js/phan-tich.js, du_an/msmile/api_phan_tich.py, du_an/msmile/ads_that.py
tiep: tang-tat-len-camp, vi-sao-so-khac-nhau, noi-pos-cake
---
Số đơn Facebook báo thường khác số đơn thật. Hai màn này ghép tiền quảng cáo với đơn thật, để bạn biết mã hàng, trang và tài khoản nào đang có lãi.

Màn này chỉ hiện ở dự án có bật phần quảng cáo theo mã hàng. Hai màn dùng chung một nguồn: đơn lấy từ POS Cake, tiền chi lấy từ Facebook. Đơn hủy, đơn hoàn đã trừ ra, đơn chờ xác nhận chưa cộng.

- **Ads từ POS, Facebook**: có thêm phần nối Facebook và nút lấy số mới.
- **Phân tích Ads**: chỉ để xem. Những ngày trước khi nối Facebook vẫn xem được, theo số đã nạp từ bảng cũ.

## Bước 1: Nhìn bốn số lớn

:::hinh mkt-ads-pos Chọn khoảng ngày trước, rồi đọc từ trên xuống
nguon | Nguồn số | Xem đã nối chưa, lấy số lúc nào. Bấm [[Đồng bộ ngay]] khi cần số mới.
ky | Khoảng ngày | Nên xem 3 hoặc 7 ngày. Số hôm nay còn đang về.
loc | [[Thêm lọc]] | Lọc nhanh camp nên tắt, nên tăng tiền, hoặc cần xem lại khâu tư vấn.
roas | [[ROAS thật]] | Tiền bán được từ đơn thật trên mỗi đồng quảng cáo.
hh | [[Hoa hồng ước tính]] | Phần còn lại sau khi trừ tiền ads, theo tỷ lệ hoàn điền ở Dashboard. Số âm là đang lỗ.
muc | Bốn mục bên dưới | [[Tổng quan]], [[Lãng phí]], [[Cần xem]], [[Chi tiết]]. Mỗi lần chỉ mở một mục cho dễ đọc.
:::

Bấm vào một số lớn để mở phần chi tiết phía sau số đó. Phần [[Facebook báo so với thực tế]] trong mục Tổng quan cho thấy hai bên lệch nhau bao nhiêu.

Mục [[Lãng phí]] gom tiền đã chi cho camp không ra đơn. Chưa có đơn hôm nay chưa hẳn là phí, xem thêm vài ngày.

## Bước 2: Đi vào từng camp, từng mã

:::hinh mkt-ads-bang Đổi cách xem để tìm đúng chỗ ra tiền
canh | Mục [[Cần xem]] | Có phần [[Trước khi tắt camp, xem đã]], nhắc những camp dễ bị tắt nhầm. Đọc phần này trước khi tắt.
cap | Cách xem | Theo chiến dịch, nhóm quảng cáo, mã hàng, Page, tài khoản hoặc từng ngày.
muc | Lọc nhanh | Nằm ngay trên đầu bảng. Bấm Yếu để chỉ còn camp cần xử lý.
cot | [[Đánh giá]] | CRM xếp theo mức đội đã đặt. Quản lý sửa mức này ở phần [[Ngưỡng đánh giá]].
ten | Tên camp | Bấm để xem các nhóm và quảng cáo bên trong.
sao | Ngôi sao | Gắn để theo dõi. Dòng có sao luôn nằm trên cùng, cả đội cùng thấy.
:::

:::vi-du
Xem theo mã hàng, 7 ngày: mã 01 chi 6 triệu, ROAS 6. Mã 03 chi 4 triệu, ROAS 3,6. Tiền tuần sau nên dồn thêm cho mã 01. Mã 03 bấm vào để tìm camp yếu.
:::

## Đọc đúng, tránh tắt nhầm

- Nhìn dòng chữ dưới tên màn để biết số đã đủ tới ngày nào.
- So cột 3 ngày với cột 7 ngày. Đang giảm thì theo dõi sát, đừng vội tăng tiền.
- Nhiều tin nhắn mà không có đơn: xem lại khâu tư vấn trước khi đổ lỗi cho quảng cáo.
- Đơn không ghi quảng cáo nào thì nằm ở phần Tự nhiên, Zalo. Phần này lớn bất thường thì kiểm lại cách tạo đơn.

:::luu-y
Hai màn cùng ngày phải ra cùng một số. Thấy khác nhau thì xem hai màn có đang lọc giống nhau không, rồi báo quản lý.
:::
:::do
Bạn nói được trong một phút: mã nào nên thêm tiền, camp nào cần xem lại, và số đang đủ tới ngày nào.
:::
