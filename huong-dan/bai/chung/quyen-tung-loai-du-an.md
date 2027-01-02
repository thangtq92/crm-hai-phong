---
ten: Phân quyền theo từng loại dự án
hoi: Dự án của tôi có những vai trò nào, mỗi vai thấy gì và làm được gì?
tom: Xác định dự án thuộc loại nào, chọn vai trò theo bảng của loại đó, rồi mở màn Phân quyền để xem bảng đang dùng thật của dự án.
ai: quanly, giam_doc, truong_nhom
man:
tep: loi/crm/quyen.py, loi/crm/dv_quyen.py, du_an/msmile/du_an.json, du_an/an-cung/du_an.json, du_an/eia/du_an.json, loi/web/js/phan-quyen.js, loi/web/js/cai-dat.js
tiep: ai-xem-duoc-gi, dung-chung-moi-du-an, tai-khoan-du-an
---
Mỗi dự án có bộ vai trò riêng. Một người có thể là [[Trưởng nhóm]] ở dự án này và Marketing ở dự án khác, quyền không lẫn sang nhau.

## Ba lớp quyền, đi từ ngoài vào trong

:::luong
Vai hệ thống | Mở được màn quản trị nào của công ty. Nhân viên bình thường là Thành viên, không vào khu quản trị.
Được vào dự án nào | Đặt ở màn Tài khoản. Không được thêm vào dự án thì không thấy dự án đó.
Vai trò trong dự án | Thấy màn nào, sửa được gì trong dự án đó. Bài này nói về lớp thứ ba.
:::

Hai lớp đầu xem bài [Phần dùng chung cho mọi dự án](dung-chung-moi-du-an).

## Dự án của bạn thuộc loại nào

| Loại | Nhận ra bằng cách | Bảng quyền |
|---|---|---|
| Bán hàng | Menu có Đơn hàng, Khách hàng, Việc hôm nay | Mục Dự án bán hàng |
| Bán hàng có quản lý quảng cáo | Như trên, thêm màn Tăng, tắt, lên camp và Khai thác khách | Mục Dự án bán hàng, cộng mục phần thêm |
| Dịch vụ | Menu có Kế hoạch và hạng mục, Chờ duyệt, Hợp đồng. Không có Đơn hàng | Mục Dự án dịch vụ |

:::luu-y
Các bảng dưới đây là quyền ban đầu của mỗi vai trò. Quản lý dự án có thể đã bật tắt lại. Vai Quản lý, quyền xem cả đội, xuất danh sách khách và đặt trần tiền thì chỉ Chủ hệ thống cấp. Muốn biết quyền đang dùng thật, mở Cài đặt, mục [[Phân quyền]] rồi bấm [[So sánh]].
:::

:::hinh ht-so-sanh So sánh quyền đang dùng thật giữa các vai trò
ss | [[So sánh]] | Đặt mọi vai trò của dự án cạnh nhau.
khac | [[Chỉ hiện chỗ khác nhau]] | Bật lên thì chỉ còn những quyền mà các vai trò khác nhau.
vai | Tên vai trò | Bấm vào tên để mở vai trò đó ra sửa.
:::

## Người làm không tự duyệt việc của mình

Người đặt giá, soạn phiếu nhập kho, viết bài đăng không tự duyệt phần đó khi còn người khác duyệt được. Nên cấp quyền duyệt cho ít nhất hai người. Dự án chỉ có một người duyệt được thì người đó tự duyệt, Nhật ký có ghi lại.

## Dự án bán hàng

{{quyen:ban-hang:vai}}

{{quyen:ban-hang:quyen}}

### Quyền phải bật cùng nhau

CRM tự bật kèm khi bạn bật ở màn Phân quyền. Ngoài các dòng dưới đây, quyền nào có tạo, sửa, xóa thì đều cần quyền Thêm và sửa dữ liệu.

{{quyen:ban-hang:kem}}

## Phần thêm khi dự án có quản lý quảng cáo

Vai trò và quyền giống dự án bán hàng ở trên, thêm các quyền sau:

{{quyen:quang-cao:them}}

Loại này xem quảng cáo ở các màn riêng, nên không có mấy quyền sau trong danh sách: {{quyen:quang-cao:bot}}.

## Dự án dịch vụ

{{quyen:dich-vu:vai}}

{{quyen:dich-vu:quyen}}

### Quyền phải bật cùng nhau ở dự án dịch vụ

{{quyen:dich-vu:kem}}

Người phía khách không dùng các vai trò này. Họ vào bằng trang riêng, xem bài [Cổng đối tác](cong-doi-tac).

## Chọn vai trò cho một người mới

1. Hỏi người đó làm việc gì hằng ngày, rồi tìm vai trò gần nhất trong bảng của loại dự án.
2. Phân vân giữa hai vai trò thì chọn vai ít quyền hơn. Thiếu thì bật thêm sau, dễ hơn thu lại.
3. Vào [[Phân quyền]], chọn vai trò đó, bấm [[Xem thử]] để thấy đúng menu người đó sẽ thấy.
4. Không vai nào vừa thì bấm [[Thêm vai trò]], lấy quyền của vai gần giống nhất làm gốc.
5. Gán vai trò ở màn Tài khoản, theo bài [Tạo tài khoản và dự án](tai-khoan-du-an).

:::vi-du
Bạn thuê một người chỉ gọi lại khách cũ. Vai Chăm sóc khách là vừa: thấy khách của mình, lên được đơn, không nhập tệp Excel. Không cần cho vai Trưởng nhóm, vì vai đó thấy khách của cả đội.
:::

## Khi phần mềm có màn mới

Màn mới thường chưa tự mở cho vai trò đã có, để không ai bỗng dưng thấy thêm số liệu. Người trong đội báo không thấy màn mới thì quản lý vào Phân quyền, chọn vai trò của họ rồi bật màn đó.

:::do
Mở [[Xem thử]] của từng vai trò, menu vừa đủ cho việc của họ. Phần [[Không làm được]] không có việc nào họ phải làm mỗi ngày.
:::
