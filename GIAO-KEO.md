# Giao kèo kỹ thuật CRM Hải Phong (bản 2)

Một bộ mã (`loi/`, gốc là CRM An Cung bản 3) chạy cho mọi dự án. Mỗi dự án = một thư mục khai báo `du_an/<ma>/` + một tệp dữ liệu `du-lieu/<ma>/crm.db` + một tiến trình. `trung_tam/` là cổng duy nhất.

```
crm-hai-phong/
  chay.py                 mở Trung tâm; Trung tâm tự mở các dự án
  trung_tam/              đăng nhập, nhân sự, dự án, tổng quan, chuyển tiếp
  loi/                    server.py, crm/, web/, kiem/   KHÔNG được biết tên dự án nào
  du_an/_mau/ an-cung/ msmile/
  du-lieu/trung-tam/ an-cung/ msmile/
```
**Luật vàng:** trong `loi/` không có chữ "An Cung", "Msmile", "tóc", "gội" (trừ tệp mẫu, ghi chú lịch sử), không có `if ma == ...`. Khác nhau thì qua khai báo, hoặc hàm trong `luat.py`, hoặc phần riêng của dự án. Quy ước giao diện: `loi/THIET-KE.md`.

## 1. Khai báo dự án `du_an/<ma>/du_an.json`
`ma` khớp `[a-z][a-z0-9-]{1,30}`, trùng tên thư mục, không được là `trung-tam`, `tt`, `api`, `_mau`.
```json
{ "ma": "msmile", "ten": "Msmile", "mo_ta": "Đồ bộ lụa", "logo": "hinh/logo.png", "mau": "#1b3a6b",
  "don_vi": "bộ",
  "bien_the": ["mau_sac", "size"],
  "san_pham": [ {"ma": "goi", "ten": "Dầu gội", "ngan": "gội", "gia": 320000} ],
  "combo": [ {"ten": "Bộ ba", "dong": {"goi": 1, "xa": 1, "xit": 1}} ],
  "truong": [ {"khoa": "hair", "ten": "Tình trạng", "kieu": "nhieu", "lua_chon": {"rung": "Rụng"}, "nhom": "Nhu cầu", "loc": true, "nhap": true} ],
  "nhom_khach": {"khoa": "hair", "ten": "Tình trạng tóc"},
  "ly_do": [], "nguon": [], "checklist": [],
  "moc_follow": {"1": "Gửi Zalo thông tin"}, "moc_cskh": {"0": "Hướng dẫn dùng"},
  "cai_dat": {"so_don_trung_thanh": 3},
  "tat_man": ["tro-ly"],
  "quyen": [["Quảng cáo", [["ms_ads", "Xem quảng cáo", ""]]]],
  "vai_tro": { "sale": {"them": ["ms_ma"], "bot": []}, "marketing": {"ten": "Marketing", "mo_ta": "", "quyen": ["ms_ads"]} },
  "api": ["ads", "api_ads"], "js": ["ads.js"], "css": ["ads.css"] }
```
Chỉ `ma`, `ten` là bắt buộc; thiếu mục nào lấy mặc định chung. Kiểu ô (`kieu`): `chu` một dòng, `dai` nhiều dòng, `chon` chọn một (lua_chon là danh sách), `nhieu` chọn nhiều (lua_chon là {mã: tên}, lưu mảng JSON), `ngay`, `so`, `co` (0/1). `loc`: có ở bộ lọc danh sách khách. `nhap`: có ở màn nhập Excel. `an`: có cột nhưng không tự vẽ.

**Khóa thêm sau** (chưa được `du_an.kiem()` kiểm hết, xem mẫu ở `du_an/an-cung/`): ô trong `truong` nhận thêm `nhan, giai, goi_y, cung, khi, cho, goi`; `du_an.json` nhận `the, tam_dung, phan_rieng, nhom_khach.ngan`, `kenh_san` (kênh Marketing có sẵn khi mở lần đầu, mỗi kênh `[tên, nền tảng, chỉ tiêu bài mỗi ngày, giờ đăng, trạng thái]`), và `luu_y_bao_cao` (dòng nhắc hiện trên Dashboard, Báo cáo); `kich_ban.json` nhận `ngung_dung, chu_de, buoc[].o, tu_choi[].ly_do`.

`crm/du_an.py` đọc tệp này: `D` (dict đã điền đủ mặc định), `MA`, `TEN`, `THU_MUC`, `TRUONG`, `kiem(d)` trả danh sách lỗi tiếng Việt (Trung tâm dùng chung để kiểm trước khi lưu). Giao diện nhận qua `App.meta.du_an` (cả `D`, trừ `api/js/css`).

