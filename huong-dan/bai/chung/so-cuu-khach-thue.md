---
ten: Sơ cứu khi khách thuê báo sự cố
hoi: Một công ty thuê CRM báo không vào được hay bị lỗi, xem gì trước và làm gì?
tom: Mở hộp Sơ cứu ở dòng của khách. CRM gom tình trạng và số đếm, nói nguyên nhân hay gặp, việc nên làm và phần cần đọc.
ai: giam_doc
man: khach-thue
tep: trung_tam/so_cuu.py, trung_tam/web/js/so-cuu.js, trung_tam/web/js/khach-thue.js, trung_tam/khach_ds.py
tiep: khach-thue-phan-mem, giu-ban-sao-du-lieu, suc-khoe-he-thong
---
Hộp Sơ cứu chỉ đọc số, không tự sửa gì. Trong đó không có khách hàng hay đơn hàng của công ty thuê. Chỉ [[Chủ hệ thống]] mở được.

## Mở hộp Sơ cứu

1. Mở màn Khách thuê phần mềm. Bấm ô [[Cần xem]] để lọc khách đang có vấn đề.
2. Ở dòng của khách, bấm nút ba chấm, chọn [[Sơ cứu]].
3. Đọc từ trên xuống, việc [[Gấp]] nằm trước. Làm theo từng bước, chưa được mới sang bước sau.
4. Việc nào CRM làm được thì có nút ngay dưới sự cố đó, bấm là chạy như trong menu của khách. Việc khóa khách không đặt ở đây.
5. Cần hiểu thêm thì bấm [[Đọc hướng dẫn]] ở đúng vấn đề đó.

:::hinh kt-so-cuu Hộp Sơ cứu của một khách
muc | Mức gấp | [[Gấp]] thì làm ngay, [[Nên làm sớm]] thì làm trong ngày, [[Để biết]] thì không phải sự cố.
lam | Việc nên làm | Làm lần lượt. Nút nằm ngay bên dưới.
bai | [[Đọc hướng dẫn]] | Mở đúng phần của bài này.
so | [[Số đang có]] | Mã lỗi, lần sống, lần sao lưu, hạn gói, bộ nhớ, ổ đĩa.
:::

Mục nào ghi [[Chưa biết]] là máy chủ chưa ghi số đó, không có nghĩa là ổn. Dữ liệu tăng nhanh hay chậm luôn ghi Chưa biết, vì máy chủ mới giữ số hiện tại, chưa giữ số cũ để so.

## Phần mềm không trả lời

Phần mềm của khách đang tắt, hoặc mở lại mà không thấy trả lời. Hay gặp khi hết bộ nhớ hoặc ngay sau khi lên bản mới.

1. Bấm [[Kiểm tên miền]] xem khách có mở được trang không.
2. Xem bộ nhớ và ổ đĩa trong hộp Sơ cứu. Gần đầy thì xử lý trước.
3. Nhờ người giữ máy chủ xem nhật ký dịch vụ của khách rồi mở lại.

Khách đang bị khóa thì cũng không vào được, nhưng đó không phải sự cố. Muốn cho dùng lại thì bấm [[Mở lại]].

## Sao lưu đã cũ

CRM báo khi bản sao gần nhất đã quá {{trung_tam/khach_ds.py:SAO_CU}} ngày, hoặc máy chủ ghi lần sao lưu chưa được.

1. Bấm [[Sao lưu ngay]], chờ một lát rồi xem ngày sao lưu đã đổi chưa.
2. Chưa đổi thì xem ổ đĩa còn chỗ không.
3. Vẫn không được thì báo người giữ máy chủ.

:::luu-y
Mã lỗi DU-LIEU nghĩa là một tệp dữ liệu của khách không đọc trọn được. Báo người giữ máy chủ ngay và giữ nguyên các bản sao cũ.
:::

## Bản sao không khôi phục được

CRM báo Gấp khi lần thử mở bản sao gần nhất bị hỏng: có bản sao nhưng chưa chắc dùng được lúc cần.

1. Bấm [[Sao lưu ngay]] để có bản mới.
2. Bấm [[Thử khôi phục]]. Khách vẫn làm việc bình thường.
3. Vẫn hỏng thì báo người giữ máy chủ, giữ nguyên các bản sao cũ.

Lâu chưa thử thì CRM nhắc thử lại. Máy chủ chưa có phần thử khôi phục thì mục này ghi Chưa biết và không có nút.

## Hết hạn dùng

Quá hạn thì khách vẫn xem và tải được, chỉ không ghi thêm được. Khách hay báo là bị lỗi không lưu được.

1. Hỏi khách có dùng tiếp không.
2. Bấm [[Sửa gói]], đổi ngày hết hạn rồi lưu.
3. Nhắc khách tải lại trang sau vài giây. Dữ liệu còn nguyên.

## Đầy ổ đĩa hoặc bộ nhớ

Ổ đĩa và bộ nhớ máy chủ dùng chung, nên gần đầy là mọi khách đều bị ảnh hưởng. Riêng bộ nhớ của từng khách có mức tối đa.

1. Chỉ một khách dùng nhiều bộ nhớ: xem lại sau 5 phút. Vẫn cao thì nhờ người giữ máy chủ mở lại dịch vụ ngoài giờ bán hàng.
2. Cả máy gần đầy: báo người giữ máy chủ dọn hoặc nâng máy ngay.
3. Chưa thêm khách mới cho tới khi còn đủ chỗ.

## Khởi tạo hoặc cập nhật hỏng

Việc gửi sang máy chủ báo lỗi, hoặc quá 5 phút chưa xong.

1. Bấm [[Kiểm tên miền]], sửa bước chưa đạt.
2. Khách mới thì bấm [[Khởi tạo lại]] rồi gửi link kích hoạt mới. Khách cũ thì gửi lại việc vừa làm một lần.
3. Vẫn hỏng thì báo người giữ máy chủ, đọc cho họ mã lỗi trong hộp Sơ cứu.

## Số đo đã cũ

Máy chủ đo lại mọi khách 5 phút một lần. Quá {{trung_tam/so_cuu.py:DO_CU}} phút không đo thì các số có thể không còn đúng. Bấm [[Kiểm tên miền]] để biết khách còn mở được không, rồi báo người giữ máy chủ.

## Chưa kích hoạt

Chủ công ty chưa mở link, hoặc link đã quá 7 ngày. Hỏi khách đã nhận chưa, cần link mới thì bấm [[Cấp lại link kích hoạt]].
