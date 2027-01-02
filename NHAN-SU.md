# Nhân sự trong CRM Hải Phong: hợp đồng chung (đợt 1)

Công ty khoảng 10 người, 5 phòng (Marketing, Sale, Vận hành, Media, IT). Trước đây điểm danh qua Slack. Đợt 1: hồ sơ, chấm công, đơn từ, bảng công. Đợt 2: bảng lương, vai Kế toán và Giám đốc. **Chưa làm: hoa hồng tự tính theo đơn (chờ quy định), căn cước, tài khoản ngân hàng.** Chưa nhập lương thật lên máy chủ khi bản sao lưu chưa mã hóa.

## Kế thừa, không làm lại
Phần Nhân sự nằm trong Trung tâm (`trung_tam/`), dùng lại nguyên: đăng nhập, phiên, vai hệ thống, `nen.route`, `nen.nhat_ky`, `core.js`, `bieu-do.js`, `chung.css`. Đọc `trung_tam/DOC.md`, `KHUNG-CHUNG.md`, `loi/THIET-KE.md` trước khi viết màn. Mẫu màn ngắn: `trung_tam/web/js/nhat-ky.js`; mẫu ngăn kéo và biểu mẫu: `trung_tam/web/js/nhan-su.js`. `core.js` và `chung.css` không sửa.

## Tệp
| Mảng | Máy chủ | Màn (id) | Kiểu | Bài kiểm, cổng |
|---|---|---|---|---|
| Nền (đã xong) | `ns_nen.py` | `ns-chung.js` | `ns-chung.css` | `ns_nen_kiem.py`, `ns_quyen_kiem.py` |
| 1 Hồ sơ | `ns_ho_so.py` | `ns-ho-so.js` (`nhan-vien`, `ho-so-toi`) | `ns-ho-so.css` tiền tố `nh-` | `ns_ho_so_kiem.py` 8721 |
| 1 Kiêm nhiệm | `ns_kiem_nhiem.py` | khối "Vị trí" trong `ns-ho-so.js`, nhãn `NS.kiem`, `NS.phong` trong `ns-chung.js` | `.nh-vt`, `.ns-kiem`, `.ns-kn` | `ns_kiem_nhiem_kiem.py` 8726 |
| 1 Chức danh | `ns_chuc_danh.py` | `ns-chuc-danh.js` (hộp trong `nhan-vien`, ô chọn `NS.oChuc`) | `.nh-cd`, `.nh-gom` | `ns_chuc_danh_kiem.py` 8734 |
| 2 Chấm công | `ns_cham_cong.py`, `ns_nhac_cham.py` | `ns-cham-cong.js` (`cham-cong`) + `loi/web/js/cham-nhanh.js`, `nhac-diem-danh.js` | `ns-cham-cong.css` tiền tố `nc-` | `ns_cham_cong_kiem.py` 8722, `ns_nhac_cham_kiem.py` |
| 3 Đơn từ | `ns_don_tu.py` | `ns-don-tu.js` (`don-tu`) | `ns-don-tu.css` tiền tố `nd-` | `ns_don_tu_kiem.py` 8723 |
| 4 Bảng công | `ns_bang_cong.py` | `ns-bang-cong.js` (`bang-cong`) | `ns-bang-cong.css` tiền tố `nb-` | `ns_bang_cong_kiem.py` 8724 |
| 5 Bảng lương | `ns_luong.py`, `ns_luong_soat.py` | `ns-luong.js` (`bang-luong`, `phieu-luong`) | `ns-luong.css` tiền tố `nl-` | `ns_luong_kiem.py` 8725 |
| 6 Điểm danh, lịch sử lỗi | `ns_diem_danh.py`, `ns_loi_ngay.py` | `ns-loi.js` (tab trong `cham-cong`, `bang-cong`) + `loi/web/js/diem-danh.js` | `ns-loi.css` tiền tố `nx-`, `diem-danh.css` tiền tố `dd-` | `ns_diem_danh_kiem.py` 8733 |
| 8 Điểm, thứ hạng, bậc | `ns_diem.py`, `ns_diem_tc.py`, `ns_diem_cai.py`, `ns_diem_ghi.py`, `api_ns_diem.py` | `ns-diem.js` (`thu-hang`), `ns-diem-ve.js`, `ns-diem-phieu.js`, `ns-diem-cai.js` | `ns-diem.css` tiền tố `dg-` | `ns_diem_kiem.py` |

Các tên này đã khai sẵn ở `may_chu.py`, `tep.py`, tạo tệp là tự nạp. Lỗi ở `ns_nen.py`, `ns-chung.*`: báo lại, chỉ tự sửa nếu một hai dòng và chắc chắn (đọc lại ngay trước khi sửa; chạy lại `ns_nen_kiem.py`).

