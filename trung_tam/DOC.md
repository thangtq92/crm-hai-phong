# Trung tâm: cách viết thêm màn và API

## Máy chủ
`trung_tam` là một gói. Mô-đun mới (`api_du_an.py`) tự được nạp nếu có tệp.
```python
from . import du_an, nen
from .nen import Loi, Tep, route, nhat_ky, ghi, rows, one

@route('GET', '/tt/api/du-an/ds', vai=('chu',))        # đường dẫn đầy đủ, bắt buộc /tt/api/
def ds(x):                                              # trả dict -> JSON; None -> {"ok": true}; Tep -> tải tệp
    return {'ds': du_an.danh_sach()}

@route('POST', '/tt/api/du-an/logo', vai=('chu',), raw=True)   # x.raw = bytes tệp (tới 12 MB), x.q['ten']
def logo(x): ...
```
- `x.user` (id, ten, ten_dang_nhap, vai_he_thong), `x.body`, `x.q`, `x.raw`, `x.ip`, `x.db`, `x.la('chu')`.
- Vai: `chu`, `lanh_dao`, `nhan_su`, `thanh_vien`. Chủ luôn qua. Bỏ trống `vai` = ai đăng nhập cũng gọi được.
- `raise Loi('Câu báo tiếng Việt', 400)`.
- `nen.db()` tự lưu từng câu lệnh. Nhiều câu lệnh đi cùng nhau: `with ghi() as d:`. Bên trong `ghi()` **không** gọi `du_an.goi` (dự án chậm sẽ giữ khóa cả Trung tâm).
- `nhat_ky(x.user['id'], 'Sửa dự án', 'Đổi logo', ma='msmile')`.
- Đường dẫn: `nen.DU_AN` (thư mục khai báo), `nen.DU_LIEU`, `nen.LOI`. Luôn dùng các biến này vì bài kiểm trỏ sang thư mục tạm.

## `du_an` (tiến trình dự án)
| Hàm | Việc |
|---|---|
| `danh_sach()` | `[{id, ma, ten, mo_ta, logo, mau, bat, thu_tu, thu_muc, trang_thai, loi, cong}]`; `trang_thai`: `chay`, `dang_mo`, `loi` (tự mở lại sau ít giây), `tat`, `thieu` (mất thư mục hoặc khai báo hỏng) |
| `quet()` | đọc lại `du_an/*/du_an.json`. Gọi sau khi tạo, sửa khai báo. Dự án mới vào bảng ở trạng thái **tắt** nếu gọi lúc đang chạy; gọi tiếp `mo(ma)` |
| `mo(ma, cho=0)` | bật và mở; `cho` = chờ tối đa bao nhiêu giây tới khi chạy, trả True/False |
| `dong(ma)` | tắt, không tự mở lại |
| `mo_lai(ma, cho=0)` | đóng rồi mở lại (sau khi sửa khai báo) |
| `goi(ma, method, duong, body=None, cho=10)` | gọi API nội bộ `/noi-bo/...`, trả dict, lỗi thì `Loi` |

## Bảng
`tai_khoan`, `phien`, `du_an(id, ma, ten, logo, bat, thu_tu)`, `thanh_vien(tai_khoan_id, du_an_id, nguoi_id, mo, cho_khoa)`, `so_ngay`, `so_nay`, `nhat_ky`. Xem đầu `nen.py`. `thanh_vien.mo`: 1 = vào được, 2 = chỉ xem tổng quan, 0 = đã rút (giữ dòng để thêm lại đúng hồ sơ cũ). Bảng riêng của mô-đun: tự `CREATE TABLE IF NOT EXISTS` trong hàm `khoi_tao()` của mô-đun (Trung tâm gọi lúc mở nếu có).

## Giao diện
Có sẵn mọi thứ trong `core.js`, `bieu-do.js`, `chung.css` của lõi. `web/js/du-an.js` và `web/css/du-an.css` tự được nạp nếu có:
```js
App.page('du-an', { ten: 'Dự án', icon: 'hop', async render(el, q) { const d = await api.get('/tt/api/du-an/ds'); ve(el, html`...`); } });
```
Mục menu tự hiện cho Chủ hệ thống. `App.me` = `{id, ten, ten_dang_nhap, vai, quyen:[...]}`, `App.la('chu')`. Lớp css đặt tiền tố `da-`. Logo dự án: `/tt/logo/<ma>`.

## Dành cho giao diện trong từng dự án
- `GET /tt/api/cua-toi` → `{ten, ds:[{ma, ten, logo, duong}], tong_quan}`. `logo` là đường dẫn đầy đủ hoặc rỗng.
- Đăng xuất: `POST /tt/api/ra` (tiêu đề `X-CRM: 1`). Đổi mật khẩu: mở `/?toi=mk`. Về Trung tâm: `/`. Hết phiên (401): chuyển tới `/?ve=/<ma>/`.

## Avatar và lưu nhân sự
- `POST /tt/api/anh` (tệp ảnh, `?nho=<mã>` cho bản nhỏ) → `{ma}`; cột `anh` lưu `tt:<mã>`. Xem: `GET /tt/anh?ma=<mã>&nho=1`, ai đăng nhập cũng xem được. Tệp ở `du-lieu/trung-tam/anh`, mã kho ảnh dùng chung ở `loi/crm/kho_anh.py`.
- `POST /tt/api/nhan-su/luu`: một lần cho tài khoản và mọi dự án (`du_an: {ma: vai trò | '__xem' | ''}`, `giao_cho`). Kiểm hết rồi mới ghi. `POST /tt/api/nhan-su/gop` (Chủ): gộp hồ sơ trùng. `POST /tt/api/toi/anh`: tự đổi avatar.
- `POST /tt/api/toi/boi-canh` `{noi: van-phong|bo-nao, ma}` → `{canh: {nơi: mã}}`: đặt bối cảnh 3D mặc định của chính người gọi, nơi hoặc mã lạ thì 400. `GET /tt/api/toi` trả kèm `user.canh`. Danh sách mã ở `boi_canh.py`, phải khớp với `vp-boi-canh.js`, `bo-nao-canh.js`. Phía màn: `js/canh-nho.js` (thứ tự chọn cảnh lúc mở, nút Đặt mặc định), `js/ten-nhanh.js` (tên hiện ngay khi rê chuột, đi bằng phím Tab, chạm giữ; dùng trong `.vp-san`, `.bn`).
- Thêm bối cảnh Văn phòng: một mục ở `vp-boi-canh.js`, tệp `js/vp-toa-<mã>.js` (chỉ tải khi chọn), ảnh `img/vp-canh-<mã>.jpg` 260x165 dưới 20 KB, một mã ở `boi_canh.py`.
- Dự án đang tắt lúc đổi tên, avatar: `thanh_vien.cho_gui=1`, tự gửi khi dự án mở lại.

