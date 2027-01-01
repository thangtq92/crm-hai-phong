# Luồng so-cuu: chữ cần chép vào tệp ghép chung

## BAN-TIEP.md, mục Cập nhật
- Khách thuê phần mềm: nút ba chấm ở từng khách có thêm Sơ cứu. Hộp này gom tình trạng, số đếm, nói nguyên nhân hay gặp, việc nên làm và mở đúng phần hướng dẫn. [màn: khach-thue; dự án: trung-tam]

## trung_tam/DOC.md, mục Khách thuê
- `GET /tt/api/khach-thue/so-cuu?id=`, chỉ Chủ hệ thống, bản khách thuê trả 404 (nằm trong `goi_thue.CAM_API`). Chỉ đọc, tính bằng luật ở `so_cuu.py`, không gọi AI, không gửi gì sang máy chủ.
  Trả `{khach: {id, ten, mien}, so: [{ten, chu}], van_de: [{k, muc, ten, vi, lam: [], nut: [], bai}]}`. `chu: null` là chưa biết. `muc`: `gap`, `som`, `biet`. `k`: `tra_loi`, `khoi`, `day`, `sao`, `han`, `do`, `kich`, `thu`. `nut`: tên việc trên menu của khách, màn chỉ hiện nút menu đang có. `thu` đọc `thu_luc`, `thu_dat`, `thu_bang`, `thu_lech` từ `khach_ds.tinh` và `thu` từ `_may` (luồng khoi-phuc), thiếu thì Chưa biết. `bai`: `ma-bai#phan`. Tham số khác `id` thì trả 403.
  Câu lỗi gốc của máy chủ không đưa ra, chỉ có mã lỗi ở `MA_LOI`.

## Sổ yêu cầu, trường phieu (KH-28)
- muc_tieu: Hộp Sơ cứu gom số đếm, mã lỗi của khách thuê đang có vấn đề và chỉ việc nên làm
- pham_vi: trung_tam/so_cuu.py, trung_tam/web/js/so-cuu.js, trung_tam/web/css/so-cuu.css, một mục menu ở khach-thue.js, bài so-cuu-khach-thue
- phai: tính bằng luật trong mã; năm sự cố hay gặp dẫn tới đúng bài; thiếu số thì ghi chưa biết
- khong: gọi AI; đọc khách hàng, đơn hàng của công ty thuê; tự sửa máy chủ; bịa số
- xong: năm sự cố ra đúng bài; chỉ Chủ hệ thống xem được, bản khách thuê 404; xin dữ liệu khách thì bị từ chối
- vi_du: bản sao gần nhất đã 73 giờ thì hộp nêu Bản sao lưu đã cũ, số giờ thật, bài hướng dẫn sao lưu
