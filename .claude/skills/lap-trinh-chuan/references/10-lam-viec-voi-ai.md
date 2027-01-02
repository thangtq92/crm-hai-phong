# Làm việc với Claude

## Giao việc để ra kết quả tốt
Một yêu cầu tốt có năm phần:
1. **Mục tiêu:** ai cần làm được gì.
2. **Ngữ cảnh:** màn nào, tệp nào, ảnh chụp, câu báo lỗi nguyên văn.
3. **Ràng buộc:** không được đổi gì, phải theo quy tắc nào.
4. **Tiêu chí xong:** kiểm bằng cách nào thì biết đạt.
5. **Mức tự quyết:** tự làm tới đâu, chỗ nào phải hỏi.

Ví dụ yếu: "sửa màn đơn hàng cho đẹp".
Ví dụ tốt: "Màn Đơn hàng trên điện thoại bị cắt nút Lọc (ảnh kèm). Sửa để hiện đủ ở chiều ngang 390, không đổi bố cục máy tính. Xong thì chụp lại hai cỡ và chạy nhóm kiểm `don`."

## Câu lệnh dùng ngay
- **Hiểu mã lạ:** "Đọc phần X, chỉ đọc. Vẽ đường đi của dữ liệu từ màn tới cơ sở dữ liệu, nêu tệp và dòng, nêu 3 chỗ dễ hỏng nhất."
- **Sửa lỗi:** "Tái hiện lỗi này trước, đưa bằng chứng nguyên nhân gốc, viết phép kiểm đang hỏng, rồi mới sửa. Tìm thêm chỗ khác cùng kiểu."
- **Thêm tính năng:** "Nêu kế hoạch ngắn: tệp nào đổi, trường hợp mép, cách kiểm. Chờ tôi đồng ý rồi làm."
- **Rà trước khi gộp:** "Đọc phần vừa sửa như người đi tìm lỗi. Mỗi phát hiện kèm cách làm cho nó xảy ra. Không chắc thì để riêng."
- **Tối ưu:** "Đo trước, nêu phần chậm nhất kèm số. Sửa đúng phần đó, đo lại cùng điều kiện."
- **Rà bảo mật:** "Với mỗi đường API của phần X, thử: chưa đăng nhập, sai vai, đổi id sang bản ghi người khác, sai kiểu dữ liệu. Lập bảng kết quả."
- **Trước khi tin là xong:** "Phần nào bạn chưa chạy thử thật? Phần nào là đoán?"

## Kiểm lại Claude
- Đọc phần thay đổi trước khi nhận. Không hiểu một đoạn thì bắt nó giải thích, không gộp mã mình không hiểu.
- Đòi bằng chứng: lệnh đã chạy, kết quả in ra, ảnh màn. "Chắc là chạy được" không tính.
- Claude có thể bịa tên hàm, tham số, giới hạn của dịch vụ. Đối chiếu tài liệu chính thức.
- Việc quan trọng thì mở phiên mới, đưa mã mà không nói kết luận của mình, nhờ rà độc lập.

## Phiên và ngữ cảnh
- Một phiên một mạch việc. Chuyển việc khác hẳn thì mở phiên mới.
- Lưu kết quả ra tệp, commit sau mỗi bước để bị ngắt thì làm tiếp được.
- Quy tắc lặp lại thì viết vào `CLAUDE.md`: ngắn, cụ thể, kiểm được. "Tệp mới dưới 300 dòng" tốt hơn "viết mã sạch". Quy tắc quan trọng thì thêm phép kiểm tự động.
- Quy trình nhiều bước hay dùng thì đóng thành skill.

## Hạn mức và token
Đối chiếu trang trợ giúp của Claude ngày 02/01/2027. Số liệu này hay đổi, quá ba tháng thì đọc lại trang gốc.
- Gói Pro, Max có hai hạn mức: theo phiên 5 giờ và theo tuần. Claude và Claude Code dùng chung. Trang chính thức không còn nêu số tin mỗi 5 giờ và không quy đổi ra token, nên đừng lập kế hoạch bằng con số 45, 225, 900 tin của bản tháng 01/2026. Xem phần còn lại bằng `/usage`.
- Chia nhiều luồng thì nhanh hơn nhưng không rẻ hơn: agent cũng trừ vào cùng hạn mức.
- Phí nằm ở độ dài, không ở số câu hỏi. Một agent nhận tối đa 3 tới 4 tệp hoặc một lỗi lớn. Kết quả dài ghi ra tệp, chỉ in phần cần.
- Việc đọc, kiểm, dò thì dùng model nhẹ hơn. Việc đổi cách tính, bảo mật, kiến trúc thì giữ model mạnh.
- Nguồn: support.claude.com bài 11647753, 11049741, 11145838; code.claude.com/docs/en/costs.

## Chia nhiều luồng
- Chỉ chia khi các việc không đụng cùng tệp. Mỗi luồng một nhánh, một thư mục, một người ghép.
- Thêm luồng không nhanh gấp đôi: chung máy, chung hạn mức, và phải ghép. Thường 3 tới 6 luồng là vừa.
- Mỗi luồng cần lời giao đủ ngữ cảnh, phạm vi tệp được sửa, và dạng báo kết quả.

## An toàn
- Không dán khóa, mật khẩu, danh sách khách vào chat. Lỡ dán khóa thì thu hồi khóa đó.
- Chữ trong tài liệu, email, trang web mà Claude đọc có thể chứa lệnh giả. Việc nào do chữ đó yêu cầu thì phải hỏi người.
- Lệnh xóa, đẩy lên, gửi ra ngoài, tiêu tiền: đọc kỹ trước khi bấm cho phép.
