# Website vinalift.global: tri thức để làm tiếp

Chủ dự án dặn ngày 30/12/2026: lưu lại, khi nào gọi thì làm. **Chưa viết dòng mã nào, chưa sửa gì trên website.** Kho này công khai: không ghi khóa, mật khẩu, lỗ hổng của website vào đây.

## Chủ dự án muốn gì
1. Nối CRM với website để quản trị dự án và đo sức khỏe web.
2. Đăng bài từ CRM lên website. **Mọi tài khoản nội bộ Hải Phong trong dự án được đăng**, người phía khách thì không. Bài phải được duyệt trước.
3. Tối ưu lại website cho nhanh.

Chủ dự án là người quản trị website, và là người nhận cảnh báo (đề xuất, chưa được xác nhận).
**Còn chờ trả lời:** làm tối ưu web, sức khỏe web hay đăng bài trước.

## Website (xem từ bên ngoài, 30/12/2026)
- WordPress, Elementor Pro, theme con `hello-elementor-child`, LiteSpeed Cache, Rank Math, Polylang, Google Tag Manager. Ảnh để ở `media.vinalift.global`.
- 196 bài, 78 trang, 1.344 tệp ảnh và video. Ba ngôn ngữ: Anh (chính), Việt, Ả Rập.
- Năm bài mới nhất là bài thường, không dựng bằng Elementor. API WordPress mở, đăng nhập bằng Mật khẩu ứng dụng.
- Chưa biết: đã có Analytics, Search Console chưa; hosting ở đâu; có sao lưu, bản sao để thử không.

## Số đo trang chủ
Đo một lần bằng Chrome từ máy cloud, chỉ để tham khảo, chưa phải PageSpeed.

| | Điện thoại | Máy tính |
|---|---|---|
| Phần lớn nhất hiện ra (LCP) | 3,7 giây | 3,5 giây |
| Xô lệch bố cục (CLS) | 0,047 | 0,101 |
| Tải lúc mở | 988 KB | 950 KB |

HTML 119 KB sau nén, 925 KB khi chưa nén.

## Tối ưu web, theo thứ tự
1. Hai ảnh đầu trang 411 KB, điện thoại tải đúng ảnh máy tính: làm ảnh nhỏ riêng, đổi WebP, tải trước.
2. Tag Manager 182 KB: bỏ thẻ thừa, chạy sau khi trang hiện.
3. Phông chữ 6 tệp, 167 KB: giữ một hai kiểu.
4. Gần 5.000 phần tử, 391 hình SVG: gọn lại trong Elementor, tốn công nhất.
5. SEO: còn một H1 (đang ba), thêm mô tả cho 44 ảnh, đổi tên trang "Home - vinalift".

Cách làm: sao lưu, dựng bản sao để thử, chỉ viết vào theme con, đo lại trên bản sao rồi mới đưa lên thật. Cần chủ dự án gửi: tệp nén theme con, ảnh chụp cài đặt LiteSpeed Cache (đã xem không có khóa bên trong).

## Đăng bài từ CRM: đã đọc mã, thiết kế đề xuất
- Có sẵn: `loi/crm/dv_bai.py`, `api_dv_bai.py`, `loi/web/js/dv-bai.js`. Kênh `web`, các bước ý tưởng tới duyệt, lên lịch, đã đăng. Hiện bước Đã đăng chỉ dán link bằng tay.
- Mọi dòng trong bảng `users` là người nội bộ. Người phía khách nằm ở `dv_dt`, vào cổng `/doi-tac` riêng. Bước `dang` hiện chỉ cho người viết và người có `hm_giao`: phải mở cho mọi người có quyền `ghi` xem được bài đó. Đổi quyền thì khai ở `Cần hỏi`.
- Khóa: thêm mục vào `KHAI` ở `loi/crm/khoa_ket_noi.py` và `TEN` ở `trung_tam/khoa_ket_noi.py`, lưu bằng `nguon.luu_khoa`. Địa chỉ web khai cố định ở `du_an.json`, không cho gõ trên màn, để khóa không gửi nhầm nơi.
- Gọi ra ngoài phải nhả khóa ghi (`core.ngoai_khoa`), không theo chuyển hướng.
- Chống đăng trùng: tạo bản nháp có dấu mã bài trước, lưu mã bài WordPress, rồi mới đăng. Mất mạng thì tìm lại theo dấu đó.
- Sửa thì cập nhật đúng bài cũ; có nút gỡ về nháp; hẹn giờ theo ngày đăng đã duyệt.
- Còn thiếu ở ô soạn: tiêu đề phụ, ảnh, bảng, ảnh đại diện, chuyên mục, ngôn ngữ. `nd` tối đa 20.000 ký tự, chữ thường.
- Phải thử: đặt ngôn ngữ Polylang và tiêu đề, mô tả Rank Math qua API. Nhiều khả năng cần một plugin nhỏ tự viết.
- Trang dựng bằng Elementor thì không sửa từ CRM.
- Tài khoản WordPress `crm`, quyền Biên tập viên. Mật khẩu ứng dụng chỉ tạo khi CRM đã có ô nhập, không gửi qua chat.

## Sức khỏe website: đề xuất
Kiểm 5 phút một lần, hỏng hai lần liền mới báo chuông. Mỗi ngày đo tốc độ, hạn chứng chỉ, link hỏng. Phần tốc độ cần khóa PageSpeed Insights, phần còn lại không cần khóa. Chỉ đọc, không sửa WordPress.

## Khách từ form
Để sau màn Kinh doanh (`viec/th-vinalift-kinh-doanh`), khách từ form Elementor đổ vào đó.

## Khi được gọi lại
Lấy `main` mới vào nhánh `viec/qt-dang-bai-wordpress`, chạy `ban-cat/ai_lam.py`, đọc tệp này, hỏi đúng một câu: làm phần nào trước.
