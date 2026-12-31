# Bàn giao Trưởng điều phối: qt sang lc, 2026-12-31 18:02

Chủ dự án chuyển vai Trưởng sang lc vì qt hết lượt dùng. Từ giờ lc chia việc, gộp, báo cáo. qt đã dừng mọi agent và tắt lịch, không làm tiếp cho tới khi chủ dự án trả vai. Chỉ một Trưởng một lúc.

## Đang ở đâu
- `main` là bản 9.1 (`7ab5f82a`), GitHub kiểm đạt. Chờ chủ dự án bấm Duyệt vì có đổi quyền từ 9.0. Chưa rõ đã lên trang chính chưa.
- `viec/th-mo-rong-chang-0`: quy tắc mới trong CLAUDE.md, chốt sổ, phiếu Chặng 0 cho th. Chưa gộp. Nhánh này là gốc của mọi nhánh dưới đây.

## Năm nhánh viết dở
Đều dừng giữa chừng: **chưa chạy trọn bộ kiểm, chưa ai soát**. Đọc diff trước khi viết tiếp, đừng coi là đúng.

| Nhánh | Việc | Tới đâu |
|---|---|---|
| `viec/qt-doi-loi-gap` (e31ec32c) | YC-138, 148 đến 152 | Người viết báo đã dựng lại: 39 lượt 503 lúc mở lại theo lệnh bị đếm là hỏng. Đang sửa. Lỗi TypeError và OperationalError chưa thấy kết luận |
| `viec/qt-doi-tu-giao` (ec0b2d59) | Duyệt xong tự giao, Đồng ý đề xuất, Bỏ dở, giao từ ngăn Đã chép lệnh | Có mã, đang sửa yc_giao_doi.py. Cần soát bảo mật |
| `viec/qt-doi-dien-thoai` (17a39e90) | Nhãn bị che, bàn phím, YC-141 | Gần xong, còn ghi Sổ và chạy kiểm |
| `viec/qt-doi-pos-msmile` (e5c604be) | YC-137, YC-105 | Có mã và bài kiểm mới. Phải mặc định tắt, không gọi POS thật |
| `viec/qt-doi-bang-agent` (816051ec) | Bảng agent nói thật, hook ghi agent chạy | Có mã, bài kiểm, dòng Sổ. Đọc kỹ `.claude/settings.json` và `ban-cat/agent_chay.py` trước khi gộp vì tự chạy ở mọi phiên |

`viec/qt-doi-trung-tam-lenh` (màn Điều khiển đội): chưa có mã. Khung ở `ban-giao/0-nhap.md` và `ban-giao/2-cau-truc.md` (bản cấu trúc bị dừng lúc đang soát lại, đọc như bản nháp). Phần Trải nghiệm chưa có kết quả, Thiết kế chưa bắt đầu.

Phiếu `viec/lc-don-so-yeu-cau`, `viec/th-loi-chung`: các việc trong đó đã nằm ở năm nhánh trên, đừng làm lần hai.

## Làm tiếp theo thứ tự
1. Đẩy một commit nhận việc lên `viec/lc-truong-ca`.
2. Hoàn thiện, kiểm, soát rồi ghép: phần nền, dien-thoai, loi-gap, pos-msmile, tu-giao, bang-agent. Cách chia và chỗ chồng tệp ở `ban-giao/3-dieu-phoi.md`. Tối đa 3 người viết cùng lúc, gọi đúng agent trong `.claude/agents/`, người viết và người kiểm khác nhau.
3. Màn Điều khiển đội: Trải nghiệm, rồi Thiết kế, gửi chủ dự án xem mẫu, được đồng ý mới viết mã.
4. th: phiếu Chặng 0.
5. Gộp xong thì bỏ thư mục `ban-giao/`.

## Chủ dự án đã quyết
- Chỉ duyệt trên CRM, không phải chép dán. Cần chọn thì ghi dòng `cho_ban` kèm đề xuất.
- Phải đào sâu trước khi viết: Phân tích, Trải nghiệm, Cấu trúc, Thiết kế không được bỏ qua với việc lớn.
- Giữ người bấm với gửi tin, đổi tiền quảng cáo. Để sau: dịch vụ theo dõi ngoài, website Vinalift, Claude trong từng dự án. Mở rộng theo phương án A.
- Bản đổi giá, lương, quyền, khai báo dự án, xóa dữ liệu, mở cổng ra ngoài, hoặc kiểm hỏng: vẫn chờ chủ dự án bấm Duyệt.

## Còn chờ chủ dự án
Nối Google Drive; công thức thưởng theo lãi (YC-62); nút cho ba đường thừa ở Phòng Media; thử tắt phóng trang trên iPhone thật.

## lc ghi thêm sau khi nhận
- Bản gốc trên của qt không lên được GitHub vì .gitignore chặn, chủ dự án chuyển lại ngày 31/12/2026.
- Chủ dự án dặn không giao việc cho qt nữa. lc làm tiếp ở nhánh `viec/lc-doi-<tên>`, nhánh `viec/qt-doi-...` để nguyên.
- Khung màn Điều khiển đội ở `2-cau-truc.md`. Kho này công khai nên phần mối nguy bảo mật đã lược, bản đủ hỏi chủ dự án.
