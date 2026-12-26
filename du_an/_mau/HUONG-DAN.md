# Khung chung cho dự án mới

Dự án mới tạo bằng màn **Dự án → Tạo dự án** ở Trung tâm. Màn này chép `du_an.json`, `kich_ban.json` và logo từ đây (hoặc từ một dự án đang có). Sửa khung chung thì chỉ dự án tạo sau mới nhận.

Trong `kich_ban.json`, chữ `[Tên thương hiệu]` được thay bằng tên dự án lúc tạo. `[Tên KH]`, `[Tên Sale]` do phần mềm điền khi gọi, giữ nguyên.

## Cần thêm phần riêng (phải lập trình)
Chỉ thêm tệp trong `du_an/<ma>/`, không sửa `loi/`. Đọc `GIAO-KEO.md` mục 1 và 3 trước.

| Muốn | Thêm tệp | Khai báo trong `du_an.json` |
|---|---|---|
| Đường API mới | `<ten>.py`, dùng `from crm.core import route`, gọi nhau bằng `from . import ...` | `"api": ["<ten>"]` |
| Màn hình mới | `web/js/<ten>.js`, `web/css/<ten>.css` | `"js": ["<ten>.js"]`, `"css": ["<ten>.css"]` |
| Bảng, cột dữ liệu mới | `du_lieu.py` có `COT`, `SCHEMA`, `CHI_MUC`, `nang_cap(db)` | không cần |
| Luật bán hàng khác | `luat.py` có `class Luat(crm.luat.Luat)` | không cần |
| Quyền mới | không cần | `"quyen"`, `"vai_tro"` |
| Lấy đơn từ POS Cake | không cần, có sẵn trong lõi | `"ket_noi": {"pancake": {"shop": "<ID POS Shop>"}}` |
| Bài kiểm riêng | `kiem/<ten>.py` có hàm `kiem(t)` | không cần |

Thử trên bản chép ở thư mục tạm (đặt `HP_DU_AN`, `HP_DU_LIEU`), xong mới chép vào thật và mở lại dự án ở Trung tâm.

`lich-su/` trong thư mục dự án là các bản thiết lập cũ, phần mềm tự ghi. Muốn trở về bản cũ: chép đè lên `du_an.json` và `kich_ban.json`, rồi tắt và bật lại dự án.
