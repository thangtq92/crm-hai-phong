# Bản đồ mã: nghiệp vụ nào nằm ở đâu

Trang này chỉ chỗ bắt đầu. Danh sách đầy đủ và luôn mới thì hỏi lệnh tra cứu, khoảng 2 giây:

```bash
python3 -X utf8 -B ban-cat/tim_ma.py ty le hoan
```

```bash
python3 -X utf8 -B ban-cat/tim_ma.py loi/crm/don_xl.py
```

Lệnh đầu tìm theo nghiệp vụ, không cần gõ dấu: ra mã, API, bài kiểm, đúng dòng tài liệu, chuyện cũ. Lệnh sau dùng trước khi sửa một tệp: ra nơi đang dùng tệp đó và bài kiểm phải chạy.

## Đường đi của một yêu cầu
Trình duyệt → `trung_tam/may_chu.py` (đăng nhập, quyền vào dự án) → `loi/server.py` của đúng dự án → `api_*.py` (nhận, kiểm dữ liệu vào) → tệp cùng mảng (tính, truy vấn) → SQLite của dự án.
Mỗi dự án một tiến trình, một tệp dữ liệu. Khác nhau giữa các dự án nằm ở `du_an/<mã>/`, lớp `Luat` (`loi/crm/luat.py`).

## Lõi, `loi/crm/`
Bài kiểm chạy bằng `KIEM_DU_AN=<mã> python3 -X utf8 -B loi/kiem_tra.py <nhóm>`.

| Nghiệp vụ | Bắt đầu đọc ở | Nhóm kiểm |
|---|---|---|
| Đơn hàng: tạo, sửa, phân loại | `loi/crm/api_don.py`, `loi/crm/don_kho.py`, `loi/crm/don_xl.py`, `loi/crm/don_no.py` | `don`, `don_xl`, `don_ds` |
| Phần Quản trị trên Dashboard (Msmile) | `loi/crm/api_quan_tri.py`, `loi/crm/quan_tri.py`, `du_an/msmile/toan_canh.py`, `du_an/msmile/muc_hoan.py` (tỷ lệ hoàn, công thức hoa hồng) | `db-quan-tri` |
| Đơn nào tính vào doanh số | `loi/crm/doanh_so.py`, `loi/crm/bc_chung.py` | `khop_so`, `so_lieu` |
| Khách, chăm lại, việc hôm nay | `loi/crm/api_khach.py`, `loi/crm/cham_lai.py`, `loi/crm/quy_trinh.py` | `khach`, `cham_lai`, `viec` |
| Lấy và đẩy đơn với POS Cake | `loi/crm/nguon/pancake.py`, `loi/crm/nguon/pk_day.py` | `pancake`, `pos_day`, `pos_day_tien`, `dong_bo` |
| Hàng hoàn, đơn dễ hoàn | `loi/crm/nguon/pk_hoan.py`, `loi/crm/don_chan.py` | `pos_hoan`, `ty_le_hoan`, `don_chan` |
| Kho, nhập hàng | `loi/crm/nguon/pk_kho.py`, `loi/crm/nhap_hang.py` | `pos_kho`, `nhap_hang` |
| Tin nhắn khách, AI soạn trả lời | `loi/crm/api_chat.py`, `loi/crm/nguon/ai_chat.py` | `chat`, `chat_soan` |
| AI đọc, soạn tin đúng tới đâu; che số điện thoại gửi AI | `loi/crm/nguon/ai_cham.py`, `loi/crm/che_lien_lac.py` | `chat_cham`, `chiu_loi` |
| Ngày đầu, tuần đầu của công ty thuê | `loi/crm/api_ngay_dau.py`, `loi/crm/ngay_dau.py`, `loi/crm/tuan_dau.py` | `ngay_dau` |
| Dữ liệu mẫu, xóa mẫu, số không gồm mẫu | `loi/crm/mau_kho.py`, `loi/crm/api_mau.py`, `loi/crm/luat.py` | `xoa_mau_an_toan`, `so_that` |
| Sổ thử nghiệm quảng cáo (Msmile) | `du_an/msmile/so_thu_qc.py`, `du_an/msmile/api_so_thu_qc.py` | `du_an/msmile/kiem/kiem_so_thu_qc.py` |
| Kỳ 15 tới 14 ở bảng chọn ngày (Msmile) | `du_an/msmile/web/js/chung-ms.js`, `loi/web/js/core.js`; so với kỳ trước: `ky_so` ở `du_an/msmile/luat.py`, `loi/crm/bc_chung.py` | `du_an/msmile/kiem/kiem_ky.py`, `kiem_luoi.py` |
| Nhóm khách ở Việc hôm nay | `loi/crm/nhom_khach.py`, cách xếp của Msmile: `du_an/msmile/nhom_khach.py`, màn: `loi/web/js/viec.js` | `du_an/msmile/kiem/kiem_nhom_khach.py` |
| Chênh lệch giảm giá so với quy định (Msmile) | `du_an/msmile/chenh_giam.py`, `du_an/msmile/web/js/doi-hang.js` | `du_an/msmile/kiem/kiem_luoi.py` |
| Quảng cáo, lãi thật | `loi/crm/marketing.py`, `loi/crm/lai_don.py` | `marketing`, `lai_that` |
| Dự án Dịch vụ: kế hoạch, duyệt hai bên, thu tiền | `loi/crm/dich_vu.py`, `loi/crm/dv_quyen.py` | `dich_vu`, `dv_nhieu_tang`, `dv_roadmap`, `dv_thu_tien` |
| Tệp Word, Excel, PDF của hợp đồng, hồ sơ dự án | `loi/crm/dv_tep.py`, `loi/crm/kho_tep.py` | `dv_tep` |
| Quyền theo vai | `loi/crm/quyen.py` | `quyen`, `ma_tran_quyen` |
| Dữ liệu, `@route`, bộ nhớ đệm | `loi/crm/core.py`, `loi/crm/san_so.py` | `lop`, `bo_nho`, `ghi_trung` |

