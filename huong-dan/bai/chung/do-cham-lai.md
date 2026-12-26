---
ten: Đo việc chăm lại có hiệu quả không
hoi: Khách cũ có đang quay lại không, bao nhiêu tiền?
tom: Gom khách theo tháng mua đầu rồi xem về sau bao nhiêu người mua tiếp. Dễ thấy tháng nào giữ khách tốt hơn.
ai: quanly, giam_doc, truong_nhom
man: cham-lai-khach-hang
tep: loi/crm/bc_cham_lai_khach_hang.py, loi/web/js/cham-lai-khach-hang.js
tiep: khach-mua-mot-lan, chia-khach-cu
---
Doanh thu tăng có thể chỉ vì đổ thêm tiền quảng cáo. Màn Chăm lại khách hàng tách riêng phần tiền do khách cũ mang về.

## Đọc bảng trong một phút

1. Mỗi cột là nhóm khách mua lần đầu trong cùng một tháng.
2. Mỗi hàng là một tháng về sau.
3. Nhìn dọc một cột là thấy nhóm khách của tháng đó về sau quay lại ra sao.

:::vi-du
Tháng 9 có 100 khách mua lần đầu. Tới nay 18 người đã quay lại, tức 18%. Tháng 10 có 120 khách, mới 12 người quay lại, tức 10%. Đừng vội kết luận tháng 10 kém hơn, vì khách tháng 10 có ít thời gian để quay lại hơn.
:::

Muốn so công bằng, xem kiểu [[Theo tuổi khách]]. Kiểu này chỉ tính khách đã đủ số ngày.

## Thế nào là quay lại

- Khách mua thêm vào một ngày khác, kể cả trong cùng tháng.
- Nhiều đơn trong một ngày tính là một lần mua.
- Không tính đơn hủy và đơn hoàn.

## Ba câu nên hỏi mỗi tháng

| Câu hỏi | Xem ở | Làm gì tiếp |
|---|---|---|
| Khách thường quay lại sau bao lâu? | [[Đường quay lại]] | Đặt mốc mời mua lại quanh ngày đó |
| Món nào kéo khách quay lại? | [[Sản phẩm]] | Ưu tiên món đó khi bán cho khách mới |
| Ai đang tới kỳ nên gọi? | [[Khách tới kỳ]] | Giao cho sale gọi trong tuần |

:::luu-y
Nhóm ít khách thì phần trăm dễ nhảy. CRM ghi rõ khi số còn ít, lúc đó chỉ nên tham khảo.
:::
