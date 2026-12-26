# Khung chung giao diện (đợt 3). Mọi màn dùng đúng các thứ này, không tự viết lại

Tất cả nằm ở `loi/web/js/core.js` và cuối `loi/web/css/chung.css`; Trung tâm dùng chung hai tệp đó.

**Lọc ngày** (mọi màn có thời gian, mặc định `nay` = Hôm nay, đặt NGAY DƯỚI tiêu đề `.dau`, trên mọi thứ khác):
- `const [k, tu, den] = ky.doc(q)` đọc từ tham số đường dẫn. `thanhKy(k, tu, den, { them: html`...ô lọc khác (nhân viên, nguồn)...` })` vẽ thanh. `ganKy(el, r => App.diToi('<màn>', sạch({ ...q, ...ky.q(r.ky, r.tu, r.den) })))` gắn sự kiện một lần. Bỏ tham số rỗng khỏi đường dẫn.
- Màn tự nạp lại tại chỗ, không đổi đường dẫn: sau khi đổi gọi `datKy(el, k, tu, den)` để cập nhật nút đang chọn.
- Thứ tự cố định: Hôm nay, Hôm qua, 7 ngày, Tháng này, Tháng trước, rồi "Khác" (Quý này, Năm nay, Chọn ngày). Xóa danh sách kỳ và hộp chọn ngày riêng của từng màn. Ngày tương lai (lịch hẹn) là ngoại lệ, giữ cách riêng.
- Kỳ trống số liệu thì nói rõ và cho nút bấm sang "Tháng này", không để màn trắng.

**Số dòng**: `moi = soDong()` (mặc định 10, tự nhớ theo tài khoản khi đổi). `phanTrang({ tong, trang, moi })` không truyền `coTrang`. Máy chủ phải nhận 10, 20, 50, 100. Phân trang ở TRÊN đầu bảng.

**Số lượng đi kèm chữ**: `dem(n)` ra `(118)`. Áp cho tab, nút lọc, thẻ đếm, tên nhóm. Không áp cho số tiền, chỉ số chính hay ô bảng.

**Avatar**: `chuDau(ten, co, { anh, gioi, xung_ho })`; `ddKhach(c, co)` cần `c.anh`, `c.xung_ho`; `ddNV(id, co)`. co: '' (34), 'be' (28), 'lon' (64). `oAnh('anh', gt, macDinh)` là ô chọn ảnh trong biểu mẫu, giá trị nằm ở ô ẩn cùng tên, không bắt buộc. Máy chủ kiểm bằng `api_anh.ma_hop_le(v)`.
Cột đã có: `customers.anh`, `users.anh`, `users.gioi` ('nam'/'nu'/''), `san_pham.anh` (JSON danh sách mã, phần tử đầu là ảnh đại diện). `App.meta.users` đã có anh, gioi; `App.meta.san_pham[].anh` là mảng.

**Ảnh**: `await App.taiAnh(file)` thu nhỏ ngay trên máy, gửi, trả mã. `anhUrl(ma, nho)`; `anhSP(maSP hoặc sp, co)` co: '' (44), 'be' (32), 'lon'. Không lưu ảnh vào CSDL.

**Không nháy**: khung vẽ màn (`App.veMan`) giữ màn cũ tới khi màn mới xong, màn đã xem thì hiện ngay số cũ rồi cập nhật ngầm. Vì vậy trong `render`: chờ dữ liệu xong mới vẽ, KHÔNG tự vẽ khung chờ rồi thay. Tải lại một khối trong màn: `await App.nap(khoi, () => api.get(...))`, không xóa trắng khối. render có thể chạy hai lần nên không đặt bộ hẹn giờ hay sự kiện toàn cục trong đó.

**Chung**: chữ tiếng Việt, dễ hiểu, không ký tự emoji, không dấu gạch ngang dài. Máy tính bảng và điện thoại 320 tới 860: nút cao từ 40, không tràn ngang. Truy vấn phải có chỉ mục và phân trang ở máy chủ, không tải hết bảng về.
