# Nối dịch vụ ngoài và AI

## Quy tắc chung
- Đọc tài liệu chính thức đúng phiên bản. Giới hạn, giá, tên trường đổi thường xuyên, đừng dựa vào trí nhớ.
- Mỗi lượt gọi có hạn giờ. Lỗi tạm (mất mạng, 429, 5xx) thì gọi lại giãn dần, có số lần tối đa. Lỗi do mình (4xx) thì không gọi lại.
- Gọi mạng ngoài giao dịch dữ liệu.
- Bên ngoài gọi vào (webhook): kiểm chữ ký, trả lời nhanh, đưa việc vào hàng đợi, chịu được gửi trùng và tới sai thứ tự.
- Chiều ghi ra ngoài (tạo đơn, tiêu tiền, gửi tin) mặc định tắt. Thử một bản thật có người nhìn, rồi mới bật. Có mức trần số lượng và số tiền.
- Mất mạng sau khi đã gửi lệnh tạo: hỏi lại xem đã tạo chưa trước khi gửi lần nữa, nếu không sẽ ra hai camp, hai đơn.

## Ai là bản gốc
- Mỗi loại dữ liệu có đúng một nơi làm gốc. Ví dụ đơn lấy từ POS thì mọi báo cáo tính theo POS.
- Lấy về đủ cả bản ghi đã xóa, đã hủy, nếu không số cũ nằm lại mãi.
- Lấy phần mới theo mốc cập nhật, chừa chồng lấn vài phút, thêm một lượt quét đầy đủ mỗi đêm.
- Có màn đối chiếu: hai bên lệch bao nhiêu bản ghi, bao nhiêu tiền, vì sao.
- So địa chỉ, tên thì chuẩn hóa trước (bỏ dấu câu, chữ thừa). Bên kia hay tự viết lại câu chữ.
- Lệnh sửa của nhiều hệ thống là ghi đè cả bản ghi: trường không gửi thì bị xóa về 0. Gửi kèm mọi giá trị đang có.

## Máy giả và máy thật
Máy giả chỉ biết điều mình đã biết. Lỗi thật thường là: thiếu quyền trên từng tài khoản, trường bị bỏ ở phiên bản mới, trả lời thành công nhưng nội dung là lỗi, chữ quá dài. Khi thử thật lần đầu, ghi lại câu trả lời gốc (bỏ thông tin riêng) để làm máy giả đúng hơn.

## Dùng AI trong phần mềm
- Dùng mã thường cho việc tính được chính xác. Dùng AI cho hiểu chữ, tóm tắt, phân loại, soạn nháp.
- Đưa đủ ngữ cảnh, ví dụ tốt và xấu, dạng trả về rõ ràng. Kiểm dạng trả về như kiểm dữ liệu người dùng.
- Kết quả AI là chữ không đáng tin về bảo mật: mã hóa khi hiển thị, không chạy trực tiếp, không để nó tự quyết việc tốn tiền hay gửi khách.
- Chữ của khách có thể chứa câu lệnh lừa AI. Tách phần dữ liệu, nói rõ đó là dữ liệu, và giới hạn quyền của công cụ AI được gọi.
- Đặt trần chi phí theo ngày, đếm lượt theo người, lưu kết quả đã có để không hỏi lại.
- Có bộ câu hỏi mẫu kèm đáp án để đo mỗi khi đổi lời nhắc hoặc đổi mô hình.
