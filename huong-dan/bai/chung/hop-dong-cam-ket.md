---
ten: Hợp đồng: đã hứa gì, đã làm tới đâu
hoi: Hai bên đã ký những gì, tháng này còn thiếu bao nhiêu, khi nào phải báo gia hạn?
tom: Màn Hợp đồng giữ hợp đồng, phụ lục và từng điều khoản đang hiệu lực. Mỗi kỳ ghi số đã giao và số khách đã nghiệm thu, thiếu chỗ nào hiện màu đỏ chỗ đó.
ai: quanly, giam_doc, truong_nhom, marketing
man: hop-dong
tep: loi/crm/dv_hd.py, loi/crm/dv_hd_ky.py, loi/crm/dv_hd_doc.py, loi/crm/dv_hd_soi.py, loi/crm/api_dv_hd.py, loi/web/js/dv-hop-dong.js
tiep: phoi-hop-hai-ben, chi-so-cac-ky, du-an-dich-vu
---
Hợp đồng ký xong thường nằm trong ngăn kéo, tới lúc nghiệm thu mới giở ra. Màn này đưa từng điều đã hứa ra trước mắt, kỳ nào thiếu thì thấy ngay trong kỳ đó.

## Hợp đồng và phụ lục

:::hinh hd-ds Danh sách hợp đồng
them | [[Thêm hợp đồng]] | Nhập số, tên, ngày hiệu lực, ngày hết và số ngày phải báo trước.
sot | [[Chỗ dễ bỏ sót]] | CRM tự soi và xếp việc gấp lên đầu. Bấm một dòng để tới đúng chỗ.
han | Còn mấy ngày để báo | Đếm tới hạn phải báo trước, không phải ngày hết hợp đồng.
con | Phụ lục, bảo mật, biên bản | Nằm ngay dưới hợp đồng gốc.
:::

1. Bấm [[Thêm hợp đồng]], dán link bản đã ký để ai cần thì mở được.
2. Muốn thêm phụ lục, thỏa thuận bảo mật hay biên bản thì mở hợp đồng gốc, bấm dấu ba chấm rồi chọn loại.

:::vi-du
Hợp đồng hết ngày 30/6 và phải báo trước 30 ngày thì hạn thật là 31/5. CRM nhắc theo ngày 31/5.
:::

## Điều khoản đang hiệu lực

:::hinh hd-dk Những điều đang phải làm, đã tính cả phụ lục
dan | [[Dán nhiều dòng]] | Chép từ Excel vào. Xem trước, thấy đúng mới lưu.
them | [[Thêm điều khoản]] | Nhập từng điều: bên nào làm, bao nhiêu, theo tuần, tháng hay quý.
ky | [[Kỳ này]] | Đã giao trên số cam kết. Vạch đứng là mức phải đạt tới hôm nay.
tt | [[Tình trạng]] | Kỳ thiếu, kỳ chưa ghi, kỳ chờ nghiệm thu, sắp tới hạn.
:::

Mỗi điều nên có một người giữ. Điều chưa có ai giữ nằm ở ô [[Thiếu người giữ]].

Khi có phụ lục mới, mở phụ lục và rà các điều khoản cũ. Điều nào bị đổi thì bấm [[Thay]] để soạn bản mới, xong bấm [[Đã rà xong]]. Bản cũ vẫn xem lại được.

## Cam kết từng kỳ

:::hinh hd-ky Mỗi dòng một cam kết, mỗi cột một tháng
ca | [[Ghi cả kỳ]] | Nhập một lượt cả tháng theo báo cáo đã ký, chọn người xác nhận và dán link.
lui | Mũi tên | Lùi hoặc tiến để xem kỳ khác.
o | Một ô | Bấm vào để ghi riêng kỳ đó.
:::

Mỗi ô giữ ba con số khác nhau:

| Số | Nghĩa là |
|---|---|
| [[Cam kết]] | Số đã hứa cho kỳ đó |
| [[Đã giao]] | Số bên làm đã giao |
| [[Nghiệm thu]] | Số bên kia đã xác nhận |

Ô xanh là đã nghiệm thu. Ô cam là cần để ý: chờ nghiệm thu, hoặc kỳ này chưa ghi. Ô đỏ là thiếu, hoặc kỳ đã qua mà chưa ghi.

- Khách chưa trả lời thì để trống số nghiệm thu. Im lặng không phải là đồng ý.
- Tháng hai bên chốt số khác hợp đồng thì sửa số cam kết của ô đó và ghi chốt ở đâu. Tháng nghỉ thì ghi 0.
- Ô ghi "Vượt" là làm nhiều hơn cam kết. Hỏi lại phần vượt có tính tiền không, có cần phụ lục không.

## Thanh toán

Chỉ người được xem tiền mới thấy tab [[Thanh toán]]. CRM chỉ theo dõi, không chuyển tiền.

1. Bấm [[Thêm đợt]], nhập số tiền, hạn và điều kiện.
2. Khách trả rồi thì bấm [[Ghi đã trả]] và chọn ngày.
3. Đợt nào còn kỳ chưa nghiệm thu xong thì lấy nghiệm thu trước, rồi mới gửi đề nghị thanh toán.

## Ai làm được gì

- **Người có quyền sửa hợp đồng:** thêm, sửa, bỏ, ghi mọi kỳ.
- **Người giữ điều khoản:** ghi kỳ của điều mình giữ.
- **Khách:** không thấy gì cho tới khi người được phép bấm [[Cho khách xem]].

:::do
Cuối mỗi tháng, cột tháng đó không còn ô đỏ, ô nào cam thì đã biết đang chờ ai xác nhận.
:::
