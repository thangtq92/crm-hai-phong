---
ten: Đọc các tab Doanh số, Khách hàng, Nhân sự, Hội thoại
hoi: Báo cáo có nhiều tab, muốn biết chuyện gì thì mở tab nào?
tom: Mỗi tab trả lời một câu hỏi: tiền từ đâu, khách nào sắp mất, ai cần kèm, khách đang ngại điều gì.
ai: quanly, giam_doc, truong_nhom
man: bao-cao
tep: loi/web/js/bc-doanh-so.js, loi/web/js/bc-khach-hang.js, loi/web/js/bc-nhan-su.js, loi/web/js/bc-hoi-thoai.js, loi/web/js/bc-tong-quan.js, loi/web/js/bao-cao.js, loi/crm/bc_doanh_so.py, loi/crm/bc_khach_hang.py, loi/crm/bc_nhan_su.py, loi/crm/bc_hoi_thoai.py
tiep: doc-so-moi-sang, khach-moi-bi-nguoi, xu-ly-don-hoan, vi-sao-so-khac-nhau
---
Mở báo cáo mà không có câu hỏi thì xem xong vẫn không biết làm gì. Chọn câu hỏi trước, rồi mở đúng một tab.

| Bạn muốn biết | Mở tab |
|---|---|
| Tiền đến từ đâu, vì sao mất đơn | Doanh số |
| Khách nào đáng gọi, khách nào sắp mất | Khách hàng |
| Ai bán tốt, ai cần kèm | Nhân sự |
| Khách đang ngại gì, nên gọi giờ nào | Hội thoại |

Mỗi tab có một quyền riêng. Không thấy tab nào là vai trò của bạn chưa được mở tab đó.

## Tab Doanh số: tiền đến từ đâu

:::hinh bc-doanh-so Đọc hàng ô số trước, rồi mới kéo xuống
ky | Khoảng ngày | Mọi số bên dưới tính theo khoảng này.
nv | Chọn nhân viên | Xem cả đội hoặc riêng một người.
dt | [[Doanh thu]] | Kèm mức tăng giảm so với kỳ trước.
thu | [[Đã thu tiền]] | Phần tiền đã về. Cách xa doanh thu là còn nhiều đơn chưa thu.
tb | [[Trung bình mỗi đơn]] | Giảm thì nghĩ tới mời khách mua thêm món.
huy | [[Hủy, hoàn về trong kỳ]] | Tăng nhanh thì đọc phần lý do bên dưới.
:::

Kéo xuống để trả lời từng câu:

- [[Khách mới hay mua lại]]: doanh thu đang dựa vào khách mới hay khách cũ. Mua lại là mua vào một ngày sau ngày đầu, nhiều đơn trong cùng ngày là một lần mua.
- [[Khách đến từ nguồn nào]], [[Thứ nào bán tốt]]: nên dồn người và tiền vào đâu.
- [[Vì sao hủy, hoàn về trong kỳ]]: lý do nào nhiều nhất thì sửa khâu đó trước.
- [[Đơn chưa thu tiền]]: bấm vào để đòi từng đơn. Đơn đang chờ xác nhận chuyển khoản có dòng riêng bên dưới.
- [[Giảm giá]]: đang cho đi bao nhiêu tiền để chốt đơn.

## Tab Khách hàng: ai sắp mất, ai nên gọi

:::hinh bc-khach-hang Nhóm khách đã mua là chỗ ra việc nhanh nhất
moi | [[Khách mới]] | Số khách vào trong kỳ.
lau | [[Lâu chưa liên hệ]] | Khách từ 30 ngày chưa ai nói chuyện.
nguon | [[Nguồn khách]] | Nguồn nào nhiều khách, nguồn nào ra đơn.
nhom | [[Nhóm khách đã mua]] | Bấm một nhóm để mở danh sách khách của nhóm đó.
nhac | [[Nên nhắc mua lại]] | Nhóm nên gọi trước, khách còn nhớ mình.
ly | [[Lý do chưa mua]] | Khách đang vướng điều gì nhiều nhất.
:::

