# Quy ước giao diện và mã, bản 3 (nhận diện Hải Phong)

Đọc cùng `GIAO-KEO.md` (API và nghiệp vụ). Chỗ nào khác nhau thì theo tệp này.

## Tư duy thiết kế
1. **Mỗi màn trả lời một câu hỏi trước**: câu đó phải thấy trong 2 giây ở phần trên cùng, không cuộn. Phần còn lại là chi tiết.
2. **Ba lớp thông tin**: (a) số hoặc việc chính, to và đậm; (b) danh sách hoặc biểu đồ; (c) chi tiết hiếm dùng thì cất vào hồ sơ, tab, menu "⋯", "Xem thêm". Không bày hết ra màn.
3. **Bớt chữ**: câu giải thích chuyển vào `title`, ô `giai` hoặc bỏ. Không lặp nhãn đã rõ từ ngữ cảnh. Một dòng danh sách tối đa 2 tầng chữ. Thay chữ bằng hình khi hiểu nhanh hơn: chữ cái đầu tên, nhãn màu trạng thái, biểu tượng, thanh nhỏ, đường nhỏ.
4. **Một nút chính mỗi vùng**; thao tác phụ là nút viền, thao tác hiếm vào `App.menu`. Trên một dòng danh sách tối đa 2 nút.
5. Khoảng trắng theo nhịp 4/8/12/16/24. Khối cùng hàng cao bằng nhau. Số căn phải, chữ căn trái. Không thẻ lồng thẻ, không viền chồng viền, không gạch màu bên cạnh khối, không chữ in hoa toàn bộ, không emoji. Chuyển sắc chỉ dùng loại nhạt có sẵn ở `chuyen-dong.css` (ô số theo loại, ô số chính), không tự chế thêm.
6. Màu: xanh navy cho thao tác và loạt dữ liệu chính; vàng Hải Phong chỉ để nhấn (đang chọn, mốc đạt); đỏ chỉ cho quá hạn, nguy hiểm; xanh lá cho tốt. Chỉ dùng biến màu trong `chung.css`. Tương phản chữ ≥ 4.5. Dự án có thể đổi bộ nhận diện nên không viết cứng màu xanh, xám, vàng nhấn, font: dùng biến gốc, hoặc bậc `--lam-*` (xanh), `--xam-*` (xám), `--ben-*` (thanh bên), `--vang-hp-*` (vàng nhấn) có sẵn; chữ trên nền `--chinh` là `--chinh-chu`; chữ số nhỏ `font: 600 12px/20px var(--phong-so), sans-serif`. Màu nghĩa, màu nhãn kênh, hãng, huy chương thì giữ cứng.
7. Chữ trên màn: tiếng Việt đời thường, ngắn, đúng dấu, không thuật ngữ kỹ thuật, không gạch ngang dài.
8. Có đủ trạng thái: đang tải, trống (nói làm gì tiếp), lỗi, không có quyền.

## Máy tính 1366 và 1920, điện thoại 390
- Cùng một mã HTML, đổi bố cục bằng CSS ở `@media (max-width: 860px)`. Máy tính bảng 1024 không vỡ.
- Điện thoại phải như ứng dụng: thanh trên có tên màn (h1 trong `.dau` tự ẩn), thanh dưới có sẵn, hộp thoại tự thành tấm trượt từ dưới, ngăn kéo tự thành cả màn. Vùng chạm ≥ 44px, chữ ô nhập 16px, không tràn ngang, việc hay làm nằm trong tầm ngón cái, số điện thoại bấm gọi được (`<a href="tel:...">`).
- Bảng: thêm lớp `the` vào `.bang`; mỗi `td` có `data-nhan="Tên cột"`, `td.dau-the` (tiêu đề thẻ), `td.goc-the` (góc phải trên, thường là trạng thái), `td.ca-dong`, `td.bo-dd` (ẩn trên điện thoại). Điện thoại chỉ giữ 3–5 mẩu tin quan trọng mỗi thẻ.
- Thanh lọc `.loc`, `.tab` tự vuốt ngang.

