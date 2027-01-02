# Soát con số trên CRM

Soát mã ngày 02/01/2027, chuyên viên phân tích nghiệp vụ. Phiếu: lc-0201-man-so-lieu.
Chỉ nói về mã. Chưa đọc được dữ liệu thật trên Golive, nên không biết mỗi chỗ đang lệch bao nhiêu tiền thật.
Số ở cột "Dựng thử" là số bịa trong kho tạm, chạy bằng hàm thật của CRM, chỉ để chứng minh cách tính lệch.

Tóm tắt: 10 chỗ Sai chắc, 9 chỗ Nghi, 8 chỗ Khác có lý do. Trong một dự án, các màn bán hàng chính dùng chung `loi/crm/doanh_so.py` và đã có bài `loi/kiem/khop_so.py` so với nhau. Phần lớn chỗ sai nằm ở Trung tâm, lúc một dự án chưa gửi được số: máy lấy 0 hoặc bỏ qua mà không nói.

## 1. Sai chắc

Xếp nặng trước. "Hai số" là số ra từ hai hàm thật trên cùng một kho tạm.

| # | Tệp:dòng | Người dùng thấy gì | Vì sao sai | Dựng thử | Cách sửa |
|---|---|---|---|---|---|
| S1 | `trung_tam/tin_du_an.py:205` `tom_tat` | Tin sáng ghi "Dự án B: 0đ, 0 đơn", kèm "giảm 33%" | Dự án chưa gom được số hôm qua thì `int(o.get(k) or 0)` thành 0. Không xem `so_nay.luc`, `khoa` | Tin: dự án hai 0đ, tổng 10.000.000đ, giảm 33%. Dự án hai gom lần cuối hôm kia, mọi ngày trước đó 5.000.000đ. Đúng ra là chưa có số | Ghi "chưa lấy đủ số", không cộng, không so phần trăm. Mẫu có sẵn: `trang_toi._cong_ty.cua_ngay` |
| S2 | `trung_tam/toan_canh.py:182-185` `_thang` | Dự báo hết tháng nhỏ hơn số đã bán | "Từ đầu tháng", "Mục tiêu" cộng mọi dự án, "Dự báo" bỏ dự án có số cũ | Đã bán 970.000.000đ, dự báo cả tháng 31.000.000đ | Thiếu dự báo của một dự án thì tổng dự báo để trống, ghi tên dự án thiếu |
| S3 | `trung_tam/mt_so.py:146` `tinh` | Mục tiêu quý ghi doanh số thấp hơn thật, không báo gì | Chỉ xem dự án có nộp chỉ số không, không xem đã gom tới ngày nào | Ba ngày gần nhất ra 40 triệu, lý do để trống, trong khi dự án hai thiếu hẳn hôm qua | Trả kèm lý do "chưa lấy đủ số tới ngày..." |
| S4 | `trung_tam/web/js/tong-quan.js:80-81`, `trung_tam/toan_canh.py:277-280` | Người đang bán bị ghi "Không bán hàng", 0 đơn, 0 khách | Dự án không trả lời thì `tien` là None, màn hiểu None là không bán | Dự án trả lời: 7.000.000đ, 7 đơn, 3 khách. Không trả lời: ba ô đều None, màn ghi Không bán hàng, 0, 0 | Máy chủ gửi kèm danh sách dự án chưa trả lời của từng người. Màn ghi "Chưa lấy được số" |
| S5 | `trung_tam/gom.py:200`, `tong-quan.js:47` | "Hôm nay 0, 0 đơn" | `t.get(k, 0)` cho hôm nay, kể cả khi lượt gom cuối là hôm trước | Lượt gom cuối 31/12, `hom_nay` ngày 02/01 trả 0. Dự án tắt thì màn có dòng nhắc vàng, dự án đang chạy mà gom hỏng thì không có | `luc` trước hôm nay thì `hom_nay` là None, màn ghi chưa có số |
| S6 | `trung_tam/trang_toi.py:60` `_cong_ty` | Cùng một màn, ô lớn ghi 0đ còn cột Hôm nay ghi Chưa có số | `tien`, `don` lấy thẳng `ky`, riêng `bay` mới xét đã gom chưa | Hai dự án đang chạy, dự án hai gom hỏng từ hôm kia: `tien` hôm nay 0, `bay` cùng ngày None | Cho ô lớn đi qua cùng phép xét `cua_ngay` |
| S7 | `loi/crm/api_chia_khach.py:128-129` | Kết quả chia khách cao hơn Báo cáo | Tự viết điều kiện, không dùng `doanh_so.DON`, nên cộng cả đơn POS Cake còn chờ xác nhận | Đợt chia ghi 3.000.000đ, `so_ngay` cùng ngày 1.000.000đ (đơn 2.000.000đ đang chờ xác nhận) | Dùng `DON`, `MUA` của `doanh_so.py` |
| S8 | `loi/crm/api_chia_khach.py:127-130` | Cộng các đợt ra nhiều hơn doanh số thật | Khách nằm ở hai đợt thì đơn sau đó được tính cho cả hai | Một khách, hai đợt: 3.000.000đ + 3.000.000đ, đơn thật chỉ có 3.000.000đ | Chỉ tính cho đợt gần nhất trước ngày lên đơn, hoặc ghi rõ trên màn là đợt có thể trùng |
| S9 | `trung_tam/tin_du_an.py:173` và `trung_tam/mt_so.py:91` so với `gom.py:175` | Tổng quan và tin sáng, Mục tiêu ra hai tổng | Tổng quan cộng cả dự án đã tắt, hai nơi kia chỉ cộng dự án đang bật | Cùng 28 ngày: Tổng quan 420.000.000đ, tin sáng và Mục tiêu 280.000.000đ | Chọn một luật (câu hỏi 1), đặt ở một hàm |
| S10 | `du_an/msmile/luat.py:90`, `du_an/msmile/toan_canh.py:22` | Doanh số Msmile gồm cả đơn của khách mẫu, khách mới thì không | Lõi lọc bằng `bo_mau`, phần ghi đè của Msmile quên lọc | Luật Msmile 3 đơn, 3.000.005đ. Luật lõi trên cùng dữ liệu 2 đơn, 1.000.005đ | Thêm `bo_mau` vào hai câu. Nhẹ: nối POS Cake đòi xóa khách mẫu trước, dữ liệu thật có thể không có |