Phần riêng: `du_an/<ma>/*.py` là gói `da` (`from crm.core import route`, `from . import ads`); `web/js`, `web/css` ở `du_an/<ma>/web/`, phục vụ tại `/da/js/..`, `/da/css/..`; `du_an/<ma>/hinh/` tại `/da/hinh/..`; `du_lieu.py` có `COT = {bảng: "cột kiểu, cột kiểu"}`, `SCHEMA`, `CHI_MUC`, `nang_cap(db)`; `luat.py` có `class Luat(crm.luat.Luat)`; `kich_ban.json` (thiếu thì dùng của `_mau`); `kiem/*.py` là bài kiểm riêng.

## 2. Sản phẩm và dòng đơn (thay goi/xa/xit)
- `san_pham(ma PK, ten, ngan, gia, gia_duyet, mau_sac JSON, size JSON, dang_ban, ngay_ve, ghi_chu, thu_tu)`
- `don_dong(id, order_id, ma, mau_sac, size, so_luong, gia, tra)`
- `orders` không còn goi/xa/xit/gia_*. Có thêm `so_luong` (tổng số món), `hang` (chữ tóm tắt "Dầu gội x2, Dầu xả x1"), `loai` ('Bán'|'Đổi'), `goc_id`, `nguon` ('' = nhập tay, 'pancake', 'nap'), `ma_ngoai`, `ma_vd` (mã vận đơn). **Chỉ đơn `loai='Bán'` tính là một lần mua.**
- `crm/hang.py`: `danh_muc(db, ca_ngung=False)`, `doc_dong(db, dong)` kiểm và lấy giá máy chủ, `ghi_dong(db, oid, dong)` ghi dòng + cập nhật `orders.so_luong, hang`, `mo_ta(dong, ten)`, `dong_cua(db, [oid]) -> {oid: [dòng]}`.
- `POST /api/don/tao` nhận `dong: [{ma, mau_sac?, size?, so_luong}]`. `App.meta.san_pham` = danh mục đang bán.
- Giá duyệt theo từng mã (`gia_duyet`), không còn cài đặt `gia_goi/gia_xa/gia_xit/gia_da_xac_nhan`.

## 3. Luật thay được: `crm/luat.py`, lớp `Luat` (dự án kế thừa). Dùng qua `du_an.luat()`
| Hàm | Khi nào gọi, mặc định |
|---|---|
| `tam_dung_ban(c)` | None, hoặc `{ly_do, viec, sau, bat, tat}`: chưa được tư vấn mua (An Cung: da đầu cần khám) |
| `chan_ban(db, c)` | thêm lý do chưa được chốt đơn; [] |
| `kiem_ho_so(db, c, moi)` | sửa, kiểm ô riêng trước khi lưu; trả dict |
| `sau_don(db, cid)` | sau mọi thay đổi đơn của khách; không làm gì |
| `so_ngay(db, tu, den)` | số nộp Trung tâm (mục 5); tính từ `orders` |
| `mau(db, nguoi)` | nạp dữ liệu mẫu, trả số khách; không thay hàm này = dùng bộ mẫu chung (`crm/mau_bo.py`, loại Dịch vụ là `crm/mau_dich_vu.py`), dựng theo khai báo của dự án |

`customers.trong_kho=1`: khách cũ nạp vào chưa đem ra chăm. Không tính "chưa giao ai", "chưa có lịch", phễu khách mới. Giao cho ai thì về 0.

## 4. Danh tính giữa Trung tâm và dự án
Trung tâm mở `python -X utf8 loi/server.py` với biến: `CRM_DU_AN` (thư mục dự án), `CRM_DB`, `CRM_PORT` (cổng trống ngẫu nhiên), `CRM_HOST=127.0.0.1`, `CRM_GOC=/<ma>` (tiền tố đường dẫn), `CRM_KHOA` (khóa ngẫu nhiên 32 byte dạng hex, sinh mỗi lần mở).
- Trình duyệt gọi `/<ma>/api/...` → Trung tâm kiểm phiên và quyền vào dự án, **xóa mọi tiêu đề `X-HP-*` và `Cookie` do trình duyệt gửi**, bỏ tiền tố, thêm `X-HP-Danh-Tinh: <b64url(json)>.<hmac_sha256_hex>`. json = `{"n": users.id trong dự án, "m": method, "p": đường dẫn đã bỏ tiền tố, kèm query, "h": hạn unix (nay+60), "ip": ip thật, "tt": có thẻ về Trung tâm}`. HMAC tính trên chuỗi b64url bằng khóa `bytes.fromhex(CRM_KHOA)`.
- Dự án: kiểm chữ ký, hạn, method, đường dẫn; tra `users.id` đang hoạt động; quyền luôn lấy từ `users.role` của dự án. Có `CRM_KHOA` thì `/api/login|logout|setup|password` trả 403, `/api/me` có `trung_tam: true`.
- Vai trò trong dự án **chỉ lưu ở `users.role` của dự án**; Trung tâm giữ nối `thanh_vien(tai_khoan_id, du_an_id, nguoi_id)`.
- Tệp tĩnh (`/`, `/goi`, `/img`, `/da`, `/js`, `/css`) cũng cần đăng nhập và có quyền vào dự án.
- Hết phiên: API trả 401, trang trả chuyển hướng `/?ve=/<ma>/`.

