---
ten: Một ngày làm việc với CRM
hoi: Mở phần mềm lên thì làm gì trước?
tom: Mở Việc hôm nay, làm từ trên xuống, ghi kết quả ngay sau mỗi cuộc gọi. Phần còn lại CRM tự nhắc.
ai: sale, cskh, truong_nhom
man: viec, dashboard
tep: loi/web/js/chuc-nang.js, trung_tam/tim_chuc_nang.py, loi/web/js/khung-app.js, loi/web/js/viec.js, loi/web/js/tro-ly.js, loi/web/js/dashboard.js, loi/web/js/khoi-dong.js, loi/crm/rules.py, loi/web/js/huong-dan.js, loi/web/js/noi-lai.js, loi/web/js/loc-hinh.js, loi/web/js/sau-mua.js, loi/web/js/ghim.js, loi/web/js/core.js
tiep: ban-giao-ca, goi-khach-voi-tro-ly, khach-khong-nghe-may
---
CRM không bắt bạn nhớ ai cần gọi. Mỗi khách còn chăm được luôn có một việc tiếp theo, tới ngày thì việc đó hiện ở màn Việc hôm nay.

:::luong
Đầu giờ | Mở Việc hôm nay, xem mục Quá hạn trước
Trong ngày | Gọi theo danh sách, ghi kết quả ngay
Khách chốt | Lên đơn ngay khi còn đang nói chuyện
Cuối giờ | Mục Cần làm về 0 là xong
:::

## Đầu giờ

Mở màn Việc hôm nay. Đăng nhập xong, bấm tên dự án ở [Trang của tôi](trang-cua-toi) là tới màn này.

:::hinh ban-viec Nhìn thanh tiến độ, rồi làm danh sách từ trên xuống
tien | Hôm nay được bao nhiêu | Đã xong mấy việc trên tổng số việc cả ngày.
qua | [[Quá hạn]] | Khách đã lỡ hẹn, để lâu dễ mất nhất. Làm hết mục này trước.
loai | [[Loại việc]] | Muốn gọi một mạch thì chọn Gọi điện, xong rồi sang loại khác.
gio | Giờ hẹn | Khách đã chọn giờ thì gọi đúng giờ đó.
goi | [[Gọi]] | Trên máy tính, nút này mở lời thoại để bạn vừa nói vừa ghi.
ghi | [[Ghi kết quả]] | Bấm ngay khi vừa gác máy.
:::

Chưa biết bắt đầu từ ai thì nhìn thẻ [[Việc kế tiếp]] ở đầu màn. Đó là khách nên làm trước nhất.

Có dự án bán hàng bật thêm hàng [[Nhóm khách]] ngay trên danh sách. Bấm một ô là chỉ còn việc của nhóm đó, bấm lại để xem hết:

- Khách cũ chăm lại: lần nhận hàng gần nhất đã hơn {{du_an/msmile/gop.py:MOC_NHOM_MUA[0]}} ngày, hôm nay có việc gọi hoặc nhắn.
- Khách mới nhận hàng: nhận hàng trong khoảng đó.
- Khách VIP: cùng cách xếp hạng với màn Đơn hàng.
- Khách vấn đề: có khiếu nại đang xử lý, hoặc hãng báo giao chưa được.
- Khách đăng ký chuyển hoàn: hàng sắp hoặc đang quay về. Gọi sớm thì còn cứu được đơn.

Một khách có thể nằm ở nhiều nhóm. Hai nhóm cuối hiện cả đơn chưa tới ngày hẹn, vì phải gọi liền.

Có dải màu vàng báo đơn nên gọi trước khi gửi thì bấm [[Xem đơn]] và gọi sớm. Dải màu đỏ là đơn phải gọi xác nhận mới gửi được, chỉ có khi quản lý bật chặn. Xem [Nhận ra số hay hoàn hàng](so-hay-hoan).

Nút [[Chăm sau mua]] ở đầu màn có sẵn khách tới lúc nên nhắn mua lại và tin để chép. Xem [Chăm sau mua để khách quay lại](khach-mua-mot-lan).

