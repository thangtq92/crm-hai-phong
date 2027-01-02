---
ten: Đăng bài đều, đúng giờ, không sót kênh
hoi: Lên kế hoạch đăng bài thế nào, hôm nay phải đăng bài nào, ở đâu, ai duyệt?
tom: Soạn một lần cho nhiều kênh, gửi duyệt, đăng đúng giờ rồi dán link bài.
ai: marketing, quanly
man: mkt-noi-dung
tep: loi/web/js/marketing.js, loi/crm/marketing.py, loi/crm/api_marketing.py, loi/crm/page_so.py, loi/crm/mkt_sheet.py
tiep: lam-video-phong-media, nghien-cuu-thi-truong, quang-cao-co-lai-khong
---
Kênh bỏ trống vài ngày là người theo dõi quên mình. Màn Nội dung và kênh cho biết hôm nay còn thiếu bài nào, bài nào đang chờ duyệt, kênh nào ngưng đăng.

:::luong
Soạn | Chưa đăng
Gửi duyệt | Chờ duyệt
Được duyệt | Đã duyệt
Đăng xong | Dán link, thành Đã đăng
:::

## Bước 1: Xem việc hôm nay

Bốn ô đầu màn cho biết [[Chỉ tiêu hôm nay]] đã đạt mấy bài, bài nào trễ, bài nào chờ duyệt và bài nào [[Thiếu link tư liệu]]. Một bài trễ ở nhiều kênh vẫn đếm là một bài, kênh Tạm ngưng không tính.

:::hinh mkt-nd-lich Làm hết phần Đăng ngay trước
viec | [[Đăng ngay]] | Bài tới giờ hoặc trễ. Bấm vào dòng để xử lý. Bên cạnh là [[Nhịp đăng hôm nay]]: kênh nào còn thiếu bài.
tab | [[Lịch đăng]] | Bài theo từng ngày. Bên cạnh là [[Kho bài]] và Kênh.
ngay | Chọn ngày | Số nhỏ trong ô là số bài của ngày đó.
duyet | Trạng thái | Biết bài đang nằm ở đâu, chờ ai.
chep | [[Chép caption]] | Chép chữ của bài để dán sang kênh. Đăng xong bấm nút Đã đăng và dán link.
them | [[Thêm bài]] | Soạn bài mới.
:::

:::luu-y
CRM không tự đăng bài. Bạn đăng trên kênh rồi quay lại báo đã đăng.
:::

## Bước 2: Soạn bài và gửi duyệt

:::hinh mkt-nd-them Một chủ đề, mỗi kênh một đoạn chữ riêng
chu | [[Chủ đề bài]] | Ngắn gọn, để cả đội biết bài nói về gì.
link | [[Link tư liệu trên Drive]] | Ảnh hoặc video dùng chung cho mọi kênh. Thiếu link thì chưa gửi duyệt được.
kenh | [[Đăng ở kênh nào]] | Chọn kênh nào thì hiện phần chữ, ngày, giờ của kênh đó.
gui | [[Lưu và gửi duyệt]] | Bài chuyển sang người duyệt. Chưa xong thì bấm [[Lưu]].
:::

CRM nhắc ngay khi bài có câu cấm, có giá tiền hoặc phần trăm giảm. Bài Facebook có số điện thoại hay địa chỉ cũng bị nhắc. Hai trang Facebook không nên dùng chung một đoạn chữ, cũng không nên đăng sát giờ nhau.

Lịch đăng đang nằm ở Google Sheet thì bấm [[Nạp từ Sheet]], xem trước rồi nạp. Nạp lại bảng đó nhiều lần không sinh bài trùng. Bài đã sửa trong CRM thì giữ bản CRM, bài đã xóa không quay lại. Bạn không có quyền duyệt thì bài ghi Đã duyệt trong bảng sẽ vào ở Chờ duyệt.

Người duyệt bấm vào bài để đọc. Chưa ổn thì trả lại và ghi lý do, người soạn sửa rồi gửi lại. Bài đã duyệt mà sửa nội dung thì phải duyệt lại.

Người viết không tự duyệt bài của mình, kể cả khi chọn nhiều bài một lượt. Khi dự án không còn ai khác duyệt được thì mới tự duyệt, và lịch sử ghi rõ.

Bài nạp từ Google Sheet cũng theo luật này. Trong Sheet ghi Đã duyệt mà người nạp không được duyệt bài đó thì bài vào CRM ở Chờ duyệt.

Bài cũ trong Sheet ghi Đã đăng, đã qua ngày đăng mà người nạp không được duyệt thì CRM không tự đưa vào. Bấm nạp thì CRM hỏi có đưa vào Chờ duyệt không. Lịch tự lấy không hỏi được nên để nguyên và báo số bài.

## Bước 3: Giữ nhịp từng kênh

:::hinh mkt-nd-kenh Kênh nào đang bị bỏ quên
them | [[Thêm kênh]] | Ghi người phụ trách, giờ đăng, số bài mỗi ngày. Để 0 bài thì CRM không nhắc.
nhap | [[Nhập người theo dõi]] | Ghi mỗi tuần một lần để thấy kênh lớn lên hay đứng yên.
cam | [[Câu cấm]] | Những câu cả đội không được viết. CRM soi mọi bài theo danh sách này.
nay | Hôm nay | 1/2 là đã đăng 1 trên 2 bài. Số đỏ là còn thiếu.
ngung | [[Đang ngưng đăng]] | Kênh quá {{loi/crm/api_marketing.py:NGUNG}} ngày chưa có bài mới.
:::

Trang Facebook hiện theo dạng Page1, Page2 kèm tên gọn. Số của mỗi trang giữ nguyên ở mọi màn, lọc hay đổi tên cũng không đổi.

Tìm bài cũ thì mở [[Kho bài]], lọc theo kênh, trạng thái hoặc giai đoạn. Bài đã đăng được giữ nguyên, không sửa và không xóa.

:::vi-du
Trang mẫu 1 cần 2 bài mỗi ngày, mới đăng 1 bài lúc 11:30. Bài 20:00 đã duyệt sẵn. Tới giờ, bạn chép chữ, đăng lên trang, dán link là đủ 2/2.
:::
:::do
Cuối ngày, phần Nhịp đăng hôm nay không còn kênh nào thiếu bài.
:::
