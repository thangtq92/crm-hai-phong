---
ten: Gọi khách với Trợ lý cuộc gọi
hoi: Chưa quen lời thì gọi khách thế nào cho trôi chảy?
tom: Trợ lý xếp sẵn khách cần gọi, đưa câu nói cho từng bước và chỗ ghi câu trả lời ngay bên cạnh.
ai: sale, cskh, truong_nhom
man: tro-ly
tep: loi/web/js/tro-ly.js, loi/web/js/viec.js, loi/crm/api_viec.py, loi/web/js/mat-khach.js, loi/crm/cau_chot.py
tiep: khach-khong-nghe-may, len-don-dung
---
Người mới hay lúng túng ở hai chỗ: không biết gọi ai trước, và bí khi khách từ chối. Màn Trợ lý cuộc gọi lo cả hai. Bạn chỉ cần nghe khách và ghi lại.

## Chọn khách để gọi

:::hinh ban-tro-ly Khách cần gọi trước nằm sẵn trên cùng
ke | [[Gọi tiếp theo]] | Khách nên gọi ngay. Khách quá hạn được xếp lên trước.
bat | [[Bắt đầu gọi]] | Bấm để mở kịch bản cho khách này.
tim | [[Tìm tên hoặc số]] | Khách vừa gọi tới hay không có trong danh sách thì tìm ở đây.
han | Hạn | Chữ đỏ là đã trễ. Khách hẹn giờ mà chưa tới giờ thì xếp cuối.
doc | [[Đọc kịch bản]] | Xem trước lời nói khi rảnh, không gắn với khách nào.
:::

Đầu màn ghi còn bao nhiêu khách, bao nhiêu khách quá hạn và bạn đã gọi được mấy người.

## Trong cuộc gọi

Phía trên các bước có một dòng gợi ý nên làm gì với khách này. Bấm vào đó để nhảy tới đúng bước.

:::hinh ban-goi Đọc bên trái, ghi bên phải
lan | Lần trước | Xem khách đã nói gì để không hỏi lại từ đầu.
buoc | Các bước | Đi từ [[Mở đầu]] tới [[Kết quả]]. Khách hỏi thẳng chuyện nào thì bấm sang bước đó.
noi | Câu nói gợi ý | Tên khách, tên bạn đã điền sẵn. Nói theo cách của bạn, không cần đọc từng chữ.
phieu | [[Ghi câu trả lời]] | Khách nói gì thì chọn ngay. CRM tự lưu vào hồ sơ khách.
tu | [[Khách từ chối]] | Mở câu trả lời khi khách chê đắt, muốn nghĩ thêm.
tiep | Nút Tiếp | Sang câu sau. Dùng phím mũi tên trái, phải cũng được.
:::

Khách hỏi giá hay chính sách đổi trả thì bấm [[Giá, sản phẩm]]. Bảng tra mở ra ngay cạnh, không phải rời cuộc gọi.

Ở bước [[Chốt đơn]] có thể có thêm câu của đội mà quản lý đã duyệt, tên bắt đầu bằng "Chốt khi". Chỉ dự án nối tin nhắn khách mới có. Quản lý chọn câu ở màn Chấm điểm, xem [Chấm cuộc gọi để kèm sale](cham-diem-cuoc-goi).

## Khi khách từ chối

:::hinh ban-tu-choi Tìm đúng câu khách vừa nói
tim | Ô tìm | Gõ một chữ khách vừa nói, như "đắt" hay "để nghĩ".
cau | Câu khách hay nói | Chọn câu giống nhất, lời đáp hiện bên phải.
ghi | [[Ghi vào Băn khoăn]] | Lưu lại điều khách ngại để lần sau hỏi đúng chuyện.
:::

:::vi-du
Chị Lan bảo "hơi đắt em ạ". Bạn bấm Khách từ chối, chọn câu Giá cao quá, nói theo gợi ý, rồi bấm Ghi vào Băn khoăn. Tuần sau gọi lại, bạn biết ngay chị ngại giá.
:::

Khách bảo đừng gọi nữa thì ở ô [[Đồng ý được chăm sóc]] chọn [[Từ chối]]. CRM hỏi [[Vì sao khách dừng?]], chọn một lý do rồi bấm [[Dừng liên hệ]]. Mọi lịch gọi và chăm sóc của khách dừng theo.

## Trước khi gác máy

1. Bấm sang bước [[Kết quả]]. Mục [[Chưa hỏi]] cho biết còn thiếu điều gì, hỏi nốt nếu khách còn nghe.
2. Khách chốt thì bấm [[Tạo đơn]].
3. Bấm [[Ghi kết quả, sang khách kế]], chọn kết quả rồi lưu. Trợ lý mở luôn khách tiếp theo.
4. Muốn dừng thì bấm [[Ghi kết quả rồi nghỉ]].

:::luu-y
Trợ lý không tự quay số. Bấm số điện thoại hoặc biểu tượng điện thoại sau tên khách, rồi chọn gọi bằng máy, mở Zalo để gọi hoặc chép số. Máy tính chưa cài phần mềm gọi thì bấm số bằng điện thoại của bạn, kịch bản vẫn mở trên màn hình.
:::

:::do
Cuối buổi, số khách còn lại ở đầu màn giảm dần và không còn khách nào quá hạn.
:::
