# Tài liệu hướng dẫn CRM

Trang tĩnh, chép cả thư mục `ra/cong-khai` lên đâu cũng chạy. Trong CRM thì mở ở `/huong-dan/`, mỗi màn có nút Hướng dẫn mở đúng bài. Bài viết theo việc kinh doanh cần giải quyết, không theo tên màn.

## Khi sửa phần mềm

1. `python -X utf8 -B huong-dan/dung.py soat` liệt kê bài dựa vào tệp vừa đổi. Lệnh `viec.py xem` và `viec.py len` cũng tự in danh sách này. Lệnh này còn in mục Cập nhật của các bản Golive chưa đối chiếu: tính năng nào người dùng nhìn thấy mà chưa có bài thì viết thêm, xong chạy `dung.py den <số bản>`.
2. Mở từng bài, đối chiếu với màn thật, sửa chỗ không còn đúng. Tính năng mới mà chưa bài nào nói tới thì viết thêm hoặc mở bài `tt: nhap`.
3. `python -X utf8 -B huong-dan/dung.py xong <bài...>` ghi nhận đã soát. Chỉ chạy sau khi đã đọc lại bài, đừng dùng để tắt lời nhắc.
4. Commit cùng đợt với phần mềm.

## Phần tự khớp với phần mềm

- `{{loi/crm/khach_cu.py:MOI_NGAY}}` lấy số từ mã. Đừng gõ tay số nào đã có trong mã. Lấy một mục: `TEN[cho]`, `HAY_HOAN[1]`.
- `{{quyen:ban-hang:quyen}}` chèn cả bảng quyền tính từ phần mềm (`bang_quyen.py`). Loại: `ban-hang`, `quang-cao`, `dich-vu`, `he-thong`. Đừng gõ tay bảng vai trò nào có quyền gì.
- `[[Lưu kết quả]]` là tên nút, ô, mục trên màn. Chữ này phải có thật trong một tệp bài đã khai, không thì lệnh dựng báo lỗi.
- `man:` phải là màn có thật.

Máy chỉ bắt được số và tên. Câu tả cách phần mềm chạy vẫn phải người đọc lại.

## Một bài

```
---
ten: tên bài
hoi: câu hỏi của người làm kinh doanh
tom: câu trả lời trong một, hai câu
ai: sale, cskh, truong_nhom, quanly, giam_doc, marketing, moi_nguoi
man: mã màn, cách nhau dấu phẩy (bỏ trống được)
tep: mọi tệp mã quyết định điều bài nói
tiep: bài nên đọc tiếp
tt: nhap (chỉ khi đang soạn, bài sẽ không ra bản công khai)
---
```

Thân bài: `##`, `###`, danh sách `-` hoặc `1.`, bảng `|`, `**đậm**`, `[chữ](ma-bai)`. Khung: `:::luong` (mỗi dòng `Tên | giải thích`), `:::vi-du`, `:::luu-y`, `:::do`, `:::quan-ly`, đóng bằng `:::`. Tên tệp là địa chỉ trang, đã công khai thì đừng đổi.

Bài hướng dẫn nào cũng cần ít nhất một ảnh màn hình có số và các bước theo đúng thứ tự làm.

## Ảnh màn hình có số

```
:::hinh don-len-khach Chọn khách bên trái, chọn hàng bên phải
tim | Gõ số điện thoại hoặc tên | Khách đã có thì hiện ngay để chọn.
them | [[Thêm khách mới]] | Khách chưa có thì thêm ngay trên đơn.
:::
```

Dòng đầu: mã ảnh rồi tên ảnh. Mỗi dòng: mã điểm, tên, giải thích một câu. Số tự đánh theo thứ tự dòng, 3 đến 6 điểm một ảnh.

Khi đọc, rê chuột, chạm hoặc bấm Tab tới một mục thì khung sáng trượt tới số đó trên ảnh; rê hoặc chạm vào số thì mục đó sáng lên. Bấm chỗ khác trên ảnh để phóng to. Mọi bài tự có, không phải khai gì. Ảnh chụp lại bằng `chup.mjs` có thêm `khung` (vị trí, khổ của từng điểm) nên khung sáng ôm đúng khối; ảnh chụp trước đó thì là vòng sáng tròn quanh số.

