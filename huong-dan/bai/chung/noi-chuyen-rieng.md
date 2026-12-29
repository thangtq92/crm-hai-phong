---
ten: Nói chuyện riêng 15 phút với từng người
hoi: Lâu rồi chưa ngồi riêng với từng người trong nhóm, bắt đầu nói từ đâu?
tom: Hai tuần một lần, 15 phút. CRM soạn sẵn việc đã xong, chỗ vướng, lời khen, điều đã hứa lần trước. Trên CRM chỉ hai người trong buổi mở được ghi chú.
ai: moi_nguoi, truong_nhom, quanly
man: noi-chuyen
tep: trung_tam/noi_chuyen.py, trung_tam/noi_rieng.py, trung_tam/web/js/noi-chuyen.js
tiep: viec-duoc-giao, giao-viec-theo-muc-tieu
---
Buổi này để hỏi thăm, gỡ vướng và nhớ lời đã hứa. Không chấm điểm, không trừ điểm, không xếp hạng ai.

Phần này có sẵn, không phải bật. Chưa ai hẹn thì CRM không nhắc gì.

## Quản lý hẹn

1. Mở màn Nói chuyện riêng ở trang làm việc chung. Mục [[Người bạn quản lý]] có mọi người bạn trực tiếp quản lý. Thiếu ai thì nhờ Nhân sự điền ô Quản lý trực tiếp trong hồ sơ của người đó.
2. Bấm [[Hẹn]], chọn ngày và giờ. Người kia có chuông ngay.
3. Bận thì một trong hai người bấm [[Dời lịch]].

:::hinh nc-ds Danh sách của quản lý
ql | [[Với quản lý của bạn]] | Buổi giữa bạn và quản lý của bạn. Quản lý là người đặt lịch.
nhom | [[Người bạn quản lý]] | Mỗi người một dòng, ghi lần nói chuyện gần nhất.
mo | [[Mở buổi hẹn]] | Vào xem phần soạn sẵn, ghi chú và điều hứa.
hen | [[Hẹn]] | Chọn ngày, giờ cho người chưa có lịch.
:::

Từ 8 giờ sáng ngày hẹn, cả hai được nhắc. Hôm sau chưa bấm xong buổi thì CRM hỏi quản lý một lần.

Nhân viên không tự đặt lịch được. Muốn nói chuyện thì nhắn quản lý.

## Trong buổi

:::hinh nc-buoi Màn của một buổi
soan | [[CRM soạn sẵn]] | Đọc trước khi ngồi xuống nói chuyện.
hua | [[Đã hứa lần trước]] | Làm rồi thì đánh dấu vào ô.
ghi | Ghi chú của hai người | Điều cần nhớ sau buổi này.
them | [[Thêm điều hứa]] | Chọn ai hứa, ghi sẽ làm gì, trước ngày nào.
xong | [[Đã nói chuyện]] | Bấm khi nói chuyện xong, rồi hẹn buổi sau.
:::

Bên trái là phần [[CRM soạn sẵn]], tính từ lần nói chuyện trước. Chưa có lần nào thì tính {{trung_tam/noi_chuyen.py:CACH}} ngày gần đây. Đi từ trên xuống: điều đã hứa, việc đã xong, chỗ vướng, lời khen.

Bên phải ghi điều cần nhớ. Mỗi điều hứa ghi rõ ai làm, tối đa 10 điều một buổi. Bấm [[Lưu ghi chú]].

Xong thì bấm [[Đã nói chuyện]]. CRM gợi ý sẵn buổi sau, rơi vào ngày nghỉ thì dời tới ngày làm gần nhất.

## Ai đọc được ghi chú

- Trên CRM chỉ hai người trong buổi. Chủ hệ thống có thêm tab [[Cả công ty]], chỉ thấy lần nói chuyện gần nhất là ngày nào.
- Đổi quản lý thì quản lý mới bắt đầu từ trang trắng. Ghi chú cũ vẫn ở với hai người cũ.
- Có người đặt lại mật khẩu cho bạn thì ghi chú cũ tạm khóa, tới khi người còn lại hỏi trực tiếp bạn rồi bấm mở lại. Bạn tự đổi mật khẩu thì không bị khóa.

:::luu-y
Chữ được lưu trên máy chủ chạy CRM, nên người quản lý máy chủ vẫn có cách đọc. Đừng ghi mật khẩu vào đây.

Ghi chú không nằm trong bản sao lưu. Máy chủ hỏng ổ đĩa thì không lấy lại được.
:::