Nhóm khách đã mua đi từ tốt tới nguội: [[Khách tốt]], [[Mới mua]], [[Nên nhắc mua lại]], [[Sắp mất]], [[Đã nguội]]. Gọi nhóm nên nhắc và nhóm sắp mất trước. Để tới lúc đã nguội thì kéo lại khó hơn nhiều. Khách đưa từ sổ cũ sang chỉ có số tổng cũng tính là đã mua, nhưng không có ngày mua thì chưa xếp vào nhóm nào.

Dưới {{loi/crm/bc_khach_hang.py:IT_MAU}} khách thì CRM chỉ đếm số khách, không nói tỷ lệ, vì ít quá dễ hiểu sai.

## Tab Nhân sự: ai cần kèm, kèm chỗ nào

:::hinh bc-nhan-su So từng người với mức trung bình của đội
dt | [[Doanh thu cả đội]] | Con số chung trước khi nhìn từng người.
hang | [[Xếp hạng]] | Vạch đứng là trung bình đội. Thanh màu cam là dưới mức đó.
chon | Đổi cách xếp | Xếp theo doanh thu, tỷ lệ chốt, tiền mỗi khách, số đơn hay giá trị đơn.
y | [[Cần để ý]] | Ai đang chậm ở khâu nào, ghi thành câu.
ct | [[Chi tiết từng người]] | Ba phần: bán hàng, chăm khách, chất lượng.
it | Nhãn ít khách | Người này có ít khách quá, tỷ lệ chưa nói lên điều gì.
:::

Đừng chỉ nhìn doanh thu. Hai người cùng doanh thu, một người được chia nhiều khách gấp đôi thì người đó mới cần kèm. Xem [[Mỗi khách]] để biết.

Bấm tên một người để mở trang riêng: so với trung bình đội, lịch liên hệ 12 tuần, những lần xin giảm giá.

Người không được xem cả đội thì chỉ thấy số của mình. Mức trung bình của đội hiện khi có đủ {{loi/crm/bc_nhan_su.py:KIN}} người có số, để không ai đoán ra số của đồng nghiệp.

## Tab Hội thoại: khách đang ngại điều gì

:::hinh bc-hoi-thoai Số lần liên hệ, giờ dễ gặp và điều khách hay nói
lan | [[Lần liên hệ]] | Cả đội đã gọi, nhắn bao nhiêu lần.
nghe | [[Khách nghe máy]] | Thấp thì đổi giờ gọi trước khi đổi lời nói.
ghi | [[Ghi chú đủ ý]] | Ghi chú có từ {{loi/crm/bc_hoi_thoai.py:TU_RO}} từ trở lên.
gio | [[Giờ nào dễ gặp khách]] | Ô đậm là giờ khách hay nghe máy. Ô trống là chưa đủ cuộc gọi.
ly | [[Lý do khách chần chừ]] | Điều cần chuẩn bị câu trả lời trước.
nhac | [[Khách hay nhắc]] | Đếm trong ghi chú của nhân viên. Bấm để đọc đúng các ghi chú đó.
:::

Hai phần cuối đáng đọc mỗi tuần: [[Tiêu chí hay mất điểm]] cho biết nên luyện gì cho đội, [[Sự cố khách nhắc tới]] cho biết lỗi nào đang lặp lại.

Phần này đọc từ ghi chú nhân viên viết. Ghi chú sơ sài thì báo cáo cũng nghèo theo.

:::vi-du
Doanh thu tuần này giảm. Tab Doanh số cho thấy số đơn giảm, tiền mỗi đơn vẫn đều. Tab Hội thoại cho thấy khách nghe máy ít hẳn, mà giờ dễ gặp là 19 giờ tới 21 giờ. Việc nên làm là dời giờ gọi sang buổi tối một tuần rồi xem lại.
:::

## Nhắc trước khi kết luận

- So hai kỳ dài bằng nhau. Tuần này mới có ba ngày thì đừng so với cả tuần trước.
- Kỳ quá ít đơn, ít khách thì chọn khoảng ngày dài hơn.
- Thấy số khác màn khác thì đọc [Vì sao số khác nhau](vi-sao-so-khac-nhau) trước khi báo sai.

:::do
Mỗi lần xem báo cáo, bạn viết ra được một việc, một người làm và một ngày xem lại.
:::
