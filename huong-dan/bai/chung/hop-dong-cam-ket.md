---
ten: Hợp đồng: đã hứa gì, đã làm tới đâu
hoi: Hai bên đã ký những gì, tháng này còn thiếu bao nhiêu, khi nào phải báo gia hạn?
tom: Màn Hợp đồng giữ hợp đồng, phụ lục và từng điều khoản đang hiệu lực. Mỗi kỳ ghi số đã giao và số khách đã nghiệm thu, thiếu chỗ nào hiện màu đỏ chỗ đó.
ai: quanly, giam_doc, truong_nhom, marketing
man: hop-dong
tep: loi/crm/dv_thu.py, loi/crm/dv_vuot.py, loi/web/js/dv-thu-tien.js, loi/crm/dv_hd.py, loi/crm/dv_hd_ky.py, loi/crm/dv_hd_doc.py, loi/crm/dv_hd_soi.py, loi/crm/api_dv_hd.py, loi/crm/dv_tep.py, loi/web/js/dv-hop-dong.js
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

1. Bấm [[Thêm hợp đồng]]. Lưu xong, mở hợp đồng, bấm [[Tải tệp lên]] ở mục Tệp hợp đồng để đưa bản Word, Excel, PDF lên. Có sẵn link bản đã ký thì dán vào ô link cũng được.
2. Muốn thêm phụ lục, thỏa thuận bảo mật hay biên bản thì mở hợp đồng gốc, bấm dấu ba chấm rồi chọn loại. Phụ lục thì có sẵn nút ở mục Phụ lục, biên bản.
3. Thêm điều khoản và đợt thanh toán khi hợp đồng còn nháp. Lúc này sửa số, sửa ngày chưa phải ghi lý do.
4. Hai bên ký xong, mở hợp đồng, bấm [[Chuyển sang hiệu lực]]. Chưa bấm thì cam kết chưa được tính, tab Cam kết từng kỳ chưa có gì để ghi.

:::hinh hd-hieu-luc Một phụ lục còn nháp
tt | [[Nháp]] | Chưa tính cam kết, chưa nhắc hạn của điều khoản.
chuyen | [[Chuyển sang hiệu lực]] | Bấm khi đã ký. Từ lúc này điều khoản bắt đầu được tính.
sua | [[Sửa]] | Còn nháp thì sửa tự do. Đã hiệu lực thì phải ghi lý do.
khac | Nút ba chấm | Tạm dừng, hết hạn, thanh lý, mở lại, hoặc bỏ khi ghi nhầm.
dk | [[Thêm]] | Thêm điều khoản cho chính bản này.
:::

Phụ lục chỉ hiệu lực được khi hợp đồng gốc đã hiệu lực. Chuyển hợp đồng gốc trước.

Tạm dừng, thanh lý hoặc đưa hợp đồng gốc về nháp thì phụ lục chuyển cùng. CRM hiện tên các phụ lục đó trước khi bạn xác nhận. Cho hợp đồng hiệu lực lại thì mở từng phụ lục.

2. Muốn thêm phụ lục, thỏa thuận bảo mật hay biên bản thì mở hợp đồng gốc, bấm dấu ba chấm rồi chọn loại.
3. Tạm dừng, thanh lý hoặc đưa hợp đồng gốc về nháp thì phụ lục chuyển cùng. CRM hiện tên các phụ lục đó trước khi bạn xác nhận. Danh sách vừa đổi trong lúc hộp đang mở thì CRM chưa chuyển, đóng hộp rồi mở lại để xem đủ tên. Cho hợp đồng hiệu lực lại thì mở từng phụ lục.

Biên bản không có gia hạn nên CRM không nhắc.

:::vi-du
Hợp đồng hết ngày 30/6 và phải báo trước 30 ngày thì hạn thật là 31/5. CRM nhắc theo ngày 31/5.
:::

:::luu-y
Mỗi tệp tối đa {{loi/crm/kho_tep.py:TOI_MB}} MB, nặng hơn thì CRM cảnh báo và không tải lên. Hợp đồng thường ghi giá trị, nên chỉ người được xem tiền hợp đồng mới thấy tệp. Khách không thấy.
:::

### Đổi, dừng hoặc bỏ hợp đồng đã ký

- Gõ sai số, ngày, giá trị thì bấm [[Sửa]] và ghi lý do. Hai bên thỏa thuận lại thì thêm phụ lục, đừng sửa bản gốc.
- [[Tạm dừng]], [[Hết hạn, thanh lý]] hay mở lại đều phải ghi lý do. Đã hết hạn, thanh lý thì không thêm, sửa điều khoản được nữa.
- Hợp đồng đã có số từng kỳ, hạng mục hoặc đợt thanh toán thì không bỏ được. Không dùng nữa thì chuyển sang [[Hết hạn, thanh lý]].

## Điều khoản đang hiệu lực

:::hinh hd-dk Những điều đang phải làm, đã tính cả phụ lục
dan | [[Dán nhiều dòng]] | Chép từ Excel vào. Xem trước, thấy đúng mới lưu.
them | [[Thêm điều khoản]] | Nhập từng điều: bên nào làm, bao nhiêu, theo tuần, tháng hay quý.
ky | [[Kỳ này]] | Đã giao trên số cam kết. Vạch đứng là mức phải đạt tới hôm nay.
tt | [[Tình trạng]] | Kỳ thiếu, kỳ chưa ghi, kỳ chờ nghiệm thu, sắp tới hạn.
:::

