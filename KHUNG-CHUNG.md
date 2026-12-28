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

## Thông báo và Cài đặt hệ thống

- Gửi một thông báo từ bất cứ đâu trong Trung tâm: `thong_bao.bao(loai, [id tài khoản], tiêu đề, nội dung, đường mở, chữ trên nút, nơi)`, gọi sau khi đã ghi xong việc chính. Hàm không bao giờ ném lỗi. Việc đã làm xong thì gọi `thong_bao.xong(...)` để tin nhắc tự hết.
- Thêm loại mới: một dòng ở `LOAI`, luật ai nhận ở `nhan_duoc()` (`trung_tam/thong_bao.py`). Chuông, Cách nhận, luật chung tự có.
- Chuông dùng chung: `loi/web/js/chuong.js`, `css/chuong.css`. Dữ liệu nằm ở Trung tâm; Trung tâm hỏng thì dự án vẫn chạy, chỉ thiếu số trên chuông.
- Cài đặt chung: `trung_tam/cai_dat_ht.py`, đọc bằng `cai_dat_ht.lay()`. Thêm mức chọn mới ở `MAC_DINH` và `CHON`.
- Tin của dự án (khách, đơn, quảng cáo, POS Cake): dự án tự tính ở `loi/crm/bao_tin.py`, tin riêng một dự án thì ghi đè `Luat.bao_tin` (mẫu: `du_an/msmile/bao_tin.py`). Trung tâm hỏi mỗi phút từ 7 tới 21 giờ (ngoài giờ đó chỉ hỏi khách nhắn đang chờ khi còn người trực trong ca, `trung_tam/cho_khach.py`) qua GET `/noi-bo/bao-tin`, `trung_tam/tin_du_an.py` so với lần trước nên chỉ báo việc MỚI; hết việc thì tin tự thành đã đọc. Dự án chỉ đọc, không ghi gì.
- Tóm tắt buổi sáng: `tin_du_an.tom_tat`, giờ gửi ở Cài đặt hệ thống, chỉ ngày làm việc theo ca và ngày lễ.
- Không ghi tên, số điện thoại khách và số tiền lương vào thông báo.
- Kiểm: `python -X utf8 -B trung_tam/kiem/thong_bao_kiem.py`; phần dự án: `cd loi`, `python -X utf8 -B kiem_tra.py bao_tin`.
