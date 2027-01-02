---
ten: Chấm cuộc gọi để kèm sale
hoi: Sale gọi nhiều mà chốt ít, làm sao biết yếu ở khâu nào?
tom: Nghe lại cuộc gọi, chấm theo 10 tiêu chí. Máy chỉ ra tiêu chí cần luyện và nhắc ngày kèm lại.
ai: truong_nhom, quanly, sale, cskh
man: cham-diem
tep: loi/web/js/cham-diem.js, loi/web/js/bai-luyen.js, loi/web/js/cau-chot.js, loi/crm/api_diem.py, loi/crm/bai_luyen.py, loi/crm/cau_chot.py, loi/crm/api_cau_chot.py, loi/crm/quyen.py
tiep: goi-khach-voi-tro-ly, khach-moi-bi-nguoi, doc-so-moi-sang
---
Nói "em gọi chưa tốt" thì không ai biết sửa gì. Chấm theo từng tiêu chí thì thấy rõ người này hỏi khách chưa kỹ, người kia chưa biết chốt.

:::luong
Nghe lại | Chọn một cuộc gọi
Chấm | 10 tiêu chí, thang 100 điểm
Kèm | Chọn một điểm để luyện
Chấm lại | Xem có tiến bộ không
:::

## Bước 1: Xem đội đang yếu ở đâu

:::hinh so-cham-diem Màn Chấm điểm cuộc gọi
nhac | [[Đến ngày kèm lại]] | Người đã hẹn kèm lại hôm nay. Bấm vào tên để mở phiếu cũ.
chung | [[Điểm cả đội]] | Trung bình các phiếu trong kỳ, so với tháng trước.
luyen | [[Cần luyện]] | Tiêu chí cả đội đang yếu nhất. Lấy làm chủ đề họp tuần này.
nv | [[Từng nhân viên]] | Bấm vào một người để xem điểm theo tháng. Quản lý, Giám đốc không có tên ở đây và trong ô chọn người để chấm.
ds | Danh sách phiếu | Bấm vào phiếu để đọc lại góp ý.
cham | [[Chấm cuộc gọi]] | Mở phiếu chấm mới.
:::

## Bước 2: Chấm một cuộc gọi

:::hinh so-cham-phieu Nghe tới đâu bấm tới đó
dau | [[Nhân viên]] | Chọn người gọi, ngày gọi. Có mã cuộc gọi thì ghi để sau tìm lại.
chuan | [[Chuẩn chấm]] | Mở ra để xem thế nào là làm đủ ở từng tiêu chí.
muc | Mức điểm | Từ [[Không làm]] đến [[Đủ]]. Bấm lại lần nữa là bỏ chọn.
gop | Góp ý | Ghi câu nên nói lại cho đúng, ngay ở tiêu chí đó.
tong | Tổng điểm | Tự cộng khi bạn chấm. Bên cạnh ghi còn mấy tiêu chí.
luu | [[Lưu dở]] | Chấm đủ hết thì nút đổi thành [[Lưu phiếu]].
:::

Kéo xuống cuối phiếu để điền phần còn lại:

- **Vi phạm nghiêm trọng:** cam kết điều trị, nói sai thông tin, tự ý ưu đãi, ép khách. Chọn Có thì phiếu là Không đạt, dù điểm cao.
- **Điểm mạnh, cần cải thiện:** mỗi phần một ý là đủ.
- **Cam kết và ngày kèm lại:** đến ngày, tên người đó hiện ở đầu màn.

| Tổng điểm | Xếp loại |
|---|---|
| Từ 90 | Xuất sắc |
| Từ 85 | Tốt |
| Từ 70 | Đạt |
| Dưới 70 | Chưa đạt |

:::vi-du
Sale mẫu 3 được 78 điểm, thấp nhất ở phần khai thác nhu cầu. Trưởng nhóm chọn đúng một việc để luyện: tóm lại nhu cầu của khách trước khi tư vấn. Hẹn một tuần sau nghe lại một cuộc mới.
:::

Sửa hay xóa một phiếu đã có thì CRM ghi lại trong Nhật ký ai làm, lúc nào.

## Người được chấm thấy gì

Nhân viên chỉ thấy phiếu của mình, phiếu mới có nhãn Mới. Phiếu đang chấm dở thì nhân viên chưa thấy.

## Bài luyện tuần này

Bấm [[Bài luyện tuần này]] ở đầu màn. Mỗi người có tối đa hai điểm cần tập, lấy từ các phiếu bốn tuần trước, kèm góp ý và câu mẫu.

- Nhân viên chỉ thấy bài của mình. Quản lý thấy bài của cả đội, xếp theo tên.
- Bài này để tập, không xếp hạng, không dùng tính lương hay thưởng.
- Chưa có phiếu chấm thì chưa có bài.

## Câu hay đi cùng đơn chốt

Chỉ có ở dự án nối hội thoại, dành cho người xem được cả đội. Bấm [[Câu hay đi cùng đơn chốt]] để xem câu nhân viên hay nói với khách chốt nhiều hơn khách không chốt. Tên khách đã che. Lần mở đầu trong ngày chờ khoảng một phút.

- Hay đi cùng không có nghĩa là câu đó làm khách chốt. Đọc lại rồi mới dùng.
- Cần ít nhất {{loi/crm/cau_chot.py:CAN}} khách chốt và {{loi/crm/cau_chot.py:CAN}} khách không chốt mới so được. Ít hơn thì màn ghi chưa đủ số.
- Người có quyền [[Giá và chính sách]] bấm [[Đưa vào kịch bản]], ghi dùng khi nào. Câu hiện ở phần Chốt đơn của Trợ lý cuộc gọi.
- Không hợp nữa thì vào [[Đã vào kịch bản]], bấm [[Rút ra]].

:::quan-ly
Chấm đều vài cuộc mỗi tuần tốt hơn chấm dồn cuối tháng. Nên lấy cả cuộc chốt được lẫn cuộc không chốt được.
:::

:::do
Mỗi sale biết một điều cần luyện tuần này, và lần chấm sau điểm ở tiêu chí đó tăng lên.
:::
