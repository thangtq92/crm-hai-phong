---
ten: Đặt giá, combo và khuyến mại một lần cho cả nhóm
hoi: Làm sao để ai cũng báo khách cùng một giá?
tom: Khai sản phẩm và duyệt giá, tạo combo, tạo khuyến mại. Lên đơn đúng điều kiện là CRM tự giảm.
ai: quanly, giam_doc, sale
man: san-pham, mot-san-pham, lai-that
tep: loi/web/js/san-pham.js, loi/crm/api_san_pham.py, loi/web/js/mot-san-pham.js, loi/crm/mot_san_pham.py, loi/web/js/lai-that.js, loi/crm/lai_don.py, loi/crm/api_lai.py, loi/crm/quyen.py
tiep: len-don-dung, khach-xin-giam-gia, ton-kho-dut-hang
---
Mỗi người nhớ một giá thì khách mua hai lần thấy hai số khác nhau. Đặt giá và ưu đãi ở màn Sản phẩm, mọi đơn đều tính theo đó.

Người quản lý giá thêm, sửa và duyệt được. Người khác mở màn này để xem giá, xem ảnh gửi khách.

## Nhìn chỗ nào trước

:::hinh kho-san-pham Màn Sản phẩm
loc | Lọc theo tình trạng | Xem [[Chưa duyệt giá]] trước. Mã mới chưa duyệt thì sale chưa lên đơn được. Mã đổi giá thì vẫn bán giá cũ trong lúc chờ.
tab | Ba tab | Sản phẩm, Combo và Khuyến mại.
them | [[Thêm sản phẩm]] | Khai mã mới.
anh | [[Tải ảnh hàng loạt]] | Đưa ảnh nhiều mã lên một lượt.
menu | Nút ba chấm | Sửa, duyệt giá, ngừng bán hoặc bán lại.
:::

Khung [[Đã bán]] đếm món trong 14 ngày qua, chỉ gồm đơn được tính doanh thu, như Báo cáo Sản phẩm. Người không có quyền xem cả đội thì khung ghi [[Bạn đã bán]], chỉ đếm đơn của mình.

## Thêm một sản phẩm

1. Bấm [[Thêm sản phẩm]], nhập mã, tên và giá bán. Mã không đổi được về sau, nên đặt ngắn và dễ nhớ.
2. Hàng có màu, size thì khai đủ để sale chọn đúng lúc lên đơn.
3. Thêm ảnh để sale gửi khách.
4. Bấm lưu, rồi nhờ người quản lý giá khác duyệt. Công ty chỉ có một người duyệt được thì bạn tự bật [[Giá đã duyệt]].

Người đặt giá không tự duyệt giá của mình khi còn người khác duyệt được. Màn ghi rõ ai duyệt được. Chỉ còn một mình bạn thì bạn tự duyệt, và Nhật ký ghi lại điều đó.

Sửa giá của mã đang bán thì giá mới phải chờ duyệt. Trong lúc chờ, sale vẫn bán theo giá cũ. Duyệt xong thì giá mới mới có hiệu lực. Muốn bỏ giá mới thì sửa ô [[Giá bán]] về giá đang bán rồi lưu. Đơn đã lên vẫn giữ giá cũ.

:::luu-y
Không bán nữa thì chọn ngừng bán, đừng xóa. Mã đã có trong đơn không xóa hẳn được, vì xóa là mất lịch sử của khách.
:::

## Xem mọi số của một sản phẩm

Bấm vào một sản phẩm, rồi bấm [[Xem bán, tồn, hoàn, quảng cáo của mã này]]. Trang này gom số bán, tồn kho, lý do hoàn, quảng cáo và lời khách chê vào một chỗ. Số nào cũng bằng đúng báo cáo gốc, bấm tên báo cáo ở góc mỗi khung để mở.

Phần nào bạn chưa được giao quyền xem thì không hiện, ví dụ giá vốn và lãi. Mã chưa khai giá vốn, giá vốn ghi 0đ, hoặc đơn có món chưa nối mã thì phần lãi ghi [[Chưa tính được]].

## Tạo combo

