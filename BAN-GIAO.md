# Bàn giao để làm tiếp trên cloud

Viết 28/12/2026, sửa lúc 21:45. Đọc tệp này trước, rồi `CLAUDE.md`. Trả lời chủ dự án bằng tiếng Việt, ngắn, dễ hiểu.

## 0. Mới nhất: 01:55 ngày 29/12/2026, viết từ phiên trên máy
- Phần tự lấy bản đã cài trên máy chủ lúc 01:25, chủ dự án bật chế độ tự đưa lên lúc 01:36. Bản 3.85 (`5beb6f3e`) vào `main` 01:41, GitHub kiểm đạt 01:50, **máy chủ tự lên xong lúc 01:51:37**, số khách và số đơn khớp trước và sau. Đường mới chạy trọn, không qua máy cá nhân.
- Nhánh này (`viec/anh-yeu-cau`) là **YC-76**, đã xong mã, đạt `yc_anh_kiem` 27, `yc_duyet_kiem` 26, `so_yeu_cau_kiem` 25, `lop` 26, đã nhìn thử trên máy tính và điện thoại. Chưa chạy trọn bộ. Bản sửa `so_yeu_cau.py` nên máy chủ sẽ chờ chủ dự án bấm duyệt.
- Chủ dự án giao phiên cloud làm các việc đã duyệt còn lại. Phiên trên máy không bắt đầu việc nào trong số đó.
- Đường mới: viết `BAN-TIEP.md`, gộp vào `main`, GitHub kiểm đạt thì máy chủ tự lên. Bản đụng quyền, lương, gói, bảo mật, tiền quảng cáo thì chờ bấm duyệt. Chi tiết: `ban-cat/tu-len/DOC.md`.

**75 việc đã duyệt, đối chiếu với mã và sổ:**

| Mã | Việc | Tình trạng |
|---|---|---|
| YC-1, YC-15 | Ảnh người đã xem trong Chat; cột Tỷ lệ hoàn ở Đơn hàng | Đã xong ở 3.82, nhánh này đã gắn mã vào sổ |
| YC-76 | Ảnh trong Sổ yêu cầu | Xong ở nhánh này |
| YC-2 tới 12, 74 | Thẻ Doanh: bộ lọc có hình, tên ngắn và số gọn, nguồn đơn bằng logo, thanh công cụ đều nhau, logo và tên dự án, Thu COD, tỷ lệ hoàn, nút gọi, Hoàn đổi, bỏ quản lý khỏi ô sale, lọc theo mã BD, Đẩy đơn sang POS | Chưa làm. Phần lớn nói "như ảnh", phải xem ảnh trước |
| YC-13, 14, 16 tới 20 | Thẻ QT: Khách thuê, Lịch chăm sóc, rê vào icon hiện tên, 3 bối cảnh 3D, Sức khỏe, ẩn thanh thông báo, Bảng công và Dự án | Chưa làm |
| YC-21 tới 23 | Tin tức, Vinalift nhiều người, Roadmap phần mềm | Chưa làm. Tin tức phải gọi ra mạng ngoài: chốt danh sách trang với chủ dự án |
| YC-24 tới 32 | Danh sách gọi mỗi sáng, chặn đơn dễ hoàn, khách chờ lâu, chờ hàng về, đổi size, bàn giao ca, trang sản phẩm, khiếu nại theo lô, thu tiền hợp đồng | Chưa làm. YC-24 trùng YC-44, YC-25 trùng YC-46. YC-32 gồm hai việc, việc sau là phòng Media |
| YC-33 tới 42 | Câu chat cũ về sao lưu sang Drive và UptimeRobot | Không phải viết mã, chờ chủ dự án tự nối |
| YC-43 tới 73 | Đề xuất trong `TU-LAM-THAY.md`: 43 TL-00, 44 TL-01, 45 VH-01, 46 TL-02, 47 NV-01, 48 VH-02, 49 TL-03, 50 TL-04, 51 VH-03, 52 VH-04, 53 tới 66 NV-02 tới NV-15, 67 tới 70 TL-05 tới TL-08, 71 tới 73 VH-05 tới VH-07 | Chưa làm. NV-11 đụng thưởng, TL-05 gửi tin ra ngoài có phí, TL-08 đụng tiền quảng cáo: hỏi riêng trước khi bật |

