# Điều khiển đội và tự giao việc: bản chốt cấu trúc

Agent Cấu trúc của lc soát lại khung qt (2-cau-truc.md), 31/12/2026. Thay bản đó. Chưa được viết mã: còn Trải nghiệm, Thiết kế và chủ dự án xem mẫu. Phần khóa, bảo mật đã lược vì kho công khai.

## 1. Cho chủ dự án
**Mục tiêu:** bạn duyệt hoặc ra lệnh trên CRM, CRM tự mở phiên Claude của lc rồi th, và mỗi việc chỉ ghi "đang làm" khi có bằng chứng.

- **Một màn giao việc.** Màn Điều phối đổi tên thành Điều khiển đội, thêm ô ra lệnh kèm ảnh, tài khoản, khóa, lịch sử. Duyệt việc vẫn là nơi duyệt.
- **Phiên treo không chặn cả đội.** Im 2 giờ thì việc hiện "Đứng im", chỗ được nhả cho việc khác. Việc đang treo không tự giao lại, tránh hai phiên làm trùng.
- **Lệnh bạn gõ luôn được nhận**, kể cả khi máy chưa đoán được chỗ sửa.
- **Đổi Trưởng, tắt tài khoản là một nút bấm.** qt tắt sẵn, lc là Trưởng.
- **Mỗi tài khoản có khóa riêng.** Lưu xong không ai xem lại được.

### Đã chốt, 31/12/2026 (Trưởng chuyển lời chủ dự án)
- **A.** Khóa đọc của từng tài khoản được ghi đúng một dấu "phiên này đã nhận lượt này". Không mở đường ghi nào khác.
- **B.** Tài khoản chạy tự động thì bản mới vẫn chờ bạn bấm Duyệt mới lên Golive.
- Hai câu này chưa phải là cho viết mã: màn còn chờ bạn xem mẫu.

### Còn cần bạn quyết
1. **Dán khóa mở phiên của lc, bỏ khóa đang có trên CRM?** Đề xuất: đồng ý. Màn hiện ghi đó là phiên của "tài khoản bạn", nên nhiều khả năng là của qt đã hết lượt. CRM không lưu khóa của ai nên chưa chắc.
2. **Tự giao được mở mấy phiên?** Đề xuất: mỗi tài khoản 1 phiên cùng lúc, 3 phiên một ngày.

### Không làm
Tài khoản thứ tư; máy tự đổi Trưởng; đo token; xem màn hình phiên Claude; tự trả lời câu hỏi thay bạn; tự mở lại phiên treo.

## 2. Ba câu Trưởng hỏi thêm
1. **Phần tự giao: ghép sớm nhưng khóa công tắc, chờ khung lượt mới mở.** Nhánh còn có Đồng ý đề xuất, ngăn Bỏ dở, dấu "chưa rõ đã giao", đều dùng được ngay, và để lâu thì mọi nhánh sau phải ghép lại. Nhưng chưa được bật: chưa có bài kiểm cho `yc_tu_giao.py`, và còn lỗi ở mục 3. Cách khóa: hằng `MO = False`, `bat()` trả 409, vòng nền không chạy, màn không hiện khối Tự giao.
2. **bang-agent lên trước tu-giao: được, và nên.** Ghép thử từng cặp trong ba nhánh loi-gap, bang-agent, tu-giao đều không vướng chỗ sửa. bang-agent đã có bài kiểm, không đụng `may_chu.py`. Điều kiện: soát `.claude/settings.json` và `agent_chay.py` trước, vì hai tệp tự chạy ở mọi phiên. Ghép không vướng chưa có nghĩa là chạy đúng: ghép xong phải chạy lại nhóm kiểm `pl_luong`, `phong_claude`, `claude_nhip`.
3. **Đợt 1 nhỏ nhất:** mục 7.

Thứ tự ghép: loi-gap, bang-agent, tu-giao (công tắc khóa), rồi mới cắt nhánh khung.

