# Luồng khoi-phuc: phần người ghép chép vào tệp chung

## BAN-TIEP.md, mục Cập nhật
- Bàn điều hành khách thuê có nút Thử khôi phục: mở bản sao gần nhất ở chỗ tạm, so với bản đang chạy, báo đạt hay hỏng kèm giờ thử. [màn: khach-thue; dự án: trung-tam]

## loi/GIAO-KEO.md, mục Khách thuê phần mềm
- `POST /tt/api/khach-thue/viec` nhận thêm `viec: thu`. 409 khi máy chủ chưa cài phần này hoặc khách chưa có bản sao. `GET /tt/api/khach-thue` thêm `may.thu` (máy chủ đã cài phần thử), mỗi dòng `ds` thêm `thu_luc`, `thu_dat`, `thu_bang`, `thu_lech`; chưa thử thì null, màn ghi Chưa thử khôi phục. Đang thử lại thì kết quả cũ ghi là Lần trước.
- `khach_crm.py` việc `thu`: root mở tệp bản sao gần nhất, `goi_du_lieu.py thu` chạy bằng tài khoản của khách, mở ở chỗ tạm, kiểm lành, so, rồi xóa. Luật so ghi ở đầu phần Thử khôi phục trong `goi_du_lieu.py`. Kết quả thêm `thu_luc, thu_ban, thu_dat, thu_bang, thu_lech`, không có số dòng, số tiền. Gói sao lưu mới ghi thêm số dòng, tổng tiền vào `KIEM.json` nằm trong gói.

- Dòng khách quá 30 ngày chưa thử (`khach_ds.THU_CU`; chưa thử lần nào thì tính từ ngày thêm khách) có câu nhắc trong `can`, không tự chạy.

## Máy chủ
Lên bản KHÔNG tự cập nhật chương trình quản trị khách. Muốn có nút phải chạy lại `ban-cat/khach/cai.sh` trên máy chủ. Chưa chạy thì nút không hiện, các việc khác vẫn như cũ.

## Đặc tả
- SP-11 "Thử thật mỗi tháng một lần, có ghi kết quả": có nút, có nhắc, ghi kết quả lần gần nhất. Kết quả các lần trước chỉ còn trong nhật ký máy chủ.
- SP-11 "nhiều lớp bản sao, ở nhiều nơi" và SP-17 "khôi phục thử từ bản sao ở nơi khác": CHƯA LÀM. Nút này chỉ thử bản sao nằm trên cùng máy chủ.

## Sổ yêu cầu
- KH-04: mã đã có từ commit 906067db (31/12/2026), luồng này chỉ đo lại. Một khách có hai kho dữ liệu, máy thử 4 nhân đang chạy nhiều luồng: nhớ 5 giây thì 5,82 tới 6,73 giây; bản hiện tại 1,45 tới 1,55 giây (mỗi bên năm lượt). Thứ tự sao lưu rồi mới lên không đổi.
- KH-03: phiếu theo `phieu/khoi-phuc.md`. Bài kiểm mới `trung_tam/kiem/thu_khoi_phuc_kiem.py`.
- Bài học (tu_hoc): `tarfile` mở kiểu `r|gz` không so mã CRC của gói; muốn biết gói có bị đổi byte phải đọc qua `gzip` tới tận cuối.
- Bài học (tu_hoc): `khach_thue_kiem.py` chạy trên máy giờ UTC từ 17 giờ UTC trở đi thì hỏng giả hai dòng về hạn dùng, vì khách chạy giờ Việt Nam. Đặt `TZ=Asia/Ho_Chi_Minh`.