## Luật cứng
1. **Quyền kiểm ở máy chủ, từng lần gọi.** `N.la_hr(u)` = chủ, nhan_su: mọi thứ. `lanh_dao`: xem hết công và đơn, không sửa, không duyệt (trừ người dưới quyền trực tiếp của mình). Người quản lý (`cap_duoi`): xem và duyệt người dưới quyền, không xem hồ sơ riêng (địa chỉ, SĐT, ngày sinh, hợp đồng). Nhân viên: chỉ của mình. Dùng `N.duoc_xem`, `N.duoc_duyet`, `N.can_hr`, `N.nhan_vien(id, xem)`. Người không được thấy thì trả 404, không lộ tên.
2. **Không ai tự duyệt đơn hay tự sửa công của mình**, trừ Chủ hệ thống.
3. **Không xóa công, đơn, hợp đồng**: thay bằng `bo=1`, `huy`. Mọi việc sửa của người khác phải ghi `nen.nhat_ky(uid, 'Việc', 'chi tiết')`, sau khi ra khỏi `N.ghi()`, không ghi SĐT, địa chỉ.
4. **Tháng đã chốt không đổi được**: gọi `N.chan_chot(tu, den)` trong `N.ghi()` trước mọi thay đổi chạm công (chấm, sửa giờ, duyệt hoặc rút đơn, ngày lễ).
5. Giờ lấy từ `N.gio()` / `N.nay()` của **máy chủ**, không bao giờ tin giờ máy người dùng.
6. Số công, trễ, phép chỉ lấy từ `N.tinh`, `N.tong`, `N.chuan`, `N.phep`. Không tự tính lại ở nơi khác, kể cả giao diện.
7. `x.q`, `x.body` luôn kiểm bằng `N.ngay`, `N.hh`, `N.thang`, `nen.chuoi`, `nen.so_nguyen`. Danh sách dài phân trang ở máy chủ (`trang`, `moi` 10/20/50/100).
8. API đặt ở `/tt/api/ns/...`. Trả `{ds, tong}` cho danh sách. Người trong danh sách trả bằng `N.gon([...])`.

## Trải nghiệm
- **Mỗi màn trả lời một câu trước**: Chấm công = "tôi đã vào ca chưa"; Đơn từ = "đơn nào chờ tôi"; Bảng công = "hôm nay ai vắng, ai trễ"; Nhân viên = "ai đang làm, việc hồ sơ nào sắp tới hạn".
- Việc làm mỗi ngày phải xong trong một chạm trên điện thoại. Nhân viên 390 và 360 px là chính; quản lý dùng máy tính 1366.
- Chữ đời thường, không gạch ngang dài, không emoji. Báo lỗi nói luôn cách sửa.
- Trước khi chốt một lựa chọn, tự hỏi "có cách gọn hơn không", chọn rồi làm, ghi lý do một dòng trong báo cáo. Không hỏi lại trừ khi bế tắc.

## Chức danh
Danh sách chung ở bảng `chuc_danh(id, ten, cap 1..5, phong_id, an)`. Hồ sơ và kiêm nhiệm vẫn lưu tên (không đổi dạng trả về), nhưng `CD.chuan` chỉ nhận tên có trong danh sách, đang dùng; tên cũ của chính người đó thì giữ được. Không liên quan tới quyền. API, chỉ HR:
- `GET ns/ho-so/chuc-danh`: `{ds: [{id, ten, cap, phong_id, phong, an, so, kiem, nguoi}], la: [{ten, so, kiem, nguoi, phong, goi_y}], chua, tong, cap}`; `la` là tên gõ tay từ trước chưa có trong danh sách.
- `POST ns/ho-so/chuc-danh` `{id?, ten, cap, phong_id, an}` trả `{id, doi}`: đổi tên thì mọi hồ sơ đang giữ đổi theo.
- `POST ns/ho-so/chuc-danh/gom` `{ds: [{ten, sang: id | 'moi'}]}` trả `{so}`: xếp tên gõ tay, sai một dòng thì không dòng nào đổi.