### API nội bộ của dự án (chỉ khi có `CRM_KHOA`; `X-HP-Danh-Tinh` có `"nb": 1`, `n` = 0)
| Đường | Trả |
|---|---|
| GET `/noi-bo/song` | `{ma, ten, phien_ban}` |
| POST `/noi-bo/mau/tao` `{nguoi}` | nạp dữ liệu mẫu cho dự án vừa tạo, đã có dữ liệu thì 409; trả `{so}` |
| GET `/noi-bo/nguoi` | `{ds:[{id,name,username,role,active,mau,anh,gioi,co_mk,so_khach}], vai_tro:[{id,ten,mo_ta,xem_het}]}`; `xem_het: true` = vai đọc hoặc tải được khách cả đội, chỉ Chủ hệ thống cấp được. Thiếu cờ thì Trung tâm coi như `true` |
| GET `/noi-bo/mk?id=` | `{pw}` chuỗi băm scrypt cùng định dạng `bam_mk`, chỉ dùng khi Quản trị xác nhận nối tài khoản cũ và giữ mật khẩu |
| POST `/noi-bo/nguoi` `{id?, name, role, active, anh?, gioi?, giao_cho?, gop?}` | `{id}`; tạo hoặc sửa người trong dự án. `gop: true` cùng `active: 0, giao_cho`: hai hồ sơ là một người, chuyển cả khách lẫn việc đang chờ |
| GET `/noi-bo/so-ngay?tu=&den=` | mục 5 |
| GET `/noi-bo/ban-do?tu=&den=` | số cho Bản đồ giao hàng, không danh tính, tối đa 370 ngày; xem đầu `loi/crm/ban_do.py` |
| GET `/noi-bo/bao-tin?moc=` | `{moc, tin, su_kien, dau_ngay, nhan, hong}` cho chuông thông báo, không danh tính khách; `moc` là JSON lần trước dự án trả; xem đầu `loi/crm/bao_tin.py` |
| POST `/noi-bo/kiem-so` | `{dang:true}` chạy lại mọi phép kiểm ở nền |
| GET `/noi-bo/kiem-so` | `{luc, dang, bo:{mã phép: số dòng đang bỏ qua}, ds:[{ma,ten,nhom,muc,tt,so,tien,loi,vi_sao,cach_sua}]}` kết quả Kiểm tra dữ liệu, chỉ số đếm. Phép đòi quyền riêng (giá vốn, quảng cáo) thì `tien` là `null`. `tt`: `dat`, `co`, `chua_nguon`, `hong`; hai loại sau thì `so`, `tien` là `null` và không có trong `bo`. `so` đã trừ dòng đang bỏ qua |

