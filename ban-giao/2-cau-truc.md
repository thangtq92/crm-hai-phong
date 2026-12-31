> Bản nháp do agent Cấu trúc của phiên qt viết, chủ dự án chuyển sang ngày 31/12/2026. Chưa được duyệt để viết mã. qt trong tài liệu này không còn nhận việc.

# Cấu trúc màn Điều khiển đội

Đọc mã ở `cz` và hai thư mục việc `doi-tu-giao`, `doi-bang-agent`, 31/12/2026. Chưa chạy gì.

## 0. Chốt bảy câu
1. **Gộp thành một màn.** Điều khiển đội thay ruột Điều phối, giữ đường `?the=dieu-phoi`. Hai màn đều giao việc bằng `dp_phieu`, đều có tài khoản và việc chờ bạn: để hai là thêm một cặp nguồn lệch.
2. **Trưởng cũ có lượt lại: giữ người đang trực, Chủ bấm mới đổi.** Tự trả làm hai bên đổi qua lại, bỏ dở việc.
3. **Đủ trần ngày: chờ mai và báo một lần.** Không đổi Trưởng, không đẩy việc của người đó sang ai.
4. **"Chưa rõ" chỉ giữ riêng việc đó**, tính vào chỗ đang chạy, công tắc chạy tiếp. Hai lần liền ở một tài khoản thì nghỉ tài khoản đó. Hết tài khoản dùng được mới tắt công tắc. An toàn nhờ mã lượt (mục 2).
5. **Tài khoản thứ tư: chừa chỗ.** Bảng nhận mọi mã hai chữ, nút Thêm mở ở đợt 2, vì qt/lc/th còn viết cứng ở `so_yeu_cau`, `pl_github`, `pl_git`, `kinh_nghiem`, `tri_thuc`, `doc_yeu_cau`, `ai_lam`, `pl-bao-cao.js`, `pl-dieu-phoi.js`.
6. **Im 120 phút thì thôi tính chỗ, không tự mở lại**; báo Chủ, có nút Giao tiếp. Riêng phiên chưa từng nhận việc sau 15 phút thì hủy lượt và tự mở lại đúng một lần.
7. **Lệnh Chủ gõ: có, giao cả khi chưa rõ chỗ sửa**, mỗi lệnh một phiên riêng; phiên phải chạy `ai_lam.py` trước khi sửa, trùng thì hỏi. Bấm Ra lệnh là giao tay nên chạy cả khi công tắc tắt. Việc từ Doc hay nhân viên mà chưa rõ chỗ thì vẫn chờ.

### Hai câu chủ dự án phải chọn
- **A.** Cho khóa đọc của từng tài khoản ghi đúng một dấu "phiên này đã nhận lượt này"? `CLAUDE.md` và `cua_vao.py` bắt duyệt mọi đường ghi mới. *Đề xuất: đồng ý.* Không có dấu này thì câu 4 và 6 phải quay về để người bấm.
- **B.** Khi ba tài khoản chạy tự động, bản mới có chờ bạn bấm Duyệt lên Golive không? *Đề xuất: có*.

## 1. Dòng chảy hiện nay
| Bước | Cái gì đổi |
|---|---|
| Gửi | `yc_muc.tt='moi'`; Chủ tự thêm thì `hang`; ảnh ở `yc_anh` |
| Duyệt | `hang`, ghi `yc_ls` |
| Chỉ người làm | `dp_phieu`, hoặc nhánh có dòng `GIAO VIỆC` |
| Giao | gọi lịch, được thì `gui` + `phien`. Chép lệnh cũng thành `gui`, `phien` trống |
| Làm | nhánh `viec/<mã>-yc-<số>-`, dòng Sổ `dang` **trong nhánh**; nhịp vào `pc_phien`, `pc_luong` |
| Ghép | nhánh vào `main`, Sổ `cho_len` có `duyet:[YC]` |
| Golive | tệp Sổ theo bản lên máy chủ; `da_len()` đổi `cho_len` thành xong. `yc_muc.tt` vẫn là `gui`, "xong" được tính lúc đọc |

