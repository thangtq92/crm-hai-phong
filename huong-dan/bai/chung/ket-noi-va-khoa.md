---
ten: Kết nối và khóa: quản lý ở một chỗ
hoi: Khóa nào đang chạy, khóa nào phải làm mới, khóa nào bỏ được?
tom: Mọi khóa xếp thành bốn nhóm: cần làm ngay, đang chạy, có thể bỏ, chưa nối. Thử, đổi, bỏ ngay tại dòng. Khóa mới hỏng thì khóa cũ vẫn chạy.
ai: giam_doc
man: khoa-ket-noi
tep: trung_tam/web/js/khoa-ket-noi.js, trung_tam/web/js/khoa-ket-noi-buoc.js, trung_tam/web/js/khoa-ket-noi-noi.js, trung_tam/khoa_noi_dung.py, trung_tam/khoa_xep.py, trung_tam/khoa_ket_noi.py, loi/crm/khoa_ket_noi.py, loi/crm/khoa_rieng.py, trung_tam/cau_hinh.py
tiep: suc-khoe-he-thong, giu-ban-sao-du-lieu, cai-dat-he-thong
---
Khóa là chìa để CRM lấy đơn từ POS Cake, chi phí từ Facebook, gọi AI. Khóa hỏng thì số ngừng về. Khóa lộ thì người lạ xem được đơn và khách.

Mở Quản trị, nhóm Hệ thống, màn Kết nối và khóa. Chỉ Chủ hệ thống mở được.

:::hinh khoa-ket-noi Màn Kết nối và khóa
so | Bốn số đầu màn | Mỗi khóa nằm đúng một nhóm. Bấm vào số để tới nhóm đó.
lam | [[Cần làm ngay]] | Mỗi khóa kèm một câu phải làm gì và một nút để làm.
chay | [[Đang chạy]] | Khóa đang dùng tốt, giữ nguyên.
them | Nút ba chấm | Các việc khác với khóa: thử, đổi, bỏ, xem cách lấy.
bo | [[Có thể bỏ]] | Khóa có mà không dùng tới, kèm lý do.
lai | [[Lấy trạng thái mới]] | Hỏi lại tất cả ngay lúc này.
:::

## Khóa nằm ở nhóm nào

| Nhóm | Khi nào | Bạn làm gì |
|---|---|---|
| Cần làm ngay | Hỏng, hết hạn, có máy bị từ chối, hoặc còn không quá {{trung_tam/khoa_xep.py:SAP_HET}} ngày | Bấm nút màu đậm ở dòng đó |
| Đang chạy | Đang bật và chạy được, kể cả Page đã tắt lấy tin mà vẫn trả lời khách | Không phải làm gì |
| Có thể bỏ | Có khóa mà dự án chưa bật, hoặc {{trung_tam/khoa_xep.py:IM}} ngày không máy nào gọi | Không định dùng thì bấm Bỏ |
| Chưa nối | Chưa có khóa | Cần thì nối, không cần thì để vậy |

Mỗi dòng cho biết khóa dùng để làm gì, bỏ thì mất gì, chạy lần cuối lúc nào, hạn tới đâu. Ghi [[Chưa có số]] nghĩa là CRM chưa ghi được lần chạy nào.

POS Cake, Facebook, các AI không cho CRM biết ngày hết hạn. Dòng đó ghi [[Bên kia không báo hạn cho CRM]]. Khóa bạn đặt hạn ở trang bên kia thì tự ghi ngày lại. Khóa hỏng thì CRM chuyển nó sang Cần làm ngay.

Dưới tên khóa có ghi chiều: [[CRM gọi ra ngoài]] là khóa CRM dùng để lấy số của nơi khác. [[Máy khác gọi vào CRM]] là khóa CRM cấp cho phiên Claude.

## Đổi một khóa

1. Tìm dòng của khóa, xem đúng tên dự án. Bấm [[Đổi khóa]], không thấy nút thì bấm ba chấm ở cuối dòng. Chưa có khóa thì nút ghi [[Dán khóa]].
2. Làm theo các bước hiện trong hộp để tạo khóa mới ở trang bên kia.
3. Dán khóa, nhập mật khẩu đăng nhập CRM của bạn, bấm [[Thử và lưu]].
4. Quay lại trang bên kia, xóa khóa cũ.

CRM kiểm khóa trước khi lưu. Khóa POS phải xem được đúng cửa hàng đang nối. Khóa Facebook phải xem được đủ tài khoản quảng cáo đang lấy số. Không đạt thì CRM nói rõ lý do và giữ nguyên khóa cũ. Dán thử sai không làm khóa đang chạy bị báo hỏng.

:::luu-y
Đừng gửi khóa qua chat, Zalo, email. Nghi lộ thì đổi ngay, rồi xóa khóa cũ ở trang bên kia. Chỉ đổi trong CRM thì người có khóa cũ vẫn dùng được.
:::

## Kết nối phải mở chỗ khác để đổi

Tin nhắn Pancake có khóa riêng từng Page. Google Sheet, Google Drive, hộp thư gửi có nhiều bước riêng. Website WordPress, lịch chạy và khóa phiên của Trợ lý chuyên môn cũng vậy. Khóa AI trò chuyện của nhân sự AI đi kèm mức tiền mỗi tháng nên đặt ở Báo cáo đội AI, chỉ người duyệt bản thấy. Các dòng này có nút [[Mở chỗ cài]] đưa bạn tới đúng màn. Mỗi Page là một dòng riêng, nên Page nào hỏng là thấy ngay Page đó.

Page ghi [[Đã tắt lấy tin, vẫn dùng để trả lời khách]] thì đừng gỡ khóa: nhân viên còn dùng khóa đó để trả lời. Tắt cả lấy tin và trả lời thì Page mới sang Có thể bỏ. Lúc trả lời mà Pancake không nhận khóa thì Page tự sang Cần làm ngay.

## Khóa CRM cấp cho máy khác

Dòng ghi Máy khác gọi vào CRM là khóa CRM tạo ra cho phiên Claude. Mỗi khóa chỉ mở đúng một việc, dùng 90 ngày. Còn 14 ngày, rồi còn 3 ngày, CRM báo chuông cho Chủ. Chỉ người duyệt bản thấy các khóa này, người khác mở màn thì bốn số cũng không tính chúng.

Bấm [[Nơi đang dùng khóa này]] để xem dây nối tới từng máy vừa gọi: xanh là dùng được, đỏ là bị từ chối. Mỗi dòng có tên môi trường, tài khoản Claude, giờ gọi, đường mở phiên. Màn tự lấy lại 20 giây một lần, khóa đổi tình trạng thì tự sang nhóm khác. Chưa có khóa mà vẫn có máy gọi thì nút này ghi [[Máy đang gọi vào]]. Tên và tài khoản do máy gọi tự khai, CRM không tự biết được.

## Đội báo không đọc được việc

1. Mở màn này. Đầu màn có dải đỏ ghi máy nào bị từ chối và vì sao. Bấm [[Sửa ngay]]. Không có dải đỏ thì mở [[Nơi đang dùng khóa này]] hoặc [[Máy đang gọi vào]] ở dòng của khóa. Máy ghi chưa xác minh mà đúng là của bạn thì bấm [[Đúng là máy của tôi, xem cách gắn khóa]]. Không phải máy của bạn thì bỏ qua.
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
Nhóm Cần làm ngay về 0, nhóm Có thể bỏ không còn khóa nào bạn không định dùng, và trang bên kia không còn khóa cũ.
:::
