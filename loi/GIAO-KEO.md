# Giao kèo kỹ thuật CRM An Cung

Phần mềm quản lý khách và CSKH cho đội telesale An Cung (dầu gội, dầu xả, xịt dưỡng). Python 3.13 chỉ thư viện chuẩn + SQLite; giao diện JS thuần, không thư viện, không tải gì từ internet. PC 1366–1920px và điện thoại 390px như ứng dụng. **Quy ước giao diện, phân quyền, phân trang: `THIET-KE.md`; chỗ nào khác tệp này thì theo THIET-KE.md.** Chữ trên màn hình: tiếng Việt đời thường, ngắn, đúng dấu, không thuật ngữ, không emoji.

**Đọc trước khi viết:** `crm/core.py`, `crm/rules.py`, `server.py` (backend); `web/js/core.js`, `web/js/khoi-dong.js`, `web/css/chung.css` (giao diện). Đây là phần khung, KHÔNG sửa. Thiếu gì thì báo lại. Mỗi luồng chỉ ghi đúng các tệp được giao.

## Backend
- Mỗi API: `@route('GET','/api/...', quyen=None|'khoa'|('khoa1','khoa2'))` với `def f(x)`; `x.db, x.user, x.co('khoa'), x.body, x.q (chuỗi), x.raw`. Trả dict; báo lỗi `raise Loi('...')`. Không tự commit. SQL luôn dùng tham số.
- Quyền: danh sách ở `crm/quyen.py`. Người không có `xem_het` chỉ thấy/sửa khách mình phụ trách (`rules.lay_khach(db,id,x.user)`). Thiếu `ghi` thì mọi POST bị chặn. Bảng dưới ghi "quản lý", "sale" là theo vai trò mặc định.
- Quy tắc nghiệp vụ gọi qua `rules.py`, không viết lại.
- `hair` lưu JSON trong DB nhưng API luôn trả/nhận **mảng** khóa (`["rung","kho"]`). Ngày `YYYY-MM-DD`, thời điểm ISO giây.
- Đối tượng **khach** đầy đủ = mọi cột bảng customers + `owner_name`. Bản **gọn** = id,xung_ho,name,phone,area,source,hair,status,owner_id,owner_name,dnc,consent,created,updated + `next_due,next_title` (việc 'cho' gần nhất, hoặc null), `so_don` (đơn Giao thành công).
- **viec** = mọi cột tasks + `name,phone,xung_ho,hair,c_status,dnc,wish,solution,current_product,hair_duration,consent,consent_channel,consent_time` của khách + `owner_name`.
- **don** = mọi cột orders + `name` (tên khách), `user_name`.

### API
| API | Vào | Ra |
|---|---|---|
| GET /api/khach | q,status,owner (id hoặc `0`=chưa giao),source,hair,loc (`khong_lich`= không có việc 'cho', chưa dnc, không Sai số/Không nhu cầu),trang=1,moi_trang=50 (≤200) | {ds:[gọn], tong} mới cập nhật trước. q tìm tên không phân biệt hoa/dấu và SĐT (bỏ ký tự không phải số) |
| GET /api/khach/xem | id | {khach, lich_su:[activities+user_name, mới trước, ≤200], viec:[việc 'cho'/'tam_dung' theo due], don:[don mới trước], su_co:[incidents+assignee_name], chan_ban:[lý do]} |
| POST /api/khach/luu | id? + các trường hồ sơ (chỉ trường gửi lên mới sửa) | {id}. Trùng SĐT: `Loi('Số này đã có: <tên>, do <sale> phụ trách')`. Sale tạo thì tự phụ trách; quản lý chọn owner_id. Không nhận status, dnc, mau. consent='Từ chối' ⇒ rules.chan_lien_he. runout có và đổi ⇒ thay việc kind 'khac' tên 'Hỏi lượng còn, tư vấn bổ sung' vào 7 ngày trước runout (không sớm hơn hôm nay) |
| POST /api/khach/trang_thai | id,status,ly_do | qua rules.doi_trang_thai |
| POST /api/khach/ghi_nhan | xem rules.ghi_ket_qua | {ok} |
| POST /api/khach/ghi_chu | id,note | thêm activity type 'ghi_chu' |
| POST /api/khach/giao | ids[],owner_id hoặc chia_deu:[owner_ids] | quản lý; {so} |
| POST /api/khach/xoa | id | quản lý; xóa hẳn khách và mọi dữ liệu kèm; khách có đơn thì báo lỗi |
| GET /api/bang | owner,q | {cot:[{status, tong, ds:[gọn ≤60]}], tre:{status: số khách có việc quá hạn, tính mọi khách cùng bộ lọc; tải thêm một cột thì không có}} đủ 12 PIPELINE + 7 NGOAI_LE, đúng thứ tự; gọi rules.quet |
| GET /api/viec | tu,den,owner,kind,tt ('cho' mặc định) | {ds:[viec] theo due rồi id}. Không truyền `tu` = gồm cả quá hạn. Gọi rules.quet. ≤1000 |
| GET /api/viec/dem | | {can_lam, qua_han (quản lý: cả đội; sale: của mình), cd_v (đổi khi cài đặt đổi ⇒ tải lại /api/meta), hom_nay, quản lý: xin_giam, sao_luu_loi; sale: diem_moi} |
| GET /api/viec/hom_nay | owner (mặc định: sale=mình; quản lý= tất cả nếu trống) | {qua_han:[viec], hom_nay:[viec], sap_toi:[viec 3 ngày tới], xong: số việc xong hôm nay, chua_giao: số khách chưa có người phụ trách (sale=0)}. Thêm goi=1 (Trợ lý cuộc gọi): {ds, tong, qua_han, hom_nay, hen_sau, xong, tong_loc}, ba số giữa cộng lại bằng tong; loc=qua_han, hom_nay, hen_sau chỉ lọc ds và tong_loc |
| GET /api/viec/thang | thang=YYYY-MM,owner,kind | {ngay:{'YYYY-MM-DD':{tong,follow,cskh,goi,khac}}} việc 'cho' |
| POST /api/viec/doi | id,due | dời ngày (≥ hôm nay), ghi activity |
| POST /api/viec/them | customer_id,title,due | kind 'khac'; khách dnc ⇒ lỗi |
| POST /api/viec/huy | id | chỉ goi/follow/cskh/khac |
| GET /api/don | status,owner,q,tu,den,trang,moi_trang | {ds,tong,tien (tổng total của kết quả, trừ hủy/hoàn),dem:{status:số},tinh:{so_don,doanh_thu,doi,huy,hoan,cu,tien_cu} (phần được tính doanh thu, khớp Dashboard)} |
| POST /api/don/tao | customer_id,goi,xa,xit,discount,ship,receiver,phone,address,pay('COD'/'Chuyển khoản'),eta,note,checklist[8 true] | {id}. Máy chủ tự lấy giá từ cài đặt và tự tính. Lỗi nếu: có rules.ly_do_chan_ban, thiếu mục checklist, không sản phẩm, giảm > tạm tính, sale giảm > giam_toi_da_sale. Xong: huy_viec goi/follow, dat_tu_dong 'Đã chốt đơn', tạo việc kind 'giao' tên 'Cập nhật giao hàng đơn #id' hạn eta, lưu solution nếu khách chưa có, ghi activity type 'don' |
| POST /api/don/trang_thai | id,status,ngay (ngày nhận, khi Giao thành công; từ ngày tạo đơn đến hôm nay),reason (bắt buộc khi Hủy/Hoàn) | Chờ giao→Đang giao/Giao thành công/Hủy đơn; Đang giao→Giao thành công/Hủy đơn/Hoàn hàng; Giao thành công→Hoàn hàng. Giao thành công ⇒ rules.giao_thanh_cong; Đang giao ⇒ dat_tu_dong 'Đang giao hàng'; Hủy/Hoàn ⇒ huy_viec giao+cskh của đơn, dat_tu_dong. Ghi activity |
| GET /api/su_co | tt | quản lý thấy hết, sale thấy của khách mình; {ds:[incidents+name,phone,user_name,assignee_name]} |
| POST /api/su_co/tao | customer_id,product,lot,occurred,severity('Nhẹ'/'Vừa'/'Nặng'),description | chuyển quản lý phụ trách (quản lý active đầu tiên, ưu tiên không phải tài khoản mẫu); lưu prev_status; việc 'cho' goi/follow/cskh/khac của khách → 'tam_dung'; trạng thái 'Khiếu nại' (trừ khi dnc); việc 'su_co' cho người phụ trách hạn hôm nay. Mỗi khách chỉ một sự cố đang xử lý |
| POST /api/su_co/xong | id,resolution | quản lý; việc su_co → xong; việc 'tam_dung' → cho; các mốc đã trôi qua chỉ giữ mốc gần nhất và dời về hôm nay; trả về prev_status (nếu là 'Khiếu nại' hoặc trống thì 'Đang CSKH'); dnc thì giữ nguyên |
| GET /api/diem | user_id,tu,den | {ds:[scores+user_name,reviewer_name; points/comments là object], tb:[{user_id,name,so,diem_tb}] chỉ phiếu đã xếp loại}. Có trang thì thêm xep_loai {xếp loại: số phiếu trong kỳ}; loai=<một xếp loại> chỉ lọc ds và tong. Sale chỉ thấy của mình |
| POST /api/diem/luu | id?,user_id,call_code,call_date,points{0..9:int},comments{0..9},violation,strength,improve,commitment | quản lý. Đủ 10 điểm và violation Có/Không mới xếp loại: Có⇒'Không đạt'; ≥90 'Xuất sắc'; ≥85 'Tốt'; ≥70 'Đạt'; còn lại 'Chưa đạt'. Trả {id,total,rank} |
| POST /api/diem/xoa | id | quản lý |
| GET /api/bao_cao | tu,den,owner | xem dưới. Sale chỉ thấy số của mình |
| POST /api/cai_dat/luu | các khóa CAI_DAT | quản lý |
| GET /api/nhan_vien | | quản lý: {ds:[id,name,username,role,active,co_mk,so_khach]} |
| POST /api/nhan_vien/luu | id?,name,username,role,active,password? | quản lý. Không tự khóa/hạ quyền mình; đổi mật khẩu hoặc khóa ⇒ xóa sessions người đó. Mật khẩu ≥8 |
| GET /api/xuat/khach | | quyền khach_xuat; tệp .xlsx |
| GET /api/don/xuat_bang | cot (khóa cột cách nhau dấu phẩy, đúng thứ tự) + mọi bộ lọc của /api/don | quyền xuat_bc và don; tệp .xlsx, đơn trong phạm vi người gọi, tối đa 20.000 đơn. Cột name, receiver, phone, address, note cần thêm khach_xuat, thiếu ⇒ 403. Ghi nhật ký |
| POST /api/xuat/bang | ten, cot[tên cột], dong[[ô chữ hoặc số]] | quyền xuat_bc; đóng bảng đang xem thành tệp .xlsx, tối đa 5.000 dòng, 80 cột. Không đọc dữ liệu CRM. Ghi nhật ký |
| GET /api/xuat/cot | bang | quyền xuat_bc; {rieng, chung: {chon[], bo[]} hoặc null, dat_chung}. bang=don thêm cot [{k, ten, nhom, san}], toi_da |
| POST /api/xuat/cot | bang, chon[], bo[], chung | nhớ cột cho mình; chon trống = quên. chung=true: mặc định cả dự án, cần xem_het và ghi |
| POST /api/nhap/xem (raw, q.ten) | tệp .xlsx/.csv | {cot:[tiêu đề], dong:[{hang, name,phone,area,age,source,campaign,ad_content,note,xung_ho, tt:'moi'/'trung'/'loi', ly_do}], dem:{moi,trung,loi}} |
| POST /api/nhap/luu | dong[],chia_deu:[owner_ids],source | {so,bo_qua}. Quản lý chia cho ai cũng được, sale chỉ nhận về mình. Kiểm lại SĐT ở máy chủ |
| GET /api/mau/co , POST /api/mau/tao , POST /api/mau/xoa | | quản lý; {co:bool,so} |
| GET /noi-bo/mau | | chỉ Trung tâm gọi; {khach, don, nv, phieu, that}: số dữ liệu mẫu và số khách thật |
| POST /noi-bo/mau/xoa | {giu:[id nhân viên]} | chỉ Trung tâm gọi; xóa mọi dữ liệu mẫu, người trong `giu` chỉ gỡ dấu mẫu; trả số đã xóa |
| (mọi POST) | tiêu đề `X-Lan`: mã lượt 8 đến 40 chữ, số | không bắt buộc. Cùng người, cùng đường dẫn, cùng nội dung, cùng mã trong 10 phút thì trả lại kết quả lần trước, không ghi thêm; lượt trước còn chạy quá 10 giây: 409. Chờ tới lượt ghi quá 12 giây: 503, chắc chắn chưa lưu. Mã ở `loi/crm/mot_lan.py`, Trung tâm dùng chung |
| POST, GET /noi-bo/tang-toc | {} | chỉ Trung tâm gọi; POST bắt đầu chạy nền (đang chạy thì thôi), GET hỏi tiến độ: {dang, xong, tong, kq: null hoặc {ram:[trước,sau] MB, wal:[trước,sau] byte, man, truoc, sau (ms)}} |
| POST /noi-bo/sao-luu | {} | chỉ Trung tâm gọi; sao lưu dự án ngay |

