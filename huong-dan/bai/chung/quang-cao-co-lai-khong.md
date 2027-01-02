---
ten: Biết quảng cáo nào mang tiền về
hoi: Tiền quảng cáo có đang đẻ ra lãi không?
tom: Gắn khách, đơn về đúng chiến dịch rồi so chi phí với doanh thu đã trừ hoàn.
ai: marketing, quanly, giam_doc
man: mkt-quang-cao
tep: loi/crm/mkt_quang_cao.py, loi/web/js/mkt-quang-cao.js, loi/crm/mkt_sheet.py, loi/crm/quyen.py
tiep: tang-tat-len-camp, doc-ads-theo-ma, vi-sao-so-khac-nhau
---
Nhiều khách nhắn tin chưa chắc đã có lãi. Màn Quảng cáo ghép tiền chi với khách, đơn, doanh thu có sẵn trong CRM, rồi cho biết từng chiến dịch (gọi tắt là camp) đang lãi hay lỗ.

:::luong
Lên camp | Mỗi camp có một mã riêng
Ghi mã | Sale ghi mã camp vào ô Chiến dịch của khách
Nhập chi | Mỗi ngày ghi tiền đã chi
Đọc kết quả | Tăng, giữ, giảm hay tắt
:::

## Bước 1: Lên camp

Mở [[Kế hoạch camp]], bấm [[Lên camp mới]]. Chưa đủ thông tin vẫn lưu được, người khác vào điền tiếp.

:::hinh mkt-qc-len Mỗi phần do một người lo, thiếu gì hiện ngay
ten | [[Tên camp]] | Đặt tên dễ nhận ra. Lưu xong CRM tự cho một mã, ví dụ QC001.
thieu | Còn thiếu mấy mục | Ghi rõ thiếu gì, ai phải điền. Còn thiếu thì chưa chuyển sang Đang chạy được.
ql | Quản lý | Chọn sản phẩm, mục tiêu, ngân sách mỗi ngày, ngày bắt đầu.
media | Media | Dán link video, xem video rồi mới đánh dấu là chữ khớp với video.
qc | Quảng cáo | Tài khoản và trang sẽ chạy. Phần đối tượng không bắt buộc.
gan | [[Gắn khách về camp]] | Thêm tên khác mà Sale hay ghi, để CRM vẫn nhận ra camp này.
:::

Đủ mục rồi thì bấm vào trạng thái ở bảng camp, đổi sang Đang chạy. Nhắc Sale ghi mã camp vào ô Chiến dịch của khách mới.

## Bước 2: Nhập chi phí mỗi ngày

Bấm [[Nhập chi phí]]. Nên làm vào một giờ cố định, ví dụ đầu giờ sáng ghi cho hôm qua.

:::hinh mkt-qc-chi Một ngày, mỗi camp một ô
ngay | [[Ngày]] | Chọn đúng ngày đã chi. Không nhập được cho ngày mai.
camp | Camp đang chạy | Có mã đứng trước tên để khỏi nhầm.
tien | Số tiền | Ghi đúng số đã tiêu. Để trống rồi lưu là xóa số của ngày đó, nhật ký ghi ai xóa và bao nhiêu tiền.
luu | [[Lưu]] | Lưu một lần cho mọi camp.
:::

Đang ghi chi phí ở Google Sheet thì bấm [[Nạp chi từ Sheet]], khỏi gõ lại. Bảng cần ba cột: Ngày, Mã camp hoặc Tên chiến dịch, Chi phí. CRM cho xem trước rồi mới nạp. Số đã nhập tay thì giữ nguyên.

Số do người khác nhập thì chỉ người có quyền [[Xem chi phí, lợi nhuận quảng cáo]] sửa được.

## Bước 3: Đọc kết quả

Mở [[Hiệu quả]]. ROAS là số tiền bán được trên mỗi đồng quảng cáo.

:::hinh mkt-qc-so So ROAS với ROAS hòa vốn trước, rồi mới xem từng camp
roas | [[ROAS]] | 1,74 nghĩa là chi 1 đồng quảng cáo, bán được 1,74 đồng.
hoa | [[ROAS so với hòa vốn]] | ROAS thấp hơn mức hòa vốn là đang lỗ.
lai | [[Lợi nhuận]] | Doanh thu trừ giá vốn, trừ tiền quảng cáo. Đơn hủy, đơn hoàn không tính.
thieu | Nhắc thiếu chi phí | Còn ngày chưa nhập thì ROAS đang đẹp hơn thật. Nhập đủ rồi hãy kết luận.
gan | [[Xem và gắn]] | Khách, đơn chưa biết thuộc camp nào. Gắn một lần, lần sau CRM tự nhận.
nen | [[Nên làm]] | Lời khuyên cho từng camp, kèm lý do bên dưới.
:::

## Hiểu cột Nên làm

- **Tăng**: ROAS cao hơn hòa vốn từ 30%. Tăng ngân sách từng bước, đừng tăng gấp đôi ngay.
- **Giữ**: có lãi nhưng mỏng. Theo dõi thêm.
- **Giảm**: đang lỗ nhẹ. Bớt ngân sách, đổi video hoặc câu mở đầu.
- **Tắt**: lỗ nặng, hoặc đã chi bằng hai đơn trung bình mà chưa có đơn nào.
- **Chưa đủ số liệu**: chưa đủ {{loi/crm/mkt_quang_cao.py:DU_DON}} đơn, còn đơn thiếu món hoặc thiếu giá vốn, hoặc nhập chi phí chưa đủ ngày. Bổ sung trước khi quyết.

:::vi-du
Camp A có ROAS 3,54, hòa vốn 1,59: tăng thêm. Camp B có ROAS 1,24, hòa vốn 1,58: bán được hàng nhưng vẫn lỗ, giảm tiền và đổi video.
:::
:::luu-y
Lợi nhuận ở đây chưa trừ phí trả cho đơn vị giao hàng. Sản phẩm chưa có giá vốn, hoặc giá vốn ghi 0đ, thì CRM không đoán, mà ghi là chưa tính được.

Đơn được gán cho camp theo UTM ghi trên đơn POS Cake. Đơn không có UTM thì lấy nguồn và chiến dịch ghi ở hồ sơ khách. Mục Phân tích trong Báo cáo gán cùng cách này, nên doanh số từng camp ở hai nơi bằng nhau.

Khách thì luôn đếm theo hồ sơ khách. Camp có nhiều đơn từ UTM mà ít khách ghi camp đó thì cột [[Giá 1 khách]] để gạch ngang, vì chia ra sẽ sai.
:::
:::do
Tuần này không còn ngày nào thiếu chi phí, phần chưa gắn được camp nhỏ dần, và camp nào ghi Tắt đều đã có người xử lý.
:::
