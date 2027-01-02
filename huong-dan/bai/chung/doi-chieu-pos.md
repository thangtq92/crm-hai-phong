---
ten: So số giữa POS Cake và CRM, tìm đúng đơn lệch
hoi: Vì sao số ở POS Cake và CRM khác nhau?
tom: Màn Đối chiếu chỉ ra đúng đơn nào lệch, lệch chỗ nào. Màn Đồng bộ cho biết đơn nào chưa sang được và nên làm gì.
ai: quanly, giam_doc
man: pos-doi-chieu, dong-bo
tep: loi/web/js/pos-doi-chieu.js, loi/web/js/pos-dc-don.js, loi/crm/api_pos_doi_chieu.py, loi/crm/nguon/dc_so.py, loi/crm/nguon/dc_vi_sao.py, loi/crm/nguon/dc_theo.py, loi/web/js/dong-bo.js, loi/crm/api_day.py, loi/crm/nguon/pk_dua.py, loi/web/js/di-don.js, loi/web/js/ket-noi.js, loi/web/js/pos-ban.js
tiep: noi-pos-cake, vi-sao-so-khac-nhau, ton-kho-dut-hang
---
Hai nơi ra hai số doanh thu thì không ai dám quyết. Thay vì ngồi dò từng dòng, để CRM so từng đơn và chỉ ra đúng đơn cần sửa.

Hai màn dưới đây chỉ dùng được khi dự án đã nối POS Cake.

## Màn Đối chiếu POS: hai bên có khớp không

:::hinh kho-doi-chieu Nhìn câu kết luận trước, rồi mới tới bảng
ky | Khoảng ngày | Mỗi lần xem được tối đa {{loi/crm/api_pos_doi_chieu.py:TOI_DA}} ngày.
kl | Câu kết luận | Xanh là khớp. Đỏ là có đơn lệch, kèm số đơn chưa ai xử lý.
tong | [[Tổng hai bên]] | Số đơn, tiền, phí giao, số món của POS Cake và CRM đặt cạnh nhau. Dấu trừ là CRM ít hơn.
cau | [[Vì sao tổng tiền chênh]] | Mỗi nguyên nhân một dòng, cộng lại đúng bằng phần chênh.
dai | 30 ngày gần nhất | Ô đỏ là ngày còn đơn lệch. Bấm để xem ngày đó.
doc | [[Đọc lại]] | Bấm sau khi đã sửa để so lại từ đầu.
:::

Kéo xuống phần [[Đơn lệch]] để xem từng đơn:

:::hinh kho-don-lech Từng đơn lệch và lệch chỗ nào
loai | Loại lệch | Bấm để xem riêng một loại.
thieu | [[Thiếu ở CRM]] | Đơn có ở POS Cake mà CRM chưa có.
khac | Ô tô vàng | Đúng chỗ hai bên khác nhau: tiền, trạng thái, số món hoặc mã vận đơn.
xl | [[Xử lý]] | [[Chưa xử lý]], [[Đang xử lý]] kèm tên người, hoặc [[Chấp nhận lệch]].
:::

Bấm vào một đơn để mở chi tiết:

:::hinh kho-mot-don Một đơn lệch, đọc từ trên xuống
o | [[Lệch ở đâu]] | Nói thẳng mục nào khác, khác bao nhiêu.
vi | [[Vì sao]] | Chỗ nào CRM chỉ đoán thì ghi rõ [[Phỏng đoán]].
lam | [[Nên làm gì]] | Từng bước, kèm nút bấm ngay.
khac | [[Chỗ khác nhau]] | Hai cột đặt cạnh nhau, tô vàng phần khác.
kiem | [[Kiểm lại đơn này]] | Đọc lại đúng một đơn, không phải chờ cả khoảng ngày.
nhan | [[Nhận xử lý]] | Để người khác biết bạn đang lo đơn này.
:::

Lệch có lý do thì bấm [[Chấp nhận lệch]] và ghi lý do. Số đổi khác đi thì đơn tự mở lại. Hai bên đã khớp thì đơn tự đóng, không cần bấm gì.

:::luu-y
CRM chưa so tên, số điện thoại, địa chỉ người nhận, ghi chú, đơn vị vận chuyển và cửa hàng. Bấm [[Xem từng mục]] ở câu kết luận để biết những mục nào đã so.
:::

### Vì sao ba bảng so với POS Cake ra ba số

