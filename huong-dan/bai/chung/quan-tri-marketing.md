---
ten: Quản trị dự án marketing
hoi: Làm sao biết dự án marketing đang tốt hay chậm, chiến dịch nào không đạt, tuần này đăng bài gì?
tom: Lên chiến dịch, lịch nội dung và chỉ số tháng ngay trong dự án Dịch vụ. Màn Tổng quan tự kết luận dự án tốt hay cần can thiệp, nói rõ vì sao và việc phải làm ngay.
ai: quanly, giam_doc, truong_nhom, marketing
man: tro-ly-cm, an-pham, chien-dich, khach-muc-tieu, lich-noi-dung, kenh-lanh-dao, san-xuat, kpi, rui-ro, cuoc-hop
tep: loi/crm/dv_ben_khach.py, loi/crm/dv_tc_chuoi.py, loi/crm/dv_tc_bang.py, loi/web/js/dv-tc-chuoi.js, loi/web/js/dv-mkt-chung.js, loi/crm/dv_mkt.py, loi/crm/dv_cd.py, loi/crm/dv_bai.py, loi/crm/dv_kpi.py, loi/crm/dv_rr.py, loi/crm/dv_suc.py, loi/crm/dv_ke_mau.py, loi/web/js/dv-tong-quan.js, loi/web/js/dv-chien-dich.js, loi/web/js/dv-noi-dung.js, loi/web/js/dv-bai.js, loi/web/js/dv-kpi.js, loi/web/js/dv-rui-ro.js, loi/web/js/dv-cuoc-hop.js, loi/web/js/dv-ke-mau.js, loi/crm/dv_sx.py, loi/crm/dv_sx_doc.py, loi/web/js/dv-san-xuat.js, loi/web/js/dv-sx-mot.js, loi/web/js/dv-loc-ky.js, loi/crm/dv_nh.py, loi/crm/dv_nh_tuan.py, loi/crm/dv_nh_doc.py, loi/web/js/dv-nh.js, loi/web/js/dv-nh-mot.js, loi/crm/dv_abm.py, loi/crm/dv_abm_cham.py, loi/crm/dv_abm_doc.py, loi/crm/dv_abm_nhap.py, loi/web/js/dv-abm.js, loi/web/js/dv-abm-mot.js, loi/web/js/dv-abm-tra.js, loi/web/js/dv-tc.js, loi/web/js/dv-tc-chung.js, loi/web/js/dv-tc-dung.js, loi/web/js/dv-tc-luot.js, loi/web/js/dv-tc-so-do.js, loi/web/js/dv-tc-mot.js, loi/web/js/dv-tc-duyet.js, loi/web/js/dv-tc-kho.js, loi/web/js/dv-tc-skill.js, loi/web/js/dv-tc-cong.js, loi/web/js/dv-tc-gui.js, loi/crm/dv_ap.py, loi/crm/dv_ap_doc.py, loi/crm/dv_ap_goi_y.py, loi/crm/dv_ap_ke_hoach.py, loi/web/js/dv-chung.js, loi/web/js/dv-an-pham.js, loi/web/js/dv-an-pham-dat.js, loi/web/js/dv-an-pham-mot.js, loi/crm/dv_quyen.py
tiep: dua-bai-len-website, chi-so-cac-ky, du-an-dich-vu, giao-viec-theo-muc-tieu
---
Hạng mục cho biết việc nào xong. Nhưng làm marketing cho khách còn phải trả lời: chiến dịch có đạt không, tuần này đăng gì, chỉ số tháng có kịp không, chuyện gì có thể làm trễ. Các màn dưới đây nằm trong mọi dự án loại Dịch vụ.

Dự án mở từ trước thì ban đầu chỉ quản lý thấy các màn này. Muốn mở cho người khác, quản lý vào màn Phân quyền, chọn vai trò rồi bật từng màn.

Bảng Chiến dịch, Lịch nội dung, Sản xuất nội dung, Rủi ro và Cuộc họp đều lọc được theo ngày, tuần, tháng, quý, năm ở ô [[Mọi lúc]].

## Bắt đầu từ kế hoạch có sẵn

Dự án còn trống thì không cần gõ lại từ đầu. Ở màn Chiến dịch hoặc Kế hoạch, bấm [[Dùng mẫu]].

