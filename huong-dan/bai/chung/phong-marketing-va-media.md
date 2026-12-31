---
ten: Phòng Marketing và Phòng Media
hoi: Đội Marketing và đội Media đang làm tới đâu, việc gì đang chờ tôi?
tom: Hai đội agent đi theo sáu bước, hai cổng duyệt. Màn này cho biết bước nào đang kẹt, việc nào chờ duyệt, ngành nào ra khách.
ai: giam_doc
man: phong-marketing
tep: trung_tam/phong_marketing.py, trung_tam/doi_marketing.py, trung_tam/doi_media.py, trung_tam/web/js/phong-marketing.js, loi/web/js/dv-tc.js
tiep: khach-tu-landing, lam-video-phong-media
---
Làm nội dung mà không có thứ tự thì hay viết trước, nghĩ sau. Màn này đặt mọi việc lên sáu bước, và chừa hai chỗ để người thật duyệt.

:::hinh phong-marketing-va-media Màn Marketing và Media
tab | [[Phòng Marketing]], [[Phòng Media]] | Đổi giữa hai đội.
buoc | Dải sáu bước | Số việc thật ở từng bước.
cong | Ô viền vàng | Cổng duyệt. Có việc chờ thì bấm vào để tới đúng màn. Lượt của trợ lý chờ duyệt thì báo ở [[Đang kẹt ở đâu]].
doi | Các gương mặt | Bấm một agent để xem việc và giao việc.
:::

## Nạp đội vào dự án

Làm một lần cho mỗi dự án Dịch vụ. Chỉ Chủ hệ thống thấy màn này.

1. Mở Quản trị, [[Marketing và Media]]. Màn vào thẳng dự án Hải Phong Global, đổi được ở ô chọn dự án. Trong dự án, nút [[Phòng Marketing và Media]] ở màn Trợ lý chuyên môn cũng dẫn tới đây.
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

## Biết ngành nào ra khách

1. Ở bảng [[Bán CRM theo ngành]], bấm mã của ngành để chép.
2. Dán vào cuối link landing, sau dấu ? hoặc dấu &.
3. Đăng link đó. Khách vào từ link và để lại tin sẽ được đếm đúng ngành.

Khách vào từ link không có mã vẫn nằm ở Khách từ landing, chỉ không tính vào ngành nào.

## Số chưa có thì ghi chưa có

Dự án đang tắt hay chưa trả lời thì màn ghi [[Chưa có số]], không thay bằng 0.

:::do
Không còn khách mới nào quá một ngày chưa liên hệ, và hai cổng duyệt không để việc qua đêm.
:::