Bài kiểm đang giữ cái sai S1: `trung_tam/kiem/thong_bao_kiem.py:341` đòi tin ghi "Tóm tắt hôm qua: 0đ" khi chưa có số. Sửa S1 phải sửa dòng này.

S4: số của máy chủ dựng bằng hàm thật. Câu chữ trên màn là đọc mã, chưa mở trình duyệt.
S5, S6: lượt gom hỏng được giả bằng cách thay hàm gom bằng hàm không lấy gì.

## 2. Nghi, chưa chứng minh được hoặc cần hỏi nghiệp vụ

| # | Tệp:dòng | Nghi gì | Cần gì để biết chắc |
|---|---|---|---|
| N1 | `trung_tam/toan_canh.py:16,456` | Màn ghi giờ lấy số theo lượt gom. Phần chi tiết (đã giao, hoàn hủy, quảng cáo) có thể cũ tới 15 phút mà không ghi | Trả giờ lấy thật của từng dự án |
| N2 | `tong-quan.js:54` | Khách cũ mua lại cộng các dự án trả lời được, không ghi mấy trên mấy dự án như ô Hoàn, hủy | Mở màn lúc một dự án tắt |
| N3 | `loi/crm/toan_canh.py:43` | Phí vận chuyển gồm cả đơn hủy, hoàn, chờ xác nhận. Dựng thử: hai đơn 30.000đ, một đơn đã hủy, ra 60.000đ | Hỏi nghiệp vụ: phí đơn hủy có phải trả không |
| N4 | `trung_tam/gom.py:54` | Ban ngày chỉ lấy lại 45 ngày. Đơn cũ hơn bị hoàn hôm nay thì doanh số kỳ dài ở Tổng quan chưa đổi tới lượt lấy trọn bộ ban đêm, trong dự án đã đổi | Phép D3 |
| N5 | `trung_tam/mt_nhip.py:157` | Nhịp 28 ngày coi ngày chưa gom là 0, ước tính cuối kỳ bị kéo thấp | Dựng thử như S3 |
| N6 | `trung_tam/mt_nguoc.py:126` | Không tính được doanh số thì coi như đã có 0, số phải làm thêm mỗi ngày bị thổi lên | Dựng một dự án chưa nộp doanh số |
| N7 | `trung_tam/gom.py:208` `truoc_thieu` | Kỳ trước bán dưới 70% số ngày thì không so. Trên mức đó vẫn so dù thiếu vài ngày | Đếm ngày đã gom, không đếm ngày có bán |
| N8 | `trung_tam/tin_du_an.py:163` `_so_sanh` | Tin sáng so với tuần trước mà không xem tuần trước có đủ số không | Dùng chung phép xét `truoc_thieu` |
| N9 | `trung_tam/toan_canh.py:412` `_so_sanh` | Mục Cần chú ý lấy số đã gom, ô bên cạnh lấy số hỏi thẳng | Phép D3, D4 |

## 3. Khác có lý do, màn đã ghi