**Gốc của "đang làm" mà không ai làm:**
1. Sổ trên máy chủ là ảnh chụp lúc ghép. Dòng `dang` lọt vào `main` thì đứng im tới bản sau, nhưng `lo_trinh._mo` cho nó **đè** lên `yc_muc`, `pl_luong.CUA` xếp thành Đội đang làm. Hiện có 9 dòng `dang`, 6 dòng không có mã YC nên không nối được với gì.
2. `gui` chỉ nghĩa là đã bấm giao. Phiên đã có lần mở được rồi không đẩy được mã (`lc-3012-giao-thu-that`).
3. "Ai làm" nằm ở bốn nơi: `dp_phieu.tk`, tên nhánh, `tk` của Sổ, lời tự khai `X-CRM-Noi`.
4. "Còn sống" có bốn ngưỡng: 10 phút (`phong_claude.IM`), 60 (`pl_git.MOI`), 180 (`pl_dieu_phoi.IM`), 24 giờ (`pl_luong.BO`, nhánh tự giao).
5. Bốn nơi tự đếm: `lo_trinh._mo`, `pl_luong.gan`, `pl_dieu_phoi._viec`, `phong_claude.yeu_cau`.

## 2. Một vòng đời việc
**Mọi việc là một dòng `yc_muc`.** `yc_muc.tt` chỉ giữ quyết định của Chủ. Việc đang chạy nằm ở **lượt** (`dk_luot`), mỗi lần gọi lịch là một lượt. Sổ trên máy chủ chỉ được nói `cho_ban`, `cho_len`, `xong`; dòng `dang`, `vuong` ở đó không còn quyền xếp ngăn.

| Trạng thái | Ai chuyển | Bằng chứng |
|---|---|---|
| Chờ duyệt | người gửi, máy gom | `tt='moi'` |
| Sẵn sàng | Chủ | `tt='hang'`, không có lượt mở |
| Đang mở phiên | Chủ bấm, công tắc | lượt `goi`, `mo`, `chua_ro` |
| Đang làm | máy, khi phiên đọc việc bằng khóa của mình | lượt `nhan`, dấu sống dưới 120 phút |
| Đứng im | máy tính lúc đọc | lượt `nhan`, quá 120 phút |
| Chờ bạn quyết | phiên | dòng `cho_ban` ở nhánh (`pl_git`) hoặc Sổ |
| Chờ lên | máy | commit của nhánh nằm trong `main` và Sổ nhánh ghi `cho_len` đúng YC. GitHub đạt mà chưa ghép thì vẫn Đang làm, nhãn "chờ ghép" |
| Xong | máy | Sổ của bản **đang chạy** có `duyet` chứa YC |

Để sau, Không làm là quyết định của Chủ, đóng luôn lượt đang mở. Dấu sống là giờ mới nhất của: đọc việc theo lượt, nhịp nhắc YC, commit ở nhánh có `-yc-<số>-`. Màn luôn ghi "tin cuối lúc". `pl_luong.gan` là **hàm duy nhất** xếp ngăn; ba nơi kia gọi nó.

**Mã lượt chống làm trùng.** CRM gửi `LUOT-57 YC-12, YC-15`. Phiên chạy `doc_yeu_cau.py --luot 57`:
- Lượt còn mở, chưa ai nhận: ghi `nhan` + mã phiên, trả nội dung. "Chưa rõ" tự hết.
- Cùng phiên đọc lại: trả như cũ.
- Phiên khác, tài khoản khác, hoặc lượt đã đóng: 409 "Dừng, không làm", mã thoát 4.

Lệnh gửi đi chỉ có mã, nên phiên bị từ chối không có nội dung để làm. Trước khi đẩy, phiên hỏi lại `--con 57`.

## 3. Dữ liệu và đường gọi
```sql
dk_tk(ma TEXT PRIMARY KEY, ten, vai CHECK(vai IN('truong','coder')), thu_tu INT, bat INT, tran INT, het_toi TEXT, nghi_ly TEXT)
dk_luot(id INTEGER PRIMARY KEY, tk, tt CHECK(tt IN('goi','mo','chua_ro','nhan','hong','dong')), phien, ky INT, boi INT, may INT,
  luc, nhan_luc, song_luc, dong_luc, ly)            -- chỉ mục (tk,luc), (tt)
dk_luot_viec(luot INT, yc_id INT, mo INT, PRIMARY KEY(luot,yc_id))
  -- UNIQUE INDEX (yc_id) WHERE mo=1: hai lượt không cùng giữ một việc
dk_ls(id INTEGER PRIMARY KEY, luc, kieu, boi, tk, tu_tk, luot, yc_id, ly)  -- chỉ mục (luc,id); trigger chặn UPDATE, DELETE
rieng['dk_doi'] = {truong, ky, luc, ly}
```
Mở, đóng lượt đổi `dk_luot`, `dk_luot_viec`, `yc_muc`, `dk_ls` trong cùng `ghi()`. Lịch sử không chép câu lệnh, ghép với `yc_ls` lúc đọc.

