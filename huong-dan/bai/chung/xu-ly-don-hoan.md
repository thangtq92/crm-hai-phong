---
ten: Cứu đơn sắp hoàn và theo hàng quay về
hoi: Đơn giao chưa được thì gọi ai, làm gì trước?
tom: Gọi khách trong ngày hãng báo giao hụt để xin giao lại, theo hàng đang quay về tới khi nhận đủ.
ai: sale, cskh, quanly
man: hoan-hang, pos-hoan
tep: loi/web/js/pos-hoan.js, loi/web/js/dong-bo.js, loi/crm/api_pos_hoan.py, loi/crm/cuu_don.py, trung_tam/cuu_don.py, du_an/msmile/web/js/hoan-hang.js, du_an/msmile/api_hoan.py, du_an/msmile/web/js/doi-hang.js, du_an/msmile/api_doi_hang.py
tiep: don-dang-o-dau, so-hay-hoan, ton-kho-dut-hang
---
Hãng chỉ thử giao vài lần rồi trả hàng. Gọi khách trong ngày đầu bị hụt thì nhiều đơn còn cứu được. Để hàng về tới kho là mất phí hai chiều và mất luôn đơn.

:::luong
Giao hụt | Hãng báo chưa giao được
Gọi khách | Hỏi lý do, hẹn giờ nhận
Báo hãng | Nhờ giao lại đúng hẹn
Theo hàng về | Không cứu được thì chờ hàng về đủ
:::

## Màn hàng hoàn theo POS Cake

Dự án có nối POS Cake thì đơn giao hụt tự hiện ở đây, không phải nhập tay. Ở dự án có thêm màn Hoàn hàng riêng, màn này mang tên [[Hoàn theo POS Cake]].

:::hinh kho-pos-hoan Đơn cần cứu, theo tin của hãng vận chuyển
cuu | [[Cần cứu]] | Nhìn trước tiên. Đơn hãng giao chưa được, còn kịp gọi.
ve | [[Đang hoàn về]] | Hàng đang quay lại kho, đơn nào lâu quá thì CRM đếm riêng.
tab | Hàng ô đầu màn | Bấm một ô để xem riêng. Ba ô đầu hiện đủ mọi ngày, ô [[Đã hoàn]] theo khoảng ngày đang chọn.
thu | Đã thử mấy lần | Đơn thử nhiều lần xếp trên cùng vì sắp bị trả về. Dưới đó là lý do hãng ghi.
buuta | [[Gọi bưu tá]] | Hỏi nhanh vì sao chưa giao được và hẹn giờ giao lại.
goi | Gọi khách, mở hồ sơ | Bấm [[Mã vận đơn]] để chép mã khi nói chuyện với hãng.
:::

Làm lần lượt từ trên xuống:

1. Đọc lý do hãng ghi. Khách không nghe máy khác với sai địa chỉ.
2. Gọi khách: còn muốn nhận không, giờ nào tiện, địa chỉ đúng chưa.
3. Gọi bưu tá hoặc hãng để hẹn giao lại.
4. Hãng đi giao lại thì đơn tự chuyển sang [[Đang giao lại]], hôm đó chưa cần gọi khách nữa.

Đơn xếp sẵn theo thứ tự nên gọi: chưa ai gọi đứng đầu, trong đó đơn thu hộ lớn và lý do dễ cứu đứng trước. Mỗi đơn có:

- [[Chép tin nhắn]]: tin soạn sẵn theo lý do hãng ghi, bạn dán vào Zalo hoặc Messenger rồi tự gửi.
- Ba nút kết quả: [[Giao lại]], [[Khách hủy]], [[Chưa nghe máy]]. Bấm nhầm thì bấm lại để bỏ. Hãng giao hụt thêm lần nữa thì đơn quay lại đầu danh sách, phải gọi lại.

Phần hình đầu màn có ô [[Tiền cứu được]]: đơn đã gọi rồi giao được, tính theo tuần.

:::quan-ly
Đơn giao hụt quá 2 giờ làm việc mà chưa ai liên hệ khách thì chuông báo người có quyền chia khách. Hụt ngoài giờ làm thì tính từ đầu ca sau, nghỉ trưa và ngày lễ không tính. Bấm kết quả gọi, ghi liên hệ ở khách, hoặc nhắn khách ở màn Tin nhắn là đơn tự rời tin. Nhắn qua Zalo riêng thì nhớ bấm kết quả, CRM không tự biết.
:::

## Màn Hoàn hàng, ghi kết quả từng cuộc gọi

Màn này chỉ hiện ở dự án có bật theo dõi vận đơn. Phần [[Cần gọi ngay]] gồm đơn đang chuyển hoàn hoặc giao lỗi, gửi trong {{du_an/msmile/api_hoan.py:SO_NGAY}} ngày gần nhất.

:::hinh kho-hoan-goi Gọi tới đâu ghi kết quả tới đó
dem | Số đơn cần gọi | Kèm số tiền còn cứu được.
tt | Tình trạng | Đỏ là hàng đang quay về, phải gọi trước.
kq | Kết quả gọi | Bấm một trong ba: [[Đã gọi, giao lại]], [[Khách không nhận]], [[Không nghe máy]]. Bấm nhầm thì bấm lại để bỏ.
ghi | Ghi chú | Ghi giờ hẹn, lý do. Gõ xong ra ngoài ô là tự lưu.
:::