## 5. Số nộp Trung tâm
`{"ngay": {"2026-12-24": {"khach_moi": 3, "don_moi": 2, "doanh_so": 640000, "tien_giao": 0, "tien_thu": 0, "don_hoan": 0, "tien_hoan": 0, "lien_he": 12}}, "nay": {"khach_tong": 641, "khach_kho": 0, "qua_han": 5, "su_co_mo": 1, "chua_giao_ai": 2}, "ghi_chu": {"doanh_so": "chữ ngắn nói cách tính"}, "tu_nguon": ""}`
- Theo ngày tạo, **trừ đơn hủy và hoàn**: `don_moi` chỉ đếm đơn `loai='Bán'`; `doanh_so` cộng cả tiền thu thêm của đơn đổi, gồm phí giao (đúng cách màn Báo cáo tính `doanh_thu`). `don_hoan` (chỉ loại Bán), `tien_hoan`: theo ngày đóng đơn. `khach_moi` không tính khách `trong_kho` nạp cũ; `khach_tong` không tính khách trong kho (như màn Khách), số đó ở `khach_kho`.
- Khóa nào dự án không có thì bỏ hẳn khóa, Trung tâm hiện "chưa có", không hiện 0.
- Tổng quan 360, GET `/noi-bo/toan-canh?tu=&den=&ttu=&tden=` (kỳ trước bỏ trống thì lấy khoảng liền trước, mỗi kỳ tối đa 370 ngày): `{nay, truoc, nguoi, chua_gan, khach, ton, ads_nguon, pos}`, xem `loi/crm/toan_canh.py`. Không danh tính khách; `nguoi` có tên nhân viên.
- Phòng Quảng cáo, GET `/noi-bo/quang-cao`: `{tu, den, nay, truoc, nguon, viec}`. 7 ngày đủ gần nhất và 7 ngày trước đó, `nay`, `truoc` bằng ô `ads` của Tổng quan 360 hoặc null. `viec` từ `Luat.ads_viec`: `{chay, da_lam, nhom:{cat, tang, canh, giu, cho}, hoan_cao, cho_duyet, ngay_du, cu}` hoặc null. Không tên camp, không tên người.
- Trong đó: tiền và số đơn lấy từ `so_ngay`; tổng `nguoi` cộng `chua_gan` bằng tổng của kỳ; **chưa có nguồn thì `null`, không trả 0**. Tỷ lệ quay lại = `don_cu / don_dem`, không chia cho `don`. Ba số `don_dem`, `don_cu`, `tien_cu` chỉ gồm đơn đã tính vào doanh số, nên `tien_cu` không vượt `tien`; kỳ lấy doanh số từ bảng ngoài thì đếm trên đơn CRM có.
- Dự án thay được hai bước trong `crm/luat.py`: `ban_theo_nguoi(db, tu, den)` (cộng lại phải bằng `so_ngay`) và `quang_cao(db, tu, den)` (quảng cáo, hoa hồng).

## 6. Nguồn đơn ngoài (POS Cake)
Dự án khai `"ket_noi": {"pancake": {"shop": "<ID POS Shop>"}}` thì mới có màn, API và vòng đọc. Mặc định chỉ đọc (GET).
- Thêm `"day": true` thì có chiều đẩy, nhưng vẫn tắt tới khi quản lý bật ở màn Đồng bộ POS. `pk_day.py` gửi đơn, `pk_di.py` chọn hãng và đi đơn, API ở `api_day.py`, `api_di_don.py`. CRM quyết khách, địa chỉ, ghi chú; tiền chỉ đè khi người dùng chọn ở bảng so và món hai bên giống nhau; POS Cake quyết tình trạng giao, mã vận đơn, tồn kho. Đơn đã sang POS thì đổi sản phẩm ở POS; đơn có mã vận đơn thì không sửa, không hủy trong CRM.
- Chưa rõ kết quả thì không gửi lại trong 600 giây. Thu hộ trên POS khác số CRM thì không gửi hãng. CRM không tự đặt trạng thái đã gửi, kho do POS trừ.
- `crm/nguon/pancake.py`: đơn, danh mục, nhân viên, đối chiếu. Đọc mỗi phút, mỗi đêm đọc lại 7 ngày. Khóa chống trùng là `system_id`; `orders.ma_ngoai` giữ mã nhân viên nhìn thấy.
- Phần dữ liệu khác cắm vào `PHAN`: mô đun có `MA, TEN, NHIP, lay(), ghi()`. Hiện có `pk_kho` (10 phút), `pk_hoan` (5 phút), `pk_ban` (1 giờ). Phần hỏng không kéo theo đơn hàng.
- `don_pos`: một dòng mỗi đơn, các trường chỉ POS Cake có (Page, nguồn, kho, quảng cáo, mốc hoàn).
- Đang nối mà chưa bật đẩy thì không lên đơn, không sửa đơn POS Cake trong CRM (`nguon.chan_tao`, `nguon.chan_sua`).
- Khai thêm `"giu_don_cu": true` khi dự án đã nạp sẵn lịch sử đơn (`nguon=''`): `pk_gop.py` gắn đơn POS Cake vào đơn cũ cùng khách, lệch không quá 3 ngày, khớp tiền hoặc món. Đơn cũ giữ nguyên tiền, món, ngày; chỉ điền ô trống và theo trạng thái giao. Khớp chưa chắc thì tạo đơn và ghi `pos_nghi`, quản lý chọn ở tab Có thể trùng. Không khai thì chạy như cũ.
- Móc trong `luat.py`: `ma_tu_ngoai(ds_ma, ten)` đổi mã POS Cake sang mã của dự án; `don_ngoai(db, oid, n, page)` chạy sau mỗi lần ghi đơn POS Cake.
- Khóa API ở `du-lieu/<ma>/bi-mat.json`, không vào CSDL, không trả ra trình duyệt, không ghi nhật ký.
- `crm/don_pos.py`: thông tin POS Cake ở màn Đơn hàng, tách ghi chú do form ghi, lượt khách để lại số (hủy khi chưa lên hàng) đứng riêng và không tính vào tỷ lệ hủy của báo cáo Nguồn bán.


