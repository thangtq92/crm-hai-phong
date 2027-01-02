---
ten: Gửi đơn và duyệt đơn
hoi: Xin nghỉ, đi muộn, quên chấm công thì làm sao?
tom: Chọn loại đơn, chọn ngày, gửi. Người quản lý duyệt xong là công và phép tự cập nhật.
ai: moi_nguoi
man: don-tu
tep: trung_tam/ns_don_tu.py, trung_tam/ns_nen.py, trung_tam/web/js/ns-don-tu.js
tiep: cham-cong, cong-luong-cua-toi
---
Xin nghỉ bằng lời thì cuối tháng không ai nhớ, công bị tính vắng. Gửi đơn trong CRM thì người duyệt thấy ngay, công và phép tự khớp.

## Chọn đúng loại đơn

| Tình huống | Bấm |
|---|---|
| Nghỉ, có tính phép | [[Nghỉ phép]] |
| Biết trước sẽ tới trễ | [[Đi muộn]] |
| Đi gặp khách, làm ngoài văn phòng | [[Làm ngoài]] |
| Đã đi làm mà quên bấm | [[Quên chấm công]] |
| Về sớm, làm thêm giờ, nghỉ không lương, nghỉ chế độ | [[Loại đơn khác]] |

:::hinh ns-don-toi Màn Đơn từ trên điện thoại
nhanh | Các loại đơn hay dùng | Chạm một loại là mở phiếu, đã chọn sẵn loại đơn.
con | Phép còn | Còn mấy ngày, đã nghỉ mấy ngày. Xem trước khi xin nghỉ.
cho | Đơn của bạn | Đơn nào đang chờ, đơn nào đã duyệt.
:::

Đổi ý thì bấm [[Rút đơn]] khi đơn còn chờ. Trên điện thoại, chạm vào đơn để mở rồi bấm nút này. Đơn đã duyệt cũng rút được nếu chưa tới ngày.

Đơn đã duyệt và đã tới ngày thì nhờ Quản trị nhân sự hủy, có ghi lý do. Riêng đơn bổ sung giờ công đã duyệt thì giờ đã vào công, cần đổi thì nhờ quản lý sửa giờ ở Bảng công. Tháng đã chốt công thì không hủy được nữa.

## Gửi đơn

:::hinh ns-don-gui Phiếu tính sẵn số ngày nghỉ và phép còn lại
loai | [[Loại đơn]] | Chọn lại nếu lúc đầu chọn nhầm.
tu | Từ ngày, đến ngày | Nghỉ một ngày thì để hai ô giống nhau.
buoi | Cả ngày hay một buổi | Chỉ chọn được một buổi khi đơn có đúng một ngày và ca có nghỉ trưa.
ly | [[Lý do]] | Nghỉ phép thì không bắt buộc. Các loại đơn khác phải ghi.
tinh | Kết quả tính sẵn | Đơn này trừ mấy ngày công, phép còn lại bao nhiêu.
gui | [[Gửi đơn]] | Đọc dòng tính sẵn rồi mới bấm.
:::

- Gửi muộn được trong {{trung_tam/ns_don_tu.py:LUI}} ngày sau ngày nghỉ. Quá hạn thì nhờ Quản trị nhân sự tạo giúp.
- Riêng đơn bổ sung giờ công gửi được trong {{trung_tam/ns_don_tu.py:LUI_SUA}} ngày.
- Không đủ phép thì CRM không nhận đơn nghỉ phép. Chọn loại nghỉ không lương.

:::vi-du
Chị Lan còn 10 ngày phép, xin nghỉ sáng thứ Ba để đi khám. Chị chọn Nghỉ phép, chọn ngày, chọn Buổi sáng. Phiếu báo nghỉ nửa ngày công, phép còn 9,5 ngày. Chị bấm gửi.
:::

## Duyệt đơn

Quản lý trực tiếp, cấp trên của quản lý đó, trưởng phòng và Quản trị nhân sự đều duyệt được. Một người duyệt là xong. Không ai tự duyệt đơn của mình, trừ Chủ hệ thống.

Lúc duyệt, CRM tính lại số phép còn. Hết phép thì CRM không cho duyệt, bạn từ chối và nhắn người đó gửi lại đơn nghỉ không lương.

:::hinh ns-don-duyet Đọc phần chữ nhỏ trên thẻ trước khi duyệt
tab | [[Chờ duyệt]] | Con số bên cạnh là số đơn đang đợi bạn.
het | [[Chọn hết]] | Duyệt nhiều đơn một lần. Vẫn nên đọc từng thẻ trước.
ngay | Ngày trong đơn | Kiểm lại đúng ngày người đó đã nói với bạn.
nc | Điều cần biết | Giờ đang ghi của ngày đó, phép còn sau khi trừ, có ai cùng phòng nghỉ trùng không.
tu | [[Từ chối]] | Phải ghi lý do. Người gửi đọc được lý do đó.
duyet | [[Duyệt]] | Đơn bổ sung giờ được duyệt thì giờ tự vào bảng công.
:::

## Đặt ngày lễ và ngày phép

:::quan-ly
Phần này dành cho Quản trị nhân sự và Chủ hệ thống, trong trang Quản trị, màn Đơn từ, mục [[Ngày lễ và phép]].

- Mức phép chung lúc đầu là {{trung_tam/ns_nen.py:CAI_DAT[phep_nam]}} ngày một năm. Bấm [[Đổi mức chung]] để sửa. Mức mới tính từ năm nay, các năm trước giữ mức cũ. Mức mới làm phép của ai bị âm thì CRM nói mấy người, âm nhiều nhất bao nhiêu ngày và hỏi lại trước khi lưu.
- Người vào làm giữa năm được tính phép theo số tháng làm việc.
- Đổi ca của một người thì đơn nghỉ của họ tự tính lại số công theo ca mới. Ngày nghỉ thuộc tháng đã chốt công giữ nguyên, phép còn lại cũng vậy. Mở chốt thì tính lại.
- Bấm vào tên một người để cộng, trừ phép hoặc đặt mức riêng. Mức riêng thấp hơn số đã nghỉ thì CRM báo phép sẽ âm mấy ngày và hỏi lại trước khi lưu.
- Nhập đủ ngày lễ từ đầu năm. Ngày lễ vẫn hưởng lương, không ai phải gửi đơn nghỉ.
- Ngày lễ rơi đúng ngày nghỉ trong tuần của ca thì vẫn là ngày nghỉ. CRM không cộng thêm công và không tự xếp ngày nghỉ bù.
:::

:::do
Mục Chờ duyệt về 0 trước khi hết ngày. Chủ hệ thống còn thấy ở đây đề nghị đổi giờ ca của người đang làm chính ca đó: xem giờ cũ, giờ mới rồi bấm [[Duyệt]] hoặc [[Từ chối]].
:::
