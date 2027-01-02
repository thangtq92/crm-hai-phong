---
ten: Đơn nào được tính vào doanh thu
hoi: Vì sao số trên CRM khác số tôi tự cộng?
tom: Mọi màn dùng chung một cách tính. Khác nhau thường do đơn hủy, đơn hoàn, đơn đổi hoặc khác ngày.
ai: quanly, giam_doc, truong_nhom, sale
man: don, bao-cao, dashboard
tep: loi/crm/doanh_so.py, loi/web/js/bc-tong-quan.js, loi/web/js/don.js
tiep: doc-so-moi-sang, do-cham-lai
---
Khi hai con số khác nhau, trước hết hỏi chúng đang đếm cái gì. Đây là cách CRM đếm.

## Cách tính chung

| Con số | Tính những gì |
|---|---|
| Doanh thu | Tiền của đơn lên trong kỳ, trừ đơn hủy và đơn hoàn |
| Số đơn | Đơn bán còn hiệu lực, không đếm đơn đổi hàng |
| [[Đã giao]] | Phần doanh thu mà khách đã nhận hàng |
| [[Khách mua lại]] | Doanh thu từ đơn thứ hai trở đi của mỗi khách |

Đơn đổi hàng không đếm là một đơn mới, nhưng tiền khách trả thêm vẫn cộng vào doanh thu. Số điện thoại khách vừa để lại mà chưa chọn món thì chưa phải đơn.

## Dòng Nguồn ở đầu màn

Dự án lấy đơn từ POS Cake có một dòng chữ ngay dưới ô chọn ngày. Dòng này giống nhau ở mọi màn:

- **Nguồn: POS, lúc mấy giờ**: lần gần nhất CRM lấy đơn xong. Đơn lên POS sau giờ này chưa có trong số.
- **Tổng doanh thu**: mọi đơn đã xác nhận trong kỳ. Có chữ "gồm bảng Doanh số cũ" nghĩa là kỳ có ngày trước khi nối POS, phần đó lấy từ bảng cũ. Dashboard và Báo cáo không cộng bảng cũ nên số nhỏ hơn.
- **Từ ads**: phần đến từ quảng cáo. Chỉ tính đơn có ID quảng cáo.
- **Chờ xác nhận**: đơn đã lên POS nhưng chưa xác nhận. Phần này đếm riêng, chưa cộng vào doanh thu, và không gồm lượt khách chỉ để lại số.

Bạn chỉ xem được số của mình thì dòng này chỉ có tên nguồn và giờ lấy.

## Doanh thu gồm những phần nào

Mở Báo cáo, tìm khối [[Tiền của kỳ]]. Ba phần trên thanh màu cộng lại đúng bằng doanh thu của kỳ.

:::hinh so-tien-ky Khối Tiền của kỳ trong Báo cáo
thu | [[Đã thu]] | Tiền đã ghi nhận thu.
giao | [[Đã giao, chưa thu]] | Khách đã nhận hàng, tiền chưa về công ty.
chua | [[Chưa giao, chưa thu]] | Đơn còn đang chuẩn bị hoặc đang trên đường.
hoan | [[Hoàn, hủy]] | Đơn không thành. Số này nằm ngoài doanh thu.
:::

Người nói 41 triệu, người nói 23 triệu thì có thể cả hai đều đúng: một người đọc doanh thu, một người đọc tiền đã thu.

## Cần thu gồm những đơn nào

Nút [[Cần thu]] ở màn Đơn hàng gồm đơn đã giao mà tiền chưa về, và đơn chuyển khoản mà tiền chưa vào, tính mọi ngày.

Dự án đếm riêng đơn chờ xác nhận thì có thêm dòng [[Chờ xác nhận chuyển khoản]]. Đơn nằm ở đó chưa cộng vào doanh thu nên cũng chưa nằm trong Cần thu. Xác nhận đơn ở POS Cake xong, đơn tự sang Cần thu. Dashboard, Báo cáo Doanh số và màn Đơn hàng dùng chung cách đếm này.

:::vi-du
Một đơn đã xác nhận còn thu 500.000đ, một đơn chuyển khoản chờ xác nhận 300.000đ. Cần thu ghi 500.000đ, Chờ xác nhận chuyển khoản ghi 300.000đ.
:::

## Hay lệch ở đâu

1. **Khác ngày.** CRM tính theo ngày lên đơn, sổ của hãng tính theo ngày giao.
2. **Đơn vừa hoàn.** Đơn lên tuần trước, hôm nay mới hoàn, thì doanh thu tuần trước giảm đi.
3. **Khác bộ lọc.** Một màn xem cả đội, màn kia chỉ xem một người.
4. **Đơn chờ xác nhận.** Đơn đã nằm trên POS nhưng chưa xác nhận thì chưa có trong doanh thu.
5. **Quyền xem.** Nhân viên chỉ thấy số của mình nên thấp hơn số của quản lý.
6. **Món chưa khớp mã.** Món trên POS chưa nối với sản phẩm trong CRM thì tiền nằm ở dòng Chưa ghi mã của báo cáo Sản phẩm.

:::vi-du
Thứ Hai lên 10 đơn, tổng 5.000.000đ. Thứ Sáu có 1 đơn 500.000đ bị hoàn. Mở lại số của thứ Hai sẽ thấy 9 đơn, 4.500.000đ. Số không sai, chỉ là đơn đó không còn tính.
:::

:::luu-y
Vẫn lệch sau khi kiểm sáu điều trên thì ghi lại ngày, tên màn, hai con số rồi báo quản lý. Có đủ ba thứ đó mới tìm ra nhanh.
:::
