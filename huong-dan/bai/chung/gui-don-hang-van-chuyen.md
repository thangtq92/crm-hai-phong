---
ten: Gửi đơn cho hãng vận chuyển ngay trên CRM
hoi: Đơn chốt xong, gửi cho hãng thế nào mà không phải mở POS Cake?
tom: Tích đơn, chọn hãng, bấm Gửi đơn. CRM chỉ ra đơn nào chưa đi được và theo giúp tới khi có mã vận đơn.
ai: sale, cskh, truong_nhom, quanly
man: don
tep: loi/web/js/di-don.js, loi/web/js/don.js, loi/crm/api_di_don.py, loi/crm/nguon/pk_di.py, loi/crm/quyen.py
tiep: don-dang-o-dau, len-don-dung, doi-chieu-pos, xu-ly-don-hoan
---
Đơn chốt rồi mà nằm chờ thì khách nguội dần, dễ đổi ý. Gửi ngay tại màn Đơn hàng, mã vận đơn tự về, không phải chép qua chép lại.

Cách này chỉ dùng được ở dự án đã nối POS Cake và đã bật đẩy đơn sang đó. Bạn cần quyền [[Tạo và cập nhật đơn]].

:::luong
Chọn đơn | Một đơn hoặc tích nhiều đơn
Xem trước | Đơn nào đi được, đơn nào bị bỏ qua
Chọn hãng | Rồi bấm Gửi đơn
Có mã | Mã vận đơn tự hiện trên đơn
:::

## Gửi đơn đi

:::hinh di-don-chon Xem lại trước khi gửi
so | Ba con số | Bao nhiêu đơn đi được, tiền hàng và tiền hãng phải thu hộ.
bo | Đơn bị bỏ qua | Ghi rõ lý do từng đơn. Các đơn khác vẫn gửi bình thường.
thieu | Đơn thiếu hàng | Vẫn gửi được, nhưng nên hỏi kho trước.
hang | [[Hãng vận chuyển]] | Chọn hãng cho cả lượt này. Hãng có từ hai tài khoản thì chọn thêm tài khoản.
gui | [[Gửi đơn]] | Nút ghi sẵn số đơn sẽ gửi. Bấm một lần, đóng hộp thì việc vẫn chạy.
:::

1. Một đơn thì bấm [[Đi đơn]] ngay trên dòng. Nhiều đơn thì tích từng đơn rồi bấm [[Gửi vận chuyển]].
2. Đọc phần bị bỏ qua và phần thiếu hàng. Có gì chưa ổn thì đóng hộp, sửa đơn trước. Đơn đổi hàng thu thiếu mà chưa được duyệt thì chưa gửi được, xem [Khách xin giảm giá](khach-xin-giam-gia).
3. Chọn hãng rồi bấm [[Gửi đơn]].

Khách từng hoàn hàng thì CRM nhắc ở hộp này. Nên gọi xác nhận lại, hoặc xin cọc rồi hãy gửi.

:::luu-y
CRM gửi được qua Viettel Post và J&T. Hãng khác thì gửi ở POS Cake, trạng thái tự về CRM.
:::

Hộp báo chưa có hãng nào thì người có quyền [[Sao lưu, dữ liệu mẫu]] bấm [[Lấy danh sách hãng]].

## Theo tới khi có mã vận đơn

:::hinh di-don-theo-doi Hộp Theo dõi đi đơn
tom | Dòng tóm tắt | Bao nhiêu đơn đã có mã, bao nhiêu đơn còn chờ.
ma | Đã có mã | Đơn đi xong, không phải làm gì thêm.
loi | Chưa đi được | Đọc lý do ngay bên dưới.
lai | [[Thử lại]] | Bấm sau khi đã sửa chỗ vướng.
khac | [[Chọn hãng khác]] | Hãng này không nhận thì đổi hãng.
:::

| Hiện gì | Bạn làm gì |
|---|---|
| Đang chờ gửi, Đang gửi hãng | Chờ. CRM đang làm |
| Chờ mã vận đơn | Hãng đã nhận lệnh, chưa trả mã. Bấm [[Kiểm tra lại]] nếu chờ lâu |
| Đã có mã | Xong |
| Chưa đi được | Đọc lý do, sửa đơn rồi bấm [[Thử lại]] |

Không cần ngồi canh. Hộp này tự cập nhật trong khoảng 5 phút, sau đó CRM vẫn theo tiếp. Muốn xem lại thì mở [[Theo dõi đi đơn]].

- Một đơn không bị gửi hai lần, kể cả khi bạn bấm lại.
- Tiền thu hộ ở hai bên khác nhau thì CRM dừng đơn đó, để khách không bị thu sai tiền.
- Kho chỉ trừ hàng khi hãng đã nhận hàng, không trừ lúc bấm gửi.

:::vi-du
Bạn tích 12 đơn. CRM báo 10 đơn đi được, 2 đơn bỏ qua vì thiếu địa chỉ. Bạn gửi 10 đơn trước, gọi chị Lan hỏi lại địa chỉ, sửa đơn rồi gửi nốt.
:::

:::do
Cuối buổi, mọi đơn đã chốt đều có mã vận đơn, hoặc có người đang xử lý chỗ vướng.
:::