**/api/bao_cao** ra: `{tong:{data_moi, da_lien_he, chot, doanh_thu, da_nhan_tien, so_don, tb_don, hoan_huy, khach_da_mua, khach_mua_lai, viec_qua_han}, theo_sale:[{id,name,data_moi,chot,so_don,doanh_thu,viec_qua_han}], theo_nguon:[{name,data_moi,chot,doanh_thu}], ly_do:[{name,so}], theo_ngay:[{ngay,data_moi,doanh_thu}], pheu:[{name,so}]}`. Định nghĩa: data_moi = khách tạo trong kỳ; da_lien_he = trong số đó có activity 'lien_he'; chot = trong số đó có ≥1 đơn không hủy/hoàn; doanh_thu = tổng total đơn tạo trong kỳ trừ hủy/hoàn; da_nhan_tien = phần đã Giao thành công; khach_da_mua/khach_mua_lai = toàn thời gian, khách có ≥1 / ≥2 đơn Giao thành công; ly_do = lost_reason của khách tạo trong kỳ; pheu = Data mới→Đã liên hệ→Có nhu cầu (có hair hoặc wish)→Chốt đơn→Đã nhận hàng.

### Bổ sung (bản 2). Chỗ nào khác bảng trên thì theo phần này
- Lỗi mã **409** = màn hình đang cũ hoặc cần xác nhận: hiện nguyên câu báo, cho người dùng tải lại.
- **meta** thêm: `cd_v, xung_ho[8], moc_follow{ngày:tên}, moc_cskh{ngày:tên}, quy_trinh{mua_lai, dinh_ky, hoi_lai}`, users có `mau`.
- **me** khi chưa đăng nhập thêm `co_ban_sao` (dữ liệu trống nhưng có bản sao lưu ⇒ nhắc chạy KHOI-PHUC.bat trước khi tạo mới).
- **khach** thêm cột `can_kham` (có dấu hiệu cần khám: rụng mảng, gàu dày đỏ), `gioi_thieu` (người giới thiệu), `tu_van_dau`. `khach/xem` thêm `mua:{so_lan,tong,gan_nhat}`, `can_kham:bool`.
- **khach/luu** nhận thêm `can_kham, gioi_thieu, goc:{ô:giá trị lúc mở form}`; ô đã bị người khác đổi ⇒ 409.
- **khach/ghi_nhan** nhận thêm: `next_gio 'HH:MM'`, `lost_reason` (bắt buộc khi "Không nhu cầu" với khách chưa mua và hồ sơ chưa có lý do), `consent, consent_channel, consent_time, concern, remaining, runout, solution` (lưu vào hồ sơ). "Sai số/Không nhu cầu/Từ chối" không kèm next_due. Không gửi `status` khi khách đang có đơn hoặc sự cố.
- **khach/trang_thai**: khách còn đơn chưa giao, khách đã mua: không đổi tay về các bước trước mua.
- **viec** thêm `gio` ('' hoặc 'HH:MM'), `so_lan_doi`, `muc` (mức sự cố Nhẹ/Vừa/Nặng, chỉ việc su_co). `viec/doi`, `viec/them` nhận `gio`.
- **viec/hom_nay** thêm `chua_lich` (số khách còn chăm mà không có việc; bấm vào mở `#khach?loc=khong_lich`), `xin_giam:[{id,customer_id,name,phone,user_name,discount,ly_do,created}]` (quản lý).
- **don** thêm `created_by, nguoi_tao, duyet_boi, paid_at, closed_at, cu` (đơn cũ nhập từ tệp), `dnc`. GET /api/don thêm `loc=tre|chua_thu`; `mang=viettel|vina|mobi|khac` lọc theo nhà mạng của số nhận hàng (đoán theo đầu số), mỗi đơn trả thêm `mang`, `mang_ten`; `owner` lọc theo người bán.
- **don/tao** nhận thêm `tong` (số đã đọc cho khách; lệch ⇒ 409), `ma_gui` (mã ngẫu nhiên sinh lúc mở form, giữ nguyên khi bấm lại), `them_don:true` (khách đang có đơn chưa giao, không gửi ⇒ 409), `task_id`, `consent, consent_channel, consent_time`. `ship` phải có giá trị (miễn phí = 0). eta tối đa 60 ngày. Sale không tạo được khi `settings.gia_da_xac_nhan` = false.
- **don/trang_thai** nhận thêm `tu_trang_thai` (trạng thái đang thấy trên màn).
- POST /api/don/sua {id, receiver, phone, address, eta, note} khi Chờ giao/Đang giao; quản lý: {id, delivered} khi Giao thành công.
- POST /api/don/lui {id, ly_do} quản lý: đưa đơn về bước trước khi bấm nhầm. POST /api/don/thu_tien {id, da_thu:true|false} (bỏ ghi nhận: chỉ quản lý).
- POST /api/giam/xin {customer_id, discount, ly_do}; GET /api/giam?customer_id ⇒ {phieu: null|{status:'cho'|'duyet'|'tu_choi'|'da_dung', discount, ly_do}}; POST /api/giam/duyet {id, ok:bool} quản lý.
- **diem**: tb thêm `vi_pham, yeu` (chỉ số tiêu chí yếu nhất), `yeu_ty_le` %, `tien_bo` (điểm phiếu mới nhất trừ phiếu cũ nhất, null nếu 1 phiếu); `tong`; phiếu thêm `ngay_kem` (ngày kèm lại), `seen_at`. Sale không thấy phiếu chưa chấm đủ.
- **Định nghĩa số chung** nằm hết ở `crm/doanh_so.py`: DON (đơn tính doanh thu), MUA (đếm số đơn, chỉ loại Bán), HONG (hủy, hoàn), DON_DAU, MUA_LAI (theo ngày lên đơn), han_truoc (kỳ trước cắt cùng thời điểm). Màn mới chỉ gọi, không viết lại; bài kiểm `kiem/khop_so.py` giữ các màn khớp nhau.
- **bao_cao** thêm: `co_mau`, `theo_chien_dich` (như theo_nguon), `tong.{da_noi_chuyen, da_giao, da_nhan_tien (đã ghi thu tiền), doanh_thu_mua_lai, hoan_trong_ky, tien_hoan}`, theo_sale thêm `lien_he, cuoc_goi, nghe_may, gio_phan_hoi` (giờ từ lúc có khách tới lần gọi đầu, có thể null). Doanh thu gồm phí giao. pheu: Data mới, Đã gọi/nhắn, Đã nói chuyện, Có nhu cầu, Chốt đơn, Đã nhận hàng.
- **nhap/xem** thêm `bo_cot:[tên cột không dùng]`; dòng thêm `consent,status,delivered,mua,tien,tu_choi:bool` (gửi nguyên dòng lại khi lưu). **nhap/luu** thêm `moi_ngay` (số khách mới mỗi sale gọi mỗi ngày, 0 = hết hôm nay).
- **xuat/khach** trả .xlsx. **nhan_vien/luu** thêm `giao_cho` (id người nhận khách khi khóa tài khoản).
- GET /api/nhat_ky?trang&user_id ⇒ {ds:[{viec,chi_tiet,user_name,khach,created}],tong} 50 dòng/trang. GET /api/sao_luu ⇒ {gan_nhat,so_ban,loi,thu_muc}; POST /api/sao_luu/ngay ⇒ như trên. Cả ba: quản lý.

- **khach/trang_thai** nhận thêm `lost_reason` khi "Không nhu cầu". **don/lui** nhận thêm `tu_trang_thai`.
- **kich_ban.json**: `quy_tac, khong_noi, khuyen_kham, tai_lieu, role_play`; trong từng mục: `noi_bo` (chỉ sale đọc), `ban` (lời chào bán, tự ẩn khi khách cần khám), `tim` (từ đồng nghĩa để tìm).

- **viec/hom_nay** nhận `owner, kind, lay` (số dòng mỗi nhóm, mặc định 300); trả thêm `so` = {nhóm: {loại: số}} và `qua_nv` = [{id, name, n}]. Số trên màn hình lấy từ `so`, không đếm danh sách.