Mỗi điều nên có một người giữ. Điều chưa có ai giữ nằm ở ô [[Thiếu người giữ]].

Khi có phụ lục mới, mở phụ lục và rà các điều khoản cũ. Điều nào bị đổi thì bấm [[Thay]] để soạn bản mới, xong bấm [[Đã rà xong]]. Bản cũ vẫn xem lại được.

Điều khoản đã có số từng kỳ hoặc đã gắn hạng mục thì không bỏ được. Thôi áp dụng thì soạn bản thay ở phụ lục.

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
- Ghi số nghiệm thu thì chọn người xác nhận phía khách và gắn link, hoặc ghi rõ khách xác nhận ở đâu. Số này không được nhiều hơn số đã giao.
- Tháng hai bên chốt số khác hợp đồng thì sửa số cam kết của ô đó và ghi chốt ở đâu. Tháng nghỉ thì ghi 0.
- Ô ghi "Vượt" là làm nhiều hơn cam kết. Hỏi lại phần vượt có tính tiền không, có cần phụ lục không.

## Việc vượt phạm vi

Tab [[Vượt phạm vi]] gom hai loại việc: cam kết đã giao nhiều hơn số đã chốt, và hạng mục đang làm mà không gắn điều khoản nào còn hiệu lực.

1. Bấm [[Quyết]], chọn nhận làm thêm, báo phí hay từ chối, rồi ghi lý do.
2. Hạng mục đúng ra thuộc hợp đồng thì mở hạng mục và gắn điều khoản, nó tự rời danh sách.

Người có quyền duyệt mới quyết được. Giao vượt thêm sau khi đã quyết thì việc đó hiện lại. Có người vừa quyết trước, hoặc phần vượt vừa đổi, thì CRM không lưu và nhắc tải lại để xem bản mới.

## Gia hạn

Còn {{loi/crm/dv_hd.py:GIA_HAN}} ngày là hết hợp đồng, CRM báo người theo dõi. Mở hợp đồng sẽ thấy phần đã giao, đã nghiệm thu. Bấm [[Chép tin mời gia hạn]], đọc lại rồi tự gửi cho đối tác.

## Thanh toán

Chỉ người được xem tiền mới thấy tab [[Thanh toán]]. CRM chỉ theo dõi, không chuyển tiền, không tự gửi tin cho đối tác.

Tấm [[Đã thu theo hợp đồng]] cho biết mỗi hợp đồng đã thu bao nhiêu trên tổng. Bấm một dòng để chỉ xem các đợt của hợp đồng đó, bấm lần nữa để xem lại tất cả. Phụ lục có dòng riêng, không cộng vào hợp đồng gốc.

Đợt của hợp đồng còn nháp nằm ở ô [[Ở hợp đồng nháp]], chưa tính là nợ. Hợp đồng đã thanh lý mà tiền chưa về thì vẫn tính. Đợt chưa nhập số tiền thì CRM ghi rõ, không hiện 0đ.

1. Bấm [[Thêm đợt]], nhập số tiền, hạn và điều kiện.
2. Khách trả rồi thì bấm [[Ghi đã trả]] và chọn ngày.
3. Đợt nào còn kỳ chưa nghiệm thu xong thì lấy nghiệm thu trước, rồi mới gửi đề nghị thanh toán.

### Nhắc đối tác trả tiền

1. Mở ô [[Quá hạn]] hoặc [[Chưa nhắc]], bấm [[Nhắc]] ở đợt cần nhắc.
2. Đọc lại tin soạn sẵn, sửa nếu cần, bấm [[Chép tin]] rồi tự gửi qua Zalo hoặc email.
3. Ghi lại: nhắc bằng cách nào, ngày nào, nhắc ai, đối tác hẹn trả ngày nào. Bấm [[Ghi đã nhắc]].

CRM báo người theo dõi hợp đồng và người được xem tiền từ {{loi/crm/dv_thu.py:TRUOC}} ngày trước hạn, khi quá hạn, và khi đối tác lỡ ngày đã hẹn. Tin báo không có số tiền. Đối tác đã hẹn mà chưa tới ngày thì CRM thôi báo.

## Ai làm được gì

- **Người có quyền sửa hợp đồng:** thêm, sửa, bỏ, ghi mọi kỳ.
- **Người giữ điều khoản:** ghi kỳ của điều mình giữ.
- **Khách:** không thấy gì cho tới khi người được phép bấm [[Cho khách xem]]. Sửa chỗ khách đang thấy, như tên, số, ngày, nội dung, khối lượng, thì mục tự về nội bộ tới khi được chia lại. Người chia lại được, trừ người vừa sửa, nhận một dòng chuông cho mỗi mục, chia lại xong thì dòng đó tự hết. Có người sửa đúng lúc bạn đang mở thì CRM chưa chia, tải bản mới để bạn đọc lại. Hợp đồng về nội bộ thì các điều khoản bên trong cũng ẩn. Sửa ghi chú, người theo dõi thì khách vẫn thấy.

:::do
Cuối mỗi tháng, cột tháng đó không còn ô đỏ, ô nào cam thì đã biết đang chờ ai xác nhận.
:::