Xem ảnh của từng yêu cầu: `python3 -X utf8 -B -c "from trung_tam import yc_duyet as Y, yc_anh as A; print(Y.tach(Y.tai()))"` cho danh sách câu; `Y.lay_tep('docx', A.KIEU_DOCX, A.TEP, 120, f.write)` tải tệp có ảnh, `A.ghep(xml, khoi)` cho biết ảnh nào của câu nào. Ảnh có thể có tên, số điện thoại khách: chỉ xem, không đưa vào kho.

## 1. Đang ở đâu
- Bản **3.81** lên trang chính lúc 22:17 ngày 28/12/2026 (mã `09ed16da`), gồm nhánh `viec/loi-nho` làm trên cloud và phần sửa ô chọn bị cắt chữ trên điện thoại. Nhánh đó đã gộp xong, việc mới cắt nhánh từ `main`.
- Muốn biết bản nào đang chạy thì xem dòng "Lên 3.xx" mới nhất trong lịch sử của `main` hoặc `LICH-SU-GOLIVE.md`.
- Lịch trên máy của chủ dự án, phiên cloud không cần tạo lại: đọc Google Doc "Tài liệu tối ưu CRM" mỗi ngày 7:30, 14:30, 19:30 (lần gần nhất 19:36 ngày 28/12); soi Sổ lỗi 21:00; cập nhật Bản đồ bộ não 2 giờ một lần từ 8:20 tới 18:20. Lịch chỉ chạy khi máy bật và ứng dụng Claude đang mở. Mục nào cloud nhận làm thì ghi vào Sổ yêu cầu để lịch không làm trùng.
- Trên cloud thì cắt nhánh mới từ `main`. Nhánh `viec/cloud` chỉ còn để tham khảo.

## 2. Trên cloud làm được gì
Được: đọc, sửa mã, chạy bài kiểm từng phần, commit, đẩy nhánh, mở pull request.

Không được:
- **Không tự đổi máy chủ.** Cloud không có khóa vào máy chủ, đừng tìm cách vòng qua. Bản lên trang chính bằng phần tự lấy bản trên máy chủ (`ban-cat/tu-len/DOC.md`), hoặc bằng `len.cmd` ở máy của chủ dự án.
- **Gộp vào `main`:** chủ dự án cho phép ngày 29/12/2026, chỉ khi phần tự lấy bản đã cài trên máy chủ, việc đã được duyệt, GitHub kiểm đạt mọi phần trên đúng mã đó, và không phiên nào đang đưa bản lên. Không `push --force`. Bản đổi giá, lương, quyền, khai báo dự án, xóa dữ liệu, mở cổng ra ngoài thì hỏi riêng.
- Không có dữ liệu thật, mật khẩu, khóa POS Cake, Facebook, Claude. Đừng hỏi xin, đừng ghi vào kho.
- Không chạy được: `ban-cat/xem-man.py`, `ban-cat/ra-soat/*`, `huong-dan/cong-cu/may_mau.py`, `chup.mjs`. Chúng cần thư mục dữ liệu mẫu chỉ có trên máy của chủ dự án.

Lõi (An Cung, Msmile) và Trung tâm đã chạy đạt trên Linux ngày 28/12, phải theo giờ Việt Nam: dùng `ban-cat/kiem_linux.py`, nó tự đặt giờ và in rõ bộ nào không chạy. GitHub cũng chạy đúng tệp này mỗi lần đẩy nhánh. Bài kiểm nào hỏng vì khác hệ điều hành thì ghi vào `BO_QUA` ở tệp đó kèm lý do, đừng sửa mã cho qua.

## 3. Cách làm
1. Cắt nhánh `viec/<tên-việc>` từ `main`. Xong việc thì đẩy nhánh, báo tên nhánh cho phiên trên máy của chủ dự án.
2. Cần Python 3.14 (máy chủ chạy 3.14.4) và Node để chạy phép kiểm giao diện. Không cài thư viện nào khác.
3. Chạy bài kiểm liên quan, không cần chạy hết:
   - `python -X utf8 -B loi/kiem_tra.py lop`
   - `KIEM_DU_AN=<ma> python -X utf8 -B loi/kiem_tra.py [nhóm]`
   - `python -X utf8 -B trung_tam/kiem/<tên>_kiem.py`
   - `python -X utf8 -B trung_tam/kiem_tra.py`
   - Nhiều bộ một lúc: `python3 -X utf8 -B ban-cat/kiem_linux.py trung-tam --chi trao_doi,ns_luong`
   - `python -X utf8 -B huong-dan/dung.py soat`, rồi sửa bài được nhắc