## Mảng 1: Hồ sơ
- `GET ns/ho-so?tim&phong&tt&trang&moi` (HR): danh sách; `tt`: lam (mặc định, đã tới ngày vào làm), sap_vao (có hồ sơ, chưa tới ngày vào; số ở trường `sap_vao`), nghi, thu_viec, sap_het. Ô Đang làm, Người theo phòng và cột quân số hôm nay cùng một số. Kèm `nhac`: hợp đồng hết hạn trong `cai_dat.nhac_hd` ngày hoặc đã quá hạn mà chưa có bản mới, thử việc sắp hết, sinh nhật 7 ngày tới (chỉ ngày tháng), việc nhận hoặc nghỉ việc chưa xong, tài khoản CRM chưa có hồ sơ. `DEM['ho_so']` = hợp đồng cần xử lý + việc chưa xong (0 nếu không phải HR).
- `GET ns/ho-so/mot?id` (HR; `id` trống = của mình, bỏ `ghi_chu`): đủ thông tin, hợp đồng, tài sản, việc, phép (`N.phep`).
- `POST ns/ho-so/luu` (HR): tạo hoặc sửa; mã tự sinh kế tiếp nếu trống; nối tài khoản chưa có ai nối; chặn quản lý vòng tròn, chặn tự làm quản lý của mình; đổi `ngay_vao` không đụng công cũ. Tạo mới sinh sẵn việc nhận người (Ký hợp đồng, Tạo tài khoản CRM và cấp quyền, Bàn giao thiết bị, Giới thiệu quy trình phòng, Hướng dẫn chấm công và xin nghỉ).
- `POST ns/ho-so/toi`: nhân viên tự sửa SĐT, email, địa chỉ, người liên hệ khẩn.
- `POST ns/ho-so/tu-tai-khoan` (HR): tạo hồ sơ hàng loạt cho tài khoản chưa có hồ sơ (chọn ai, phòng nào, ngày vào).
- `ns_tu_ho_so.py`: thêm tài khoản thì tự có hồ sơ (ngày vào là hôm nay, chưa có phòng); vai Chủ thì `cham=0`. Đổi vai sang Chủ thì thôi chấm công, rời vai Chủ thì phải chấm lại. Đã có hồ sơ cùng tên chưa nối thì chỉ báo để nối tay.
- `POST ns/ho-so/nghi-viec` (HR; ngày, lý do, giao cấp dưới cho ai) và `/di-lam-lai`. Tự sinh việc nghỉ việc (Thu hồi thiết bị, Khóa tài khoản CRM và giao lại khách, Bàn giao công việc, Chốt công và phép còn lại, Rút quyền Drive, Slack, trang bán hàng). Tài khoản CRM tự khóa từ 0 giờ ngày sau ngày làm cuối, xem dòng dưới; còn khách thì đưa liên kết sang màn Tài khoản (`#nhan-su?id=<tài khoản>`) để chia lại. Quản lý nghỉ thì cấp dưới chuyển sang người được chọn, trưởng phòng bỏ trống.
- **Tự khóa khi hết ngày làm** (`ns_nghi_khoa.py`, vòng nền `nghi_khoa_nen.py`, bảng `nghi_khoa`; chủ dự án duyệt 02/01/2027). `tai_khoan.theo_phien` và đăng nhập tự chặn từ 0 giờ ngày kế tiếp, không đợi vòng nền. Vòng nền đặt `hoat_dong=0`, xóa phiên, khóa hồ sơ ở các dự án, báo Chủ và Quản trị nhân sự một lần kèm số khách cần chia lại. Không khóa: Chủ hệ thống duy nhất; Chủ hệ thống do Quản trị nhân sự ghi nghỉ (chỉ báo Chủ); người đã ghi đi làm lại. Người ghi nghỉ từ trước bản này: báo Chủ danh sách, khóa sau 24 giờ. Đã nghỉ thì `nhan-su/mo` trả 409, `ho-so/luu` không đổi được `tai_khoan_id`: phải ghi đi làm lại trước. Đi làm lại không tự mở khóa tài khoản đã khóa.
- Hợp đồng (thêm, gia hạn, bỏ), tài sản (giao, trả), việc (đánh dấu xong, thêm), phòng ban (thêm, đổi tên, trưởng phòng, ẩn; phòng còn người thì không ẩn được).
- Tệp Word, Excel, PDF (`ns_tep.py`, bảng `tep`, kho `loi/crm/kho_tep.py`): `POST ns/ho-so/tep?loai=nv|hd&id&ten` thân là nội dung tệp (HR) trả `{id, da_co?}`; `GET ns/ho-so/tep/tai?id`; `POST ns/ho-so/tep/bo` `{id}` (HR, chỉ ẩn). `ho-so/mot` thêm `tep` ở từng hợp đồng và `tep` của hồ sơ (`null` khi không được thấy). Tệp hợp đồng: HR và chính người đó. Tệp hồ sơ: chỉ HR, và HR không xem, không sửa tệp hồ sơ của chính mình. Mỗi tệp tối đa 10 MB, 50 tệp mỗi hồ sơ, mỗi hợp đồng.
- Màn: danh sách có tab, thẻ nhắc ở trên; bấm mở ngăn kéo có tab Thông tin, Hợp đồng, Tài liệu, Tài sản, Việc cần làm. Liên kết `#nhan-vien?id=`. Mục "Phòng ban" trong nút phụ.

### Kiêm nhiệm: một người, nhiều phòng, nhiều chức danh
- `nhan_vien.phong_id, chuc_danh, quan_ly_id` là **vị trí chính**. Vị trí thêm nằm ở bảng `kiem_nhiem(id, nv_id, phong_id, chuc_danh, tu, den)`; `den` trống là còn làm, còn hay hết xét theo ngày. Tối đa 10, không trùng cả phòng lẫn chức danh; cùng phòng khác chức danh thì được.
- **Đếm một lần ở phòng chính**: số người từng phòng, tổng công cả tháng, bảng lương. Cộng các phòng phải bằng cả công ty.
- **Lọc theo phòng**: danh sách nhân viên và bảng công hiện cả người kiêm nhiệm, có nhãn. Riêng bảng công theo ngày, các ô đếm gồm cả người kiêm nhiệm để khớp danh sách bên dưới. Bảng công tháng: lưới hiện cả người kiêm nhiệm, còn mọi ô số, biểu đồ và danh sách khi bấm ô chỉ tính phòng chính, nên cộng các phòng bằng cả công ty. Bảng lương chỉ theo phòng chính.
- **Không mở thêm quyền**: duyệt đơn, xem công vẫn theo quản lý trực tiếp và trưởng phòng chính. Cảnh báo cùng nghỉ xét mọi phòng. Thông báo gửi theo phòng tới cả người kiêm nhiệm, mỗi tài khoản một lần.
- Nghỉ việc thì mọi kiêm nhiệm kết thúc; đi làm lại không tự mở lại. Phòng còn người kiêm nhiệm thì không ẩn được. Bản công, lương đã chốt giữ nguyên, có thể không có trường `kiem`.
- API, chỉ HR: `POST ns/ho-so/kiem-nhiem` `{id | nv_id, phong_id, chuc_danh, tu, den}` trả `{id}` (có `id` là sửa); `POST .../kiem-nhiem/bo` `{id}`: thôi từ hôm nay; `POST .../kiem-nhiem/chinh` `{id}`: đổi chỗ với vị trí chính, trả `{bao: [câu cần báo]}`. `ho-so/luu` khi tạo mới nhận thêm `kiem: [{phong_id, chuc_danh, tu}]`.
- Dữ liệu trả về: `N.gon` thêm `kiem: [{phong_id, phong, chuc_danh}]` (đang hiệu lực); `ho-so/mot` thêm `kiem_nhiem: [{id, phong_id, phong, chuc_danh, tu, den, tt}]`, `tt`: dang, sap, cu (`cu` chỉ HR thấy); danh sách phòng, `ho-so`, `bang/ngay` có số `kiem`, danh sách phòng thêm `sap` (số người trong `so` chưa tới ngày vào); `bang/thang` có `gop.kiem`. Excel: cột "Kiêm nhiệm" ở cuối.

