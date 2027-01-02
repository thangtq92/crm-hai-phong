---
ten: Duyệt, sửa đặc tả và kế hoạch phần mềm
hoi: Xem cả bản thiết kế phần mềm ở đâu, sửa và duyệt từng phần thế nào?
tom: Mở Hồ sơ sản phẩm, đọc từng phần rồi bấm Duyệt, Sửa hoặc Nhờ đội sửa. Việc trong kế hoạch duyệt xong thì giao đội ngay tại chỗ.
ai: giam_doc
man: dac-ta, so-yeu-cau
tep: trung_tam/web/js/dac-ta.js, trung_tam/web/js/dac-ta-hop.js, trung_tam/web/js/hoi-dong.js, trung_tam/web/js/yc-phieu.js, trung_tam/dac_ta.py, trung_tam/hoi_dong.py, trung_tam/yc_phieu.py, trung_tam/phieu_lenh.py
tiep: suc-khoe-he-thong, khach-thue-phan-mem
---
Chỉ người giao việc cho đội thấy màn này. Vào **Phòng Công nghệ**, bước [[Kế hoạch]], thẻ [[Đặc tả sản phẩm]] hoặc [[Kế hoạch]].

## Đọc và duyệt từng phần

1. Bấm vào một dòng để mở nội dung. Muốn đọc liền một mạch thì bấm [[Mở hết]].
2. Đồng ý thì bấm [[Duyệt]]. Muốn duyệt cả nhóm thì bấm nút duyệt ở đầu nhóm, CRM hỏi lại trước.
3. Chỗ ghi [[Cần chốt]] là điều đội chưa tự quyết được. Bấm [[Sửa]] rồi ghi câu trả lời vào đó.

:::luu-y
Duyệt gắn với đúng nội dung bạn đã đọc. Ai sửa, hoặc đội viết bản mới, thì phần đó tự quay về [[Chờ duyệt]].
:::

## Sửa một phần

- [[Sửa]]: tự sửa chữ ngay tại chỗ. Bấm [[Xem trước]] để xem thử. Để dấu ở [[Lưu và duyệt luôn phần này]] thì lưu xong là duyệt.
- [[Nhờ đội sửa]]: ghi muốn đổi gì. Đội nhận thành một việc, sửa xong thì phần đó chờ bạn duyệt lại.
- Nút ba chấm: xem [[Lịch sử sửa, duyệt]], chép nội dung, bỏ duyệt, hoặc [[Lấy bản của đội]] để bỏ phần mình đã sửa.

## Hội đồng phản biện: nghe ý ngược trước khi duyệt

Dưới mỗi phần có ý phản biện từ nhiều ghế như nghiệp vụ, người dùng, kinh doanh, an toàn. Câu đặc tả đang viết nằm một bên, hội đồng nói gì nằm bên kia. Hội đồng là AI, chỉ cố vấn, bạn quyết.

1. Bấm dòng [[Căn cứ:]] để xem dựa vào đâu và ý đó có thể sai khi nào.
2. Đồng ý thì bấm [[Nhận]]. Không đồng ý thì bấm [[Bác]] và ghi lý do, vòng sau hội đồng đọc lý do đó.
3. Nhận xong, bấm nút nhờ đội sửa theo các ý đã nhận. Ô nội dung điền sẵn, sửa lại được trước khi gửi.
4. Có kết quả thật thì bấm [[Nhìn lại đúng sai]]. Một ghế được chấm từ {{trung_tam/hoi_dong.py:DU_CHAM}} ý trở lên mới hiện độ tin.

Thẻ [[Hội đồng phản biện]] gom mọi ý một chỗ, lọc theo ô đang chờ hoặc theo ghế. Bấm [[Mở vòng mới]] khi đặc tả đổi nhiều hoặc muốn soi kỹ một điều.

:::luu-y
Nhận một ý chưa làm đặc tả đổi. Đặc tả chỉ đổi khi đội sửa xong và bạn duyệt lại phần đó.
:::

## Theo dõi kế hoạch và giao việc

Thẻ [[Kế hoạch]] chia việc theo chặng, mỗi việc ghi người làm, người kiểm, ngày hẹn, phải làm gì, không được làm gì và xong khi nào. Chọn [[Theo người làm]] để xem ai đang giữ việc nào.

1. Duyệt việc, rồi bấm [[Giao đội làm]] và chọn mức ưu tiên.
2. Việc sang [[Duyệt việc]], ngăn **Chờ đội nhận**. Dòng trong kế hoạch tự đổi theo tình trạng thật, không phải nhập.
3. Việc do người làm, ví dụ gặp luật sư, thì bấm [[Đánh dấu xong]].

:::do
Dòng việc hiện **Chờ đội nhận**. Bấm vào chữ đó là mở đúng việc ở Duyệt việc.
:::

## Phiếu lệnh: đội nhận việc theo một mẫu

Mọi yêu cầu giao cho đội đều thành phiếu có mục tiêu, phải làm, không được làm, xong khi nào. CRM tự xếp các câu bạn đã viết vào đúng mục, không tự nghĩ thêm.

Ở [[Duyệt việc]], mở nút ba chấm của một việc rồi chọn [[Phiếu lệnh]] để xem và điền mục còn thiếu. Để trống cũng được, đội phải điền đủ trước khi làm. Việc đã giao đội thì phiếu không đổi được nữa. Việc bạn đã trả lời câu đội hỏi thì câu đó đi kèm phiếu.

Muốn câu tự vào đúng mục, mở đầu dòng bằng "Phải", "Không được" hoặc "Xong khi".
