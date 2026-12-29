# Kiến trúc và dữ liệu

## Tách lớp
- Ba lớp, gọi một chiều: **màn và API** gọi **nghiệp vụ** gọi **dữ liệu**. Lớp trong không biết lớp ngoài tồn tại.
- Hàm nhận yêu cầu chỉ làm ba việc: kiểm dữ liệu vào, gọi hàm nghiệp vụ, trả kết quả. Phép tính và câu truy vấn nằm ở hàm riêng để màn khác, lịch tự chạy, bài kiểm gọi lại được.
- Hai nơi cùng cần một thứ thì đưa xuống lớp trong, đừng gọi chéo giữa hai màn.
- Có phép kiểm tự động chặn gọi ngược lớp. Quy tắc chỉ nằm trên giấy sẽ bị phá sau vài tuần. Mã cũ vi phạm thì ghi vào danh sách mốc, chỉ được bớt.
- Tệp mới dưới 300 dòng. Tệp dài thì tách khi có việc phải sửa ở đó và đã có phép kiểm che, mỗi lần một tệp.
- Nhiều khách, nhiều dự án: lõi chung không chứa tên dự án. Khác nhau thì để ở khai báo hoặc phần ghi đè riêng.

## Thiết kế bảng
- Mỗi sự thật nằm một chỗ. Số tính ra được thì đừng lưu, trừ khi để nhanh; đã lưu thì phải có cách tính lại và phép so.
- Phân biệt "không có", "bằng 0" và "chưa biết". Gộp ba thứ này là nguồn gốc của báo cáo sai.
- Tiền lưu số nguyên, đơn vị nhỏ nhất. Không dùng số thực.
- Thời gian lưu một kiểu thống nhất, ghi rõ múi giờ. Lọc theo khoảng `cot >= ? AND cot < ?`, không cắt chuỗi trên cột.
- Lưu giá, tên hàng tại thời điểm bán vào dòng đơn. Sửa bảng giá không được làm đổi đơn cũ.
- Mã từ hệ thống ngoài lưu riêng, có ràng buộc không trùng. Không dùng tên để nối dữ liệu: tên đổi được và gõ sai được.
- Ràng buộc đặt ở dữ liệu (không trùng, khóa ngoài, bắt buộc có), không chỉ ở mã.
- Đổi cấu trúc: thêm cột trước, mã mới chạy được với cả hai dạng, chuyển dữ liệu, rồi mới bỏ cột cũ ở bản sau. Nhờ vậy quay lại bản trước không hỏng.

## Ghi dữ liệu
- Giao dịch ngắn. Tính, gọi mạng, đọc tệp xong hết rồi mới mở giao dịch để ghi.
- Lệnh ghi quan trọng kèm mã yêu cầu do phía gửi sinh ra; trùng mã thì trả lại kết quả cũ. Bấm hai lần, mạng gửi lại đều chỉ ra một đơn.
- Hai người cùng sửa: gửi kèm dấu phiên bản, khác thì báo "đã có người sửa", không ghi đè âm thầm.
- Đọc rồi ghi (kiểm còn hàng rồi trừ kho) phải nằm trong cùng một giao dịch có khóa ghi, hoặc viết thành một câu `UPDATE ... WHERE con >= ?` rồi xem có dòng nào đổi không.

## API
- Danh sách nào cũng có trần số dòng và phân trang. Trả `{ds, tong}`.
- Chỉ trả trường màn cần. Trường nhạy cảm (giá vốn, số điện thoại) bỏ ở máy chủ theo quyền.
- Không đổi dạng trả về đang có người dùng. Cần khác thì thêm trường mới.
- Lỗi trả về là câu người thường hiểu và biết làm gì tiếp. Chi tiết kỹ thuật vào sổ lỗi.
- Mã trả về đúng nghĩa: 400 dữ liệu sai, 401 chưa đăng nhập, 403 không có quyền, 404 không thấy, 409 đụng nhau, 429 quá nhanh, 500 lỗi của mình. Dữ liệu người dùng gửi sai không bao giờ được ra 500.

## Chọn kho dữ liệu
- SQLite đủ cho phần mềm nội bộ một máy chủ: bật WAL, một luồng ghi, giao dịch ngắn, `busy_timeout`. Cần nhiều máy cùng ghi thì chuyển sang PostgreSQL.
- Bộ nhớ đệm chỉ thêm khi đã đo thấy cần, và phải trả lời được câu "khi nào xóa".