Mỗi bảng đếm một thứ. Cần biết đơn nào lệch thì dùng màn Đối chiếu POS.

| Bảng | Đếm đơn nào | Tiền gồm gì |
|---|---|---|
| Màn Đối chiếu POS | Mọi đơn, gồm cả đơn hủy, đơn hoàn | Tổng tiền đơn, gồm phí giao, không tính đơn hủy, đơn hoàn |
| Màn Kết nối, tab Đối chiếu | Đơn không hủy, không hoàn, gồm cả đơn chưa xác nhận | Tổng tiền đơn, gồm phí giao |
| Báo cáo Nguồn bán, khối So với thống kê POS Cake | Đơn đã xác nhận, không hủy, không hoàn | Tiền hàng sau giảm giá, chưa gồm phí giao |

## Đọc tab Nguồn bán

Báo cáo, tab Nguồn bán cho biết đơn đến từ cửa hàng nào, trang nào, quảng cáo nào. Người xem được tab Hiệu quả thì xem được tab này.

:::hinh bc-nguon-ban Từ tổng doanh số tới từng nguồn đơn
cu | [[Tính cả đơn trước lúc nối]] | Bật lên thì gồm cả đơn cũ. Đơn cũ có thể thiếu nguồn.
ds | [[Doanh số lên đơn]] | Tiền của đơn đã lên, kể cả đơn chưa giao. Không tính đơn hủy, đơn hoàn.
giao | [[Đã giao thành công]] | Phần đã tới tay khách.
bo | [[Hủy trên đơn lên]], [[Hoàn trên đơn lên]] | Phần mất đi, tính trên số đơn đã lên.
chieu | [[Đơn đến từ đâu]] | Đổi giữa cửa hàng, trang, nguồn, chiến dịch, quảng cáo, bài viết, người làm quảng cáo.
xep | Cách xếp | Mặc định doanh số cao đứng trước.
:::

Kéo xuống có khối [[Chi quảng cáo]] và khối [[So với thống kê POS Cake]]. Dự án chưa nối POS Cake thì chưa biết đơn đến từ trang hay quảng cáo nào.

## Lệch kiểu nào thì làm gì

| Lệch | Làm gì |
|---|---|
| [[Thiếu ở CRM]] | Mở đơn, bấm [[Lấy đơn thiếu về]]. Chờ vài phút rồi bấm [[Kiểm lại đơn này]] |
| [[Thiếu ở POS]] | Tìm mã đơn ở POS Cake, xem cả đơn đã xóa. Khách bỏ thì hủy đơn ở CRM, khách vẫn mua thì lên lại |
| [[Chưa sang POS]] | Sửa chỗ POS Cake báo, rồi bấm [[Gửi lại sang POS]] |
| [[Khác tiền]], [[Khác món hàng]] | Hỏi người lên đơn xem bên nào đúng. POS Cake đúng thì mở đơn, bấm [[Lấy lại từ POS]]. CRM đúng thì bấm [[So hai bên]] để ghi sang POS Cake |
| [[Khác trạng thái]], [[Khác mã vận đơn]] | Thường POS Cake mới hơn vì nhận tin từ hãng. Mở đơn, bấm [[Lấy lại từ POS]] |
| [[Đang chờ đồng bộ]] | Chưa cần làm gì, đơn vừa đổi. Vài phút sau bấm [[Đọc lại]] |
| [[Khác nhưng đúng luật]], [[Đơn cũ giữ số CRM]], [[Khác thông tin phụ]] | Không phải làm gì, CRM để riêng và không tính là lệch |

:::luu-y
Lấy lại từ POS là bỏ số đang có trong CRM của đơn đó. Xem kỹ hai cột trước khi bấm.
:::

## Tìm nguyên nhân từ một con số

- Bấm một dòng ở [[Tổng hai bên]] để xem đúng các đơn tạo nên số đó.
- Bấm một dòng ở [[Vì sao tổng tiền chênh]] để xem các đơn gây ra phần chênh đó.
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

## Cột Đẩy đơn ở màn Đơn hàng

Không cần mở Đồng bộ POS vẫn biết từng đơn đã sang chưa: xem cột [[Đẩy đơn]], cạnh cột Sale chốt. Trên điện thoại, tình trạng nằm ở dòng tin của thẻ đơn.

