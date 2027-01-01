---
ten: Đo việc chăm lại có hiệu quả không
hoi: Khách cũ có đang quay lại không, bao nhiêu tiền?
tom: Màn Chăm lại khách hàng cho biết khách có quay lại không. Màn Hiệu quả chăm lại cho biết công gọi của đội ra được bao nhiêu đơn.
ai: quanly, giam_doc, truong_nhom
man: cham-lai-khach-hang, cham-lai
tep: loi/crm/bc_cham_lai_khach_hang.py, loi/web/js/cham-lai-khach-hang.js, loi/web/js/bc-khach-hang.js, loi/web/js/cham-lai.js, loi/crm/cham_lai.py, loi/crm/api_cham_lai.py
tiep: khach-mua-mot-lan, chia-khach-cu, quy-trinh-cham-lai
---
Doanh thu tăng có thể chỉ vì đổ thêm tiền quảng cáo. Hai màn dưới đây tách riêng phần tiền do khách cũ và do việc chăm khách mang về.

| Bạn muốn biết | Mở màn |
|---|---|
| Khách mua rồi có quay lại không, sau bao lâu | Chăm lại khách hàng |
| Sale gọi nhiều vậy có ra đơn không | Hiệu quả chăm lại |

## Khách có quay lại không

Mở Chăm lại khách hàng. Nhìn hàng ô trên cùng trước, sau đó mới xuống bảng.

:::hinh so-cham-lai Màn Chăm lại khách hàng
ve | Tỷ lệ quay lại | Trong số khách đã đủ ngày, bao nhiêu phần trăm mua thêm.
tien | [[Doanh thu từ khách cũ]] | Tiền khách cũ mang về và chiếm bao nhiêu phần doanh thu.
ky | [[Đúng kỳ, nên gọi]] | Bấm vào là ra danh sách khách đang tới lúc mua lại.
biet | [[Điều cần biết]] | Vài câu máy rút ra từ số, đọc trước khi xem bảng.
tab | [[Bảng chăm lại]] | Bảng theo từng tháng khách mua lần đầu.
tuoi | [[Theo tuổi khách]] | Cách xem công bằng khi so tháng này với tháng khác.
:::

Đọc bảng trong một phút:

1. Mỗi cột là nhóm khách mua lần đầu trong cùng một tháng.
2. Mỗi hàng là một tháng về sau.
3. Nhìn dọc một cột là thấy nhóm khách của tháng đó về sau quay lại ra sao.

:::vi-du
Tháng 9 có 100 khách mua lần đầu. Tới nay 18 người đã quay lại, tức 18%. Tháng 10 có 120 khách, mới 12 người quay lại, tức 10%. Đừng vội kết luận tháng 10 kém hơn, vì khách tháng 10 có ít thời gian để quay lại hơn.
:::

Muốn so công bằng, xem kiểu [[Theo tuổi khách]]. Kiểu này chỉ tính khách đã đủ số ngày.

### Thế nào là quay lại

- Khách mua thêm vào một ngày khác, kể cả trong cùng tháng.
- Nhiều đơn trong một ngày tính là một lần mua.
- Không tính đơn hủy và đơn hoàn.
- Đơn đang đi cũng tính là đã đặt mua. Trong danh sách khách, CRM ghi rõ [[Đơn đang đi]]. Vì vậy số khách ở đây có thể nhiều hơn số khách đã mua ở Tổng quan, nơi chỉ đếm khách đã nhận hàng.

### Ba câu nên hỏi mỗi tháng

| Câu hỏi | Xem ở | Làm gì tiếp |
|---|---|---|
| Khách thường quay lại sau bao lâu? | [[Đường quay lại]] | Đặt mốc mời mua lại quanh ngày đó |
| Món nào kéo khách quay lại? | [[Sản phẩm]] | Ưu tiên món đó khi bán cho khách mới |
| Ai đang tới kỳ nên gọi? | [[Khách tới kỳ]] | Giao cho sale gọi trong tuần |

## Công chăm có ra đơn không

Mở Hiệu quả chăm lại và chọn cả tháng. Đơn được tính khi khách mua trong {{loi/crm/cham_lai.py:TINH_DON}} ngày sau lần nói chuyện gần nhất, nên xem ít ngày thì đơn chưa về đủ.

:::hinh so-hieu-qua Màn Hiệu quả chăm lại
tien | [[Doanh thu nhờ chăm lại]] | Tiền từ khách được gọi, nhắn rồi mới mua. Chỉ tính khi khách đã nhận hàng.
cong | [[Công để có một đơn]] | Phải liên hệ bao nhiêu lần mới được một đơn. Càng ít càng tốt.
con | [[Còn có thể ra đơn]] | Khách vừa nói chuyện gần đây, chưa mua. Đây là chỗ nên gọi tiếp.
nhom | [[So sánh các nhóm]] | Đặt các nhóm khách cạnh nhau.
tab | Từng nhóm khách | Bấm vào để xem theo mốc chăm, lý do chưa mua, nhân viên, nguồn khách.
chot | [[Tỷ lệ chốt]] | Trong số khách đã chăm, bao nhiêu phần trăm mua.
:::

| Nhóm | Là ai |
|---|---|
| Đang theo | Đã nói chuyện, chưa mua, vẫn liên hệ đều |
| Data nguội | Chưa mua, từ {{loi/crm/cham_lai.py:NGUOI}} ngày trở lên không ai liên hệ, nay chăm lại |
| Khách cũ | Đã từng nhận hàng |
| Data mới | Khách mới vào, chỉ để so sánh |

Trong từng nhóm, dòng nào ghi Tốt là hơn mức chung, ghi Kém là thua mức chung. Dòng mờ là có dưới {{loi/crm/api_cham_lai.py:IT_MAU}} khách, chỉ nên tham khảo. Khi xem theo nhân viên, khách do quản lý chăm gom vào một dòng [[Quản lý]].

:::luu-y
Nhóm ít khách thì phần trăm dễ nhảy. Đừng khen chê một người hay đổi cả cách chăm chỉ vì vài khách.
:::

:::do
Bạn trả lời được ba câu: khách quay lại sau bao lâu, nhóm nào đáng gọi nhất, và tuần này giao ai gọi.
:::
