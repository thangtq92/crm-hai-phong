---
ten: Nối POS Cake để đơn tự về CRM
hoi: Làm sao để đỡ nhập đơn hai lần?
tom: Tạo khóa ở POS Cake, tự dán vào CRM, xem trước cho khớp rồi mới bật.
ai: quanly, giam_doc
man: ket-noi
tep: loi/web/js/ket-noi.js, loi/crm/api_nguon.py, loi/web/js/dong-bo.js, loi/crm/quyen.py
tiep: doi-chieu-pos, ton-kho-dut-hang, don-dang-o-dau
---
Nhập đơn ở hai nơi vừa tốn công vừa dễ sai. Nối một lần, đơn, tình trạng giao, sản phẩm và tồn kho tự về CRM.

Màn Kết nối dành cho người quản lý dữ liệu. Riêng khóa thì chỉ Chủ hệ thống dán, đổi, xóa được, mỗi lần đều hỏi mật khẩu đăng nhập của Chủ. Bật và tắt kết nối cũng do Chủ, hoặc người được Chủ cấp quyền [[Bật kết nối, đặt trần tiền]]. Làm lần đầu nên có người đang dùng POS Cake ngồi cạnh để so số.

:::luong
Tạo khóa | Làm ở POS Cake
Dán khóa | Chủ hệ thống tự tay dán vào CRM
Xem trước | So vài đơn, CRM chưa ghi gì
Bật | Đơn bắt đầu tự về
:::

## Bước 1: Tạo khóa và dán vào CRM

:::hinh kho-ket-noi Màn Kết nối khi chưa có khóa
buoc | Cách tạo khóa | Làm đúng thứ tự này ở POS Cake. Chỉ cần lấy đơn về thì chọn khóa chỉ đọc.
khoa | Khóa API | Chủ hệ thống tự dán vào ô này, người khác không thấy ô.
luu | [[Lưu khóa]] | CRM hỏi thử POS Cake trước, dùng được mới lưu. Lưu xong chỉ hiện 4 ký tự cuối.
hd | [[Hướng dẫn]] | Mở ra các bước và cách xử lý lỗi thường gặp.
:::

:::luu-y
Ai có khóa là xem được đơn và khách của bạn. Đừng gửi khóa qua chat, Zalo hay email, kể cả gửi cho người hỗ trợ.
:::

Muốn đơn lên ở CRM tự sang POS Cake thì khóa cần thêm quyền ghi đơn hàng.

## Bước 2: Kiểm tra và xem trước

1. Bấm [[Kiểm tra kết nối]]. CRM hiện các cửa hàng mà khóa này xem được.
2. Chọn cửa hàng, chọn [[Lấy lùi]] bao nhiêu ngày.
3. Ô [[Tách cửa hàng]] quyết định tên cửa hàng ghi trên đơn. Chưa rõ thì để như máy chọn, xem trước rồi đổi.
4. Bấm [[Xem trước]]. Bước này CRM chưa ghi gì.
5. Mở vài đơn bên POS Cake, so mã đơn, trạng thái và tổng tiền.

## Bước 3: Bật kết nối

Số khớp thì bấm [[Bật kết nối]]. Từ đó đơn mới tự về. Dự án còn khách mẫu để tập dùng thì phải xóa khách mẫu trước.

Bật xong, làm nốt ba việc:

- Tab Nhân viên: nối người bên POS Cake với người trong CRM. Không nối thì doanh số không vào đúng người.
- Tab Sản phẩm: khớp mẫu nào CRM chưa tự nhận ra.
- Tab [[Cần xử lý]]: đơn chưa vào được CRM, kèm lý do. Thiếu số điện thoại thì bấm [[Nhập số]], đơn không cần thì [[Bỏ qua]].

## Mỗi ngày nhìn gì

- Dòng [[Lấy gần nhất]] ở đầu màn: cách đây vài phút là bình thường.
- Số đơn cần xử lý: nên về 0 trước khi hết ngày.
- Tab [[Có thể trùng]]: hai đơn rất giống nhau, một ở CRM, một ở POS Cake. Xem rồi chọn [[Là một đơn]] hoặc [[Hai đơn khác nhau]].

Cần số mới ngay thì bấm [[Lấy ngay]].

## Khi có trục trặc

| Thấy gì | Làm gì |
|---|---|
| Không nhận khóa, thiếu quyền | Chép lại nguyên khóa. Vẫn lỗi thì mở thêm quyền xem cho khóa ở POS Cake |
| Khóa sai nhiều lần, bị khóa tạm | Chờ 5 phút rồi dán lại khóa đúng |
| Đơn không về | Xem lần lấy gần nhất và lời báo lỗi, rồi bấm Lấy ngay |
| Thiếu vài đơn mấy ngày trước | Bấm nút ba chấm, chọn [[Đối chiếu lại 7 ngày]] |
| Nghi lộ khóa | Xóa khóa đó ở POS Cake, tạo khóa mới, rồi nhờ Chủ hệ thống chọn [[Đổi khóa]] |

Chủ hệ thống chọn [[Tắt kết nối]] thì đơn mới thôi về. Dự án đang đồng bộ Đã xác nhận thì các đơn còn chờ báo sang POS Cake cũng bị bỏ, bật lại không tự gửi. Đơn xác nhận ở POS Cake trong lúc tắt cũng không tự ghi vào CRM.

:::do
Lên thử một đơn ở POS Cake, ít phút sau thấy đúng đơn đó trong CRM, đúng khách, đúng tiền, đúng người bán.
:::