## Mảng 2: Chấm công
- `GET ns/cong/nay`: giờ máy chủ, ca hôm nay, đã vào, đã ra, kết quả `tinh_ngay`, 7 ngày gần nhất, đơn chờ duyệt của mình, việc nên làm (ngày thiếu giờ trong tháng chưa chốt và chưa có đơn → nút mở biểu mẫu Bổ sung giờ công).
- `POST ns/cong/cham {loai: 'vao'|'ra'}`: chống bấm đúp (cùng loại trong 60 giây thì trả kết quả cũ, không tạo dòng mới); chưa vào mà bấm ra thì từ chối và chỉ cách gửi đơn; bấm ra lại thì lấy lần cuối; ra ca trước 05:00 mà hôm nay chưa vào và hôm qua chưa ra thì ghi cho hôm qua. Lưu `ip`, `vp` (IP thuộc `cai_dat.mang_vp`, dạng IP hoặc dải CIDR; danh sách trống = mọi nơi đều `vp=1`), `may` (điện thoại hoặc máy tính, suy từ tham số giao diện gửi, chỉ để tham khảo). `chi_vp` bật mà ngoài mạng: chặn, trừ khi có đơn Làm ngoài đã duyệt hôm nay. Ngày nghỉ, lễ vẫn cho chấm, ghi chú là ngày nghỉ. Về sớm hơn ca thì giao diện hỏi lại trước khi gửi.
- `GET ns/cong/thang?thang`: lịch tháng của mình + tổng + công chuẩn; tháng đã chốt thì đọc từ `chot.du_lieu`.
- `GET/POST ns/cong/cai-dat` (HR xem, **chỉ chủ** đổi mạng văn phòng, `chi_vp`): ca làm (thêm, sửa lịch từng thứ, phút trễ cho phép, gán cho ai), IP hiện tại để bấm "Dùng mạng này làm mạng văn phòng". Sửa ca áp dụng cho cả ngày cũ chưa chốt: phải nói rõ trên màn.
- **Sửa giờ, phút trễ của ca mình đang làm** (`ns_ca_de_nghi.py`, bảng `ca_de_nghi`): người không phải Chủ hệ thống thì `viec=ca` giữ giờ cũ, tạo đề nghị và trả `{id, cho_duyet: true}`; tên ca, người làm ca vẫn lưu ngay. Mỗi ca một đề nghị chờ, gửi lại thì thay bản cũ. Chủ hệ thống tự sửa thì áp dụng ngay, nhật ký ghi tự duyệt. `GET ns/cong/ca-de-nghi` (HR, Chủ), `POST` `{id, viec: duyet|tu_choi|rut, ly_do}`: duyệt, từ chối chỉ Chủ; rút chỉ người gửi; ca đã đổi sau lúc gửi thì duyệt trả 409. Hiện ở Đơn từ > Chờ duyệt và Ca làm việc, `ns/dem` `don` của Chủ có tính.
- Màn: thẻ lớn đồng hồ (chạy bằng giờ máy chủ), một nút to Bắt đầu hoặc Kết thúc làm việc, dưới là hôm nay (vào, ra, trễ), rồi lịch tháng dạng ô. HR có tab "Cài đặt ca".
- `loi/web/js/cham-nhanh.js` + khai vào `SUA_LOI` của `gan-vao-crm.py`: trong từng dự án, ai chưa vào ca thì thanh trên có nút "Bắt đầu làm việc" bấm là xong (cả ở Trung tâm lẫn trong dự án, cùng một tệp js và css); đang làm thì thành "Kết thúc"; xong thì "Đã kết thúc 17:32", bấm mở menu (Kết thúc lại, Xin nghỉ, Bảng chấm công của tôi → `App.roi('/?toi=cham-cong')`, `/?toi=don-tu`). Chỉ hiện khi `daCo.ns` có `cham-cong`. Gọi `/tt/api/ns/...` như hàm `trungTam` trong `loi/web/js/khoi-dong.js`. Hỏng hoặc chậm thì ẩn, không được làm dự án chậm hay lỗi. Thêm hai mục vào menu tài khoản. Cũng cho Sale chỉ có một dự án vào được phần Nhân sự.