| Tình trạng | Bạn làm gì |
|---|---|
| [[Chưa đẩy]] | Đơn chỉ có trong CRM. Bấm [[Đẩy đơn]] |
| [[Đang đẩy]] | Chờ ít giây, bảng tự đổi |
| Đã sang POS Cake, hoặc Có ở POS Cake | Không phải làm gì, dưới đó là mã đơn ở POS Cake |
| [[Lỗi đẩy đơn]] | Đọc lý do ngay bên dưới, sửa rồi bấm [[Gửi lại]] |
| [[Chỉ có ở CRM]] | Đơn không còn chờ giao, đã có mã vận đơn, hoặc là đơn đổi. Không đẩy được nữa |

Đẩy nhiều đơn một lần: tích các đơn, bấm [[Khác]], chọn Đẩy sang POS Cake. Mỗi lượt tối đa 20 đơn. Đơn lên quá {{loi/crm/nguon/pk_dua.py:CU_NHAT}} ngày thì không đẩy được, khách còn lấy thì lên đơn mới.

Đơn đổi hàng ban đầu vẫn lên ở POS Cake. Dự án có đổi hàng muốn lên ở CRM thì Chủ hệ thống mở nút ba chấm cạnh chiều đẩy đi ở màn Đồng bộ POS, chọn [[Đẩy cả đơn đổi hàng]]. Bật rồi thì đừng lên lại đơn đó ở POS Cake, sẽ bị trùng.

## Để Đã xác nhận ở hai bên đi cùng nhau

Phần này tắt sẵn. Khi tắt, ghi kết quả gọi ở CRM không đổi gì ở POS Cake. Muốn dùng thì Chủ hệ thống, hoặc người được Chủ cấp quyền, mở nút ba chấm cạnh chiều đẩy đi ở màn Đồng bộ POS, chọn [[Đồng bộ Đã xác nhận]]. Nên thử một đơn trước.

- Ghi kết quả gọi Đã xác nhận ở CRM: đơn ở POS Cake sang bước Đã xác nhận.
- Xác nhận đơn ở POS Cake: kết quả gọi ở CRM tự thành Đã xác nhận, lịch sử ghi rõ là theo POS Cake.
- Không nghe máy, Hẹn gọi lại, Khách báo hủy, hoặc bỏ kết quả: chỉ nằm trong CRM, không kéo đơn ở POS Cake lùi lại.
- Chỉ tính từ lúc bật, đơn cũ đứng yên. Tắt kết nối rồi bật lại cũng tính lại từ lúc đó: đơn xác nhận ở POS Cake trong lúc tắt thì phải ghi kết quả gọi ở CRM.
- Dự án đếm riêng đơn chờ xác nhận thì đơn vừa xác nhận được cộng vào doanh thu, dù bấm ở bên nào. Xem [Đơn nào được tính vào doanh thu](vi-sao-so-khac-nhau).

Dưới kết quả gọi, trên điện thoại là dưới tên sản phẩm, có thể hiện:

| Hiện gì | Bạn làm gì |
|---|---|
| Đang báo POS Cake | Chờ ít giây. Điện thoại không hiện dòng này ở danh sách |
| POS Cake chưa đổi | Đọc lý do ngay bên dưới. Đơn đang lỗi đẩy thì sửa lỗi đó trước, CRM tự báo tiếp |
| POS Cake chưa đổi, lý do nói đơn vừa được sửa hoặc tổng tiền đổi | Mở nút ba chấm của đơn, chọn So với POS Cake rồi chọn bản đúng |
| Kho có thể vẫn gửi | Khách đã hủy ở CRM mà POS Cake vẫn ghi Đã xác nhận. Vào POS Cake hủy hoặc giữ đơn lại, CRM không tự hủy giúp |

Muốn dừng thì vào lại chỗ cũ, chọn [[Thôi đồng bộ Đã xác nhận]]. CRM hỏi lại và nói còn bao nhiêu đơn chưa gửi được sẽ bị bỏ. Lệnh đã gửi sang POS Cake thì không rút lại. Tắt chiều đẩy đi cũng bỏ các đơn đó. Bật lại thì CRM không tự gửi, phải ghi lại Đã xác nhận hoặc xác nhận ở POS Cake.

## Khi dự án chưa bật đẩy

Dự án chưa bật đẩy thì cột vẫn hiện tình trạng. Người có quyền bật bấm vào nút thì CRM mở hộp bật ngay tại chỗ: chọn kho, xác nhận khóa là xong. Người có quyền dữ liệu nhưng không có quyền bật kết nối thì được dẫn tới màn Đồng bộ POS.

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
