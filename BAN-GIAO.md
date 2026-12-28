# Bàn giao để làm tiếp trên cloud

Viết 28/12/2026, 21:05. Đọc tệp này trước, rồi `CLAUDE.md`. Trả lời chủ dự án bằng tiếng Việt, ngắn, dễ hiểu.

## 1. Đang ở đâu
- Trang chính đang chạy bản **3.79** (mã `2afbdf25`).
- `main` (`a2ee07d3`) đã có đủ hai phần của bản **3.80**, trọn bộ kiểm đạt lúc 21:04:
  - Đơn hàng: hàng lọc gọn hơn, mã SP nằm trong Thêm lọc, chữ "Mọi" đổi thành "Tất cả".
  - Chat: trang mở từ trước lúc lên bản mới thì không nạp phần Chat bản mới mà tự mở lại; lỗi do trang cũ không ghi Sổ lỗi. Kiểm ở `trung_tam/kiem/noi_lai_kiem.py`.
- 3.80 được đưa lên từ máy của chủ dự án. Muốn biết đã lên chưa thì xem dòng "Lên 3.80" trong lịch sử của `main` hoặc `LICH-SU-GOLIVE.md`.
- Nhánh này, `viec/cloud`, bằng `main` cộng thêm tệp bàn giao. Trên cloud thì bắt đầu từ đây.

## 2. Trên cloud làm được gì
Được: đọc, sửa mã, chạy bài kiểm từng phần, commit, đẩy nhánh, mở pull request.

Không được:
- **Không gộp vào `main`, không đưa lên trang chính.** Bộ gộp (`ban-cat/viec.py`, `chot.py`, `chay_kiem.py`) chỉ chạy trên Windows, và cloud không có khóa vào máy chủ. Đừng tìm cách vòng qua.
- Không có dữ liệu thật, mật khẩu, khóa POS Cake, Facebook, Claude. Đừng hỏi xin, đừng ghi vào kho.
- Không chạy được: `ban-cat/xem-man.py`, `ban-cat/ra-soat/*`, `huong-dan/cong-cu/may_mau.py`, `chup.mjs`. Chúng cần thư mục dữ liệu mẫu chỉ có trên máy của chủ dự án.

Lõi (An Cung, Msmile) và Trung tâm đã chạy đạt trên Linux ngày 28/12, phải theo giờ Việt Nam: dùng `ban-cat/kiem_linux.py`, nó tự đặt giờ và in rõ bộ nào không chạy. GitHub cũng chạy đúng tệp này mỗi lần đẩy nhánh. Bài kiểm nào hỏng vì khác hệ điều hành thì ghi vào `BO_QUA` ở tệp đó kèm lý do, đừng sửa mã cho qua.

## 3. Cách làm
1. Cắt nhánh `viec/<tên-việc>` từ `viec/cloud`. Khi `main` có bản mới hơn thì ghép `main` vào trước.
2. Cần Python 3.14 (máy chủ chạy 3.14.4) và Node để chạy phép kiểm giao diện. Không cài thư viện nào khác.
3. Chạy bài kiểm liên quan, không cần chạy hết:
   - `python -X utf8 -B loi/kiem_tra.py lop`
   - `KIEM_DU_AN=<ma> python -X utf8 -B loi/kiem_tra.py [nhóm]`
   - `python -X utf8 -B trung_tam/kiem/<tên>_kiem.py`
   - `python -X utf8 -B trung_tam/kiem_tra.py`
   - Nhiều bộ một lúc: `python3 -X utf8 -B ban-cat/kiem_linux.py trung-tam --chi trao_doi,ns_luong`
   - `python -X utf8 -B huong-dan/dung.py soat`, rồi sửa bài được nhắc
4. Phép kiểm mới phải hỏng với mã cũ. Thử ngược một lần trước khi tin.
5. Commit, đẩy nhánh lên GitHub.
6. Về máy của chủ dự án: trong `crm-hai-phong` chạy `git fetch`, mở thư mục việc từ nhánh đó, chạy `viec.py gop`, thử tấn công, bảo mật, mở mọi màn, rồi `viec.py len`.

## 4. Việc còn lại, xếp theo ưu tiên
**Chờ chủ dự án**
- Cho tải bảng địa chỉ mạng theo nước của APNIC (tệp `delegated-apnic-latest`, khoảng 4 MB). Có rồi thì chạy `ban-cat/dai-viet-nam.py`. Chưa có thì phần nhận biết truy cập nước ngoài chưa chạy. Mức mặc định chỉ ghi lại, chủ dự án tự bật mức chặn.
- Có cho khách ở cổng đối tác thấy hạn gốc khi Hải Phong lùi hạn không.
- Các mức tự đặt chưa chốt: cổng đối tác, Phòng Media, mục tiêu, dự án Dịch vụ.

**Làm được ngay trên cloud**
- Dự án Dịch vụ: ngày làm việc trừ ngày lễ; nút lấy lại yêu cầu bỏ nhầm; đúng hạn ở Đội ngũ tính theo hạn gốc; hỏi lý do khi dời hạn hàng loạt; nút "đã biết" ở Điểm mù.
- `mau_dich_vu.tao` chạy lần hai có thể lỗi trùng khóa `dv_nl`.
- Cổng đối tác: tiêu đề sai khi cổng tắt mà mở link; báo cho khách khi có việc mới.
- Mục tiêu: màn tính ngược, chọn bộ chỉ số từng dự án, nhập mốc tháng, chia nhiều người một lần.
- Phòng Media: chuông cho người duyệt, làm cả loạt, lấy kiến thức từ Bộ não. Máy chủ không dựng video, chi tiền phải có người duyệt.
- Các màn khác còn dùng chữ "Mọi" ở ô lọc, màn Đơn hàng đã đổi thành "Tất cả".
- `loi/web/js/viec.js:335`: mọi lỗi 409 khi ghi kết quả gọi đang bị coi là "đã có người xử lý".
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
