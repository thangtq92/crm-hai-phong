---
ten: Tìm khách đang rơi khỏi quy trình
hoi: Có khách nào đang không ai chăm không?
tom: Một ô ở màn Hiệu quả chăm lại chỉ ra ba kiểu khách bị bỏ quên, bấm vào là thấy danh sách.
ai: truong_nhom, quanly
man: cham-lai, khach
tep: loi/crm/api_quy_trinh.py, loi/web/js/khach-roi.js, loi/web/js/cham-lai.js, loi/web/js/quy-trinh.js, loi/web/js/viec.js, loi/web/js/khach.js
tiep: chia-khach-cu, doc-so-moi-sang
---
Khách mất nhiều nhất không phải vì từ chối, mà vì không ai được nhắc gọi. CRM gom họ vào một ô tên [[Khách đang rơi khỏi quy trình]].

## Ba kiểu khách bị rơi

| Kiểu | Nghĩa là gì | Xử lý |
|---|---|---|
| [[Chưa ai phụ trách]] | Có khách, chưa giao cho ai và chưa có lịch | Giao hoặc chia cho sale |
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

:::do
Ô này báo mọi khách gọi được đều đã có người phụ trách và có lịch chăm.
:::
