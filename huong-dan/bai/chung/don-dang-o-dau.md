---
ten: Theo đơn từ lúc gửi tới khi nhận
hoi: Đơn đang ở đâu, đơn nào cần gọi khách ngay?
tom: Mỗi đơn nằm đúng một trong mười mục xếp theo đường đi. Xem mục Kiện vấn đề trước, vì gọi kịp thì cứu được đơn.
ai: sale, cskh, truong_nhom
man: don
tep: du_an/msmile/web/js/chung-ms.js, loi/crm/muc_don.py, loi/web/js/don.js, loi/web/js/don-loc-ma.js, loi/web/js/don-no.js, loi/crm/don_no.py, loi/crm/don_so.py, loi/crm/don_pos.py, loi/crm/api_xuat.py, loi/web/js/xuat.js, loi/crm/dau_vet.py, loi/crm/bc_hang_tinh.py, loi/crm/bc_de_xuat.py, loi/crm/bc_tuy_chinh.py, loi/web/js/bc-hang-tinh.js, loi/web/js/bc-tuy-chinh.js, loi/crm/nguon/pancake.py, loi/crm/quyen.py, loi/crm/api_don_loat.py, loi/crm/api_don.py
tiep: so-hay-hoan, xu-ly-don-hoan, khach-mua-mot-lan
---
Khi đơn giao trục trặc, gọi khách sớm thường vẫn cứu được. Chờ hàng quay về rồi thì đã muộn.

## Nhìn chỗ nào trước

Màn Đơn hàng cho biết mọi đơn đang ở đâu và đơn nào cần bạn làm gì. Mở ra là thấy đơn của hôm nay.

:::hinh don-ds Màn Đơn hàng
nhac | Hàng nút việc cần làm | Nhìn chỗ này trước. Số bên cạnh là số đơn đang chờ bạn, bấm vào là lọc ra đúng các đơn đó.
chang | Các mục theo đường đi | Bấm một mục để xem riêng đơn ở mục đó, tính trên mọi ngày đang chọn.
ky | Khoảng ngày | Đang xem hôm nay thì đơn tuần trước không hiện. Chọn mọi ngày khi cần tìm đơn cũ.
tim | Ô tìm | Gõ tên, số điện thoại hoặc mã đơn.
len | [[Lên đơn]] | Tạo đơn mới.
:::

Nhân viên thấy danh sách đơn của khách mình phụ trách, còn tổng tiền, biểu đồ theo ngày và nút [[Cần thu]] chỉ tính đơn chính mình bán. Khách đã chuyển cho người khác thì đơn đó không mở được nữa. Bấm Cần thu, CRM ghi rõ có mấy đơn bạn bán nay do người khác phụ trách, để hai số khớp nhau.

Dự án tính theo kỳ từ ngày 15 tới ngày 14 tháng sau thì bảng chọn ngày có thêm mốc Kỳ này và Kỳ trước, ghi rõ kỳ số mấy. Kỳ này tính tới hôm nay, nút ngày vẫn ghi đủ ngày đầu và ngày cuối của kỳ. Mốc này có ở mọi màn có nút chọn ngày.

Trên các mục có hình cho thấy đơn chưa xong đang dồn ở chặng nào, bao nhiêu đơn trễ. Không cần thì bấm nút Ẩn biểu đồ, muốn xem lại thì bấm lại nút đó.

Dự án nối POS Cake thì bảng đơn có cột [[Tỷ lệ hoàn]] giữa Nguồn và Thu COD, cho biết khách này từng nhận hay hoàn hàng, theo số của POS Cake. Dấu gạch ngang là POS Cake chưa ghi đơn nào. Rê chuột vào để xem số đơn thành công và số đơn hoàn. Cuộn xuống thì tiêu đề bảng vẫn đứng yên.

POS Cake không có ngày hẹn giao. Đơn lấy từ POS Cake mà chưa ai sửa ngày thì CRM hẹn tạm bằng ngày tạo đơn cộng {{loi/crm/nguon/pancake.py:HEN_GIAO}} ngày và ghi (ước tính). Số đơn trễ hẹn ở dự án nối POS Cake vì vậy cũng ghi (ước tính).

## Đơn này còn thu bao nhiêu

