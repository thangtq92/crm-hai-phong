---
ten: So số giữa POS Cake và CRM, tìm đúng đơn lệch
hoi: Vì sao số ở POS Cake và CRM khác nhau?
tom: Màn Đối chiếu chỉ ra đúng đơn nào lệch, lệch chỗ nào. Màn Đồng bộ cho biết đơn nào chưa sang được và nên làm gì.
ai: quanly, giam_doc
man: pos-doi-chieu, dong-bo
tep: loi/web/js/pos-doi-chieu.js, loi/web/js/pos-dc-don.js, loi/crm/api_pos_doi_chieu.py, loi/web/js/dong-bo.js, loi/crm/api_day.py, loi/web/js/ket-noi.js
tiep: noi-pos-cake, vi-sao-so-khac-nhau, ton-kho-dut-hang
---
Hai nơi ra hai số doanh thu thì không ai dám quyết. Thay vì ngồi dò từng dòng, để CRM so từng đơn và chỉ ra đúng đơn cần sửa.

Hai màn dưới đây chỉ dùng được khi dự án đã nối POS Cake.

## Màn Đối chiếu POS: hai bên có khớp không

:::hinh kho-doi-chieu Nhìn câu kết luận trước, rồi mới tới bảng
ky | Khoảng ngày | Mỗi lần xem được tối đa {{loi/crm/api_pos_doi_chieu.py:TOI_DA}} ngày.
kl | Câu kết luận | Xanh là khớp. Đỏ là có đơn lệch, kèm số đơn.
tong | [[Tổng hai bên]] | Số đơn, tiền, phí giao, số món của POS Cake và CRM đặt cạnh nhau.
lech | [[Chênh lệch]] | Dấu trừ là CRM ít hơn POS Cake.
doc | [[Đọc lại]] | Bấm sau khi đã sửa để so lại từ đầu.
:::

Kéo xuống phần [[Đơn lệch]] để xem từng đơn:

:::hinh kho-don-lech Từng đơn lệch và lệch chỗ nào
loai | Loại lệch | Bấm để xem riêng một loại.
thieu | [[Thiếu ở CRM]] | Đơn có ở POS Cake mà CRM chưa có.
khac | Ô tô vàng | Đúng chỗ hai bên khác nhau: tiền, trạng thái, số món hoặc mã vận đơn.
:::

Bấm vào một đơn để mở chi tiết. CRM nói thẳng [[Lệch ở đâu]], [[Vì sao]] và [[Nên làm gì]], kèm nút bấm ngay. Chỗ nào CRM chỉ đoán thì ghi rõ [[Phỏng đoán]].

- [[Kiểm lại đơn này]]: đọc lại đúng một đơn, không phải chờ đọc cả khoảng ngày.
- [[Nhận xử lý]]: để người khác biết bạn đang lo đơn này.
- [[Chấp nhận lệch]]: dùng khi lệch có lý do. Phải ghi lý do. Số đổi khác đi thì đơn tự mở lại.

Hai bên đã khớp thì đơn tự đóng, không cần bấm gì.

## Lệch kiểu nào thì làm gì

| Lệch | Làm gì |
|---|---|
| [[Thiếu ở CRM]] | Mở màn Kết nối, bấm nút ba chấm, chọn [[Đối chiếu lại 7 ngày]] |
| [[Thiếu ở POS]], [[Chưa sang POS]] | Mở màn Đồng bộ POS, xem đơn đó vướng gì |
| [[Khác tiền]], [[Khác món hàng]] | Hỏi người lên đơn xem bên nào đúng. POS Cake đúng thì mở đơn, bấm [[Lấy lại từ POS]] |
| [[Khác trạng thái]], [[Khác mã vận đơn]] | Thường POS Cake mới hơn vì nhận tin từ hãng. Mở đơn, bấm [[Lấy lại từ POS]] |
| [[Đang chờ đồng bộ]] | Chưa cần làm gì, đơn vừa đổi. Vài phút sau bấm [[Đọc lại]] |

:::luu-y
Lấy lại từ POS là bỏ số đang có trong CRM của đơn đó. Xem kỹ hai cột trước khi bấm.
:::

## Tìm nguyên nhân từ một con số

- Bấm một dòng ở [[Tổng hai bên]] để xem đúng các đơn tạo nên số đó.
- [[Vì sao tổng tiền chênh]]: mỗi nguyên nhân một dòng, cộng lại đúng bằng phần chênh.
- [[Lệch ở mục nào]]: bấm một mục để lọc. CRM so từng món, nên khác size mà cùng tổng số món vẫn bắt được.
- [[Số bán theo mã hàng]]: xem mã nào bán ra khác nhau, dễ làm lệch tồn kho.

Mỗi đêm CRM tự so lại 7 ngày gần nhất. Đơn lệch quá {{loi/crm/nguon/dc_theo.py:LAU}} ngày chưa xử lý xong thì chuông báo, mỗi ngày nhiều nhất một tin.

Ngày ở màn này tính theo lúc đơn lên ở POS Cake. Tổng tiền không gồm đơn hủy và đơn hoàn. Vì vậy số có thể khác một báo cáo tính theo ngày giao.

## Màn Đồng bộ POS: đơn có sang được không

Màn này chỉ hiện ở dự án có bật chiều đẩy đơn từ CRM sang POS Cake. Lấy về và đẩy đi là hai chiều riêng, tắt chiều này không ảnh hưởng chiều kia.

:::hinh kho-dong-bo Hai chiều và các đơn chưa sang được
ve | [[Lấy về ngay]] | Bình thường tự chạy. Bấm khi cần thấy đơn mới liền.
day | Đẩy ngay | Gửi mọi đơn đang chờ và đơn lần trước chưa sang được.
loi | Số đơn lỗi | Bấm vào để tới danh sách bên dưới.
tab | [[Cần xử lý]] | Làm hết tab này mỗi ngày.
nen | [[Nên làm:]] | CRM ghi sẵn lý do và việc cần làm cho từng đơn.
gui | [[Gửi lại]] | Bấm sau khi đã sửa. CRM tra POS Cake trước nên không sinh đơn trùng.
:::

## Khi CRM hỏi có phải cùng một đơn không

Có lúc POS Cake đã có một đơn trông giống hệt. CRM dừng lại để khách không bị giao hai lần.

1. Bấm [[So hai bên]], xem từng ô: khách, món, tiền.
2. Cùng một đơn: chọn [[Giữ bản POS Cake]].
3. Khách mua hai lần thật: bấm [[Là đơn khác, gửi tiếp]].

:::vi-du
Chị Lan đặt một áo buổi sáng, chiều đặt thêm một áo y hệt cho em gái. CRM hỏi lại. Bạn xem thấy địa chỉ khác nhau nên bấm [[Là đơn khác, gửi tiếp]].
:::

:::quan-ly
Cuối ngày mở Đồng bộ POS làm hết tab Cần xử lý, rồi mở Đối chiếu POS xem hôm nay. Làm đều mỗi ngày thì cuối tháng không phải dò lại.
:::

:::do
Màn Đối chiếu POS báo khớp cho ngày hôm qua.
:::
