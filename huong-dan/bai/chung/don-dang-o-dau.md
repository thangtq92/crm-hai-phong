---
ten: Theo đơn từ lúc gửi tới khi nhận
hoi: Đơn đang ở đâu, đơn nào cần gọi khách ngay?
tom: Mỗi đơn nằm đúng một trong chín mục xếp theo đường đi. Xem mục Kiện vấn đề trước, vì gọi kịp thì cứu được đơn.
ai: sale, cskh, truong_nhom
man: don
tep: loi/crm/muc_don.py, loi/web/js/don.js, loi/crm/don_pos.py
tiep: so-hay-hoan, khach-mua-mot-lan
---
Khi đơn giao trục trặc, gọi khách sớm thường vẫn cứu được. Chờ hàng quay về rồi thì đã muộn.

## Chín mục theo thứ tự

| Mục | Nghĩa là gì | Bạn làm gì |
|---|---|---|
| {{loi/crm/muc_don.py:TEN[cho]}} | Đơn đã lên, hãng chưa lấy hàng | Kiểm và gửi đi |
| {{loi/crm/muc_don.py:TEN[van_chuyen]}} | Hàng đang trên đường | Chưa cần làm gì |
| {{loi/crm/muc_don.py:TEN[giao]}} | Bưu tá đang đi giao | Nhắn khách để ý điện thoại |
| {{loi/crm/muc_don.py:TEN[xong]}} | Khách đã nhận | Hướng dẫn dùng, bắt đầu chăm |
| {{loi/crm/muc_don.py:TEN[van_de]}} | Hãng báo giao chưa được | **Gọi khách ngay** |
| {{loi/crm/muc_don.py:TEN[ve]}} | Hàng đang quay về kho | Hỏi khách lý do |
| {{loi/crm/muc_don.py:TEN[phan]}} | Khách nhận một phần, trả một phần | Kiểm tiền và hàng trả |
| {{loi/crm/muc_don.py:TEN[hoan]}} | Hàng đã về | Nhập lại kho, ghi lý do |
| {{loi/crm/muc_don.py:TEN[huy]}} | Đơn đã hủy | Xem lại lý do hủy |

Cộng chín mục luôn bằng tổng số đơn, nên không có đơn nào nằm ngoài.

## Ai cập nhật các mục này

- Dự án nối POS Cake: mục tự đổi theo tin của POS Cake và hãng vận chuyển.
- Dự án không nối: người bán tự ghi chặng trên đơn.

## Cứu một kiện vấn đề

1. Mở mục {{loi/crm/muc_don.py:TEN[van_de]}}, xem hãng ghi lý do gì.
2. Gọi khách: hỏi còn muốn nhận không, giờ nào tiện, địa chỉ có đổi không.
3. Báo hãng giao lại, ghi chú vào đơn.

:::do
Không có đơn nào nằm ở mục Kiện vấn đề qua hai ngày mà chưa ai gọi khách.
:::