:::hinh mkt-mau Dùng kế hoạch mẫu
bo | Ba bộ mẫu | Ra mắt thương hiệu 90 ngày, thu khách tiềm năng 30 ngày, nội dung đều 4 tuần.
ngay | [[Ngày bắt đầu]] | Mọi ngày trong mẫu tính từ ngày này.
phan | [[Thêm phần nào]] | Bỏ chọn phần không cần, ví dụ đã có hạng mục riêng.
xem | Xem trước | Tên và ngày của những gì sẽ thêm.
:::

Mẫu để trống mục tiêu và ngân sách, vì mỗi dự án mỗi khác. Thứ gì dự án đã có cùng tên thì CRM bỏ qua.

## Trợ lý chuyên môn

Giao một việc cho bộ skill của dự án: viết bài, lập kế hoạch, dịch, soi lại. Mỗi việc luôn có một AI làm và một hoặc hai AI kiểm chéo, sau cùng người thật duyệt.

1. Ở tab [[Dùng skill]], gõ việc cần làm vào ô [[Bạn cần việc gì?]] rồi chọn skill CRM gợi ý, hoặc chọn thẳng trong danh sách.
2. Điền phiếu. Chọn [[3 luồng]] để có hai người kiểm riêng, hay [[2 luồng]] cho nhanh và rẻ hơn. Cuối phiếu có chi phí ước tính, xem rồi bấm [[Chạy]].
3. Sơ đồ cho thấy từng bước đang ở đâu. Bấm một ô để đọc bản nháp, lỗi người kiểm tìm ra, bản chốt. Rời màn cũng được, xong CRM báo ở chuông.
4. Người duyệt mở tab [[Chờ duyệt]], đọc cảnh báo và bản chốt, bấm [[Đạt]] hoặc [[Trả lại]]. Trả lại thì ghi cần sửa gì, trợ lý làm vòng mới và giữ vòng cũ. Người gửi không tự duyệt khi dự án còn người duyệt khác.
5. Bài đã đạt thì bấm [[Đưa vào Lịch nội dung]] hoặc [[Lưu Kho tri thức]].

### Để trợ lý làm cả chuỗi

Việc đi qua nhiều vai, ví dụ nghiên cứu, chiến lược, biên tập, kiểm duyệt, thì tích [[Làm cả chuỗi, chỉ dừng ở bước cần duyệt]] trong phiếu. Ô này mặc định để trống.

1. Xong một bước, CRM tự mở bước sau và đưa bản đã chốt sang. Dòng trên sơ đồ cho biết đang ở bước nào.
2. Tới bước cần duyệt thì chuỗi dừng chờ người. Bấm [[Đạt]] thì đi tiếp, [[Trả lại]] thì làm lại đúng bước đó. Ở bước duyệt cuối, trả lại thì bài, phim hoặc mẫu quảng cáo được làm lại theo góp ý rồi tự soát lại; chỉ muốn soát lại thì chọn ở ô [[Làm lại từ đâu]].
3. Bước nào còn lỗi nặng, số không rõ nguồn, thẻ Cần xác nhận, hoặc có phần do người dán tay vào, thì cũng dừng chờ người, có ghi lý do.
4. Dừng vì thiếu thông tin thì bấm [[Làm tiếp]] và điền. Muốn thôi thì bấm [[Dừng chuỗi]], bước đang làm vẫn giữ.
5. Lượt chạy bằng phiên Claude cũng tính vào trần số lượt mỗi ngày, dù không tốn tiền API.

Bấm Đạt ở bước duyệt cuối của chuỗi viết bài là duyệt luôn bài đó. Bài vào Lịch nội dung dạng nháp, CRM không tự đăng. Bước ghi [[Đã qua bước]] mới được máy soát, chưa ai duyệt, nên chưa đưa đi đâu được.

### Khi một bước hỏng

AI bận hoặc mất mạng thì CRM tự thử lại sau 2 phút, rồi 10 phút, có ghi giờ. Hết tiền hoặc sai khóa thì dừng ngay để bạn xử lý. Bước nào hỏng thì bấm [[Chạy lại bước này]], không phải làm lại từ đầu. Trong bài có thẻ Cần xác nhận là chỗ AI thiếu số, điền số thật trước khi dùng.

