---
ten: Phân quyền cho từng vị trí
hoi: Nhân viên có xem được khách và số liệu của người khác không?
tom: Mỗi người một vai trò. Sale chỉ thấy khách của mình, giám đốc xem mọi số mà không sửa, quản lý làm được tất cả.
ai: quanly
man: cai-dat
tep: loi/crm/quyen.py, loi/web/js/phan-quyen.js, loi/web/js/cai-dat.js
tiep: cham-cong, doc-so-moi-sang
---
Danh sách khách là tài sản của công ty. Mỗi người chỉ nên thấy phần cần cho việc của mình.

## Các vai trò có sẵn

| Vai trò | Thấy gì, làm được gì |
|---|---|
| [[Quản lý]] | Toàn quyền, gồm phân quyền cho người khác |
| [[Giám đốc]] | Xem mọi số liệu, không sửa |
| [[Trưởng nhóm]] | Xem cả đội, chia khách, duyệt giảm giá, chấm điểm |
| [[Nhân viên sale]] | Chỉ thấy khách và số của mình |
| [[Chăm sóc khách]] | Khách của mình, không nhập tệp Excel |
| [[Marketing]] | Nội dung, quảng cáo, nghiên cứu. Không thấy khách |

## Khi vai trò có sẵn chưa vừa

1. Mở Cài đặt, mục [[Phân quyền]], chọn [[Thêm vai trò]] và lấy quyền của vai gần giống nhất làm gốc.
2. Bật tắt từng quyền.
3. Bấm [[Xem thử]] để nhìn menu đúng như người đó sẽ thấy.
4. Lưu, rồi đổi vai trò cho nhân viên.

## Ba quyền cần giao cẩn thận

- [[Xem khách và số liệu cả đội]]: bật là thấy khách của mọi người.
- [[Xuất danh sách khách]]: tệp tải về có số điện thoại khách.
- [[Giảm giá, duyệt xin giảm]]: không bị giới hạn mức giảm.

:::luu-y
Nhân viên nói thiếu màn hình hay thiếu số thì xem vai trò trước. Phần lớn là do quyền, không phải phần mềm mất dữ liệu. Người nghỉ việc thì khóa tài khoản ngay trong ngày.
:::