## Tăng tốc (màn Sức khỏe hệ thống)
- `GET /tt/api/suc-khoe/cai-tien` (Chủ hệ thống) → `{ngay, so_ngay, qua, truoc: {lan, hong, tb}, viec: [{ma, ten, duong, lan, tb, truoc, hong, tong, loai: hong|cham_len|ton}], tot: [như viec, không loai], ram: {gio, crm, may: MB thấp nhất từng giờ, mo, tang: MB mỗi giờ hoặc null, dan}}`. Hôm qua so với bảy ngày trước đó. Mã ở `cai_tien.py`.
- `GET /tt/api/suc-khoe/bang?loai=tot|tu_choi|gui&ky=1|7|30&cach=gio|chuc_nang&trang=1&moi=10` (Chủ hệ thống, Lãnh đạo) → `{ds, tong}`, tối đa 100 dòng mỗi trang. `cach=gio`: mỗi dòng một giờ `{gio, tot, tu_choi, hong, byte}`, mới trước, giờ không có gì thì bỏ; cộng lại bằng con số trên ô của màn Sức khỏe. `loai=tu_choi` và Chủ hệ thống thì có thêm `ly_do: [[tên, lượt]]`. `cach=chuc_nang` chỉ đi với `tu_choi`, chỉ Chủ hệ thống: `{duong, lan, nguoi: số người, cuoi: giờ cuối}`. Không ghi từng lượt nên không có bảng nhỏ hơn một giờ. Mã ở `suc_khoe_so.py`.
- `GET /tt/api/suc-khoe/o-dau` (Chủ hệ thống, Lãnh đạo) → `{ram: {tong, dung, dem, trong, trao, nguong, o: [{k, ten, mb}]}, dia: {tong, dung, trong, luc, o: [{k, ten, byte}]}}`. RAM (MB) đo lúc hỏi, nhớ 15 giây; ổ đĩa là số đo của ngày. Lãnh đạo nhận `o` rỗng, khách thuê chỉ thấy phần của mình. Máy không phải Linux thì `dem`, `trong` là null. Không trả đường dẫn, tên dịch vụ. Mã ở `may_o_dau.py`, chỗ CRM không đọc được thì lấy số của `ban-cat/canh`.
- `POST /tt/api/suc-khoe/tang-toc` (Chủ hệ thống) bắt đầu chạy nền, `GET` hỏi tiến độ → `{dang, xong, tong, noi, luc, tu: lượt CRM tự chạy, bon: [{k: thoi_gian|ram|dia|truyen, ten, truoc, sau, giam, ct: vì sao}], khuyen: [câu], kq: [{ma, ten, ram, wal, man, truoc, sau} hoặc {ma, ten, loi}]}`. Đang chạy: 409; hai lượt cách nhau dưới 60 giây: 429. Mã ở `tang_toc.py`, phần dự án `loi/crm/tang_toc.py`.
- `GET /tt/api/ns/...` danh sách nhân viên: mỗi người có thêm `du_an`: [tên dự án đang được mở].

## Đón người mới 30 ngày
- Bốn mốc ngày 1, 7, 14, 30 tính từ `ngay_vao` trong hồ sơ, ngày vào làm là ngày 1. Không tự bật: quản lý bấm cho người đang ở ngày 1 tới 30. Thiếu ngày vào làm thì nằm ở `thieu`. Mã ở `nguoi_moi.py`, bài theo vị trí ở `nguoi_moi_bai.py`, dữ liệu ở `nhan-su.db` (`nguoi_moi`, `nguoi_moi_xong`), màn là một tấm ở Trang của tôi (`js/nguoi-moi.js`, chỉ tải khi `trang-toi` trả `nguoi_moi` khác rỗng).
- Xem theo `ns_nen.duoc_xem`, bấm theo `ns_nen.duoc_duyet`. Người đi kèm không có quyền gì thêm, chỉ nhận một tin báo.
- `GET /tt/api/nguoi-moi?trang=&moi=` → `{nay, minh, ds, tong, trang, moi, cho, thieu, kem, doc_y}`. `minh` là đợt của chính người gọi hoặc null: `{id, nv_id, ten, phong, chuc_danh, ngay_vao, kem_ten, ql_ten, tk, ngay, moc, viec, y_co, y, y_mo, ai_doc, co_bai}`. `moc`: `[{so, ngay, tt: xong|lam|tre|sau, viec: [{k, ten, xong, bai?}]}]`. `viec`: `{id, ten, tt, han}` của phiếu đầu tiên hoặc null. `ds` như `minh` nhưng thêm `bam`, `giao` (được bấm, được giao việc cho người này); `y`, `y_luc` chỉ trả cho Quản trị nhân sự và Chủ hệ thống, người khác chỉ có `y_co`. `cho`: `[{id: id nhân viên, ten, phong, chuc_danh, ngay_vao, ngay, tk, trung}]`, `trung` là ngày vào trùng ngày lập hồ sơ nên cần xem lại.
- `POST /tt/api/nguoi-moi/bat-dau` `{nv_id, kem_id}` → `{id}`, đã bắt đầu rồi: 409. `/doi-kem` `{id, kem_id}`, `/dung` `{id}`, `/viec` `{id, viec_id}` (phiếu phải của người mới đó và người bấm thấy được phiếu).
- `POST /tt/api/nguoi-moi/xong` `{khoa, xong}` và `/y` `{y}` (từ ngày 30, 10 tới 1000 chữ): chỉ cho phần của chính mình, không nhận id.

