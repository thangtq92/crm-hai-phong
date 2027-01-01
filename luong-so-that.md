# Chữ cần ghép của luồng so-that

## loi/GIAO-KEO.md
- Dòng Trung tâm có `POST /tt/api/mau-hien {hien}`: bỏ đường này. GET /tt/api/cham-ngon vẫn trả `mau_hien`, luôn là false.
- `/noi-bo/so-ngay`, `/noi-bo/toan-canh`, `/noi-bo/van-phong`, `/noi-bo/thanh-tich`, `/noi-bo/quang-cao`, `/noi-bo/bay-ngay`, `/noi-bo/ban-do`: không gồm khách mẫu, đơn mẫu, camp mẫu. Màn trong dự án vẫn thấy mẫu.
- `/noi-bo/so-ngay` thêm `chi_mau` (đúng khi kho mới chỉ có khách mẫu, lúc đó `nay` là {} và Trung tâm coi mọi số là chưa có) và `mau_xoa_luc` (lần xóa mẫu gần nhất, Trung tâm thấy mới hơn lượt lấy đủ thì lấy lại từ đầu).
- `/noi-bo/toan-canh`: kho chỉ có mẫu thì các số bán hàng trong `nay`, `truoc` là None, `khach`, `ton` là None. Người mẫu chỉ còn trong `nguoi` khi đang đứng tên việc, đơn thật, và có `mau: 1`.
- `Luat.so_ngay(db, tu, den, ca_mau=False)`: dự án ghi đè hàm này phải nhận thêm `ca_mau`.
- GET /tt/api/trang-toi: `mau` luôn false; `cty.bay` có thể có None ở ngày chưa gom được.
- GET /tt/api/viec/mau: `dau`, `dich` luôn None, thêm `chieu` (len, xuong).
- POST /api/mau/tao: 409 khi dự án đã có khách thật.
- GET /api/mau/co thêm `xoa`: {khach, don, nv, phieu, that, giu, ve_chua_giao} hoặc None.
- POST /api/mau/xoa vẫn trả `so`, thêm `don, nv, phieu, ban_sao, giu, ve_chua_giao`. Sao lưu không được thì 503, xóa không xong thì 500, cả hai đều không đổi gì trong kho. POST /noi-bo/mau/xoa như cũ, thêm `ban_sao, giu, ve_chua_giao`.
- Bản sao trước khi xóa tên `truoc-xoa-mau-<ngày giờ>.db.xz`, nằm cạnh các bản sao khác, không tự dọn.

## trung_tam/DOC.md
- Bỏ dòng nói về `mau_hien.py` nếu có.

## BAN-TIEP.md
- Cập nhật: Trang của tôi và Bảng vinh danh chỉ còn số thật, chỗ chưa có thì ghi Chưa có số. [màn: trang-toi; dự án: trung-tam]
- Cập nhật: Đơn lấy từ POS Cake ghi rõ ngày hẹn giao và số trễ hẹn là ước tính. [màn: don; dự án: msmile]
- Cập nhật: Hoa hồng ở màn quảng cáo ghi rõ là ước tính. [màn: phan-tich; dự án: msmile]
- Cập nhật: Khách mẫu, đơn mẫu không còn tính vào số của công ty. Dự án đã có khách thật thì không tạo khách mẫu được.
- Cập nhật: Xóa dữ liệu mẫu có ghi rõ sẽ xóa bao nhiêu, và chỉ xóa khi đã sao lưu được. [màn: cai-dat; dự án: tat-ca]
- Đã sửa lỗi: Tổng quan hiện chữ lạ ở ô Khách mới, Khách cũ mua lại khi chưa có số.

## Sổ yêu cầu
```json
{
 "kieu": "yeu_cau", "nhom": "tinh_nang", "tt": "xong", "id": "so-that-va-xoa-mau",
 "hoi": "Cấm bịa số liệu, data trên toàn bộ hệ thống. Xóa hẳn khách mẫu (sau đổi: chủ dự án tự bấm xóa).",
 "ket_qua": "Số công ty không còn lẫn khách mẫu, chỗ chưa có số ghi Chưa có số, số ước tính ghi rõ. Nút xóa mẫu chỉ xóa khi có bản sao lành.",
 "van_de": "Các số cũ đã gom ở Trung tâm còn lẫn mẫu tới lượt tính đủ ban đêm hoặc tới khi bấm xóa mẫu.",
 "giai_phap": "Sau khi lên bản, chờ lượt đêm rồi mới đối chiếu số tháng cũ.",
 "bai_hoc": "So mọi số gửi đi trước và sau khi xóa sạch mẫu thì bắt được mọi chỗ quên lọc, không cần nhớ từng câu truy vấn.",
 "phieu": {
  "muc_tieu": "Không màn nào còn số bịa; xóa khách mẫu an toàn",
  "pham_vi": "Số nộp Trung tâm, Trang của tôi, Vinh danh, mẫu mục tiêu, nhãn ước tính, nút xóa mẫu",
  "phai": ["Bỏ khách mẫu khỏi mọi số nộp Trung tâm", "Chưa có số thì nói chưa có", "Sao lưu và kiểm bản sao trước khi xóa mẫu"],
  "khong": ["Đổi công thức tiền, lương, hoa hồng", "Tự xóa khi khởi động", "Xóa dòng thật nào"],
  "xong": ["3 đơn thật lẫn đơn mẫu thì Trung tâm thấy 3", "200 khách thật lẫn 20 mẫu, xóa xong còn đúng 200", "Sao lưu lỗi thì không mất dòng nào"],
  "vi_du": "Dự án có khách thật, quản lý bấm tạo khách mẫu: máy chủ từ chối bằng câu dễ hiểu"
 }
}
```