## 3. Lỗi có thật trong mã dở, phải sửa
| Lỗi | Bằng chứng |
|---|---|
| Phiên im giữ chỗ tới 24 giờ; khi CRM không đọc được GitHub thì giữ mãi. Mặc định 1 chỗ nên cả đội đứng | (đã thử) `pl_luong.bo_do`; `yc_tu_giao.phien_mo` đếm theo ngăn đó |
| Lệnh gõ ở Điều phối **không bao giờ** tự giao: lệnh sinh phiếu `dp_phieu`, còn `cho_giao` bỏ mọi việc có phiếu. Đây là lý do thứ hai, ngoài "chưa rõ chỗ sửa" | đọc mã `pl_dieu_phoi.giao`, `yc_tu_giao.cho_giao` |
| Việc đã kiểm đạt, chờ ghép lại hiện "Đang vướng" | (đã thử) `pl_git.buoc` trả `cho`, `xep_ngan` xếp `cho` vào vướng |
| Dòng Sổ `dang` cũ đè lên trạng thái thật: 9 dòng, 6 dòng không có mã YC | đếm trong `nhat_ky_yeu_cau` |
| Gợi ý giao và hộp chuyển việc vẫn có thể chọn qt | đọc mã `goi_y`, `hopChuyen` |

## 4. Sáu điều phải chốt
**1. Phiên treo.** Mỗi lần mở phiên là một *lượt* có số. CRM gửi đi `LUOT-57 YC-12`. Phiên phải nhận lượt mới đọc được việc; lượt đã đóng thì phiên tới muộn bị từ chối (409).
- 15 phút chưa nhận: đóng lượt, việc về hàng, nghỉ tài khoản đó, báo chuông. Thường là khóa hoặc lịch hỏng nên mở lại chỉ tốn thêm lượt.
- 120 phút không có tin: thôi tính chỗ, nhưng vẫn giữ việc và giữ tệp của nó. Bạn bấm Giao tiếp hoặc Đóng.
- Lý do: tách "chiếm chỗ" với "giữ việc" thì nhả chỗ mà không giao trùng. Hai ngưỡng là số tự đặt, chưa đo. CRM không chặn được phiên cũ đẩy mã; phiên phải hỏi `--con` trước khi đẩy, đó là quy tắc chứ không phải khóa cứng.
- Sửa: `yc_tu_giao`, `yc_giao_doi`, `pl_luong`, mới `dk_so`. Kiểm: lượt im 121 phút thì việc khác mở được, việc cũ không mở; phiên muộn nhận 409; hai luồng cùng giao một việc chỉ gọi Claude một lần.

**2. Việc chưa rõ chỗ sửa.** Lệnh bạn gõ: giao một mình một phiên, phiên chạy `ai_lam.py` trước, trùng thì hỏi lại. Việc từ Doc, nhân viên: vẫn chờ, hiện nút Giao.
- Lý do: lệnh bạn gõ thì bạn chịu trách nhiệm về ý; câu người khác mà mơ hồ thì dễ đốt lượt. Có phiếu thì giao đúng tài khoản ghi trên phiếu, không bỏ qua nữa.
- Chỗ bận hoặc hết trần: lệnh nằm trong hàng, màn nói rõ đang chờ gì.
- Sửa: `yc_tu_giao`, `pl_dieu_phoi`. Kiểm: lệnh "sửa cái này" có phiếu lc thì mở phiên lc; câu y hệt từ nhân viên thì không.

**3. Gộp.** Đồng ý với Trưởng, giữ đường `?the=dieu-phoi`. Phản biện: gộp hai màn chưa đủ, vì nút Giao còn ở Duyệt việc và Việc chờ làm. Cả ba phải đi qua một hàm `yc_giao_doi.giao()`; khi tự giao bật thì hai nút kia ẩn.
- Sửa: `pl-dieu-phoi.js`, `yc-duyet.js`, `pl-dau-vao.js`, `pl-the.js`. Kiểm: soát mã chỉ có một nơi gọi `_goi`; bật công tắc thì hai nút ẩn.

**4. Một đường đi.** `pl_luong.gan` là hàm duy nhất xếp trạng thái; `lo_trinh`, `pl_dieu_phoi`, `phong_claude` gọi nó.