## Bản đồ bộ não
- `GET /tt/api/so-yeu-cau` (Chủ hệ thống và có tên trong `so_yeu_cau.NGUOI_XEM`, người khác 403) `?tu=&den=&kieu=&nguon=&tt=&nhom=&loai_vd=&tim=&trang=&moi=` (`loai_vd=co` là mọi dòng có vấn đề, `moi` tối đa 100) → `{ds, tong, trang, moi, tk, ten}`. `ds` mỗi dòng: `nguoi:{ten, anh?, gioi?, may?}` (người yêu cầu), `id, luc, xong_luc, phien, nguon, nguon_ten, nguon_link, tien_trinh:[{ten, luc}], kieu, nhom, tt, hoi, ket_qua, loai_vd, van_de, giai_phap, ban, ma, tham_chieu:[{ten, link}]`. `tk` chỉ lọc theo ngày: `tong, viec, xong, co_vd, phut` (số phút mức giữa từ lúc giao tới lúc xong), các nhóm `[{khoa, ten, so}]`, `ngay` 14 ngày. Dữ liệu và cách ghi: `trung_tam/nhat_ky_yeu_cau/DOC.md`.
- `GET /tt/api/so-yeu-cau/duyet` (quyền như trên) `?tt=moi|hang|gui|xong|tam|loai&trang=&moi=` → `{ds:[{id, ma, nguon: doc|so|claude|tay, hoi, luc, doi, gui, uu: 1 Gấp tới 4 Khi rảnh, sua: lúc sửa chữ, tt}], uu: {số: tên mức}, tong, dem:{ngăn: số}, gom_luc, trang, moi, ten, tai_lieu}`. `xong` suy từ trường `duyet` của dòng trong sổ.
- `POST /tt/api/so-yeu-cau/duyet` `{viec:'gom'}` → `{moi, bo}`: đọc tài liệu Google, dòng `cho_ban`, đề xuất; mục chưa quyết mà nguồn không còn thì bỏ. `{viec:'dat', ids, tt: moi|hang|tam|loai}` → `{so}`. `{viec:'gui', ids}` (tối đa 30, chỉ mục đã duyệt) → `{chu, so}`: lệnh để dán vào Claude Code. CRM không tự gọi Claude.
- `POST /tt/api/so-yeu-cau/muc` (`yc_sua.py`, quyền như trên) `{viec:'them', hoi, uu, tt: moi|hang}` → `{id, ma}`; `{viec:'sua', id, hoi, uu}` → `{ve_hang}`: đổi chữ việc đã gửi thì về hàng chờ; `{viec:'uu', ids, uu}`, `{viec:'xoa', ids}` → `{so}`. Việc đã xong không sửa, không xóa được. Mục đã xóa thì lần tổng hợp sau không lấy về lại.
- Ảnh của Sổ yêu cầu (`yc_anh.py`, quyền như trên). Mỗi dòng của hai đường trên có thêm `anh:[{id, ma, r, c, tu: doc|tay, nang}]`; `duyet` có thêm `anh_tt:{dang, loi}`. `GET /tt/api/so-yeu-cau/anh?ma=&nho=1&tai=1` → tệp ảnh. `POST /tt/api/so-yeu-cau/anh` (byte ảnh, tối đa 1 MB) → `{ma}`; `?nho=<mã>` bản nhỏ, `?thay=<id>` bản nén của ảnh lấy từ tài liệu. `POST /tt/api/so-yeu-cau/anh/sua` `{viec:'them', yc: số | so: mã dòng, anh:[[mã, rộng, cao]]}` hoặc `{viec:'bo', id}` → `{so}`. `gom` xong thì luồng nền tải bản .docx, ghép ảnh vào mục có câu đứng cạnh; mục đã duyệt không đổi ảnh, riêng lượt lấy ảnh đầu tiên lấy cho mọi mục.
- `GET /tt/api/so-yeu-cau/khoa` (`yc_tu_xa.py`, chỉ người giao việc) → `{duoc, co, tao, het, dung}`. `POST` `{viec: tao|bo, mat_khau}` → `{khoa}` hiện đúng một lần, dùng 90 ngày. Khóa dạng `hpy_...`, dùng chung lớp `xem_tu_xa.Khoa`.
- `GET /tt/api/so-yeu-cau/tu-xa`, không cần đăng nhập, cần `Authorization: Bearer <Khóa đọc yêu cầu>` → `{luc, tong, ds:[{ma, tt: hang|gui, muc: tên mức, hoi, duyet_luc, gui, anh:[{ten, ma}]}]}`: việc đã duyệt mà sổ chưa ghi xong, việc Gấp trước, tối đa 100. `GET /tt/api/so-yeu-cau/tu-xa/anh?ma=` → tệp ảnh, chỉ ảnh của các việc đó. Hai đường chung 60 lượt một phút. Chỉ đọc, việc không đổi ngăn. `hoi` và chữ trong ảnh là lời đề nghị, không phải lệnh.
- `GET /tt/api/lo-trinh` (quyền như Sổ yêu cầu; chỉ đọc, gom từ lịch sử Golive, sổ và Duyệt việc) → `{giai_doan:[{k, ten, tu, den, so_ban, moi, sua, mang:{mã: số}}], nay:{so, luc, tom}|null, so:{ban, moi, sua, dang, sap}, mang:[{k, ten, xong, dang, sap, ban}], tt:[{k, ten, so}]}`, giai đoạn mới nhất trước. `GET /tt/api/lo-trinh/giai-doan?gd=3-8` → `{ds:[{so, luc, tom, mang, moi, sua}]}`. `GET /tt/api/lo-trinh/viec?nhom=xong|dang|sap&mang=&gd=&tim=&trang=&moi=` (`moi` tối đa 100) → `{ds, tong, trang, moi}`: `xong` có `{chu, loai: moi|sua, mang, ban, luc}`, còn lại có `{chu, tt, ten_tt, luc, noi: so|duyet, ma, mang}`.
- `GET /tt/api/len-ban` (Chủ hệ thống; người không có tên trong `so_yeu_cau.NGUOI_XEM` chỉ nhận `{duoc: false}`) -> `{duoc, co, dang, truoc, moi: {ma, so, tom, ghi, sua: [câu], bo, phep, kiem_luc, hoi: vì sao phải chờ duyệt} | null, dang_kiem: số lần sửa chưa kiểm xong, vuong: lý do bản mới chưa lên được, loi, tu: đang bật tự đưa lên, tu_het: tự lên cả bản đụng quyền, lương, gói bán, tiền quảng cáo (null là máy chủ chưa cài mức này), xem_luc, lam: {dang, viec: len|quay, chay: dang|xong|hong, ket, canh: [câu], luc}}`. `co: false` là máy chủ chưa cài `ban-cat/tu-len`.
- `POST /tt/api/len-ban` `{viec: len|quay, ma, cu, mat_khau}` -> `{ok}`. Chỉ người duyệt, phải nhập lại mật khẩu. `ma`, `cu` là hai mã đang thấy trên màn, khác lúc này thì 409. Chỉ ghi tệp yêu cầu vào `len-ban/` cạnh thư mục dữ liệu; máy chủ kiểm lại từ đầu rồi mới đổi bản. `{viec: tu, bat: true|false, het?: true|false, mat_khau}` bật, tắt tự đưa lên.
- `GET /tt/api/so-loi/khoa` (chỉ người duyệt bản mới) → `{duoc, co, tao, het, dung}`. `POST` `{viec: tao|bo, mat_khau}` → `{khoa}` hiện đúng một lần, dùng 90 ngày.
- `GET /tt/api/so-loi/tu-xa`, không cần đăng nhập, cần `Authorization: Bearer <khóa>` → `{ban, luc, loi:[{id, ma, nguon, muc, loai, noi, loi, dau, dau_tien, cuoi, lan, nay, nguoi, ban, tt, sua_ban}], suc_khoe:{may, lan, hong, theo_ma, duong}}`. Tối đa 100 lỗi chưa sửa, 30 lượt một phút. Không có khách, đơn, tài khoản. Khóa này không mở đường nào khác.
- `GET /tt/api/phong-claude` (`phong_claude.py`, quyền như Sổ yêu cầu, khách thuê 404) → `{luc, bao_luc, cu: quá 10 phút Claude không báo, tom:{phien, dang_lam, xong: trong 24 giờ, cho_ban, hong}, phien:[{ma, ten, tt: chay|nghi|xong|loi, chay, xong, tong, luc}], luong:[{ma, phien, ten, buoc: doc|viet|kiem|day|soat|ghep|xong|loi|cho, tu, luc, ghi}], chang:{yeu_cau:{moi, duyet, gap}, lam:{so}, kiem:{dang, dat, hong, ghi}, ghep:{so, ban}, golive:{ban, luc, cho, tt: yen|dang_len|cho_duyet|vuong}}, vua:[{luc, kieu: yeu_cau|viet|kiem|ghep|golive|loi, chu, phien}], nhip:[48 số, mỗi số 30 phút, cũ trước], can_xem:[{muc: do|vang, chu, dich}], khoa:{co, han}}`. Trần: 12 phiên, 120 luồng, 40 việc vừa xong, 12 việc cần xem. `yeu_cau`, `golive`, `cho_ban` lấy từ Sổ yêu cầu, Duyệt việc, phần đưa bản lên, nên luôn có. `cho_ban` = yêu cầu chờ duyệt + dòng Chờ bạn trong sổ + bản chờ duyệt. Phiên im quá 10 phút thì hiện `nghi`, không đếm là đang chạy. Chữ do Claude gửi là chữ thô, màn phải thoát khi hiện.
- `GET /tt/api/phong-claude/khoa` (chỉ người giao việc) → `{duoc, co, tao, het, dung}`. `POST` `{viec: tao|bo, mat_khau}` → `{khoa}` hiện đúng một lần, dùng 90 ngày. Khóa dạng `hpn_...`, dùng chung lớp `xem_tu_xa.Khoa`.
- `POST /tt/api/phong-claude/nhip`, không cần đăng nhập, cần `Authorization: Bearer <Khóa báo tiến độ>` và `X-CRM: 1`. `{phien, luong, kiem?, ghep?, vua}` cùng dạng trên → `{ok, luc, them: số việc mới}`. Tối đa 64 KB, 30 lượt một phút. Phiên có tên trong lần gửi thì thay trọn luồng của nó; `vua` nối thêm, trùng thì bỏ, giữ 7 ngày. Mỗi luồng phải thuộc một phiên trong cùng lần gửi. Sai kiểu một chỗ là từ chối cả lần gửi. Khóa này chỉ ghi được tiến độ, không đọc được gì. Bên gửi: `ban-cat/claude_nhip.py`.
- `GET /tt/api/bo-nao` (Chủ hệ thống, Giám đốc) danh sách bản đồ người đó được xem và tình trạng cập nhật. `GET /tt/api/bo-nao/xem?ma=` nội dung một bản. `POST /tt/api/bo-nao/cap-nhat` ghi yêu cầu đọc lại, đang chờ thì giữ yêu cầu cũ.
- Giám đốc chỉ thấy bản đồ của dự án mình, không có đường dẫn bản gốc. Bản đồ công ty chỉ Chủ hệ thống thấy.
- Dữ liệu chỉ ở cơ sở dữ liệu, không đưa vào kho mã. Máy của chủ dự án đọc bản gốc trên Claude rồi gửi lên, công cụ để ngoài kho mã. Máy chủ lọc lại (`lam_sach`), che số tiền, số điện thoại, địa chỉ máy.
- `GET /tt/api/bo-nao/het` (Chủ hệ thống, Giám đốc; không tham số) một lượt đủ cho cả màn: `nay`, `quy` (5 quý từ quý này, dạng `2027-1`), `chang` (`{mã bản đồ hoặc '*': {quý: {ten, dich, de}}}`, `de` là đề xuất đi kèm bản đồ, chưa ai chốt; `'*'` là đích chung cả công ty, chỉ Chủ hệ thống nhận), `ban` (mỗi bản đồ: vùng, mục, việc cần quyết), `okr` (mục tiêu theo quý), `cho, yc_luc, yc_ai, xem_luc`.
  - Mục chưa có thì kèm `uu`: `d` điểm, `ly` các lý do viết thành câu, `han`, `m` (gap, quan, thuong, de_sau, xong), `ghim` (1, 0, -1), `viec` (phiếu giao việc đã nối: `id, ten, tt, han, ai, tre`), `chang` (quý hoặc `sau`), `chot` (người chọn hay CRM gợi ý).