- **GET /api/dashboard** (quản lý; `tu, den`): `{nay: <như bao_cao>, truoc: {tu, den, tong, theo_ngay}, can: {qua_han, su_co, xin_giam, don_tre, chua_giao, chua_thu, tien_chua_thu}}`. Số lấy từ `bao_cao()`, không tính riêng. Biểu đồ dùng `BD` trong `bieu-do.js`.

- **GET /api/cham_lai** (quản lý; `tu, den`): `{tu, den, tong:{A,B,C,M: DONG+HAN}, truoc:{tu,den,tong}, chi_tiet:{A|B|C:{theo_moc,theo_ly_do,theo_nguon,theo_nv}, riêng B thêm theo_tuoi,theo_dot}, theo_ngay:{A|B|C|M:[{ngay,khach,don_con,doanh_thu}] theo ngày chăm, chỉ ngày có chăm}, tu_dat:{so,tien}, co_mau, quy_tac:{nguoi:30,tinh_don:15,it_mau:30}}`; mỗi bảng trong chi_tiet là `[DONG]`.
  - Nhóm: A đang theo, B data nguội, C khách cũ, M data mới (chỉ để so). Không cộng chung tỷ lệ chốt của A, B, C. Kỳ tính theo **ngày chăm**, không theo ngày lên đơn.
  - DONG = `{khoa,name, khach (đã chăm), noi (nói chuyện được), tu_choi, chot (có đơn không hủy/hoàn), lan (số lần liên hệ), don (mọi đơn), don_con (trừ hủy/hoàn), giao, dang_giao, doanh_thu (chỉ đơn Giao thành công)}`. khach, noi, tu_choi, chot đếm theo khách.
  - HAN = `{den_han (khách có việc tới hạn trong kỳ, tính đến hôm nay), da_cham_han (trong số đó đã được chăm từ ngày hẹn trở đi, hoặc việc đã xong trong kỳ), viec, dung_hen (xong đúng ngày hoặc sớm hơn, `tre`=0), da_doi (đếm theo việc), chua_du (lần nói chuyện cuối chưa quá 15 ngày, chưa có đơn, không từ chối)}`.
  - theo_ly_do lấy lost_reason; trống thì lấy concern nếu trùng một mục trong LY_DO. tu_dat = đơn tạo trong kỳ không thuộc lần chăm nào (trừ hủy/hoàn, trừ đơn cũ).
- **Cột đánh dấu**: activities `nhom` (M/A/B/C, '' = không tính), `dot` (A: 1; B: đợt chăm lại, từ 2; C: số đơn đã nhận), `nghi` (B: số ngày đã nguội), `moc` (mốc follow/cskh, null = ngoài mốc); tasks `nhom` (null = chưa xét), `tre` (1 = đã quá hạn rồi mới dời hoặc hủy, do trigger `t_tre_*` trong core.py tự đặt); orders `cham_id` (activity mang lại đơn, null = không có).
- **crm/cham_lai.py** là nơi duy nhất đặt các cột trên, định nghĩa nhóm ở đầu tệp. Mọi nơi ghi activity 'lien_he' phải gọi `danh_dau(db, aid, viec, bo_don)` ngay sau đó; mọi nơi tạo đơn phải gọi `gan_don(db, oid)` sau khi đã ghi đơn và lần liên hệ; hủy, hoàn hoặc lùi đơn thì gọi `gan_lai(db, cid)` (hiện gọi trong `rules.ghi_ket_qua`, `chot_don`, `huy_hoan`, `lui_don`). Trừ: khách tự đặt, không có việc tới hạn thì không gọi danh_dau; đơn cũ nhập từ tệp (`cu`) không gắn. Dữ liệu cũ được dò lại một lần lúc mở (`nang_cap`).

### Bổ sung (bản 3)
- **me** thêm `vai_tro` (tên), `quyen[]`. **meta** thêm `vai_tro:[{id,ten,mo_ta}]`, users có `sale` (được chia khách).
- GET /api/vai_tro, POST /api/vai_tro/luu {id?,ten,mo_ta,quyen[]}, POST /api/vai_tro/xoa {id}: chỉ role quanly. Vai trò đang có người thì không xóa.
- **khach**: thêm `nhom, xep, dem, chi_id, loc=qua_han|hom_nay|khong_lich`; trả thêm `gia_tri, tam_dung`. `khach/xem` trả 20 dòng lịch sử gần nhất + `lich_su_tong`; đủ thì GET /api/khach/lich_su {id, loai, trang, moi_trang}. `xuat/khach` theo bộ lọc đang bật. GET /api/nhap/mau: tệp mẫu.
- **bang**: `giai_doan, xep, moi_trang, status+bo_qua` (tải thêm một cột). **viec/thang**: thêm `tu, den`, trả `qua_han`.
- **viec** `?muc=can_lam|qua_han|sap_toi|xong&kind&owner&trang&moi_trang`: danh sách một trang kèm số đếm. **viec/hom_nay** `?goi=1` cho Trợ lý cuộc gọi. **giam** không kèm customer_id: các phiếu đang chờ (quyền `don_giam`).
- **don**: trả thêm `tre, chua_thu, tien_chua_thu, trang, khach`, nhận `khach=<id>`. Xem một đơn: `App.xemDon({...don, dnc}, xong)`.
- **diem**: nhận `trang, moi_trang`; khi có trang trả thêm `chung, theo_thang, thang, kem`; `tb` thêm `tc[10]`. **su_co** có phân trang, `tong`. **nhat_ky** thêm `tu, den, moi_trang`.
- **bao_cao**, **dashboard** thêm `tia, san_pham, tong.giao_chua_thu, tong.gio_phan_hoi, can.khoa`, và `truoc` khi gửi `so_sanh=1`.
- **Báo cáo con**: GET /api/bao_cao/{doanh_so|khach_hang|san_pham|hieu_qua|nhan_su|hoi_thoai} (`tu, den, owner`), mỗi mục một tệp `crm/bc_<mục>.py` + `web/js/bc-<mục>.js`, đăng ký bằng `App.baoCao(id, {ten, quyen, ve})`; phần chung ở `crm/bc_chung.py`. Mốc chia nhóm khách theo ngày mời mua lại của từng dự án (`quy_trinh.mua_lai()`), không viết cứng số ngày ở báo cáo hay việc nhắc.
- **Quảng cáo chung** (màn `mkt-quang-cao`): GET /api/mkt/hieu_qua (`tu, den`) có thêm `theo_ngay: [{ngay, doanh_thu}]`, đủ mọi ngày của kỳ tới hôm nay, cộng lại bằng `tong.doanh_thu` (chỉ các đơn đã khớp camp); không có quyền `mkt_tien` thì không trả. GET /api/mkt/chi (`tu, den, trang, moi`) có thêm `theo_ngay: [{ngay, chi}]` (ngày có chi) và `theo_camp: [{id, ten, chi}]`, tính trên cả kỳ chứ không theo trang, cùng phạm vi với `tien` nên cộng lại bằng `tien`.
- **Chăm khách, Phân tích** (chỉ dự án có kết nối): GET /api/bao_cao/khach_vang, …/khach_vang/ds (nhom, trang, moi_trang); GET /api/bao_cao/tuy_chinh (ch = JSON), …/khai, …/gia_tri, …/don, …/de_xuat; POST …/luu, …/xoa. /api/khach/xem trả thêm goi_y. Xem crm/bc_tuy_chinh.py, crm/khach_vang.py.

- **Sửa đơn** (quyền don_tao, đơn Bán còn Chờ giao): GET /api/don/sua_xem?id trả đơn, món, ưu đãi, `dau`; `vi` khác rỗng là chưa sửa được món, tiền. POST /api/don/sua_hang {id, dau, dong[{ma,mau_sac,size,so_luong,gia}], discount, ship, pay, eta, receiver, phone, address, note, combo, qua, giu_ud, giu_qua, tong, hang}. `dau` cũ hoặc `tong` lệch thì 409. Giá cũ giữ được cho đúng số món đã đặt; đổi đơn giá cần quyền don_giam.
- **Tình trạng kết nối** `GET /noi-bo/ket-noi` (chỉ Trung tâm gọi được) → `{ds: [{ma, ten, viec, man, the, noi, luc, muc, chu, ct, dong: [[nhãn, số]], goi: {lan, hong, ms, cot, tot, xau, tong}}]}`. Không trả khóa, đường dẫn, thông tin khách. Mọi lượt gọi ra ngoài phải đi qua `nguon/nhip_api.Cua(<hệ thống>, opener)` để được đếm. Dự án có kết nối riêng thì thêm hàm vào `ket_noi_api.KHAI`.
- **Đồng bộ POS Cake** nằm hết trong lõi (`crm/nguon`, `crm/api_day.py`), dự án chỉ khai trong du_an.json: `"bien_the": ["mau_sac","size"]`, `"ket_noi": {"pancake": {"shop": "<ID POS Shop>", "day": true}}`. Thiếu `day` thì chỉ lấy về, không đẩy. Dự án đã nạp đơn cũ thì thêm `"giu_don_cu": true`. Kèm `"tinh_tu": "YYYY-MM-DD"` thì từ ngày đó mọi đơn có ở POS Cake đều được tính doanh số, kể cả đơn đã nằm trong CRM trước khi nối; ngày trước đó giữ cách cũ. `"cho_rieng": true`: đơn ở bước Mới, Chờ xác nhận chưa cộng doanh số, đếm riêng. `"ads_can_id": true`: đơn không có ID quảng cáo thì kênh chỉ là `zalo` hoặc `tu_nhien`, sửa tay cũng không thành ads. Khai xong vẫn phải dán khóa và bấm bật ở màn Kết nối; còn khách mẫu thì chưa bật được, đang bật thì không tạo mẫu được. Sản phẩm khai sẵn trong `san_pham` nối với hàng POS qua `Luat.ma_tu_ngoai`; giá chưa duyệt thì lần đầu lấy theo POS (trừ dự án `giu_don_cu`). Đổi món, tiền thì gọi `nguon.xep_day(db, đơn trước khi đổi, uid, 'sua', dòng cũ)`.