- **Dùng lại:** `dp_phieu`, `yc_ls`, `yc_anh`, `yc_sua.them`, `App.VC.oTep`, `can_mk`, `yc_giao_tu` làm công tắc duy nhất. **Bỏ `dk_lenh` trong nháp**: `dp_phieu` đã đủ, "Tự chia" là không có phiếu.
- **Bỏ:** mức token bấm tay (thay bằng `het_toi`), câu nhắc phải chép dán, khóa chung (sau chuyển tiếp).
- **Khóa giao:** qt giữ tệp cũ, người khác `bi-mat-giao-doi-<ma>.json`, quyền 600. Không bao giờ nhận mật khẩu Claude.
- **Khóa đọc:** ô `yc_tu_xa:<ma>` cho **cả qt**. Ô cũ là khóa chung cho cả ba, coi là của qt như nháp thì lc, th sẽ bị ghi nhận là qt. Khóa chung vẫn đọc được trong lúc chuyển, không nhận được lượt; đủ ba khóa mới thì nhắc Chủ bỏ.

Quyền của mọi đường màn: `pl_dau_vao._quyen`, khách thuê 404. MK là phải `can_mk`.

| Đường | Vào → ra |
|---|---|
| `GET .../phong-lap-trinh/dieu-phoi` | giữ mọi trường cũ, thêm `doi:{truong, ky, cong_tac, tk:[{ma, ten, vai, thu_tu, bat, tran, hom_nay, dang, het_toi, giao:{noi, duoi}, doc:{co, het, dung}}], luot:[{id, tk, tt, ma:[YC], phien, luc, tin}]}` |
| `POST .../dieu-khien` `{viec:'lenh', chu, anh, uu, tk?}` | `{id, ma, luot?, phien?}`; thêm việc, ảnh, phiếu trong một `ghi()`, xong mới gọi Claude |
| `{viec:'giao_tiep'｜'dong', luot}` | `{luot}`; đóng lượt cũ rồi mới mở |
| `{viec:'thay_phien', luot}` | ghi `mo`, dùng khi chưa rõ |
| `{viec:'tk', ma, ten, thu_tu, tran, bat}` | `{tk}`; tăng trần cần MK, tạm nghỉ thì không |
| `{viec:'vai'｜'truong', ma, ky}` MK | `{truong, ky}`; `ky` cũ thì 409 |
| `{viec:'khoa_giao'｜'bo_giao'｜'tao_doc'｜'bo_doc', ma}` MK | khóa đọc hiện một lần; khóa giao không trả lại |
| `GET .../dieu-khien/lich-su?tk=&kieu=&tu=&den=&trang=&moi=` | `{ds, tong, trang, moi}`, tối đa 100 |
| `GET /so-yeu-cau/tu-xa?luot=` hoặc `?con=` | khóa đọc; dạng cũ + `luot`, hoặc `{con}` |

Coder chỉ nhận việc của lượt, phiếu mang mã mình; ảnh cũng vậy. Không có `luot` thì vẫn chạy như cũ.

**Nâng cấp:** `CREATE IF NOT EXISTS`; gieo qt trưởng, lc và th coder, chưa có khóa thì tắt. Dòng `gui` có `phien` và chưa xong thành lượt `nhan`, lấy giờ `gui` làm dấu sống, nên việc cũ hiện Đứng im thật. Dấu `yc_giao_dau` thành lượt `chua_ro`. Chạy lại không nhân đôi.
**Lùi bản:** tắt công tắc trước. Vẫn ghi `yc_muc.gui`, `phien`, `yc_giao_dau` thêm hai bản để mã cũ đọc đúng; không xóa bảng mới.

## 4. Trưởng và lượt
**Phản biện:** nháp cho Coder chỉ nhận việc đích danh, Trưởng nhận phần còn lại. Đó đúng là cảnh "dồn một người". Chốt: CRM tự chia bằng `goi_y` cho mọi tài khoản bật, có đủ hai khóa, còn trần, đang rảnh. Trưởng nhận việc không ai hợp, chia lệnh lớn, ghép bản. Mỗi tài khoản một phiên cùng lúc.

Trưởng là một con trỏ do CRM giữ, phiên không tự nhận. Đổi: trong `ghi()` so `ky`, đúng mới ghi `ky+1`.