Menu bên trái xếp mỗi nhóm một chủ đề: [[Hằng ngày]], [[Đơn và kho]], [[Chăm khách]], [[Marketing]], [[Quảng cáo]], [[Số liệu]]. Dự án không dùng nhóm nào thì nhóm đó không hiện. Menu dài thì các nhóm phía dưới gập sẵn, con số cạnh tên nhóm là số màn bên trong. Bấm tên nhóm để mở hoặc gập. Máy nhớ cho lần sau.

Không nhớ một chức năng nằm ở đâu thì bấm [[Tìm chức năng]] ở đầu menu, trên máy tính có thể bấm phím Ctrl và K. Hộp hiện ra xếp đủ mọi chức năng theo từng nhóm, kể cả phần nhỏ nằm trong từng màn. Gõ vài chữ hoặc hỏi như nói, ví dụ xem tồn kho ở đâu, không cần dấu, không cần đúng thứ tự, rồi bấm vào dòng cần tới.

Phần dưới của kết quả chỉ chỗ ở các dự án khác bạn đang tham gia. Dòng chữ nhạt là chức năng có thật mà bạn chưa mở được, kèm lý do: dự án đang tắt màn đó, hay tài khoản của bạn chưa được mở và cần hỏi quản lý dự án.

Màn nào mở nhiều thì ghim lên đầu menu, nhiều nhất 6 màn. Bấm [[Ghim menu]] ở đầu menu, tích các màn cần, bấm mũi tên lên để xếp thứ tự rồi [[Lưu]]. Mỗi dự án có danh sách ghim riêng, đổi máy vẫn còn. Khu Quản trị và Trang làm việc cũng ghim được, mỗi nơi một danh sách. Trên điện thoại, màn đã ghim được giữ chỗ trước ở thanh dưới.

Quản lý dự án đặt được danh sách ghim sẵn cho từng vai trò ở ô [[Áp dụng cho]]. Ở khu Quản trị và Trang làm việc thì Chủ hệ thống đặt. Ai đã tự ghim thì giữ của mình. Ghim không mở thêm quyền: màn bạn không được xem thì không hiện.

Muốn menu rộng hay hẹp hơn thì đưa chuột tới mép phải của menu rồi kéo. Bấm đúp vào mép đó là về như cũ. Mỗi dự án nhớ một độ rộng riêng trên máy bạn đang dùng.

## Trong lúc gọi

Ở mọi danh sách khách, bấm biểu tượng điện thoại sau tên hoặc bấm số để chọn gọi bằng máy, mở Zalo để gọi hoặc chép số. Máy tính và điện thoại bấm giống nhau. Khách đã từ chối liên hệ thì không có biểu tượng này.

- Chưa quen lời thì dùng [Trợ lý cuộc gọi](goi-khach-voi-tro-ly), có câu mở đầu, câu hỏi và cách trả lời khi khách băn khoăn.
- Gọi xong, chọn một kết quả rồi bấm [[Lưu kết quả]]. CRM dựa vào kết quả này để đặt việc kế tiếp.
- Khách muốn mua thì bấm [[Khách chốt đơn]] để lên đơn luôn.

:::luu-y
Gọi mà không ghi thì với CRM là chưa gọi. Việc vẫn nằm đó, hôm sau thành quá hạn, và người khác không biết bạn đã nói gì với khách.
:::

## Làm trên điện thoại

:::hinh ban-viec-dt Mỗi khách một thẻ, bấm bằng ngón cái
qua | [[Quá hạn]] | Chạm để chỉ xem khách đã trễ.
goi | [[Gọi]] | Chọn gọi bằng máy hoặc mở Zalo. Gọi xong quay lại CRM, hộp ghi kết quả tự mở.
ghi | [[Ghi kết quả]] | Dùng khi bạn đã nói chuyện với khách bằng cách khác. Trên thẻ, nút này ghi gọn là Ghi.
them | Nút ba chấm | [[Mở kịch bản gọi]], chép lời nhắn, dời lịch hoặc mở hồ sơ.
:::

Thanh dưới cùng đổi theo việc bạn đang làm. Đang ở Đơn hàng thì hiện các màn về đơn và kho, sang Khách hàng thì hiện các màn chăm khách:

