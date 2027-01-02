---
ten: Tạo tài khoản và dự án
hoi: Có người mới, có người nghỉ, mở thêm dự án thì làm ở đâu?
tom: Mỗi người một tài khoản dùng cho mọi dự án. Người nghỉ thì khóa ngay và giao khách cho người khác trong cùng một lần.
ai: quanly, giam_doc
man: nhan-su, du-an, chon
tep: trung_tam/web/js/nhan-su.js, trung_tam/web/js/du-an.js, trung_tam/web/js/du-an-ds.js, trung_tam/web/js/khoi-dong.js, trung_tam/web/js/ns-luong.js, trung_tam/web/js/dang-nhap.js, trung_tam/tai_khoan.py, trung_tam/nen.py, trung_tam/cai_dat_ht.py, loi/crm/quyen.py
tiep: ai-xem-duoc-gi, nhat-ky-su-dung, cai-dat-he-thong
---
Người mới chờ cả buổi mới có tài khoản là mất một buổi làm. Người đã nghỉ mà vẫn vào được là mất khách. Hai việc này đều làm ở màn Tài khoản, mỗi việc chừng một phút.

Trước hết, phân biệt hai loại vai:

| Loại vai | Dùng để làm gì |
|---|---|
| [[Vai hệ thống]] | Quyền trong phần quản trị chung của công ty. Nhân viên bình thường là [[Thành viên]] |
| Vai trò ở từng dự án | Quyền trong một dự án, ví dụ sale ở dự án này, marketing ở dự án kia |

## Nhìn nhanh ai đang có quyền gì

Mở màn Tài khoản trong phần quản trị. Chủ hệ thống và Quản trị nhân sự dùng được màn này, nhưng Quản trị nhân sự chỉ thêm, sửa được tài khoản [[Thành viên]]. Các vai hệ thống khác, vai Quản lý dự án và vai trò xem được khách cả đội thì chỉ Chủ hệ thống cấp. Menu dài thì bấm tên nhóm để gập lại, máy nhớ cho lần sau.

:::hinh ht-tai-khoan Màn Tài khoản
tim | Ô tìm và hai ô lọc | Tìm theo tên, lọc theo dự án hoặc trạng thái.
da | [[Dự án và vai trò]] | Người này vào được dự án nào, giữ vai trò gì.
sua | [[Sửa]] | Đổi vai trò, đặt lại mật khẩu, khóa tài khoản.
them | [[Thêm người]] | Tạo tài khoản cho người mới.
vai | [[Vai nào làm gì]] | Bảng so sánh quyền của từng vai hệ thống.
:::

Thấy thêm thẻ [[Hồ sơ cũ chưa nối]] nghĩa là còn hồ sơ có từ trước chưa gắn với tài khoản nào. Nối hết thì thẻ này tự ẩn.

Hàng ô đầu màn vừa là số đếm vừa là nút lọc. Thỉnh thoảng bấm [[Lâu chưa vào]] và [[Chưa vào lần nào]]: ai không còn dùng thì khóa lại.

## Thêm người mới

Bấm [[Thêm người]] rồi điền một lần cho mọi dự án:

1. Gõ tên thật. Ở ô [[Tên đăng nhập]], nhập email hoặc số điện thoại của người đó. CRM không nhận tên kiểu khác.
2. [[Vai hệ thống]] để [[Thành viên]], trừ khi người đó làm quản trị.
3. Đặt [[Mật khẩu ban đầu]]. Ít nhất {{trung_tam/cai_dat_ht.py:MAC_DINH[mk]}} ký tự nếu chưa đổi trong Cài đặt hệ thống, vai quản trị 10 ký tự.
4. Điền [[Email]] và [[Ngày sinh]] nếu có. Tên đăng nhập là email thì ô Email để trống cũng được.
5. Ở [[Vai trò ở từng dự án]], chọn vai trò cho dự án cần vào. Dự án khác để [[Không vào]].
6. Bấm [[Tạo tài khoản]].