Chưa có khóa AI vẫn dùng được: chọn [[Tự chép rồi dán]], bấm [[Chép lệnh]], dán vào AI đang dùng, rồi dán câu trả lời về và bấm [[Gửi kết quả]].

Dự án đã nối với Claude thì khỏi chép dán: CRM tự mở phiên Claude khi có việc, từng bước xong hiện ngay trên sơ đồ. Lượt cũ đang chờ chép tay thì mở ra, bấm [[Gửi sang Claude]]. Báo chưa gửi được hoặc Claude đã dừng thì bấm [[Gửi lại]].

:::quan-ly
Tab [[Kho bối cảnh]]: bấm [[Nhập gói]] để đưa skill và bối cảnh vào, xem trước rồi mới ghi. Tệp [[Nội bộ]] không gửi cho AI, trừ khi bạn tự bật ở đúng tệp đó. Tab [[Bộ skill]] để bật, tắt, sửa skill. Tab [[Cổng AI]] hỏi bạn muốn AI chạy bằng cách nào, có ba cách: [[Dùng Claude đang thuê]], [[Tự chép rồi dán]], [[Mua khóa API]]. Bấm cách nào thì chỗ cần điền của cách đó hiện ngay bên dưới, chọn một cách là đủ. Giá và mức tiền, số lượt ở [[Giới hạn mỗi ngày]] do Chủ hệ thống đặt, hoặc người được Chủ cấp quyền [[Đặt trần tiền AI]]. Khóa thì chỉ Chủ dán, bỏ được, có hỏi mật khẩu, đã lưu không hiện lại.

Muốn việc tự chạy bằng gói Claude đang dùng: ở tab [[Cổng AI]], chọn [[Dùng Claude đang thuê]], bấm [[Tạo khóa]] rồi [[Nối với Claude]] và làm theo bốn bước trong hộp. Chỉ làm một lần cho mỗi dự án. Mỗi dự án dùng một môi trường Claude riêng. Khóa hết hạn sau 90 ngày thì tạo khóa mới và thay ở môi trường đó.
:::

## Xưởng ấn phẩm

Cần ảnh, landing page, báo cáo hay slide thì đặt ở đây. Thợ làm ra sản phẩm mở xem được bằng link, hai người soát lại, rồi người có quyền bấm duyệt.

:::hinh mkt-xuong-an-pham Xưởng ấn phẩm
tho | Bốn thợ | Mỗi thẻ cho biết đang làm mấy đơn, mấy đơn chờ duyệt, bao nhiêu phần đạt ngay vòng đầu. Bấm thẻ để lọc.
dat | [[Đặt ấn phẩm]] | Mở hộp đặt đơn, ghi tên sản phẩm rồi để AI điền giúp.
loc | Tình trạng | Bấm [[Chờ duyệt]] để thấy bài cần bạn xem, [[Trễ]] để thấy đơn quá hạn.
don | Một đơn | Bấm link để mở sản phẩm ngay. Bấm tên để xem điểm soát và duyệt.
:::

1. Bấm [[Đặt ấn phẩm]], chọn loại, ghi [[Tên sản phẩm]] và vài dòng [[Mô tả]]: bán cho ai, hơn ở điểm nào, muốn khách làm gì.
2. Bấm [[AI điền giúp]]. AI viết sẵn cả phiếu, có ba phương án. Chưa ưng thì bấm [[Tạo lại]], hoặc bấm nút đổi cạnh một ô để chỉ đổi ô đó.
3. Đọc và sửa lại. Ô bạn đã sửa thì giữ nguyên khi tạo lại. Giá, ưu đãi, bằng chứng mà bạn chưa ghi thì AI để trống, không tự nghĩ ra.
4. Bấm [[Gửi cho thợ]]. Đơn mở ra, cho thấy đang ở bước nào. Đóng lại cũng được, việc vẫn chạy.
5. Khi đơn [[Chờ duyệt]], mở từng link xem, đọc lỗi người soát ghi, rồi bấm [[Duyệt Đạt]] hoặc [[Trả lại]]. Trả lại thì ghi cần sửa gì. Người đặt không tự duyệt khi dự án còn người duyệt khác. Đang xem mà thợ nộp bản mới thì CRM không nhận bấm duyệt bản cũ, mở lại để xem bản mới.

