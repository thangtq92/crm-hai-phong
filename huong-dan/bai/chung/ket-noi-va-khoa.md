---
ten: Kết nối và khóa: quản lý ở một chỗ
hoi: Khóa POS, Facebook, AI sắp hỏng hoặc nghi bị lộ thì đổi ở đâu?
tom: Xem mọi khóa của các dự án trên một màn, thử, đổi, bỏ ngay tại đó. Khóa mới hỏng thì khóa cũ vẫn chạy.
ai: giam_doc
man: khoa-ket-noi
tep: trung_tam/web/js/khoa-ket-noi.js, trung_tam/web/js/khoa-ket-noi-buoc.js, trung_tam/khoa_ket_noi.py, loi/crm/khoa_ket_noi.py, trung_tam/cau_hinh.py
tiep: suc-khoe-he-thong, giu-ban-sao-du-lieu, cai-dat-he-thong
---
Khóa là chìa để CRM lấy đơn từ POS Cake, chi phí từ Facebook, gọi AI. Khóa hỏng thì số ngừng về. Khóa lộ thì người lạ xem được đơn và khách.

Mở Quản trị, nhóm Hệ thống, màn Kết nối và khóa. Chỉ Chủ hệ thống mở được.

:::hinh khoa-ket-noi Màn Kết nối và khóa
giu | Lời nhắc giữ khóa | Đã lưu là không ai xem lại được, kể cả Chủ. Màn chỉ hiện 4 chữ cuối.
thu | [[Thử]] | Hỏi bên kia xem khóa đang dùng còn chạy không.
doi | [[Đổi khóa]] | Dán khóa mới. CRM thử trước, dùng được mới lưu.
bo | [[Bỏ]] | CRM thôi dùng kết nối này. Số đã lấy về vẫn còn.
mo | [[Mở để bật]] | Có khóa rồi nhưng dự án chưa bật kết nối.
cach | [[Cách lấy khóa]] | Từng bước lấy khóa ở trang bên kia, có sẵn đường mở.
:::

## Đổi một khóa

1. Tìm thẻ của kết nối, tìm đúng dự án, bấm [[Đổi khóa]]. Chưa có khóa thì nút ghi [[Dán khóa]].
2. Làm theo các bước hiện trong hộp để tạo khóa mới ở trang bên kia.
3. Dán khóa, nhập mật khẩu đăng nhập CRM của bạn, bấm [[Thử và lưu]].
4. Quay lại trang bên kia, xóa khóa cũ.

CRM kiểm khóa trước khi lưu. Khóa POS phải xem được đúng cửa hàng đang nối. Khóa Facebook phải xem được đủ tài khoản quảng cáo đang lấy số. Không đạt thì CRM nói rõ lý do và giữ nguyên khóa cũ.

:::luu-y
Đừng gửi khóa qua chat, Zalo, email. Nghi lộ thì đổi ngay, rồi xóa khóa cũ ở trang bên kia. Chỉ đổi trong CRM thì người có khóa cũ vẫn dùng được.
:::

## Kết nối phải mở chỗ khác để đổi

Tin nhắn Pancake có khóa riêng từng Page. Google Sheet, Google Drive, hộp thư gửi có nhiều bước riêng. Các thẻ này có nút [[Mở chỗ cài]] đưa bạn tới đúng màn.

## Khóa CRM cấp cho máy khác

Phần dưới cùng là khóa CRM tạo ra cho phiên Claude gọi vào. Mỗi khóa chỉ mở đúng một việc, dùng 90 ngày. Còn 14 ngày, rồi còn 3 ngày, CRM báo chuông cho Chủ. Chỉ người duyệt bản thấy phần này.

## Thông số phần mềm

Hai địa chỉ CRM dùng khi chạy: kho mã trên GitHub và tài liệu ghi yêu cầu. Đổi bằng nút [[Đổi]], có hỏi mật khẩu. Xóa trắng rồi lưu thì về địa chỉ sẵn có. Phần này cũng chỉ người duyệt bản thấy.

## CRM tự canh các khóa

Mỗi phút CRM soi tệp giữ khóa trên máy chủ. Tệp hỏng, không đọc được, hoặc người khác trên máy chủ đọc được thì Chủ nhận chuông. Xem lại ở Sức khỏe hệ thống, nhóm Bảo mật.

## Có người vừa đổi khóa mà không phải mình

Mỗi lần đổi hoặc bỏ khóa ở màn này, mọi Chủ hệ thống nhận chuông, kèm tên người làm. Không phải người của mình thì đổi lại khóa và mật khẩu ngay.

Đổi khóa ngay trong từng dự án vẫn được như trước. Cách đó chưa hỏi mật khẩu, và không hiện tên người đổi ở màn này.

:::do
Mọi thẻ đang dùng ghi Đang dùng, bấm Thử đều được, và trang bên kia không còn khóa cũ nào.
:::