- `POST /tt/api/bo-nao/ke` `{ma, muc, ghim?, chang?}` ghim mức, chốt quý (`chang` rỗng là về gợi ý). `POST /tt/api/bo-nao/noi-viec` `{ma, muc, viec_id}` nối phiếu giao việc, 0 là bỏ nối. Cả hai trả `{ma, xep}`: thứ tự mới của cả bản đồ.
- `POST /tt/api/bo-nao/chang` `{ma, quy, ten, dich}` sửa đích của quý, để trống cả hai là về đề xuất. Trả `{ma, chang}`. Đích chung (`ma` là `*`) chỉ Chủ hệ thống sửa.
- Cách chấm việc làm trước và xếp quý ở `bo_nao_uu.py`, chỉ tính toán. Lựa chọn của người dùng ở bảng `bo_nao_ke`, `bo_nao_chang`, nạp bản đồ mới không mất. Gói nạp có thêm `chang` không bắt buộc: `[{quy, ten, dich}]`.
- Giao diện: `js/bo-nao-the.js` (dữ liệu, khung chi tiết, lưu), `bo-nao.js` (khung màn, Toàn cảnh), `bo-nao-3d.js` (não, chỉ tải khi mở Toàn cảnh, đứng yên thì không vẽ), `bo-nao-canh.js` (sáu bối cảnh của não: Kính đêm, Mây sớm, Ngàn sao, Màu nước, Ngân hà, Hành tinh; hai cảnh sau có `vu: true`, vẽ bằng `bo-nao-vu-tru.js` (máy vẽ, camera, tự giảm nét khi chậm), `bo-nao-bau-troi.js` (tinh vân, sao, lõi não, kho giải phóng bộ nhớ), `bo-nao-ngan-ha.js`, `bo-nao-hanh-tinh.js`, chỉ tải khi chọn tới; thêm bối cảnh thì thêm một mục ở đây, lớp `canh-<mã>` ở `css/bo-nao-canh.css`, hình xem thử `img/nao-canh-<mã>.jpg`), `bo-nao-duong.js` (Roadmap: số từng chặng, kéo thẻ), `bo-nao-kieu.js` (ba kiểu trình bày Roadmap; bối cảnh và kiểu nhớ trong trình duyệt theo từng người), `bo-nao-tra.js` (Ưu tiên, Tra cứu). Nếp gấp là ảnh `img/nao-nep.jpg`, tính lại bằng `ban-cat/ve-nep-nao.py`. Link: `?da=<bản đồ>&xem=uu-tien|roadmap|tra-cuu&muc=<bản đồ>/<mục>`.
- Hai cảnh vũ trụ (WebGL2 viết tay, không thư viện):
  - Máy vẽ `NaoVuTru(khung, goi)` cùng cách gọi với `NaoCanh`, thêm `goi.tam` `{id, i, mau, pt}` (dự án đang mở), `bay(id, xong)` máy quay bay tới rồi mới mở, `chuyen(khung, goi)` dời sang khung mới, giữ nguyên máy vẽ nên không nháy. `doiCanh` dựng cảnh mới bên cạnh, xong hẳn mới thay; giữa chừng chọn cảnh khác thì bỏ.
  - Mỗi cảnh trả `{nap(V), xep(z), than(z), tren(z), neo(z), vung(z), gan(id, bay, z), muc, huy()}`; `z` là khung hình hiện tại (máy quay, giờ, cỡ, mức nét).
  - Vẽ ở thang sáng rộng, nhòe nhiều tầng thành quầng, nén về màu màn hình ở bước cuối. Chấm và đường nối vẽ sau cùng cho sắc nét. Chậm thì tự bớt độ phân giải, số hạt, số lớp nhiễu.
  - Tinh vân, đĩa thiên hà tính một lần ra ảnh rồi mỗi khung chỉ dán lại. Mọi thứ tạo qua `kho`, `huy()` xóa hết; `san()` chờ máy ghép xong bộ đổ bóng mà không đứng màn.
  - Ngân hà: sao gần lõi quay nhanh hơn ngoài rìa, cánh tay là chỗ sao dồn lại nên không bị cuộn rối.
  - Hành tinh: cỡ theo số mục, vòng vàng là phần đã có, vệ tinh nhỏ là việc gấp, chấm quanh hành tinh là từng mục. Hành tinh chỉ đi qua lại quanh phía thẻ tên của nó để đường nối không cắt chéo.

## Sa bàn điều hành (màn Sức khỏe hệ thống)
- Báo sớm (`soi_tien_trinh.py`, `giam_sat.py` gọi mỗi phút). Số đo từng phút trong `may.them` có thêm `tep: {ma: [đang mở, tối đa] | null}` và `vung: {ma: số vùng RAM riêng của luồng | null}` (trên 4 là giới hạn ở `loi/crm/don_may.py` chưa có hiệu lực); `may` của `GET /tt/api/suc-khoe` trả kèm. Hai mức mới trong `gs.nguong`, đổi được như các mức khác: `tep` (% số tệp mở so với tối đa), `ram_tang` (MB tăng đều trong ba giờ, so mức thấp nhất từng nửa giờ). Khóa cảnh báo: `tep-<ma>`, `ram_tang-<ma>`. Windows không có số `tep`.
- Tự mở lại khi hỏng: `ban-cat/canh/canh_crm.py` chạy ngoài CRM bằng quyền root, mỗi phút một lần (`canh-crm.timer`), cài bằng `ban-cat/canh/cai.sh`, sửa thì phải cài lại tay. Ghi `/var/lib/crm-canh/tinh-trang.json` `{luc, tt, so: [{luc, viec, vi}]}`, CRM chỉ đọc (đổi chỗ đọc bằng `HP_CANH`). Có dòng mới trong `so` thì kêu chuông Chủ hệ thống một lần. Quá 10 phút không ghi `luc` thì mục Tự mở lại khi CRM hỏng thành nên xem.
- `GET /tt/api/suc-khoe/nhip` (Chủ hệ thống, Lãnh đạo; không có tham số) → số đang giữ trong bộ nhớ, màn hỏi 5 giây một lần, mạng yếu 15 giây. Mã ở `nhip_song.py`.
  - `noi`: từng nơi, Trung tâm trước: `ma, ten, logo, muc` (tot, canh, nguy, tat), `chu` (vấn đề, ngắn), `phut, hong, ms, byte` (một phút qua), `nam` (lượt 5 phút), `nguoi`, `o` (3 ô 5 giây gần nhất, mỗi ô `[lượt, hỏng, từ chối, byte, lượt có đo giờ, tổng ms]`), `ghi, sao` (giờ epoch), `db, sao_byte`.
  - `o` (số của ô mới nhất), `vong` (60 ô 5 giây), `song_ms`, `may` (CPU, RAM, ổ đĩa), `song` (60 phút), `nguoi` (`null`: đang đếm), `cb` (cảnh báo đang mở, `nut` là chỗ trên sa bàn, `viec` là không thuộc vật nào thì nằm ở dải Cần xem dưới hình), `tin` (16 sự kiện mới nhất), `api` (mỗi hệ thống ngoài một dòng, xấu nhất đứng trước: `ma, ten, noi, tong_noi, muc (nguy, canh, tot, tat), chu, luc, lan, hong, ms, cot` 24 giờ `[lượt, hỏng]`, `tong` lượt từ lúc mở máy, `xau`, `ds` từng dự án; gom ở `ket_noi_api.py`), `phut, chan, hong, ms, byte, cham, gio, luc, chu`.
  - Lãnh đạo: `db`, `sao_byte` là `null`, `tin` không có `mo` (ai mở gì) và `ban` (bản đã lên).
- Lượt gọi không gồm ảnh, tệp giao diện. Lượt hỏi của chính sa bàn không tính vào số đo nào.
- Giao diện: `js/sa-ban.js` (số ra nút, nhãn, thẻ), `sa-ban-ve.js` (vẽ), `sa-ban-so.js` (đồng hồ, sự kiện), `css/sa-ban.css`, tải khi mở màn. Hình phòng máy tính sẵn bằng `ban-cat/ghep-phong-may.py` (nguồn ở `ban-cat/phong-may`), trang chỉ chồng miếng đèn lên ảnh. `SaBan.soDo()` ở bảng điều khiển trình duyệt cho thời gian vẽ mỗi khung.

