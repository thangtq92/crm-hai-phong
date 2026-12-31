# Bàn giao vai Trưởng điều phối, qt sang lc, 31/12/2026

Bản gốc qt viết không lên được GitHub: `.gitignore` chặn thư mục `ban-giao/` nên commit 64be40f9 thiếu tệp này. lc dựng lại từ phiếu `qt-3112-giao-lc-truong-ca`, Sổ yêu cầu và mã của các nhánh. Chỗ nào qt có dặn riêng mà không ghi ở những nơi đó thì tệp này không có.

## Quy tắc đang áp dụng
- `lc` là Trưởng điều phối. Không giao việc cho `qt` (hết lượt, chủ dự án dặn 31/12/2026). Việc `qt` đang giữ thì `lc` làm tiếp.
- Chủ dự án chỉ duyệt trên CRM. Đọc việc đã duyệt: `python3 -X utf8 -B ban-cat/doc_yeu_cau.py --tk lc`.
- Người viết và người kiểm là hai agent khác nhau.

## Thứ tự làm (lc suy ra)
1. Nhận vai, đẩy một commit.
2. Hoàn thiện, soát rồi ghép năm nhánh dở, đều cắt từ 07183ff0, ghép với nhau không trùng chỗ sửa:

| Nhánh | Việc | Lúc nhận |
|---|---|---|
| `viec/qt-doi-loi-gap` | YC-138, 148 tới 152: chỗ hỏng, chậm | Dở, chưa có dòng Sổ |
| `viec/qt-doi-pos-msmile` | YC-137, YC-105: đồng bộ Đã xác nhận với POS Cake | Dở, chưa có dòng Sổ |
| `viec/qt-doi-tu-giao` | Duyệt xong tự giao đội, mặc định tắt | Dở, chưa có dòng Sổ |
| `viec/qt-doi-bang-agent` | Bảng việc agent chỉ nói điều có bằng chứng | Có Sổ, chưa soát |
| `viec/qt-doi-dien-thoai` | Màn Đơn hàng điện thoại, YC-141 | Có Sổ, chưa soát |

3. `viec/qt-doi-trung-tam-lenh` (màn Điều khiển đội): mới giữ chỗ, chưa có mã.
4. Việc đã duyệt còn lại trên CRM, việc Gấp và Cao trước.