| Trạng thái | Bằng chứng, không có thì không ghi |
|---|---|
| Chờ duyệt | `yc_muc.tt='moi'` |
| Sẵn sàng | `tt='hang'`, không lượt nào giữ |
| Đang mở phiên | có lượt, chưa phiên nào nhận |
| Đang làm | phiên đã nhận lượt **và** có tin trong 120 phút: đọc việc, nhịp báo, hoặc commit ở nhánh `-yc-<số>-` |
| Đứng im | đã nhận, quá 120 phút không tin. Luôn ghi "tin cuối lúc" |
| Chờ bạn quyết | nhánh hoặc Sổ có dòng `cho_ban` |
| Chờ ghép | GitHub kiểm đạt đúng mã cuối của nhánh, chưa vào `main` |
| Chờ lên | đã vào `main`, Sổ ghi `cho_len` đúng mã YC. Bạn bấm Duyệt bản (câu B) |
| Xong | bản **đang chạy** có dòng Sổ ghi mã YC đó |

- Dòng Sổ `dang`, `vuong` trên máy chủ không còn quyền xếp trạng thái. Việc làm tay ngoài CRM hiện theo nhánh, nhãn "không qua CRM".
- Sửa: `pl_luong`, `lo_trinh`, `pl_git`, `phong_claude`, `pl_dieu_phoi`. Kiểm: `pl_luong_kiem.py`, mỗi dòng trên một ca có và một ca thiếu bằng chứng.

**5. Đổi Trưởng, tắt tài khoản.** Một ô `rieng['dk_doi'] = {truong, ky, tk:{lc:{bat, tran, nghi_toi, ly}}}`; Trưởng là đúng một ô nên không thể có hai người. Lưu kèm `ky`, hai người cùng đổi thì người sau nhận 409.
- Không tắt được Trưởng khi chưa chọn người thay. Tắt ai thì hỏi chuyển luôn việc chưa bắt đầu của họ. Việc đang làm thì làm nốt.
- Việc không ghi ai: `goi_y` chọn trong các tài khoản bật, có khóa, đang trống; không ai hợp vùng thì về Trưởng. Tài khoản tắt bị chặn ở máy chủ.
- Hết lượt: nghỉ tài khoản đó, báo bạn. Không tự đổi Trưởng.
- Phiên đọc Trưởng hiện tại từ `tu-xa`; `CLAUDE.md` mục 8 đổi thành "Trưởng do CRM ghi".
- Sửa: mới `dk_doi.py`; `pl_dieu_phoi`, `yc_tu_xa`, `doc_yeu_cau.py`. Kiểm: hai luồng đổi cùng `ky` chỉ một thắng; giao cho qt nhận 409.

**6. Khóa.** Mỗi tài khoản khóa riêng. Chi tiết lược khỏi kho công khai.

## 5. Dữ liệu
```sql
dk_luot(id INTEGER PRIMARY KEY, tk TEXT, tt TEXT CHECK(tt IN('goi','mo','chua_ro','nhan','hong','dong')),
        phien TEXT, viec TEXT /* JSON mã YC, để xem lại */, boi INT, may INT, luc TEXT, nhan TEXT, tin TEXT, dong TEXT, ly TEXT)
  -- chỉ mục (tk, luc), (tt)
yc_muc.luot INTEGER NOT NULL DEFAULT 0   -- lượt đang giữ việc; chỉ mục (luot) WHERE luot>0
```
Giữ việc: `UPDATE yc_muc SET luot=? WHERE luot=0 AND id IN(...)`, thiếu một dòng là hủy cả lần ghi. Làm trong một `ghi()` cùng lúc đếm chỗ và trần; gọi Claude sau khi đã nhả khóa ghi. `goi` quá 5 phút thành `chua_ro`; phiên đầu tiên của đúng tài khoản nhận được lượt, phiên khác nhận 409.
Nâng cấp: việc `gui` có `phien` mà chưa xong thành lượt `nhan`, tin lúc giao, nên việc cũ hiện Đứng im. Chạy lại không nhân đôi.

## 6. API, lớp gọi, tải
Quyền các đường màn: `pl_dau_vao._quyen`, khách thuê 404. Lỗi: 400 dữ liệu sai, 403 quyền, 409 vừa đổi hoặc lượt đóng, 424 chưa rõ đã mở phiên.