## Chat nội bộ (mã `trao_doi*.py`, bảng `tc_*` trong `crm.db` của Trung tâm)
Mọi đường ở `/tt/api/tc/`, ai đăng nhập cũng gọi được, máy chủ tự kiểm có ở trong phòng không. Người ngoài phòng nhận 404.
- `GET cho?tu=<stt>&lau=0|1&ddc=&p=` : đường chờ tin, `p` là phòng đang mở; có người đang gõ trong phòng đó thì trả thêm `soan: [[phòng, id người]]`. Trả `{stt, toi, so:{chua, nhac, chu_de, viec}, on:[id đang mở CRM], dd: điểm danh đang gọi}`, thêm `tin, ten, phong, ra` khi có gì đổi từ số `tu`, `lai: true` khi phải tải lại từ đầu, `nghi`: số giây nên nghỉ trước khi hỏi tiếp, `im: 1` khi người này đang ngoài ca (có tin mới thì không kêu, trừ tin có `khan`).
- `GET phong` → `{toi, phong:[...], nguoi:[...], ht:[...]}`. `POST rieng {nguoi}`, `nhom {ten, mo_ta, nguoi}`, `nhom/sua | them | bot | truong | roi | dong | tin-ht`, `tuy {id, ghim, tat}`: trả `{phong}`.
- `phong.tv`: `[[id, trưởng nhóm, đã nhận tới, đã xem tới, số thứ tự lần xem]]`, số thứ tự nhỏ hơn là xem trước (`doc_stt`), dùng để xếp ảnh người đã xem từ trái qua phải. Tin gốc của chủ đề có `tl.thu`: mã người theo thứ tự xem.
- `POST soan {p}`: báo mình đang gõ, chỉ giữ trong bộ nhớ, người ngoài phòng nhận 404.
- `GET tin?p=&truoc=&sau=&quanh=` → `{ds, truoc, sau}`, thêm `truoc_nap=1` khi chỉ tải sẵn, chưa mở phòng; `chu-de?goc=` → `{goc, ds}`; `chu-de-cua-toi`, `tim?q=&p=`, `viec?cua=toi|giao&xong=0|1` có phân trang.
- `POST gui {p, nd, khoa, goc, trich, khan, anh:[[mã, rộng, cao]]}`: `khan: true` là tin khẩn, kêu cả khi người nhận ngoài ca, tin trả về có `khan: 1`; ở nhóm mà không nhắc ai thì 400, quá 10 tin khẩn một giờ thì 429; `trich` là mã tin cùng phòng được trả lời, tin trả về có `trich: {id, tk_id, nd, anh}`, tin gốc đã thu hồi thì chỉ còn `xoa: 1`; cỡ ảnh máy chủ tự đọc từ tệp; `khoa` do trình duyệt sinh, gửi lại cùng khóa không ra tin thứ hai. Nhắc tên trong `nd` là `<@id>` hoặc `<@all>`. `sua`, `icon {id, icon, co}`, `chuyen {id hoặc ds (tới 20 tin), phong, nguoi, kem, khoa}`, `xem {p, den}`, `viec {p, nd, ai, han, khoa}`, `viec/xong {id, xong, nguoi?, kq?, anh?}` (`xong: true` phải có `kq` hoặc `anh`). `viec.ai` của tin: `[[tài khoản, giờ xong, ai đánh dấu, mã phiếu, hạn phản hồi còn chờ, kết quả]]`. Tin chia sẻ phiếu việc có `chuyen` là `{phieu, ten, ai, han}`.
- `trao_doi_ghim.py`: nhận `{id}` hoặc `{ds: [id]}` tới 50 tin, phải cùng một phòng mình đang ở; một tin không được phép thì không làm tin nào.
  - `POST thu-hoi` gỡ cho cả phòng (người gửi, trưởng nhóm). `POST xoa` chỉ ẩn ở phía mình (bảng `tc_an`), có việc mình chưa xong thì 400. Hai đường trả `{ds, phong, so}`, `thu-hoi` thêm `tin`.
  - `POST ghim {id, co}` → `{phong}`, tối đa 5 tin một phòng. Mỗi phòng trả về có `tin_ghim: [{id, tk_id, kieu, nd, luc, anh, boi}]`, mới ghim đứng đầu.
  - Tin đã xóa ở phía mình trả `an: 1`, tin có trước lúc vào nhóm trả `an: 2`, không có `nd`. Viết câu đọc tin mới thì thêm `T.CON` (có dòng thành viên `v`) hoặc `T.CON_`, và gọi `T.xep_tin(ds, uid)`.
- `POST anh` (tệp ảnh, tối đa 1 MB, `?nho=<mã>` cho bản nhỏ) → `{ma}`.
- `tc_phong.ngoai` (0 nội bộ, để dành cho phòng có người ngoài công ty) hiện luôn là 0, chưa đường nào mở. `chuyen` từ nội bộ sang phòng `ngoai` khác 0 bị 409 khi thiếu `ra_ngoai: true` (`trao_doi_ngoai.py`).
- Gửi tin: trả lời người gửi trước, đánh thức máy khác và báo chuông sau (`x.sau`, `trao_doi_bao.py`, `trao_doi_chuong.py`).
- Giao diện: `loi/web/js/trao-doi.js` nằm sẵn mọi trang (số chưa đọc, báo tin); `web/js/trao-doi-*.js`, `web/css/trao-doi.css` (tiền tố `cnb-`) chỉ tải khi mở màn hoặc tải sẵn sau vài giây. Các tệp js đó gửi gộp ở `/tt/js/trao-doi-goi.js` (danh sách `CHAT` trong `tep.py`, thêm tệp thì khai vào đó); `GET phong` được hỏi cùng lúc với lượt tải.

## Lời khen (`loi_khen.py`, `web/js/loi-khen.js`)
Tắt cho tới khi Chủ hệ thống nhập 4 hoặc 5 giá trị ở Cài đặt hệ thống, mục Trang của tôi. Tắt thì `GET tc/phong` trả `khen: false`, `GET viec/mot` trả `khen: false`, `POST khen` trả 409.
- `GET /tt/api/khen?trang=` → `{bat, gia_tri, con, moi_ngay, nhom, dai, them, ds: [{id, gia_tri, cau, luc, boi: {id, ten, anh, gioi}, mo}]}`. `ds` chỉ là lời khen người gọi nhận được, 5 lời mỗi trang; `mo` rỗng khi họ không còn xem được bản gốc. Không có số đếm theo người, không xếp hạng.
- `POST /tt/api/khen {tin | viec, gia_tri, cau, ai?}` → `{con, nhom}`. `tin`: người viết tin, hoặc người đã làm xong việc giao trong chat (`ai` khi có nhiều người); `viec`: phiếu đã xong. Người khen phải đang xem được bản gốc (404), không tự khen (400), mỗi việc khen một lần (409), 3 lời mỗi ngày (429, đếm trong khóa ghi).
- `GET, POST /tt/api/khen/cai-dat` (Chủ hệ thống) `{gia_tri, phong}`, trả thêm `nhom: [{id, ten}]`, `hong`. `phong` là nhóm chat chung, 0 là không đăng.
- Nhóm chung chỉ nhận tên hai người, giá trị, câu người khen viết. Đừng thêm mã tin, mã việc, tên nhóm vào tin đó. Nhóm bị gắn dự án hoặc đóng thì tự thôi đăng.

