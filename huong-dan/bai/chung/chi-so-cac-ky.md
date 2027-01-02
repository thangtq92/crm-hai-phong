---
ten: Chỉ số theo tuần, tháng, quý, năm
hoi: Dự án đang đạt hay chậm so với điều đã hứa, tính theo tuần, tháng, quý và cả năm?
tom: Mỗi tuần nhập số một lần, tháng, quý và năm CRM tự cộng. Điều đã ký với khách, đích đội tự đặt và số chỉ để theo dõi được đếm riêng.
ai: quanly, giam_doc, truong_nhom, marketing
man: kpi
tep: loi/crm/dv_ky.py, loi/crm/dv_ky_o.py, loi/crm/dv_cs.py, loi/crm/dv_kpi.py, loi/crm/api_dv_ky.py, loi/web/js/dv-kpi.js
tiep: hop-dong-cam-ket, quan-tri-marketing, phoi-hop-hai-ben
---
Màn Chỉ số trả lời một câu: dự án đang đạt hay chậm so với điều đã hứa. Bạn chỉ nhập số mỗi tuần một lần.

## Xem một kỳ

:::hinh mkt-chi-so Chỉ số của một tháng
ky | [[Tuần]], [[Tháng]], [[Quý]], [[Năm]] | Bấm để đổi kỳ, mũi tên bên cạnh để lùi hoặc tiến.
nhap | [[Nhập số tuần]] | Nhập số riêng của từng tuần, không cộng dồn.
thanh | [[So với mục tiêu]] | Vạch đứng là mức phải đạt tới hôm nay. Thanh chưa chạm vạch là đang chậm.
muc | [[Đánh giá]] | Đúng tiến độ, hơi chậm hay chậm.
dong | Một chỉ số | Bấm để xem biểu đồ, mục tiêu và hồ sơ của chỉ số.
:::

## Nhập số tuần

1. Ở kỳ [[Tuần]] hoặc [[Tháng]], bấm [[Nhập số tuần]].
2. Chọn tuần, nhập số riêng của tuần đó.
3. Chưa có số thì để trống. Đừng nhập 0, vì 0 nghĩa là không có gì.

Hai người nhập cùng một tuần thì số của cả hai đều được giữ. Cùng sửa một ô thì người lưu sau được báo, chưa ô nào của lần lưu đó được ghi. Đóng hộp rồi mở lại là thấy số mới, sửa tiếp được.

Tuần ở đây tính theo ngày trong tháng: 1 tới 7, 8 tới 14, 15 tới 21, 22 tới 28, 29 tới hết tháng. Tuần cuối tháng ngắn nên số thấp hơn là bình thường.

## Ba loại chỉ số

:::hinh ky-quy Chỉ số cả quý, xếp theo ba loại
moc | Đang xem quý nào | Ghi kèm đã qua bao nhiêu ngày của quý.
nhom | Ô số từng loại | Bấm để chỉ xem loại đó.
loai | Tên loại | Ba loại đếm riêng, không gộp điểm.
lien | Chậm hai quý liền | Phải ghi thành vấn đề và có người xử lý.
:::

| Loại | Dùng cho |
|---|---|
| [[Cam kết hợp đồng]] | Điều đã ký với khách. Nên gắn với điều khoản trong hợp đồng |
| [[Mục tiêu tăng trưởng]] | Đích đội tự đặt |
| [[Chỉ theo dõi]] | Để xem, không chấm đạt hay chậm |

## Lập hồ sơ chỉ số

1. Bấm vào chỉ số, tới phần [[Hồ sơ chỉ số]], bấm [[Sửa]].
2. Ghi cách tính và lấy số từ đâu. Người khác đọc phải ra cùng một con số.
3. Muốn khách thấy ở cổng của họ thì đánh dấu [[Cho khách xem chỉ số này]]. Mặc định là không.

## Đặt mục tiêu quý, năm

Chọn kỳ [[Quý]] hoặc [[Năm]], bấm vào chỉ số, bấm dấu ba chấm rồi chọn đặt mục tiêu. Để trống thì CRM cộng mục tiêu các tháng. Hai số lệch nhau thì có lời nhắc màu vàng, bạn tự quyết sửa bên nào. Mỗi lần đổi mục tiêu đều có dấu vết.

## Đổi tên chỉ số

Bấm dấu ba chấm, chọn [[Đổi tên ở mọi tháng]] để biểu đồ không bị đứt. Nếu tên mới đang là một chỉ số khác, CRM hỏi có gộp không. Gộp rồi thì không tách lại được.

## Chậm hai kỳ liền thì làm gì

Mở chỉ số đó, bấm [[Ghi thành vấn đề]]. Ghi vì sao chậm, cách xử lý, chọn người và hạn. Vấn đề nằm ở màn Rủi ro để theo tới khi xong.

:::do
Sáng thứ Hai nhập xong số tuần trước, và chỉ số nào chậm hai kỳ liền cũng đã có người xử lý.
:::