- **Kiểm tra dữ liệu** (`crm/kiem_so/`, `crm/api_kiem_so.py`, bảng `kiem_lan`, `kiem_kq`, `kiem_bo`). Tự chạy mỗi ngày sau 3 giờ sáng. Kết quả lưu chung, lọc quyền lúc trả: quản lý thấy hết; phép nhóm `quyen` chỉ quản lý; người khác phải đủ `quyen` của phép; không có `xem_het` thì chỉ thấy phép `theo_nguoi` và chỉ dòng, số của mình.
  - GET /api/kiem_so: `{ds:[PHEP], dem:{nguy,canh,goi_y,dat,chua_nguon,hong}, nhom:[{khoa,ten}], luc, dang:null|{xong,tong}, duoc_bo, han_bo}`. PHEP = `{ma,ten,nhom,muc,tt,so,tien,bo (số dòng đang bỏ qua),con_nua (hơn 500 dòng, chỉ lưu 500),luc,loi,doi (tăng giảm so với lượt cuối hôm trước, hoặc null),vi_sao,cach_sua,man,duong,nguong}`. `tt`: `dat`, `co`, `chua_nguon`, `hong`; hai loại sau thì `so`, `tien` là null.
  - GET /api/kiem_so/dong `ma, trang, bo=1 (các dòng đang bỏ qua)`: PHEP kèm `{ds:[{khoa,ten,ct,tien,chu,chu_ten,duong,lan_dau,bo_ly_do,bo_luc,bo_den,bo_boi}], tong, trang, moi_trang:20}`. Ở danh sách thường mà `bo_ly_do` có chữ: từng bỏ qua nhưng số đã đổi hoặc hết hạn.
  - POST /api/kiem_so/chay {ma?} (`xem_het`, `ghi`; người chỉ xem chờ lượt đêm, `duoc_bo` sai thì màn ẩn nút): chạy ở nền, hỏi lại GET /api/kiem_so tới khi `dang` là null. POST /api/kiem_so/bo {ma, khoa, ly_do} và /bo_lai {ma, khoa} (`xem_het`, `ghi`): hiệu lực 90 ngày, số đổi thì báo lại, ghi nhật ký; dòng không còn thì 409.
  - Thêm phép: viết hàm có `@phep` trong một tệp của `crm/kiem_so/`, hoặc `du_an/<ma>/kiem_so.py` cho luật riêng. Cách khai ở đầu `crm/kiem_so/__init__.py`.

### Nội bộ giữa Trung tâm và dự án, màn Văn phòng
- GET /noi-bo/thanh-tich {tu, den} (tối đa 92 ngày): `{tra_loi: [[mã người, tên, phút chờ ở mức giữa, số lượt]], viec: [[mã người, số việc tới hạn, số đúng hẹn]], ads: [[mã người|null, tên, tiền quảng cáo, doanh thu, số đơn]]}`. Nguồn của Bảng vinh danh. Không có tên, số điện thoại, lời của khách. Xem `crm/thanh_tich.py`, `ads_theo_nguoi` ở luật từng dự án.
- GET /noi-bo/bay-ngay {id, den}: `{ngay: [[ngày, số đơn, tiền]] x 7}` của một người.
- Gửi dồn (`crm/chong_don.py`): trả lời khách 12 tin/10 giây, 40/phút, 600/giờ; đưa ảnh lên 40/phút, 400/giờ; lặp cùng nội dung quá 5 lần trong 60 giây; bị chặn 15 lần trong 10 phút thì tạm khóa 5 phút. Quá mức trả 429 `{loi}`, chưa gọi ra ngoài. Mức của Chat nội bộ ở `trung_tam/chan_don.py`.
- Trung tâm: GET /tt/api/trang-toi {tu, den}, /tt/api/vinh-danh {ky: tuan|thang|thang_truoc}, /tt/api/hieu-nang (Chủ, Giám đốc), GET POST /tt/api/cham-ngon và POST /tt/api/mau-hien {hien} (Chủ). Dạng trả về ghi ở đầu từng tệp cùng tên.
- **GET /api/nguon_so** {tu?, den?} (`crm/nguon_so.py`, dự án khai `cho_rieng`, dự án khác trả `{}`): `{ten, luc, chu, dong}` (`chu`: "POS, lúc 22:58", `dong`: các câu để màn hiện nguyên); có đủ ngày và người gọi có `xem_het` thì thêm `don, tien, cho:{so, tien, chu}, ads:{don, dt, chi}|null`. Số lấy từ `Luat.so_ngay` và `Luat.quang_cao` nên khớp mọi màn. `/noi-bo/so-ngay` thêm `nay.nguon:{ten, luc, chu, cho}` (cho = hôm nay), `/noi-bo/toan-canh` thêm `nguon` (cho = kỳ đang xem); `/tt/api/trang-toi`, `/tt/api/van-phong`, `/tt/api/toan-canh` có `nguon` ở từng dự án, `/tt/api/vinh-danh` có `nguon:[{ma, ten, nguon}]`.
- GET /noi-bo/van-phong {ngay} (chỉ Trung tâm gọi được): `{don, doi, giao, lien_he, viec: [[HH:MM:SS, mã người|null, tiền]], khong_gio: [[mã người|null, số đơn, tiền]], tung_nguoi (chỉ khi là hôm nay): [[mã người, {viec: [[mức ưu tiên 0-3, loại việc, số]], hen: [giờ, loại]|null, bay: {viec_han, dung_hen, lien_he, ngay_lam, nhan, chot, don, tien}}]]}`. `bay` là số thô 7 ngày, cùng cách tính với báo cáo Nhân sự. `don` + `khong_gio` luôn bằng `so_ngay` cùng ngày. Không có tên, số điện thoại, nội dung về khách. Xem `crm/van_phong.py`.
- Gói bán, chỉ Chủ hệ thống (`trung_tam/goi_ban.py`): GET /tt/api/khach-thue/goi `{ds:[{ma,ten,gia,so_nguoi,so_du_an,tinh_nang:[khóa],khach}], tinh_nang:[{k,nhom,ten,mo_ta,can}], toi_da}`; POST .../goi/luu {ds:[{ma ('' là gói mới), ten, gia, so_nguoi 1 tới 500, so_du_an 1 tới 50, tinh_nang}]}: `{khach: số khách được cập nhật}`; POST .../goi/xoa {ma}. Khách thuê nhận thêm `so_du_an, linh_vuc, tinh_nang` khi tạo, sửa.
- Bản của khách thuê: gọi tính năng không có trong gói thì 403 (`goi_thue.py`, danh sách ở `tinh_nang.py`). GET /tt/api/du-an/linh-vuc `{ds:[{k,ten,mo_ta}], ten}`; POST /tt/api/du-an/nhanh {ten, linh_vuc, mau}: `{ma, ten, duong}`, đủ số dự án của gói thì 403. GET /tt/api/du-an/ds có thêm `goi` (null ở bản chính).
- GET /tt/api/van-phong {ngay?} (Chủ hệ thống, Lãnh đạo, Kế toán): `{ngay, nay, luc, quan_so, nguoi:[{tk, ten, anh, gioi, phong, chuc, viec_nay, qua_han, khach, tt, dang_o, ly_do, dung, vao, ra, luot:[[vào,ra]], man:[[giờ,màn,dự án]], cua:[chỉ số dự án], lam:{chỉ số dự án: phần tung_nguoi của người đó}}], viec:[[giờ, chỉ số người|-1, loại, chỉ số dự án, tiền]], khong_gio:[[chỉ số người|-1, chỉ số dự án, số đơn, tiền]], phong:[tên], du_an:[{ma, ten, loi}]}`. `man` chỉ Chủ hệ thống có. Ngày cũ thì `tt, dang_o, quan_so` trống.
- `/noi-bo/toan-canh`: `nay` có thêm `viec_han, dung_hen` (việc tới hạn, việc làm đúng hẹn của cả đội trong kỳ). `/tt/api/van-phong`: mỗi người có thêm `giao` khi xem hôm nay: `{kq:[{ten,p,nhip,muc,nay,dich,dv,an}] tối đa 2, viec:[{ten,han,tre,uu}] tối đa 3, so, tre}`, không có gì thì null. Kế toán chỉ thấy `giao` của người dưới quyền mình.
- `/tt/api/van-phong`, phần theo phòng (`trung_tam/vp_phong.py`): mỗi người có thêm `o_man` (mã màn đang mở, rỗng nếu không online hoặc đang ở dự án người xem không được biết), `cuoi` (HH:MM thao tác cuối hôm nay), `kiem:[phòng kiêm nhiệm]`, `giao_xong:{nay, bay, han, dung}` (việc được giao xong trong ngày, xong 7 ngày, tới hạn 7 ngày, xong đúng hạn; `null` là người xem không được biết); `man` có phần tử thứ tư là mã màn. Gốc có thêm `mo_ta:{mã phòng: {mo_ta, viec:[], sua}}`, `chung:{don_tu, cho_duyet, loi}` (chỉ hôm nay; `loi` chỉ Chủ hệ thống), `du_an[].so:{ads:{chi, dt, don}, ton:{cho_giao, dang_giao, chua_thu, su_co}}` (không có nguồn thì không có khóa; `ton` chỉ hôm nay).
- POST /tt/api/van-phong/phong {ph, mo_ta ≤200, viec:[≤8 dòng, mỗi dòng ≤120]} hoặc {ph, mau:true} (Chủ hệ thống, Lãnh đạo) → `{phong: mo_ta của mọi phòng}`. Phòng lạ 404.
- Ai đứng phòng nào là do trình duyệt suy từ `o_man` theo bảng `MAN` ở `vp-phong.js`: thêm màn mới thuộc việc của một phòng thì khai vào đó. Số bán hàng chỉ hiện cho phòng Sale (kể cả kiêm nhiệm).
- GET /tt/api/toan-canh có `dang_moi: true` khi số vừa trả còn cũ (1 tới 15 phút) và đang tính lại ở nền; hỏi lại sau vài giây là có số mới.
- **Mục tiêu** (`trung_tam/muc_tieu.py`, số tự lấy ở `mt_so.py`). Quý viết `YYYY-Q`, ví dụ `2027-1`.
  - GET /tt/api/muc-tieu {quy?}: `{quy, nay, tu, den, nhip, sua, ds:[{id, ten, ai, p, muc, thieu, kq:[{id, ten, dau, dich, nay, dv, p, muc, nhip, ai, nguon, nguon_ten, ma, du_an, an, nhap, luc, loi, viec:{mo,xong,tre}}]}]}`. `an`: người xem không thuộc dự án nên `dau, dich, nay` là null. `muc`: kip, cham, nguy, chua, sau. Người đặt được có thêm `nguoi, du_an, moi_du_an, nguon`.
  - POST /tt/api/muc-tieu {id?, quy, ten, ai, kq:[{id?, ten, dau, dich, dv, ai, nguon, ma}]} (Chủ hệ thống, Giám đốc): 2 tới 4 kết quả, tối đa 3 mục tiêu một quý. POST .../bo {id}. GET .../so {nguon, ma, quy}: `{truoc, nay}`.
  - POST /tt/api/muc-tieu/nhap {id, gia_tri}: số của kết quả nhập tay.
