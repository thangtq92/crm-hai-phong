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
| `tien_trinh` | `[{"ten": "Viết xong", "luc": "2026-12-28T21:43"}, {"ten": "Lên Golive", "luc": ""}]`, bước chưa làm để trống `luc`. Thêm `"ai": "lap-trinh-may"` (mã agent, hoặc danh sách mã) để việc vào báo cáo và nhóm chat của đội AI, `"kq"` là một câu kết quả, bước kiểm nào xong cũng ghi `"hong": 0` khi đạt, `"hong": 1` khi trả lại (thiếu thì số Chất lượng của agent không tính việc đó). Bước kiểm đứng sau bước làm, tên có chữ kiểm hoặc soát. Dòng phải có `ma` là tên nhánh. Không rõ ai làm thì bỏ `ai` |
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

## Báo cáo và kinh nghiệm

Chủ dự án yêu cầu ngày 30/12/2026: coder nào, agent nào làm cũng phải báo cáo, và rút ra điều để lần sau không lặp lại. Việc giao từ 31/12/2026 mà `xong` hay `cho_len` thì thiếu một trong ba mục đầu là bài kiểm báo hỏng.

| Trường | Ghi gì |
|---|---|
| `tk` | `qt`, `lc` hoặc `th`: tài khoản làm việc này |
| `phat_sinh` | việc ngoài kế hoạch đã gặp và đã xử lý thế nào. Không có thì ghi `Không có` |
| `bai_hoc` | lần sau làm khác đi điều gì. Đã ghi thành bài riêng thì nêu mã `kn-...`. Không có thì ghi `Không có` |
| `agent` | `[{"ma": "bao-mat", "viec": "rà đường nhận khách", "ket_qua": "6 lỗi, đã sửa hết"}]`, có gọi agent thì ghi, không gọi thì bỏ trống. Phiên gọi agent là người ghi. Việc `tinh_nang`, `sua_loi` giao từ 01/01/2027 làm xong thì phải có ít nhất một người viết (`lap-trinh-may`, `lap-trinh-man`) và một người kiểm (`kiem-thu`, `bao-mat`, `trai-nghiem`, `pho-chat-luong`), bài kiểm `so_hai_vai_kiem.py` bắt |
| `phieu` | phiếu lệnh chuẩn `{"muc_tieu", "pham_vi", "phai": [], "khong": [], "xong": [], "vi_du"}`. `tinh_nang`, `sua_loi` giao từ 02/01/2027 bắt buộc đủ mục tiêu, phải, không được, xong khi, ghi TRƯỚC khi viết mã. Dựng khung: `ban-cat/phieu_lenh.py "<câu>"` |
| `viec_nho` | chỉ ghi khi việc quá nhỏ để gọi hai người: một câu nói vì sao, 15 tới 200 chữ cái |
| `do` | số đo của phiên, `{"moi", "lai", "ra", "luot", "agent"}`. Chạy `python3 -X utf8 -B ban-cat/do_token.py --phien` rồi chép nguyên trường nó in ra (`kiem_truoc.py` cũng tự in ở cuối). Máy không đo được thì bỏ trống, không ước |

**Kết thúc mỗi phiên** (chủ dự án yêu cầu ngày 01/01/2027): đọc các dòng `Phí:` mà lệnh đo in ra, sửa ngay thói quen đó ở việc sau. Cùng một chỗ phí gặp lại thì ghi thành bài học `mang: quy_trinh` và nâng lên thành phép máy tự chặn hoặc tự làm.

`van_de` là khó khăn vướng phải, `giai_phap` là cách đã xử lý, như từ trước.

**Bài học dùng lại được** thì ghi thêm vào `trung_tam/kinh_nghiem/<năm-tháng>-<mã>.json`:
`{"id": "kn-<tên>", "tk", "mang", "ten": một câu ngắn ai cũng hiểu, "cho": [quan_ly, ky_thuat, kinh_doanh], "loi": chuyện gì xảy ra, "goc": vì sao, "lam": lần sau làm gì, "chan": {"loai": "kiem|quy_tac|chua", "noi": nơi đang chặn}, "tu": [từ khóa, đầu đường dẫn tệp], "lan": [các ngày đã gặp], "so": [mã dòng trong sổ]}`. `mang`: `quy_trinh`, `git`, `kiem`, `ma`, `du_lieu`, `bao_mat`, `giao_dien`, `hieu`, `kinh_doanh`.
- Dòng Sổ nào có `bai_hoc` thì phải nối: thêm mã dòng vào `so` của một bài, hoặc ghi mã `kn-...` trong `bai_hoc`. Không phải bài học thì ghi `Không có`. Bài kiểm chặn dòng chưa nối.
- Bài nào Chủ hệ thống cũng nên nhớ thì thêm `"chu": {"khi": "so|duyet|giao|ban", "cau": câu nhắc 20 tới 110 chữ}`, viết bằng lời thường, không tên tệp, không chữ nghề. Câu này hiện ở phần Bạn nên nhớ.
- Kho này tự lên màn Bản đồ bộ não, bản đồ Bài học khi xây CRM, mỗi khi máy chủ nhận bản mới.
- Gặp lại lỗi đã có bài thì thêm ngày vào `lan`, không viết bài mới. Lặp lại nghĩa là cách chặn chưa đủ: nâng từ `quy_tac` lên `kiem`.
- Ưu tiên để máy chặn. Chỉ ghi `quy_tac` khi máy không kiểm được.
- Trước khi sửa mã, `ban-cat/ai_lam.py <tệp>` và `ban-cat/tim_ma.py <tệp hoặc từ>` tự in bài học dính tới tệp đó. Tìm theo từ: `ban-cat/kinh_nghiem.py <từ>`.

Kiểm: `python -X utf8 -B trung_tam/kiem/so_yeu_cau_kiem.py`. Kiểm bài học: `python -X utf8 -B trung_tam/kiem/pl_bao_cao_kiem.py`.
