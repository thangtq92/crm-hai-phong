---
ten: Xem hàng đi đâu, tỉnh nào hay hoàn
hoi: Xem báo cáo bản đồ ở đâu, tỉnh nào mang về nhiều tiền, tỉnh nào hay hoàn hàng?
tom: Bản đồ cho thấy tiền thu, tỷ lệ hoàn và thời gian giao của từng tỉnh. Cần số chính xác thì mở Bảng số.
ai: quanly, giam_doc, truong_nhom
man: ban-do
tep: loi/web/js/ban-do.js, loi/web/js/ban-do-3d.js, loi/crm/ban_do.py, loi/crm/api_ban_do.py, trung_tam/api_ban_do.py
tiep: so-hay-hoan, don-dang-o-dau, vi-sao-so-khac-nhau
---
Cùng một món hàng, có tỉnh giao là nhận, có tỉnh hoàn liên tục. Màn Bản đồ giao hàng chỉ ra những nơi đó để bạn biết chỗ nào nên bán thêm, chỗ nào cần gọi xác nhận kỹ trước khi gửi.

## Bước 1: Nhìn cả nước

:::hinh so-ban-do Đọc cột bên trái trước, rồi mới nhìn bản đồ
ky | Khoảng ngày | Lúc mở là 90 ngày. Đơn tính theo ngày giao xong hoặc ngày hoàn.
so | Ba số chính | Tiền thu, tỷ lệ hoàn, thời gian giao. Bấm số nào thì bản đồ tô màu theo số đó.
ds | Bảng xếp hạng | Xếp theo [[Tỉnh]], [[Kênh]] hoặc [[Hãng]] giao hàng.
chay | Nút chạy | Xem lại xe hàng chạy theo từng ngày.
truc | Dải ngày | Bấm hoặc kéo để chỉ xem một đoạn ngày. Bấm [[Cả kỳ]] để quay lại.
tab | [[Bảng số]] | Mở khi cần con số chính xác.
:::

Muốn di chuyển bản đồ thì kéo, muốn phóng to thì lăn chuột, muốn xoay thì giữ chuột phải rồi kéo.

## Bước 2: Xem một tỉnh

Bấm vào tỉnh trên bản đồ hoặc trong bảng xếp hạng. Cột trái đổi sang số riêng của tỉnh đó. Xem xong bấm [[Toàn quốc]] để quay lại.

- Tỉnh có dấu chấm than đỏ: hoàn cao hơn hẳn mức chung, nên xem trước.
- Tỉnh ghi "ít đơn": chưa đủ đơn để nói cao hay thấp, đừng vội kết luận.

:::vi-du
Một tỉnh có 60 đơn, hoàn 12 đơn, tức 20%, trong khi cả nước hoàn 6%. Việc nên làm: gọi xác nhận mọi đơn đi tỉnh đó trước khi gửi, và thử đổi hãng giao trong hai tuần rồi so lại.
:::

## Bước 3: Lấy số chính xác

:::hinh so-ban-do-bang Thẻ Bảng số
theo | Theo tỉnh | Đổi sang Theo kênh hoặc Theo hãng nếu cần.
dong | Dòng tổng | Cộng tất cả các tỉnh trong khoảng ngày đang chọn.
hoan | Tên cột | Bấm vào [[Tiền thu]], [[Tỷ lệ hoàn]] để xếp từ cao xuống thấp.
:::

Có thể lọc riêng một kênh bán hoặc một hãng giao ngay trên bảng.

## Xem bản đồ của mọi dự án

Ở khu Quản trị, nhóm Điều hành cũng có màn Bản đồ giao hàng, gộp các dự án bán hàng vào một chỗ.

:::hinh ban-do-chung Chọn tất cả hoặc một dự án
xem | Ba thẻ | Bản đồ, [[Bảng số]] và [[Nguồn số]].
ky | Khoảng ngày | Dùng chung cho mọi dự án.
da | [[Tất cả dự án]] | Bấm tên một dự án để xem riêng dự án đó.
tien | Tiền thu | Cộng các dự án đang chọn.
hoan | Tỷ lệ hoàn | Tính trên các dự án đang chọn.
chay | Tốc độ chạy | Xem xe hàng chạy nhanh hay chậm.
:::

Chủ hệ thống thấy mọi dự án bán hàng. Lãnh đạo, Kế toán chỉ thấy dự án mình tham gia. Dự án nào chưa lấy được số thì màn ghi rõ tên, tổng chưa gồm dự án đó.

## Khi thấy số lạ

Mở thẻ [[Nguồn số]]. Ở đó ghi số lấy từ đâu, phần nào còn thiếu và so với Báo cáo.

- Đơn không đọc được tỉnh từ địa chỉ vẫn tính vào tổng, chỉ không vẽ lên bản đồ.
- Ô thời gian giao ghi "chưa có" nghĩa là đơn chưa ghi giờ gửi và giờ giao, không phải bằng 0.
- Xe xuất phát sai chỗ thì bấm [[Vị trí kho]] để nhập nơi gửi hàng. Chưa nhập thì xe đi từ Hà Nội.

:::do
Bạn nêu được một tỉnh nên bán thêm và một tỉnh cần gọi xác nhận kỹ hơn.
:::