- **Giao việc** (`trung_tam/giao_viec.py`; nhắc hạn, số chờ, thẻ Văn phòng ở `viec_nhac.py`). Bước `tt`: 0 chờ nhận, 1 đang làm, 2 chờ duyệt, 3 đã xong.
  - GET /tt/api/viec {ai?, kq?, cot?, tu?}: `{cot:[{tt, tong, ds}]}`, mỗi cột 20 việc; có `cot` và `tu` thì lấy tiếp một cột. Việc: `{id, ten, kq_id, kq_ten, han, uu, xong_khi, duyet, tt, xong_luc, tra, ai, giao, tre, lam:[nút người xem bấm được]}`.
  - Việc giao trong Chat nội bộ (`viec_chat.py`, chỉ đọc): `viec/toi` có `chat:{tong, ds:[{tin, p, ten, han:'YYYY-MM-DDTHH:MM'|'', tre, giao, phong}]}` tối đa 50 việc, `giao` rỗng là tự ghi, `phong` rỗng là nhắn riêng; `xong_tuan` gồm cả việc này. `/tt/api/van-phong`: `giao` có thêm `chat:{so, tre, viec:[{ten, han, tre}] tối đa 2}`; `viec` chỉ gồm việc ở cuộc trò chuyện mà người xem cũng đang ở trong. Đánh dấu xong: POST /tt/api/tc/viec/xong.
  - Giao việc trong chat: POST /tt/api/tc/viec {p, nd (500 chữ), ai:[id], han, khoa, chi_tiet?:{xong_khi, mo_ta, muc:[chữ], con:[{ten, ai?}], phoi:[id], anh, link}}. Có mục nào trong `chi_tiet` thì cần `han`, `xong_khi`, và mở luôn một phiếu cho từng người trong `ai` (`trao_doi_phieu.py`); một phiếu hỏng thì bỏ cả lần giao. Tin trả về: `viec` có thêm `phoi:[id]`, `han_phieu:'YYYY-MM-DD'` khi có phiếu.
  - POST /tt/api/tc/icon {id, icon, co}: mỗi người một icon trên một tin, icon mới thay icon cũ. Một tin chat, một câu hỏi, câu trả lời (`tb/hoi`, `tb/tra-loi`) tối đa 20.000 chữ, quá thì 400.
  - GET /tt/api/viec/toi, /tt/api/viec/mot {id}, /tt/api/viec/giao (dữ liệu cho hộp giao việc).
  - Mỗi việc có thêm (`viec_them.py`): `cha:{id,ten}|null, con:{tong,xong}|null, muc:{tong,xong}|null, loi, phong:{id,ten}|null, pt` (phần trăm bước và việc con đã xong, null khi không có). `viec/mot` có thêm `mo_ta, muc:[{id,nd,xong}], con:[việc], con_khac, doi_muc, them_con, tin`.
  - POST /tt/api/viec/muc {id, viec: them|tich|xoa, nd?: chữ hoặc mảng, ds?: tên danh sách, muc?, xong?}: `{muc:[{id,nd,xong,ds}]}`, tối đa 60 dòng. POST /tt/api/viec/loi {id, nd}: viết trao đổi. GET /tt/api/viec/tu-chat {tin, nguoi?}: `{viec_id, xong, tin, ten, mo_ta, han, nhom, ai}`.
  - GET /tt/api/viec/bang {nhom: han|buoc|uu|nguoi, ai?, giao?, kq?, mt?, phong?, uu?, an_con?, q?, cot?: khóa|tat-ca, trang?, moi?} (`viec_bang.py`): `{nay, tong, cot:[{khoa,ten,tong,ds}], ds?}`. GET /tt/api/viec/tong (cùng bộ lọc): `{mo, tre, nay, duyet, xong_nay, xong, dung, co_kq, dang, ngay:[{ngay,tao,xong}], nguoi:[{ai,mo,tre,xong}]}`. Chỉ gồm việc người gọi được xem.
  - GET /tt/api/viec/mau (`viec_mau.py`): `{ds, nhip}`, mục tiêu và việc mẫu, chỉ đọc.
  - POST /tt/api/viec {id?, ten, xong_khi, han, uu, duyet, kq_id?, ai, mo_ta?, muc?:[chữ], con?:[{ten, ai?, xong_khi?}] tối đa 10, cha_id?, phong_id?, tin?, phoi?:[id] tối đa 20, anh?:[[mã,rộng,cao]] tối đa 5, link?:[{url,ten?}] tối đa 20}; POST /tt/api/viec/buoc {id, viec: nhan|xong|duyet|tra|bo, ly_do?, anh?, link?}. `xong` bắt buộc có ly_do từ 2 chữ, hoặc ảnh, hoặc link. 409: việc vừa đổi bước, hoặc việc cha còn việc con chưa xong.
  - **Người, tệp, chia sẻ** (`viec_nguoi.py`): việc có thêm `phoi:[người]`, `ph` (hạn phản hồi còn chờ, null khi không chờ). `viec/mot` thêm `tep:[{id,kieu:anh|link,nd,ten,rong,cao,ai}], ket_qua:{nd,luc,ai,tep}|null, chia:[{loai:chia|phong,ma,ten}], chia_duoc, gui_tep`. `viec/toi` thêm `phoi:[việc], cham:{cham,lan,phut,bat}`.
  - POST /tt/api/viec/anh (dữ liệu ảnh thô, `?nho=mã` gửi bản nhỏ): `{ma}`; GET cùng đường `?ma=&nho=1&tai=1`: chỉ người xem được việc có ảnh đó. POST /tt/api/viec/tep {id, viec: them|xoa, anh?, link?, tep?}: `{tep}`. GET /tt/api/viec/chia: `{nguoi, nhom:[{id,ten,so}]}`. POST /tt/api/viec/chia {id, nguoi?, phong?, kem?}: `{so}`; .../chia/bo {id, loai, ma}.
  - GET /tt/api/viec/gon {cua: toi|giao, xong?}: `{quan_ly, tong, ds}` tối đa 30, cho màn Việc được giao trong chat.
  - **Trợ lý Văn phòng** (`tro_ly.py`): chạy bằng luật, không gọi AI, chỉ ghi tin chuông. GET /tt/api/tro-ly/cai (vai chu): `{cty, thu:[id], du_an:[{ma,ten,bat}], nguoi:[{id,ten,anh}]}`. POST .../cai: một trong `{cty: bool}` (đặt lại mọi dự án), `{ma, bat}`, `{thu:[id]}` (tối đa 20), trả như GET. `/tt/api/toi` có `user.tro_ly`. Chưa được bật thì mọi API Trợ lý trả 403.
  - GET /tt/api/tro-ly (vai lanh_dao, ke_toan; `tro_ly_bao_cao.py`): `{ds:[{id,ten,anh,gioi,chuc,ly:[[do|vang|xam,chữ]],nghi,dong:[id dòng tin]}] tối đa 30, tong, pham_vi}`. Chỉ người mà người xem thấy việc được. `dong` đưa thẳng vào POST /tt/api/gui-tb/nhac, rỗng khi người xem không có quyền gửi tin.
  - GET /tt/api/tro-ly/hoi {q: 2 tới 300 chữ} (`tro_ly_hoi.py`): `{ds:[{bai,muc,duong,trich}] tối đa 3, gui:{id,ten}|null}`. `gui`: người sẽ nhận câu hỏi. POST cùng đường {nd, khoa?, den?}: gửi vào chat riêng với quản lý, `{nguoi:{id,ten}, duong}`; dãy từ 9 chữ số bị che; 409 khi người phụ trách đã khác `den`.
  - **Phản hồi việc** (`viec_phan_hoi.py`): GET /tt/api/viec/phan-hoi {thang?, ai?, trang?, moi?}: `{thang, cai:{bat,phut,lan}, nguoi:[{ai,giao,dung,cham,bo,cho,nhieu}], tong, ds:[{id,loai:phieu|chat,ma,luc,han,tra,bo,bo_ly_do,bo_boi,ai,giao,ten,p,bo_duoc}], sua}`. POST .../bo {id, bo, ly_do}: quản lý bỏ hoặc tính lại một lần chậm. POST .../cai {bat, phut 5 tới 240, lan 1 tới 30}: Giám đốc, Chủ hệ thống. `dem(ids, tu, den)` là nền cho KPI, chưa nối vào lương.
  - Ở `viec/mot` có `nhanh`: `{id, ten, tt, han, tre, duyet, xong_khi, lam:[nhan|xong|duyet|tra|hoi|lui|lui_duoc|lui_khong], lui:{id,han,nd}|null}`. Mỗi tin ở `tb` có `viec` cùng dạng, `hoi` (mã câu hỏi chờ mình trả lời), `hoi_lai` (hỏi lại người gửi được).
  - GET /tt/api/tb?loc=tat|lam|chua (lam: gấp và cần làm, chưa đọc). GET /tt/api/tb/dem có `chua`, `gap`, `lam`.
  - POST /tt/api/tb/hoi {viec|tin, nd}, /tt/api/tb/tra-loi {id, nd}, /tt/api/viec/lui {viec, han, ly_do}, /tt/api/viec/lui-duyet {id, dong_y}. 429: quá 20 lần một giờ.
- **Gửi tin, giao việc** (`trung_tam/gui_tin.py`; quyền nhan_su hoặc lanh_dao).
  - GET /tt/api/gui-tb {trang, moi}: `{ds:[{id, tieu, cho, hen, gui_luc, kieu, muc, lap, xac_nhan, nguoi_gui, tong, da_nhan, da_xem, da_doc, xong, tre}], tong, chon, giao:[mã người giao được], mau, toi, gio}`.
  - POST /tt/api/gui-tb {kieu: tin|viec, pham_vi, chon, tieu, nd, link, muc: gap|lam|biet, xac_nhan, hen, lap: ngay|tuan, thu; việc thêm han, xong_khi, uu, duyet}: `{nguoi}`, việc có thêm `ha` (đủ 3 việc ưu tiên nên nhận mức thường), `bo` (không do người gửi quản lý). POST .../huy {id}; .../mau {ten, ...} hoặc {id, xoa}.
  - GET /tt/api/gui-tb/theo-doi {tu, den, id?, kieu?, muc?, tre?, phong?, ai?, trang, moi} (`theo_doi_tin.py`): `{mot, tong, ds, dem, nguoi, phong, cac_phong, giu, nay}`. `muc`: cho (chưa tới máy), nhan, xem, lam, xong, chua_xem. `phut_xem` là tổng phút, chia `co_xem` ra trung bình. POST .../nhac {id} hoặc {dong:[mã]}, cách nhau 10 phút.
  - Chuông hỏi `tb/dem` mỗi 12 giây khi đang mở; thẻ ẩn 30 giây với `?an=1`, không gia hạn phiên. Tin gấp quá 30 phút chưa xem thì tự nhắc một lần, 8 tới 18 giờ.
  - GET /tt/api/ns/dem có thêm `viec`. Loại chuông mới: viec_moi, viec_han, viec_kq, viec_duyet.