Combo là nhiều món bán chung với giá tốt hơn mua lẻ. Mở tab Combo, bấm [[Tạo combo]].

:::hinh kho-combo Tạo combo hai món
ten | Tên combo | Đặt tên sale đọc lên là hiểu.
mon | Chọn món | Bấm vào món để thêm, chỉnh số lượng bên phải. Phải có từ hai món.
gia | Giá combo | Đặt [[Giá trọn gói]], hoặc giảm một số tiền, hoặc giảm phần trăm.
han | Thời gian | Để trống là chạy mãi.
lai | Dòng tóm tắt | Mua lẻ bao nhiêu, khách trả bao nhiêu. Đọc lại dòng này trước khi lưu.
:::

Khi lên đơn đủ món của combo, CRM tự tính giá combo.

## Tạo khuyến mại

Mở tab Khuyến mại, bấm [[Tạo khuyến mại]].

:::hinh kho-km Tạo khuyến mại giảm 5% cho đơn từ 500.000đ
gi | Khách được gì | Giảm tiền, giảm phần trăm, [[Miễn phí giao]] hoặc [[Tặng sản phẩm]].
tu | [[Đơn từ]] | Đơn đạt mức này mới được giảm. Để trống là mọi đơn.
ai | Khách nào | Mọi khách, chỉ khách mới, hoặc chỉ khách cũ.
cong | [[Cộng thêm với combo]] | Tắt thì đơn chỉ được một ưu đãi, CRM chọn mức lợi hơn cho khách.
bat | [[Đang bật]] | Tắt để dừng ngay, không cần xóa.
tom | Dòng tóm tắt | Đọc như đọc cho khách nghe. Thấy lạ thì sửa điều kiện.
:::

:::vi-du
Combo 2 áo bớt 88.000đ. Khuyến mại giảm 5% cho đơn từ 500.000đ không cộng với combo. Chị Lan mua đúng 2 áo đó, mua lẻ 688.000đ, giảm 5% được khoảng 34.000đ. CRM lấy giá combo vì chị được lợi hơn.
:::

Khuyến mại hay combo đã có đơn dùng thì chỉ tắt, không xóa được.

## Khi dự án nối POS Cake

Lúc kết nối đang bật, combo và khuyến mại lấy từ POS Cake về và chỉ xem ở CRM. Muốn thêm, sửa thì làm bên POS Cake.

## Xem lãi thật từng đơn

Dự án có nối POS Cake thì có thêm màn [[Lãi thật]] trong nhóm Số liệu, không phải bật gì. Mỗi đơn đã giao xong lấy tiền thu trừ giá vốn, trừ phí giao. Đơn hoàn không có tiền thu, chỉ mất phí.

Ai xem được:

- Ban đầu chỉ vai Quản lý thấy màn này. Giám đốc, trưởng nhóm, sale không thấy.
- Người khác cần quyền Giá và chính sách, quản lý bật ở Phân quyền. Quyền này còn cho sửa giá, nên giao cho ít người.
- Tab [[Lãi theo đơn]] cần thêm quyền Xem khách và số liệu cả đội. Thiếu quyền này thì chỉ thấy tab [[Hàng chậm bán]].

Đọc số:

- Số này chưa trừ quảng cáo và hoa hồng, nên lãi còn lại thấp hơn.
- Đơn thiếu tiền thu, giá vốn hay phí thì nằm ở mục [[Thiếu khoản]], không cộng vào lãi. Đơn chỉ thiếu giá vốn thì khai ở màn Sản phẩm, đơn tự chuyển sang mục [[Đủ khoản]].
- Đơn khách trả lại một phần cũng nằm ở [[Thiếu khoản]], vì chưa rõ đã trả khách bao nhiêu tiền.
- Tab [[Hàng chậm bán]] cho biết mỗi mã giảm nhiều nhất bao nhiêu phần trăm mà giá vẫn cao hơn giá vốn. Số này để tham khảo, CRM không tự đổi giá. Mã thiếu giá vốn thì không có gợi ý.

:::do
Không còn mã nào đang bán ở mục Chưa duyệt giá, và sale không phải hỏi lại giá khi đang nói chuyện với khách.
:::
