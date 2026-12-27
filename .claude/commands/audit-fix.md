---
description: Rà bảo mật, tốc độ, cấu trúc CRM Hải Phong theo CLAUDE.md, báo cáo, được đồng ý mới sửa
---

Rà và tối ưu CRM Hải Phong (thư mục `crm-hai-phong`) theo `CLAUDE.md` của dự án. Làm lần lượt ba giai đoạn. Trả lời tiếng Việt, dễ hiểu.

### Giai đoạn 1: Rà, chỉ đọc
Chạy song song các phần không phụ thuộc nhau:
1. **Bảo mật:** khóa hay mật khẩu viết thẳng trong mã, API thiếu kiểm quyền, đụng được bản ghi của người khác (IDOR), SQL ghép chuỗi, header và cookie lỏng.
2. **Tốc độ và dữ liệu:** truy vấn trong vòng lặp, danh sách không giới hạn, thiếu chỉ mục, đọc lặp lại mà chưa có bộ nhớ đệm, việc lâu giữ khóa ghi.
3. **Cấu trúc:** tệp trên 300 dòng, câu truy vấn trộn trong hàm nhận yêu cầu, mã trùng.

Xem trước kết quả khối "Chất lượng mã" ở `trung_tam/ra_ma.py` để không làm lại. Mỗi phát hiện phải tự phản biện bằng cách đọc chỗ gọi vào; không chắc thì để riêng. Không in giá trị bí mật.

### Giai đoạn 2: Báo cáo
Một bảng theo ba mức **[CRITICAL]**, **[WARNING]**, **[OPTIMIZATION]**, ghi tệp, dòng, hậu quả thật, cách sửa. Hỏi xác nhận trước khi sửa.

### Giai đoạn 3: Sửa, sau khi được đồng ý
- Mở việc riêng bằng `ban-cat/viec.py moi`. Sửa từ CRITICAL đến OPTIMIZATION, mỗi nhóm một lần lưu bản.
- Giữ nguyên dạng dữ liệu API trả về. Mỗi lỗ hổng vá xong có một phép kiểm giữ lại.
- Chạy nhóm kiểm liên quan, rồi `ban-cat/viec.py gop` để chạy trọn bộ. Trước khi đưa lên trang chính chạy bộ thử tấn công và làm theo `CACH-LAM-VIEC.md`.