- Phần 3D ở `trung_tam/web/js/vp-*.js`. Màu, đồng phục theo mùa và ấn phẩm lấy theo Cẩm nang thương hiệu, gom ở `vp-nhan-dien.js` (`VP.dongPhuc(phòng, nữ, tháng, h)` luôn cho cùng kết quả với cùng một người; `VP.sacAnh` đọc màu da, tóc từ ảnh đại diện ngay trên máy người xem). Sửa bàn ghế, thiết bị, tường (`vp-do.js`, `vp-thiet-bi.js`, `vp-mat-bang.js`) thì phải tính lại ánh sáng: `node ban-cat/nuong-van-phong.js <thư mục tạm>` rồi `python -X utf8 ban-cat/nuong-anh.py <thư mục tạm>`.
- Bối cảnh Văn phòng khai ở `VP.BOI_CANH` (`vp-boi-canh.js`), nhớ theo người ở `localStorage['hp-vp-canh-<id>']`. Mỗi tòa nhà một tệp `vp-toa-<mã>.js`: `phong: {mã: [mép trái, mặt trước, tầng, quay?]}`, thang máy, hành lang, nắng, trời và `dung(T, bc)`. Phòng dời nguyên khối nên không phải tính lại ánh sáng; `le` và `tra` luôn liền nhau (lệch 6,4 m). Thêm tòa: khai một dòng, thêm tệp, thêm ảnh nhỏ `img/vp-canh-<mã>.jpg` không có tên công ty.

### Cách thêm
- **Thêm quyền**: một dòng trong `NHOM` của `crm/quyen.py`, gắn vào `@route(..., quyen=)` và `App.co()`.
- **Thêm báo cáo con**: xem mục trên, thêm tên vào danh sách import trong `server.py`, `THU_TU` trong `bao-cao.js` và `index.html`.
- **Thêm trường**: thêm cột vào SCHEMA trong `crm/core.py` (lần mở sau tự thêm vào dữ liệu cũ, có sao lưu trước), thêm tên cột vào danh sách ô được sửa trong `crm/api_khach.py`, thêm ô vào form.
- **Thêm API**: viết hàm `@route(...)` trong `crm/api_*.py`; tệp mới thì thêm tên vào danh sách import đầu `server.py`.
- **Thêm trang**: tệp `web/js/<trang>.js` gọi `App.page(...)`, thêm vào `web/index.html`.
- **Đổi quy tắc** (mốc, trạng thái, chặn bán): chỉ sửa `crm/rules.py` và hằng số trong `crm/core.py`. Xong chạy `python kiem_tra.py`.

### crm/kich_ban.json
`{buoc:[{buoc,tinh_huong,loi,thao_tac}], nhanh:{rung|kho|bet|gau|viem|bac:{ten,hoi:[câu],loi,giai_phap,an_toan}}, tu_choi:[{khach_noi,muc_tieu,loi,tiep}], chot:[{ten,khi,loi,dat}], follow:[{moc:int|null,ten,muc_tieu,loi,ghi}], cskh:[{moc:int|null,ten,muc_tieu,loi,ghi}], san_pham:[{ten,vai_tro,loi,cach_dung}], thuong_hieu:[{ten,noi_dung,loi}], combo:[{ten,goi,xa,xit}], cham_diem:[{ten,toi_da,chuan}], xep_loai:[{muc,ten,hanh_dong}]}`

## Sổ tính sẵn (`loi/crm/san_so.py`, 27/12)
Để màn Đơn hàng, tìm khách và các báo cáo không phải đọc cả bảng mỗi lần mở, kết quả phân loại được ghi sẵn vào vài bảng phụ. Bảng phụ chỉ là bản tính lại được, xóa đi thì lần mở sau tự dựng.
- `don_so.py`: `don_so` (mỗi đơn một dòng) và `don_nhom` (các nhãn: chặng, bước, thẻ, rủi ro). `api_don`, `api_bao_cao` lọc, đếm, xếp, chia trang bằng SQL trên bảng này.
- `khach_so.py`: `khach_so` (tên không dấu, các lần mua), `khach_mon` (món đã mua), `don_tim` (người nhận không dấu). Dự án muốn thêm sổ thì viết một tệp như `du_an/msmile/mon_so.py`, nạp trong `luat.py`.
- Sửa `orders`, `customers`, `don_dong`, `don_pos`, `don_xl`, `pos_sdt`, `pos_nguon`: trigger ghi khách bị đổi vào `so_cho`, trước khi lưu thì tính lại đúng các khách đó. Bảng mới có ảnh hưởng tới phân loại thì khai thêm vào `san_so.THEO`.
- Sổ hỏng không chặn việc lưu: lỗi vào nhật ký, lần đọc sau tính bù. Đổi mã cách tính hoặc cấu hình dự án thì lần khởi động kế tiếp dựng lại cả sổ, nên lần đó mở lâu hơn.
- Kiểm: `python -X utf8 -B loi/kiem_tra.py san_so`.

## Giao diện
- Tệp trang gọi `App.page('id',{ten,icon,quyen?,async render(el,q){...}})`. `el` là khung mới mỗi lần vẽ, chưa nằm trong trang (chỉ dùng `$('..',el)`, không dùng document.querySelector). Vẽ bằng `ve(el, html\`...\`)`, gắn sự kiện bằng `on(el,...)`. Lưu xong gọi `App.lamMoi()`. KHÔNG đặt biến toàn cục (bọc trong IIFE) và không dùng `innerHTML` với chuỗi tự ghép. CSP chặn onclick="" nội tuyến.
- Có sẵn: `api.get/post/upload, html, ve, on, $, $$, esc, tre, fmt, homNay, congNgay, soNgay, hanChu, icon, nhanTT, mauTT, chon, o, trong, nvChon, App.modal/hoi/form/lam/toast/dienLoi/chep/menu/chiaTrang/diToi/tenNV/co/duocVao/me/meta`. Ô tiền: `<input class="o-tien" inputmode="numeric">`.
- Dùng lại lớp trong chung.css; kiểu riêng vào tệp css của trang, tiền tố tên trang, chỉ dùng biến màu có sẵn.
- Nguyên tắc UX: một nút chính mỗi vùng; việc hay làm nhất cần ít bấm nhất; dày vừa phải để thấy nhiều dòng trên PC; không thẻ lồng thẻ, không chữ trang trí, không giải thích dài. Có trạng thái trống, lỗi rõ ràng. Dùng được bằng bàn phím. Bấm vào khách ở bất cứ đâu ⇒ `App.moKhach(id)`. Tương phản chữ ≥ 4.5.
- Trang và hàm dùng chung giữa các tệp:

| Tệp | Trang (id, tên, icon) | Hàm phải cung cấp |
|---|---|---|
| viec.js | viec, 'Việc hôm nay', viec | `App.ghiNhan({customer, task, xong})`: hộp ghi kết quả liên hệ; customer có id,name,phone,status,dnc; xong() gọi sau khi lưu |
| khach.js | khach, 'Khách hàng', khach | |
| ho-so.js | (không có trang) | `App.moKhach(id)` ngăn kéo hồ sơ; `App.suaKhach(khach?, xong?)` form thêm/sửa; `App.baoSuCo(khach, xong?)`; `App.xongSuCo(su_co, xong?)` |
| tien-trinh.js | tien-trinh, 'Tiến trình', cot | `App.doiTrangThai(khach, status, xong?)` xác nhận/ghi lý do khi cần rồi gọi API |
| tro-ly.js | tro-ly, 'Trợ lý cuộc gọi', goi; nhận q.khach, q.viec (id việc) | |
| don.js | don, 'Đơn hàng', don | `App.taoDon(khach, xong?)` (khach đầy đủ), `App.capNhatDon(don, xong?)` |
| lich.js | lich, 'Lịch chăm sóc', lich | `App.doiLich(viec, xong?)` |
| cham-diem.js | cham-diem, 'Chấm điểm', diem | |
| bao-cao.js | bao-cao, 'Báo cáo', bieudo | |
| cham-lai.js | cham-lai, 'Hiệu quả chăm lại', lap | |
| cai-dat.js | cai-dat, 'Cài đặt', caidat; phần Phân quyền ở phan-quyen.js, hộp nhập ở nhap.js | `App.nhapKhach(xong?)` hộp nhập từ Excel (sale cũng dùng) |

Khi `xong` không truyền thì mặc định `App.lamMoi()`.

## Dữ liệu mẫu và bản thử qua mạng

- `crm/mau_khach.py`: lớp `K` (một khách chạy lại theo thời gian) và 50 khách dựng tay; `crm/mau_day_du.py`: khoảng 620 khách theo nhóm, gọi qua `them(db, ql, sale, ds)`. Đổi luật trong `rules.py` thì sửa `K`/`KC` theo; `kiem_tra.py` có phép kiểm trạng thái khách mẫu khớp đơn và lịch.
- Biến `CRM_CONG_KHAI` (tên header mang IP thật, vd `CF-Connecting-IP`) bật chế độ bản thử: khóa tạo quản lý đầu tiên, xóa mẫu, sửa nhân viên, đổi mật khẩu; cookie Secure. Chỉ dùng cùng `CRM_HOST=127.0.0.1` và DB riêng. Xem thư mục `crm-ban-thu` bên cạnh.
- Đơn cũ nhập từ tệp (`cu=1`) không tính vào doanh thu, số đơn và tỷ lệ chốt.

