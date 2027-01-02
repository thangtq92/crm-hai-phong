---
ten: Làm dự án cho công ty khác
hoi: Nhận làm dự án cho khách là công ty, theo dõi ai làm, ai duyệt, trễ ở đâu bằng cách nào?
tom: Tạo dự án loại Dịch vụ, ghi từng hạng mục phải giao, gán người làm và hạn. Mỗi hạng mục đi qua hai lần duyệt, nhìn một màn là biết đang chờ ai.
ai: quanly, giam_doc, truong_nhom, marketing
man: ke-hoach, cho-duyet, tri-thuc, doi-ngu, bao-cao-tuan, bao-cao-nguoi
tep: trung_tam/web/js/du-an-dv.js, trung_tam/web/js/du-an.js, trung_tam/web/js/tong-quan.js, trung_tam/viec_dv.py, trung_tam/du_an_dv.py, loi/crm/dv_quyen.py, loi/crm/dich_vu.py, loi/crm/api_dich_vu.py, loi/crm/api_tri_thuc.py, loi/web/js/dv-chung.js, loi/web/js/dv-ke-hoach.js, loi/web/js/dv-duyet.js, loi/web/js/dv-tri-thuc.js, loi/web/js/dv-tong-quan.js, loi/crm/dv_quan_ly.py, loi/crm/api_dv_quan_ly.py, loi/crm/dv_noi_bo.py, loi/web/js/dv-xem.js, loi/web/js/dv-doi-ngu.js, loi/web/js/dv-tuan.js, loi/web/js/dv-bct.js, loi/crm/dv_bct.py, loi/crm/api_dv_bct.py, loi/crm/dv_bh.py, loi/web/js/dv-bai-hoc.js, loi/crm/dv_vai.py, loi/crm/dv_nhap.py, loi/crm/dv_nhap_nguoi.py, loi/crm/dv_nhap_ghi.py, loi/crm/dv_nhap_sua.py, loi/crm/dv_ben_khach.py, loi/web/js/dv-nhap.js, loi/crm/dv_ke_ky.py, loi/crm/dv_danh_muc.py, loi/web/js/dv-ke-ky.js, loi/crm/dv_duyet_cap.py, loi/crm/dv_loc_ky.py, loi/web/js/dv-loc-ky.js, loi/crm/dv_bct_ky.py, loi/crm/dv_ky_hd.py, loi/crm/api_dv_mau.py, loi/crm/kho_mau.py, loi/web/js/dv-mau.js, loi/crm/dv_ket_qua.py, loi/web/js/dv-ket-qua.js, loi/crm/dv_bc_nguoi.py, loi/web/js/dv-bc-nguoi.js, loi/crm/dv_bct_thang.py, loi/web/js/dv-bct-thang.js, loi/crm/dv_tl_kt.py, loi/web/js/dv-tl-kt.js, loi/crm/dv_cung_lam.py, loi/web/js/dv-cung-lam.js, loi/crm/dv_trao_doi.py, loi/crm/dv_roadmap.py, loi/crm/api_dv_roadmap.py, loi/web/js/dv-roadmap.js, loi/crm/dv_ai.py, loi/crm/dv_ai_doi.py, loi/crm/dv_ai_duyet.py, loi/crm/dv_ai_nhip.py, loi/crm/api_dv_ai.py, loi/web/js/dv-ai.js, loi/web/js/dv-ls-duyet.js
tiep: phoi-hop-hai-ben, cong-doi-tac, hop-dong-cam-ket, quan-tri-marketing, giao-viec-theo-muc-tieu, viec-duoc-giao, tai-khoan-du-an
---
Làm cho khách là công ty thì không có đơn hàng hay doanh số mỗi ngày. Điều cần biết là: còn phải giao những gì, ai đang làm, phần nào chờ duyệt và chờ từ bao giờ. Dự án loại Dịch vụ có bộ màn riêng cho việc này. Tài khoản, chấm công, thông báo vẫn dùng chung.

## Tạo dự án

Chủ hệ thống mở màn Dự án, bấm [[Tạo dự án]] và chọn loại trước.