- **Chỉ chấm bằng máy tính** (người dùng quy định 26/12/2026): mọi loại bấm từ điện thoại, máy tính bảng bị từ chối 403 (`nen.di_dong` xem tiêu đề trình duyệt; giao diện gửi `may:'dt'` cho máy giả dạng máy tính như iPad), ghi Nhật ký một dòng mỗi người mỗi ngày. `cong/nay` trên di động trả `chan_may`, `nhac_dd` null: điện thoại không khóa, không tự nhắc. Đơn từ vẫn gửi được trên điện thoại.
- **Không bắt điểm danh mới dùng được CRM** (người dùng quy định ngày 02/01/2027, thay quy định 27/12/2026 che màn mọi ngày từ 05:00): mở CRM lúc nào cũng vào thẳng. `cong/nay` giữ hai trường cũ `buoc`, `nhac` nhưng luôn trống, để trang còn mở bản cũ không hỏng. Khóa cài đặt cũ `bat_buoc` còn nằm trong kho thì không ai đọc. Bấm Bắt đầu vẫn mở hộp xác nhận, có lối `Tôi quên bấm lúc đến`.
- **Nhắc nhẹ khi dùng CRM trong giờ làm** (`ns_nhac_cham.py`, `loi/web/js/nhac-diem-danh.js`, `cai_dat.nhac_dd_bat` mặc định bật, `nhac_dd_phut` 5 tới 120, mặc định 20). `cong/nay` trả `nhac_dd`: null, hoặc `{tk, viec: vao|dung, phut, khung: [[từ, tới]…], trong}`.
  - Máy chủ quyết: ngày có ca, không phải lễ, còn khung giờ chưa qua, chưa bấm Bắt đầu hoặc đang Tạm dừng, người `cham=1`, không bị chặn vì ngoài mạng, máy tính, hôm nay chưa chọn không điểm danh. `khung` đã bỏ nghỉ trưa, buổi có đơn nghỉ hoặc làm ngoài đã duyệt, và theo giờ trong đơn đi muộn, về sớm. `trong`: lúc này nằm trong khung.
  - Trình duyệt đếm phút dùng thật: thẻ đang hiện, có thao tác trong 2 phút gần nhất, trong `khung`. Số đếm ở `localStorage` `nhac-dd.<tk>`, chung cho mọi thẻ, Trung tâm và dự án; sang ngày mới, sang lần tạm dừng mới thì đếm lại. Đủ phút thì hỏi lại `cong/nay?gon=1` một lần rồi mới hiện thẻ nhỏ ở góc, không lấy con trỏ, đang mở hộp thì đợi.
  - `POST ns/cong/khong-nhac` (không nhận gì, chỉ cho chính người gọi, hôm nay): ghi bảng `khong_nhac`, trả như `cong/nay?gon=1`. Chỉ thôi nhắc, không ghi công, không tính là nghỉ. Nút X: chỉ nhớ ở máy đó trong ngày (`nhac-dd-tat.<tk>`).
  - Tin đẩy `nhac_ca` chỉ còn nhắc quên bấm Kết thúc.
- **Tạm dừng**: `POST ns/cong/cham {loai: 'dung'|'tiep'}`, bảng `tam_dung` riêng (không lẫn vào `cham`). `tinh` thêm `dung` (phút) và `dang_dung`; bớt vào `lam`, **không đổi công và lương**; phần trùng nghỉ trưa không tính hai lần. Kết thúc khi đang dừng thì đóng luôn lần dừng.

## Mảng 3: Đơn từ
- `GET ns/don?xem=toi|duyet|tat-ca&tt&loai&nv&tu&den&trang&moi`; `GET ns/don/chuan-bi`: phép còn (`N.phep`), ca, ngày lễ sắp tới để điền biểu mẫu; `GET ns/don/tinh?loai&tu&den&buoi`: số công nghỉ, phép còn sau khi trừ, ai cùng phòng cũng nghỉ những ngày đó.
- `POST ns/don/gui`: kiểm trùng đơn nghỉ cùng buổi, ngày nghỉ sẵn (0 công) thì từ chối, phép không đủ thì từ chối và gợi ý Nghỉ không lương; `sua_cong` chỉ cho ngày đã qua hoặc hôm nay, tối đa 45 ngày trước, cần ít nhất một giờ; `them_gio` 15 tới 240 phút trong ngày; đơn nghỉ cho phép ngày đã qua tối đa 7 ngày. HR gửi hộ được (`nv_id`). Đơn của Chủ tự duyệt ngay.
- `POST ns/don/duyet {ids, dong_y, tra_loi}`: duyệt nhiều đơn; từ chối phải có lý do; `N.duoc_duyet` cho từng đơn; hai người bấm cùng lúc thì người sau được báo "đã xử lý". Duyệt `sua_cong` gọi `N.dat_gio(..., 'don', ...)` trong cùng `N.ghi()`. Kiểm lại phép lúc duyệt.
- `POST ns/don/rut`: người gửi rút đơn đang chờ, hoặc đơn đã duyệt mà chưa tới ngày; HR hủy được đơn đã duyệt (kèm lý do; `sua_cong` đã duyệt thì không hủy, phải sửa công). `DEM['don']` = số đơn chờ mà người này duyệt được.
- `GET/POST ns/le` (HR): ngày lễ theo năm, nút điền sẵn các ngày cố định 1/1, 30/4, 1/5, 2/9; nhắc tự nhập Tết và Giỗ Tổ theo lịch nhà nước công bố. `GET/POST ns/phep` (HR): bảng phép cả công ty, cộng trừ phép tay có lý do, số phép năm riêng cho từng người, phép chuẩn và thâm niên. Đổi phép chuẩn thì tính từ năm nay (`cai_dat.phep_moc`), năm trước giữ mức cũ; làm ai âm phép thì 409, gửi lại `van_luu: true` mới lưu.
- Màn: tab Của tôi (thẻ phép còn, nút Tạo đơn), Chờ duyệt (duyệt ngay trên thẻ, có ngữ cảnh: phép còn, ai cùng nghỉ), Tất cả, Ngày lễ và phép (HR). Mở thẳng biểu mẫu: `#don-tu?tao=<loại>&ngay=<ngày>`. Biểu mẫu chỉ hiện ô cần cho loại đơn đã chọn, số ngày tự tính khi chọn.

