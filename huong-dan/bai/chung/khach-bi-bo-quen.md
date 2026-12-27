---
ten: Tìm khách đang rơi khỏi quy trình
hoi: Có khách nào đang không ai chăm không?
tom: Một ô ở màn Hiệu quả chăm lại chỉ ra ba kiểu khách bị bỏ quên, bấm vào là thấy danh sách.
ai: truong_nhom, quanly
man: cham-lai, khach
tep: loi/web/js/ho-so.js, loi/crm/api_quy_trinh.py, loi/web/js/khach-roi.js, loi/web/js/cham-lai.js, loi/web/js/quy-trinh.js, loi/web/js/viec.js, loi/web/js/khach.js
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
| [[Quá hạn chưa gọi]] | Có việc, đã qua ngày mà chưa làm | Nhắc người phụ trách, hoặc giao lại |

## Làm mỗi sáng, chừng năm phút

1. Mở màn Hiệu quả chăm lại. Ô này cũng có ở Cài đặt, mục Quy trình chăm lại.
2. Bấm vào con số để xem đúng những khách đó.
3. Xử lý Quá hạn trước, vì đây là khách đã được hẹn.
4. Ở Việc hôm nay, bấm tên người có dòng [[Đang dồn việc quá hạn]] để biết ai cần san bớt việc.

:::luu-y
Quá hạn dồn ở một người thường do khách nhiều quá sức, không hẳn do lười. Xem số khách người đó đang giữ trước khi nhắc.
:::

## Tìm và giao khách ở màn Khách hàng

:::hinh ban-khach Chọn nhóm, lọc, rồi giao cho sale
nhom | Nhóm khách | Bấm một ô để chỉ xem nhóm đó.
tim | Tìm trong danh sách | Gõ tên hoặc số điện thoại.
loc | [[Lọc]] | Lọc theo người phụ trách, trạng thái, việc quá hạn.
chon | Ô chọn | Đánh dấu nhiều khách rồi bấm [[Giao khách]]. Giao cho nhiều người thì ai đang ít khách nhận nhiều hơn.
viec | [[Việc tiếp theo]] | Ô này trống là khách không ai được nhắc gọi.
phu | [[Phụ trách]] | Người đang giữ khách.
:::

## Mở hồ sơ một khách

Bấm vào tên khách để biết đã nói gì, mua gì và cần làm gì tiếp.

:::hinh ban-ho-so Đọc việc tiếp theo trước, rồi mới gọi
ten | Khách là ai | Tên, số, trạng thái, người phụ trách, tỷ lệ hoàn hàng.
tiep | [[Việc tiếp theo]] | Việc CRM đang nhắc. Gọi, lên đơn, dời ngày ngay ở đây.
nhanh | Ghi nhanh | Chạm một kết quả là mở phần ghi, không phải quay lại Việc hôm nay.
tab | Các phần | Lịch sử, đơn hàng, việc, sự cố của riêng khách này.
gan | [[Gần đây]] | Những lần nói chuyện gần nhất và ai đã nói.
:::

:::do
Ô này báo mọi khách gọi được đều đã có người phụ trách và có lịch chăm.
:::