| Đường | Vào, ra |
|---|---|
| `GET .../dieu-phoi` | giữ trường cũ, thêm `doi:{truong, ky, tk:[{ma, bat, tran, hom_nay, dang, nghi_toi, giao:{noi, duoi}, doc:{co, het, dung}}]}`, `luot:[{id, tk, tt, ma, phien, luc, tin}]` tối đa 50 |
| `POST .../dieu-khien` `{viec:'lenh', chu, anh, uu, tk?}` | `{ma, luot?, cho?}`; `cho` là câu nói đang chờ gì |
| `{viec:'giao_tiep' hoặc 'dong', luot}` | `{luot}` |
| `{viec:'tk', ma, bat, tran, ky}`, `{viec:'truong', ma, ky}` | `{truong, ky}`; tăng trần, đổi Trưởng cần mật khẩu |
| `{viec:'khoa_giao', 'bo_giao', 'tao_doc' hoặc 'bo_doc', ma, mat_khau, ...}` | tình trạng; `tao_doc` trả khóa đúng một lần |
| `GET .../dieu-khien/lich-su?tk=&trang=&moi=` | `{ds, tong, trang, moi}`, tối đa 100 |
| `GET /so-yeu-cau/tu-xa?luot=57` hoặc `?con=57` | khóa đọc; việc của lượt và dấu nhận, hoặc `{con: true/false}`. Không có `luot`: như cũ |

Gọi một chiều: `api_dieu_khien` và vòng `yc_tu_giao` → `yc_giao_doi.giao` → `dk_doi`, `dk_so` → `nen`. `yc_tu_xa`, `pl_luong` → `dk_so`. Đưa phần đọc phiếu xuống `dk_so` để `yc_tu_giao` khỏi nạp ngược `pl_dieu_phoi` trong hàm.
Tải: 3 tài khoản, 3 phiên một ngày là 9 lượt, khoảng 3.300 dòng một năm; vòng nền 60 giây; màn vẫn hỏi `nhip` 3 giây một lần, chỉ thêm một câu đếm có chỉ mục.

## 7. Các đợt
| Đợt | Gồm | Xong khi |
|---|---|---|
| 0 | Ghép ba nhánh theo mục 2, sửa nhãn "chờ ghép". Không bật gì | bộ kiểm đạt |
| **1** | `dk_so`, `dk_doi`; hai khóa theo tài khoản; `--luot`, `--con`; trạng thái mục 4; ô ra lệnh kèm ảnh; hàng tài khoản; nút Giao, Giao tiếp, Đóng. **Người bấm Giao, chưa tự chạy** | một việc nhỏ của lc đi hết: lệnh, nhận lượt, nhánh, ghép, bạn duyệt bản, hiện Xong. Sau đó dán khóa th, làm lại y vậy, không sửa mã |
| 2 | Mở công tắc tự giao, chia nhiều tài khoản, ẩn hai nút Giao cũ, lịch sử | ba ngày không giao trùng, không quá trần |
| 3 | Bỏ khóa đọc chung, bỏ phần ghi song song cho mã cũ | khóa cũ nhận 401 |

Trước đợt 1: Trải nghiệm rồi Thiết kế, **bạn xem mẫu màn và đồng ý thì mới viết mã**.
Mỗi tài khoản phải làm tay một lần trên claude.ai: tạo lịch, gắn kho, cho đẩy nhánh `viec/`, dán câu Instructions mới, lấy khóa mở phiên, gắn khóa đọc mới. CRM không làm thay được. lc đã gắn khóa chung thì tới đợt 1 phải thay một lần.

**Chia việc đợt 1, không chung tệp**
| Người | Tệp |
|---|---|
| A, máy chủ | mới `dk_so`, `dk_doi`, `api_dieu_khien`; `yc_giao_doi`, `yc_tu_giao`, `yc_tu_xa`, `xem_tu_xa`, `yc_duyet`, `may_chu`, `pl_luong`, `lo_trinh`, `phong_claude`, `pl_dieu_phoi`, `pl_git`; `doc_yeu_cau.py` |
| B, màn | `pl-dieu-phoi.js`, mới `dk-tk.js`, `dk-lenh.js`, css; `phong-lap-trinh.js`, `pl-the.js`; bài hướng dẫn. Đợt 2 thêm `yc-duyet.js`, `pl-dau-vao.js` |
| Kiểm, người khác | mới `dk_luot_kiem.py`, `yc_tu_giao_kiem.py`; `pl_luong_kiem.py`, `yc_giao_doi_kiem.py`, `yc_tu_xa_kiem.py`, `chot.py` |