Đơn chưa gọi nằm trên cùng, sau đó tới đơn không nghe máy, đơn đã có kết quả xuống cuối. Tên người gọi và giờ gọi hiện ngay dưới, nên hai người không gọi trùng một khách.

:::vi-du
Đơn của chị Lan báo giao không thành công. Bạn gọi, chị nói đi làm tới 18 giờ. Bạn bấm [[Đã gọi, giao lại]], ghi "giao sau 18 giờ", rồi nhắn bưu tá.
:::

:::luu-y
Kết quả ghi ở đây để cả nhóm biết, không tự báo sang hãng. Bạn vẫn phải gọi hãng hoặc bưu tá để hẹn giao lại.
:::

## Hàng đang quay về và phiếu đổi trả

- Tab [[Đang hoàn về]]: đơn chờ quá {{loi/crm/api_pos_hoan.py:DOI_HANG}} ngày hiện chữ đỏ [[Cần đòi đơn vị vận chuyển]]. Chép mã vận đơn và gọi hãng, để lâu dễ thất lạc.
- Tab [[Đã hoàn]]: xem lý do từng đơn. Đơn khách nhận một phần, trả một phần cũng nằm ở đây.
- Tab [[Phiếu đổi trả]]: phiếu lập ở POS Cake, xem phiếu nào còn mới, chưa xong.

## Khách nhận rồi muốn đổi size

Chỉ có ở dự án bật đổi hàng, và chỉ với đơn khách đã nhận.

1. Mở đơn cũ, bấm [[Đổi hàng]]. Khách, địa chỉ và món đã mua điền sẵn.
2. Chọn màu, size mới. Món hết hàng thì CRM báo ngay bên cạnh.
3. Xem [[Thu thêm]] và [[Phí giao]]. Đổi size cùng mã thì không chênh tiền hàng. Phí giao lấy theo bảng phí, chưa có bảng thì bạn tự nhập. Sửa được cả hai. Thu thấp hơn tiền chênh thì phải ghi [[Lý do thu thiếu]].
4. Chọn lý do đổi, rồi bấm nút cuối hộp.

Đơn đổi đang lên ở POS Cake thì nút cuối là [[Chép nội dung đơn đổi]]: chép xong, dán vào ghi chú của đơn mới bên POS Cake.

Nút cuối là [[Tạo đơn đổi]] thì đơn đổi lên ngay ở CRM. Dự án có bật đẩy đơn đổi thì đơn tự sang POS Cake, đừng lên lại bên đó kẻo trùng. Món khách trả về vẫn nhận ở POS Cake.

Đơn đổi thu thiếu đứng lại chờ người có quyền giảm giá duyệt, chưa gửi đi được. Mở đơn để xem đang chờ ai. Xem [Khách xin giảm giá](khach-xin-giam-gia).

:::quan-ly
Bật ở màn [[Đồng bộ POS]], phần đẩy đơn: bấm nút ba chấm, chọn [[Đẩy cả đơn đổi hàng]]. Ban đầu phần này tắt, và do Chủ hệ thống bật.
:::

## Đọc báo cáo Hàng hoàn

Báo cáo, tab [[Hàng hoàn]] cho biết đang hoàn bao nhiêu và vì sao. Ai xem được tab Doanh số thì xem được tab này.

:::hinh bc-hang-hoan Tỷ lệ trước, lý do sau
tl | [[Hoàn trên đơn đã xong]] | Chỉ tính đơn đã có kết quả, đơn đang đi chưa tính.
phan | [[Hoàn một phần]] | Khách giữ một món, trả một món. Đơn này vẫn tính là giao xong.
lam | [[Nên làm]] | Việc nên làm trước, rút từ số bên dưới.
vi | [[Vì sao hoàn]] | Lý do nhiều nhất nằm trên cùng.
ch | Cửa hàng | So các cửa hàng, nơi bán với nhau.
chu | Chú thích | Số này tính theo ngày nào, gồm những đơn nào.
:::

Tab này tính theo ngày đơn giao xong hoặc hoàn xong. Nguồn bán và Phân tích tính theo ngày khác nên tỷ lệ không giống nhau. Nhóm dưới {{loi/crm/api_pos_hoan.py:IT}} đơn có ghi "ít đơn", đừng kết luận vội.

## Mã nào, nơi nào hay bị hoàn

Người quản lý có thêm phần [[Tỷ lệ hoàn]] ở màn Hoàn hàng.

:::hinh kho-ty-le Tỷ lệ hoàn theo ngày gửi hàng
ky | Khoảng ngày | Tính theo ngày gửi. Vài ngày gần đây chưa đủ kết quả, nên xem từ một tuần trở lên.
tl | Tỷ lệ hoàn | Tiền hàng bị hoàn chia cho tiền hàng đã gửi và có kết quả. Nhóm toàn đơn trả trước mà không hoàn đơn nào thì ghi 0%.
xong | Ô [[Đang đi]] | Số đơn chưa có kết quả, chưa tính vào tỷ lệ.
mau | Ý nghĩa màu | Càng đỏ càng nặng. Mã quá ít đơn thì không tô, vì chưa nói lên điều gì.
:::

Kéo xuống để xem riêng theo mã hàng, Page, tài khoản quảng cáo và tỉnh.

:::quan-ly
Một mã hoàn cao hơn hẳn mã khác thì xem lại ảnh quảng cáo, bảng size và lời tư vấn trước khi trách hãng vận chuyển.
:::

:::do
Cuối ngày không còn đơn nào ở phần cần gọi mà chưa có ai gọi.
:::