## Bộ lọc và thanh công cụ
- `js/loc-hinh.js` tự gắn hình cho mọi ô chọn nằm trong thanh lọc hoặc hộp lọc và mở danh sách có hình. Màn chỉ việc viết `chon(...)` như cũ, đặt `nhan` cho đúng nghĩa vì hình đoán theo nhãn. Không muốn có hình: `data-khong-hinh`. Ô nằm ngoài thanh quen thuộc: `data-co-hinh`.
- Kênh, hãng, trạng thái mới chưa có hình đúng thì thêm một dòng vào bảng KENH, HANG, TT ở đầu tệp, không làm riêng ở màn. Nơi khác cần hình: `App.hinhLoc(nhãn, chữ, giá trị)`. Màn không có `App.meta.users` thì báo người bằng `App.bietNguoi([{ten, anh, gioi}])`.
- `css/loc-hinh.css` giữ bốn số chung của mọi thanh: cao 38px (điện thoại 44px), cách nhau 8px, cách phần dưới 12px, ô chọn rộng 210px. Màn không đặt lại.

## Tấm số có hình (mẫu: màn Khai thác khách)
- `js/tam.js` + `css/tam.css`: `Tam.nhom` ô lọc có màu thay dãy tab chữ, `Tam.tien` một con số chính trên tấm xanh đậm, `Tam.cot / dai / hang / vong` mỗi tấm một hình, `Tam.luoi` xếp tấm. Bấm vào hình là lọc danh sách.
- Hình phải trả lời câu người dùng hỏi khi mở màn. Số trên hình cùng điều kiện lọc, cùng phạm vi quyền với danh sách. Chưa có số thì ẩn tấm.
- Màn làm việc hằng ngày của sale: danh sách vẫn thấy ngay, phần hình thu gọn được và nhớ lựa chọn; điện thoại mặc định thu gọn.

## Tên, mô tả, ảnh khi gửi link
- Màn mới: thêm một dòng vào `trung_tam/man_hinh.py` rồi chạy `node huong-dan/cong-cu/ve-anh-xem.mjs <mã màn>`. Bài kiểm `xem_man_kiem.py` báo hỏng nếu quên.
- Link gửi cho nhau là `/<dự án>/<màn>`, `/admin/<màn>`, `/toi/<màn>`. Trang này ai cũng mở được: chỉ tên màn và mô tả chung, không tên dự án, không số liệu, không ảnh chụp màn thật.

## Sinh động mà nhẹ
- `chuyen-dong.js` và `chuyen-dong.css` tự lo cho mọi màn: khối hiện lần lượt, số chạy, cột và đường mọc lên, số vừa đổi sáng nhẹ, bộ lọc trên điện thoại gom vào nút Lọc. Không viết lại ở từng màn.
- Chuyển động chỉ khi người dùng vừa thao tác hoặc số thật sự đổi, dưới 0,6 giây, chỉ `transform` và `opacity`. Không chạy lặp vô hạn, không `backdrop-filter`. Kiểu mới phải đặt sau `html:not(.nhe)`.
- Màu theo loại số: `oSo` tự chọn biểu tượng và màu theo tên (bảng LOAI_SO trong `core.js`), muốn khác thì truyền `icon`, `mau`. Tên khối kèm biểu tượng: `BD.tieu`. Câu đọc nhanh đầu màn: `BD.ket`.
- Số đứng ngoài ô số muốn chạy: `data-chay="ten"`. Kỳ chưa có số: `kyTrong()` đặt dưới thanh ngày.
- Điện thoại: dữ liệu đầu tiên hiện trong 220px từ đầu màn. Thẻ đơn không quá 150px, thẻ việc không quá 110px. Ô rỗng thì ẩn. Tạo mới nằm ở nút cộng thanh dưới, không thêm nút nổi riêng.
- Thanh dưới do `App.thanhDuoi` (`js/khung-app.js`) tự chọn màn: cùng nhóm menu với màn đang mở, màn đã ghim rồi màn hay mở đứng trước, ô cuối là màn hay dùng nhất ở nhóm khác. Màn mới chỉ cần nằm đúng nhóm menu; tên dài quá 11 chữ thì thêm tên gọn vào `TEN_NGAN` ở `khoi-dong.js`.

## Dùng lại, không tự chế
- `core.js`: `html ve on $ $$ fmt api icon chon o oNgay nvChon trong nhanTT hanChu tre`, `App.modal / hoi / lam / toast / menu / diToi / lamMoi / moKhach`, `chuDau(ten, 'be'|'to')`, `phanTrang({tong,trang,moi})`, `App.chiaTrang(host, ds, ve1, moi)`, `oSo({ten,so,phu,doi,tia,icon,href,chinh,giai})` đặt trong `<div class="dai-so">`, `doiKy(nay, truoc, {nguoc, diem})`, `ky.khoang/chu/hopLe`.
- `bieu-do.js`: `BD.cot / duong / ngang / ty / nhiet / tia / bangSo / chuGiai / tienGon` (hướng dẫn ở đầu tệp). Mỗi biểu đồ có tên, từ 2 loạt trở lên phải có chú giải, kèm `BD.bangSo` khi có trục. Không trục kép, không bánh tròn. Tối đa 5 màu, còn lại gộp "Khác".
- `chung.css`: `.khoi .khoi-dau .o-luoi(.r3 .r4 .r5 .r6 .r7 .r8) .dai-so .bang .tab .tab.gach .nhac .co-dd .cong-tac .cat .an-chu .doi`.
- Kiểu riêng của trang viết trong tệp css của trang, tiền tố tên trang. Màn đang có lớp riêng không còn dùng thì xóa.