## Số cho phần hình đầu màn (27/12)
Chỉ thêm trường, không đổi trường cũ. Cùng phạm vi quyền với danh sách. Màn chỉ xin khi phần biểu đồ đang mở.
- GET /api/don `hinh=1` thêm `hinh`: `ngay` [{ngay, tien, so}] 14 ngày gần nhất (tiền, đơn được tính doanh thu); `ket` [{muc, so, tre}] đơn chưa xong ở mỗi chặng, mọi ngày. Theo `owner`, `cua_hang`, không theo kỳ và các bộ lọc khác.
- GET /api/pos/hoan thêm `so.phieu` (phiếu đổi trả trong kỳ). `hinh=1` thêm `hinh`: `cho` [tới 3, 4 đến 7, 8 đến 10, quá 10 ngày] cộng lại bằng `so.ve`; `ly_do` [{ten, so}] cộng lại bằng `so.cuu`; `tuan` 8 tuần [{tu, den, hoan, xong}].
- GET /api/pos/kho thêm `hinh` {dem {d7, d14, d30, d90, dai, khong}, gap [{sp, ma, ten, ban, ngay}], lau [...]}, là null khi xem riêng một kho hoặc chưa đủ 3 ngày đơn. Lọc theo nhóm: `con=d7|d14|d30|d90|dai|khong`.
- GET /api/san_pham `hinh=1` thêm `hinh` {tong, so_ma, ngay [{ngay, so}], top [{ma, ten, so, ton?}]}: món bán trong 14 ngày; người không có quyền xem_het chỉ tính khách mình phụ trách.
- GET /tt/api/ns/ho-so thêm `tt=sap_het` (hợp đồng, thử việc sắp hết), `dem.sap_het`, `hinh` {phong [{id, ten, so}] theo phòng chính, cộng lại bằng `dem.lam`; quan_so 12 tháng [{thang, so}]; vao, nghi trong khoảng đó; tham_nien (tháng)}.
- GET /tt/api/ns/don: `xem=tat-ca` thêm `dem` {tt {cho, duyet, tu_choi, huy}, loai {loại: số}}, mỗi nhóm đếm theo bộ lọc còn lại; `xem=duyet|tat-ca` thêm `tuan` 7 ngày từ hôm nay [{ngay, le, ds [{id, nv, loai, buoi, trang_thai}]}], chỉ người được xem, không kèm lý do.
- GET /tt/api/ns/bang/thang (không có `nv`) thêm `tung_ngay` [{ngay, dung, tre, thieu, vang, nghi}] và `hay_tre` [{nv, lan, phut}] tới 6 người; đếm ở phòng chính, không theo `nhom`; `tre` gồm cả về sớm.
- GET /tt/api/ns/luong/thang thêm `co_luong`, `theo_phong` [{id, ten, nguoi, chi_phi}] cả công ty, `truoc` tới 5 tháng đã duyệt [{thang, thuc_linh, nguoi}] theo `phong`. Nhân sự (chỉ xem mức lương) không nhận các trường này.
- GET /tt/api/so-loi thêm `hinh` {theo_ngay 14 ngày [{ngay, lan}] theo `ma`; theo_da {ma: số lỗi} ở mục đang xem}.

## Dự án loại Dịch vụ (27/12)
`du_an.json` có `loai: "dich_vu"` và `dich_vu {khach, doi_lam, nhom[], giai_doan[{ten, tu, den}], hang_muc[{ten, gd: chỉ số, nhom, han, khach_duyet}], cau_cam[]}`. Kế hoạch chỉ nạp một lần khi cơ sở dữ liệu còn trống. Dự án loại này chỉ mở các đường trong `dv_quyen.DUONG`; vai trò ở `dv_quyen.CO_SAN`. Trạng thái hạng mục `tt`: 0 đang làm, 1 chờ Hải Phong, 2 chờ khách, 3 xong.
- GET /api/dv/tong (`dashboard`): số chung, `cho_hp_ds`, `cho_khach_ds`, `tre_ds`, `sap_ds` (tới 8 dòng), `nguoi` [{id, ngoai, so, tre}].
- GET /api/dv/hm `?q= &gd= &tt=0..3|mo|tre|cho &lam=<id>|toi|ngoai|chua &nhom= &xep=han|moi|cho &trang= &moi_trang=` → {ds, tong, trang, moi, so {tong, lam, hp, khach, xong, tre}, gd, nhom}. Không có `xem_het` thì chỉ thấy phần mình làm. Mỗi dòng có `nut`: việc người xem được bấm.
- GET /api/dv/hm/mot?id=, GET /api/dv/chon (`hm_giao`).
- POST /api/dv/hm (`hm_giao`) thêm, sửa; sửa phải gửi `updated`, lệch thì 409. POST /api/dv/hm/buoc {id, viec: gui|duyet|tra|khach_duyet|khach_tra|mo_lai, nd, link}. POST /api/dv/hm/loi {id, nd} ghi chú nội bộ. POST /api/dv/hm/bo {id}.
- POST /api/dv/gd {id?, ten, tu, den}, POST /api/dv/gd/bo {id} (`hm_giao`).
- Hạng mục có thêm `uu` (0 thường, 1 quan trọng, 2 gấp), `gio` (giờ dự tính), `truoc_id` (làm sau khi xong; chặn vòng), `vuong`, `muc`, `muc_xong`, `cho_viec`. Lọc `tt` thêm `vuong`, `khong_han`; `uu=0|1|2`. `/hm/mot` thêm `ds_muc` [{id, ten, xong}].
- GET /api/dv/bang (cùng bộ lọc với /hm) các cột trạng thái cho Bảng việc; GET /api/dv/thoi-gian {ds, tong, khong_han} hạng mục có hạn. Theo quyền xem như /hm.
- GET /api/dv/doi-ngu `?ngay=7|30|90` và GET /api/dv/tuan `?ngay= &khach=1` (`xem_het`; khach=1 chỉ hạng mục cần khách duyệt): tải việc từng người; tuần thứ Hai tới Chủ nhật {tu, den, nay, tong, xong, gui, khach, nay_ds, tre, vuong, toi}, mỗi mục {so, ds tới 60}.
- POST /api/dv/hm/loat {ids, dat {lam_id, duyet_id, han, gd_id, uu}, lui} và /api/dv/hm/lap (`hm_giao`): đổi hoặc lặp cả loạt trong một lần ghi, một dòng sai thì không đổi dòng nào. Loạt trả {so, bo_qua}: hạng mục đã xong giữ nguyên người và hạn. Lặp bỏ qua kỳ đã có trong chuỗi (`goc_id`). POST /api/dv/hm/vuong {id, nd} (nd trống là đã gỡ), /api/dv/hm/muc: người làm hoặc người có `hm_giao`.
- Chưa có người làm thì `chua`=1, `nut` có `giao` thay cho `gui`; `tt=chua|dang`, `cd=<id>`, `so.chua`. `gom=1&gap=<id,id>` xếp theo giai đoạn và bỏ dòng của giai đoạn đang thu gọn. Gửi duyệt khi việc trước chưa xong: 409, gửi lại kèm `van_gui: true` thì qua và ghi lịch sử. `cd_id`, `hop_id`: chiến dịch, cuộc họp của hạng mục.
- **Marketing** (`dv_mkt.py`; mọi POST thêm mới nhận `ma_gui`, gửi lại cùng mã thì trả kết quả cũ, không ghi lần hai; sửa kèm `updated`, lệch thì 409; danh sách có `trang`, `moi_trang`; mọi loại có `/loi` {id, nd} ghi chú và `/bo` {id}):
  - GET /api/dv/cd `?q= &tt=mo|0..3 &kenh=` → {ds, tong, so, tien, sua}; `tien`, `ngan_sach`, `da_chi` chỉ gửi cho người có `hm_giao`. GET /cd/mot, /cd/chon. POST /cd {ten, muc_tieu, kenh[], tu, den, lam_id, tt, ngan_sach, da_chi, kpi [{ten, don_vi, muc, thuc}]}, /cd/so {id, kpi [{id, thuc}], da_chi?}.
  - GET /api/dv/bai `?q= &kenh= &cd= &viet= &tt=0..5|lam|gap|tre` → {ds, tong, so}; /bai/lich `?thang=`, /bai/bang (sáu cột; `cot`, `tu` tải tiếp), /bai/mot, /bai/chon. Mỗi bài có `nut`. POST /bai, /bai/buoc {id, viec: chuyen|gui|rut|duyet|tra|dang|mo_lai, toi, ngay, gio, link, dang_ngay, nd}, /bai/nhan-ban {id, kenh[], ngay}, /bai/ngay {id, ngay}.
  - GET /api/dv/kpi `?thang=YYYY-MM` → {ds, so_tuan, tuan_xong, ngay_cuoi, thang_ds, nhap}; mỗi chỉ số có `dat`, `can` (% phải đạt tới nay), `muc_do`, `xu_huong`. POST /kpi, /kpi/so {thang, tuan, so {id: số}}, /kpi/chep {thang, tu: mau|truoc}. Thiếu số thì để null, không suy ra.
  - GET /api/dv/rr `?q= &loai=rr|vd &tt=0..2|mo|cao|tre &kha= &anh=` → {ds, tong, so, o}; /rr/mot; POST /rr, /rr/tt {id, tt, kq}. GET /api/dv/hop (`xem_het`), POST /hop {.., viec [{ten, lam_id, han}]}, /hop/viec: mỗi việc thành một hạng mục.
  - GET /api/dv/ke-mau, POST {ma, tu, phan[], ma_gui} → {cd, hm, bai, kpi} số đã thêm (`hm_giao`); trùng tên thì bỏ qua.
  - /api/dv/tong thêm `dk` {muc, chu, vi_sao[], phan[], viec[], bai[], cd[], kpi[]}; /api/dv/tuan thêm `mkt` {cd, bai_dang, bai_toi, bai_tre, kpi, thang, rr}, bản `khach=1` bỏ `bai_tre`, `rr`.
- GET /api/dv/tri `?loai=tl|so|cam`, POST /api/dv/tri, /api/dv/tri/bo (`tri_sua`), POST /api/dv/tri/soi {nd} → {thay[], so_cau}.
- Nội bộ: GET /noi-bo/dv/doi?v= (hạng mục đổi sau số `v`), POST /noi-bo/dv/buoc {id, viec, nguoi, nd, link}. GET /noi-bo/toan-canh thêm `dich_vu`, và `nguoi` là mọi thành viên với tiền, đơn, khách bằng null.
- Trung tâm: hạng mục có người làm thì có một phiếu `giao_viec` (cột `da_id`, `hm_id`), xem `viec_dv.py`; phiếu này sửa ở kế hoạch, sửa ở Trung tâm trả 409. GET /tt/api/tong-quan: `ds` chỉ dự án bán lẻ, thêm `dv` [{ma, ten, logo, trang_thai, vao, luc, so}]. GET /tt/api/du-an/khung?loai=dich_vu; POST /tt/api/du-an/tao và /sua nhận `loai: "dich_vu"`, xem `du_an_dv.py`. GET /tt/api/trang-toi: `cty.dv`.

