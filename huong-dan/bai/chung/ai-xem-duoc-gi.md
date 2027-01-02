---
ten: Phân quyền cho từng vị trí
hoi: Nhân viên có xem được khách và số liệu của người khác không?
tom: Mỗi người một vai trò. Sale chỉ thấy khách của mình, giám đốc xem mọi số mà không sửa, quản lý làm gần hết. Quyền nhạy cảm thì chỉ Chủ hệ thống cấp.
ai: quanly
man: cai-dat
tep: loi/crm/quyen.py, loi/web/js/phan-quyen.js, loi/web/js/cai-dat.js, loi/crm/dau_vet.py
tiep: quyen-tung-loai-du-an, tai-khoan-du-an, nhat-ky-su-dung, lam-video-phong-media
---
Danh sách khách là tài sản của công ty. Mỗi người chỉ nên thấy phần cần cho việc của mình.

## Các vai trò có sẵn

| Vai trò | Thấy gì, làm được gì |
|---|---|
| [[Quản lý]] | Mọi việc trong dự án, gồm phân quyền cho người khác. Riêng ba quyền ở mục dưới thì chỉ Chủ hệ thống cấp |
| [[Giám đốc]] | Xem mọi số liệu, không sửa |
| [[Trưởng nhóm]] | Xem cả đội, chia khách, duyệt giảm giá, chấm điểm |
| [[Nhân viên sale]] | Chỉ thấy khách và số của mình |
| [[Chăm sóc khách]] | Khách của mình, không nhập tệp Excel |
| [[Marketing]] | Nội dung, quảng cáo, nghiên cứu. Không thấy khách |

Quản lý và Giám đốc không có tên trong bảng xếp hạng sale. Đơn họ chốt gom vào mục [[Quản lý]], vẫn tính trong tổng. Riêng ô [[Tất cả nhân viên]] ở màn Đơn hàng có tên mọi người kèm chức vụ, đơn của cả cấp quản lý nằm ở mục Tất cả quản lý. Vai trò bạn tự tạo cũng vậy nếu xem cả đội mà tắt quyền [[Được chia khách để chăm]].

Màn [[Phòng Media]] lúc đầu chỉ Quản lý thấy. Muốn đội làm video dùng được thì bật ba quyền: [[Phòng Media]], [[Thêm mẫu, đề bài, kịch bản video]] và, với người duyệt, [[Duyệt kịch bản, duyệt chi video]]. Xem bài [Làm video ở Phòng Media](lam-video-phong-media).

Đây là vai trò của dự án bán hàng. Bảng đủ từng quyền của mọi loại dự án, gồm dự án dịch vụ, xem bài [Phân quyền theo từng loại dự án](quyen-tung-loai-du-an).

## Việc chỉ Chủ hệ thống làm được

- Cho một người vai [[Quản lý]], hoặc vai có quyền [[Xem khách và số liệu cả đội]], [[Xuất danh sách khách]], [[Bật kết nối, đặt trần tiền]]. Bật các quyền này cho một vai cũng vậy. Quản lý dự án vẫn tắt bớt được, nhưng tắt rồi thì chỉ Chủ bật lại.
- Bật tắt kết nối POS Cake, đẩy đơn sang POS Cake, lấy tin nhắn Pancake, bật Facebook thật, đặt trần tiền quảng cáo và tiền AI. Ban đầu chỉ Chủ có. Muốn giao cho quản lý, Chủ mở vai Quản lý ở Phân quyền rồi bật [[Bật kết nối, đặt trần tiền]].
- Khóa hoặc đổi vai của một Chủ hệ thống khác.

Người đang giữ vai có các quyền này từ trước vẫn giữ nguyên. Chỗ nào bị khóa thì màn ghi rõ ai làm được.

## Khi vai trò có sẵn chưa vừa

Mở Cài đặt, mục [[Phân quyền]]. Chỉ người có vai trò Quản lý mới thấy mục này.

:::hinh ht-phan-quyen Bật tắt quyền của một vai trò
vai | Chọn vai trò | Dưới tên có số người đang giữ vai trò đó.
nhom | Từng nhóm quyền | Số bên cạnh là số quyền đang bật trong nhóm. Bấm tên nhóm để mở từng quyền.
o | Nút bật tắt | Dòng chữ nhỏ dưới tên quyền nói rõ tắt đi thì thế nào.
thu | [[Xem thử]] | Xem đúng những gì người đó sẽ thấy, trước khi lưu.
ss | [[So sánh]] | Đặt các vai trò cạnh nhau để thấy chỗ khác nhau.
them | [[Thêm vai trò]] | Lấy quyền của vai gần giống nhất làm gốc rồi sửa.
:::

1. Chọn vai trò, bật tắt từng quyền. Có quyền đi cùng nhau thì CRM tự bật tắt theo. Mỗi vai trò cần ít nhất một màn hình, báo cáo hoặc màn marketing. Người chỉ làm marketing thì không phải bật Dashboard.
2. Bấm [[Xem thử]].
3. Bấm lưu ở thanh cuối màn. Thay đổi áp dụng ngay cho mọi người đang giữ vai trò đó.

:::hinh ht-xem-thu Xem trước màn hình của nhân viên sale
menu | Menu của người đó | Màn nào không có ở đây là người đó không mở được.
pv | Phạm vi | Chỉ khách của mình, hay khách của cả đội.
lam | [[Làm được]] | Các việc được phép.
khong | [[Không làm được]] | Đọc kỹ dòng này. Việc nào người đó cần thì quay lại bật.
:::

## Năm quyền cần giao cẩn thận

- [[Xem khách và số liệu cả đội]]: bật là thấy khách của mọi người.
- [[Xuất danh sách khách]]: tệp tải về có số điện thoại khách.
- [[Xuất đơn hàng, báo cáo ra Excel]]: tắt thì mọi nút xuất đơn hàng, xuất bảng báo cáo đều ẩn. Bật mà không bật quyền Xuất danh sách khách thì tệp không có tên, số điện thoại, địa chỉ.
- [[Giảm giá, duyệt xin giảm]]: không bị giới hạn mức giảm.
- [[Duyệt kịch bản, duyệt chi video]]: sửa được mọi video và cho phép chi tiền làm video. Chỉ giao cho người chịu trách nhiệm ngân sách.

Tệp Excel tải từ CRM luôn có trang [[Nguồn tệp]] ghi ai xuất, lúc nào. Hãy nói trước cho người được cấp quyền xuất biết điều này.

## Đổi vai trò cho một người

Mở Cài đặt, mục [[Nhân viên]].

:::hinh ht-nhan-vien Danh sách nhân viên của dự án
tt | Thêm người mới | Mở Trung tâm để tạo tài khoản và đặt lại mật khẩu, một lần cho mọi dự án.
loc | Lọc theo vai trò | Xem nhanh ai đang giữ một vai trò.
vai | Vai trò | Quyết định người đó thấy gì trong dự án này.
khach | [[Khách phụ trách]] | Số khách người đó đang giữ. Trước khi khóa thì nhìn số này.
them | Nút ba chấm | Sửa vai trò, hoặc khóa tài khoản và giao khách cho người khác.
:::

:::luu-y
Nhân viên nói thiếu màn hình hay thiếu số thì xem vai trò trước. Phần lớn là do quyền, không phải phần mềm mất dữ liệu. Người nghỉ việc thì ghi ngày làm cuối ở hồ sơ nhân viên, hết ngày đó CRM tự khóa tài khoản. Cần chặn sớm hơn thì khóa tay. Khóa ở dự án thì phải mở lại ở dự án, mở ở Trung tâm không tự mở theo.
:::