| Tình huống | Kết quả đúng |
|---|---|
| Hai luồng cùng đổi Trưởng | luồng sau thấy `ky` khác, thôi |
| Gọi Trưởng báo hết lượt | lượt `hong`, `het_toi` = +5 giờ (số tự đặt, ghi rõ trên màn); chuyển người kế theo `thu_tu`, rồi mới gọi lại |
| Coder hết lượt | nghỉ coder đó, việc về hàng; phiếu đích danh thì giữ và hỏi Chủ |
| Quá lượt mở trong giờ, mạng lỗi | nghỉ 30 phút, không đổi Trưởng |
| Khóa hỏng | tắt tài khoản, báo; là Trưởng thì chuyển |
| Hết người kế | tắt công tắc, một chuông |
| Chưa rõ, rồi phiên nhận | thành Đang làm |
| Chưa rõ hoặc đã mở, 15 phút không nhận | đóng, mở lại một lần; lần hai hỏng thì hỏi Chủ |
| Phiên cũ tới muộn | 409, dừng |
| CRM tắt giữa lúc gọi | lượt `goi` thành `chua_ro` khi mở lại |
| Đổi Trưởng khi lượt cũ đang làm | lượt cũ làm nốt, chỉ lượt mới theo Trưởng mới |
| Chuyển việc giữa chừng | đóng lượt cũ, lượt mới làm tiếp đúng nhánh; bên cũ hỏi `--con` thấy hết, không `--force` |
| Trưởng cũ có lượt lại | thành người kế |
| Chủ sửa chữ khi phiên đang làm | đóng lượt, việc về Chờ bạn, không tự mở |
| Đủ trần | chờ mai |

CRM **không biết** phiên hết lượt giữa chừng, chỉ thấy im. CRM cũng không chặn được `git push`; `--con` là quy tắc, không phải khóa cứng.

## 5. Mối nguy
(Lược khỏi kho công khai. Chủ dự án giữ bản đủ.)

## 6. Chia luồng
**Trước hết** gộp `qt-doi-tu-giao`, rồi `qt-doi-bang-agent`; sau đó mới cắt hoặc cập nhật `qt-doi-trung-tam-lenh`. Nhánh tự giao đang sửa đúng `yc_giao_doi`, `yc_tu_xa`, `yc_duyet`, `pl_luong`, `may_chu`.

| Luồng | Giữ tệp |
|---|---|
| 1. Lõi (`lap-trinh-may`) | mới `dk_so.py` (bảng, lượt, chỉ nạp `nen`), `dk_doi.py` (Trưởng, chọn người), `api_dieu_khien.py`; sửa `yc_giao_doi`, `yc_tu_giao`, `xem_tu_xa`, `yc_tu_xa`, `may_chu`; `ban-cat/doc_yeu_cau.py` |
| 2. Vòng đời (`lap-trinh-may 2`) | `pl_luong`, `lo_trinh`, `phong_claude.yeu_cau`, `pl_dieu_phoi`, `so_yeu_cau` (dòng `dang` mới phải có YC) |
| 3. Màn (`lap-trinh-man`) | `pl-dieu-phoi.js`, mới `dk-tk.js`, `dk-doi.css`; `phong-lap-trinh.js` một dòng; bài hướng dẫn |
| 4. Kiểm (`kiem-thu`, `bao-mat`) | mới `kiem/dk_doi_kiem.py`, `kiem/dk_vong_doi_kiem.py`; khai ở `chot.py` |

Thứ tự: `dk_so.py` và dạng trả về trước; luồng 1, 2, 3 song song; ghép 1, 2, 3; cuối cùng `DOC.md`, `CACH-LAM-VIEC.md`, `CLAUDE.md` mục 8 ("qt điều phối" thành "Trưởng đang trực"). Không đụng `khoa_ket_noi.py` khi `th-don-quyen-khoa` chưa gộp.

**Nên đơn giản hơn:** đợt 1 làm hai tài khoản chạy thật trọn một việc rồi mới bật ba. Không làm bầu chọn giữa các phiên, không làm bảng tính điểm Trưởng, không dựng đường ghi thứ hai cho phiên.

**Chủ phải làm một lần mỗi tài khoản, CRM không làm thay được:** gắn kho vào lịch, cho lịch đẩy nhánh `viec/`, dán câu Instructions mới, dán hai khóa. Nút Thử mở một phiên thật, xong khi CRM thấy phiên nhận lượt **và** một nhánh thử được đẩy.