1. Mở CRM mẫu, chạy nền: `python -X utf8 -B huong-dan/cong-cu/may_mau.py 8871 <thư mục trong scratchpad>`. Dữ liệu bịa, đã đổi hết tên dự án, tên hàng, giá; ngày tự dời về hôm nay. Dự án mẫu ở `/an-cung/`, dự án mẫu 2 (quảng cáo, hoàn hàng, khai thác khách) ở `/msmile/`, quản trị ở `/admin`. Màn nào trống thì thêm dữ liệu bịa bằng tệp `cong-cu/gieo/<tên>.py` có hàm `gieo(du_lieu)`.
2. Khai ảnh ở `anh/kich-ban/<tên>.json`: `ten`, `vai` (quantri, mau-tn trưởng nhóm, mau-gd giám đốc, mau-a mau-b nhân viên), `trang`, `may` (pc, dt), `buoc` (lệnh bấm: `await bam('chữ trên nút')`, `await go('ô', 'chữ')`), `cat` (cắt đúng một khối), `diem` (mã điểm: css hoặc chữ trên màn).
3. `CONG=8871 node huong-dan/cong-cu/chup.mjs <tên kịch bản>`. Ảnh nào còn tên dự án, tên hàng, số điện thoại thật thì không lưu. Mở ảnh xem lại bằng mắt trước khi dùng.

Ảnh ở kịch bản `nd.json` chỉ có ở bản của công ty thuê: mở `chay.py` với `HP_KHACH`, `HP_GOI` và thư mục dữ liệu trống, kích hoạt xong thì chụp ngay, chưa thêm gì.

Ảnh chụp màn nhân sự (chấm công, lương) cần đặt `HP_NS_KIEM=1` trước khi mở máy mẫu, để giờ chấm công đổi được. Khối nằm thấp thì tăng `cao` cho cả khối lọt vào màn, đừng cuộn trang: cuộn làm số đánh lệch chỗ. Màn tự hỏi số liên tục (phòng điều hành) thì chặn `window.fetch` trước khi che tên.

Phần mềm đổi giao diện thì chạy lại bước 3, số tự về đúng chỗ; điểm nào không còn thì lệnh báo tên điểm đó.

## Nút Hướng dẫn trên từng màn

Mục `man` trong `muc-luc.json` ghi màn nào mở bài nào: `"don": "don-dang-o-dau"`. Màn có tab ghi thêm sau dấu chấm: `"cai-dat.quy-trinh"`. Trỏ thẳng vào một phần của bài: `"ma-bai#ma-phan"`. Hộp thoại có bài riêng thì khai `huongDan: 'don.len'` lúc gọi `App.modal`. Thêm màn mới mà chưa nối thì lệnh `soat` nhắc.

## Mục lục

`muc-luc.json` xếp ba tầng: nhóm lớn (Bán hàng, Giao hàng…), chương, bài. Số chương, số bài (2, 2.1) do lệnh dựng tự đánh theo thứ tự trong tệp, đừng gõ tay vào tên bài. Bài đang soạn đặt cuối chương để khi công khai không làm bài khác đổi số. Trong bài khác thì nhắc bằng tên bài, không nhắc bằng số.

## Ba bản

- `bai/chung` là phần lõi, dùng cho mọi dự án, ra bản công khai.
- `bai/<dự án>` là phần riêng, chỉ ra bản nội bộ. Tính năng chỉ vài dự án có vẫn viết ở `bai/chung`, không nêu tên dự án.
- `ra/trong-crm` là bản công khai thêm nút Về CRM, đóng vào gói và mở ở `/huong-dan/`, phải đăng nhập mới xem được (`trung_tam/huong_dan.py`).

Bản công khai bị chặn khi có địa chỉ máy chủ, tên miền, email, đường dẫn, mật khẩu, số điện thoại không phải số mẫu. Số mẫu chỉ dùng `0900000 1xx`, tên mẫu là chị Lan.

## Ai đọc được bài nào

Trong CRM, máy chủ cắt theo người đang đăng nhập (`trung_tam/huong_dan_quyen.py`). Áp cho mục lục, bài, ô tìm, ảnh, nút Hướng dẫn, thẻ link trong chat và Trợ lý hỏi cách dùng. Bản công khai và bản nội bộ không cắt.

- `ai: moi_nguoi` hoặc không khai `man`: phần lõi, ai cũng đọc.
- Còn lại: mở được ít nhất một màn của bài, ở bất kỳ dự án nào đang vào được. Màn của bài gồm mục `man:` và các màn có nút Hướng dẫn mở bài đó. Quyền của từng màn lấy từ `App.page(..., quyen)`, nên phải viết danh sách thẳng.
- Bài vận hành ở `CHI_CHU` trong `dung.py`: chỉ Chủ hệ thống.
- Công ty thuê: bài mà mọi màn đều ngoài gói hoặc thuộc đơn vị vận hành thì ẩn.

Đổi quyền thì bài đổi theo sau tối đa hơn một phút.

## Mở công khai

Chưa mở. Phải được người dùng đồng ý tên miền phụ trước. Khi đó điền `dia_chi` trong `muc-luc.json`: trang tự bỏ dòng chặn máy tìm kiếm và sinh `sitemap.xml`.
