# Trang landing chạy quảng cáo CRM

Mỗi trang đánh một nỗi đau, cho một nhóm khách. Hồ sơ từng trang (khách, nỗi đau, từ khóa, kế hoạch, mẫu bài, kịch bản video) ở `ho-so.json`, màn Quản trị > Landing quảng cáo đọc thẳng tệp đó.

- Một trang gồm `<mã>.html`, `<mã>.css`, `<mã>.js`. Dùng chung `chung.css`, `chung.js`, `anh/`, `font/`. Chữ dùng giấy phép OFL.
- Không viết mã hay `<style>` ngay trong HTML: máy chủ chặn mã trong trang. Không gọi địa chỉ ngoài.
- Chỉ hứa điều có ở SP-06 trong `trung_tam/ho-so-san-pham/dac-ta.md`. Không ghi giá, phần trăm hiệu quả, lời khen, số khách.
- Ảnh màn cắt từ `huong-dan/anh`, dữ liệu bịa, chân trang phải nói rõ.
- Đổi nội dung thì thêm một dòng vào `phien_ban` trong `ho-so.json`.
- Xem thử tiêu đề thứ hai: thêm `?v=b` vào link.
- Trang chỉ người đăng nhập Trung tâm mở được. Đăng ra ngoài phải được chủ dự án đồng ý riêng: điền `NOI_NHAN` trong `chung.js`, bỏ dòng `noindex`, tự gửi thử một khách.

## Video quảng cáo

Nguồn ở `video/`: mỗi video một bộ `<mã>.html/.css/.js`, khung chung `khung.js`, `khung.css`, tiếng tổng hợp bằng `tieng.py`. Máy chủ không đưa thư mục này ra. Tệp mp4 nằm trên Drive, không đưa vào kho.

- Xem vài khung trước: `node video/xuat.cjs <mã> <thư mục ra> --anh 1,5,12`, rồi `python3 video/to-anh.py <mã> <thư mục ra>`.
- Xuất cả video: `node video/xuat.cjs <mã> <thư mục ra>`, khoảng nửa phút một video. Tải lên Drive, dán link vào `video[].link` trong `ho-so.json`.
- Đổi trang thì chụp lại hai ảnh `anh/xem-<mã>.webp` (1280 x 800) và `anh/xem-<mã>-dt.webp` (390 x 844).