### Dịch vụ: hai bên cùng làm (28/12)
Mọi đường nằm sau tiền tố dự án. POST cần `ghi`. Sai dữ liệu 400, không quyền 403, sửa chồng 409 (`updated`, `luc`, `pb`, `cu`). Thêm mới nhận `ma_gui`; danh sách có `trang`, `moi_trang` và trả `tong`, `so`. Mỗi loại có `/mot`, phần lớn có `/loi` {id, nd} và `/bo` {id}. `chia` (cho khách thấy) cần `dt_moi`. Điểm mù luôn là [{muc, chu, duong}], đỏ trước.
- **Phối hợp** (`api_dv_phoi.py`, `api_dv_yc.py`; đọc `phoi-hop`): GET /api/dv/phoi/cho `?q= &loc=qua|chan|trong &ben=hp|khach &tu=` → {hp, khach: {so, qua, chan, trong, tong, ds}, chua, cham}; mỗi dòng có `kieu` hm|yc|dk. GET /phoi/nguoi, /phoi/dt/mot; POST /phoi/dt, /phoi/dt/bo (`dt_moi`). GET /phoi/ma-tran; POST /phoi/ma-tran {hang [{ten, o}], updated} hoặc {mau: true, updated} (`hm_giao`), lưu ở settings `_dv_ma_tran`.
  - GET /api/dv/yc `?tt=mo|tra|qua|1..4|khep|ngoai|khong_dk|bao|hen &nhom= &dt=`; /yc/mot trả `nut`: bước người xem được bấm; /yc/nhap; /yc/chon (`hm_giao`). POST /yc {ten, nd, link, nhom, mong, uu, dt_id, xl_id}. POST /yc/buoc {id, updated, viec: nhan|hoi|bo_sung|tu_choi|mo_lai|doi_hen|xong, nd, ..}: `nhan` kèm pham_vi, hen, dk_id và hm_id hoặc hm {..}; việc gấp kèm lui_ids, lui_ngay hoặc khong_anh_huong.
  - Ngoài phạm vi chỉ nhận khi có điều khoản phụ lục đang hiệu lực, hoặc người có `hm_duyet` gửi lam_them và ly_do. Lời khách tự gửi thì không sửa được. Hạn trả lời `dv_yc.TRA_LOI` ngày làm việc, dừng khi đang hỏi khách.
- **Hợp đồng** (`api_dv_hd.py`; đọc `hop-dong`, ghi `hd_sua`): GET /api/dv/hd `?loc=hl|sap|nhap|het`, /hd/chon; POST /hd {loai hd|pl|bm|bb, cha_id, so, ten, ky, tu, den, bao_truoc, link, lam_id, tien, ly_do}, /hd/tt, /hd/ra (đã rà điều khoản cũ), /hd/chia. Sửa hợp đồng đã ký phải có `ly_do`.
  - GET /api/dv/dk `?ben= &nhom= &hd_id= &loc=sap|thieu|cho_nt|vuot|khong_giu|chua_viec`; POST /dk {hd_id, so, ten, nhom, ben, chu_ky, sl, don_vi, han, lam_id, thay_id, nd}; POST /dk/loat {hd_id, chu, nhom, thu}: `thu: true` chỉ xem trước.
  - GET /api/dv/dk/ky `?chu_ky=thang|quy|tuan|nam|mot|tu &lui=` → {cot, ds [{.., o}]}; /dk/ky/mot. POST /dk/ky {id, ky, cam, giao, nhan, dt_id, bang, ghi_chu, luc}, /dk/ky/loat {ky, ds [{id, giao, nhan, luc}], ..}: `hd_sua` hoặc người giữ điều khoản. `cam` là khối lượng chốt riêng một kỳ, trống thì theo điều khoản. Nghiệm thu phải có người phía khách kèm link, hoặc ghi chú.
  - GET /api/dv/dot, POST /dot, /dot/xong, /dot/bo (`hd_tien`). Không có `hd_tien` thì máy chủ không trả `tien`, không trả đợt.
- **Chỉ số các kỳ** (`api_dv_ky.py`; đọc `kpi`, ghi `hm_giao`): mã kỳ `2026-12-T4`, `2026-12`, `2026-Q4`, `2026`. GET /api/dv/ky `?loai=tuan|thang|quy|nam &ky= &nhom=cam_ket|muc_tieu|theo_doi|lien` → {ten, tu, den, truoc, sau, ds [{ten, thuc, muc, muc_tu, dat, can, muc_do, thieu, xu_huong, lech, do_lien, ho_so}]}. GET /ky/dk (`hop-dong`), /ky/mu. POST /ky/ho-so {ten, loai, cong_thuc, nguon, ben, dk_id, chia}, /ky/muc {ten, ky, muc, cu}. GET /ky/ten xem trước, POST /ky/ten {ten, moi, gop} đổi mọi tháng. POST /api/dv/kpi đổi tên khi chỉ số còn ở tháng khác phải gửi `moi_thang: true`, không thì 409.
- **Hồ sơ dự án** (`api_dv_ho_so.py`; đọc `ho-so-da`, ghi `hs_sua`): GET /api/dv/mc (đủ các phần của `dv_mc.PHAN`), /mc/khac `?id= &a= &b=` so hai bản, /mc/ai `?phan=` → {chu}. POST /mc {id, nd, nguon, giu_id, ly_do, pb}, /mc/chot {id, pb, nguon, chot_ten, ra_lai} (`hs_chot`). Sửa phần đã chốt phải có `ly_do`, về Đề xuất, thôi chia cho khách. Người viết không tự chốt nếu chưa ghi tên người phía khách xác nhận.
  - GET, POST /api/dv/goi, /kenh, /dich; /kenh/chon, /dich/chon; POST /dich/so {id, nay_so, nay_luc}: người chịu trách nhiệm hoặc `hs_sua`. POST /api/dv/hs/chia {loai mc|goi|kenh|dich, id, chia}.
- **Nguồn lực** (`api_dv_luc.py`; đọc `nguon-luc`, ghi `nl_sua`; điểm không nối vào lương): GET /api/dv/nl → `tt` từng kỹ năng trong|mot|chua|thue|du; /nl/bang `?loai=dt|u`; /nl/mot `?id=dt-5|u-3`; /nl/ky-nang `?id=<tên>`. POST /nl {loai, ai, ngay, xn, het, ds [{ky_nang, muc, can, bang, huong, chan, updated}]}, /nl/khung {luc, ds [{ten, mang, can, cu}]}. Dưới mức cần phải có `bang`; `muc` trống là bỏ đánh giá.
  - GET /api/dv/ag `?loc=thue|han|trung|giu|cham|dung`; POST /ag, /ag/cham {id, ky, kq, chat, hen, hieu, phoi, bach, nx, luc} (1 tới 5 hoặc trống).
- **Skill** (`api_dv_skill.py`; đọc, dùng `skill`, sửa `hs_sua`): GET /api/dv/sk `?tt=0|1|2|yeu &nhom=`, /sk/mau, /sk/chon. POST /sk, /sk/mau {ma[]}, /sk/tt {id, tt, updated}. POST /sk/lenh {sk, hm, them} → {lenh, mu, dai, an {tien, ten}}: không ghi gì, không gọi AI. POST /sk/dung {id, hm, kq, ly, phut, nx}: thiếu `kq` là đang chờ kết quả; /sk/kq ghi sau; /sk/khong xóa dòng chờ.
- **Điểm mù cả dự án** (`api_dv_diem_mu.py`; đọc `dashboard`): GET /api/dv/diem-mu → {mu}. `mu` là null khi không có `xem_het`; còn lại {ds [{phan, ten, muc: do|cam|xam, chu, vi_sao, nen, duong}], hien, so {do, cam, xam}}. Màn Tổng quan gọi riêng, vẽ sau phần còn lại.
- Gọi từ nơi khác: `dv_yc.tu_khach`, `dv_yc.khach_bo_sung`, `dv_yc.can_nhac`, `dv_hd.chon`, `dv_hd.can_nhac`, `dv_ky.tong_hop`, `dv_ky.cho_chia`, `dv_mc.cho_ai`; `diem_mu(db)` có ở dv_phoi, dv_hd, dv_ky, dv_ho_so, dv_luc, dv_skill. Màn: `App.moYeuCau(id)`, `App.themYeuCau()`, `App.soanLenh(hm, sk)`.
- Dữ liệu mẫu: `mau_dich_vu.HOP_TAC` giữ đúng thứ tự tạo, xóa thì ngược lại và trước `mau_dv_mkt.xoa`.
- Ngưỡng tự đặt, chưa được chốt: phụ lục đổi khối lượng giữa kỳ áp từ kỳ sau; `CHO_NT` 7 ngày làm việc; `dv_mc.RA_LAI` 90 ngày; `dv_dich.CU` 35, `SOM` 10%, `NHIEU` 5; `dv_ag.SAP` 60 ngày; `dv_skill.IT_LAN` 5 lần, `DAT` 50%.

## Khách thuê phần mềm (28/12)
Mỗi công ty thuê là một bản CRM chạy riêng, cùng bộ mã: tài khoản hệ thống riêng, kho riêng, cổng riêng, tên miền riêng.
- **Bản của khách** bật bằng `HP_KHACH=<mã>` và `HP_GOI=<tệp gói>` (`trung_tam/goi_thue.py`). Tệp gói do máy chủ ghi, bản khách chỉ đọc: `{ma, ten, goi, so_nguoi, het_han, kich_hoat {bam, het}}`. Đọc không được thì chỉ xem. Quá `het_han`: mọi POST trả 403, trừ đăng nhập, đăng xuất, đánh dấu đã xem, khóa người. Đường của riêng công ty vận hành (`CAM_API`) trả 404. Tên và logo thay ở `loi/crm/nhan.py`: thêm chữ mới có tên công ty thì đi qua `nhan.doi`.
- `POST /tt/api/cai` ở bản khách phải kèm `link` (mã sau `#kich-hoat=`), chỉ dùng được khi chưa có tài khoản nào. `GET /tt/api/toi` thêm `khach`, `nhac`. `GET /healthz` thêm `khach`.
- **Bàn điều hành** (vai `chu`, `trung_tam/khach_thue.py`): GET /tt/api/khach-thue `?q=&trang=` → {san_sang, may, duoi, goi, moi, trang, tong, ds}; GET /kiem `?mien=|?id=` → {buoc[5] {ten, dat: true|false|null, chu}}; POST /tao {mien, ten, goi, so_nguoi, het_han, lien_he, ghi_chu} → {id, link}; POST /sua; POST /viec {id, viec: khoa|mo|sao|lam_lai}; POST /link {id} → {link}. Link chỉ trả một lần, trong kho chỉ có dạng băm.
- CRM không có quyền quản trị máy chủ. CRM ghi yêu cầu vào `<cha của HP_DU_LIEU>/khach/yeu-cau/<yc>.json`, chương trình `ban-cat/khach/khach_crm.py` chạy quyền root tự kiểm lại từng mục rồi làm, ghi kết quả (chỉ số đếm) vào `/var/lib/crm-khach/_ket-qua`. Không có lệnh xóa dữ liệu.
