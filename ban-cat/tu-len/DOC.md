# Máy chủ tự lấy bản mới, không cần máy cá nhân

Chủ dự án yêu cầu ngày 28/12/2026. **Đã cài lên máy chủ thật ngày 29/12/2026, 01:25.** Tệp cài để ở `/root/cai-tu-len` trên máy chủ.

## Đường đi của một bản
1. Mã vào `main` trên GitHub, kèm `BAN-TIEP.md`: dòng đầu `# 3.82: tóm tắt`, một dòng `Cần hỏi: không` (hoặc nói phải hỏi vì gì), sau đó đủ bốn phần như `LICH-SU-GOLIVE.md`.
2. GitHub chạy bộ kiểm và thử tấn công (`.github/workflows/kiem.yml`). Đẩy riêng mỗi tệp `.md` thì GitHub không chạy, nên `BAN-TIEP.md` phải vào `main` cùng lượt với mã. Mọi phần đạt, kể cả thử tấn công, thì `ghi_so.py` ghi kết quả vào `refs/kiem/<mã>`. Nhánh việc đạt đủ cũng được ghi, nên khi đúng mã đó vào `main` thì GitHub không kiểm lần hai. Có sổ mà chưa nằm trong `main` thì máy chủ không mời duyệt.
3. Máy chủ xem GitHub 3 phút một lần bằng khóa chỉ đọc (`tu_len.py xem`). Bản đủ điều kiện thì hiện ở Sức khỏe hệ thống, thẻ Lịch sử Golive.
4. Người duyệt bấm Duyệt đưa lên và nhập mật khẩu. CRM ghi một tệp yêu cầu, `tu_len.py lam` kiểm lại từ đầu, đóng gói, chạy `len.sh`. Hỏng thì tự về bản cũ.

## Tự đưa lên, khỏi duyệt từng bản
Chủ dự án yêu cầu ngày 29/12/2026. Mặc định tắt. Người duyệt bật bằng nút Bật tự đưa lên ở thẻ Lịch sử Golive, có nhập mật khẩu; công tắc là tệp `tu-dong` chỉ root ghi được.
- Đang bật thì lượt xem 3 phút một lần gặp bản đủ mọi điều kiện sẽ đưa lên luôn, cùng đường với bấm duyệt.
- Vẫn chờ bấm duyệt khi: ghi chú của bất kỳ bản nào chưa lên thiếu dòng `Cần hỏi: không`; mã đụng tệp trong bảng `HOI` của `tl_chung.py` (quyền, đăng nhập, lương, gói bán, bảo mật, khóa kết nối, sao lưu, tiền quảng cáo). Đổi giá nằm rải nhiều tệp nên máy không tự nhận ra hết: người viết ghi chú phải khai.
- Mức Tự lên tất cả (chủ dự án yêu cầu ngày 29/12/2026, tệp `tu-dong` có chữ `het` ở cuối): bỏ qua bảng `HOI`. Ghi chú có `Cần hỏi: <lý do>` hoặc thiếu dòng đó thì vẫn chờ. Người viết ghi chú phải khai thật: việc chủ dự án chưa quyết về giá, lương, quyền, ghi vào đơn thật, tiền quảng cáo thì không được ghi `không`. Muốn có mức này phải chạy lại `cai.sh` trên máy chủ.
- Bản lên hỏng một lần thì không tự thử lại. Bấm Quay lại bản trước thì tự tắt phần này.
- Lên xong, CRM nhắn quản lý. Lên hỏng hoặc có bản phải duyệt thì nhắn người duyệt (`len_ban.soi`).
- Ai ghi được vào `main` là đưa được mã lên máy thật: tài khoản GitHub phải bật đăng nhập hai lớp, giữ ít người có quyền ghi.

## Bản nào không được lên
Không nằm trong `main`; chưa kiểm đạt; chưa đủ 79 phép thử tấn công hoặc có phép hỏng; thiếu phần đang chạy thật; đổi `du_an.json`, `kich_ban.json`; có liên kết tệp; ghi chú thiếu; trùng số bản. Các điều kiện ở `kiem_ban` trong `tl_chung.py`. Không có cờ bỏ qua.

## Ranh giới an toàn
- CRM chỉ ghi được yêu cầu. Ai chiếm được CRM cũng chỉ đưa lên được bản đã nằm trong `main` và đã kiểm đạt.
- Chương trình chạy quyền root chỉ dùng bản đã cài ở `/usr/local/lib/crm-tu-len`, không lấy từ mã vừa tải. Vì vậy sửa `len.sh`, `quay-lai.sh`, `sao-luu-crm` hay thư mục này thì phải cài lại bằng `cai.sh`, bản mới tự nó không đổi được các tệp đó.
- Mã trong kho chỉ được chạy bằng quyền `crm`, riêng lúc dựng trang hướng dẫn là quyền `nobody`.
- Khóa đọc kho sinh ngay trên máy chủ, chỉ phần công khai được đưa ra ngoài.

## Cài một lần (cần chủ dự án đồng ý)
Chép vào một thư mục trên máy chủ: `cai.sh`, `tu_len.py`, `tl_chung.py`, `len.sh`, `quay-lai.sh`, `sao-luu/sao-luu-crm`. Chạy `bash cai.sh thangtq92/crm-hai-phong`. Lần đầu lệnh in ra khóa công khai: dán vào GitHub, Settings, Deploy keys, không tích Allow write access, rồi chạy lại. Cài xong bản CRM đang chạy vẫn giữ nguyên.

## Còn thiếu trước khi bỏ được máy
- Mở mọi màn bằng trình duyệt (`xem-man.py`) chưa chạy trên GitHub, máy chủ không đòi bước này. Bộ thử tấn công đã chạy được bằng dữ liệu bịa (`ban-cat/ra-soat/chay-linux.sh`).
- Bản có đổi khai báo dự án vẫn phải làm bằng `len.cmd --cau-hinh`.
- Ai gộp vào `main`: chủ dự án quyết. Phiên cloud phải được chủ dự án cho phép gộp thì mới có bản để lên.
- Lịch sử Golive do máy chủ ghi. Đường cũ (`len.cmd`, `viec.py len`) chép đè tệp trên máy cá nhân lên: đã cài phần này thì chỉ dùng đường cũ khi GitHub hỏng. Từ 29/12/2026 hai lệnh đó tự lấy lịch sử trên máy chủ làm gốc trước khi ghi, hai bên lệch nhau thì dừng.
- Chuyển các lịch tự chạy trên máy cá nhân.

## Kiểm
- `python3 -X utf8 -B trung_tam/kiem/tu_len_kiem.py`: phần trên máy chủ, kho và `len.sh` giả.
- `python3 -X utf8 -B trung_tam/kiem/len_ban_kiem.py`: phần duyệt trong CRM.
- Ngày 28/12/2026 đã chạy trọn một vòng lên và quay lại với CRM thật, `len.sh` thật trong máy cloud (lệnh dịch vụ giả, dữ liệu trống). Chưa thử `cai.sh` và chưa thử trên máy chủ thật.
