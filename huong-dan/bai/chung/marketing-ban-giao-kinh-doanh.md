---
ten: Marketing bàn giao khách cho kinh doanh
hoi: Làm sao khách marketing nuôi được không rơi mất khi sang phòng kinh doanh?
tom: Một phiếu bàn giao có hạn trả lời nối hai phòng. Kinh doanh nhận thì mở cơ hội, trả lại thì phải nói thiếu gì, và cả hai cùng nhìn một hồ sơ khách.
ai: quanly, truong_nhom, marketing
man: kinh-doanh
tep: trung_tam/api_da_tinh_nang.py, trung_tam/web/js/du-an-ds.js, du_an/vinalift/tinh_nang.json, du_an/vinalift/kd_giao.py, du_an/vinalift/kd_co_hoi.py, du_an/vinalift/kd_doc.py, du_an/vinalift/kd_360.py, du_an/vinalift/kd_phan_tich.py, du_an/vinalift/kd_chung.py, du_an/vinalift/kd_phieu.py, du_an/vinalift/kd_bang_chung.py, du_an/vinalift/web/js/kinh-doanh.js, du_an/vinalift/web/js/kd-co-hoi.js, du_an/vinalift/web/js/kd-khach.js, du_an/vinalift/web/js/kd-phan-tich.js
tiep: quan-tri-marketing, quyen-tung-loai-du-an
---
Màn Kinh doanh có ở dự án Dịch vụ bán hàng cho doanh nghiệp và đã bật phần này. Khách ở đây chính là khách ở màn Khách mục tiêu, không nhập hai lần.

## Bật màn Kinh doanh

Dự án có sẵn màn này mà chưa bật thì thẻ của dự án ghi "Có màn Kinh doanh, chưa bật".

1. Vào [[Dự án]] ở khu Quản trị, bấm [[Xem và bật]] trên thẻ dự án.
2. Đọc hai vai trò và bốn quyền sẽ thêm. Chưa ai được gán vai mới.
3. Nhập mật khẩu, bấm [[Bật]]. Dự án ngắt vài giây rồi chạy lại. Không mở được thì CRM tự trả thiết lập cũ.
4. Vào dự án, mở mục [[Kinh doanh]] trên menu. Muốn người khác dùng thì gán vai Nhân viên kinh doanh hoặc Trưởng phòng kinh doanh.

Chỉ người giao việc cho đội thấy nút này.

## Một khách đi qua những chặng nào

:::hinh kd-luong Luồng việc, mở ra là thấy việc chờ mình
nuoi | Marketing nuôi | Khách chưa bàn giao, kèm số khách đã đủ chín.
giao | Chờ kinh doanh nhận | Phiếu đã gửi, chưa ai trả lời.
ban | Đang bán | Cơ hội đang mở.
sau | Sau bán | Thiết bị khách đang dùng, để nhắc bảo hành và bảo trì.
viec | [[Việc chờ bạn]] | Mỗi người thấy việc của mình. Bấm vào là mở đúng chỗ.
:::

## Marketing bàn giao

Khách đủ chín khi có đủ năm điều: biết nhu cầu, biết ít nhất ba vai quyết định, khách đã trả lời, đã chấm điểm, biết tiêu chuẩn. Chưa đủ vẫn bàn giao được, phiếu ghi rõ phần còn thiếu.

:::hinh kd-giao Phiếu bàn giao
thieu | Phần còn thiếu | Hai phòng cùng thấy, không phải hỏi lại.
han | Hạn trả lời | Hai ngày làm việc. Quá hạn thì phiếu đỏ.
nut | Nhận, trả lại hoặc chia | Trưởng phòng chia phiếu chưa có người nhận.
san | [[Khách marketing đang nuôi]] | Khách gần đủ điều kiện xếp trước, kèm tổng số khách đã đủ chín.
:::

1. Ở tab Bàn giao, chọn khách rồi bấm [[Bàn giao]].
2. Ghi dự án khách cần và tóm tắt đã nói chuyện tới đâu.
3. Kinh doanh bấm [[Nhận, mở cơ hội]], hoặc [[Trả lại]] kèm lý do.

Người phụ trách khách bên marketing hoặc cấp quản lý bàn giao được. Mỗi khách chỉ có một phiếu chờ. Gửi nhầm thì bấm [[Rút phiếu]] khi kinh doanh chưa trả lời.

## Kinh doanh theo cơ hội

:::hinh kd-co-hoi Một cơ hội
canh | Điều đáng lo | Máy nhắc khi đã báo giá mà chưa rõ người ký, bán ra nước ngoài mà thiếu điều kiện giao hàng.
thang | Bốn bước | Có số ngày đã ở mỗi bước.
tiep | [[Việc tiếp theo]] | Luôn có việc và ngày.
buoc | [[Chuyển bước]] | Thắng, thua, hoãn đều phải ghi lý do.
:::