Không muốn chờ AI thì bấm [[Gửi cho thợ]] luôn, hoặc bấm [[Tự điền từng ô]]. Thợ tự đề xuất phần còn thiếu và ghi ra cho bạn xác nhận.

### Theo dõi đơn như một hạng mục

Đặt xong là có một hạng mục loại Ấn phẩm, đúng người và hạn. Hạng mục tự đi theo đơn, nên duyệt ở đơn. Mở hạng mục thì bấm [[Mở ấn phẩm]] để tới đơn.

Duyệt Đạt xong, CRM mở tiếp một việc đem ra dùng: đăng ảnh, đưa trang lên, gửi báo cáo hay trình bày slide. Người làm ghi kết quả và một bài học khi gửi duyệt. Lần đặt sau, AI đọc phiếu đã đạt, lý do trả lại và bài học đó trước khi gợi ý.

Đơn bị dừng thì mở ra xem lý do rồi bấm [[Chạy lại]]. Cần thêm một bản gần giống thì bấm [[Đặt lại tương tự]].

### Làm báo cáo

Ở ô số liệu, CRM điền sẵn số đã nhập ở màn Chỉ số trong 6 tháng. Xem và sửa trước khi gửi. Muốn lấy lại thì bấm [[Lấy chỉ số của dự án]], hoặc bấm [[Chọn tệp CSV]]. Chỗ nào chưa nhập thì để trống, CRM không thay bằng 0.

:::luu-y
Số liệu này gửi cho AI. Xóa cột tên, số điện thoại khách trước khi chọn tệp.
:::

### Giữ một kiểu cho mọi ấn phẩm

Mở ấn phẩm đã đạt, bấm [[Dùng làm khuôn]], ghi điều phải giữ. Lần sau chọn khuôn đó ở ô [[Làm theo khuôn]]. Đã có mẫu ở nơi khác thì vào mục [[Khuôn]], bấm [[Thêm khuôn bằng link]]. Cần quyền duyệt. Khuôn thì cả đội xem được sản phẩm, còn đề bài chỉ người trong đơn đọc được.

:::quan-ly
Thẻ ghi [[Chưa có thợ]] thì bấm [[Nhập gói]]. Dự án chưa nối với Claude thì đơn vẫn đặt được, nhưng phải mở đơn, bấm [[Mở để chép lệnh]] và chép tay. Muốn tự chạy thì bấm [[Nối với Claude]], làm một lần.
:::

## Chiến dịch

:::hinh mkt-chien-dich Màn Chiến dịch
tien | Ngân sách và đã chi | Cộng các chiến dịch còn mở. Phần trăm chỉ tính chiến dịch có ngân sách, tiền chi ở chiến dịch không có ngân sách ghi riêng. Chỉ người lập kế hoạch thấy.
the | Một chiến dịch | Kênh, thời gian, người phụ trách. Bấm vào để xem hạng mục và bài.
chi | Chỉ số cần đạt | Đã đạt trên mục tiêu. Dấu gạch là chưa nhập kết quả.
ly | Lý do | CRM so phần đã đạt với phần thời gian đã qua, rồi nói thẳng chiến dịch chậm vì đâu.
:::

1. Bấm [[Thêm chiến dịch]], ghi mục tiêu, kênh, ngày bắt đầu và kết thúc.
2. Đặt một tới ba chỉ số cần đạt. Không có chỉ số thì không biết chiến dịch có đạt hay không.
3. Khi thêm hạng mục hay bài, chọn chiến dịch để gắn vào.
4. Mỗi tuần bấm [[Cập nhật kết quả]], nhập số cộng dồn từ đầu chiến dịch.

:::luu-y
CRM không tự lấy số từ mạng xã hội hay website. Số nào chưa có thì để trống, đừng nhập số đoán.
:::

## Khách mục tiêu

Danh sách những công ty cần thắng, ai quyết định ở đó, đã tiếp cận tới đâu và việc tiếp theo là gì. Cả danh sách chỉ cấp quản lý dự án, trưởng nhóm và CEO thấy: người có cả quyền Xem cả dự án và quyền Duyệt. Những người khác chỉ thấy khách mình phụ trách hoặc được giao tiếp cận.

