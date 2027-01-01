# Luồng roi-di (KH-08, HD-002): chữ cần ghép vào tệp chung

## BAN-TIEP.md, mục Cập nhật
- Chủ công ty tải trọn dữ liệu về máy bằng một nút: khách, đơn, món trong đơn, việc, sản phẩm của mọi dự án, mở được bằng Excel. Phải gõ lại mật khẩu, tối đa 5 gói trong 24 giờ, mọi Chủ nhận chuông. Gói hết hạn vẫn tải được. [màn: cai-dat-ht; dự án: trung-tam]

## BAN-TIEP.md, mục Đã sửa lỗi
- Công ty thuê hết hạn gói vẫn tải được bảng báo cáo ra Excel. Trước đây nút này bị chặn dù câu báo nói là tải được.

## BAN-TIEP.md, mục Cần hỏi
- Không đổi giá, lương, quyền đang có. Có thêm một đường lấy trọn dữ liệu, chỉ vai Chủ, phải gõ lại mật khẩu.

## trung_tam/DOC.md
`goi_roi_di.py`, gói dữ liệu khi công ty rời đi. Chỉ vai `chu`; vai khác gọi tạo, tải thì 403 và ghi nhật ký mỗi người một dòng mỗi ngày.
- `GET /tt/api/roi-di` -> `{con_luot, moi_ngay, phut, dang, goi}`. `goi` chỉ có ở đúng phiên đã gõ mật khẩu: `{dang, luc, het, loi, bang [{noi, trang [[tên, số dòng]]}], thieu [tên dự án], byte, ma, con_tai}`.
- `POST /tt/api/roi-di/tao` `{mat_khau}` -> như trên. 400 sai mật khẩu, 409 đang có gói chạy, 429 đủ 5 gói trong 24 giờ.
- `GET /tt/api/roi-di/tai?ma=` -> tệp .zip, mỗi gói tải 5 lần, giữ một giờ.
- Route trả đối tượng có `.duong` thì `may_chu.gui_tep` gửi từng khúc từ đĩa, không đọc cả tệp vào bộ nhớ.
- Hết hạn gói vẫn chạy: `/tt/api/roi-di/` (`goi_thue.VAN_CHAY`) và `/<dự án>/api/xuat/bang` (`goi_thue.TAI_BANG`).

## loi/GIAO-KEO.md
- `crm/xlsx_ghi.py`: `ghi(tep, [(tên trang, [(tên cột, dạng)], dòng)])` -> `{tên trang: số dòng}`. Ghi dần, không ô nào thành công thức, quá 1.000.000 dòng thì sang trang kế. `tep_xlsx.tep` gọi vào đây, dạng trả về như cũ.
- `goi_ra.py`: tiến trình con. Nhận stdin `{ra, nguoi, luc}`, ghi tệp .xlsx của một dự án, trả stdout `{bang: [[tên trang, số dòng]]}`. Cột xuất khai ở danh sách trắng trong `crm/goi_ra.py`. Thêm cột vào bảng khách, đơn, việc, sản phẩm thì thêm ở đó, nếu không cột mới không có trong gói.

## Sổ yêu cầu
Kiểu `yeu_cau`, nhóm `tinh_nang`, `tk` lc, phiếu theo `phieu/roi-di.md`. Agent: `lap-trinh-may` viết; người kiểm do phiên điều phối giao và ghi.
- Vấn đề: một sản phẩm có ô thuộc tính, màu, size hoặc ảnh hỏng định dạng làm cả màn Sản phẩm không mở được (`loi/crm/hang.py`, hàm `danh_muc`). Có từ trước, chưa sửa vì ngoài phạm vi.
- Bài học: đo bộ nhớ tiến trình con thì dùng VmHWM ở /proc, `ru_maxrss` mang theo phần đỉnh của tiến trình cha.