Xem cột [[Thu COD]], đó là số tiền còn phải thu khi giao.
- Khách đã chuyển khoản hết: ghi [[Đã CK đủ]], không thu gì thêm.
- Khách cọc trước: số lớn là tiền còn thu sau khi trừ cọc, dòng dưới ghi đã cọc bao nhiêu.
- Ghi [[Chưa rõ]] là CRM chưa có số tiền. Hỏi lại trước khi báo khách, đừng hiểu là không phải thu.
- Dòng nhỏ ghi Tổng là tiền cả đơn, chỉ hiện khi khác số phải thu. Bấm chữ Thu COD ở đầu cột để xếp đơn theo số phải thu.

## Đổi bước của đơn

Đơn đi theo thứ tự Chờ giao, Đang giao, Giao thành công. Bấm nút việc nên làm trên dòng, hoặc nút ba chấm để chọn bước khác.

- Hủy hoặc hoàn thì phải ghi lý do. Đơn đã hủy, đã hoàn thì không ghi thu tiền được.
- Bấm nhầm thì người có quyền [[Sửa đơn đã xong]] đưa đơn lùi lại từng bước, có ghi lý do. Bỏ ghi nhận đã thu tiền cũng cần quyền này.
- Đơn của POS Cake thì bước giao hàng do POS Cake quyết, CRM tự cập nhật theo.

Muốn gửi hàng cho hãng ngay trên CRM thì xem [Gửi đơn cho hãng vận chuyển](gui-don-hang-van-chuyen).

## Sửa đơn đã lên

Khách đổi size, đổi địa chỉ thì không cần hủy đơn. Mở nút ba chấm của đơn, chọn [[Sửa đơn]].

:::hinh don-sua Sửa đơn còn chờ giao
dc | Người nhận, địa chỉ | Sửa được tới khi đơn giao xong.
gia | Giá và số lượng | Chỉ sửa khi đơn còn chờ giao.
tt | Cách thanh toán | Đã ghi thu tiền thì bỏ ghi thu trước.
mon | Món trong đơn | Đổi màu, size hoặc thêm món.
tong | Tổng tiền mới | CRM tính lại. Đọc lại con số này cho khách nghe.
luu | [[Lưu đơn]] | Lịch sử ghi rõ ai sửa gì.
:::

| Đơn đang ở | Nút trong ba chấm | Sửa được gì |
|---|---|---|
| Chờ giao, chưa có mã vận đơn | [[Sửa đơn]] | Món, giá, phí, cách trả tiền, người nhận, ngày hẹn, ghi chú |
| Đang giao | [[Sửa thông tin giao]] | Người nhận, địa chỉ, ngày hẹn, ghi chú |
| Giao thành công | [[Sửa ngày nhận]] | Chỉ ngày khách nhận, cần quyền [[Sửa đơn đã xong]] |

Đơn đổi hàng và đơn cũ nạp vào thì không sửa món và tiền ở đây. Ở dự án nối POS Cake, hai dòng cuối bảng do POS Cake quyết nên không có nút. Đơn đã có mã vận đơn thì hủy vận đơn ở POS Cake trước rồi mới sửa. Đơn lấy từ POS Cake mà dự án chưa bật đẩy đơn thì sửa ở POS Cake.

Muốn xem mọi đơn còn phải thu thì bấm nút [[Cần thu]]. Dự án đếm riêng đơn chờ xác nhận có thêm nút [[Chờ xác nhận chuyển khoản]] khi có đơn như vậy. Xem [Cần thu gồm những đơn nào](vi-sao-so-khac-nhau).

## Xử lý nhiều đơn một lần

Tích ô vuông đầu dòng. Thanh nút hiện ngay trên bảng, thay chỗ hàng nút việc cần làm, và đứng yên khi cuộn. Trên điện thoại bấm [[Chọn]] trước, thanh nút nằm ở cuối màn. Xong thì bấm dấu x để bỏ chọn.

:::hinh don-viec-loat Thanh nút hiện khi đã tích đơn
chon | Ô chọn | Tích từng đơn. Xem lại số đơn ở chữ Đã chọn trước khi bấm.
ca | [[Chọn cả trang]] | Tích mọi đơn đang hiện.
gui | [[Gửi vận chuyển]] | Dự án đẩy đơn sang POS Cake thì gửi thẳng cho hãng. Dự án khác thì ghi tên hãng, dán mã vận đơn. Bên cạnh là [[Đã giao]] và [[Đã thu tiền]].
huy | [[Hủy đơn]] | Một lý do dùng chung cho cả lượt.
xoa | [[Xóa đơn tạo nhầm]] | Nằm trong nút [[Khác]], cần quyền [[Xóa khách]].
:::