## Mảng 4: Bảng công
- `GET ns/bang/ngay?ngay&phong`: từng người được xem: trạng thái, vào, ra, trễ, ngoài văn phòng, đơn liên quan (cả đơn chờ); nhóm đếm: đang làm, chưa vào, trễ, nghỉ, vắng. Người trạng thái bất thường lên đầu.
- `GET ns/bang/thang?thang&phong`: lưới người × ngày (ký hiệu `hieu`, màu theo `tt`), tổng (`N.tong`), công chuẩn, số ngày bất thường. Tháng đã chốt đọc từ `chot.du_lieu`, không tính lại.
- `GET ns/bang/o?nv&ngay`: chi tiết một ô: mọi lần chấm (kể cả dòng đã thay, ai sửa, lý do), đơn. `POST ns/bang/sua {nv, ngay, vao, ra, ly_do}`: `N.duoc_duyet`, lý do bắt buộc, qua `N.dat_gio(..., 'tay', ...)`. `{nv, ngay, bo_gio: true, ly_do}` bỏ mọi giờ của ngày (bấm nhầm) qua `N.bo_gio`: dòng cũ giữ với `bo=1`, thêm dòng `loai='bo'`.
- `POST ns/bang/chot {thang}` (HR; tháng đã qua): từ chối khi còn đơn chờ hoặc ngày thiếu giờ, trả danh sách để bấm xử lý, cho chốt vẫn nếu gửi `van_chot: true` kèm lý do; lưu JSON đủ để vẽ lại bảng và làm lương sau này (từng người: thông tin gọn, ngày, tổng, chuẩn, phép còn). `POST ns/bang/mo-chot` (chỉ chủ, có lý do).
- `GET ns/bang/excel?thang` (HR, lãnh đạo): `N.xlsx`: mã, tên, phòng, công chuẩn trong thời gian làm việc, công làm, phép, lễ, công hưởng lương, chế độ, không lương, vắng, số lần và phút trễ, sớm, làm thêm, rồi từng ngày.
- Màn: tab Hôm nay (đếm trên, danh sách dưới, chọn ngày), Tháng (lưới cuộn ngang, cột tên đứng yên, bấm ô mở chi tiết và sửa; điện thoại đổi thành danh sách người, bấm vào thấy lịch của họ), chú giải ký hiệu.

## Gợi ý xếp ca
Mã `ns_xep_ca.py`, `web/js/ns-xep-ca.js` (`xep-ca`), `web/css/ns-xep-ca.css` tiền tố `xc-`; kiểm `ns_xep_ca_kiem.py`, `loi/kiem/gio_nhan.py`. **Chỉ đọc**, không ghi ca, công, lương.
- `GET ns/xep-ca?ma`: `{ma, du_an:[{ma,ten}], sua_ca, loi, du, co, tuan, tuan_it, phut_lau, page_loi}`; `du` thì thêm `{tu, den, bo, truc, thieu_hs, chung, muc, it_tin, o:[{thu,gio,tin,truc,cho,lau,loai:thieu|thua|'',nguoi}], goi_y:[{loai,trong,tu,den,thu:[],it,nguoi,tin,truc,cho,lau}]}`. Số tin lấy từ `/noi-bo/gio-nhan` của dự án, giữ 10 phút.
- Quyền: Chủ, Nhân sự mọi dự án có nối tin nhắn; Lãnh đạo, Kế toán dự án được giao; quản lý khi ở trong dự án và có người dưới quyền ở đó. Không trả tên ai.
- Mức chung = tổng tin chia tổng giờ người trực. Lệch từ một người trở lên mới gợi ý; giờ chưa có ai trực mà từ 3 tin là thiếu; luôn để lại một người; giờ có từ 20% khách chờ lâu thì không coi là thừa. Mức chung dưới 1 tin (`it_tin`) thì không so thừa thiếu, chỉ nêu giờ chưa có ai trực.

