---
ten: Mười phút xem số mỗi sáng
hoi: Hôm nay công ty đang ổn hay đang có vấn đề?
tom: Xem Dashboard theo thứ tự: việc cần xử lý, doanh thu, tỷ lệ chốt, rồi tới từng người. Cần biết vì sao thì mở Báo cáo.
ai: quanly, giam_doc, truong_nhom
man: dashboard, bao-cao
tep: loi/web/js/dashboard.js, loi/web/js/db-quan-tri.js, loi/web/js/bc-tong-quan.js, loi/web/js/bieu-do.js, loi/web/js/ten-gon.js, loi/crm/doanh_so.py, loi/web/js/bc-hieu-qua.js, loi/web/js/cai-dat.js, loi/crm/quyen.py
tiep: nhin-ca-cong-ty, vi-sao-so-khac-nhau, khach-bi-bo-quen
---
Không cần mở hết báo cáo. Đi theo bốn câu hỏi dưới đây, câu nào có vấn đề mới bấm vào xem sâu.

:::luong
Có gì cháy không? | Ô Cần xử lý ngay
Tiền thế nào? | Doanh thu so với kỳ trước
Bán có tốt không? | Khách mới và tỷ lệ chốt
Ai cần giúp? | Bảng nhân viên
:::

## Bước 1: Có gì cháy không, ai cần giúp

Mở Dashboard, kéo xuống dưới biểu đồ doanh thu.

:::hinh so-dash-viec Bấm vào dòng nào là mở đúng danh sách của dòng đó
can | [[Cần xử lý ngay]] | Sự cố, đơn trễ hẹn giao, khách chưa giao ai. Số tính tới lúc này, không theo ngày bạn chọn. Chỉ xem phần mình thì đơn trễ hẹn đếm theo khách bạn đang phụ trách, còn đơn chưa thu đếm theo đơn bạn đã bán. Đơn chờ xác nhận chuyển khoản có dòng riêng, không nằm trong đơn chưa thu.
han | Việc quá hạn | Khách đáng lẽ đã được gọi. Xử lý trước khi nhận thêm khách mới.
nv | [[Xếp hạng nhân viên]] | Cột Quá hạn cho biết ai đang dồn việc. Quản lý không xếp hạng, đơn của họ ghi ở dòng dưới bảng. Đơn chưa rõ người bán cũng ghi ở đó, cộng lại là đủ doanh thu.
nguon | [[Nguồn khách]] | Nguồn nào ra tiền, nguồn nào nhiều khách mà ít chốt. Logo thay cho tên nguồn.
pheu | [[Phễu khách mới]] | Khách rơi nhiều nhất ở bước nào.
:::

Số tiền viết gọn: 140k là 140.000đ, 1,4tr là 1.400.000đ. Tên dài cũng rút gọn. Rê chuột vào để xem đủ, trên điện thoại thì chạm hoặc giữ tay vào chữ.

Ai nhiều việc quá hạn thì hỏi người đó đang vướng gì trước khi so doanh số.

## Bước 2: Tiền thế nào, bán có tốt không

Dashboard mặc định xem hôm nay, so với hôm qua. Buổi sáng số luôn thấp vì ngày chưa hết, nên muốn đánh giá thì xem 7 ngày hoặc cả tháng.

Dòng dưới tên Dashboard ghi rõ đang so với khoảng ngày nào. Dự án tính theo kỳ từ ngày 15 tới ngày 14 thì chọn [[Kỳ này]] sẽ so với cùng số ngày đầu của kỳ trước. Ví dụ 15/12 tới 02/01 so với 15/11 tới 03/12. Hết kỳ thì so trọn kỳ với trọn kỳ.

Kỳ trước bắt đầu từ trước ngày CRM có số thì Dashboard ghi [[Chưa so được]] và không hiện mũi tên, để không báo tăng giả.

:::hinh so-dash Hàng ô số ở đầu Dashboard
ky | Khoảng ngày | Bấm để đổi sang 7 ngày hoặc cả tháng.
tien | [[Doanh thu]] | Mũi tên cho biết tăng hay giảm so với kỳ trước.
giao | [[Đã giao xong]] | Phần doanh thu mà khách đã nhận hàng.
moi | [[Khách mới]] | Khách vào ít đi thì xem lại quảng cáo.
chot | [[Tỷ lệ chốt]] | Trong số khách mới, bao nhiêu phần trăm mua.
hoan | [[Hoàn, hủy về trong ngày]] | Đơn bị hủy, hoàn về trong khoảng đang xem, kể cả đơn lên từ trước. Xem nhiều ngày thì ô ghi [[Hoàn, hủy về trong kỳ]]. Tăng nhanh thì xem lại khâu xác nhận đơn và giao hàng.
:::

| Dấu hiệu | Thường là do | Xem tiếp |
|---|---|---|
| Khách mới giảm, tỷ lệ chốt vẫn đều | Quảng cáo hoặc nguồn khách | Báo cáo Hiệu quả |
| Khách mới đều, [[Tỷ lệ chốt]] giảm | Cách tư vấn, giá, gọi chậm | Lý do chưa mua |
| Chốt tốt mà hoàn, hủy tăng | Xác nhận đơn, giao hàng | Mục Kiện vấn đề ở Đơn hàng |

