# Điều phối: chồng tệp, làm lại, quy tắc gọi agent, chỗ phí

Đo 31/12/2026. [Đo] là đếm từ kho hoặc nhật ký, [Đọc] là tự xếp loại khi đọc, [Ước] là phỏng đoán.

## 1. Chồng tệp giữa sáu nhánh
Trên GitHub sáu nhánh mới có commit nhận việc, nên đo cả phần chưa đẩy. Các nhánh còn đổi, đo lại trước khi ghép.

| Nhánh | Số tệp [Đo] | Vùng |
|---|---|---|
| loi-gap | 5 | `may_chu.py`, `du_an.py`, `suc_khoe.py` |
| dien-thoai | 8 | `don.css`, `diem-danh.js`, `nhan-su.js` |
| pos-msmile | 11 | `loi/` |
| tu-giao | 15 | `yc_*.py`, `pl_luong.py`, `may_chu.py` |
| bang-agent | 20 | `phong_lap_trinh.py`, `pl-*.js` |
| trung-tam-lenh | 0 | mới có nháp |

- **Đang chung hai tệp [Đo]:** `may_chu.py` (loi-gap, tu-giao; khác dòng, git tự ghép được) và `da-soat.json` (dien-thoai, bang-agent; dựng lại sau khi ghép, không ghép tay).
- **Sẽ đụng [Ước, theo nháp]:** trung-tam-lenh chạm `may_chu.py`, `yc_giao_doi.py`, `yc_tu_xa.py` của tu-giao, `phong-lap-trinh.js` của bang-agent.
- **Phụ thuộc ngầm:** `pl_luong.py` (tu-giao) gọi `cua_ai` mà bang-agent đổi. Ghép xong phải chạy `pl_luong_kiem`, `phong_lap_trinh_kiem`.
- **Cả sáu cắt từ nhánh mở rộng của `th`, không phải `main`:** gộp nhánh nào cũng kéo theo phần đó.

**Thứ tự ghép:** nền của `th` > loi-gap > dien-thoai > pos-msmile > tu-giao > bang-agent > trung-tam-lenh. Nhánh cuối chỉ viết sau khi tu-giao, bang-agent đã ghép. `BAN-TIEP.md`, `da-soat.json`, `ct_git.json` một người ghi một lần ở cuối.

## 2. Việc phải làm lại
- Sổ có 801 dòng, 55 dòng ghi "Hiểu chưa đúng" [Đo], gộp theo cùng vấn đề còn 33 việc.
- **18 trong 33 việc (32 dòng) thuộc loại đào sâu trước có thể tránh [Đọc]:**

| Bước thiếu | Việc | Ví dụ (mã dòng) |
|---|---|---|
| Thiết kế | 6 | Trang đăng nhập: hai bản đầu bị chê (`may-2712-380`). |
| Phân tích | 6 | EIA, Vinalift bản đầu chưa quản lý được dự án thật (`may-2812-499`) |
| Trải nghiệm | 5 | Màn mới quá rối, phải thay (`may-2612-306`) |
| Cấu trúc | 1 | Cho sửa lẻ từng tệp, phải bỏ (`cloud-2912-ke-hoach-tong-the`) |

- Sổ không có trường "bị trả lại", cũng không ghi bước đã bỏ: con số có thể thiếu, nguyên nhân là suy ra.
- Trong 437 yêu cầu tính năng, sửa lỗi, chỉ 3 dòng ghi agent [Đo].

## 3. Quy tắc gọi agent
Cỡ tính theo tệp và loại thay đổi. Ngưỡng là đề xuất.

| Loại | Điều kiện | Trước khi viết |
|---|---|---|
| **Tắt** | Tối đa 2 tệp mã (sửa lỗi: 3); không màn, đường gọi, bảng, quyền mới | Không gọi ai. Ghi `viec_nho` một câu; sửa lỗi thêm cách gặp lại |
| **Vừa** | 3 tới 8 tệp, hoặc thêm đường gọi, bảng | Cấu trúc. Đổi bố cục màn thì thêm Thiết kế |
| **Lớn** | Trên 8 tệp, màn mới, từ 3 ý, hoặc bị chê làm lại | Đủ bốn: Phân tích, Trải nghiệm, Cấu trúc, Thiết kế |

Không có màn thì bỏ Trải nghiệm, Thiết kế. Đụng quyền, khóa, tiền, cổng ngoài: luôn thêm Cấu trúc và Bảo mật.

**Bằng chứng**, mỗi bước một tệp, ghi đường dẫn vào Sổ:
- Phân tích: bảng từng ý và cách nghiệm thu.
- Trải nghiệm: số bước trước, sau; ảnh; tối đa 5 điểm nghẽn.
- Cấu trúc: danh sách tệp, đường gọi, quyền, cách quay lại.
- Thiết kế: mẫu điện thoại, máy tính; lúc chờ, trống, lỗi, không có quyền.

**Áp vào sáu nhánh:** loi-gap, dien-thoai là Vừa. pos-msmile, tu-giao, bang-agent đã thành Lớn: soát bù trước khi ghép, tu-giao thêm Bảo mật. trung-tam-lenh đủ bốn trước dòng mã đầu tiên.

**Chỗ nên chặn (chưa sửa):**
1. `chia_viec.py`, `lam` và `in_bang`: đã tính sẵn vai cho từng việc nhưng chỉ in tổng quân số. Nên in bước bắt buộc từng nhóm; thiếu thì thoát mã 3.
2. `trung_tam/pl_chia.py`, `xep`: nhận thêm `khung`, trả ngăn `cho_khung` cạnh `chua_ro`.
3. `pl_dau_vao.doi`: chỉ xếp 1 trong 437 yêu cầu là Nhỏ [Đo]. Sửa trước, không thì lỗi nhỏ cũng bị chặn.
4. `so_hai_vai.py` (bang-agent) mới đòi người viết, người kiểm, và từ 01/01/2027 nên sáu nhánh này lọt. Thêm phép đòi bằng chứng đào sâu, đòi cả sáu nhánh. Không đặt trong `so_yeu_cau.loi_dong`, vì dòng thiếu sẽ biến mất khỏi màn.
5. `kiem_truoc.py`: có danh sách tệp thật, so với cỡ đã khai.
6. `doi-ky-thuat.md`, `dieu-phoi.md` đang cấm gọi Trải nghiệm, Phân tích ở cỡ vừa: sửa cho khớp.

## 4. Ba chỗ phí lớn nhất
Phiên này 15 agent, 9,4 triệu token quy đổi (đọc lại tính 0,1, viết ra tính 5) [Đo lúc các agent còn chạy].

1. **Không gọi đúng agent.** 0 trong 15 dùng loại đã khai ở `.claude/agents`; 14 chạy Opus, kể cả Điều phối vốn khai Sonnet. Luật từng vai vì thế không tự nạp. Sửa: gọi đúng `subagent_type`.
2. **Dò lại cùng mã.** 9 agent của đội nhắc 440 lượt tên tệp, chỉ 246 tệp khác nhau, trùng 44%. Sửa: Cấu trúc ghi tệp và dòng một lần, người sau đọc bản đó. Bớt được bao nhiêu thì chưa ước được.
3. **Viết trước khi có khung.** trung-tam-lenh tốn 783 nghìn (8%) mà chưa có mã, phải dừng chờ. Sửa: chặn số 1.

Không cắt kiểm thử, bảo mật. Trần 3 người viết cùng lúc đang bị vượt: 5 người.