- [[Đánh giá chiều sâu]] có tám câu. Mỗi câu chọn chưa rõ, mới nghe nói hoặc có bằng chứng, kèm căn cứ.
- Ghi thắng thì phải có giá trị chốt trước. Cơ hội đã đóng thì nhờ quản lý kinh doanh mở lại.
- Báo giá có từng bản. Người lập không tự duyệt được bản của mình. Người duyệt trả lại thì phải ghi cần sửa gì.
- Báo giá được duyệt thì bạn tự gửi cho khách, rồi bấm [[Ghi đã gửi khách]]. CRM không tự gửi.
- Cần bảng thông số, video, bản dịch thì bấm [[Nhờ marketing]]. Yêu cầu hiện ở việc chờ của marketing. Không chọn người làm thì người giữ khách bên marketing nhận. Làm xong phải gắn link hoặc ghi chỗ lấy tài liệu.

- Báo giá có từng bản. Người lập không tự duyệt được bản của mình. Bản đã hết hiệu lực thì không ghi đã gửi được, lập bản mới.
- Cần bảng thông số, video, bản dịch thì bấm [[Nhờ marketing]]. Yêu cầu hiện ở việc chờ của marketing.
- Gửi báo giá hoặc thắng thì khách bên marketing tự lên giai đoạn tương ứng.
- Một người nghỉ việc thì phiếu bàn giao, cơ hội đang mở, tài liệu đang làm sang người nhận. Chưa chọn người nhận thì trưởng phòng thấy ở việc chờ để chia lại.

:::luu-y
Giá ngoại tệ chưa ghi tỷ giá thì không cộng vào tổng. Màn luôn nói còn bao nhiêu cơ hội chưa tính được.
:::

## Hỏi đủ thông số trước khi báo giá

Trong một cơ hội có [[Phiếu thông số kỹ thuật]]. Chọn loại thiết bị thì phiếu hiện đúng những mục cần hỏi cho loại đó.

1. Bấm [[Lập phiếu]], chọn loại thiết bị, ghi những gì khách đã cho biết.
2. Khách chưa trả lời được thì đánh dấu [[Khách chưa chốt]], để phân biệt với mục mình quên hỏi.
3. Bấm [[Chép câu cần hỏi]] hoặc [[Chép bản tiếng Anh]] rồi dán vào thư gửi khách.

Từ bước Giải pháp kỹ thuật, máy nhắc khi còn thiếu mục bắt buộc. Tới bước báo giá mà còn thiếu thì báo đỏ. Máy chỉ nhắc, không chặn.

## Sổ bằng chứng

Tab [[Bằng chứng]] giữ chứng chỉ, dự án đã làm và biên bản thử, để không gửi khách giấy đã hết hạn hay nêu tên khách khi chưa được phép.

- Mới ghi thì là [[Cần chốt]]. Trưởng phòng kinh doanh cho dùng nội bộ hoặc cho công khai.
- Muốn công khai phải có link chứng từ. Chứng chỉ phải còn hạn. Dự án phải hỏi khách về việc nêu tên.
- Sửa nội dung sau khi đã cho dùng thì về lại Cần chốt.
- Còn {{du_an/vinalift/kd_bang_chung.py:SAP_HET}} ngày là hết hạn thì người giữ thấy trong [[Việc chờ bạn]].

## Hồ sơ khách 360

:::hinh kd-360 Mọi thứ về một khách
nen | [[Nên làm tiếp]] | Rủi ro và dịp bán thêm, việc gấp đứng trước.
dong | [[Dòng việc của cả hai phòng]] | Tiếp cận, bàn giao, cơ hội, báo giá trên một dòng thời gian.
vai | [[Người quyết định]] | Vai nào chưa biết ai thì để trống cho thấy.
tb | [[Thiết bị khách đang dùng]] | Ghi cả của hãng khác, để biết lúc nào nên chào.
:::

Khách nước ngoài có giờ địa phương ngay dưới tên, để biết lúc này gọi được không.

## Đọc phân tích

Tab Phân tích cho biết khách marketing đưa sang đi tới đâu, bước nào lâu nhất, thắng thua vì gì, theo thị trường, thiết bị và chiến dịch. Dưới {{du_an/vinalift/kd_phan_tich.py:MAU_IT}} cơ hội đã chốt thì màn ghi Ít quá, không tính tỷ lệ, để không kết luận vội.

Bảng [[Vào danh sách nhà cung cấp của khách (AVL)]] đếm khách theo hạng: đang nộp hồ sơ, đã được duyệt hay chưa ai ghi. Số đỏ là khách hạng A chưa ghi tình trạng.
