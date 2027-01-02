---
ten: Không hứa món đã hết hàng
hoi: Món nào sắp hết, còn bán được mấy ngày?
tom: Xem số bán được theo từng màu, size trước khi hứa với khách, và báo nhập hàng trước khi đứt.
ai: sale, quanly
man: pos-kho, san-pham
tep: loi/web/js/pos-kho.js, loi/crm/api_pos_kho.py, loi/crm/api_pos_xnt.py, loi/crm/nguon/pk_ton.py, loi/web/js/cho-hang.js, loi/crm/api_cho_hang.py, loi/crm/cho_hang.py, loi/web/js/ho-so.js, loi/web/js/don.js, loi/web/js/nhap-hang.js, loi/crm/nhap_hang.py, loi/crm/api_nhap_hang.py, loi/crm/nhap_phieu.py, loi/web/js/kiem-so.js, loi/crm/kiem_so/pos_kho.py
tiep: san-pham-gia-combo, doi-chieu-pos, len-don-dung
---
Chốt đơn xong mới biết hết hàng là vừa mất đơn vừa mất lòng khách. Màn Tồn kho cho bạn biết còn gì để bán, thiếu màu nào và nên nhập món nào trước.

Màn này chỉ có số ở dự án có nối POS Cake. Số do POS Cake giữ, CRM lấy về để xem, không sửa ở đây.

## Nhìn chỗ nào trước

:::hinh kho-ton Màn Tồn kho
luc | Giờ lấy số | Nhìn trước tiên. Bình thường 10 phút lấy một lần, quá {{loi/crm/nguon/pk_ton.py:CU_SAU}} phút chưa lấy được thì CRM nhắc.
ban | [[Bán được]] | Số còn hứa với khách được, cộng mọi mẫu.
het | [[Mẫu hết hàng]] | Bấm vào để xem đúng các mẫu đã hết.
sap | [[Mẫu sắp hết]] | Theo mức báo đặt ở POS Cake. Đây là danh sách cần nhập.
loc | Lọc theo tình trạng | Thiếu màu, size nghĩa là mẫu vẫn còn, nhưng có màu hoặc size đã hết.
mo | Tên mẫu | Bấm vào dòng để xem từng màu, từng size.
:::

Mỗi mã trong CRM là một dòng. Hai sản phẩm ở POS Cake cùng một mã thì cộng chung, giống màn Sản phẩm.

## Xem đúng màu, đúng size khách hỏi

Gõ mã hoặc tên mẫu, bấm vào dòng. Bảng màu và size mở ra ngay bên dưới.

:::hinh kho-ton-luoi Tồn của một mẫu theo màu và size
ban | Bán được | Cả mẫu còn nhiều vẫn có thể hết đúng màu khách thích, nên phải xem bảng bên dưới.
het | Ô đỏ | Màu và size này đã hết. Có chữ "về" là hàng hoàn đang trên đường quay lại.
no | Nợ khách | Đã bán nhiều hơn số có. Các đơn này đang chờ hàng, đừng nhận thêm.
sap | Ô vàng | Sắp hết. Hỏi khách chốt sớm, và báo nhập.
con | [[Còn bán khoảng]] | Cùng cách tính với tab Gợi ý nhập: số bán mỗi ngày trong {{loi/crm/nhap_hang.py:NGAY_BAN}} ngày trước hôm nay, gồm cả đơn chờ xác nhận, bỏ những ngày hết hàng. Số này tính cho cả mẫu; Gợi ý nhập tính riêng từng màu, từng size nên màu bán nhanh có thể hết sớm hơn. Chỉ cần một màu, size còn hàng mà chưa đủ ngày có bán thì cả mẫu ghi [[Chưa có số]], ở cả hai tab.
:::

:::vi-du
Chị Lan hỏi Mẫu áo 02 màu Đen size M. Ô đó đỏ và đang nợ khách. Bạn đừng hứa giao ngay. Mời chị xem màu Hồng size M, hoặc size L màu Đen còn 2 cái.
:::

## Khách muốn chờ hàng về

1. Lúc lên đơn, chọn trúng màu, size hết thì bấm [[Ghi khách chờ]] ngay dưới món. Đang ở hồ sơ khách thì bấm nút ba chấm, chọn [[Ghi khách chờ hàng]].
2. Hàng về, CRM báo cho người phụ trách khách.
3. Mở màn Tồn kho, tab [[Khách chờ]]. Phần [[Gọi được]] là khách đã có hàng, ai chờ trước đứng trên.
4. Gọi xong bấm [[Lên đơn]], khách và món đã điền sẵn. Khách không bắt máy thì bấm nút ba chấm, chọn [[Không nghe máy]], khách vẫn giữ chỗ.