- Đã thu tiền: dự án lấy đơn từ POS Cake để trống, vì POS Cake không báo lúc thu.
- Đã giao: Dashboard tính theo đơn lên trong kỳ, Tổng quan theo ngày giao xong.
- Đơn chờ xác nhận ở Msmile: đếm riêng, không cộng doanh thu (`cho_rieng`).
- Số đơn chỉ đếm đơn bán, tiền gồm cả tiền thu thêm của đơn đổi.
- Giá trị mua ở màn Khách: chỉ đơn đã giao. Doanh thu ở Báo cáo: mọi đơn chưa hủy, chưa hoàn.
- Msmile trước 27/11/2026: lấy bảng Doanh số cũ, không biết đơn nào giao, hoàn, nên để trống.
- Ngày hẹn giao từ POS Cake, hoa hồng quảng cáo: ghi là ước tính.
- Quảng cáo và Phân tích gán đơn cho chiến dịch theo hai cách. Câu hỏi đã nằm ở Duyệt việc (`lc-0201-hoi-gan-doanh-so-camp`).

## 4. Các con số chính

Cột So: có = đã có phép so giữa các màn trong bài kiểm. Không phép nào trong số này chạy hằng ngày trên dữ liệu thật.

| Số trên màn | Màn | Hàm | Nguồn | Điều kiện đếm | So |
|---|---|---|---|---|---|
| Doanh số, Doanh thu | Dashboard, Báo cáo | `loi/crm/api_bao_cao.py:74` `_tinh` | `orders` | `doanh_so.DON`, theo ngày lên đơn | có |
| Doanh thu | Báo cáo Doanh số | `loi/crm/bc_doanh_so.py:35` | `orders` | `DON` | có |
| Doanh số từng người | Báo cáo Nhân sự | `loi/crm/bc_nhan_su.py:46` | `orders` | `DON`, theo người bán | có |
| Tiền từng mã | Báo cáo Sản phẩm | `loi/crm/bc_san_pham.py:54` | `don_dong` | `DON`, chia theo món | có |
| Doanh số, đơn | Đơn hàng | `loi/crm/don_so.py:69` `cong` | sổ `don_so` | `DON`, `MUA` | có |
| Doanh số, đơn nộp Trung tâm | Tổng quan | `loi/crm/luat.py:86` `so_ngay` | `orders` | `DON`, bỏ khách mẫu | có |
| Như trên, Msmile | Tổng quan | `du_an/msmile/luat.py:82` | `orders`, bảng cũ | `TU_DON`, quên bỏ mẫu (S10) | có, trừ khách mẫu |
| Doanh số mọi dự án | Tổng quan | `trung_tam/gom.py:169` `tong_quan` | `so_ngay` đã gom | cả dự án tắt | chưa |
| Doanh số công ty | Trang của tôi | `trung_tam/trang_toi.py:39` `_cong_ty` | `so_ngay` đã gom | như Tổng quan | chưa |
| Tóm tắt sáng | Chuông, nhóm chat | `trung_tam/tin_du_an.py:190` `tom_tat` | `so_ngay` đã gom | chỉ dự án bật | chưa |
| Doanh số quý | Mục tiêu | `trung_tam/mt_so.py:130` `tinh` | `so_ngay` đã gom | chỉ dự án bật | chưa |
| Dự báo tháng | Tổng quan | `trung_tam/toan_canh.py:149` `du_bao` | `so_ngay` đã gom | nhịp ngày đã xong | chưa |
| Đã giao, hoàn, hủy, giảm giá | Tổng quan | `loi/crm/toan_canh.py:27` `_ky` | `orders` | `TINH`, `HONG`, theo ngày đóng | một phần |
| Đang trên đường | Tổng quan | `loi/crm/toan_canh.py:111` `_ton` | `orders` | trạng thái Đang giao, lúc này | chưa |
| Từng người | Tổng quan | `loi/crm/toan_canh.py:56` `_nguoi` | `orders`, `tasks` | `ban_theo_nguoi` | có (Msmile) |
| Bảy ngày của tôi | Trang của tôi | `loi/crm/thanh_tich.py:53` `bay_ngay` | `orders` | `DON` | có (Msmile) |
| Khách mới | Dashboard, Tổng quan | `api_bao_cao.py:41`, `luat.py:86` | `customers` | `doanh_so.KHACH` | có |
| Việc quá hạn | Tổng quan, tin sáng | `loi/crm/luat.py:86`, `loi/crm/toan_canh.py:56` | `tasks` | `status='cho'`, hẹn trước hôm nay | chưa |
| Chi, ROAS quảng cáo | Tổng quan, Phòng Quảng cáo | `du_an/msmile/toan_canh.py:84` `quang_cao` | Facebook, bảng cũ | `mess=1` | có (Msmile) |
| Chờ xác nhận | Dòng nguồn số | `loi/crm/nguon_so.py:10` | `don_pos` | `CHO_XN` | có |
| Chưa thu tiền | Đơn hàng, Tổng quan | `loi/crm/don_so.py:24` `CHUA_THU` | `orders` | `CHUA_THU` | chưa |
| Kết quả đợt chia | Chia khách | `loi/crm/api_chia_khach.py:114` | `orders` | tự viết (S7, S8) | chưa |
| CRM so với POS Cake | Bán hàng POS | `loi/crm/api_pos_ban.py:126` `_doi_chieu` | `pos_ban_ngay`, `orders` | đơn đã chốt, trừ hoàn | hằng ngày: `pos_lech_ngay` |