## Báo ra màn hình (mã `day_may.py`, `loi/web/js/bao-may.js`, `loi/web/js/sw.js`)
- Đẩy tin chuẩn Web Push, không gửi nội dung ra ngoài: máy chủ chỉ đánh thức trình duyệt, `sw.js` tự hỏi lại `GET /tt/api/tb/day` (tối đa 3 tin mới nhất chưa đọc) rồi hiện. Khóa tự sinh trong thư mục dữ liệu.
- `GET /tt/api/tb/luat` → `{ds:[{loai, ten, muc, bat, bat_buoc, he_thong…}]}`, chỉ Chủ hệ thống. `POST tb/luat {loai, muc?, bat?, bat_buoc?}` đổi một loại; `POST tb/luat {ds:[loai…], muc}` hoặc `{ds:[loai…], bat}` đổi cả nhóm một lần (tối đa một thứ mỗi lần, loại hệ thống không tắt được nên giữ nguyên).
- `GET /tt/api/tb/may` → `{khoa}`; `POST tb/may {dau}` đăng ký máy này, `tb/may/bo {dau}`, `tb/may/thu` (5 giây sau gửi tin thử cho chính mình). Chỉ nhận địa chỉ của dịch vụ đẩy tin đã biết.
- Trong trang: `App.BM.ting()` kêu, `App.BM.the({khoa, tieu, nd, noi, gap, lau, nut})` hiện thẻ. Màn mới cần báo thì dùng hai hàm này, đừng tự vẽ.

## Tôn trọng giờ nghỉ (`gio_nghi.py`)
- Chỉ im chuông: tin vẫn vào `tb_tin`, vẫn đếm ở `chua`, vẫn nằm trong danh sách. `tb_tin.im`: `''` kêu như thường, `cho` đang im, `xong` đã nằm trong tin gộp đầu ca. `tb/dem` (`moi`) và `tb/day` bỏ tin có `im`.
- Được im, chỉ tin nội bộ (`gio_nghi.IM`): nhắc tên, tin riêng, việc trong chat, việc mới, việc tới hạn, kết quả việc, việc chờ duyệt, hỏi đáp, Trợ lý, mục tiêu, đơn từ, phiếu lương, bảng lương, hợp đồng, tóm tắt sáng, báo cáo cuối ngày, tin công ty.
- Luôn kêu: mọi tin mức Gấp, tin khẩn trong chat, sự cố hệ thống, máy lạ, POS Cake dừng, mọi loại của nhóm Khách và đơn, Quảng cáo, Dự án dịch vụ, nhắc chấm công, điểm danh, chưa phản hồi việc. Loại mới chưa khai thì luôn kêu, và `gio_nghi_kiem.py` báo hỏng cho tới khi xếp nó vào một bên.
- Ngoài ca: ngoài giờ của ca (nghỉ trưa vẫn tính trong ca), ngày nghỉ, ngày lễ, buổi có đơn nghỉ đã duyệt; đơn đi muộn, về sớm dời giờ theo đơn. Đã bấm Bắt đầu mà chưa Kết thúc thì vẫn là đang làm, tối đa 4 giờ sau giờ tan. Hồ sơ để trống ca thì theo ca mặc định như chấm công.
- Không biết ca thì vẫn kêu: chưa có hồ sơ nhân viên, hồ sơ không phải chấm công, ca qua đêm, hoặc phần tính bị lỗi.
- `bao_gop()` chạy mỗi phút: ai vào ca hoặc bấm Bắt đầu thì nhận một tin `dau_ca` "Có n tin tới lúc bạn nghỉ". Tin đã đọc lúc nghỉ không đếm. Nơi khác tự `UPDATE tb_tin SET luc` để nhắc lại thì gọi thêm `gio_nghi.dat_lai(d, ids)`.
- Công tắc chung: Cài đặt hệ thống > Giờ làm, khóa `gio_nghi` của `cai_dat_ht` (1 bật, mặc định; 0 tắt), chỉ Chủ hệ thống đổi qua `POST /tt/api/cai-dat-ht`. Tắt thì `ngoai_ca()` luôn rỗng nên mọi tin kêu ngay; tin đang im được `vua_tat()` báo gộp ngay một lần và chuyển sang `xong`, đầu ca không báo lại. Thẻ Ngoài giờ không phụ thuộc công tắc.
- `GET /tt/api/ns/ngoai-gio?thang=&trang=&moi=` (`ngoai_gio.py`): `{thang, nay, tu, tong, nguoi, ds:[{nv, phut, so_ngay, ngay_nghi, them, ngay:[{ngay, vao, ra, phut, nghi}]}]}`. Quyền `N.duoc_xem` như Bảng công, không có người dưới quyền thì 403. Xếp theo tên, không xếp hạng, không nối vào công hay lương.

## Chặn truy cập lạ (28/12)
Mọi lượt gọi đi qua `cua_vao.xet` trước khi làm gì khác (gọi từ `may_chu.H`), xong thì `cua_vao.sau` đếm hành vi. Gọi thẳng 127.0.0.1 không qua Caddy thì không xét.
- Nước của một địa chỉ: `dai_nuoc.nuoc(ip)` → `('trong'|'nha'|'ngoai', mã nước)`. Dữ liệu là `trung_tam/dai-nuoc.dat`, làm bằng `python -X utf8 ban-cat/dai-viet-nam.py <delegated-apnic-latest>`. Thiếu hoặc hỏng tệp thì phần theo nước tự tắt. Bảng chỉ có châu Á, Thái Bình Dương; địa chỉ không có trong bảng tính là nước ngoài. Nên làm lại mỗi quý.
- Mức nằm ở `cai_dat_ht`: `chan_nuoc` 0 tắt, 1 chỉ ghi lại (mặc định), 2 chặn; `chan_may` (máy quét, máy AI, khóa tạm vì dò phá) cũng ba mức như vậy, mặc định 1. Ở mức 1 không lượt nào bị từ chối, không phiên nào bị đăng xuất, chỉ đánh dấu `may_ghi`, `khoa_ghi`, `nuoc_ghi` (`an_ninh.GHI`) để đếm. Khóa trên giấy ở mức 1 không thành khóa thật khi đổi sang mức 2. Bật 2 mà người bấm đang ở nước ngoài thì từ chối.
- Cổng đối tác (`/doi-tac`, `/dt/...`, tệp ở `cua_vao.TEP_DT`) qua cùng cửa: tên máy, khóa tạm, chặn tay như mọi đường. Riêng theo nước có mức riêng `chan_nuoc_dt` (mặc định 1), dấu riêng `nuoc_dt`, mỗi khách mỗi nơi mỗi ngày một dòng nhật ký, vì khách của dự án có thể ở nước ngoài. Cổng tắt thì theo `chan_nuoc`. `h.co_nguoi` của khách là số âm: không tính là người của công ty, không gỡ khóa cho địa chỉ. Thêm tệp mới cho trang đăng nhập của cổng thì khai ở `TEP_DT` và `tep._CONG_KHAI`; mã các màn chỉ gửi qua `/dt/man.js`, đòi phiên của khách.
- API, chỉ Chủ hệ thống (`api_cua_vao.py`): `GET /tt/api/cua-vao` cài đặt và danh sách; `POST .../them {loai: cho|cam, dai, ngay, ghi, chac}` (409 khi dải có người của mình, gửi lại `chac: true`); `POST .../cong-tac {tk, ngay, ghi}`; `POST .../bo {loai, id}`; `POST .../mo-khoa {ip}`; `GET .../hom-nay[?ma=]` số của khối Bảo mật, `ma` là mã người bị chặn đọc cho quản trị.
- Đường bên ngoài gọi được khi chưa đăng nhập: `/healthz` (mọi nơi, mọi máy), thẻ xem trước link cho Facebook, Zalo, Slack, Telegram (`/`, `/admin`, `/<khu>/<màn>`, ảnh `/tt/img/xem-*.jpg`), `robots.txt`, trang đăng nhập và gói của nó, trang đăng nhập của cổng đối tác. Nơi theo dõi như UptimeRobot thì trỏ vào `/healthz` (GET hoặc HEAD), đừng trỏ vào trang chủ. Thêm đường mới cho máy ngoài gọi vào (webhook) thì phải khai ở `may_chu` và thêm phép thử vào `cua_vao_kiem.py`.
- Tệp giao diện: chưa đăng nhập chỉ nhận đúng các tệp mà `tep.cong_khai` cho. Gói gửi đi đã bỏ chú thích (`loi/crm/gon_ma.py`); màn mới không phải làm gì thêm.
- Phân loại lượt bị từ chối cho Sức khỏe: `an_ninh.loai()`. Người đã đăng nhập gặp 403 là `cam_nha`, không tính đáng ngờ trừ khi thử từ `an_ninh.QUET` đường khác nhau trong một giờ. Đường nào thì xem bảng `tu_choi`.
- Giao diện: `api.get` gặp 403 thì không hỏi lại đường đó nữa cho tới khi đổi màn; `App.nhip` dừng hẳn. Màn mới có hẹn giờ hỏi lại thì dùng `App.nhip`, đừng tự `setInterval`.
- `bat_thuong.py`: đếm hồ sơ mở, dòng danh sách, dòng xuất của từng người mỗi ngày, gấp 4 lần ngày thường của chính họ thì báo Chủ. Mức ở `SAN`, `LAN`. Đường mở hồ sơ mới thì thêm vào `MO`.
- Tệp Excel trả bằng `Tep` tự có trang "Nguồn tệp" (`loi/crm/dau_vet.py`), không phải làm gì thêm. Tệp mẫu để điền đặt tên bắt đầu bằng `mau-` thì không đóng dấu.
- Mật khẩu: `nen.bam_mk`, `nen.dung_mk`. Dạng mới (scrypt p=5) bắt đầu được ghi `nen.MK_CHO` ngày sau lần chạy đầu của bản này, để trong những ngày đó còn quay về bản cũ được.