Tin tóm tắt mỗi sáng đếm khác ô này: chỉ đếm đơn lên hôm qua mà nay đã hủy, hoàn, giống màn Tổng quan của Trung tâm. Rê chuột vào ô ở Dashboard để thấy cả hai số.

Có dự án bán hàng bật thêm phần Quản trị cho người xem được cả đội. Đầu Dashboard khi đó là mười ô: doanh số, chi phí ads, tỷ lệ ads, hoa hồng, tổng số tin nhắn, tỷ lệ chốt, khách mua lại, đơn đi hàng, doanh số hàng đi, đơn nợ chưa đi. Các số còn lại xếp nhỏ ở hàng dưới.

- [[Tỷ lệ hoàn]]: mỗi kỳ một số, kỳ tính từ ngày 15 tới ngày 14 tháng sau. Điền ở Cài đặt, mục Tỷ lệ hoàn. Sửa kỳ nào thì chỉ kỳ đó tính lại. Kỳ chưa điền thì CRM tạm dùng một số chung và ghi rõ. Dashboard chỉ ghi số đang dùng. Chỉ Quản lý sửa được; muốn người khác sửa thì bật quyền [[Sửa tỷ lệ hoàn từng kỳ]] cho vai trò của họ ở Phân quyền.
- [[Tỷ lệ ads]]: chi phí ads chia cho doanh số sau thuế 1,08 và sau hoàn.
- [[Hoa hồng]] tính trên tổng doanh số. Cùng khoảng ngày thì Dashboard, Phân tích Ads, Đào ads, Lên camp ra một số.
- Ô doanh số đầu Dashboard giữ cả đơn sau đó bị hoàn, chỉ bỏ đơn hủy, vì tỷ lệ hoàn đã trừ phần hoàn rồi. Bảng từng sale, Đơn hàng, Báo cáo trừ đơn hoàn nên số ở đó thấp hơn. Rê chuột vào ô để thấy phần đã hoàn.
- [[Tỷ lệ chốt]] ở mười ô này là số đơn chốt qua quảng cáo chia cho số tin nhắn mới từ quảng cáo, bằng màn Phân tích Ads. Tỷ lệ chốt theo khách mới xem ở Báo cáo, mục Hiệu quả.
- [[Đơn đi hàng]] đếm theo ngày hãng vận chuyển lấy hàng, không theo ngày lên đơn. POS Cake không ghi bước gửi hàng thì lấy dòng đầu tiên hãng báo đã cầm hàng.

| Báo cáo | Dùng để biết |
|---|---|
| Hiệu quả sale | Ai bán được, ai chốt thấp, ai còn việc quá hạn và đơn nợ |
| Chi phí ads | Tiền chi và doanh thu quảng cáo từng ngày, đã hòa vốn chưa |
| Hoa hồng | Phần công ty ước tính trên tổng doanh số, chưa phải tiền trả cho từng sale |
| Đơn nợ chưa đi hàng | Nợ bao nhiêu đơn, mã nào, đã chờ mấy ngày |
| Mã bán chạy | Mã nào bán tốt mà đang thiếu hàng |
| Tiến độ tháng | Tháng này nhanh hay chậm hơn tháng trước |

Số quảng cáo của hôm nay thường chưa đủ. CRM ghi rõ và không so với kỳ trước.

Báo cáo, tab Hiệu quả có thêm các số về tốc độ. [[Tỷ lệ chốt]] là phần khách mới trong kỳ đã có đơn, không tính đơn hủy, đơn hoàn. [[Đến cuộc gọi đầu]] và [[Đến đơn đầu]] cho biết khách phải chờ bao lâu. [[Gọi được]] và [[Làm đúng hẹn]] cho biết đội có theo sát hay không.

## Bước 3: Muốn biết vì sao, mở Báo cáo

:::hinh so-bao-cao Đọc ba dòng máy rút ra trước khi xem biểu đồ
nguoi | Chọn nhân viên | Xem cả đội hoặc riêng một người.
tab | Các mục báo cáo | [[Tổng quan]] cho cái nhìn chung. Mục khác để xem sâu từng phần.
so | [[Đơn hàng]] | Số đơn và tiền trung bình mỗi đơn.
lam | [[Nên làm]] | Việc cần làm ngay, kèm người đang dồn việc nhất.
chu | [[Đáng chú ý]] | Khách đang kẹt nhiều nhất ở bước nào.
:::

Mấy dòng này nói rõ doanh thu đổi do số đơn hay do tiền mỗi đơn. Kỳ có ít đơn thì CRM không kết luận.

Từng tab Doanh số, Khách hàng, Nhân sự, Hội thoại có bài riêng: [Đọc các tab Báo cáo](doc-cac-tab-bao-cao).

:::vi-du
Doanh thu tháng này tăng 31%, số đơn tăng 35%, tiền mỗi đơn giảm 3%. Nghĩa là đội bán được nhiều đơn hơn, nhưng mỗi khách mua ít đi một chút. Việc nên thử là mời khách mua thêm món.
:::

:::do
Sau mười phút, bạn nói được một việc cần làm hôm nay và ai làm việc đó.
:::