4. Phép kiểm mới phải hỏng với mã cũ. Thử ngược một lần trước khi tin.
5. Commit, đẩy nhánh lên GitHub. Có đổi chữ trên nút, ô lọc thì ghi rõ trong lời commit: ô chọn trên điện thoại chỉ rộng nửa màn, chữ dài quá 16 ký tự là bị cắt, phải đo lại trên máy của chủ dự án.
6. Về máy của chủ dự án: trong `crm-hai-phong` chạy `git fetch`, mở thư mục việc từ nhánh đó, chạy `viec.py gop`, thử tấn công, bảo mật, mở mọi màn, rồi `viec.py len`.

## 4. Việc còn lại, xếp theo ưu tiên
**Chờ chủ dự án**
- Cho tải bảng địa chỉ mạng theo nước của APNIC (tệp `delegated-apnic-latest`, khoảng 4 MB). Có rồi thì chạy `ban-cat/dai-viet-nam.py`. Chưa có thì phần nhận biết truy cập nước ngoài chưa chạy. Mức mặc định chỉ ghi lại, chủ dự án tự bật mức chặn.
- Có cho khách ở cổng đối tác thấy hạn gốc khi Hải Phong lùi hạn không.
- Các mức tự đặt chưa chốt: cổng đối tác, Phòng Media, mục tiêu, dự án Dịch vụ.

**Làm được ngay trên cloud**
- Dự án Dịch vụ: ngày làm việc trừ ngày lễ; nút lấy lại yêu cầu bỏ nhầm; đúng hạn ở Đội ngũ tính theo hạn gốc; hỏi lý do khi dời hạn hàng loạt; nút "đã biết" ở Điểm mù.
- `mau_dich_vu.tao` chạy lần hai có thể lỗi trùng khóa `dv_nl`.
- Cổng đối tác: báo cho khách khi có việc mới.
- Mục tiêu: màn tính ngược, chọn bộ chỉ số từng dự án, nhập mốc tháng, chia nhiều người một lần.
- Phòng Media: chuông cho người duyệt, làm cả loạt, lấy kiến thức từ Bộ não. Máy chủ không dựng video, chi tiền phải có người duyệt.
- `loi/kiem_tra.py` còn gõ cứng `milestone=45`.
- Màn Sức khỏe trên điện thoại rất dài; Roadmap trên điện thoại chỉ có một kiểu xem.

**Chỉ làm được trên máy của chủ dự án**
- Đọc RAM máy chủ của ngày 29/12 để kết luận việc giảm RAM.
- Đo lại tốc độ với 1 triệu đơn, thử `len.cmd --thu`.

## 5. Điều chủ dự án muốn
- Gọn, ít cuộn, ít điểm chạm, khoảng cách nhỏ, nhất là trên điện thoại. Không có vùng trống lớn. Bảng nào cũng phân trang ở trên đầu.
- Làm tiếp trên phần đã có, một bộ mã chung. Tự tìm điểm mù và lỗi nhỏ trước khi báo xong, mở màn ở từng dự án.
- Nói thẳng chỗ chưa làm, chưa thử. Trả lời về tối ưu phải có số.
- Màn nào có số điện thoại cần gọi thì có nhãn nhà mạng. Không dùng chữ "Hồi quy", gọi là "Chăm lại khách hàng".
- Không nói "xong" khi chưa lên trang chính.

## 6. Không tự làm
- Giá, lương, quyền, dữ liệu thật: chỉ đổi khi chủ dự án đồng ý.
- Không bật cổng đối tác, không bật mức chặn truy cập, không tạo tài khoản hay khóa thật.
- Không đưa tên khách, số điện thoại, mật khẩu, khóa, tệp Excel, nội dung hợp đồng vào kho.
- Không `push --force`, không `reset --hard`, không đẩy thẳng vào `main`.