## 6b. Tin nhắn khách (hội thoại Pancake)
Dự án khai thêm `"chat": {}` trong `ket_noi` (đi cùng `pancake`) thì có màn `tin-nhan`, quyền `tin-nhan`, API `/api/chat*`. Mặc định tắt tới khi quản lý dán khóa và bật ở nút Cài đặt của màn. GET `/api/chat/xem` có `khong_goi: true|false`: khách hoặc số đã từ chối liên hệ, màn hiện số nhưng không cho bấm gọi.
- `nguon/pk_chat.py` kéo hội thoại 30 giây một lượt (8 giây khi có người đang mở màn). Vòng nền chỉ đọc; trả lời, gửi ảnh, gắn thẻ, ghi chú, đánh dấu đã xem chỉ chạy khi nhân viên bấm, gọi đúng một lần, không tự thử lại (`_gui`), quản lý tắt được bằng `gui`; chấm khách bằng luật, sinh lời báo ở `tao_bao`. `nguon/ai_chat.py` gọi Claude, có trần lượt và tiền mỗi ngày. `api_chat.py` là API, `web/js/chat.js` là màn.
- Khóa Page `chat:<id>`, khóa Claude `claude` ở `bi-mat.json`. Pancake đặt khóa trên đường dẫn: không ghi địa chỉ đã gọi ra lỗi hay nhật ký. Khóa tài khoản chỉ dùng một lần, không lưu.
- Trước khi gửi AI phải qua `che()`: bỏ tên, số, email, dòng địa chỉ. AI chỉ đề xuất; mã, màu, size đối chiếu lại danh mục. Người bán bấm mới thành đơn.
- Lên đơn kèm `chat_id` thì `nguon.noi_chat` nối đơn với hội thoại, `pk_day.than` gửi kèm `conversation_id, page_id, ad_id, post_id` sang POS Cake.
- Cạnh câu AI soạn: `nguon/chat_nhac.py` dò chữ trong tin khách (bực, khiếu nại, hỏi sức khỏe, xin giảm giá) để nhắc người tự trả lời, và lấy tồn kho của món khách hỏi. `nguon/ai_soan.py` đo câu soạn được gửi nguyên, sửa hay bỏ; chỉ lưu mã băm, độ giống, mốc giờ. Cả hai không gọi AI. Thêm chữ cần nhắc thì sửa `LUAT` và thêm câu thử ở `kiem/chat_soan.py`.
- Tin giữ 60 ngày. Biến `PANCAKE_CHAT_GOC`, `CLAUDE_GOC` chỉ nhận `http://127.0.0.1`, dùng để thử.

## 7. Cách làm việc của các luồng
- Chỉ sửa tệp được giao. Cần đổi tệp của luồng khác thì ghi vào báo cáo cuối, trừ sửa nhỏ một dòng bằng Edit (đọc lại ngay trước khi sửa vì tệp có thể vừa đổi).
- Thử trên thư mục tạm riêng, cổng riêng, dữ liệu mẫu tự sinh. **Không** đụng `crm-an-cung`, `crm-msmile`, `crm-ban-thu`, cổng 8686, 8690, 8787. **Không** ghi vào `du-lieu/` (chép ra thư mục tạm rồi thử). Không in tên, số điện thoại khách ra màn hình.
- Chỉ dừng tiến trình do mình mở, theo id. Python 3.13 thư viện chuẩn; JS thuần. Mã gọn, chú thích tiếng Việt, chữ trên màn hình tiếng Việt đời thường, không gạch ngang dài.
- Đọc bằng Grep và đọc đoạn, không đọc cả loạt tệp lớn. Kiểm thử viết ở `kiem/`, chạy bằng `python -X utf8 -B kiem_tra.py`.
- Kiểm lõi trên từng dự án: đặt `KIEM_DU_AN=<ma>` rồi chạy `loi/kiem_tra.py`; bài kiểm tự bỏ phần dự án không khai. Kiểm cả hệ thống trên bản sao dữ liệu: `python -X utf8 -B kiem_he_thong.py`.
- Báo cáo cuối dưới 250 chữ: đã làm gì, phép kiểm nào chạy và kết quả, chỗ còn hở, việc cần luồng khác làm.