:::hinh dv-loai Chọn loại dự án
le | [[Bán lẻ]] | Bán sản phẩm cho người mua, có khách, đơn, quảng cáo.
dv | [[Dịch vụ cho công ty khác]] | Làm theo kế hoạch, giao người làm, hai bên duyệt.
tiep | [[Tiếp]] | Loại dự án tạo xong không đổi được, nên chọn đúng từ đầu.
:::

Các bước còn lại:

1. **Tên và khách hàng.** Tên khách hiện ở bước khách duyệt. Khách có đội cùng làm thì ghi vào [[Đội làm phía khách]].
2. **Giai đoạn.** Mỗi giai đoạn một dòng, có ngày bắt đầu và kết thúc. Chưa rõ ngày thì để trống.
3. **Hạng mục.** Gõ từng dòng, hoặc bấm [[Dán từ Excel]] với bốn cột Tên, Giai đoạn, Loại, Hạn. Hạn ghi ngày/tháng/năm. Bỏ tích [[Khách duyệt]] ở hạng mục nội bộ.
4. **Người tham gia.** Chọn người và vai trò.
5. **Xem lại** rồi bấm [[Tạo dự án]]. Muốn tập dùng trước thì bật [[Nhập dữ liệu mẫu để dùng thử]]: có thêm hạng mục mẫu ở đủ các bước duyệt, xóa sạch được trong Cài đặt.

