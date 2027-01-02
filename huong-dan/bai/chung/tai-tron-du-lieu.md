---
ten: Tải trọn dữ liệu công ty về máy
hoi: Muốn giữ một bản khách, đơn bằng Excel, hoặc không dùng CRM nữa thì lấy dữ liệu ra sao?
tom: Bấm một nút, gõ lại mật khẩu, nhận một tệp có đủ khách, đơn, món, việc, sản phẩm của mọi dự án.
ai: giam_doc
man: cai-dat-ht
tep: trung_tam/web/js/roi-di.js, trung_tam/goi_roi_di.py, loi/crm/goi_ra.py, trung_tam/web/js/cai-dat-ht.js
tiep: giu-ban-sao-du-lieu, cai-dat-he-thong
---
Dữ liệu là của công ty bạn. Lúc nào cần cũng lấy về được, kể cả khi gói phần mềm đã hết hạn.

Phần này nằm ở Cài đặt hệ thống, mục [[Tải dữ liệu]]. Chỉ Chủ công ty tải được. Người khác thử thì bị từ chối và CRM ghi vào nhật ký.

:::hinh ht-tai-du-lieu Mục Tải dữ liệu
muc | [[Tải dữ liệu]] | Mục cuối trong Cài đặt hệ thống.
mk | [[Mật khẩu của bạn]] | Mật khẩu đang dùng để đăng nhập CRM.
tao | [[Tạo và tải]] | Bấm xong vẫn dùng CRM bình thường trong lúc chờ.
:::

## Lấy dữ liệu về

1. Mở Cài đặt hệ thống, chọn [[Tải dữ liệu]].
2. Bấm [[Tải trọn dữ liệu]], nhập mật khẩu của bạn rồi bấm [[Tạo và tải]].
3. Chờ CRM gom xong. Tệp tự tải về máy đang mở. Không thấy thì bấm [[Tải về máy]].
4. Mở tệp .zip vừa tải. Mỗi dự án là một tệp Excel riêng, việc giao trong công ty nằm ở tệp viec-duoc-giao.

Dưới nút tải có số dòng của từng bảng. So với số ở màn Khách hàng, Đơn hàng để chắc là đủ.

Mỗi gói giữ trên máy chủ một giờ rồi tự xóa, tải lại được tối đa {{trung_tam/goi_roi_di.py:MOI_GOI}} lần. Trong 24 giờ tạo được {{trung_tam/goi_roi_di.py:MOI_NGAY}} gói, tính chung cả công ty. Chỉ tải được ở đúng lần đăng nhập đã tạo gói. Đã đăng xuất hoặc sang máy khác thì tạo gói mới.

## Trong tệp có gì, không có gì

| Có | Không có |
|---|---|
| Khách hàng, kể cả khách cũ chưa chăm | Mật khẩu, khóa kết nối |
| Đơn hàng và từng món trong đơn | Tin nhắn, lịch sử chăm khách |
| Việc ở mọi trạng thái | Ảnh và tệp đính kèm |
| Sản phẩm, kể cả hàng ngừng bán | Hồ sơ nhân sự, chấm công, lương |

Dự án dịch vụ thì có khách mục tiêu, hợp đồng, đợt thanh toán, việc và sản phẩm. Dòng đã xóa trên CRM không có trong tệp.

Tải xong, dữ liệu trong CRM vẫn còn nguyên.

:::luu-y
Trong tệp có tên và số điện thoại khách. Cất ở máy công ty, đừng gửi qua Zalo hay email. Mọi Chủ công ty đều nhận được chuông khi có người tạo gói. Không phải người của mình làm thì đổi mật khẩu ngay.
:::

## Màn báo còn thiếu dữ liệu

CRM không đọc được dữ liệu của một dự án thì vẫn giao phần còn lại, ghi rõ thiếu dự án nào. Báo đơn vị cung cấp phần mềm, sửa xong thì tạo gói mới.

:::do
Mở được tệp Excel, chữ tiếng Việt đúng dấu, số dòng khách khớp với số trên màn Tải dữ liệu.
:::
