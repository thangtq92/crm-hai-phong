# Luồng api: chữ cho người ghép chép

**BAN-TIEP.md, Cập nhật** (không khai màn, nhân viên chưa thấy gì):
- Thêm mã nguồn cổng API cho đối tác ở `cong_api/`, chạy riêng, đang tắt, chưa nối với CRM.

**loi/GIAO-KEO.md**, chỉ chép khi chủ dự án đã duyệt `cong_api/de-xuat-cua-crm.patch`:
- POST /noi-bo/khach-web/doi-tac | như /noi-bo/khach-web | chỉ Trung tâm gọi; {nhan}. `nhan` false: số đã từ chối liên hệ, không ghi gì.
- GET /noi-bo/khach-web/doi-tac?ma_gui= | chỉ Trung tâm gọi; {don: {cho_giao, dang_giao, thanh_cong, huy, hoan} hoặc null}. Chỉ khác null khi khách do lượt đó đưa vào và đã có đơn trong 90 ngày.

**trung_tam/DOC.md**, cùng điều kiện:
- `cua_cong_api.py`: POST /tt/cong-api/khach, /tinh-trang, /du-an. Chỉ cổng API trên cùng máy, có chữ ký; không đặt `HP_CONG_API_KHOA` thì 404.

**Chờ chủ dự án:** duyệt bản vá trên; chọn kênh báo khi cổng chết; mở tên miền cho đối tác.