## Số điện thoại
- Chỗ nào hiện số để gọi thì viết bằng `soMang(so)` (core.js): số kèm nhãn nhà mạng. Chỉ có nút Gọi mà không hiện số thì đặt `nhanMang(so)` cạnh tên. `fmt.sdt` chỉ dùng cho chữ chép, xuất tệp, title.
- Số của khách gọi được: `tenGoi(tên, so, k)` đặt biểu tượng gọi ngay sau tên, `soMang(so, k)` biến số thành nút, `nutBamGoi(so, k)` là thuộc tính cho nút Gọi có sẵn. `k = {ten, id, viec, dnc}`, luôn truyền `dnc`: khách không liên hệ thì chỉ còn chữ. Cả ba mở chung `App.bangGoi` (gọi máy, Zalo, chép số), máy tính và điện thoại như nhau. Không viết `href="tel:"` riêng cho khách.
- Người dùng chọn gọi thì trang phát sự kiện `goi-khach` với `{id, viec}`; `viec.js` và `ho-so.js` nghe để mở ô ghi kết quả khi quay lại.

## Tiêu đề bảng
Màu và cách dính nằm ở `cot.css`, `cot.js`, dùng chung cho mọi `.bang > table > thead`: nền `--dau-bang`, chữ trắng, tự đứng yên dưới thanh trên và thanh lọc đang dính. Màn không tự đặt nền, màu chữ cho `thead`; cần nhấn thì dùng biến màu có sẵn, biến đã đổi sang bản sáng trong tiêu đề. Bảng rộng hơn khung và dài hơn màn thì tự cuộn trong khung (điện thoại thì không).

## Phân trang
Luôn nằm **trên đầu bảng**, không để cuối. Màn có thanh công cụ thì đặt vào ô `<div class="cho-pt" data-cho-pt></div>` trong thanh đó; còn lại đặt ngay đầu khung `.bang`, trước `<table>`.
Mọi bảng, danh sách có thể dài quá 20 dòng đều phân trang. Dữ liệu lớn (khách, đơn, việc, phiếu, nhật ký): máy chủ phân trang (`trang`, `moi_trang` → `{ds, tong}`), giao diện dùng `phanTrang`, số trang nằm trên đường dẫn. Bảng đã có sẵn dữ liệu (báo cáo, hồ sơ): `App.chiaTrang`.

## Phân quyền
- Danh sách quyền ở `crm/quyen.py`. Máy chủ: `@route(..., quyen='khoa')`, `x.co('khoa')`, `quyen.co(user, 'khoa')`. Giao diện: `App.co('khoa')`. Không dùng `App.laQL`, không so `role` (trừ `role === 'quanly'` khi thật sự nói về tài khoản quản lý). `App.meta.users[i].sale` = được chia khách.
- Nút, tab, ô chỉ hiện khi có quyền; không có `ghi` thì ẩn hết nút thêm, sửa (vai trò Giám đốc chỉ xem). Trang gọi API nào thì phải chịu được trường hợp người đó không có quyền gọi API ấy.
- Vai trò có sẵn: quanly, giam_doc (chỉ xem), truong_nhom, sale, cskh.

## Nhẹ và nhanh
- Lọc theo ngày bằng khoảng `cot>=? AND cot<?`, không `substr(cot,1,10)`, để dùng được chỉ mục. Không truy vấn trong vòng lặp. Đếm và gộp bằng SQL. Chỉ trả trường màn hình cần. Mỗi lần vẽ màn gọi ít API nhất, gọi song song.
- Cột, chỉ mục mới trong `crm/core.py` do luồng "tốc độ" giữ; cần thì ghi vào báo cáo.

## Kiểm thử
- `python -X utf8 -B kiem_tra.py` (hoặc kèm tên nhóm). Phép kiểm mới viết ở `kiem/<ten>.py`, có hàm `kiem(t)`; `t` là `Nhom` trong `kiem_tra.py`.