## Trung tâm, `trung_tam/`
Mỗi bài kiểm chạy riêng: `python3 -X utf8 -B trung_tam/kiem/<tên>.py`.

| Nghiệp vụ | Bắt đầu đọc ở | Bài kiểm |
|---|---|---|
| Đăng nhập, tài khoản, chặn truy cập lạ | `trung_tam/tai_khoan.py`, `trung_tam/cua_vao.py` | `trung_tam/kiem_tra.py`, `trung_tam/kiem/cua_vao_kiem.py` |
| Chat nội bộ | `trung_tam/trao_doi.py` | `trung_tam/kiem/trao_doi_kiem.py` |
| Nhóm đội AI giao việc cho người thật | `trung_tam/nv_ai_giao.py`, `trung_tam/nv_ai_tin.py`, `trung_tam/nv_ai_diem.py`, `trung_tam/nv_ai_chuong.py`, `trung_tam/nv_ai_phu_trach.py`, `trung_tam/nv_ai_nhan.py` | `trung_tam/kiem/nv_ai_nhan_kiem.py`, `trung_tam/kiem/nv_ai_chuyen_kiem.py`, `trung_tam/kiem/nv_ai_chuong_kiem.py` |
| Giao việc, mục tiêu | `trung_tam/giao_viec.py`, `trung_tam/muc_tieu.py`, đúng hạn: `trung_tam/viec_han.py`, việc nhóm không còn ai theo: `trung_tam/viec_ket.py` | `trung_tam/kiem/muc_tieu_kiem.py` |
| Nhân sự: công, đơn từ, lương | `trung_tam/ns_nen.py`, `trung_tam/ns_bang_cong.py`, `trung_tam/ns_luong.py` | `trung_tam/kiem/ns_quyen_kiem.py`, `trung_tam/kiem/ns_luong_kiem.py` |
| Điểm, thứ hạng, bậc nhân sự | `trung_tam/ns_diem_tc.py` (đo), `trung_tam/ns_diem.py`, `trung_tam/ns_diem_ghi.py` | `trung_tam/kiem/ns_diem_kiem.py` |
| Tệp trong hồ sơ nhân viên, hợp đồng lao động | `trung_tam/ns_tep.py`, `loi/crm/kho_tep.py` | `trung_tam/kiem/ns_tep_kiem.py` |
| Điều hành cả công ty, việc nên xử lý trước | `trung_tam/dieu_hanh.py`, `trung_tam/dieu_hanh_chon.py`, `trung_tam/web/js/dieu-hanh.js` | `trung_tam/kiem/dieu_hanh_kiem.py`, `trung_tam/kiem/dieu_hanh_luat_kiem.py` |
| Vận hành đội, lời khai và bằng chứng | `trung_tam/van_hanh.py`, `trung_tam/web/js/van-hanh.js` | `trung_tam/kiem/van_hanh_kiem.py` |
| Sổ yêu cầu, duyệt việc | `trung_tam/so_yeu_cau.py`, `trung_tam/yc_duyet.py`, `trung_tam/yc_giao_doi.py`, `trung_tam/yc_tu_giao.py`, `trung_tam/yc_nhan.py`, `trung_tam/yc_quyet.py` | `trung_tam/kiem/so_yeu_cau_kiem.py`, `trung_tam/kiem/yc_duyet_kiem.py`, `trung_tam/kiem/yc_giao_doi_kiem.py`, `trung_tam/kiem/yc_tu_giao_kiem.py`, `trung_tam/kiem/yc_nhan_kiem.py`, `trung_tam/kiem/yc_nhan_tre_kiem.py`, `trung_tam/kiem/yc_nhan_tu_giao_kiem.py`, `trung_tam/kiem/yc_quyet_kiem.py` |
| Sức khỏe hệ thống, Sổ lỗi | `trung_tam/suc_khoe.py`, `trung_tam/so_loi.py` | `trung_tam/kiem/suc_khoe_kiem.py`, `trung_tam/kiem/so_loi_kiem.py` |
| Số liệu, kiểm tra dữ liệu ở Quản trị | `trung_tam/kiem_so.py`, `trung_tam/kiem_so_phep.py`, `trung_tam/kiem_so_khop.py`, `trung_tam/kiem_so_nho.py`, `trung_tam/kiem_so_hai.py`, `trung_tam/kiem_so_viec.py`, `trung_tam/kiem_so_su.py` | `trung_tam/kiem/kiem_so_kiem.py`, `trung_tam/kiem/kiem_so_khop_kiem.py` |
| Khách thuê, đối tác | `trung_tam/khach_thue.py`, `trung_tam/doi_tac.py` | `trung_tam/kiem/khach_thue_kiem.py`, `trung_tam/kiem/doi_tac_kiem.py` |
| Sơ cứu, thử khôi phục khách thuê | `trung_tam/so_cuu.py`, `trung_tam/khach_ds.py` | `trung_tam/kiem/so_cuu_kiem.py`, `trung_tam/kiem/thu_khoi_phuc_kiem.py`, `trung_tam/kiem/khach_ds_kiem.py` |
| Tải trọn dữ liệu khi công ty rời đi | `trung_tam/goi_roi_di.py`, `loi/crm/goi_ra.py` | `trung_tam/kiem/goi_roi_di_kiem.py` |

## Màn hình
- Dự án: `loi/web/js/`, khai màn ở `loi/web/js/khoi-dong.js`, hàm chung ở `loi/web/js/core.js`. Vuốt xuống để tải lại trên điện thoại: `loi/web/js/keo-tai.js`.
- Trung tâm: `trung_tam/web/js/`, danh sách tệp nạp ở `trung_tam/tep.py`, tên màn ở `trung_tam/man_hinh.py`.
- Thanh lọc và thanh công cụ của mọi màn theo chung `loi/web/js/loc-hinh.js`. Chỉnh ở đây là đổi mọi màn.

## Chỗ dễ làm hỏng nơi khác
- `loi/crm/core.py`, `loi/crm/doanh_so.py`, `loi/crm/don_kho.py`, `loi/web/js/core.js`: gần như mọi màn đều dùng. Sửa thì thử đủ cả ba loại dự án: bán hàng, bán hàng nối POS, dịch vụ.
- `loi/web/js` nhiều tệp được Trung tâm dùng lại. Hỏi `tim_ma.py` trước khi sửa.
- Mã đơn, tiền, tỷ lệ hoàn lấy từ POS Cake thì hiện đúng số của POS, chưa có thì để trống, không tự đoán.