- Nút dấu cộng ở giữa để thêm nhanh: lên đơn, thêm khách, thêm việc, tìm khách để gọi. Đang ở màn nào cũng bấm được. Vai chỉ xem thì không có nút này.
- Màn bạn mở nhiều được đưa lên trước. Máy tự nhớ, mỗi điện thoại nhớ riêng.
- Ô cuối bên phải là màn hay dùng nhất ở nhóm khác, để sang nhanh.
- Nút ba gạch ở góc trên bên trái mở menu đủ các màn, xếp nhóm như trên máy tính. [[Chat]] nằm ở góc trên bên phải.

Tên của bạn nằm yên ở cuối menu, bấm vào để đổi mật khẩu, tải lại hoặc đăng xuất. Đóng menu bằng nút cạnh tên, vuốt sang trái hoặc chạm ra ngoài. Đang cuộn dài thì chạm lại thẻ đang mở ở thanh dưới để về đầu trang.

Màn hình CRM trên điện thoại không phóng to thu nhỏ cả trang nữa, nên không bị lệch khi lỡ chạm hai ngón. Cần xem kỹ ảnh thì mở ảnh lên, chụm hai ngón hoặc chạm đúp vào ảnh.

## Chọn trong bộ lọc

Mỗi lựa chọn có hình đi kèm: ảnh nhân viên, huy hiệu kênh và hãng vận chuyển, biểu tượng trạng thái. Bấm vào ô để mở danh sách. Danh sách dài thì có ô [[Tìm nhanh]] ở trên cùng, gõ vài chữ không dấu cũng ra.

## Đang làm thì hiện dải "tự nối lại"

Dải nhỏ này hiện khi CRM lên bản mới hoặc máy mất mạng. Cứ để nguyên màn, vài giây sau CRM tự nối lại. Chữ bạn đang nhập vẫn còn.

:::luu-y
Vừa bấm lưu mà dải hiện lên thì CRM không tự gửi lại, để khỏi ra hai đơn. Nối lại xong, xem đã có chưa rồi hãy bấm lại. Chờ quá 5 phút vẫn chưa được thì báo quản trị.
:::

## Gửi cho đồng nghiệp đúng màn đang xem

Trên máy tính, [[Tìm khách]] và dấu cộng thêm khách nằm ở đầu menu trái, màn nào cũng bấm được. Ở màn làm việc với khách, phím / mở nhanh ô tìm. Muốn tải lại thì bấm tên của bạn ở cuối menu.

Trên máy tính, cạnh tên màn có nút hình mắt xích: [[Chép link màn này]]. Bấm rồi dán vào Zalo hoặc chat. Bộ lọc đang chọn đi theo link, riêng chữ trong ô tìm thì không, vì có thể là tên hay số điện thoại khách.

Người nhận phải đăng nhập và có quyền mới thấy số liệu. Người chưa đăng nhập chỉ thấy tên màn và ảnh minh họa.

## Việc quản lý giao riêng

Màn Việc hôm nay chỉ có việc chăm khách. Việc quản lý giao riêng cho bạn nằm ở Việc của tôi, chuông sẽ báo khi có, xem [Nhận và báo xong việc được giao](viec-duoc-giao).

## Cuối giờ

Có người trực ca sau thì [giao lại phần đang dở](ban-giao-ca) trước khi về.

Xem mục [[3 ngày tới]] để biết mai có đông không. Trưởng nhóm mở Dashboard, xem ô Cần xử lý ngay để biết ai đang dồn việc.

## Trưởng nhóm: việc chờ bạn quyết

Khối [[Cần bạn quyết]] nằm sẵn ở cột bên phải trên máy tính. Màn hẹp hoặc điện thoại thì bấm nút cùng tên để mở. Trả lời sớm thì sale không phải để khách chờ.

:::hinh ban-quyet Mọi việc đang chờ quản lý, gom một chỗ
so | Phiếu xin giảm giá, thu thiếu | Số tiền, lý do, tên sale và khách đã mua mấy đơn. Đơn đổi hàng thu thiếu cũng nằm ở đây.
nut | [[Từ chối]], [[Đồng ý]] | Chạm một lần là sale nhận được trả lời.
giao | [[Giao khách]] | Khách chưa có ai phụ trách. Giao ngay kẻo không ai gọi.
don | [[Đang dồn việc quá hạn]] | Ai đang trễ nhiều. Hỏi xem cần san bớt việc không.
:::

:::do
- Mục Quá hạn bằng 0.
- Khách nào vừa gọi cũng có việc tiếp theo, hoặc đã dừng chăm có lý do.
:::
