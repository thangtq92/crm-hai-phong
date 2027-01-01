# Luồng toc-do: chữ cần chép vào tệp chung

## BAN-TIEP.md, mục Cập nhật
- Danh sách đơn khi xem mọi ngày và danh sách khách của từng nhân viên mở nhanh hơn. Số liệu, cách tính không đổi. [màn: don, khach; dự án: tat-ca]

## loi/GIAO-KEO.md, mục Sổ tính sẵn
- `don_so.ma_ban` có hai đường đọc cho cùng một kết quả: lọc hẹp thì đi từ `don_so`, xem gần như mọi đơn (`rong`) thì đi từ dòng hàng theo chỉ mục `d_ma2`. Điều kiện khi không lọc gì viết bằng `don_so.CA_SO` để các màn dùng chung kết quả đang nhớ. Kiểm: `loi/kiem_tra.py duong_doc`.

## Số đo, cho MO-RONG.md mục 3 nếu cần
Kho thử tạo riêng để đo, không phải số liệu thật: 100.000 đơn, 25.000 khách, 400 mã, khoảng 175.000 dòng hàng. Mili giây CPU, số giữa của 15 vòng cũ và mới xen kẽ, kho msmile. Kho an-cung cho kết quả tương tự.

| Màn | Trước | Sau |
|---|---|---|
| Đơn hàng, mọi ngày, quản lý | 357 | 157 |
| Đơn hàng, mọi ngày, nhân viên | 174 | 147 |
| Đơn hàng, 30 ngày | 47 | 47 |
| Khách, nhân viên, có đếm nhóm | 18,0 | 6,3 |
| Khách, quản lý | 7,8 | 7,7 |
| Bàn điều hành, vừa xem Đơn hàng xong | 65 | 51 |
| Bàn điều hành, chỉ có việc thay đổi | 41 | 22 |
| Bàn điều hành 30 ngày, tính lại từ đầu | 223 | 210 |
| Báo cáo, chỉ có việc thay đổi | 23 | 10 |

## Lúc đưa lên
Lần mở đầu của mỗi dự án lâu hơn một lần vì sửa `don_so.py` làm sổ tính sẵn dựng lại, cộng đổi hai chỉ mục. Đo ở kho 100.000 đơn: 9 tới 11 giây, các lần sau 0,8 tới 0,9 giây.
