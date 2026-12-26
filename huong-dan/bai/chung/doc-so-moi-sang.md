---
ten: Mười phút xem số mỗi sáng
hoi: Hôm nay công ty đang ổn hay đang có vấn đề?
tom: Xem Dashboard theo thứ tự: việc cần xử lý, doanh thu, tỷ lệ chốt, rồi tới từng người.
ai: quanly, giam_doc, truong_nhom
man: dashboard, bao-cao
tep: loi/web/js/dashboard.js, loi/web/js/bc-tong-quan.js, loi/web/js/bieu-do.js, loi/crm/doanh_so.py
tiep: nhin-ca-cong-ty, vi-sao-so-khac-nhau, khach-bi-bo-quen
---
Không cần mở hết báo cáo. Đi theo bốn câu hỏi dưới đây, câu nào có vấn đề mới bấm vào xem sâu.

:::luong
Có gì cháy không? | Ô Cần xử lý ngay
Tiền thế nào? | Doanh thu so với kỳ trước
Bán có tốt không? | Khách mới và tỷ lệ chốt
Ai cần giúp? | Bảng nhân viên
:::

## Có gì cháy không

Ô [[Cần xử lý ngay]] gồm khách có sự cố, đơn trễ hẹn giao, khách chưa giao ai. Số ở đây tính tới lúc này, không theo ngày bạn chọn.

## Tiền thế nào

Dashboard mặc định xem hôm nay, so với hôm qua. Buổi sáng số luôn thấp vì ngày chưa hết, nên muốn đánh giá thì xem 7 ngày hoặc cả tháng.

Muốn biết vì sao doanh thu đổi, mở Báo cáo. Mấy câu đọc nhanh ở đầu nói rõ do số đơn hay do tiền mỗi đơn, khách đang kẹt ở bước nào và ai nhiều việc quá hạn. Kỳ có ít đơn thì CRM không kết luận.

## Bán có tốt không

| Dấu hiệu | Thường là do | Xem tiếp |
|---|---|---|
| Khách mới giảm, tỷ lệ chốt vẫn đều | Quảng cáo hoặc nguồn khách | Báo cáo Hiệu quả |
| Khách mới đều, [[Tỷ lệ chốt]] giảm | Cách tư vấn, giá, gọi chậm | Lý do chưa mua |
| Chốt tốt mà [[Hoàn, hủy]] tăng | Xác nhận đơn, giao hàng | Mục Kiện vấn đề ở Đơn hàng |

## Ai cần giúp

Bảng nhân viên cho thấy ai nhiều việc quá hạn. Hỏi người đó đang vướng gì trước khi so doanh số.

:::do
Sau mười phút, bạn nói được một việc cần làm hôm nay và ai làm việc đó.
:::
