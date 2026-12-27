---
ten: Mở CRM cho một công ty thuê phần mềm
hoi: Có công ty muốn thuê CRM, mở cho họ thế nào và quản gói ra sao?
tom: Tạo tên miền, kiểm đạt rồi bấm khởi tạo. Mỗi công ty có CRM và dữ liệu riêng, chủ công ty tự đặt mật khẩu bằng link kích hoạt.
ai: giam_doc
man: khach-thue
tep: trung_tam/web/js/khach-thue.js, trung_tam/khach_thue.py, trung_tam/goi_thue.py
tiep: tai-khoan-du-an, ai-xem-duoc-gi, giu-ban-sao-du-lieu
---
Mỗi công ty thuê dùng một CRM riêng, dữ liệu để riêng. Người của công ty này không vào được công ty kia, và màn quản lý này cũng không xem được khách hàng hay đơn hàng của họ. Chỉ [[Chủ hệ thống]] thấy màn Khách thuê phần mềm.

## Mở CRM cho khách mới

1. Ở nơi quản lý tên miền, thêm bản ghi A cho tên của khách, ví dụ `hoasen`, trỏ về máy chủ CRM.
2. Mở màn Khách thuê phần mềm, bấm [[Thêm khách]].
3. Gõ [[Tên công ty]]. Tên này hiện ở trang đăng nhập, menu và logo của khách.
4. Gõ phần đầu tên miền rồi bấm [[Kiểm tên miền]]. Bước nào chưa đạt thì CRM nói rõ cần sửa gì.
5. Chọn [[Gói]], [[Số người dùng]], ngày hết hạn.
6. Bấm [[Khởi tạo]]. CRM hiện link kích hoạt, bấm [[Chép]] rồi gửi cho chủ công ty.

:::hinh kt-them Thêm một công ty thuê
ten | [[Tên công ty]] | Hiện ở trang đăng nhập, menu và logo của khách.
mien | [[Kiểm tên miền]] | Kiểm tên đã trỏ đúng máy chủ chưa, còn khai báo cũ không.
goi | [[Gói]] và [[Số người dùng]] | Đủ số người thì khách không thêm được nữa, cho tới khi nâng gói.
han | [[Dùng tới hết ngày]] | Quá ngày này khách chỉ xem và tải được.
:::

:::luu-y
Link kích hoạt chỉ hiện một lần, dùng được một lần, trong 7 ngày. Quên chép thì mở nút ba chấm ở dòng của khách, chọn [[Cấp lại link kích hoạt]].
:::

:::do
Dòng của khách chuyển sang [[Đang chạy]]. Mở nút ba chấm, chọn [[Kiểm tên miền]] thấy đủ năm bước đạt là gửi link được.
:::

## Theo dõi gói và hạn dùng

:::hinh kt-ds Màn Khách thuê phần mềm
o | Bốn ô đầu màn | Mấy khách đang chạy, sắp hết hạn, quá hạn, máy chủ còn nhận thêm được mấy khách.
tt | Tình trạng | Đang chạy, đang khóa hay khởi tạo chưa xong.
nguoi | Người dùng | Số tài khoản đang mở trên số người của gói.
han | Hạn dùng | Khách sắp hết hạn nằm trên cùng.
sua | [[Sửa gói]] | Gia hạn, thêm người. Lưu xong có hiệu lực sau vài giây.
:::

| Lúc nào | Khách thấy gì |
|---|---|
| Còn {{trung_tam/goi_thue.py:NHAC}} ngày | Chủ công ty thấy dòng nhắc trên đầu trang |
| Quá hạn | Cả công ty vẫn đăng nhập, xem, tải dữ liệu, nhưng không ghi thêm được |
| Gia hạn xong | Dùng tiếp ngay, dữ liệu còn nguyên |

## Tạm khóa một khách

Mở nút ba chấm ở dòng của khách, chọn [[Khóa khách này]]. Cả công ty không vào được cho tới khi bấm [[Mở lại]]. Dữ liệu vẫn giữ nguyên, màn này không có nút xóa.

CRM tự sao lưu từng khách mỗi đêm. Cần bản sao ngay, ví dụ trước khi khách nạp dữ liệu lớn, thì bấm [[Sao lưu ngay]].