Mỗi lượt tối đa {{loi/crm/api_don_loat.py:TOI_DA}} đơn. Chỉ xóa được đơn lên ở CRM, còn chờ giao, chưa thu tiền, chưa có mã vận đơn. Đơn đổi hàng, đơn có phiếu duyệt giảm giá thì chỉ hủy được. Làm xong nếu thấy nút [[Hoàn tác]] thì bấm ngay khi lỡ tay.

Dự án lấy đơn từ POS Cake mà chưa bật đẩy đơn thì các nút này chỉ làm được với đơn lên ở CRM. Đơn của POS Cake được bỏ qua, CRM ghi rõ từng số đơn và lý do trước khi bạn xác nhận. Đơn thu hộ đang chờ sang POS Cake thì chưa ghi [[Đã thu tiền]] được, để khách không bị đòi tiền hai lần.

Làm nhiều đơn một lượt xong, CRM nhắc lại các đơn đã bỏ qua kèm lý do, để bạn xử lý tiếp.

## Gọi đúng nhà mạng

Cạnh mọi số điện thoại cần gọi, ở màn nào cũng vậy, có nhãn {{loi/crm/don_xl.py:MANG[viettel]}}, {{loi/crm/don_xl.py:MANG[vina]}}, {{loi/crm/don_xl.py:MANG[mobi]}} hoặc {{loi/crm/don_xl.py:MANG[khac]}}. Nhìn nhãn để cầm đúng sim gọi nội mạng.

Muốn gọi hết khách một mạng rồi mới đổi sim thì chọn mạng đó ở ô [[Tất cả nhà mạng]]. Danh sách chỉ còn đơn của mạng đó.

:::luu-y
CRM đoán mạng theo ba số đầu. Khách đã chuyển mạng mà giữ số thì nhãn vẫn ghi mạng cũ.
:::

## Xem mã nào chốt nhiều, từ Page nào

Ô [[Tất cả nhân viên]], [[Tất cả Page]] nằm ngay trên hàng lọc. Ô [[Tất cả mã SP]] nằm trong nút [[Thêm lọc]]. Số trong ngoặc là số đơn bạn sẽ thấy khi bấm vào. Mỗi ô đếm theo chữ đang tìm, mục đang xem và những ô còn lại đang chọn. Dự án chỉ có một Page hoặc một mã thì ô đó tự ẩn.

:::hinh don-loc-ma Đang lọc đơn của một mã sản phẩm
ma | [[Tất cả mã SP]] | Bấm [[Thêm lọc]] để thấy ô này. Mã nhiều đơn đứng trước. Tích một hay nhiều mã để chỉ xem đơn có các mã đó, hàng tặng kèm không tính.
page | [[Tất cả Page]] | Mở ra là thấy mã đang chọn có bao nhiêu đơn từ mỗi Page.
tt | Hàng ô tình trạng | Mã đang chọn có bao nhiêu đơn chờ gửi, đã nhận, đã hoàn. Bấm một ô để chỉ xem đơn ở tình trạng đó.
sale | [[Tất cả nhân viên]] | Có mọi người đang làm trong dự án, ghi tên và chức vụ, ví dụ Ngọc - Sale. Chọn một người để xem đơn người đó chốt; ai không chốt đơn thì hiện 0 đơn. Mục Tất cả quản lý cuối danh sách gom đơn của cả cấp quản lý. Chỉ người xem được đơn cả nhóm mới có ô này.
bo | Điều kiện đang lọc | Mỗi mã một thẻ, bấm dấu x để bỏ mã đó. Chọn trên bốn mã thì gộp một thẻ.
:::

1. Chọn khoảng ngày cần xem.
2. Bấm [[Thêm lọc]], mở ô [[Tất cả mã SP]], xem các mã đứng đầu rồi tích mã cần xem. Nhiều mã quá thì gõ vào ô [[Tìm mã]].
3. Mở ô [[Tất cả Page]] để biết đơn của mã đó đến từ đâu, rồi nhìn hàng ô tình trạng để biết hoàn nhiều hay ít.

