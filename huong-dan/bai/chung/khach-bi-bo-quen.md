---
ten: Tìm khách đang rơi khỏi quy trình
hoi: Có khách nào đang không ai chăm không?
tom: Một ô ở màn Hiệu quả chăm lại chỉ ra ba kiểu khách bị bỏ quên, bấm vào là thấy danh sách.
ai: truong_nhom, quanly
man: cham-lai, khach
tep: loi/crm/nguon/pk_chat.py, loi/web/js/ho-so.js, loi/web/js/khach-360.js, loi/crm/khach_360.py, loi/crm/khach_360_goi_y.py, loi/crm/api_quy_trinh.py, loi/web/js/khach-roi.js, loi/web/js/cham-lai.js, loi/web/js/quy-trinh.js, loi/web/js/viec.js, loi/web/js/khach.js, loi/web/js/mat-khach.js, loi/crm/quyen.py, loi/crm/api_khach.py
tiep: chia-khach-cu, doc-so-moi-sang
---
Khách mất nhiều nhất không phải vì từ chối, mà vì không ai được nhắc gọi. CRM gom họ vào một ô tên [[Khách đang rơi khỏi quy trình]].

## Ba kiểu khách bị rơi

:::hinh ban-roi Bấm vào con số để xem đúng những khách đó
chua | [[Khách chờ chia]] | Số này lớn hơn 0 thì giao khách ngay trong ngày.
trong | [[Đã giao nhưng trống lịch]] | Nguy hiểm nhất, vì nhìn qua tưởng đã có người lo.
qua | [[Quá hạn chưa gọi]] | Có lịch rồi, chỉ cần người gọi.
:::

| Kiểu | Nghĩa là gì | Xử lý |
|---|---|---|
| [[Khách chờ chia]] | Khách gọi được, chưa giao cho ai và chưa có lịch | Giao hoặc chia cho sale |
| [[Đã giao nhưng trống lịch]] | Có người phụ trách nhưng không việc nào nhắc gọi | Đặt việc tiếp theo |
| [[Quá hạn chưa gọi]] | Có việc gọi, nhắn đã qua ngày mà chưa làm. Việc theo dõi giao hàng không tính ở đây | Nhắc người phụ trách, hoặc giao lại |

## Làm mỗi sáng, chừng năm phút

1. Mở màn Hiệu quả chăm lại, hoặc Cài đặt, mục Quy trình chăm lại. Số nào còn khách thì có màu đỏ, bằng 0 thì màu nhạt.
2. Bấm vào con số để xem đúng những khách đó.
3. Xử lý Quá hạn trước, vì đây là khách đã được hẹn. Còn khách chờ chia thì bấm [[Chia khách cho sale]].
4. Ở Việc hôm nay, bấm tên người có dòng [[Đang dồn việc quá hạn]] để biết ai cần san bớt việc.

:::luu-y
Quá hạn dồn ở một người thường do khách nhiều quá sức, không hẳn do lười. Xem số khách người đó đang giữ trước khi nhắc.
:::

## Tìm và giao khách ở màn Khách hàng

:::hinh ban-khach Chọn nhóm, lọc, rồi giao cho sale
nhom | Nhóm khách | Bấm một ô để chỉ xem nhóm đó.
tim | Tìm trong danh sách | Gõ tên hoặc số điện thoại.
loc | [[Lọc]] | Lọc theo người phụ trách, trạng thái, việc quá hạn, hoặc khách đang có sự cố.
chon | Ô chọn | Đánh dấu nhiều khách rồi bấm [[Giao khách]]. Giao cho nhiều người thì ai đang ít khách nhận nhiều hơn.
viec | [[Việc tiếp theo]] | Ô này trống là khách không ai được nhắc gọi.
phu | [[Phụ trách]] | Người đang giữ khách.
:::

Mỗi lượt giao được tối đa {{loi/crm/api_khach.py:TOI_DA_CHON}} khách.

:::luu-y
Người có quyền [[Xóa khách]] xóa được hồ sơ tạo nhầm. Xóa là mất hẳn, không lấy lại từ màn này được. Khách đã có đơn thì không xóa được. Dự án có hội thoại Page thì hội thoại không xóa theo khách: mỗi tin còn giữ {{loi/crm/nguon/pk_chat.py:GIU}} ngày kể từ lúc nhắn rồi tự xóa. Hộp xác nhận xóa cũng ghi điều này.
:::

## Mở hồ sơ một khách

Bấm vào tên khách để biết đã nói gì, mua gì và cần làm gì tiếp.

:::hinh ban-ho-so Đọc ô Nên làm tiếp trước, rồi mới gọi
ten | Khách là ai | Tên, số, trạng thái, người phụ trách, tỷ lệ hoàn hàng.
tiep | [[Nên làm tiếp]] | Việc CRM đang nhắc và lời gợi ý cho khách này. Gọi, nhắn, lên đơn, dời hẹn ngay ở đây.
nhanh | Ghi nhanh | Chạm một kết quả là mở phần ghi, không phải quay lại Việc hôm nay. Không thấy kết quả cần chọn thì bấm [[Kết quả khác]].
tab | Các phần | Lịch sử, đơn hàng, việc, sự cố của riêng khách này.
gan | [[Gần đây]] | Những lần nói chuyện gần nhất và ai đã nói.
:::

Bấm [[Nhắn]] để nhắn khách. Khách đã nhắn Page thì có [[Nhắn tin qua Pancake]] và [[Nhắn tin qua hội thoại trên CRM]], bấm là mở đúng hội thoại gần nhất của khách đó. Chưa có hội thoại, hoặc hội thoại do người khác giữ, thì chỗ này là [[Tìm hội thoại trên Page]].

Khách không nhu cầu hoặc từ chối liên hệ thì hồ sơ ghi [[Vì sao dừng]]. Sửa hồ sơ, đổi [[Đồng ý liên hệ]] sang Từ chối thì phải chọn một lý do mới lưu được.

## Xem khách 360 độ trước khi gọi

Trong hồ sơ, bấm phần [[360 độ]]. Mua hàng, tin nhắn, cuộc gọi, hoàn hàng và lịch chăm nằm chung một chỗ. Ô [[Hoàn hàng]] có chữ "theo đơn trong CRM" là POS Cake chưa đếm số này, nên cột Tỷ lệ hoàn ở Khách hàng và Đơn hàng để trống.

1. Đọc tối đa ba việc nên làm ở trên cùng. Bấm [[Vì sao]] để xem đúng tin nhắn, đơn hay cuộc gọi dẫn tới lời gợi ý, bấm tiếp để mở chỗ gốc.
2. Xem [[Sở thích, thói quen]]: màu, size, mức giá, giờ khách hay rảnh. Bấm vào từng ô để xem lấy từ đâu.
3. Xem [[Khách ngại gì]] để chuẩn bị câu trả lời trước khi gọi.
4. Có trang Facebook của khách thì bấm [[Thêm link]] rồi dán vào. CRM không tự tìm trang cá nhân của khách.

Lời nhắn soạn sẵn chỉ để chép, CRM không tự gửi. Phần nào chưa có số liệu thì CRM để trống, không đoán. [[Nhịp mua]] chỉ tính các đơn khách đã nhận.

:::do
Ô này báo mọi khách gọi được đều đã có người phụ trách và có lịch chăm.
:::
