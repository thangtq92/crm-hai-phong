---
ten: Nhận ra số hay hoàn hàng trước khi gửi
hoi: Làm sao tránh gửi hàng cho khách hay bom?
tom: CRM nhắc ngay khi lên đơn nếu số điện thoại từng hoàn nhiều. Gọi xác nhận kỹ hoặc xin cọc trước khi gửi.
ai: sale, truong_nhom
man: don
tep: loi/crm/don_pos.py, loi/web/js/don.js
tiep: don-dang-o-dau, len-don-dung
---
Mỗi đơn hoàn mất tiền giao hai chiều và công đóng gói. Phần này dùng được ở dự án có nối POS Cake.

## Khi nào CRM cảnh báo

- Số từng hoàn, và số đơn hoàn chiếm từ {{loi/crm/don_pos.py:HAY_HOAN[1]}}% trở lên trên tổng đơn đã nhận và đã hoàn.
- Thêm điều kiện hoàn từ {{loi/crm/don_pos.py:HAY_HOAN[0]}} đơn trở lên thì xếp vào hay hoàn.
- Số bị POS Cake báo xấu.

:::vi-du
Số 0900000 101 nhận 1 đơn, hoàn 2 đơn, tức hoàn khoảng 67%. CRM xếp vào hay hoàn. Số 0900000 102 nhận 9 đơn, hoàn 1 đơn, tức 10%: không cảnh báo.
:::

## Nên làm gì

1. Đừng từ chối khách ngay. Gọi xác nhận lại món, giá, địa chỉ, ngày nhận.
2. Hỏi khéo lần trước vì sao không nhận hàng. Nhiều khi do bưu tá không gọi được.
3. Khách hay hoàn thì đề nghị chuyển khoản trước một phần.
4. Ghi kết quả gọi vào đơn để người đóng hàng biết đã được gửi chưa.

## Lọc cả loạt trước giờ gửi

Ở màn Đơn hàng, mở [[Lọc đơn hàng]] rồi chọn [[SĐT từng hoàn]]. Bạn sẽ thấy mọi đơn chưa gửi của các số từng hoàn, gọi lần lượt trước khi giao cho hãng.

:::do
Đơn có cảnh báo nào cũng đã có kết quả gọi xác nhận trước khi gửi.
:::
