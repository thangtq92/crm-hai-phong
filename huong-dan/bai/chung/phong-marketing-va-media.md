---
ten: Phòng Marketing, Phòng Media, Phòng Quảng cáo
hoi: Đội Marketing, Media, Quảng cáo đang làm tới đâu, việc gì đang chờ tôi?
tom: Ba đội agent, mỗi đội đi theo sáu bước, hai cổng duyệt. Màn này cho biết bước nào đang kẹt, việc nào chờ duyệt, ngành nào ra khách.
ai: giam_doc
man: phong-marketing
tep: trung_tam/phong_marketing.py, trung_tam/phong_quang_cao.py, trung_tam/doi_marketing.py, trung_tam/doi_media.py, trung_tam/doi_quang_cao.py, trung_tam/web/js/phong-quang-cao.js, trung_tam/web/js/phong-marketing.js, loi/web/js/dv-tc.js
tiep: khach-tu-landing, lam-video-phong-media
---
Làm nội dung mà không có thứ tự thì hay viết trước, nghĩ sau. Màn này đặt mọi việc lên sáu bước, và chừa hai chỗ để người thật duyệt.

Cả ba phòng nằm trong nhóm **Phòng AI** của menu Quản trị, cùng với Phòng Công nghệ.

:::hinh phong-marketing-va-media Mỗi phòng một màn, cùng một cách đọc
tab | [[Marketing]], [[Media]], [[Quảng cáo]] | Đổi giữa ba phòng.
buoc | Dải sáu bước | Số việc thật ở từng bước.
cong | Ô viền vàng | Cổng duyệt. Có việc chờ thì bấm vào để tới đúng màn. Lượt của trợ lý chờ duyệt thì báo ở [[Đang kẹt ở đâu]].
doi | Các gương mặt | Bấm một agent để xem việc và giao việc.
:::

## Nạp đội vào dự án

Làm một lần cho mỗi dự án Dịch vụ. Chỉ Chủ hệ thống thấy màn này.

1. Mở Quản trị, nhóm **Phòng AI**, chọn phòng. Màn vào thẳng dự án Hải Phong Global, đổi được ở ô chọn dự án. Trong dự án, nút [[Các phòng AI]] ở màn Trợ lý chuyên môn cũng dẫn tới đây.
2. Thấy dòng [[Đội chưa được nạp vào dự án này]] thì bấm link bên cạnh để sang Kho bối cảnh.
3. Bấm [[Nhập gói]], chọn tệp gói đội, xem danh sách rồi xác nhận.
4. Quay lại màn này, các gương mặt hết mờ là xong.

Nhập lại gói mới thì CRM cập nhật theo mã, không tạo trùng.

## Giao việc cho một agent

1. Bấm vào agent, đọc mục Nhận, Trả, Không làm.
2. Bấm [[Giao việc]], điền các ô rồi gửi.
3. Mỗi việc đều qua người làm, người kiểm chéo, bản chốt, rồi mới tới bạn duyệt.

Chưa gắn khóa AI thì vẫn làm được: chọn cách chép lệnh, dán sang Claude, dán kết quả về.

Agent chỉ soạn và soát. Đăng bài, gửi tin, bật quảng cáo, tạo ảnh hay clip tốn tiền đều do người bấm.

## Phòng Quảng cáo: tiền đang lãi hay lỗ

Đội 13 agent lo từ chọn hàng, lên kế hoạch, làm mẫu, soát, trực số tới tính lãi thật. Đội học từ dự án đang chạy quảng cáo nhiều nhất của công ty.

1. Xem [[Việc cần làm trước]]: camp nên tắt, camp đáng tăng, dự án đang dưới hòa vốn. Bấm vào là tới đúng màn.
2. Xem [[Quảng cáo từng dự án]]: tiền chi, tiền bán, số đơn, ROAS so với mức hòa vốn trong 7 ngày, tính tới ngày cuối đã có tiền chi. Thiếu ngày thì thẻ ghi rõ thiếu mấy ngày và không nói lãi hay lỗ.
3. Dự án có màn Tăng, tắt, lên camp thì hiện thêm số camp nên tắt, nên tăng. Số này bằng đúng màn Tăng, tắt, lên camp, trừ camp bạn đã đánh dấu Đã làm.
4. Phần luật bên dưới có mười điều cả đội theo, rút từ quảng cáo đã chạy thật. Mỗi luật có một agent giữ.

Số quảng cáo đã cũ thì màn chỉ nhắc lấy số mới, không khuyên tắt hay tăng. Dự án chưa nhập chi quảng cáo được ghi ở dòng Chưa có số.

Phòng này chỉ xem. Bật, tắt, đổi tiền vẫn do người làm ở dự án.

## Biết ngành nào ra khách

1. Ở Phòng Marketing, bảng [[Bán CRM theo ngành]], bấm mã của ngành để chép.
2. Dán vào cuối link landing, sau dấu ? hoặc dấu &.
3. Đăng link đó. Khách vào từ link và để lại tin sẽ được đếm đúng ngành.

Khách vào từ link không có mã vẫn nằm ở Khách từ landing, chỉ không tính vào ngành nào.

## Số chưa có thì ghi chưa có

Dự án đang tắt hay chưa trả lời thì màn ghi [[Chưa có số]], không thay bằng 0.

:::do
Không còn khách mới nào quá một ngày chưa liên hệ, và hai cổng duyệt không để việc qua đêm.
:::

## Nhóm chat của ba phòng

CRM tự lập ba nhóm: HPG - Phòng Marketing, HPG - Phòng Media, HPG - Phòng Quảng cáo. Chủ dự án làm trưởng nhóm, đủ nhân sự AI của phòng ở trong. Muốn thêm người thì mở nhóm rồi thêm như nhóm thường.

- Từ 7:30 đến 21:00, cứ 10 phút phòng xem số một lần. Chỗ nào mới kẹt thì Trưởng giao đúng người, kèm cách làm và nút mở. Mỗi lượt giao tối đa hai việc.
- Số giảm hay tăng thì người giữ việc báo trong chủ đề của việc đó. Hết kẹt thì người soát xem lại một lần nữa rồi mới khép.
- Mỗi ngày có gợi ý cho người bảy ngày chưa làm gì, tối đa ba gợi ý cùng lúc.
- Sáng có tin việc ngày, đầu giờ chiều điểm việc, sau 17:30 tổng kết.

Chú ý: nhân sự AI không tự duyệt, không đăng bài, không đổi tiền quảng cáo. Dự án không trả lời, hoặc số quảng cáo đã cũ, thì phòng giữ nguyên việc, không báo là đã xong. Muốn tắt một phòng thì mời Trưởng của phòng đó ra khỏi nhóm.
