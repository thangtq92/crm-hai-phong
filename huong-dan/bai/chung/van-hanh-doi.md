---
ten: Đội làm phần mềm đang chạy ra sao
hoi: Việc đã giao có ai làm không, báo xong thì có gì để tin?
tom: Mở Vận hành. Hàng ô trên cùng cho biết bao nhiêu việc xong có bằng chứng, bao nhiêu việc chưa. Bấm số nào cũng ra đúng những việc của số đó.
ai: giam_doc
man: van-hanh
tep: trung_tam/van_hanh.py, trung_tam/web/js/van-hanh.js
tiep: suc-khoe-he-thong, dac-ta-va-ke-hoach
---
Đội báo đã xong chưa chắc là đã xong. Màn này đặt lời khai cạnh bằng chứng, để bạn biết nên hỏi lại việc nào. Chỉ người giao việc cho đội mở được.

:::hinh vh-man Màn Vận hành, chụp bằng dữ liệu mẫu, không phải số thật của đội
ky | Chọn khoảng thời gian | 7 ngày, 30 ngày hoặc từ đầu. 7 ngày là bảy ngày lịch kể cả hôm nay.
o | Hàng ô màu | Bấm một ô thì danh sách cuối màn chỉ còn những việc của ô đó.
so | Việc và câu hỏi ghi trong Sổ | Gồm cả câu hỏi của bạn, số câu hỏi ghi ngay bên cạnh. Mỗi cột là một ngày. Số gạch chân bấm được.
vai | Vai agent được gọi nhiều | Xếp theo số việc có ghi tên, không phải ai giỏi hơn ai.
vong | Lời khai và bằng chứng | Vòng càng đầy thì càng nhiều việc có gì đó để đối chiếu.
:::

## Đọc trong một phút

1. Chọn khoảng thời gian ở góc trên.
2. Nhìn ô [[Thiếu bằng chứng]]: việc tính năng, sửa lỗi ghi đã xong mà không có số bản, không có nhánh mã. Bấm vào rồi hỏi lại từng việc.
3. Nhìn ô [[Chưa ai nhận]]: việc bạn đã giao từ CRM mà chắc chắn chưa phiên nào đọc. Việc CRM không biết đã đọc hay chưa thì ghi riêng là chưa rõ.
4. Nhìn ô [[Chờ bạn]]: việc đang đợi bạn trả lời.
5. Kéo xuống [[Chưa đủ số để kết luận]] trước khi khen hay chê ai. Chỗ đó ghi điều gì chưa đo được và vì sao.

## Bốn vòng nói gì

| Vòng | Có bằng chứng khi |
|---|---|
| [[Xong có mã đối chiếu]] | Việc có số bản hoặc tên nhánh mã |
| [[Viết mã có kiểm]] | Ngoài người viết còn ghi một agent khác đi kiểm |
| [[Gọi agent có số đo]] | Việc có ghi đã tốn bao nhiêu lượng AI |
| [[Bài học có máy chặn]] | Lỗi cũ đã có bài kiểm tự chặn, không phải nhớ |

## Việc đã giao đang ở đâu

Phần [[Đang ở ngăn Đã giao đội]] đếm giống ngăn Đã giao đội ở Duyệt việc. Việc Sổ đã ghi xong thì không còn ở đây.

| Dòng | Nghĩa là |
|---|---|
| [[Đội đã ghi vào Sổ]] | Có dòng trong Sổ nhận việc này |
| [[Đội đã đọc, chưa ghi]] | Đúng phiên được giao đã đọc |
| [[Chờ đội đọc]] | Chưa ai đọc. Để lâu thì CRM tự đưa về Chờ đội nhận |
| [[Chưa rõ đội đọc chưa]] | Có máy đã đọc nhưng không rõ phiên nào |
| [[Không theo dõi được]] | Bạn chép lệnh tay, hoặc giao từ bản cũ |
| [[Nhân sự AI làm ở dự án]] | Không đi qua đội phần mềm |

Dòng chữ bên dưới cho biết bao nhiêu việc đã bị đưa về vì không ai đọc. Bấm số để xem là việc nào.

## Chưa có số khác với 0

[[Chưa có số]] nghĩa là nguồn chưa có hoặc đang hỏng. Số 0 hoặc chữ Không có việc nào là đã đếm và đúng là không có.

Một tệp Sổ bị hỏng thì đầu màn hiện dải vàng ghi thiếu mấy tệp. Số bên dưới chỉ tính phần đọc được, đừng dùng để kết luận tới khi dải này hết.

Phần [[Kiểm tự động mỗi ngày]] ghi rõ phần trăm tính trên bao nhiêu lượt, từ giờ nào tới giờ nào. CRM chỉ giữ {{trung_tam/pl_github.py:GIU_CHAY}} lượt gần nhất, nên kỳ dài thường thiếu những ngày đầu, và màn ghi thiếu từ lúc nào.

Màn không đưa ra thời gian làm mỗi việc. Giờ giao, giờ xong do người làm tự ghi nên không đem so được.

## Trên điện thoại

Phần hình thu gọn sẵn để thấy danh sách ngay. Bấm nút hình cột cạnh khoảng thời gian để mở. Trên máy tính, màn nhớ bạn đang ẩn hay xem biểu đồ.
