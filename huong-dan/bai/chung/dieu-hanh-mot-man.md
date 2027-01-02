---
ten: Một màn để biết cả công ty đang thế nào
hoi: Tháng này có kịp mục tiêu không, và sáng nay tôi nên xử lý việc gì trước?
tom: Mở Điều hành. Câu đầu màn nói tháng này dự kiến vượt hay hụt bao nhiêu, phần Nên xử lý trước xếp sẵn tối đa năm việc. Bấm số nào cũng tới đúng chỗ làm.
ai: giam_doc
man: dieu-hanh
tep: trung_tam/dieu_hanh.py, trung_tam/dieu_hanh_chon.py, trung_tam/web/js/dieu-hanh.js
tiep: van-hanh-doi, tim-cho-bat-thuong
---
Màn này gom số từ các màn khác về một chỗ. Nó không tính lại theo cách riêng, nên số ở đây luôn bằng số ở màn gốc. Chỉ Chủ hệ thống mở được.

:::hinh dh-man Màn Điều hành
ket | Câu kết luận | Tháng này vượt hay hụt bao nhiêu, dự án nào kéo nhiều nhất.
o | Sáu ô số | Bấm một ô là sang đúng màn, đã lọc sẵn.
ban | Đã bán tháng này | Mỗi cột là một ngày, cột vàng là hôm nay.
viec | Nên xử lý trước | Mỗi việc có lý do, nguồn và nút mở chỗ làm.
da | Từng dự án | Vạch đứng là mục tiêu tháng.
:::

## Xem mỗi sáng

1. Đọc câu đầu màn. Câu đó ghi chưa đủ số thì lấy đủ số trước, đừng quyết theo dự báo.
2. Nhìn sáu ô. Ô [[Chờ bạn duyệt]] là việc đội đang đợi bạn, chưa duyệt thì đội chưa làm.
3. Làm lần lượt phần [[Nên xử lý trước]], bấm nút bên phải của từng việc.
4. Xem [[Từng dự án]] để biết dự án nào thiếu mục tiêu, dự án nào số chưa tin được.

## Việc được xếp theo thứ tự nào

Bấm [[Cách xếp]] để xem ngay trên màn. Thứ tự là:

1. Số liệu hỏng. Chỉ gồm dự án chưa gửi số và chỗ hai con số phải bằng nhau mà khác nhau. Số sai thì quyết sai, nên sửa trước.
2. Việc đang chặn người dùng, như lỗi gặp hôm nay hoặc khóa kết nối bị từ chối. Mục [[Sức khỏe hệ thống]] báo nguy, như chưa có bản sao lưu, cũng ở nhóm này.
3. Việc có số tiền, nhiều tiền đứng trước. Số tiền lấy nguyên từ Báo cáo sáng, Số liệu hoặc Tổng quan.
4. Việc Số liệu báo phải xử lý ngay mà không kèm số tiền, như khách quá hẹn đã lâu.
5. Việc đang chờ bạn.

Màn hiện tối đa {{trung_tam/dieu_hanh_chon.py:SO_VIEC}} việc, bấm dòng ghi còn mấy việc nữa để xem hết. Đơn giao lâu chưa ghi thu tiền là việc tiền, không phải số sai, nên nằm ở nhóm 3. Việc nào không có số tiền thì để trống, CRM không ước thêm.

:::vi-du
Dự án B chưa gửi số từ 08:00. Câu đầu màn ghi chưa đủ số để kết luận tháng này, thiếu Dự án B. Việc đứng đầu là gom lại số của Dự án B. Dòng Dự án B ghi số lúc 08:00.
:::

Chỗ vừa lệch có thể do số đang trên đường về. CRM chờ so lại rồi mới tính là sai, trong lúc đó ô [[Số đang lệch]] chỉ ghi thêm số chỗ đang chờ đồng bộ.

Mỗi việc ghi giờ của số. Việc lấy từ Báo cáo sáng ghi giờ soạn. Việc về doanh số được tính lại lúc bạn mở màn, hết đúng thì tự bỏ.

## Khi nào CRM không kết luận

- Có dự án chưa gửi số mới, hoặc chưa đủ ngày để dự báo.
- Có dự án đã đặt mục tiêu mà chưa có đơn nào. Câu đầu màn nêu tên dự án đó, các dự án khác vẫn có dự báo riêng ở [[Từng dự án]].
- Có dự án chưa đặt mục tiêu tháng. Đặt ở Tổng quan.
- Tháng mới qua chưa tới {{trung_tam/dieu_hanh_chon.py:NGAY_IT}} ngày, dự báo còn lệch nhiều.

## Thấy Chưa có số

Nghĩa là nguồn đó đang hỏng, đang chậm hoặc chưa có dữ liệu, không phải bằng 0. Lý do ghi ngay bên dưới, các phần khác vẫn xem bình thường. Bấm [[Lấy số mới]] để hỏi lại.

Ghi [[Chưa đủ số]] là mới đọc được một phần. Ví dụ CRM chưa đọc được tài liệu yêu cầu thì có thể còn việc chờ duyệt mà màn chưa thấy. Dưới sáu ô và cuối mỗi khung có giờ lấy số.

Phần [[Chưa có số để kết luận]] ở cuối màn ghi những điều CRM chưa đo được. Ví dụ hụt vì khâu gọi hay khâu chốt thì chưa có số để nói.

## Ai thấy phần nào

Phần duyệt việc, đội phần mềm và AI trò chuyện chỉ hiện với người giao việc cho đội. Chủ hệ thống khác vẫn xem được bán hàng, số liệu, lỗi, khóa và từng dự án.