## Mảng 6: Điểm danh ngẫu nhiên, lịch sử lỗi
Mỗi người `cham=1` đang trong ca được gọi đúng một lần mỗi ngày làm, vào phút ngẫu nhiên. Không đổi công, không đổi lương. Chưa bấm Bắt đầu, chọn Hôm nay không điểm danh, ngày nghỉ, ngoài giờ ca thì không gọi, không ghi lỗi. Mặc định **tắt** (`cai_dat.dd_bat`), thời hạn bấm `dd_phut` 3 tới 30 phút.
- Bảng `diem_danh` (một dòng mỗi người mỗi ngày). `tt`: `hen` đã chọn giờ, `goi` đang chờ bấm, `dat`, `lo` trượt, `mien` không gọi được, không tính lỗi. **Giờ hẹn là bí mật**: dòng `hen`, `mien` và cột `hen` không ra API nào, kể cả với HR và Chủ.
- `ns_diem_danh.soi()` chạy mỗi phút (`HP_DD_NHIP` giây, cho bài kiểm). Giờ gọi từ 20 phút sau lúc Bắt đầu tới trước giờ tan 10 phút, cả lượt gọi không chạm nghỉ trưa. Đang tạm dừng, đơn vừa duyệt, máy chủ vừa nghỉ quá 5 phút thì chọn lại trong phần ca còn lại. Máy chủ nghỉ trùm lên giờ hết hạn thì `mien`.
- `POST ns/dd/bam`: chỉ trên máy tính (403 trên di động), theo `chi_vp`; bấm đúp trả kết quả cũ. Trả `{moi, luc, bao}`. Hộp trên điện thoại tắt được (YC-141): nhớ ở máy đó bằng `dd-tat`, không gửi gì lên máy chủ, lượt vẫn chờ bấm trên máy tính.
- `POST ns/dd/giai-trinh {id, nd}`: chính người đó, 5 tới 500 ký tự, một lần, trong 7 ngày. `POST ns/dd/xet {id, bo: true|false, ly_do}`: theo `N.duoc_duyet`, bỏ lỗi phải có lý do, có nhật ký, báo lại người bị ghi lỗi.
- `GET ns/dd/loi?thang&nv&loai&trang&moi`: `nv` là id hoặc `toi`; `loai`: `muon|som|vang|quen|dd|cho` (`cho` = giải trình chờ xem). Trả `{thang, nay, loai, ds, tong, so: {loại: số lỗi}, tom: [{nv, ...hien_dien}], bat, gt_ngay}`; mỗi dòng `ds` có `nv, ngay, loai, vao, ra, phut|cong|thieu`, loại `dd` có thêm `id, goi, het, giai_trinh, gt_luc, bo, bo_ten, bo_ly_do, bo_luc, duoc_gt, duoc_xet`. Người thường chỉ thấy của mình.
- `POST ns/cong/cai-dat {viec: 'diem_danh', bat, phut}` (HR, Chủ). Tắt thì lượt đang hẹn, đang gọi thành `mien`.
- **Nền cho KPI hiện diện**: `ns_diem_danh.hien_dien(ds_nv, tu, den)` trả `{nv_id: {so_ngay_phai_lam, ngay_du, lan_muon, phut_muon, lan_som, vang, quen, dd_goi, dd_dat, dd_lo, dd_bo}}`; `loi_ngay(nv, tu, den)` trả từng lỗi của một người. `nv` là dòng `nhan_vien` đủ cột. Tháng đã chốt lấy theo bản chốt. Ngày phải làm chỉ đếm ngày đã qua, trừ ngày nghỉ có đơn; `vang` tính bằng công; `dd_lo` không gồm lỗi đã bỏ.
- **Để màn hình hiện ngay, không chờ nhịp 60 giây**: thêm hàm nhận `[id tài khoản]` vào `ns_diem_danh.BAO_NGAY` (gọi khi bắt đầu gọi và khi đã bấm); phía trình duyệt gọi `App.diemDanh(dd)` với `dd = ns_diem_danh.dang_goi(uid)`, dạng `{id, het, con, tong}` hoặc `null`. `GET tb/dem` trả sẵn `dd` và `dd_hoi` (đang trong ca nên thẻ ẩn cũng hỏi).

## Mảng 7: Nhắc khi lâu không thao tác, hộp thư
Mã `ns_khong_dung.py`, `gui_thu.py`, `web/js/ns-khong-dung.js`; kiểm `ns_khong_dung_kiem.py`. Mặc định **bật**, 60 phút (`cai_dat.kd_bat, kd_phut, kd_thu`). Chỉ nhắc, không đụng công, lương, lỗi.
- Lần thao tác cuối lấy từ `su_dung.py`. Chỉ tính lúc đang trong ca; không tính nghỉ trưa, Tạm dừng, ngày lễ, buổi có đơn, lúc máy chủ tắt. Mỗi quãng lặng nhắc một lần, ghi vào bảng `khong_dung`.
- `POST ns/cong/cai-dat {viec: 'khong_dung', bat, phut 15..240, thu}` (HR, Chủ). `GET ns/cong/cai-dat` trả thêm `kd_bat, kd_phut, kd_thu, thu: tình trạng hộp thư (không có mật khẩu), thieu_email: [tên]`. `GET ns/kd/lich-su?trang&moi` (HR, Chủ): các lần nhắc 30 ngày.
- Hộp thư (chỉ Chủ): `POST thu/luu {may, cong 465|587, dia_chi, ten, mk}` đăng nhập thử được mới lưu, `thu/thu` gửi thử về chính nó, `thu/bo`. Mật khẩu ứng dụng nằm trong tệp bí mật ở thư mục dữ liệu, không ra API, không nằm trong bản sao lưu.

