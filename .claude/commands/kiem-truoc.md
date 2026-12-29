---
description: Kiểm nhanh trước khi đẩy lên GitHub, sửa chỗ hỏng rồi mới đẩy
---

1. `git fetch origin main`, rồi `python3 -X utf8 -B ban-cat/ai_lam.py`. Có trùng tệp với nhánh khác thì nói trước khi làm tiếp.
2. `python3 -X utf8 -B ban-cat/kiem_truoc.py`. Hỏng thì sửa đúng nguyên nhân, chạy lại. Không nới bài kiểm cho qua.
3. Đổi màn, nút, con số thì `python3 -X utf8 -B huong-dan/dung.py soat` và sửa bài được nhắc.
4. Gom các commit rồi đẩy một lần. Lần đẩy cuối trước khi gộp có `[tan-cong]` trong lời ghi: đạt đủ thì lúc vào `main` GitHub dùng lại kết quả, không kiểm lần hai.
5. Sau lần đẩy đó đừng sửa thêm, đừng ghép lại: thêm một commit là mã khác, phải kiểm lại từ đầu.

Báo cáo: bài nào đã chạy, bài nào để GitHub chạy. Đạt ở bước này chưa phải là đạt, dấu cho máy chủ chỉ do GitHub đóng.