`DOC.md`, `CLAUDE.md`, `CACH-LAM-VIEC.md` sửa cuối cùng, một người.
**Mã dở:** giữ `yc_quyet`, `giao()` và cách xử lý "chưa rõ", chia nhóm, trần ngày. Sửa `phien_mo`, `cho_giao`, `bo_do`, chỗ lưu khóa. Bỏ sau khi lượt thay: `yc_giao_dau`, bộ đếm `dem` (đếm thẳng từ `dk_luot`), số `cung` chung cho cả đội.

**Quay lại nếu hỏng:** tắt công tắc, bấm Đóng các lượt, lùi bản. Vẫn ghi `gui`, `phien`, `yc_giao_dau` tới đợt 3 để mã cũ đọc đúng. Không xóa bảng, cột mới.

## 10. Khác khung qt ở đâu
| Khung qt | Bản chốt | Vì sao |
|---|---|---|
| Vai Trưởng lưu ở cả `dk_tk.vai` và `rieng.truong` | một ô | hai nguồn sẽ lệch |
| Bốn bảng mới | một bảng, một cột, một ô `rieng` | ba tài khoản, chừng chục lượt một ngày; lịch sử đã có ở `yc_ls`, nhật ký, `dk_luot` |
| Trưởng hết lượt thì máy tự chuyển người kế | nghỉ và báo, bạn đổi | tránh đổi vai lúc bạn không biết |
| 15 phút không nhận thì tự mở lại một lần | không mở lại | thường do khóa, lịch hỏng |
| Gieo qt làm Trưởng, tệp khóa cũ là của qt | lc Trưởng, th bật khi có khóa, qt tắt; tệp cũ không gán ai | tình hình đã đổi, CRM không biết khóa của ai |
| tu-giao rồi bang-agent | bang-agent rồi tu-giao, công tắc khóa | mục 2 |
| Bốn luồng, hai người cùng sửa máy chủ | hai người viết, một người kiểm | trạng thái và lượt dính nhau |
| Chưa nêu | phiếu chặn tự giao; chờ ghép hiện nhầm là vướng; giữ chỗ mãi khi mất GitHub; còn hai nút Giao ở màn khác | mục 3, mục 4 |

Giữ nguyên từ khung qt: gộp màn, mã lượt, ngưỡng 15 và 120 phút, khóa đọc riêng từng tài khoản, dòng `dang` mất quyền, câu A và B.
**Chưa chắc:** khóa đang có là của tài khoản nào; lịch của lc, th có đẩy được nhánh không; mã phiên trong máy cloud có trùng mã Claude trả về lúc mở không. Hai điều sau phải thử thật ở đầu đợt 1.

## 11. Bù sau bước Trải nghiệm, lc chốt 31/12/2026
- **Trả lời câu máy hỏi.** Thêm `POST .../dieu-khien {viec:'tra', khoa, dau, dong_y|chu}` → `{tt}`. `khoa` là mã dòng Sổ `cho_ban` trong nhánh, `dau` là dấu của nguyên câu hỏi; câu đã đổi thì 409. Lưu ở chỗ `yc_quyet` đang lưu, không thêm bảng. Phiên đọc câu trả lời qua khóa đọc (`?luot=`, `?con=`), không chờ lên bản. Phiên cũ đã im quá 120 phút thì việc vào nhóm Giao tiếp, người bấm mới mở phiên mới. Câu trả lời không thay cho nút Duyệt bản.
- **Máy đang kiểm, kiểm hỏng:** là dòng phụ của Đang làm, không thêm trạng thái. Hỏng và im quá 120 phút thì thành Đứng im.
- **Lệnh gõ** nhận từ 2 chữ cái, hoặc chỉ có ảnh. Việc và ảnh lưu trong một lần gọi: ảnh hỏng thì không sinh việc.
- **Giao từ cửa nào** thì Điều khiển đội cũng hiện, cùng nhãn. Mất mạng thì câu báo không bị đồng hồ ghi đè.