Muốn CRM và cổng đối tác mang màu, logo của khách thì xem [Màu và logo riêng cho từng dự án](cai-dat-he-thong#mau-va-logo-rieng-cho-tung-du-an).

| Vai trò | Làm được gì |
|---|---|
| [[Quản lý dự án]] | Toàn quyền, gồm phân quyền |
| [[Người duyệt]] | Lập kế hoạch, giao việc, duyệt, ghi kết quả khách duyệt |
| [[Nhân viên làm]] | Chỉ thấy phần được giao, gửi duyệt |
| [[Kế toán]] | Xem tiến độ, không sửa |

Màn [[Phòng Media]] để làm video cho khách lúc đầu chỉ Quản lý dự án thấy. Vai khác cần dùng thì bật trong [Phân quyền](ai-xem-duoc-gi), cách làm xem bài [Làm video ở Phòng Media](lam-video-phong-media).

## Lập kế hoạch và giao người làm

:::hinh dv-ke-hoach Màn Kế hoạch và hạng mục
loc | Hàng ô trạng thái | Vừa đếm vừa lọc. Bấm [[Trễ hạn]] để xem ngay phần đang chậm.
xem | Các cách xem | [[Danh sách]], [[Roadmap]], [[Bảng việc]], [[Dòng thời gian]], [[Lịch]], [[Theo kỳ]].
tim | Ô tìm và bộ lọc | Lọc theo bên làm, giai đoạn, người làm, loại, chiến dịch, mức ưu tiên.
gd | [[Giai đoạn]] | Thêm, sửa, bỏ giai đoạn.
them | [[Thêm hạng mục]] | Ghi tên, thế nào là xong, người làm, hạn.
dong | Một hạng mục | Bấm vào để xem chi tiết, lịch sử và các nút duyệt.
:::

Hạng mục chưa có người làm hiện [[Chưa bắt đầu]] và có nút [[Giao người]] ngay trên dòng. Chỉ khi đã giao, người làm và người điều phối mới thấy [[Gửi duyệt]]. Ô [[Gom theo]] chia bảng theo giai đoạn, người làm, bên làm, loại hoặc việc cha, bấm tên nhóm để thu gọn.

Chọn người làm xong, CRM tự tạo một phiếu trong Việc của tôi của người đó và báo chuông. Đổi hạn hay đổi người trong kế hoạch thì phiếu đổi theo. Người làm có thể bấm ngay trên phiếu, không cần mở dự án.

:::luu-y
Người giữ quyền lập kế hoạch giao được cho mọi thành viên của dự án, kể cả người không phải nhân viên dưới quyền mình. Vì vậy chỉ cho vai [[Người duyệt]] với người thật sự điều phối dự án.
:::

### Giao nhiều hạng mục một lần

Kế hoạch mới nhập thường chưa có người làm. Không cần mở từng dòng:

1. Ở [[Danh sách]], tích các hạng mục cùng giao cho một người.
2. Bấm [[Giao, đặt hạn]] ở thanh hiện ra bên dưới.
3. Chọn người làm, hạn, ưu tiên. Ô nào để [[Giữ nguyên]] thì không đổi. Chưa biết hạn vẫn giao được, đặt hạn sau. Việc đã giao và đã có hạn thì đổi được hạn, không xóa được. Lùi hạn thì phải ghi lý do, hạn gốc vẫn được giữ để đối chiếu.

:::hinh dv-giao-loat Giao nhiều hạng mục cùng lúc
nguoi | [[Người làm]] | Người này nhận phiếu giao việc ngay.
han | [[Hạn chung]] | Đặt một hạn cho mọi hạng mục đã tích.
lui | [[Hoặc dời hạn đang có]] | Dự án chậm thì dời cả loạt, giữ khoảng cách giữa các việc.
ok | [[Áp dụng]] | Có một hạng mục không hợp lệ thì cả loạt chưa đổi, CRM nói rõ vướng ở đâu.
:::

Hạng mục đã xong trong số đã tích thì giữ nguyên người làm và hạn, để thành tích cũ không bị sửa. Người nhận từ ba việc một lượt chỉ có một chuông chung, và không bị đếm 30 phút phản hồi cho từng việc.

Giao cho AI soạn nháp cũng bắt đầu từ hộp này, xem [Giao hạng mục cho nhân sự AI](giao-viec-cho-nhan-su-ai). Ban đầu phần đó đang tắt.

### Nhiều người làm chung một hạng mục

Ở ô [[Người làm]] chọn được nhiều người. Người đầu tiên là người làm chính: nhận phiếu trong Việc của tôi và chịu trách nhiệm về hạn. Những người còn lại nhận chuông, thấy hạng mục và cùng làm. Đổi người chính ở ô [[Người làm chính, chịu trách nhiệm]]. Giao cả loạt thì chỉ đổi người chính.

Đang chờ duyệt thì người làm không tự rút tên mình ra khỏi hạng mục được, để không ai vừa làm vừa tự duyệt. Cần đổi người thì nhờ người duyệt trả lại trước.

### Nhìn kế hoạch theo cách mình cần

| Muốn biết | Dùng |
|---|---|
| Việc đang nằm ở bước nào | [[Bảng việc]]: mỗi bước một cột, kéo thẻ sang cột sau để gửi duyệt hoặc duyệt |
| Từng quý phải xong gì, xong thì dự án tới đâu | [[Roadmap]]: đường đi từ quý này tới bốn quý sau |
| Việc nào chồng lên nhau, tuần nào dồn | [[Dòng thời gian]]: thanh đỏ là trễ, vạch cam là hôm nay |
| Năm, quý, tháng, tuần này phải xong gì | [[Theo kỳ]]: bấm một ô để xem kỳ nhỏ hơn |
| Tháng này ngày nào có việc tới hạn | [[Lịch]] |
| Tìm, lọc, giao hàng loạt | [[Danh sách]] |

:::hinh dv-dong-thoi-gian Dòng thời gian của dự án
nay | Hôm nay | Thanh nằm bên trái vạch mà chưa xong là đang trễ.
thanh | Một hạng mục | Từ ngày bắt đầu tới hạn. Bấm để mở chi tiết.
mau | Màu | Cho biết đang làm, chờ ai duyệt, hay đã xong.
:::

### Roadmap: đường đi từng quý

Ở màn Kế hoạch chọn [[Roadmap]]. CRM tự xếp việc vào quý theo hạn, không phải nhập lại. Việc quá hạn mà chưa xong nằm ở quý này. Hàng trên cùng cho biết đã xong bao nhiêu phần trăm, còn bao nhiêu việc. Thanh màu là phần đã xong, rồi tới phần mỗi quý góp thêm. Có ba kiểu trình bày, CRM nhớ kiểu bạn chọn:

- [[Hành trình]]: bấm một quý để xem đích và việc của quý đó. Hợp khi trình bày.
- [[Cột quý]]: các quý đứng cạnh nhau. Trên điện thoại thì vuốt ngang.
- [[Dải]]: mỗi nhóm việc một dải, nhìn ra nhóm nào dồn vào quý nào.

Ô [[Chia theo]] ở Hành trình và Dải gom việc theo danh mục, giai đoạn hoặc người làm.

Người có quyền lập kế hoạch bấm [[Đặt đích]] để ghi hết quý thì phải có gì, cả dự án cùng thấy. Trên máy tính, kéo thẻ sang quý khác ở Cột quý hoặc Dải, chọn ngày rồi bấm [[Đổi hạn]]. Trên điện thoại thì mở việc rồi sửa hạn.

### Xem thử bằng dữ liệu mẫu

Bấm [[Xem dữ liệu mẫu]] ở góc trên các màn của dự án để mở một bản riêng đã có sẵn việc, chiến dịch, bài đăng, báo cáo. Thử thêm, sửa, duyệt thoải mái, dữ liệu thật không đổi và người khác không thấy. Riêng tải tệp lên thì phải về dữ liệu thật. Bấm [[Làm lại mẫu]] để về như lúc đầu, [[Về dữ liệu thật]] để thoát.

### Lọc theo thời gian

Ô [[Mọi lúc]] ở các bảng cho chọn [[Hôm nay]], [[Tuần này]], [[Tháng này]], [[Quý này]], [[Năm này]] hoặc [[Chọn kỳ khác]]. Ở Kế hoạch, bộ lọc tính theo hạn, việc chưa có hạn không hiện khi đang lọc. Bấm [[Xem mọi lúc]] để bỏ lọc.

### Kế hoạch cả hợp đồng, năm, quý, tháng, tuần

Ở màn Kế hoạch chọn [[Theo kỳ]], rồi chọn [[Cả hợp đồng]], năm, quý, tháng hoặc tuần. Việc được tính vào kỳ có ngày tới hạn, việc con thụt dưới việc chính. Khối [[Đối chiếu hợp đồng]] cho biết điều khoản nào phải làm trong kỳ mà chưa có việc nào, và việc nào chưa gắn điều khoản. Khối này không có số tiền, chỉ người xem được hợp đồng và cả dự án mới thấy.

### Danh mục công việc

Bấm [[Danh mục]] ở màn Kế hoạch để thêm, đổi tên, xếp thứ tự, tối đa hai cấp. Đổi tên thì mọi hạng mục đang dùng đổi theo. Bỏ danh mục còn hạng mục hoặc yêu cầu của khách đang dùng thì chọn danh mục nhận.

### Chuyển bảng từ Lark, Excel sang

Đang theo dõi việc ở bảng khác thì không cần gõ lại. Người có quyền lập kế hoạch và quyền duyệt làm trên máy tính:

1. Ở bảng cũ, xuất ra Excel hoặc CSV. Giữ nguyên dòng tên cột.
2. Ở màn Kế hoạch, bấm [[Nhập bảng cũ]], chọn bảng này là gì rồi chọn tệp.
3. Xem trước: bao nhiêu dòng mới, bao nhiêu dòng đã có. Chọn đúng người cho từng tên, gồm tài khoản của đội mình và người phía khách.
4. Bấm [[Nhập vào dự án]].

- Dòng đã có cùng tên thì bỏ qua, nên nhập lại không sinh trùng.
- Một ô có nhiều người thì ngăn bằng dấu phẩy hoặc dấu cộng. Tên trùng nhau thì CRM không tự đoán, bạn chọn người. Người phía khách phải có sẵn ở màn Phối hợp.
- Việc có cả hai bên thì người của đội mình là người làm chính, người phía khách nằm ở [[Phía khách cùng tham gia]]. Việc chỉ có người phía khách phụ trách thì khách thấy ở cổng đối tác.
- Việc chưa xong, đã khớp người thì người làm nhận phiếu ngay, kể cả khi chưa có hạn.
- Việc đã xong lấy ngày kết thúc trên bảng cũ làm ngày xong.
- Tệp đính kèm không đi theo, chỉ giữ tên và link. Cột CRM không hiểu thì chép vào ghi chú.

Bảng cũ vẫn đổi hằng ngày thì xuất lại rồi nhập lần nữa, bật [[Cập nhật dòng đã có]]:

- Màn xem trước ghi rõ từng dòng đổi gì, giá trị cũ thành mới. Đọc kỹ rồi mới nhập.
- Người, ngày, trạng thái, link đổi theo tệp. Ô trống không xóa gì. Việc đã xong không bị kéo lùi.
- Có hai mục cùng tên thì thêm cột [[Mã CRM]] vào tệp. Mã nằm ở phần chi tiết của từng mục.

## Theo sát từng hạng mục

Bấm vào hạng mục để mở chi tiết. Người làm và người điều phối cùng nhìn một chỗ.

Hạng mục loại Ấn phẩm là do [Xưởng ấn phẩm](quan-tri-marketing) tự mở. Bấm [[Mở ấn phẩm]] để xem sản phẩm và duyệt ở đó, hạng mục đổi trạng thái theo. Hạng mục có người duyệt riêng hoặc cần khách duyệt thì sau khi đơn Đạt vẫn chờ, duyệt nốt ngay ở hạng mục.

:::hinh dv-chi-tiet Chi tiết một hạng mục
vuong | Đang vướng | Người làm bấm [[Báo vướng]], ghi đang chờ gì, chọn [[Báo cho ai]]. Người được chọn và người điều phối nhận chuông ngay.
lap | [[Lặp lại]] | Việc tuần nào cũng làm thì tạo sẵn các kỳ sau, hạn tự cộng. Bấm lại thì chỉ thêm kỳ còn thiếu.
muc | [[Việc cần làm]] | Chia hạng mục lớn thành từng bước để tích dần.
ghi | Ghi chú nội bộ | Khách không thấy.
:::

### Nhờ người gỡ vướng, trả lời trao đổi

- Người được chọn ở [[Báo cho ai]] mở được hạng mục đó dù không làm. Gỡ vướng xong thì họ thôi nhận chuông và thôi thấy hạng mục.
- Ở [[Trao đổi, lịch sử]], bấm [[Trả lời]] dưới một dòng để nói đúng chuyện đó. Câu trả lời nằm ngay dưới dòng gốc.
- Có ghi chú nội bộ mới thì người làm và người cùng làm nhận chuông. Có câu trả lời thì người viết dòng gốc nhận chuông. Không ai nhận chuông về chữ mình tự viết.
- Trả lời dòng nội bộ thì khách không thấy. Trả lời dòng có nhãn [[Khách thấy]] thì khách đọc được, ô nhập nói rõ trước khi gửi.

### Người hỗ trợ, việc con, hoãn

- [[Người hỗ trợ]] và [[Người giám sát]] thấy hạng mục và ghi chú được, nhưng không gửi duyệt thay người làm.
- Việc lớn thì bấm [[Thêm việc con]], mỗi việc con có người và hạn riêng. Việc con lại chia nhỏ tiếp được, tối đa năm tầng. Dòng [[Thuộc việc]] cho biết đang đứng ở nhánh nào. Bỏ một việc ở giữa thì việc dưới nó lên thay chỗ.
- Tạm dừng thì người điều phối bấm [[Hoãn]], ghi lý do và ngày làm lại. Ngày đó thành hạn mới, hạn gốc vẫn được giữ. Việc còn mở mà đã qua hạn gốc thì chi tiết ghi số ngày quá hạn gốc và hạn mới, ô [[Trễ hạn]] chỉ đếm theo hạn mới. Tới ngày đó thì hạng mục tự hết hoãn. Bấm [[Làm tiếp]] khi quay lại sớm hơn.

Ba ô nên điền khi thêm hạng mục: [[Ưu tiên]] để người làm biết làm gì trước, [[Giờ dự tính]] để thấy ai quá tải, [[Làm sau khi xong]] khi phải chờ một việc khác. Việc phía trước chưa xong thì hạng mục hiện nhãn Chờ việc khác, và CRM hỏi lại khi gửi duyệt. Vẫn gửi thì lịch sử ghi lại.

## Hai lần duyệt

:::luong
Người làm | Gửi duyệt, kèm link bản làm
Hải Phong duyệt | Đạt thì chuyển sang chờ khách. Chưa đạt thì trả lại, ghi rõ cần sửa gì
Khách duyệt | Khách tự bấm ở Cổng đối tác. Khách không dùng cổng thì người của Hải Phong ghi tên người duyệt và ngày duyệt
Xong | Tính vào tiến độ dự án
:::

:::hinh dv-duyet Màn Chờ duyệt
hp | Chờ Hải Phong | Phần nội bộ phải xem. Cái chờ lâu nhất nằm trên cùng.
khach | Chờ khách | Phần đã gửi khách, cần nhắc khách trả lời.
viec | Nút duyệt và trả lại | Trả lại thì phải ghi lý do, người làm đọc được ngay trên phiếu.
:::

Người duyệt phải khác người làm. Khách im lặng thì hạng mục vẫn chờ, CRM không tự coi là đã duyệt. Muốn khách tự duyệt thì xem bài [Cổng đối tác](cong-doi-tac).

:::do
Mỗi sáng mở màn Chờ duyệt, hoặc mục chờ duyệt ở Việc của tôi. Mọi người có quyền duyệt hạng mục đều thấy nút, không phải đợi đúng một người. Hàng Chờ Hải Phong trống nghĩa là không ai bên mình đang giữ chân dự án.
:::

### Xem lại lịch sử duyệt

Ở màn Chờ duyệt, mở thẻ [[Lịch sử duyệt]] để biết bài hay bị trả vì đâu và ai đang để việc chờ lâu.

:::hinh dv-ls-duyet Mọi lượt duyệt và trả sửa
the | [[Lịch sử duyệt]] | Thẻ nằm cạnh danh sách đang chờ.
kq | Hàng ô số | Tổng lượt, đã duyệt, trả sửa và thời gian chờ trung bình.
dau | [[Duyệt ngay lần đầu]] | Thấp là đề bài chưa rõ, hoặc bài nộp vội.
loc | Bộ lọc | Lọc theo người duyệt, người làm, kết quả, loại.
nguoi | [[Theo người duyệt]] | Ai duyệt bao nhiêu, chờ bao lâu.
ly | Cột lý do | Câu người duyệt đã ghi khi trả sửa.
:::

[[Chờ trung bình]] tính cả đêm và ngày nghỉ. Ô duyệt ngay lần đầu không tính phần khách duyệt.

### Nhiều cấp duyệt

Việc quan trọng thì đặt tới ba người duyệt: mở hạng mục, bấm [[Sửa]], chọn thêm người ở hai ô [[Người duyệt cấp]] 2 và 3. Cấp nào đang chờ thì chỉ người đó bấm được. Trả sửa ở cấp nào cũng về người làm, gửi lại thì duyệt từ cấp một.

Một cấp cần nhiều người duyệt thì mở phần [[Nhiều người duyệt cùng cấp]], chọn thêm tới bốn người mỗi cấp. Chọn [[Mọi người đều duyệt]] để đủ người mới qua cấp, hoặc [[Một người duyệt là đủ]].

### Nộp kết quả, ghi khó khăn

- Lúc gửi duyệt, thêm kết quả bằng [[Thêm link]], [[Thêm đoạn chữ]] hoặc [[Thêm ảnh]]. Kết quả nằm luôn trong hạng mục, nộp rồi không sửa được. Xong hẳn thì mang dấu Đã duyệt.
- Bấm [[Ghi khó khăn, giải pháp]] để cả đội biết đang vướng gì và cách gỡ.

## Xem ai quá tải, ai còn rảnh

Mở màn [[Đội ngũ]] trước khi giao thêm việc.

:::hinh dv-doi-ngu Màn Đội ngũ
loc | Hàng ô phía trên | Bấm [[Quá tải]] hoặc [[Còn rảnh]] để lọc.
tai | [[Phải xong trong 7 ngày tới]] | Có giờ dự tính thì so với {{loi/crm/dv_quan_ly.py:GIO_TUAN}} giờ một tuần, chưa có giờ thì đếm hạng mục.
tre | Trễ, chưa gửi duyệt, và Vướng | Hỏi người này trước. Việc trễ đã gửi duyệt thì xem ở ô Trễ hạn của Kế hoạch.
dung | [[Đúng hạn]] | Số hạng mục gửi duyệt kịp hạn gốc trên số đã xong có đặt hạn. Lùi hạn rồi mới nộp thì không tính là đúng hạn, số lần lùi ghi ngay bên cạnh.
:::

Các số này để chia việc cho đều. CRM không nối chúng vào lương.

## Báo cáo tuần

Màn [[Báo cáo dự án]] có bản [[Tuần]], [[Tháng]], [[Quý]], [[Năm]], [[Cả hợp đồng]]. Bản tuần tự gom việc đã xong, đang chờ khách, trễ, vướng, còn phải xong trong tuần, kế hoạch tuần tới, cùng chiến dịch, bài đăng và chỉ số. Màn có hai bản: Nội bộ để đội mình họp, và bản gửi khách phải có người duyệt.

:::hinh dv-bao-cao-tuan Báo cáo tuần
ban | Hai bản | Nội bộ có tên người làm, chỗ vướng, việc trễ. Bản gửi khách không có các phần đó.
lui | Mũi tên | Xem tuần trước.
chep | [[Chép báo cáo]] | Chép bản nội bộ. Bản gửi khách phải duyệt xong mới chép được.
:::

## Công việc ngày, tuần của từng người

Màn Báo cáo công việc xem được theo ngày, tuần, tháng, quý, năm. Màn tự gom việc đã xong, đã gửi duyệt, đang làm, trễ và kế hoạch kỳ sau của từng người. Mỗi người viết thêm nhận xét rồi bấm [[Lưu nhận xét]]. Nhân viên chỉ thấy phần của mình. Phần nào dài thì chỉ hiện 5 việc đầu, bấm Xem thêm ở cuối phần để thấy đủ.

### Bản tháng, quý, năm, cả hợp đồng

Bản tháng chia sẵn theo tuần, bản quý và năm chia theo tháng. Bản cả hợp đồng đối chiếu thêm từng cam kết đã cho khách xem, không có số tiền; chỉ người xem được hợp đồng mới mở được. Soạn, sửa, người khác duyệt như bản tuần. Bản tuần soạn sau khi đã có bản tháng thì trích từ bản tháng đã duyệt. Bản tháng chưa duyệt thì mục việc đã xong, bài đã đăng của bản tuần để trống, CRM nhắc người soạn. Bản tuần soạn từ trước mà hai mục này đang có chữ thì CRM nhắc đối chiếu, người duyệt phải xác nhận đã đọc. Duyệt bản tháng xong thì bấm [[Lấy lại số mới]] ở bản tuần. Bấm [[Danh sách nhận]] để nhập người nhận thư. Người khác vừa lưu danh sách thì CRM báo mở lại, không đè lên nhau. Duyệt xong bấm [[Mở thư soạn sẵn]], xem lại rồi tự gửi, sau đó bấm [[Ghi là đã gửi]]. CRM không tự gửi thư.

Bản tháng chia sẵn theo tuần, bản quý và năm chia theo tháng. Bản cả hợp đồng đối chiếu thêm từng cam kết đã cho khách xem, không có số tiền; chỉ người xem được hợp đồng mới mở được. Soạn, sửa, người khác duyệt như bản tuần. Bản tuần soạn sau khi đã có bản tháng thì trích từ bản tháng. Bấm [[Danh sách nhận]] để nhập người nhận thư. Người khác vừa lưu danh sách thì CRM báo, không đè lên nhau. Đóng hộp rồi mở lại là thấy danh sách mới. Duyệt xong bấm [[Mở thư soạn sẵn]], xem lại rồi tự gửi, sau đó bấm [[Ghi là đã gửi]]. CRM không tự gửi thư.

### Gửi báo cáo cho khách

1. Mở tab gửi khách, bấm [[Soạn báo cáo]]. CRM lấy sẵn việc đã xong, bài đã đăng, chỉ số đã bật cho khách xem, việc đang chờ khách và việc sắp tới. Phần nào chưa có thì ghi là chưa có. Chỉ số còn thiếu số của tuần đã qua thì ghi rõ là chưa đủ số các tuần.
2. Bấm [[Sửa]] để thêm lời mở đầu, bớt hoặc viết lại từng dòng. Mục để trống thì không có trong bản gửi.
3. Bấm [[Gửi duyệt]]. Người khác có quyền duyệt đọc lại rồi bấm [[Duyệt]], hoặc [[Trả sửa]] kèm lý do. Người duyệt nhận chuông khi có bản chờ, người soạn nhận chuông khi bị trả sửa. Ai đã sửa bản này thì để người duyệt khác chưa sửa bấm. Mọi người duyệt đều đã sửa thì chỉ người sửa sau cùng không được duyệt.
4. Duyệt xong mới có nút [[Chép báo cáo]] và [[Tải về]]. Bạn tự gửi qua Zalo hay email.

| Tình huống | CRM làm gì |
|---|---|
| Sửa sau khi đã duyệt | Phải duyệt lại. Bản đã duyệt trước đó vẫn xem lại được nguyên văn |
| Có hạng mục đang quá hạn | Nhắc riêng người soạn, không tự ghi vào bản gửi khách |
| Chỉ số còn thiếu số của vài tuần | Ghi "chưa đủ số các tuần" cạnh con số. Nhập nốt ở màn Chỉ số rồi bấm [[Lấy lại số mới]] |
| Có chữ nội bộ, số tiền, câu cấm | Hiện ở ô [[Đọc lại trước khi duyệt]] |
| Số vừa thay đổi | Bấm [[Lấy lại số mới]]. Chữ đã sửa ở các mục sẽ mất, trừ lời mở đầu và lời nhắn thêm |

CRM không tự gửi báo cáo cho khách. Máy chỉ bắt được chữ quen, người duyệt vẫn phải đọc hết.

## Kho tri thức

Nơi cả đội dùng chung một bản, để không ai viết sai về khách. Hai người cùng sửa một mục thì người lưu sau được báo, chữ đang gõ vẫn còn. Đóng hộp rồi mở lại là thấy bản mới, sửa tiếp được.

- Tài liệu: link tới bản gốc.
- [[Tài liệu kỹ thuật]]: nhóm thiết bị, phiên bản, và được dùng công khai hay chỉ nội bộ.
- Số liệu: số nào được dùng và lấy từ đâu. Số chưa rõ nguồn thì để chờ, đừng đưa vào bài.
- Câu cấm: những câu khách không cho viết. Dán bài vào ô [[Soi trước khi gửi khách]] rồi bấm [[Soi câu cấm]]. Máy chỉ bắt đúng câu đã ghi, người duyệt vẫn phải đọc lại.
- Bài học: chuyện đã lỡ và cách đổi quy trình để không lặp lại.

### Bài học từ sự cố

1. Ở mục [[Bài học]], bấm [[Viết bài học]] rồi điền đủ bốn ô: chuyện gì xảy ra, ảnh hưởng gì, vì sao quy trình để lọt, đổi gì để không lặp lại. Đừng ghi tên ai: bài học nói về cách làm, không nói về người. Vấn đề ở màn Rủi ro cũng có nút này.
2. Người có quyền sửa kho đọc, bấm [[Duyệt]] và chọn người nhận việc đổi quy trình. Bài chưa duyệt chỉ người viết và người duyệt thấy. Người viết không tự duyệt bài của mình, trừ khi dự án không còn ai khác duyệt được.
3. Sau {{loi/crm/dv_bh.py:HOI}} ngày CRM hỏi người nhận việc đã đổi chưa. Trả lời chưa thì {{loi/crm/dv_bh.py:HOI_LAI}} ngày sau hỏi lại.

Ô [[Đã đổi quy trình]] đếm số bài học đã thành thay đổi thật.

## Nhìn mọi dự án dịch vụ cùng lúc

:::hinh dv-tong-quan Khối Dự án dịch vụ ở Tổng quan công ty
tien | [[Tiến độ]] | Số hạng mục xong trên tổng số.
hp | [[Chờ Hải Phong duyệt]] | Việc đang nằm ở phía mình.
tre | [[Trễ hạn]] | Đã quá hạn mà chưa xong.
vao | [[Vào]] | Mở thẳng dự án.
:::

Số ở khối này là số lúc đang xem, không theo kỳ chọn ở đầu trang. Dự án dịch vụ không cộng vào doanh số công ty.

Màn Dự án cũng ghi trên từng dự án: bao nhiêu hạng mục trễ hạn, chờ Hải Phong duyệt, chưa giao người làm. Bấm vào số là mở đúng danh sách trong dự án đó.
