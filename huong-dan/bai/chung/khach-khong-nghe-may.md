---
ten: Khách không nghe máy, hẹn lại, từ chối
hoi: Gọi mãi không được thì gọi tiếp hay bỏ?
tom: Ghi đúng kết quả, CRM tự giãn lịch gọi lại. Khách từ chối thì mọi lịch dừng hẳn.
ai: sale, cskh
man: viec
tep: loi/crm/rules.py, loi/crm/core.py, loi/web/js/viec.js
tiep: khach-bi-bo-quen, mot-ngay-voi-crm
---
Gọi dồn dập làm khách khó chịu, bỏ sớm thì mất khách còn mua được. Bạn chỉ cần ghi đúng kết quả, nhịp gọi lại để CRM lo.

## Chọn kết quả nào

| Tình huống | Chọn | CRM làm gì tiếp |
|---|---|---|
| Khách nghe, nói chuyện được | [[Đã nói chuyện]] | Giữ lịch theo mốc, hoặc theo ngày bạn hẹn |
| Khách bận, hẹn lúc khác | [[Khách hẹn gọi lại]] | Nhắc đúng ngày, giờ đó, không gọi trước hẹn |
| Chuông đổ không ai nghe | [[Không nghe máy]] | Nhắc gọi lại hôm sau |
| Số không đúng người | [[Sai số]] | Dừng chăm |
| Khách nói không cần | [[Không nhu cầu]] | Dừng chăm |
| Khách yêu cầu đừng gọi nữa | [[Từ chối liên hệ]] | Dừng mọi lịch gọi, nhắn |

## Không nghe máy

CRM nhắc gọi lại vào hôm sau, mặc định tối đa {{loi/crm/core.py:CAI_DAT[so_lan_goi_nho]}} lần gọi. Vẫn chưa được thì nhịp giãn ra và đổi thành nhắn Zalo hoặc gọi thử lại. Gọi mấy cuộc trong một ngày cũng chỉ tính là một lần. Sau mỗi lần gọi nhỡ, bạn chép tin nhắn soạn sẵn gửi khách để khách biết ai vừa gọi.

## Khách từ chối

Chọn [[Từ chối liên hệ]] thì mọi lịch gọi và chăm sóc dừng ngay. Số được nhớ lại để lần sau không ai nhập thành khách mới. Chỉ người được giao quyền mới mở lại được, và phải ghi lý do, ví dụ khách chủ động nhắn lại.

:::luu-y
Đừng chọn Từ chối liên hệ khi khách chỉ bận hoặc chưa cần. Chọn nhầm là khách biến khỏi lịch của cả đội.
:::

:::do
- Khách không nghe máy có việc gọi lại ở ngày khác.
- Khách hẹn giờ nào thì việc hiện đúng giờ đó.
:::
