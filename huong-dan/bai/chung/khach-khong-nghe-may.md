---
ten: Khách không nghe máy, hẹn lại, từ chối
hoi: Gọi mãi không được thì gọi tiếp hay bỏ?
tom: Ghi đúng kết quả, CRM tự giãn lịch gọi lại. Khách từ chối thì mọi lịch dừng hẳn.
ai: sale, cskh
man: viec
tep: loi/crm/rules.py, loi/crm/core.py, loi/web/js/viec.js, loi/web/js/tien-trinh.js, loi/web/js/mat-khach.js
tiep: khach-bi-bo-quen, mot-ngay-voi-crm
---
Gọi dồn dập làm khách khó chịu, bỏ sớm thì mất khách còn mua được. Bạn chỉ cần ghi đúng kết quả, nhịp gọi lại để CRM lo.

## Ghi kết quả trong nửa phút

:::hinh ban-ket-qua Chọn kết quả trước, các ô bên dưới đổi theo
kq | Kết quả cuộc gọi | Chọn một ô. Trên máy tính bấm phím số ghi trên ô cho nhanh.
chot | [[Khách chốt đơn]] | Lưu cuộc gọi rồi mở luôn phiếu lên đơn.
ghi | [[Chi tiết cuộc gọi]] | Ô này mở sẵn, gõ được ngay trong lúc gọi. Ghi điều khách nói để lần sau nhắc lại đúng chuyện.
hen | [[Hẹn liên hệ lại]] | Có dấu sao đỏ là phải chọn ngày. Khách nói giờ nào thì ghi giờ đó.
tt | [[Chuyển trạng thái]] | Để nguyên thì CRM tự chuyển theo quy trình.
luu | [[Lưu kết quả]] | Việc này xong, CRM đặt việc kế tiếp.
:::

## Chọn kết quả nào

| Tình huống | Chọn | CRM làm gì tiếp |
|---|---|---|
| Khách nghe, nói chuyện được | [[Đã nói chuyện]] | Giữ lịch theo mốc, hoặc theo ngày bạn hẹn |
| Khách bận, hẹn lúc khác | [[Khách hẹn gọi lại]] | Nhắc đúng ngày, giờ đó, không gọi trước hẹn |
| Chuông đổ không ai nghe | [[Không nghe máy]] | Nhắc gọi lại hôm sau |
| Nhắn Zalo thay vì gọi | [[Đã gửi tin nhắn]] | Khách không còn việc nào khác thì 2 ngày sau nhắc xem khách trả lời chưa |
| Số không đúng người | [[Sai số]] | Dừng chăm |
| Khách nói không cần | [[Không nhu cầu]] | Dừng chăm. Khách đã từng mua thì lịch chăm sau mua vẫn giữ |
| Khách yêu cầu đừng gọi nữa | [[Từ chối liên hệ]] | Dừng mọi lịch gọi, nhắn |

## Không nghe máy

CRM nhắc gọi lại vào hôm sau, mặc định tối đa {{loi/crm/core.py:CAI_DAT[so_lan_goi_nho]}} lần gọi. Vẫn chưa được thì nhịp giãn ra và đổi thành nhắn Zalo hoặc gọi thử lại. Gọi mấy cuộc trong một ngày cũng chỉ tính là một lần.

Bạn tự chọn ngày hẹn thì CRM nhắc đúng ngày đó, và lần gọi này vẫn tính là một lần không nghe máy.

:::hinh ban-khong-nghe Gọi nhỡ thì gửi luôn một tin nhắn
kq | [[Không nghe máy]] | Chọn khi chuông đổ mà không ai nghe.
chep | [[Chép tin nhắn]] | Tin đã có tên khách, tên bạn. Dán vào Zalo để khách biết ai vừa gọi.
hen | [[Hẹn liên hệ lại]] | Để trống thì CRM tự nhắc. Chỉ chọn khi bạn biết giờ khách rảnh.
luu | [[Lưu kết quả]] | Trên điện thoại, chạm Không nghe máy là tự lưu sau 5 giây, bấm nhầm thì có nút [[Hoàn tác]].
:::

## Khách từ chối

Chọn [[Không nhu cầu]] với khách chưa mua, hoặc [[Từ chối liên hệ]], thì bấm thêm một lý do ở [[Vì sao khách dừng?]] mới lưu được. Không có lý do nào đúng thì chọn [[Khác]], ghi thêm hay không tùy bạn.

Chọn [[Từ chối liên hệ]] thì mọi lịch gọi và chăm sóc dừng ngay. Số được nhớ lại để lần sau không ai nhập thành khách mới. Chỉ người được giao quyền mới mở lại được, và phải ghi lý do, ví dụ khách chủ động nhắn lại.

:::luu-y
Đừng chọn Từ chối liên hệ khi khách chỉ bận hoặc chưa cần. Chọn nhầm là khách biến khỏi lịch của cả đội.
:::

:::do
- Khách không nghe máy có việc gọi lại ở ngày khác.
- Khách hẹn giờ nào thì việc hiện đúng giờ đó.
:::