1. Bấm [[Thêm khách]], hoặc [[Nhập từ Excel]] để đưa cả danh sách vào. Xem trước rồi mới ghi, khách khớp theo cột mã nên nhập lại không bị trùng. Số điện thoại, email trong tệp bị bỏ ra và có ghi ở phần xem trước. Cột AVL chỉ thành Đã được duyệt khi chữ nói chắc, như "Đã duyệt AVL". Chữ chưa chắc thì CRM giữ nguyên để bạn tự chọn.
2. Bấm tên khách, thêm người trong hội đồng mua hàng: ai quyết định, ai kỹ thuật, ai mua sắm. Ghi số điện thoại hay email của họ vào ghi chú thì CRM không lưu.
3. Bấm [[Chấm điểm]]. Năm tiêu chí cộng thành 100. Máy chỉ cộng, không tự đổi hạng.
4. Bấm [[Tạo chuỗi 90 ngày]] để có năm bước tiếp cận mẫu, sửa lại cho hợp từng khách.
5. Mỗi lần gặp, gọi hay gửi thư thì bấm [[Ghi tiếp cận]], ghi phản hồi và việc tiếp theo kèm ngày.
6. Khách tiến thêm một bước thì bấm [[Đổi giai đoạn]]. Chuyển sang Thắng, Thua hoặc Tạm dừng phải ghi lý do.

Hàng ô trên cùng chỉ chỗ cần làm: [[Việc quá hạn]], quá {{loi/crm/dv_abm_doc.py:LAU}} ngày chưa chạm, [[Thiếu người quyết định]], [[Chưa giao]]. Đổi giữa [[Bảng]], [[Theo giai đoạn]], [[Theo thị trường]], [[Phễu]] ở ô Cách xem.

Hai tab bên cạnh để tra khi soạn thư: [[Thông điệp theo vai trò]] và [[Tiêu chuẩn theo thị trường]]. Trước buổi gặp, bấm [[Bản kế hoạch khách hàng]] để in một trang.

:::luu-y
Màn này chỉ dùng nội bộ, khách và đối tác không thấy ở cổng. Đừng gửi bản in ra ngoài.
:::

## Lịch nội dung

:::hinh mkt-lich Lịch nội dung theo tháng
loc | Hàng ô trạng thái | Bấm [[Cần duyệt gấp]] để thấy bài còn không quá {{loi/crm/dv_bai.py:NHAC}} ngày là đăng mà chưa duyệt.
xem | Ba cách xem | [[Lịch tháng]], [[Theo trạng thái]], [[Danh sách]].
bai | Một bài | Ô màu là kênh, nền là bước đang ở. Kéo sang ngày khác để dời ngày đăng.
them | [[Thêm bài]] | Bấm dấu cộng trong một ngày thì ngày đăng điền sẵn.
:::

:::luong
Ý tưởng, Đang viết, Thiết kế | Người viết tự chuyển qua lại giữa ba bước này
Chờ duyệt | Gửi duyệt rồi thì chữ bài khóa lại, muốn sửa hoặc đổi người viết là chính mình thì phải rút về
Đã lên lịch | Người duyệt chốt ngày và giờ đăng
Đã đăng | Dán link bài, CRM ghi ngày đăng để tính đúng hẹn
:::

:::hinh mkt-bai Chi tiết một bài
buoc | Bước của bài | Đang ở đâu, còn mấy bước.
viec | Nút duyệt và trả sửa | Trả sửa thì phải ghi cần sửa gì.
chep | [[Chép sang kênh khác]] | Tạo bản mới ở bước Đang viết cho kênh đã chọn.
chu | Nội dung | Có câu cấm trong Kho tri thức thì CRM báo ngay trên đầu.
:::

Bài kênh Website có thêm nút [[Lên website]] để điền phần cho Google và đưa bài lên web. Xem [Đưa bài lên website](dua-bai-len-website).

Bài chưa có ngày đăng thì chưa duyệt được.

Người viết, người soạn nội dung và người đã đổi tên người viết không tự duyệt bài đó. Khi dự án không còn ai khác duyệt được thì mới tự duyệt.

