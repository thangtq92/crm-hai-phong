# Bốn trang giới thiệu CRM Hải Phong

Trang tĩnh, mở thẳng tệp HTML là xem được. Chưa đăng ở đâu: đưa ra ngoài phải được chủ dự án đồng ý riêng.

| Tệp | Cho ai |
|---|---|
| `index.html` | Mọi doanh nghiệp, dẫn sang ba trang dưới |
| `ban-hang.html` | Đội bán hàng |
| `ban-hang-pos.html` | Đang bán trên POS Cake |
| `dich-vu.html` | Làm dự án cho công ty khác |

Dùng chung `chung.css`, `chung.js`, `anh/`, `font/` (Be Vietnam Pro, giấy phép OFL). Không gọi địa chỉ ngoài. Đầu trang, chân trang, mẫu liên hệ giống nhau ở cả bốn tệp: sửa một tệp thì sửa đủ bốn.

## Trước khi đăng
1. Điền `LIEN_HE` ở đầu `chung.js`: số điện thoại, Zalo, email, tên miền. Chưa điền thì trang hiện ô "chờ điền".
2. Ở CRM, Quản trị, Khách từ landing, thẻ Nơi nhận: tạo nơi nhận cho tên miền thật, chép địa chỉ dạng `https://<tên miền CRM>/nhan/<mã>` vào `NOI_NHAN`. Chưa điền thì mẫu báo là chưa gửi, không gửi đi đâu.
3. Bỏ dòng `noindex` ở bốn tệp HTML.
4. Mở trang thật, gửi thử một lượt, xem khách đã hiện trong CRM.

## Khi sửa nội dung
- Chỉ viết tính năng có trong mã: `trung_tam/tinh_nang.py`, `linh_vuc.py`, `mo_hinh.py`, `huong-dan/bai`. Không ghi giá, tên khách, số khách, phần trăm hiệu quả.
- Mốc chăm theo ngành trong `chung.js` chép từ `trung_tam/linh_vuc.py`, đổi ở đó thì đổi ở đây.
- Ảnh màn hình cắt từ `huong-dan/anh` (dữ liệu mẫu). Tệp có đuôi `-m` là bản cắt cho điện thoại.
- Loại dự án Dịch vụ hiện chưa mở cho công ty thuê (`trung_tam/api_du_an.py`, `_khong_dv`). Trang Dịch vụ nói rõ điều này ở phần hỏi đáp. Mở rồi thì sửa câu đó.