Tích lại lần nữa là bỏ mã đó, bấm [[Bỏ chọn]] là bỏ hết. Chọn nhiều mã thì hiện đơn có ít nhất một mã trong số đó.

Trên điện thoại, bấm nút Lọc cạnh ô tìm để thấy các ô này. Một đơn có hai mã thì được đếm ở cả hai mã.

## Đang nợ khách bao nhiêu hàng

Bấm nút [[Nợ hàng]] ở hàng nút việc cần làm. Ngay trên bảng đơn hiện báo cáo gồm:
- [[Tổng doanh số nợ]]: tổng tiền các đơn đang nợ, kèm số đơn nợ, số món nợ, số mã nợ.
- [[Nợ theo từng mã]]: mỗi mã nợ bao nhiêu món, ở bao nhiêu đơn, bao nhiêu tiền, chia theo màu và size. Mã nợ nhiều đứng trước.

Bấm một mã thì bảng bên dưới chỉ còn các đơn nợ mã đó, bấm lại là bỏ. Báo cáo tính theo khoảng ngày và các ô đang lọc, luôn khớp các đơn trong bảng. Nhân viên thấy đơn nợ của khách mình phụ trách, kể cả đơn người khác bán. Đang xem hôm nay thì bấm [[Xem nợ của mọi ngày]] để thấy hết.

:::luu-y
Nợ hàng được đánh dấu cho cả đơn. Đơn có hai món mà chỉ thiếu một thì báo cáo vẫn đếm cả hai. Cần biết món nào thiếu thì xem ô [[Thiếu gì]] trên đơn.
:::

## Mười mục theo thứ tự

| Mục | Nghĩa là gì | Bạn làm gì |
|---|---|---|
| {{loi/crm/muc_don.py:TEN[cho]}} | Đơn đã lên, hãng chưa lấy hàng | Kiểm và gửi đi |
| {{loi/crm/muc_don.py:TEN[van_chuyen]}} | Hàng đang trên đường | Chưa cần làm gì |
| {{loi/crm/muc_don.py:TEN[giao]}} | Bưu tá đang đi giao | Nhắn khách để ý điện thoại |
| {{loi/crm/muc_don.py:TEN[xong]}} | Khách đã nhận | Hướng dẫn dùng, bắt đầu chăm |
| {{loi/crm/muc_don.py:TEN[van_de]}} | Hãng báo giao chưa được | **Gọi khách ngay** |
| {{loi/crm/muc_don.py:TEN[ve]}} | Hàng đang quay về kho | Hỏi khách lý do |
| {{loi/crm/muc_don.py:TEN[phan]}} | Khách nhận một phần, trả một phần | Kiểm tiền và hàng trả |
| {{loi/crm/muc_don.py:TEN[doi]}} | Khách trả hàng để lấy món khác | Nhập hàng trả, theo dõi đơn đổi gửi đi |
| {{loi/crm/muc_don.py:TEN[hoan]}} | Hàng đã về | Nhập lại kho, ghi lý do |
| {{loi/crm/muc_don.py:TEN[huy]}} | Đơn đã hủy | Xem lại lý do hủy |

Cộng mười mục luôn bằng tổng số đơn, nên không có đơn nào nằm ngoài.

Đơn đổi gửi đi cho khách là một đơn riêng, nằm ở mục theo chặng giao của nó. Đơn đổi bị hủy hay hoàn thì đơn gốc tự rời mục {{loi/crm/muc_don.py:TEN[doi]}}.

## Xuất đơn ra Excel

Nút [[Xuất Excel]] ở đầu màn Đơn hàng (trên điện thoại nằm trong nút Lọc) xuất đúng các đơn đang lọc, mỗi tệp tối đa {{loi/crm/api_xuat.py:TOI_DA_DON}} đơn.

1. Lọc ngày, trạng thái, sale như muốn có trong tệp, rồi bấm [[Xuất Excel]].
2. Tích cột cần lấy. Kéo hoặc bấm mũi tên ở phần Thứ tự cột để xếp lại.
3. Bấm [[Tải tệp .xlsx]]. Lần sau mở ra, CRM nhớ sẵn các cột vừa chọn.