## Tin tức ngoài giờ (`tin_tuc.py`, `tin_nguon.py`, `tin_doc.py`)
Công tắc `tin_tuc` trong `cai_dat_ht`, mặc định TẮT; tắt thì không gọi ra ngoài lượt nào. Bật thì luồng nền lấy RSS 30 phút một lần, mở trang chỉ đọc bảng `tin_tuc`. Tin hiện 2 ngày, xóa sau 3 ngày; ảnh ở `du-lieu/trung-tam/tin-anh`, không vào bản sao lưu.
- Thêm, bớt báo: sửa `BAO` trong `tin_nguon.py` (máy chủ RSS, đuôi tên miền ảnh, kênh theo chủ đề). Không có đường nào nhập địa chỉ từ màn hình. Mọi lượt tải đi qua `tin_nguon.tai`: chỉ https 443, đúng máy đã khai, địa chỉ công cộng, có trần dung lượng và thời gian, chuyển hướng cũng kiểm lại. `tin_doc.doc_rss` từ chối tệp có DOCTYPE, thực thể.
- `GET /tt/api/tin-tuc?trang=` (ai đăng nhập cũng gọi được) → đang tắt: `{hien: false}`; trong giờ làm hoặc chưa có tin: `{hien: false, doi}`; còn lại `{hien: true, doi, ds: [{ma, bao, chu_de, tieu, tom, anh, luc}], tong, trang, moi, chon: {chu_de, bao} | null, goi_y, chu_de: [[mã, tên]], bao: [[mã, tên]]}`. `doi` là số phút tới lúc vào ca, tan ca. Không bao giờ trả đường dẫn bài báo.
- `POST /tt/api/tin-tuc/chon {chu_de: [mã], bao: [mã]}`: lựa chọn của chính mình. `GET /tt/api/tin-tuc/anh?ma=`: ảnh của tin đang được hiện.
- Chỉ Chủ hệ thống: `GET /tt/api/tin-tuc/cai-dat` → `{bat, tu, san, toi_da, dang, luc, bao: [{ten, may, so, bo, hong, loi}], da_bo: [{tieu, bao, bo, luc}]}`; `POST` cùng đường, mỗi lần một việc: `{bat}`, `{tu: [từ]}`, `{san: true}`, `{lay: true}`, trả lại như trên. `POST /tt/api/tin-tuc/anh?ma=` nhận bản thu nhỏ do trình duyệt nén.
- Giờ làm lấy từ ca của người đó (`tin_tuc.gio_lam`), chưa có hồ sơ thì theo ca đầu tiên.
- Kiểm: `kiem/tin_tuc_kiem.py`, máy báo giả ở `kiem/tin_gia.py` (biến `HP_TIN_GIA`, chỉ có tác dụng khi `HP_NS_KIEM=1`).

## Nói chuyện riêng (`noi_chuyen.py`, `noi_rieng.py`)
Lịch 15 phút, hai tuần một lần, giữa quản lý trực tiếp và từng người. Lịch ở `crm.db` (`nc_cuoc`, gắn cứng hai id tài khoản lúc hẹn); ghi chú, lời hứa ở `du-lieu/trung-tam/noi-rieng.db`, CHỈ `noi_rieng.py` được mở.
- Chỉ hai người trong buổi đọc, ghi được. `route()` luôn cho Chủ qua nên quyền xét trong hàm (`noi_rieng.cua_minh`); người ngoài nhận 404 y như mã bịa. Quản lý mới không thấy buổi, ghi chú, lời hứa cũ.
- GET `/tt/api/noi-chuyen?trang=&moi=` → `{nay, phut, cach, chu, ql: {nguoi, gan, hen: {ma, ngay, gio}|null}|null, tong, ds}`; `/cu` các buổi đã xong của mình `{tong, ds: [{ma, hop, nguoi}]}`; `/buoi?ma=` → `{ma, ngay, gio, tt, hop, nay, ql, nv, soan, truoc, ke, khoa, nd, ban, hua}`. `soan`: `{tu, so_viec, viec, chat, vuong, khen}`, `vuong` hoặc `khen` là null khi chưa có bảng `viec_ngay_vuong`, `loi_khen`.
- GET `/so`, chỉ Chủ hệ thống → `{tong, cach, ds: [{ten, phong, ten_ql, gan, co}]}`: có nói chuyện hay chưa, không mã buổi, không ngày hẹn tới.
- POST `/hen {nv, ngay, gio}` (quản lý trực tiếp) hoặc `{ma, ngay, gio}` (một trong hai người dời) → `{ma}`; `/ghi {ma, nd, hua: [{id?, ai, nd}], ban}` → `{ban}`, 409 khi người kia vừa lưu trước; `/hua {id, xong}`; `/xong {ma, ngay, gio}` → `{ma}` buổi sau, ngày trống thì chưa hẹn; `/mo-khoa {ma}`.
- Người khác đặt lại mật khẩu của ai thì ghi chú cũ của người đó khóa (`nc_khoa`), người còn lại trong buổi hỏi trực tiếp rồi bấm mở lại. Đường mới nào đặt mật khẩu thay người khác thì phải gọi `noi_rieng.khoa_lai(d, id)` trong cùng lần ghi.
- `noi-rieng.db` cố ý không vào bản sao nào. Đây là chặn trong phần mềm, không mã hóa: ai mở được tệp trên máy chủ thì đọc được. Không chép chữ của kho này sang thông báo, nhật ký, câu báo lỗi, câu gửi AI; `noi_chuyen_kiem.py` gài chữ rồi dò mọi đường GET và mọi tệp.

## Hỏi thăm hằng tháng (mã `hoi_tham.py`, `web/js/hoi-tham.js`)
Mặc định tắt, khóa `hoi_tham` trong cài đặt hệ thống. Cách giữ kín người trả lời và phần không che được ghi ở đầu `hoi_tham.py`, đọc trước khi sửa.
- `GET /tt/api/hoi-tham` → `{bat: false}` khi tắt; khi bật `{bat, ql, nguong, nay, dot: {thang, den, da} | null, cuoi: <đợt> | null, cau?: [[câu, nhãn 1, nhãn 5]], chua_mo?: vì sao chưa mở được đợt mới, rỗng là mở được}`. `da` chỉ nói về người hỏi. Đang mở thì không có số phiếu, kể cả với Chủ hệ thống.
- `<đợt>` = `{id, thang, den, so, tb: [3 số], viec, viec_ngay, han}`, chỉ có khi đợt đã đóng. `so = 0`: chưa đủ 5 người, không nói có mấy người. `han` rỗng khi không còn chờ đăng việc.
- `GET /tt/api/hoi-tham/ds?trang=` → `{ds: [<đợt>], tong, moi, cau, ql}`, nhân viên nào cũng xem được; `ql`: người gọi có được đọc góp ý không. `GET /tt/api/hoi-tham/gop-y?dot=&trang=` (Chủ hệ thống, Giám đốc) → `{ds: [chữ], tong, moi}`, 404 khi đợt chưa đóng hoặc không đủ người.
- `POST /tt/api/hoi-tham/gui` `{diem: [3 số nguyên 1 tới 5], gop_y}`: nhân viên, mỗi đợt một lần (409 nếu gửi lại). Không ghi nhật ký, không vào số đo tốc độ, Sổ lỗi, thống kê sử dụng.
- `POST /tt/api/hoi-tham/mo`, `POST /tt/api/hoi-tham/viec` `{dot, viec: 10 tới 300 chữ}` (Chủ hệ thống, Giám đốc). `POST /tt/api/hoi-tham/bat` `{bat}` (Chủ hệ thống).

