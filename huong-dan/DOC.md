# Tài liệu hướng dẫn CRM

Trang tĩnh, tách hẳn khỏi CRM: không gọi máy chủ, không cần đăng nhập, chép cả thư mục `ra/cong-khai` lên đâu cũng chạy. Bài viết theo việc kinh doanh cần giải quyết, không theo tên màn.

## Khi sửa phần mềm

1. `python -X utf8 -B huong-dan/dung.py soat` liệt kê bài dựa vào tệp vừa đổi. Lệnh `viec.py xem` và `viec.py len` cũng tự in danh sách này.
2. Mở từng bài, đối chiếu với màn thật, sửa chỗ không còn đúng. Tính năng mới mà chưa bài nào nói tới thì viết thêm hoặc mở bài `tt: nhap`.
3. `python -X utf8 -B huong-dan/dung.py xong <bài...>` ghi nhận đã soát. Chỉ chạy sau khi đã đọc lại bài, đừng dùng để tắt lời nhắc.
4. Commit cùng đợt với phần mềm.

## Phần tự khớp với phần mềm

- `{{loi/crm/khach_cu.py:MOI_NGAY}}` lấy số từ mã. Đừng gõ tay số nào đã có trong mã. Lấy một mục: `TEN[cho]`, `HAY_HOAN[1]`.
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

## Mục lục

`muc-luc.json` xếp ba tầng: nhóm lớn (Bán hàng, Giao hàng…), chương, bài. Số chương, số bài (2, 2.1) do lệnh dựng tự đánh theo thứ tự trong tệp, đừng gõ tay vào tên bài. Bài đang soạn đặt cuối chương để khi công khai không làm bài khác đổi số. Trong bài khác thì nhắc bằng tên bài, không nhắc bằng số.

## Hai bản

- `bai/chung` là phần lõi, dùng cho mọi dự án, ra bản công khai.
- `bai/<dự án>` là phần riêng, chỉ ra bản nội bộ.

Bản công khai bị chặn khi có địa chỉ máy chủ, tên miền, email, đường dẫn, mật khẩu, số điện thoại không phải số mẫu. Số mẫu chỉ dùng `0900000 1xx`, tên mẫu là chị Lan.

## Mở công khai

Chưa mở. Phải được người dùng đồng ý tên miền phụ trước. Khi đó điền `dia_chi` trong `muc-luc.json`: trang tự bỏ dòng chặn máy tìm kiếm và sinh `sitemap.xml`.
