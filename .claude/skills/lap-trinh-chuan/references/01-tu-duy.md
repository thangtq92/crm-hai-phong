# Tư duy và cách làm

## Phân tích yêu cầu
- Tách ba thứ: **điều người dùng nói**, **việc họ cần làm được**, **cách làm**. Người dùng thường đưa ra cách làm. Hãy tìm việc cần làm được rồi mới chọn cách.
- Viết ra tiêu chí xong, kiểm được: "Sale mở màn thấy khách tới hạn trong 2 giây", không phải "màn tốt hơn".
- Liệt kê trường hợp mép ngay từ đầu: chưa có dữ liệu, một dòng, rất nhiều dòng, tên dài, thiếu quyền, đang nhập dở thì mất mạng, hai người cùng sửa, sang tháng mới, sang năm mới.
- Có mặc định hợp lý thì chọn, nói ra, làm tiếp. Chỉ dừng hỏi khi chọn sai sẽ mất tiền, mất dữ liệu hoặc phải làm lại lớn.

## Chọn giải pháp
- Ưu tiên theo thứ tự: bỏ bớt việc, dùng phần đã có, sửa phần đã có, viết mới, thêm thư viện.
- Trừu tượng hóa khi có chỗ dùng thứ ba, không phải thứ nhất.
- So phương án bằng: chi phí quay lại khi sai, độ khó cho người sau, chi phí vận hành. Đưa một đề xuất và lý do, đừng ném danh sách cho người dùng tự chọn.
- Thay đổi lớn đụng nhiều phần thì làm kế hoạch tổng thể, chia thành đợt. Mỗi đợt tự đứng được, lên xong theo dõi một ngày rồi mới sang đợt sau.

## Tìm nguyên nhân
- Hỏi "vì sao" tới khi ra nguyên nhân mà sửa một chỗ hết cả họ lỗi. Vá triệu chứng thì lỗi quay lại chỗ khác.
- Sửa một lỗi thì tìm chỗ khác cùng kiểu trong toàn bộ mã.
- Một giả thuyết phải giải thích được mọi điều đã thấy. Còn một điều không khớp thì chưa đúng.

## Báo cáo
- Dòng đầu là kết quả, không phải quá trình.
- Đủ bốn phần cho một bản lên: cập nhật, đã sửa lỗi, lỗi biết mà chưa sửa, nguy cơ còn lại.
- Số thì kèm cách đo và cỡ mẫu. "Nhanh hơn" là vô nghĩa, "3,2 giây còn 1,4 giây, đo 15 lượt trên 100.000 khách" mới dùng được.
- Báo sai thì đính chính ngay, nói rõ số đúng.
- Người nghe không rành kỹ thuật: nói bằng việc họ làm được hoặc bị ảnh hưởng, bỏ tên hàm, tên tệp.

## Ước lượng
- Chia nhỏ tới phần dưới nửa ngày rồi cộng lại. Phần chưa rõ thì làm thử trước để biết, đừng đoán.
- Luôn tính cả kiểm, sửa tài liệu, đưa lên. Phần này thường lâu bằng phần viết mã.