Quản lý bật [[Đặt làm cột mặc định cho cả dự án]] thì ai chưa tự chọn cột sẽ dùng bộ cột đó. Các bảng trong Báo cáo cũng xuất được: bấm nút mũi tên tải ở góc bảng.

Tệp nào tải về cũng có thêm trang [[Nguồn tệp]], ghi [[Người xuất]], lúc nào, bao nhiêu dòng. Trang này nằm riêng nên không ảnh hưởng tới lọc hay cộng số.

Không thấy nút là vai trò của bạn chưa được bật quyền xuất. Với danh sách khách, chỉ Chủ hệ thống bật được.

## Tỉnh nào nên gửi hãng nào

Tab [[Phân tích]] trong Báo cáo trả lời những câu cần ghép nhiều số, như mã nào hay hoàn ở tỉnh nào.

:::hinh bc-phan-tich Chọn một câu hỏi có sẵn, hoặc tự ghép bảng
lam | [[Nên làm gì]] | Việc rút ra từ số, đọc trước khi xem bảng.
bc | Chọn báo cáo | Các báo cáo dựng sẵn.
chinh | [[Tự chỉnh]] | Tự chọn hàng, cột, số cần xem.
bang | Bảng số | Bấm tên cột để xếp lại.
:::

Dự án nối POS Cake và có màn Báo cáo thì vào mục [[Phân tích]], chọn báo cáo [[Hãng nào hợp tỉnh nào]]. Phần đầu so các hãng ở từng tỉnh: tỷ lệ hoàn, số ngày từ lúc gửi tới lúc khách nhận, phí trả hãng. Phí chỉ hiện với người được xem số cả đội. Các báo cáo theo tỉnh ở mục này đều gộp tên tỉnh cũ vào 34 tỉnh mới.

- [[Nên dùng]]: hãng này hoàn thấp hơn rõ. Đọc dòng bên dưới xem hãng có giao chậm hơn hay đắt hơn không.
- [[Tương đương]]: các hãng chênh ít, chọn theo phí hoặc số ngày.
- [[Chưa đủ số]]: chưa hãng nào có {{loi/crm/bc_de_xuat.py:DU_XONG}} đơn đã nhận hoặc đã hoàn ở tỉnh đó, đừng kết luận vội.
- [[Chưa so được]]: mới có một hãng đủ số đơn.

Chọn kỳ ngắn hơn {{loi/crm/bc_hang_tinh.py:SO_NGAY}} ngày thì phần này vẫn lấy đủ {{loi/crm/bc_hang_tinh.py:SO_NGAY}} ngày cho đủ đơn. Đơn đang đi chưa tính. CRM chỉ gợi ý, không tự đổi hãng của đơn nào.

## Ai cập nhật các mục này

- Dự án nối POS Cake: mục tự đổi theo tin của POS Cake và hãng vận chuyển.
- Dự án không nối: người bán tự ghi chặng trên đơn, như ảnh dưới. Đơn khách đã nhận thì chuyển được sang {{loi/crm/muc_don.py:TEN[phan]}} hoặc {{loi/crm/muc_don.py:TEN[doi]}}.

:::hinh kho-chang Bấm nút ba chấm ở cuối dòng để ghi chặng
muc | Mục đang xem | Đơn đang ở mục {{loi/crm/muc_don.py:TEN[van_chuyen]}}.
giao | Chuyển sang {{loi/crm/muc_don.py:TEN[giao]}} | Bưu tá đã nhận hàng đi giao.
vuong | Chuyển sang {{loi/crm/muc_don.py:TEN[van_de]}} | Hãng báo giao chưa được. Ghi ngay để cả nhóm biết mà gọi khách.
ve | Chuyển sang {{loi/crm/muc_don.py:TEN[ve]}} | Hàng đang quay về kho.
ke | [[Đã giao]] | Việc nên làm tiếp luôn nằm sẵn trên dòng, bấm một lần là xong.
:::

## Cứu một kiện vấn đề

1. Mở mục {{loi/crm/muc_don.py:TEN[van_de]}}, xem hãng ghi lý do gì.
2. Gọi khách: hỏi còn muốn nhận không, giờ nào tiện, địa chỉ có đổi không.
3. Báo hãng giao lại, ghi chú vào đơn.

:::do
Không có đơn nào nằm ở mục Kiện vấn đề qua hai ngày mà chưa ai gọi khách.
:::
