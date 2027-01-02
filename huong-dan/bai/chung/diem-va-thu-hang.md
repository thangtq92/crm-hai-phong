---
ten: Điểm, thứ hạng và bậc của từng người
hoi: Ai đang làm tốt, ai cần kèm, dựa vào đâu để nói?
tom: CRM tự chấm tám mặt từ chấm công, việc, chat và sáng kiến. Quản lý rà, Chủ hệ thống chốt mỗi tháng. Giữ điểm đủ số tháng thì được gợi ý lên bậc.
ai: moi_nguoi, truong_nhom, quanly
man: thu-hang
tep: trung_tam/ns_diem.py, trung_tam/ns_diem_tc.py, trung_tam/ns_diem_cai.py, trung_tam/ns_diem_ghi.py, trung_tam/web/js/ns-diem.js, trung_tam/web/js/ns-diem-ve.js, trung_tam/web/js/ns-diem-phieu.js, trung_tam/web/js/ns-diem-cai.js
tiep: viec-duoc-giao, noi-chuyen-rieng
---
Điểm để nhìn lại và phát triển. CRM không tự trừ công, không tự đổi lương theo điểm.

:::luong
CRM tính | Điểm tự cập nhật từ dữ liệu thật trong tháng
Quản lý rà | Xem từng người, chỉnh chỗ chưa đúng, gửi nhận xét
Chốt tháng | Chủ hệ thống chốt, điểm giữ nguyên từ đó
Lên bậc | Đủ số tháng đạt điểm thì CRM gợi ý
:::

## Xem điểm của mình

1. Mở [[Điểm và thứ hạng]] trong nhóm Nhân sự của trang làm việc.
2. Xem điểm, thứ hạng, bậc đang giữ và hình tám mặt.
3. Đọc mục [[Nâng điểm nhanh nhất]] để biết nên làm gì trước.

:::hinh dg-toi Phiếu điểm của một nhân viên
diem | Điểm tháng và thứ hạng | Chưa đủ dữ liệu thì chưa xếp hạng.
bac | Bậc đang giữ | Bên dưới là số tháng đã đạt để lên bậc kế.
mat | [[Các mặt của bạn]] | Cánh nào thụt vào là mặt cần nâng.
nang | [[Nâng điểm nhanh nhất]] | Hai mặt thấp nhất, kèm việc nên làm.
tc | [[Từng tiêu chí]] | Mỗi dòng nói rõ điểm từ đâu ra.
:::

Mặt nào chưa đủ dữ liệu thì để trống, không tính là 0. Trọng số chia lại cho các mặt còn lại. Phải có số ở ít nhất 60% trọng số mới được xếp hạng. Nghỉ có đơn thì việc tới hạn hôm đó không tính là trễ, mốc số lượng cũng giảm theo.

Mặt Làm việc hiệu quả đếm việc người khác giao, gồm phiếu việc và việc trong chat. Văn phòng dùng cùng cách đếm này, tính trong 7 ngày. Hiệu suất công việc ở [Trang của tôi](trang-cua-toi) cộng thêm việc chăm khách ở các dự án, nên người có chăm khách thì hai số khác nhau.

Từ tháng 01/2027, việc của dự án dịch vụ tính theo hạn đặt lúc đầu. Lùi hạn rồi mới nộp thì vẫn là trễ, và việc thuộc về tháng của hạn đầu. Điểm các tháng trước giữ nguyên.

Thấy chưa đúng thì bấm [[Đề nghị xem lại điểm]], ghi rõ mục nào, vì sao. Sau khi chốt còn {{trung_tam/ns_diem_ghi.py:HOI_NGAY}} ngày để gửi. Lúc này quản lý chỉ trả lời được. Muốn sửa điểm thì nhờ Chủ hệ thống bấm [[Mở chốt]] trước.

## Quản lý rà điểm

1. Mở thẻ [[Rà và chốt]], chọn tháng vừa qua.
2. Bấm vào từng người để mở phiếu.
3. Chỗ máy đo chưa đúng thì bấm [[Chỉnh]], cộng hoặc trừ tối đa {{trung_tam/ns_diem_ghi.py:CHINH_TOI_DA}} điểm mỗi mặt, kèm lý do. Nhân viên đọc được lý do này.
4. CRM viết sẵn nháp nhận xét. Sửa lại cho đúng ý rồi bấm [[Gửi nhận xét]].

:::hinh dg-ra Danh sách của trưởng nhóm
buoc | Bốn bước của tháng | Bước nào sáng là đang chờ người làm.
xem | Việc cần làm ngay | Đề nghị xem lại chưa trả lời, người đủ điều kiện lên bậc.
o | Điểm từng mặt | Rê chuột vào ô để biết điểm từ đâu ra.
nx | [[Nhận xét]] | Ai chưa rà thì thấy ngay.
:::

Không ai tự chỉnh điểm của mình. Quản lý chỉ thấy người dưới quyền. Giám đốc và Quản trị nhân sự xem được mọi người, Quản trị nhân sự không chỉnh điểm.

## Chủ hệ thống chốt và đặt cách chấm

Hết tháng, bấm nút Chốt ở thẻ [[Rà và chốt]]. Mọi người có chuông báo. Sót gì thì bấm [[Mở chốt]], ghi lý do, sửa rồi chốt lại. Nhân viên đề nghị xem lại sau khi chốt thì quản lý chỉ trả lời được, muốn sửa điểm phải nhờ Chủ hệ thống mở chốt.

:::hinh dg-cai Thẻ Cách chấm
tong | Thanh trọng số | Tổng phải đúng 100 mới lưu được.
ts | Trọng số | Đặt 0 để tắt một tiêu chí.
moc | Mốc tháng | Đạt mốc này là 100 điểm.
them | [[Thêm tiêu chí quản lý tự chấm]] | Cho điều máy không đo được, như thái độ với khách.
luu | [[Lưu cách chấm]] | Tháng đã chốt không đổi theo.
:::

Cũng ở [[Cách chấm]], Chủ hệ thống đặt mức xếp loại, tên và điều kiện từng bậc, ai được chấm, và mọi người thấy gì ở [[Bảng xếp hạng]]. Lúc đầu bảng chung chỉ hiện ba người đầu.

## Lên bậc

Thẻ [[Thang bậc]] cho thấy năm bậc và ai đang ở đâu. CRM gợi ý khi một người giữ đủ điểm trong số tháng liền nhau, tính theo các tháng đã chốt. Chủ hệ thống mở phiếu, chọn bậc rồi bấm [[Lưu bậc]]. CRM không tự hạ bậc ai.