Về 3 cái mà 5 khách chờ thì chỉ 3 cái được chia, theo thứ tự chờ. Khách chưa tới lượt nằm ở [[Chưa có hàng]], bạn đừng hứa trước. Khách đổi ý thì chọn [[Khách không chờ nữa]] để người sau được lên.

## Bán được khác có thật trong kho

- **Bán được**: số còn hứa với khách. Sale chỉ nhìn số này.
- **Có thật trong kho**: số đếm được trên kệ. Trong đó có thể có hàng đã giữ cho đơn chưa gửi, nên thường lớn hơn.
- **Đang hoàn về**: hàng khách không nhận, đang quay lại kho. Về tới nơi và kiểm xong mới bán tiếp.

## Hàng vào, hàng ra trong kỳ

Tab [[Xuất nhập tồn]] trả lời câu: đầu kỳ có bao nhiêu, nhập thêm, bán ra, hoàn về bao nhiêu và cuối kỳ còn mấy. Mỗi lần xem được tối đa {{loi/crm/api_pos_xnt.py:TOI_DA}} ngày. Số ở tab này hỏi thẳng POS Cake lúc bạn mở nên cần chờ một chút.

[[Cuối kỳ cả kho]] là số của mọi sản phẩm. Dòng [[Tổng các sản phẩm đang liệt kê]] chỉ cộng những sản phẩm bạn đang lọc, nên có thể khác. Bấm [[Tất cả]] và bỏ ô tìm thì hai số bằng nhau.

## Món nào cần đặt thêm

Tab [[Gợi ý nhập]] tính từng màu, từng size: còn bán được mấy ngày và nên đặt bao nhiêu. Mức bán lấy {{loi/crm/nhap_hang.py:NGAY_BAN}} ngày trước hôm nay, gồm cả đơn chờ xác nhận, bỏ những ngày hết hàng ra. Mẫu ghi [[Chưa có số]] thì mở ra, size nào đủ ngày vẫn có số riêng.

- [[Cần đặt]]: hàng còn lại không đủ bán tới lúc hàng mới về, tính cả ngày dự phòng.
- [[Thiếu thông tin]]: mã chưa có nhà cung cấp, chưa có số ngày chờ hàng hoặc mức nhập tối thiểu. CRM chưa khuyên được.
- [[Chưa rõ]]: CRM chưa biết đủ ngày nào hết hàng nên không dám nói là chưa cần đặt.

Mặc định CRM cộng thêm {{loi/crm/nhap_hang.py:MAC_DINH[du_phong]}} ngày dự phòng, và gợi ý đặt đủ bán thêm {{loi/crm/nhap_hang.py:MAC_DINH[ban_them]}} ngày sau khi hàng về. Cuối tab có thêm hai bảng: mã bán chạy hết hàng mấy ngày, và hàng lâu chưa bán. Bảng hàng lâu chưa bán tính theo từng màu, size. Thẻ [[Nằm lâu]] ở tab Tồn kho và màn [[Kiểm tra dữ liệu]] tính theo cả mã, nên mã còn bán được một size thì không nằm trong đó.

Người lên đơn xem được mã nào cần đặt. Tiền dự kiến, nhà cung cấp và phiếu đặt chỉ hiện với người có quyền Giá và chính sách, ban đầu là Quản lý. Người này bấm [[Sửa mức]] để đổi hai số ngày ở trên.

Đặt hàng: bấm [[Soạn phiếu]], sửa số cho đúng rồi nhờ người khác bấm [[Duyệt phiếu]]. Người soạn phiếu và người đổi số đặt không tự duyệt khi còn người khác duyệt được, phiếu ghi rõ ai duyệt được. CRM không gửi gì cho nhà cung cấp, duyệt xong bạn tự đặt hàng. Khi hàng tới, mở phiếu và bấm [[Hàng đã về]].

Hai tab [[Combo]] và [[Khuyến mại]] cho xem ưu đãi đang chạy ở POS Cake, cũng chỉ để xem.

:::luu-y
Thấy lời nhắc màu vàng nói kết nối đang tắt hoặc lâu chưa lấy được số mới thì xem lại ở POS Cake trước khi hứa với khách.
:::

:::quan-ly
Mỗi sáng mở tab [[Gợi ý nhập]], xem mục [[Cần đặt]]. Lần đầu dùng, vào phần [[Nhà cung cấp]] nhập số ngày chờ hàng và mức nhập tối thiểu, rồi chọn nhà cung cấp cho từng mã.
:::

:::do
Không có đơn nào phải gọi lại xin lỗi vì hết hàng.
:::
