# Luồng ngay-dau: chữ cho người ghép chép

Xóa tệp này sau khi chép xong.

## BAN-TIEP.md, mục Cập nhật
Hai dòng dưới không khai `[màn: ...]`, vì chỉ chủ công ty thuê thấy, không dự án nào đang chạy của Hải Phong có.

- Công ty thuê mới mở CRM: Dashboard của chủ công ty có năm việc ngày đầu (thêm người, nạp khách cũ, thêm sản phẩm, lên đơn đầu tiên, xem việc hôm nay). Việc nào có dữ liệu thật rồi thì tự đánh dấu, dữ liệu mẫu không tính, đủ năm thì tự ẩn.
- Từ ngày thứ 7 có trang Kết quả tuần đầu: bao nhiêu khách được gọi, bao nhiêu đơn, khách nào chưa ai gọi. Số lấy từ Báo cáo.

## loi/GIAO-KEO.md
- **Ngày đầu, tuần đầu** (`api_ngay_dau.py`; chỉ chạy ở bản khách thuê có `HP_KHACH`, dự án bán hàng; không phải bản thuê trả 404, không phải chủ công ty trả 403):
  - GET /api/ngay_dau (`dashboard`) → `{viec: [{khoa: nguoi|khach|san_pham|don|viec, xong}], tuan: {tu, den, tron} | null, co_khach, cho_duyet}`. `viec` rỗng khi đủ năm việc, đã ẩn, hoặc quá ngày 30. `cho_duyet`: việc sản phẩm chưa xong vì hàng đã nhập còn chờ duyệt giá.
  - POST /api/ngay_dau/an (`dashboard`; `phan: viec|tuan, an: bool`) → `{ok}`. Ẩn riêng cho người bấm.
  - GET /api/tuan_dau (`bc_tong_quan`; `trang, moi_trang`) → trước ngày 7 `{mo_tu}`; sau đó `{tu, den, tron, khach, da_goi, so_don, co_mau, chua_goi: {tong, khong_hen, ds} | null}`. Ba số lấy nguyên từ hàm tính của Báo cáo, không tính riêng.
- **/api/meta** thêm `du_an.ngay_dau: true`, chỉ có với chủ công ty ở bản khách thuê.
- Sản phẩm chỉ tính là xong khi nhân viên bán được: đang bán, có giá, giá đã duyệt, không phải hàng mẫu (HD-006).

## trung_tam/ho-so-san-pham/dac-ta.md
- SP-05 bước 4, cột Hiện nay: Có nhập dữ liệu, có năm việc ngày đầu tự đánh dấu.
- SP-05 bước 5, cột Hiện nay: Có trang Kết quả tuần đầu, số khớp Báo cáo.
- SP-06, mục Chưa có: bỏ dòng "Danh sách việc ngày đầu, trang kết quả tuần đầu", đưa lên phần đã có.

## Bài học
- Lớp css trùng chữ với tệp js khác thì css bị tính vào gói tải đầu. Đặt tên lớp riêng cho màn tải sau.
