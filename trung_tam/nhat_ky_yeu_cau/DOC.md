# Cách ghi Sổ yêu cầu

Màn Quản trị > Hệ thống > Sổ yêu cầu đọc các tệp ở đây. Chủ dự án dùng màn này để biết đã giao gì, Claude làm tới đâu, vướng gì.

1. Mỗi phiên một tệp `<ngày>-<phiên>.json`, là một danh sách. Phiên khác không sửa tệp của nhau.
2. Mỗi câu lệnh hoặc câu hỏi của chủ dự án là **một dòng**, ghi trước khi báo kết quả. Điều Claude tự tìm ra (`tu_hoc`) cũng một dòng, phải có `tham_chieu`.
3. Ghi thật: chưa kiểm thì nói chưa kiểm, báo sai thì ghi là báo sai. Không có vấn đề thì ghi "Không có", vẫn phải có `giai_phap`.
4. Việc còn dở của lần trước đã xong thì sửa lại đúng dòng đó, không thêm dòng mới.
5. Yêu cầu từ Google Doc: lên Golive rồi thì ghi thêm dòng `Đã hoàn thành: bản <số>, <ngày>.` ngay dưới yêu cầu đó trong Doc. Chưa lên thì không ghi.
6. Yêu cầu mới trong Doc phải được chủ dự án duyệt ở thẻ Duyệt việc rồi mới làm (mục 7 trong `CLAUDE.md`). Chưa duyệt thì ghi `cho_ban`.
7. Đề xuất Claude viết sẵn để chờ duyệt đặt ở `de-xuat/*.json`, mỗi mục `{id, hoi}`.
8. Không ghi tên khách, số điện thoại, email, mật khẩu, khóa. Câu lệnh có những thứ này thì thay bằng `[đã bỏ]`.

| Trường | Ghi gì |
|---|---|
| `id` | chữ thường, số, gạch ngang, không trùng dòng nào |
| `luc`, `xong_luc` | lúc yêu cầu và lúc hoàn thành, giờ Việt Nam, `2026-12-28T22:12`. Chỉ việc `xong` mới có `xong_luc`. Lấy giờ thật, không ước. Yêu cầu trong tài liệu thì `luc` là lúc Claude đọc thấy, vì tài liệu không cho biết giờ gõ từng mục |
| `tien_trinh` | `[{"ten": "Viết xong", "luc": "2026-12-28T21:43"}, {"ten": "Lên Golive", "luc": ""}]`, bước chưa làm để trống `luc` |
| `phien` | tên phiên, ví dụ `Cloud 28/12` |
| `kieu` | `yeu_cau`, `hoi`, `tu_hoc` |
| `nguon`, `nguon_ten`, `nguon_link` | nơi yêu cầu: `claude` (chat với Claude), `doc` (tài liệu), `slack`, `crm` (chat nội bộ), `tu_tim` (Claude tự tìm), `khac`; tên cụ thể; link https, bỏ trống được |
| `nhom` | `tinh_nang`, `sua_loi`, `golive`, `cong_cu`, `kiem`, `tu_van` |
| `tt` | `xong`; `cho_len` khi mã nằm cùng nhánh với dòng này, lên máy chủ thì màn tự đổi thành Xong; `dang`; `cho_ban` khi cần chủ dự án quyết; `vuong` khi không làm được |
| `hoi` | nguyên văn câu lệnh, dài quá thì rút gọn |
| `ket_qua`, `van_de`, `giai_phap` | luôn có, câu ngắn, lời thường |
| `loai_vd` | bỏ trống khi không có vấn đề, hoặc `quyen`, `loi`, `kiem`, `gioi_han`, `hieu`, `cho` |
| `ban`, `ma` | số bản Golive, mã commit hoặc tên nhánh, nếu có |
| `duyet` | `["YC-12"]`, mã việc đã duyệt mà dòng này làm. Dòng `xong` thì mục đó tự sang Đã xong. Bỏ trống được |
| `tham_chieu` | `[{"ten": "...", "link": "https://..."}]`, link bỏ trống được |

Kiểm: `python -X utf8 -B trung_tam/kiem/so_yeu_cau_kiem.py`.
