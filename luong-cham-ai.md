# Luồng cham-ai: chữ cần chép vào tệp chung

## BAN-TIEP.md, mục Cập nhật
- Cài đặt tin nhắn khách có thêm phần AI đọc đúng tới đâu: so món AI ghi với đơn thật, khách AI xếp nóng có mua không, giá trong câu soạn có khớp danh mục không. Mỗi số ghi rõ tính trên bao nhiêu mẫu. [màn: tin-nhan; dự án: msmile]

(Dự án ở dòng trên là nơi đang nối Pancake chat; người ghép đối chiếu lại khai báo `ket_noi` trước khi chép.)

## loi/GIAO-KEO.md, mục 6b, ngay dưới dòng GET /api/chat/so_soan
| GET /api/chat/so_cham | ngay=7, 14 hoặc 30 (mặc định 30) | quyền cd_du_lieu, chỉ đọc; {ngay, tu, du, han, ghi_tu, mon: {ma, mau_sac, size, so_luong, tu_hoi, bo: {sau_don, noi_them, chua_khop, khong_mon}, model: [{ma, ten, ...}]}, muc: {tu, den, nong, am, nguoi, chot}, soan, gia: {..., khach_noi}, hong}. Mỗi số đo là {dung, mau, du, ty_le}; ty_le là null khi mau ít hơn du. Nghĩa và cách chọn mẫu: đầu tệp crm/nguon/ai_cham.py |

Giao diện: phần vẽ số đo tách sang web/js/chat-cham.js, web/css/chat-cham.css, khai tải sau trong crm/giao_dien.py để gói đầu không vượt trần.

Bảng mới `chat_cham`: mỗi lần AI đọc một dòng, chỉ có mã hàng, màu, size theo danh mục, số lượng, mức, loại AI và mã kết quả so giá. Tự xóa sau đúng số ngày giữ tin (pk_chat.GIU).

## Sổ yêu cầu, trường phieu
```json
{"muc_tieu": "CRM cho biết AI đọc hội thoại, soạn tin đúng tới đâu, tính trên kết quả AI đã trả và đơn, tin thật", "pham_vi": "loi/crm/nguon/ai_cham.py, GET /api/chat/so_cham, một mục trong Cài đặt tin nhắn khách",
 "phai": ["So chat_ai với đơn lên sau lần đọc, chat_soan với tin đã gửi, giá với danh mục", "Ghi số mẫu và nguồn, dưới 10 mẫu ghi Chưa đủ số", "Bỏ mẫu không công bằng và nói rõ"],
 "khong": ["Dùng tình huống bịa hay AI giả làm điểm", "Đưa hội thoại, tên, số điện thoại ra ngoài", "Gọi AI tốn tiền"],
 "xong": ["Lần đọc sau khi có đơn không tính", "Người không phải quản lý bị chặn", "Chỉ đọc, kho không đổi"], "vi_du": "AI ghi 2 áo B12 size M, khách chốt đúng 2 áo B12 size M: một mẫu đúng món, size, số lượng"}
```
Vấn đề: hướng đầu là 60 tình huống bịa và AI giả, chủ dự án không nhận. Giải pháp: bỏ hết, chấm bằng đơn và tin thật trong kho của dự án.
Bài học: chat_ai chỉ giữ lần đọc cuối, lần đọc trước đơn bị đè mất khi khách nhắn tiếp; muốn đo đúng thì phải lưu từng lần đọc.

## trung_tam/ho-so-san-pham, KH-23
Chữ hiện tại còn ghi bộ 50 tới 100 tình huống bịa. Chủ dự án đã đổi hướng ngày 02/01/2027, cần chủ dự án sửa ở Đặc tả sản phẩm.

## huong-dan/da-soat.json
Bài tra-loi-tin-nhan đã đọc lại và sửa theo màn mới. Ghép xong thì chạy `python3 -X utf8 -B huong-dan/dung.py soat` rồi ghi dấu đã soát cho bài này.
