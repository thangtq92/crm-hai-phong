# Luồng chiu-loi: phần để người ghép chép

## BAN-TIEP.md
- Cập nhật: số điện thoại, email được che ở mọi đường gửi cho AI, kể cả số viết cách như (0912) 345 678, số trong Cách tư vấn (trừ dòng hotline, tổng đài, số cửa hàng, số shop) và lệnh chép tay sang Claude. Giá tiền, mã hàng, số đo giữ nguyên. [màn: chat; dự án: msmile]
- Kiểm thử: bài `chiu_loi`, `duong_hong` (lõi), `chiu_loi_kiem` (Trung tâm) dựng cảnh POS Cake, Pancake, Claude, máy đẩy tin, hộp thư hỏng.

## loi/GIAO-KEO.md
- Nội dung gửi AI phải đi qua `ai_chat.hoi` hoặc `dv_tc_cong.hoi`, số điện thoại và email bị che ở đó (`crm/che_lien_lac.py`). Chữ để người dùng chép sang AI thì gọi `che_lien_lac.che` trước khi trả. Thêm chỗ gọi mới mà chưa khai thì bài `chiu_loi` báo hỏng.

## ban-cat/chot.py
- Thêm `trung_tam\kiem\chiu_loi_kiem.py` vào danh sách bộ kiểm trên Windows. Trên GitHub bài này tự được chạy.

## Mọi chỗ đưa chữ cho AI
| Chỗ | Gửi gì | Tình trạng che |
|---|---|---|
| `loi/crm/nguon/ai_chat.py` soan, hoi | Hội thoại khách, danh mục, Cách tư vấn | Tên, số, email, địa chỉ trong hội thoại. Cách tư vấn: trước chưa che, nay che số, email, giữ số trên dòng hotline, tổng đài, số cửa hàng, số shop |
| `loi/crm/dv_tc_cong.py` hoi | Trợ lý chuyên môn: Claude, ChatGPT, Gemini | Tên người phía khách, nhân viên, số, email. Nay che thêm một lần ở cửa gọi |
| `loi/crm/dv_ap_goi_y.py` | Gợi ý phiếu ấn phẩm | Như trên, cùng cửa gọi |
| `loi/crm/dv_tc_phien.py` | Lệnh cho phiên Claude Code | Cùng hàm soạn lệnh, cùng hàm che |
| `loi/crm/dv_lenh.py`, `dv_mc.py` | Lệnh, hồ sơ dự án để chép | Tên, số, email. Trước sót số viết trong ngoặc, sau dấu chấm; che nhầm tiền dạng 84.500.000.000 |
| `loi/crm/media_lenh.py`, `media_boc.py` | Lệnh Phòng Media để chép | Tên, số, email. Trước sót phần khai riêng của dự án |
| `loi/crm/nguon/goi_lich.py`, `trung_tam/yc_giao_doi.py` | Mở phiên Claude | Chỉ gửi mã lượt, mã YC |
| `trung_tam/yc_duyet.py` gui, `pl_dau_vao.py` | Lệnh chép từ Duyệt việc | Trước chưa che, nay che số, email, mật khẩu |
| `trung_tam/yc_tu_xa.py` | Việc đã duyệt cho phiên cloud | Có che. Còn sót số đứng liền sau dấu chấm, kiểu ĐT.09...: nhánh khác đang sửa tệp này nên chưa đụng |
| `trung_tam/yc_tu_xa.py` ảnh | Ảnh kèm yêu cầu | Không che được chữ trong ảnh |
| `trung_tam/xem_tu_xa.py` | Sổ lỗi, số đo | Câu lỗi luôn để trống |
| `trung_tam/tro_ly_hoi.py`, `tri_thuc.py` | Trợ lý Trung tâm | Không gọi AI |

Địa chỉ chỉ nhận ra và che trong hội thoại của khách. Chữ người dùng tự gõ làm đề bài thì che số, email.
