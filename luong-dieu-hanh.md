# Luồng dieu-hanh: chữ cho người ghép (KH-05, KH-25)

## BAN-TIEP.md, mục Cập nhật
- Khách thuê phần mềm: thêm cột Dùng gần nhất, số người dùng trong 7 ngày và ô lọc Cần hỏi thăm cho khách không ai vào 7 ngày. [màn: khach-thue; dự án: trung-tam]
- Khách thuê phần mềm: thêm cột AI tháng này (tiền, lượt, token) của từng khách, báo khi có dự án dùng tới 80% trần AI trong ngày. [màn: khach-thue; dự án: trung-tam]
- Khách thuê phần mềm: đổi chữ Người dùng thành tài khoản đang mở, người liên hệ hiện thẳng dưới tên công ty. [màn: khach-thue; dự án: trung-tam]

## ban-cat/chot.py, ngay sau dòng khach_mau_kiem.py
bo_kiem.append(('Khách thuê: lần dùng, cần hỏi thăm, tiền AI', B, r'trung_tam\kiem\khach_ds_kiem.py', [], 0))

## trung_tam/DOC.md, mục API khách thuê
GET /tt/api/khach-thue: loc nhận thêm `hoi`. Mỗi khách thêm:
- `lan_dung`: ngày ISO; '' là chưa ai vào; null là chưa có số. `dung_7`: số người dùng 7 ngày, tính cả hôm nay, hoặc null. `hoi`: true/false.
- `ai`: null, hoặc {lan, vao, ra, usd, thieu, hong, pt, ngay_80} của tháng này. thieu: lần gọi chưa có giá. hong: số dự án không đọc được. pt: phần trăm trần ngày cao nhất hôm nay, null nếu số của hôm trước. ngay_80: số ngày trong tháng tới 80% trần, so với trần đang đặt.
- `dem` thêm `hoi` và `ai` {lan, vao, ra, usd, thieu, hong, chua}, tính trên mọi trang. chua: số khách chưa có số.
Trần AI chỉ có theo ngày và theo từng dự án; chưa có trần tháng cho cả khách.

## Việc phải làm trên máy chủ
Chương trình ở /usr/local/sbin/khach-crm và /usr/local/lib/crm-khach không tự lên theo bản mới. Phải chạy lại ban-cat/khach/cai.sh thì cột mới mới có số, trước đó hiện Chưa có số.