`trung_tam/kiem_so_phep.py` có 16 phép, đều về nhân sự, quyền, mục tiêu. Các phép ở `loi/crm/kiem_so/` soát từng đơn, từng khách. Chưa phép nào so số giữa hai màn.

## 5. Phép đối chiếu hằng ngày nên có

Chạy trên dữ liệu thật, trong khung `kiem_so` đang có. Lệch thì đưa vào danh sách lỗi số liệu, không tự sửa số.

| # | Số A | Số B | Gọi thẳng được? |
|---|---|---|---|
| D1 | `so_ngay(hôm qua)` doanh số, đơn | `api_bao_cao._tinh` cùng ngày | được, trong dự án |
| D2 | `so_ngay` cùng kỳ | `don_so.cong` cùng kỳ | được, cần dựng điều kiện ngày |
| D3 | Bảng `so_ngay` ở Trung tâm, 90 ngày | `du_an.goi('/noi-bo/so-ngay')` hỏi lại | được, từ Trung tâm |
| D4 | `/noi-bo/toan-canh` `nay.tien`, `nay.don` | tổng `so_ngay` đã gom cùng kỳ | được. Bỏ qua lượt gom trước đó dưới 2 phút |
| D5 | Tổng `ban_theo_nguoi` | tổng `so_ngay` | được. Bắt S10 thì phải so thêm với luật lõi |
| D6 | `nay.hoan + nay.huy` | tổng `so_ngay.don_hoan` | được. Kỳ chạm bảng cũ thì bỏ qua |
| D7 | `mt_so.tinh('doanh_so')` | tổng `gom` cùng kỳ | được, sau khi chốt câu hỏi 1 |
| D8 | `_thang` `du_bao` | `>= da` | được. Bắt S2 |
| D9 | `so_nay.luc` của dự án đang bật | trong 15 phút gần nhất | được, một câu đọc. Bắt gốc của S1, S3, S5, S6 |
| D10 | `quang_cao()` chi | tổng `api_phan_tich.tinh` | được, chỉ Msmile |
| D11 | `qua_han` trong `so_ngay.nay` | tổng `qua_han` của `_nguoi` cộng chưa gán | được |
| D12 | POS Cake từng ngày | CRM | đã có: `pos_lech_ngay` |

Làm D9, D3, D8 trước: rẻ nhất, và bắt được gốc của phần lớn chỗ sai ở mục 1.
Phép so hai màn không bắt được số sai giống nhau ở cả hai. Chỉ D12 so với nguồn bên ngoài.

## 6. Cần chủ dự án chọn

1. Dự án đã tắt có tính vào tổng công ty không? Đề xuất: tính phần đã bán trong kỳ, ghi rõ tên dự án đã tắt, mọi nơi như nhau.
2. Khách nằm ở hai đợt chia thì đơn tính cho đợt nào? Đề xuất: đợt gần nhất trước ngày lên đơn.
3. Phí vận chuyển của đơn hủy, hoàn có tính không? Đề xuất: tách hai số.

Các câu `lc-0201-hoi-*` đang chờ ở Duyệt việc không nhắc lại ở đây.

## 7. Chưa soát

- Dữ liệu thật trên Golive.
- Lương, công, điểm, thứ hạng (`ns_*`), hoa hồng giới thiệu và đối tác: chưa dò phép tính.
- Dự án Dịch vụ (`dv_*`, Vinalift): chỉ biết lượt sửa 64d3498c đã làm khớp tiến độ, tiền, hợp đồng. Chưa kiểm lại.
- Tồn kho, xuất nhập tồn, giá vốn. Báo cáo tùy chỉnh, Khách vàng, Mất khách, Đề xuất, Hội thoại.
- Phòng Lập trình, Phòng Claude: số token, chi phí.
- Nội dung từng câu chữ trên màn khi mở bằng trình duyệt. Trọn bộ bài kiểm chưa chạy, vì máy đang có bài khác.
