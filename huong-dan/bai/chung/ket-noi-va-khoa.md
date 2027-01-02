---
ten: Kết nối và khóa: quản lý ở một chỗ
hoi: Khóa POS, Facebook, AI sắp hỏng hoặc nghi bị lộ thì đổi ở đâu?
tom: Xem mọi khóa của các dự án trên một màn, thử, đổi, bỏ ngay tại đó. Khóa mới hỏng thì khóa cũ vẫn chạy.
ai: giam_doc
man: khoa-ket-noi
tep: trung_tam/web/js/khoa-ket-noi.js, trung_tam/web/js/khoa-ket-noi-buoc.js, trung_tam/web/js/khoa-ket-noi-noi.js, trung_tam/khoa_noi_dung.py, trung_tam/khoa_ket_noi.py, loi/crm/khoa_ket_noi.py, trung_tam/cau_hinh.py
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

Tin nhắn Pancake có khóa riêng từng Page. Google Sheet, Google Drive, hộp thư gửi có nhiều bước riêng. Khóa AI trò chuyện của nhân sự AI đi kèm mức tiền mỗi tháng nên đặt ở Báo cáo đội AI, chỉ người duyệt bản thấy. Các thẻ này có nút [[Mở chỗ cài]] đưa bạn tới đúng màn.

## Khóa CRM cấp cho máy khác

Phần dưới cùng là khóa CRM tạo ra cho phiên Claude gọi vào. Mỗi khóa chỉ mở đúng một việc, dùng 90 ngày. Còn 14 ngày, rồi còn 3 ngày, CRM báo chuông cho Chủ. Chỉ người duyệt bản thấy phần này.

Dưới mỗi khóa là dây nối tới từng máy vừa gọi: xanh là dùng được, đỏ là bị từ chối. Mỗi dòng có tên môi trường, tài khoản Claude, giờ gọi, đường mở phiên. Màn tự lấy lại 20 giây một lần, bấm [[Lấy trạng thái mới]] để lấy ngay. Tên và tài khoản do máy gọi tự khai, CRM không tự biết được.

## Đội báo không đọc được việc

1. Mở màn này. Đầu màn có dải đỏ ghi máy nào bị từ chối và vì sao. Bấm [[Sửa ngay]].
2. Làm bốn ô từ trái sang: Lấy khóa, Mở đúng môi trường, Gắn khóa, Thử lại. Ô nào cần dán thì có nút chép sẵn. Claude chỉ cho một bí mật mỗi địa chỉ: đã có dòng địa chỉ CRM thì bấm bút chì, thêm tiêu đề rồi dán lại đủ mọi khóa, đừng thêm bí mật mới và đừng xóa dòng cũ.
3. Bấm [[Chép câu thử]], dán vào một phiên Claude mới ở đúng môi trường đó.
4. Dây nối chuyển từ đỏ sang xanh, ghi [[Dùng được]] là xong. Lúc này mới giao việc lại.

Mỗi tài khoản Claude có môi trường riêng. Gắn khóa ở tài khoản này thì tài khoản kia vẫn phải gắn. Hộp Giao cho đội cũng báo trước khi lần gần nhất đội chưa đọc được việc.

## Thông số phần mềm

Hai địa chỉ CRM dùng khi chạy: kho mã trên GitHub và tài liệu ghi yêu cầu. Đổi bằng nút [[Đổi]], có hỏi mật khẩu. Xóa trắng rồi lưu thì về địa chỉ sẵn có. Phần này cũng chỉ người duyệt bản thấy.

## CRM tự canh các khóa

Mỗi phút CRM soi tệp giữ khóa trên máy chủ. Tệp hỏng, không đọc được, hoặc người khác trên máy chủ đọc được thì Chủ nhận chuông. Xem lại ở Sức khỏe hệ thống, nhóm Bảo mật.

## Có người vừa đổi khóa mà không phải mình

Mỗi lần đổi hoặc bỏ khóa ở màn này, mọi Chủ hệ thống nhận chuông, kèm tên người làm. Không phải người của mình thì đổi lại khóa và mật khẩu ngay.

Trong từng dự án cũng chỉ Chủ hệ thống thấy ô dán khóa và nút đổi, bỏ khóa. Đổi ở đó cũng phải nhập mật khẩu và CRM cũng thử khóa trước khi lưu. Quản lý dự án vẫn kiểm tra, xem trước được nhưng không đụng được khóa. Nên đổi ở màn này vì có thêm chuông báo cho mọi Chủ.

:::do
Mọi thẻ đang dùng ghi Đang dùng, bấm Thử đều được, và trang bên kia không còn khóa cũ nào.
:::