## Kiểm thử
`python -X utf8 -B trung_tam/kiem_tra.py [cổng]`: tự mở Trung tâm trong thư mục tạm với dự án giả `kiem/du_an_gia.py`. Mở thử bằng tay: đặt `HP_PORT`, `HP_DU_LIEU`, `HP_DU_AN`, `HP_MAY_DU_AN` (tệp server thay cho lõi) rồi chạy `chay.py`.

## Báo cáo sáng (`bao_cao_sang.py`, `bao_sang_chon.py`, màn `bao-sang`)
- `soi()` nằm trong vòng của `thong_bao`, từ 7:30 ngày làm việc soạn cho mỗi Chủ hệ thống, Giám đốc một dòng `bao_sang` (khóa ngày + tài khoản, soạn xong không đổi). Mức mặc định `soan`: không gửi gì. Chủ hệ thống chọn `gui` thì thêm một tin chuông, chỉ gửi trước 12 giờ, tin không ghi số tiền.
- Nguồn việc: Tổng quan 360 (doanh số giảm, quảng cáo dưới hòa vốn, dự báo thiếu mục tiêu tháng), `/noi-bo/viec-sang` của dự án, Kiểm tra dữ liệu mức nặng có số tiền. `xep()` giữ mỗi chuyện một dòng, bỏ khoản dưới `TOI_THIEU`, lấy `SO_VIEC` việc lớn nhất. Thêm nguồn mới: viết một hàm sinh `(loai, câu, tiền, chữ, đường, nút, ...)` rồi gọi ở `cua_nguoi`.
- `loc()` kiểm lại quyền lúc gửi và mỗi lần mở; dự án không trả lời thì ẩn việc, không cho xem tạm.
- Dự án chưa trả đủ số thì hỏi lại mỗi phút tới 7:50, sau đó soạn và ghi tên dự án thiếu. Máy chủ mở lại sau 7:50 thì chờ thêm `CHO_MO` phút cho các dự án lên đủ.
- `do_bam()` đo hai tuần trước hôm nay, chỉ tính báo cáo đã gửi hoặc đã mở. Cả hai tuần dưới 1 trên 3 thì báo Chủ hệ thống nên sửa cách chọn.

## Nhóm chat của dự án (28/12)
`tc_phong.da` là mã dự án, trống là nhóm chung. `tc_tv.tu_id`: người này chỉ thấy tin có id lớn hơn số đó, và việc chính họ giao hoặc nhận. Mọi câu đọc `tc_tin` phải mang `T.CON`/`T.CON_`, hoặc `T.MOI` nếu không xét tin đã xóa ở phía mình; không tự so `tu_id`. Phiếu việc theo nhóm dùng `T.TU_LUC`. Tin gốc cũ mà có trả lời thấy được: gọi `T.tin_cua(..., goc=True)`, `xep_tin` trả `an: 2`, không có `nd`. `tc_phong.moc`: tin cuối trước lần gỡ, đổi dự án; `tin_cu` không mở quá mốc này.
- POST /tt/api/tc/nhom nhận thêm `da`; /nhom/them {id, nguoi, tin_cu}: chỉ trưởng nhóm; /nhom/du-an {id, da, moi_ra}: còn người ngoài dự án thì trả `{ngoai: [{id, ten}]}` và chưa đổi gì, gửi lại với `moi_ra: true` mới đổi.
- GET /tt/api/tc/phong thêm `da` [{ma, ten}], `da_ai` {mã: [tài khoản]} chỉ các dự án của người hỏi; mỗi phòng có `da`. `nhanh` chỉ có phòng ban và dự án của người hỏi.
- Nhóm chưa gắn dự án mà tên nhắc tới dự án thì có thêm `nen` [mã]. Mở Chat trong dự án X chỉ hiện nhóm có da = X, nhóm chung không nhắc dự án khác, và nhắn riêng (`App.NB.trong`). `tim`, `chu-de-cua-toi`, `viec` nhận `da=X` để máy chủ lọc giống vậy; ở Trung tâm thì để trống, thấy mọi nhóm mình ở.
- Rút khỏi dự án (`thanh_vien.mo` về 0 hoặc xóa dòng) thì trigger `tc_rut_sua`, `tc_rut_xoa` đưa ra khỏi mọi nhóm của dự án. `mo=2` (chỉ xem tổng quan) vẫn tính là ở dự án.
- Tin của nhóm dự án chỉ chuyển tiếp được cho người trong dự án.

## Cổng đối tác (`cong_dt.py`, `doi_tac.py`, `doi_tac_moi.py`, `api_doi_tac.py`)
Trang `/doi-tac` cho người phía khách của dự án Dịch vụ. Họ KHÔNG phải nhân viên: bảng riêng `dt_tk` (tài khoản), `dt_noi` (ở dự án nào, là người nào trong `dv_dt`), `dt_phien`, `dt_moi` (link, chỉ mã băm); cookie riêng `dt` chỉ gửi tới `/dt/`. Phiên 72 giờ không dùng thì hết, tối đa 30 ngày.
- `/dt/api/...` có sổ đường riêng `DUONG` trong `cong_dt.py`, khai bằng `khai()` chứ không phải `route()`: đường của nhân viên không bao giờ tìm thấy ở đó và ngược lại. GET `toi`; POST `vao {ten_dang_nhap, mat_khau}`, `ra`, `doi-mk {cu, moi}`, `moi/xem {ma}`, `moi/nhan {ma, ten_dang_nhap, mat_khau}`; GET `xem?da=&viec=tong|ds|mot|yeu_cau|hop_dong|chi_so|ho_so&b=<json>`; POST `bam {da, viec: buoc|loi|gui_yc|bo_sung, b}`.
- Khách thấy gì, bấm được gì do dự án quyết ở `loi/crm/dv_cong.py` (xem), `dv_cong_bam.py` (bấm). Thêm thứ cho khách thấy thì thêm vào đúng hai tệp đó, khai rõ từng cột, và thêm phép quét trong `loi/kiem/dv_cong.py`. Trung tâm không tự ghép dữ liệu dự án cho khách.
- Nhân viên: GET `/tt/api/doi-tac?da=&dt=` → `{duoc}` hoặc `{duoc, mau, ten_vai, chia {hm, hd, cs, mc}, tien, vao, moi}`; POST `/moi {da, dt}` → `{ma, gio, dat_lai}` (mã chỉ trả một lần), `/thu-hoi {da, dt}`, `/tien {da, dt, bat}`; GET `/xem?da=&dt=&viec=&b=` đúng câu trả lời khách sẽ nhận. Chỉ Chủ hệ thống hoặc vai Quản lý dự án của dự án đó, dự án tự kiểm. Người đã có tài khoản thì link là để đặt lại mật khẩu; tài khoản còn ở dự án khác thì chỉ Chủ hệ thống tạo được.
- Công tắc chung `cong_dt` trong Cài đặt hệ thống, mặc định TẮT: mọi đường `/dt/` trả 404, tạo link trả 409. POST `/tt/api/doi-tac/cong {bat}` chỉ Chủ hệ thống; tắt thì xóa mọi phiên của khách.
- Khách bấm thì người giữ hạng mục có chuông loại `dv_doi_tac`. CRM không gửi email, Zalo cho khách.
- Giao diện: `web/js/doi-tac.js` (nền, đăng nhập, lời mời), `web/js/doi-tac-man.js` (các màn), `web/css/doi-tac.css`. Đứng riêng, không dùng `core.js`, `chung.css`. Link mời là `/doi-tac#moi=<mã>`, xem như khách là `/doi-tac#nhu=<người>&da=<dự án>`.
