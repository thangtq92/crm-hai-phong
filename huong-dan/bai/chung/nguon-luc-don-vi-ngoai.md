---
ten: Nguồn lực: ai làm được việc gì
hoi: Dự án cần những kỹ năng nào, ai làm được, chỗ nào phải đào tạo, tuyển hay thuê ngoài?
tom: Lập khung kỹ năng dự án cần, chấm mức của người hai bên, rồi nhìn một màn là biết kỹ năng nào không ai đạt. Đơn vị thuê ngoài cũng quản lý ở đây, gồm hạn và tài khoản họ đang giữ.
ai: quanly, giam_doc, truong_nhom
man: nguon-luc
tep: loi/crm/dv_luc.py, loi/crm/dv_ag.py, loi/crm/dv_luc_doc.py, loi/crm/api_dv_luc.py, loi/web/js/dv-nguon-luc.js
tiep: phoi-hop-hai-ben, skill-soan-lenh-ai, du-an-dich-vu
---
Nhận dự án rồi mới biết không ai dựng được video thì đã muộn. Màn Nguồn lực cho thấy trước: kỹ năng nào thiếu, kỹ năng nào chỉ một người biết.

Chỉ quản lý và người được giao quyền mới mở được màn này. Nhân viên không thấy điểm của nhau. Điểm dùng để chia việc và đào tạo, không nối vào lương.

## Nhìn cả dự án

:::hinh nl-da Kỹ năng dự án cần và người làm được
khung | [[Khung kỹ năng]] | Danh sách kỹ năng và mức cần của dự án này.
trong | [[Không ai đạt]] | Đã chấm mà không ai tới mức cần, cũng chưa thuê ngoài. Xử lý trước.
mot | [[Chỉ một người]] | Người đó nghỉ là việc dừng.
dong | Một kỹ năng | Bấm vào để xem ai đang ở mức nào.
:::

Lần đầu thì bấm [[Lấy khung mẫu]], bỏ kỹ năng dự án không cần, sửa mức cần rồi bấm [[Lưu khung]]. [[Chưa đánh giá]] nghĩa là chưa chấm ai, nên chưa biết có hay không. [[Nhờ bên ngoài]] là trong nhà chưa đạt, đang có đơn vị thuê cùng mảng.

## Chấm năng lực

1. Mở tab đội của khách hoặc tab [[Đội mình]], bấm vào một người.
2. Bấm [[Chấm năng lực]]. Người đã chấm rồi thì nút là [[Chấm lại]].

:::hinh nl-cham Chấm một người
xn | Người phía khách cùng xác nhận | Điểm chỉ do mình chấm thì khách dễ không đồng ý.
muc | Mức 0 đến 4 | 0 chưa biết, 1 biết, 2 tự làm được, 3 làm tốt, 4 dạy được người khác.
bang | Bằng chứng | Dưới mức cần thì phải ghi: việc nào, bài nào.
huong | Hướng xử lý và chỗ vướng | Người biết làm mà thiếu giờ, thiếu công cụ thì đào tạo không giúp được.
:::

Kỹ năng người đó không cần làm thì để trống. Xóa mức đã chấm thì về chưa đánh giá, lịch sử chấm vẫn còn. Đánh giá quá {{loi/crm/dv_luc.py:CU_NGAY}} ngày thì CRM nhắc xem lại.

## Đơn vị thuê ngoài

:::hinh nl-ag Agency và cộng tác viên đang thuê
them | [[Thêm đơn vị]] | Làm mảng gì, ai thuê, tới ngày nào, đang giữ tài khoản nào.
y | [[Cần để ý]] | Sắp hết hạn trong {{loi/crm/dv_ag.py:SAP}} ngày, đã dừng mà còn giữ tài khoản, hai đơn vị làm cùng mảng, điểm thấp hai lần liền.
giu | [[Đang giữ]] | Tài khoản họ đang cầm. Phải nhận lại trước khi dừng hợp tác.
diem | [[Điểm chung]] | Điểm các tháng gần đây.
:::

Mỗi tháng mở từng đơn vị, bấm [[Chấm tháng]]: sáu tiêu chí, 1 là kém, 3 là đạt, 5 là rất tốt. Chưa đủ căn cứ thì để trống. Từ 2 điểm trở xuống phải ghi việc cụ thể.

Bỏ một đơn vị khỏi danh sách thì kênh họ đang giữ về chưa ai giữ. Mở Hồ sơ dự án, tab Kênh để giao lại.

:::luu-y
Chỉ ghi tên tài khoản, không ghi mật khẩu.
:::

:::do
Không còn kỹ năng nào ở ô [[Không ai đạt]] mà chưa chọn hướng: kèm, đào tạo, tuyển hay thuê.
:::
