---
name: kiem-truoc-khi-day
description: Dùng ngay trước mỗi lần đẩy mã lên GitHub, hoặc khi Actions báo đỏ. Chạy các bài liên quan tới phần vừa sửa và các bài hay hỏng ngay trong phiên, sửa xong mới đẩy, để GitHub ít báo hỏng. Không thay dấu đạt của GitHub.
---

# Kiểm trước khi đẩy

Mục tiêu: lỗi dễ thấy thì sửa ngay trong phiên, không bắt GitHub chạy gần mười phút mới báo.

## Trước khi đẩy
1. Lấy bản mới: `git fetch origin main`, `git merge origin/main`.
2. Chạy `python3 -X utf8 -B ban-cat/kiem_truoc.py`, thường 1 tới 4 phút. Lệnh tự xem tệp nào đã sửa rồi chọn bài. Sửa quyền, đường mở, chỗ nhận tệp thì thêm `--tan-cong`.
3. Báo hỏng thì tìm nguyên nhân, sửa mã, chạy lại. Lệnh nhắc "phần dùng chung" thì chạy thêm phần tương ứng của `ban-cat/kiem_linux.py`.
4. Thấy "ĐẨY ĐƯỢC" mới đẩy. Gom nhiều sửa nhỏ vào một lần đẩy. Đẩy phần làm dở để giữ chỗ thì thêm `[skip ci]` vào lời ghi.
5. Lần đẩy cuối trước khi gộp có `[tan-cong]`, không có `[skip ci]`.

## Khi GitHub báo đỏ
| Thấy gì | Làm gì |
|---|---|
| Có dòng HỎNG hoặc SAI | Lỗi thật cho tới khi chứng minh ngược lại. Chạy riêng đúng bài đó ở phiên, sửa mã. Bài đó chưa có trong `HAY_HONG_TT`, `HAY_HONG_LOI` của `kiem_truoc.py` thì thêm vào |
| Quá giờ, không có dòng HỎNG, bài đó ở phiên đạt | Chạy lại phần hỏng đúng một lần. Ghi vào Sổ yêu cầu: bài nào, lần thứ mấy |
| Quá giờ lần thứ hai ở cùng một chỗ | Thôi chạy lại. Đây là chỗ chậm thật, mở việc sửa nguyên nhân |
| GitHub không chạy, hết phút, đang sự cố | Báo chủ dự án. Đường dự phòng là `len.cmd` trên máy của chủ dự án, chạy trọn bộ ở đó |

## Không được
- Tự ghi dấu `refs/kiem/...`, hay báo "đã đạt" khi mới chạy lệnh này. Người viết mã không tự đóng dấu cho mã của mình.
- Sửa, bỏ, nới bài kiểm cho qua. Bài kiểm sai thật thì sửa ở lần commit riêng, nói rõ vì sao.
- Chạy lại GitHub nhiều lần cho tới khi may mắn đạt.

## Ai làm
| Vai | Phần việc |
|---|---|
| `lap-trinh-may`, `lap-trinh-man` | Chạy lệnh ở bước 2 trên nhánh của mình, đạt mới giao mã |
| `pho-xay-dung` | Ghép các nhánh xong thì chạy lại lệnh ở bước 2, đạt mới chuyển sang soát |
| `kiem-thu` | Sau khi ghép: chạy lại từ đầu, thêm các phần của `kiem_linux.py` liên quan. Không nhận kết quả do người viết mã báo |
| `bao-mat` | Việc đụng quyền, đường mở, nhận tệp: chạy với `--tan-cong` |
| `dua-len` | Đọc kết quả GitHub, xử lý theo bảng báo đỏ, theo dõi bài quá giờ lặp lại |
| Trưởng dự án | Người duy nhất đẩy nhánh đã ghép và gộp, khi `kiem-thu` đạt và GitHub đã đóng dấu |
