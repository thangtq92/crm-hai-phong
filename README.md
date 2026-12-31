# CRM Hải Phong

Phần mềm quản lý bán hàng, chăm khách, nhân sự và dự án. Viết bằng Python thư viện chuẩn, SQLite và JavaScript thuần: không cài thêm gì, không có bước build.

Trang này dành cho người mới vào code. Đọc hết khoảng 5 phút.

> **Kho đang để công khai, ai cũng đọc được.** Không đưa vào đây khóa, mật khẩu, tên hay số điện thoại khách, tệp Excel, địa chỉ máy chủ. Lỡ đẩy khóa lên thì báo chủ dự án ngay để hủy khóa đó, xóa dòng là chưa đủ.

## Bắt đầu lần đầu
1. Gửi tên tài khoản GitHub cho chủ dự án để được mời vào kho với quyền ghi. Bật đăng nhập hai lớp cho GitHub.
2. Xin **mã người làm**, hai chữ cái. Đang có `qt` (chủ dự án), `lc` (tài khoản thứ hai) và `th` (tài khoản thứ ba). Mã này đứng đầu tên nhánh để biết việc của ai.
3. Vào [claude.ai/code](https://claude.ai/code), nối GitHub, chọn kho này, mở phiên mới.
4. Dán câu mở đầu ở mục dưới, đổi `lc` thành mã của bạn.

### Câu mở đầu mỗi phiên
```text
Tôi là người làm mã lc. Đọc README.md, CLAUDE.md và mục Hai tài khoản trong CACH-LAM-VIEC.md.
Chạy ban-cat/ai_lam.py xem ai đang làm gì, rồi tóm tắt cho tôi trước khi sửa gì.
Việc hôm nay: <mô tả việc, mã YC nếu có>.
```

## Một việc đi từ đầu tới cuối

| Bước | Bạn nói với Claude | Lệnh Claude chạy |
|---|---|---|
| 1. Xem ai đang làm gì | "Xem có ai đang sửa phần này không" | `python3 -X utf8 -B ban-cat/ai_lam.py <tệp sẽ sửa>` |
| 2. Nhận việc | "Nhận việc này, mở nhánh và đẩy lên" | `git fetch origin main`<br>`git switch -c viec/lc-<tên-việc> origin/main`<br>`git push -u origin HEAD` |
| 3. Làm | "Làm đi, xong phần nào đẩy phần đó" | `git commit`, `git push` |
| 4. Kiểm | "Lấy main mới nhất, chạy kiểm liên quan" | `git fetch origin main`<br>`git merge origin/main`<br>bài kiểm ở mục dưới |
| 5. Gộp | "Tới lượt mình thì gộp" | theo mục Xếp lượt lên Golive trong `CACH-LAM-VIEC.md` |

Tên việc viết thường, không dấu, nối bằng gạch ngang, ví dụ `viec/lc-loc-don-hang`. Mỗi nhánh một việc, cố gộp trong một hai ngày. Nhánh để lâu thì càng khó ghép.

Việc cần nhiều người cùng làm thì gõ `/doi-ky-thuat <việc>`: Claude tự chia cho đội 12 agent, việc nhỏ thì tự làm.

## Việc nào được làm ngay

| Việc | Ai quyết |
|---|---|
| Sửa lỗi nhỏ, chữ trên màn, bài hướng dẫn, thêm bài kiểm | Tự làm |
| Việc có mã `YC-<số>` đã duyệt trong Sổ yêu cầu | Làm được, ghi mã vào sổ |
| Sửa phần lõi: `loi/`, `trung_tam/`, dữ liệu, quyền, cách tính tiền | Chủ dự án duyệt trước |
| Giá, lương, xóa dữ liệu, tiền quảng cáo, mở ra ngoài | Chủ dự án duyệt riêng từng lần |

Không rõ thuộc dòng nào thì hỏi chủ dự án.

## Mã nằm ở đâu

| Thư mục | Có gì |
|---|---|
| `loi/` | Phần chung cho mọi dự án: khách, đơn, kho, báo cáo. Không có tên dự án trong này |
| `du_an/<mã>/` | Phần riêng của từng dự án |
| `trung_tam/` | Đăng nhập, quản trị, nhân sự, chat nội bộ, Sổ yêu cầu |
| `huong-dan/` | Bài hướng dẫn cho người dùng CRM |
| `ban-cat/` | Công cụ mở việc, kiểm, đưa lên |

Trong `loi/crm/` và `trung_tam/`: tệp `api_*.py` nhận yêu cầu từ màn hình, tệp khác giữ phép tính và câu truy vấn. Giao diện nằm ở `web/`. Tìm nhanh theo nghiệp vụ: `python3 -X utf8 -B ban-cat/tim_ma.py ty le hoan`.

## Chạy bài kiểm

Trước mỗi lần đẩy, chạy lệnh này trên cloud hoặc Linux. Nó tự chọn bài theo phần bạn vừa sửa, báo ĐẨY ĐƯỢC thì hãy đẩy:

```bash
python3 -X utf8 -B ban-cat/kiem_truoc.py
```

Muốn chạy từng phần thì dùng các lệnh dưới đây.

Trên cloud hoặc Linux, đặt giờ Việt Nam trước, nếu không vài bài báo hỏng oan:

```bash
export TZ=Asia/Ho_Chi_Minh PYTHONUTF8=1
```

Một nhóm của phần lõi, theo dự án:

```bash
KIEM_DU_AN=an-cung python3 -X utf8 -B loi/kiem_tra.py don
```

Trung tâm:

```bash
python3 -X utf8 -B trung_tam/kiem_tra.py
```

Một bài riêng của Trung tâm:

```bash
python3 -X utf8 -B trung_tam/kiem/trao_doi_kiem.py
```

Đẩy nhánh lên thì GitHub tự kiểm, xem ở thẻ **Actions**. Kiểm ở máy mình trước rồi hãy đẩy. Bài kiểm hỏng thì tìm nguyên nhân, không sửa bài kiểm cho qua.

## Gặp chuyện này thì làm gì

| Gặp | Làm |
|---|---|
| `ai_lam.py` báo TRÙNG | Dừng, không sửa đè. Hỏi người đang giữ nhánh đó, hoặc chọn việc khác |
| Ghép `main` bị trùng chỗ sửa | Giữ đủ phần của cả hai bên, chạy lại bài kiểm của cả hai việc |
| GitHub từ chối khi đẩy vào `main` | Có người vừa gộp trước. Lấy `main` mới về, kiểm lại, chờ tới lượt. Không `--force` |
| Actions báo đỏ | Mở phần đỏ, tìm dòng có chữ HỎNG hoặc SAI. Đỏ thì chưa gộp |
| Bản trên `main` đang hỏng | Báo người vừa gộp. Không gộp chồng lên |
| Đang làm dở, muốn giao người khác | Đẩy hết lên nhánh, ghi vào Sổ yêu cầu đã tới đâu, còn gì, vướng gì |

## Không bao giờ
- `git push --force`, `git reset --hard`, `git stash`.
- Đẩy vào nhánh của người khác khi chưa được giao.
- Đưa khóa, dữ liệu khách, tệp Excel vào kho.
- Báo "đã lên" khi chưa thấy bản đó đang chạy ở thẻ Lịch sử Golive trong CRM.

## Đọc thêm

| Tệp | Khi nào đọc |
|---|---|
| `CLAUDE.md` | Luôn đọc: quy tắc bắt buộc về mã, bảo mật, duyệt |
| `BAN-DO-MA.md` | Khi chưa biết nghiệp vụ nằm ở tệp nào |
| `CACH-LAM-VIEC.md` | Khi gộp, đưa lên, làm trên Windows, thêm người mới |
| `trung_tam/nhat_ky_yeu_cau/DOC.md` | Khi ghi Sổ yêu cầu |
| `loi/GIAO-KEO.md`, `trung_tam/DOC.md` | Khi sửa hoặc gọi API |
| `loi/THIET-KE.md`, `KHUNG-CHUNG.md` | Khi làm màn hình |
| `huong-dan/DOC.md` | Khi sửa bài hướng dẫn cho người dùng |
| `ban-cat/tu-len/DOC.md` | Khi muốn hiểu máy chủ tự lấy bản mới ra sao |
