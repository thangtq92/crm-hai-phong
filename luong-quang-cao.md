# Luồng quang-cao (KH-24): chữ để người ghép chép

## BAN-TIEP.md, mục Cập nhật
- Sổ thử nghiệm quảng cáo: mỗi lần lên, nhân, tăng, giảm, tắt camp có một dòng để ghi giả thuyết và bài học, CRM tự điền kết quả sau 1, 3, 7 ngày. Xem ở Tăng, tắt, lên camp > Mẫu và theo dõi > Sổ thử nghiệm [màn: dao-ads; dự án: msmile]
- Chuông báo khi camp chi quá 150% ngân sách ngày. CRM chỉ báo, không tự tắt [màn: dao-ads; dự án: msmile]

## loi/GIAO-KEO.md, cạnh các đường /api/mau/...
- GET `/api/mau/so` ?loc (''|gt|bh)&trang&moi_trang (tối đa 100), quyền ms_camp -> {ds, tong, dem: {'', gt, bh}, ngay_du, viec: {mã: tên}, vuot: [{camp, tk, chi, ngan_sach}]}. Mỗi dòng: ma (`lenh:<id>` | `lam:<ngày>|<camp>|<tk>|<việc>` | `kh:<id>`), viec len|nhan|tang|giam|tat|bat, camp, tk, ngay, tu (ngày trọn đầu tiên, '' là chưa chạy), ngan_cu, ngan_moi, nguoi, gia_thuyet, gt_muon, bai_hoc, con (false: đã hoàn tác, bỏ dấu), chen (số lần chỉnh khác trong 7 ngày), sua, truoc (3 ngày trước), moc [{n, tu, den, co, giao_som, chi, don, dt, roas, hoan, roas_sau_hoan, hoa_von, don_giao, roas_giao}]. Chưa có số là null, không phải 0.
- roas_sau_hoan: ROAS mọi đơn đã chốt × (1 − tỷ lệ hoàn của kỳ), tỷ lệ chọn bằng `ads.chon_hoan` như `ads.cham`. roas_giao: tiền đơn Giao thành công đặt trong khoảng ÷ tiền chi, null khi chưa đơn nào giao xong.
- POST `/api/mau/so/ghi` {ma, gia_thuyet?, bai_hoc?}, mỗi ô tối đa 500 chữ cái -> {ok}. Người khác ghi thì 403 trừ quyền cd_du_lieu, không thấy dòng thì 404.
- Chuông: khóa `camp_vuot`, loại `camp` có sẵn.

## Chưa làm
- Trang đích hỏng thì báo chuông. Camp của dự án là quảng cáo tin nhắn, CRM chưa lưu địa chỉ trang đích của camp. Phép đo trang có sẵn (`loi/crm/dv_web_do.py`, bảng dv_web_do) chỉ đo website WordPress nối ở dự án Dịch vụ, nằm ở kho dữ liệu khác, không biết trang nào thuộc camp nào. Muốn làm phải đọc thêm địa chỉ từ Facebook và có lượt gọi kiểm trang, cần chủ dự án đồng ý.

## Người ghép cần biết
- Thêm bài `du_an/msmile/kiem/kiem_so_thu_qc.py` vào danh sách trong `ban-cat/chot.py` cạnh kiem_mau_qc.
- Bài tang-tat-len-camp đã sửa, cần ghi mốc soát hướng dẫn.