CRM tự tạo luôn hồ sơ nhân viên và người đó phải chấm công từ hôm nay. Tài khoản [[Chủ hệ thống]] thì không phải chấm công. Sau đó mở màn Nhân viên để chọn phòng, ca làm và sửa ngày vào làm. Nếu đã có hồ sơ cùng tên từ trước, CRM không tạo thêm mà nhắc bạn nối tài khoản vào hồ sơ đó.

:::do
Người mới đăng nhập được và thấy đúng dự án của mình. Màn đầu tiên là [Trang của tôi](trang-cua-toi), bấm tên dự án ở đầu trang để vào làm.
:::

Người mới vào làm thì quản lý bấm bắt đầu [đón người mới trong 30 ngày đầu](ho-so-nhan-vien#don-nguoi-moi-trong-30-ngay-dau) ở Trang của tôi. CRM không tự bật.

## Người nghỉ việc, quên mật khẩu, đổi việc

Bấm [[Sửa]] ở dòng của người đó. Trên điện thoại thì chạm vào tên.

:::hinh ht-sua-nguoi Sửa tài khoản của một người
da | Vai trò ở từng dự án | Chọn Không vào là người đó hết vào dự án ấy. Đang giữ khách thì CRM hỏi giao cho ai.
mk | [[Đặt lại mật khẩu]] | Người đó bị đăng xuất khỏi mọi máy, phải vào bằng mật khẩu mới. CRM không nhận mật khẩu dễ đoán như 12345678, matkhau123, số điện thoại hay trùng tên; nên ghép vài từ không liên quan.
khoa | [[Khóa tài khoản]] | Người đó mất quyền vào ngay lập tức. CRM hỏi ai nhận khách ở từng dự án.
luu | [[Lưu]] | Có dự án chưa lưu được thì CRM nói rõ là dự án nào.
:::

:::luu-y
Khi khóa, nên chọn luôn người nhận khách. Việc đang chờ, sự cố đang xử lý và hội thoại người đó đang giữ cũng sang người nhận. Chọn [[Để nguyên, chia sau]] thì khách vẫn đứng tên người đã nghỉ và chưa có ai chăm. Khách mới nhắn mà Pancake vẫn gắn cho người đã nghỉ thì hội thoại sang người nhận; không chọn ai thì để trống cho quản lý chia. Người nhận phải đang hoạt động.
:::

Khóa ở Cài đặt, mục Nhân viên của dự án cũng được. Muốn giao khách ngay lúc đó thì bạn cần thêm quyền [[Giao, chia khách]]. Không ai tự khóa hay tự hạ vai của mình, và mỗi dự án phải còn ít nhất một quản lý đang hoạt động.

Chia phần còn lại sau khi đã khóa:

1. Ở màn Tài khoản, bấm ô [[Đã khóa]]. Dòng nào còn khách thì ghi rõ còn bao nhiêu khách chưa chia.
2. Mở người đó, bấm [[Chia khách]].
3. Chọn người nhận ở từng dự án, rồi bấm [[Chia khách]]. Khách và việc đang chờ của khách chuyển sang người nhận, tài khoản cũ vẫn khóa.

Dự án đang tắt lúc bạn khóa thì CRM chưa đếm được khách ở đó. Khi dự án mở lại mà còn khách, Chủ hệ thống và Quản trị nhân sự nhận chuông để chia lại bằng nút [[Chia khách]].

Đặt lại mật khẩu cho ai thì ghi chú [nói chuyện riêng](noi-chuyen-rieng) cũ của người đó tạm khóa, tới khi người còn lại trong buổi bấm mở lại.

Quản trị nhân sự không đặt lại được mật khẩu cho cấp quản trị và cho người xem được khách cả đội, việc này nhờ Chủ hệ thống. Người đó thuộc một dự án đang tắt thì chờ mở dự án, hoặc cũng nhờ Chủ hệ thống.

Đưa vào hay rút khỏi vai trò xem được khách cả đội cũng chỉ Chủ hệ thống làm được. Tài khoản đang khóa thì mở khóa trước rồi mới đưa vào dự án.

Người đã [ghi nghỉ việc](ho-so-nhan-vien) thì tài khoản tự khóa khi hết ngày làm cuối. Muốn mở lại thì ghi đi làm lại ở hồ sơ trước.

Khóa nhầm thì mở lại được bằng nút [[Mở khóa]]. Dữ liệu người đó đã làm vẫn còn. Dự án nào đã tự khóa người đó từ trước thì vẫn khóa ở dự án ấy, CRM nói rõ tên. Muốn mở thì vào Cài đặt, mục Nhân viên của dự án đó.

## Đổi tên đăng nhập kiểu cũ

Tài khoản tạo từ trước có thể đang dùng tên viết liền. Tên đó vẫn đăng nhập được, nhưng nên đổi sang email hoặc số điện thoại:

1. Ở ô lọc [[Tất cả tên đăng nhập]], chọn [[Tên đăng nhập kiểu cũ]].
2. Bấm [[Sửa]] ở từng người, nhập email hoặc số điện thoại, rồi bấm [[Lưu]].
3. Báo cho người đó tên mới. CRM cũng gửi một thông báo. Mật khẩu giữ nguyên.

Nhân viên không tự đổi được tên đăng nhập, chỉ quản trị đổi được. Tên đăng nhập là số điện thoại thì gõ có dấu cách hay bắt đầu bằng +84 đều vào được.

## Nhân viên báo không đăng nhập được

Hỏi theo thứ tự này, phần lớn xong ngay ở bước 1 hoặc 2:

1. Trên trang có dòng [[Đang bật Caps Lock]] không? Có thì tắt phím đó rồi gõ lại.
2. Bấm hình con mắt cạnh ô [[Mật khẩu]] để xem mình đã gõ đúng chưa. Chỉ bấm khi không có ai đứng cạnh.
3. Vẫn không vào được thì bấm [[Sửa]] ở dòng của người đó và [[Đặt lại mật khẩu]]. CRM chưa tự gửi lại mật khẩu qua email.
4. Gõ sai nhiều lần liền thì CRM tạm chặn. Chờ đủ số phút ghi trong câu báo rồi vào lại, đừng gõ tiếp. Tên đăng nhập bị gõ sai từ nhiều nơi thì vào từ máy, từ mạng vẫn hay dùng.
5. Màn hình chỉ có một câu báo và mã 8 ký tự thì CRM đang chặn nơi đó, thường do bật VPN hoặc đang ở nước ngoài. Bảo họ tắt VPN; vẫn không được thì gửi mã cho Chủ hệ thống tra ở [Sức khỏe hệ thống](suc-khoe-he-thong#hom-nay-crm-da-chan-nhung-ai).

## Một người hiện hai lần trong danh sách

Người đó có một hồ sơ cũ trong dự án và một tài khoản mới. Mở thẻ [[Hồ sơ cũ chưa nối]]:

- Người chưa có tài khoản: bấm [[Nối]].
- Đúng là cùng một người: bấm [[Đây là cùng một người, gộp]]. Chỉ Chủ hệ thống gộp được, và gộp rồi không tách lại được, nên nhìn kỹ tên trước khi bấm.

## Xem và mở thêm dự án

Màn Dự án dành cho Chủ hệ thống.

:::hinh ht-du-an Màn Dự án
tt | Trạng thái | Đang chạy là bình thường. Gặp lỗi thì báo người phụ trách kỹ thuật.
vao | [[Vào]] | Mở dự án để làm việc. Cạnh đó có lối tắt tới các màn hay dùng.
tl | [[Thiết lập]] | Hình bánh răng. Sửa tên, thông tin khách, mốc chăm, nguồn khách. Xem dạng Bảng thì mục này nằm trong nút ba chấm.
them | Nút ba chấm | Tắt dự án khi tạm ngừng. Nhân viên không vào được, dữ liệu vẫn giữ.
tao | [[Tạo dự án]] | Mở dự án mới theo từng bước.
:::

Lưu [[Thiết lập]] xong thì dự án ngắt vài giây rồi chạy lại, nên đổi lúc ít người đang làm. Thiết lập mới làm dự án không chạy được thì CRM tự trả bản cũ và nói lý do. Có người vừa sửa trước thì CRM không lưu, bạn tải lại trang rồi sửa lại.

Mỗi dự án ghi số khách hoặc hạng mục, số người vào được và việc cần xử lý. Bấm vào ô việc, ví dụ việc quá hạn, để mở đúng danh sách đó. Số được gom vài phút một lần.

Bấm [[Cần xử lý]] để chỉ xem dự án có việc tồn hoặc gặp lỗi. Nhiều dự án thì gõ tên vào ô [[Tìm dự án]], hoặc chọn [[Bảng]] để xem gọn từng dòng. Điện thoại luôn xem dạng thẻ.

### Tạo dự án mới

:::luu-y
Công ty thuê phần mềm tạo nhanh hơn: chỉ gõ tên và chọn đang bán gì là vào dùng ngay, không có bước chọn loại. Đủ số dự án của gói thì tắt bớt dự án không dùng hoặc nâng gói. Xem [Mở CRM cho một công ty thuê phần mềm](khach-thue-phan-mem).
:::

Bấm [[Tạo dự án]]. Bước đầu chọn loại: [[Bán lẻ]] cho nhãn hàng bán tới người mua, [[Dịch vụ cho công ty khác]] cho dự án Hải Phong nhận làm. Loại tạo xong không đổi được. Dự án dịch vụ xem bài [Làm dự án cho công ty khác](du-an-dich-vu).

Với dự án bán lẻ, làm tiếp bảy bước dưới đây. Phần chưa có số liệu thì để sau.

:::luong
Tên | Tên, logo và đường dẫn. Đường dẫn tạo xong không đổi được, nên xem kỹ
Khung | Làm giống một dự án đang chạy. CRM chép cách làm việc, không chép khách và đơn
Sản phẩm | Gõ từng món, hoặc dán danh sách từ Excel
Thông tin khách | Những điều cần ghi thêm về khách
Mốc chăm | Nhắc gọi khách chưa mua và khách đã mua vào ngày nào
Quản lý | Ai phụ trách dự án
Xem lại | Đúng hết rồi mới tạo. Muốn xem thử thì bật thêm dữ liệu mẫu
:::

### Nhập dữ liệu mẫu để dùng thử

Ở bước [[Xem lại]], bật [[Nhập dữ liệu mẫu để dùng thử]] rồi mới bấm tạo. Dự án mở ra đã có khách, đơn, lịch chăm, sự cố, phiếu chấm, quảng cáo và nhân viên giả, nên màn nào cũng có số để xem và tập bấm. Tên khách mẫu đều có chữ "(mẫu)". Nhân viên mẫu không đăng nhập được.

Dự án chưa có sản phẩm nào thì CRM thêm luôn năm món mẫu. Dự án dịch vụ thì có hạng mục ở đủ các bước duyệt.

:::luu-y
Số mẫu chỉ hiện trong dự án, không cộng vào Tổng quan công ty. Trước khi nhập khách thật, vào Cài đặt của dự án, mục Dữ liệu và sao lưu, bấm [[Xóa dữ liệu mẫu]]. Đã có khách thật thì không nhập mẫu được nữa.
:::

Tạo xong thì làm ba việc: duyệt giá sản phẩm, đọc lại câu tư vấn cho hợp hàng mới, rồi nhập khách từ Excel.

:::vi-du
Bạn mở thêm một nhãn hàng, cũng bán qua điện thoại như nhãn đang chạy. Chọn khung giống nhãn cũ, thay sản phẩm, chọn người quản lý. Nhân viên cũ không cần tài khoản mới, chỉ thêm vai trò ở dự án mới.
:::

## Chuyển qua lại giữa các dự án

Mỗi người đăng nhập một lần, rồi bấm tên dự án ở đầu Trang của tôi, hoặc mở màn Vào dự án để chọn. Ai thấy dòng [[Bạn chưa được cấp dự án nào]] thì nhờ quản trị thêm vai trò ở dự án đó.