Người viết, người đã sửa nội dung và người đã đổi tên người viết không tự duyệt bài đó, và trên bài ghi rõ vì sao không có nút Duyệt. Khi mọi người duyệt đều đã sửa bài thì chỉ người sửa sau cùng không được duyệt. Dự án không còn ai khác duyệt được thì mới tự duyệt.

CRM chỉ quản lý lịch, không tự đăng bài lên kênh nào.

## Kênh LinkedIn lãnh đạo

Mỗi trang công ty hoặc lãnh đạo có một hồ sơ kênh riêng: giọng điệu, điều không được đăng, số bài mỗi tuần, cơ cấu nội dung. Bài vẫn viết và duyệt ở Lịch nội dung, chỉ gắn thêm kênh.

1. Bấm [[Thêm kênh]], điền hồ sơ, người viết, người duyệt. Tỷ lệ các tuyến nội dung cộng lại phải đủ 100%.
2. Bấm [[Gửi chủ kênh duyệt]]. Chủ kênh đồng ý thì bấm [[Ghi chủ kênh đã duyệt]], ghi tên và bằng chứng. Có người vừa sửa hồ sơ thì CRM nhắc tải lại để đọc bản mới. Sau này đổi dòng tiêu đề, giọng điệu hoặc điều không được đăng thì phải duyệt lại.
3. Ở [[Ma trận tuần]], ghi trục chủ đề của tuần rồi ghi góc nhìn cho từng kênh. Bấm [[Tạo bài]] trong ô thì bài có sẵn kênh, người viết, người duyệt và ngày đăng theo lịch.
4. Bài đăng xong thì vào [[Kết quả]], bấm [[Nhập số]]. Số nào chưa có thì để trống, đừng ghi 0.

Tab [[Nhịp đăng]] đếm bài theo tuần trọn, từ Thứ Hai tới Chủ nhật, và so cơ cấu thật với cơ cấu đã khai. Kênh có dưới {{loi/crm/dv_nh_doc.py:DU_BAI}} bài đã gắn tuyến thì chưa so, vì ít bài quá tỷ lệ không nói lên gì.

CRM không tự đăng lên LinkedIn và không tự lấy số về. Người phụ trách đăng tay, dán link bài và nhập số.

## Sản xuất nội dung

Lịch nội dung dành cho bài mạng xã hội. Màn Sản xuất nội dung dành cho phần làm lâu hơn, mỗi loại một bảng và một chuỗi bước riêng.

| Loại | Các bước |
|---|---|
| [[Bài website]], [[Case study]], [[Tin tức, sự kiện]] | Ý tưởng, đang viết, chờ duyệt, chờ đăng, đã đăng |
| [[Video]], [[Sale kit]] | Duyệt hai lần: một lần kịch bản, một lần bản dựng hoặc bản nháp |
| [[Tư liệu dự án]] | Cần thu thập, đang thu thập, chờ kiểm, dùng được |

1. Bấm [[Thêm mới]], ghi tên, người làm, hạn.
2. Người làm bấm nút sang bước sau. Bước nào cần nộp bài thì phải dán link.
3. Người duyệt bấm [[Duyệt]] hoặc [[Trả sửa]]. Khách đã đồng ý thì ghi tên người duyệt phía khách và bằng chứng.
4. Đăng xong thì dán link đã đăng, chọn ngày hoàn thành.

Link đã nộp thì khóa, để thứ đem đăng đúng là thứ đã duyệt. Muốn đổi thì bấm [[Rút về để sửa]] hoặc [[Mở lại để sửa]]. Người làm không tự duyệt phần mình.

Đổi giữa [[Theo bước]] và [[Danh sách]] ở ô Cách xem. Ai vào được Lịch nội dung thì vào được màn này, nhân viên chỉ thấy phần của mình.

Case study, video, sale kit, tin tức, tư liệu có thêm cách xem [[Theo ngành]]: mỗi ngành một nhóm, có số đã xong và số trễ. Lọc một ngành ở ô [[Tất cả ngành]]. Mục chưa ghi ngành gom riêng để điền nốt.

### Khi khách cùng làm