## Mảng 8: Điểm, thứ hạng, bậc
Chấm nhân viên thật có tài khoản; bỏ Chủ, cộng tác viên, nhân sự AI, người đã bỏ ở Cách chấm. **Không trừ công, không đổi lương.** Không lấy lời khen, việc ghi trong ngày, buổi nói chuyện riêng để chấm. Chat chỉ đếm lượt, không đọc lời tin.
- Tám tiêu chí máy đo ở `ns_diem_tc.TC`, trọng số là đề xuất, sửa ở màn (`cai_dat.danh_gia`). Chủ thêm tối đa 4 tiêu chí quản lý tự chấm (mã `r1`, `r2`...). Chưa đủ dữ liệu thì `None`, chia lại trọng số; dưới 60% trọng số thì không xếp hạng. Cả công ty chưa có số ở một mặt thì mặt đó bỏ khỏi tháng, nhưng phần còn số phải từ 40% cả bộ mới xếp hạng. Nghỉ trọn ngày có đơn, trước ngày vào, sau ngày nghỉ việc: việc tới hạn và lời nhắc không tính là trễ, mốc số lượng giảm theo.
- `GET ns/diem?thang` trả `{thang, nay, chot:{luc,ten}|null, tc:[{ma,ten,icon,ts,mo_ta,tay}], trong, muc, xep_loai, bac, so_hang, bang, top, toi, ds, chu}`. `ds` chỉ gồm người được xem; mỗi dòng `{nv, tc:{ma:{may,diem,chu,sua?,ly_do?,boi?}}, tong, du, phan, xep, hang, bac:{bac,tu,tam}, len, truoc, nx, hoi, cham}`. `top` theo `bang`: `dau` (ba hạng đầu), `het`, `khong`; không kèm điểm từng mặt. Người ngoài diện chấm (cộng tác viên, tài khoản không hồ sơ) nhận `top` trống.
- `GET ns/diem/phieu?thang&nv`: phiếu đủ phần, `nhap` chỉ trả cho người được chấm. Ngoài quyền là 404.
- `POST ns/diem/chinh {thang,nv,tc,diem|null,ly_do}`, `nhan-xet {thang,nv,nd}`, `tra {thang,nv,nd}`: Chủ, Giám đốc, quản lý của người đó; không ai tự chấm mình. `hoi {thang,nd}`: chính người đó, tới 7 ngày sau khi chốt.
- Chỉ Chủ: `chot {thang, mo?, ly_do?}`, `bac {nv,bac,ly_do}`, `GET|POST cai-dat`. Chốt lưu bản chụp kèm trọng số vào `dg_chot`; mở chốt giữ dòng cũ.
- Lên bậc: số tháng chốt liền nhau đạt điểm, tính từ tháng đổi bậc gần nhất. Máy chỉ gợi ý, không tự lên, không tự hạ.
- `ns_diem_ghi.soi()` nằm trong vòng chuông: từ 9 giờ, ngày 1 tới 5 nhắc quản lý rà, ngày 4 tới 10 nhắc Chủ chốt, mỗi người một tin mỗi tháng, chỉ từ tháng bật tính năng (`dg_tu`).

## Mảng 5: Bảng lương và vai
Vai hệ thống (mỗi tài khoản một vai): `chu`; `lanh_dao` = Giám đốc; `ke_toan`; `nhan_su`; `thanh_vien`. Trưởng phòng không phải vai, là `quan_ly_id` trong hồ sơ.
| Việc | Chủ | Giám đốc | Kế toán | Nhân sự |
|---|---|---|---|---|
| Tổng quan dự án | mọi dự án | được giao | được giao | không |
| Công, đơn | hết | xem | xem, tải Excel | sửa, chốt |
| Hồ sơ nhân viên | hết | không | không | thêm, sửa |
| Mức lương | hết | xem | xem | nhập |
| Bảng lương | hết, duyệt thẳng | duyệt, trả lại, mở lại | khoản cộng trừ, trình, ngày trả | không thấy |
| Mức bảo hiểm, thuế | hết | xem | sửa | không |
| Tài khoản | hết | không | không | nhân viên thường |

Người đặt mức, người tính, người duyệt là ba người khác nhau. Không ai nhập lương của mình, trừ Chủ. Nhật ký không ghi số tiền lương. Mỗi lần tải Excel lương, công ghi một dòng (`ns_bang_cong.ghi_tai`): ai, tháng, phòng, số người, không tên nhân viên.
Trình tự: chốt công, `trinh` (lưu tổng thực lĩnh và dấu nội dung từng người), `chot`; một người đổi sau khi trình, kể cả khi tổng không đổi, thì phải trình lại. Bảng trình từ bản cũ chưa có dấu thì cũng phải trình lại. Duyệt xong lưu cả bảng và mức đóng vào `luong_chot`, không tính lại; muốn mở chốt công phải mở lương trước. Nhân viên chỉ thấy phiếu của tháng đã duyệt.
Công thức nằm ở hàm thuần `ns_luong.tinh_luong`; số luật theo tháng hiệu lực ở `QUY_DINH`, có thay đổi luật thì thêm dòng mới, không sửa dòng cũ. Công ty sửa trên màn thì nằm ở bảng `quy_dinh_luong`.
Dấu bảng trình và luật làm thêm ngày lễ trùng ngày nghỉ tuần nằm ở `ns_luong_luat.py`. Luật này mặc định tắt (tính `tl_nghi`); Kế toán hoặc Chủ xác nhận thì bảng `luat_luong` có một dòng, tính `tl_le` từ tháng ngay sau tháng đã duyệt lương gần nhất. Kiểm: `ns_luong_le_kiem.py`.
## Thử
- `python -X utf8 -B trung_tam/kiem/ns_<mảng>_kiem.py` (khung `ns_chung.May`, giờ giả bằng `m.gio()`). Bài kiểm phải có: đường đúng, từng luật cứng ở trên, gọi thẳng API bằng vai không có quyền, dữ liệu bậy, hai người bấm cùng lúc.
- Nhìn bằng mắt: `python -X utf8 -B trung_tam/kiem/ns_mau.py <thư mục tạm của bạn> <cổng 875x> 2026-12-25T15:00:00` (chạy nền), rồi `node <AGENT>/slide-crm-hai-phong/cong-cu/chup.mjs kich-ban.json <thư mục ảnh>` với `CONG=<cổng>`, `GIAY=100`. Xem đầu tệp `chup.mjs` để biết kịch bản. Màn của thành viên chỉ có một dự án mở bằng `/?toi=cham-cong` hoặc `/?o=1#don-tu`. Chụp máy tính và điện thoại, xem ảnh, sửa tới khi gọn. Không in mật khẩu thử.
- Chỉ dừng tiến trình do mình mở, theo id. Không đụng `crm-hai-phong`, `crm-an-cung`, `crm-msmile`, `crm-ban-thu`, cổng 8686, 8690, 8700, 8787, VPS. Chỉ ghi trong `crm-nhan-su` (tệp của mảng mình) và thư mục tạm.
