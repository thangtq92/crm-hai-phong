# Kiểm thử và gỡ lỗi

## Viết phép kiểm
- Kiểm hành vi người dùng thấy, không kiểm cách viết bên trong.
- Mỗi lỗi sửa xong có một phép kiểm: chạy trên mã cũ phải hỏng, trên mã mới phải đạt. Chưa thấy nó hỏng thì chưa biết nó có tác dụng.
- Cho mỗi tính năng: đường thường, rỗng, mép, sai kiểu, không quyền, gửi trùng, cùng lúc.
- Nghiệp vụ tiền, kho, lương: tính tay vài ca rồi so, không lấy chính kết quả của mã làm đáp án.
- Dịch vụ ngoài thì dùng máy giả, và nhớ máy giả chỉ trả lời điều mình nghĩ tới. Luôn nói rõ "chưa thử với bản thật".

## Bài kiểm chập chờn
Lúc đạt lúc hỏng là có nguyên nhân, không chạy lại cho tới khi xanh. Hay gặp:
- Đọc kết quả của việc nền ngay lập tức. Sửa: chờ có hạn, hỏi lại tới khi có.
- Trùng cổng mạng, trùng thư mục tạm. Sửa: lấy cổng 0, thư mục riêng.
- Múi giờ, đúng nửa đêm, đầu tháng. Sửa: đặt múi giờ trong bộ kiểm, cho phép đặt giờ giả.
- Gửi sát mức giới hạn của phần mềm. Sửa: chừa khoảng cách.
- Máy nặng làm phép đo giờ hỏng. Sửa: phép đo giờ chạy riêng.
- Dữ liệu sót từ bài trước. Sửa: mỗi bài tự dựng, tự dọn.

Bài kiểm hỏng phải in ra đủ để biết vì sao: câu lỗi của máy chủ, giá trị nhận được, giá trị mong đợi.

## Gỡ lỗi
1. Đọc hết câu báo lỗi và dấu vết, từ dưới lên. Đa số lời giải nằm ở đó.
2. Làm cho lỗi xảy ra lại bằng bước ngắn nhất.
3. Xem cái gì vừa đổi: bản mới, dữ liệu mới, máy khác, giờ khác. `git log`, `git bisect`.
4. Chia đôi: đặt điểm quan sát ở giữa, lỗi nằm nửa nào thì đi tiếp nửa đó.
5. Mỗi lần đổi một thứ. Đổi hai thứ thì không biết cái nào có tác dụng.
6. Kiểm giả định cơ bản: đúng tệp, đúng nhánh, đúng bản đang chạy, đúng cơ sở dữ liệu, trình duyệt có đang giữ bản cũ không.
7. Khác nhau giữa máy mình và máy chủ: phiên bản ngôn ngữ, múi giờ, quyền tệp, đường dẫn, chữ hoa chữ thường của tên tệp, dữ liệu thật.
8. Sau 3 giả thuyết sai, dừng lại, viết ra những gì đã biết chắc, bắt đầu lại từ đó.

## Trước khi nói đã kiểm
- Mở thật từng màn đã đụng, ở 390 điểm và 1366 điểm chiều ngang. Xem bảng lỗi của trình duyệt.
- Mở cả các màn khác dùng chung phần vừa sửa. Sửa phần chung mà chỉ thử một màn là lý do phổ biến nhất làm hỏng màn khác.
- iPhone thật khác máy giả lập ở chiều cao màn, thanh địa chỉ, cách cuộn. Chưa thử máy thật thì nói ra.
- Hết giờ, bị ngắt giữa chừng không phải là đạt.