Bài và mục sản xuất ghi được cả người phía khách. Bấm [[Sửa]], mở [[Người phía khách]], chọn ai viết, ai duyệt. Tên của họ có nhãn [[Khách]] ở danh sách, và lọc được như người của đội mình. Khách không thấy thêm gì ở cổng đối tác. Cần quyền Quản lý người phía khách.

## Chỉ số tháng

:::hinh mkt-chi-so Màn Chỉ số
ky | [[Tuần]], [[Tháng]], [[Quý]], [[Năm]] | Đang mở kỳ tháng. Các kỳ khác tự cộng từ số tuần.
nhap | [[Nhập số tuần]] | Nhập số riêng của từng tuần, không cộng dồn.
thanh | So với mục tiêu | Vạch đứng là mức tới nay phải đạt. Thanh chưa tới vạch là chậm.
muc | Đánh giá | Đúng tiến độ, hơi chậm hay chậm.
dong | Một chỉ số | Bấm để xem biểu đồ từng tuần và 6 tháng gần đây.
:::

Tháng đầu bấm [[Lấy bộ có sẵn]] để có 8 chỉ số hay dùng, tháng sau bấm [[Chép tháng trước]]. Số bài đăng đúng hẹn CRM tự đếm từ Lịch nội dung. Xem quý, năm và gắn chỉ số với hợp đồng thì đọc [Chỉ số theo tuần, tháng, quý, năm](chi-so-cac-ky).

| Cách tính | Dùng cho |
|---|---|
| Cộng các tuần | Lượt truy cập, khách tiềm năng |
| Lấy số tuần mới nhất | Số từ khóa đang ở top 10 |
| Trung bình các tuần | Chi phí mỗi khách tiềm năng |

## Rủi ro và cuộc họp

Chuyện đã xảy ra thì mở vấn đề đó, bấm [[Viết bài học]] để cả đội không lặp lại, xem [Kho tri thức](du-an-dich-vu#kho-tri-thuc). Nút này chỉ có ở vấn đề, và ở người vào được Kho tri thức.

:::hinh mkt-rui-ro Màn Rủi ro và vấn đề
bang | Bảng mức rủi ro | Càng lên góc phải trên càng nặng. Bấm một ô có số để lọc.
muc | Mức | Khả năng nhân với ảnh hưởng. Từ {{loi/crm/dv_rr.py:CAO}} điểm là cao.
ai | Người xử lý, hạn | Mục mức cao phải có đủ hai thứ này. Tới hạn thì người xử lý nhận chuông, mở ra đúng các mục quá hạn và hạn hôm nay.
them | [[Ghi rủi ro, vấn đề]] | Ai trong dự án cũng ghi được.
:::

:::hinh mkt-hop Màn Cuộc họp
quyet | Đã quyết | Mỗi quyết định một dòng, để sau này không cãi lại.
viec | Việc sau họp | Mỗi việc là một hạng mục trong Kế hoạch, thấy luôn đã xong chưa.
them | [[Ghi biên bản]] | Ghi việc, người làm và hạn ngay lúc họp.
:::

## Đọc Tổng quan dự án

:::hinh mkt-tong-quan Sức khỏe dự án
ket | Kết luận | Đang tốt, cần để ý hoặc cần can thiệp, kèm lý do nặng nhất.
phan | Từng phần | Chấm đỏ là phải xử lý, cam là để ý. Bấm vào tới đúng màn.
tuan | Bài tuần này | Bài viền đỏ là quá ngày mà chưa đăng.
:::

Ngay bên dưới là [[Cần làm ngay]]: mỗi dòng một việc, có nút tới thẳng chỗ xử lý.

Khối [[Điểm mù]] gom những chỗ dễ bỏ sót của cả dự án: hợp đồng, yêu cầu của khách, chỉ số, hồ sơ, nguồn lực. Mỗi dòng nói vì sao cần để ý, bấm vào để tới đúng màn. Bạn chỉ thấy phần mình có quyền xem.

:::do
Sáng thứ Hai: nhập số tuần trước ở Chỉ số, cập nhật kết quả chiến dịch, mở Tổng quan xem lý do, rồi mới họp. Màn Báo cáo dự án tự có thêm chiến dịch, bài và chỉ số.
:::

Các mức đỏ, cam là mức CRM đặt sẵn để nhắc sớm, không phải điểm đánh giá nhân viên.
