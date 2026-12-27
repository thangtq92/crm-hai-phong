---
ten: Nhìn cả công ty trong một màn
hoi: Các dự án đang lãi hay đuối, chỗ nào cần tôi xem trước?
tom: Màn Tổng quan gom số mọi dự án. Đọc Cần chú ý trước, rồi tới tiền, mục tiêu tháng và từng người.
ai: giam_doc
man: tong-quan, van-phong
tep: trung_tam/web/js/tong-quan.js, trung_tam/toan_canh.py, trung_tam/tai_khoan.py, trung_tam/web/js/vp-khung.js, trung_tam/van_phong.py, trung_tam/viec_nhac.py
tiep: doc-so-moi-sang, vi-sao-so-khac-nhau
---
Có nhiều dự án thì mở từng Dashboard rất mất thời gian. Màn Tổng quan đặt các dự án cạnh nhau để biết nên vào dự án nào trước. Chủ hệ thống, Giám đốc và Kế toán mở được màn này.

:::luong
Cần chú ý | Chỗ bất thường, nặng đứng trước
Tiền | Đã bán, đã giao, đang trên đường
Tháng này | Dự báo so với mục tiêu
Từng người | Ai làm gì, ai dồn việc
:::

## Bước 1: Đọc Cần chú ý, rồi nhìn tiền

Mở màn là thấy số của hôm nay. Muốn xem dài hơn thì bấm nút [[Hôm nay]] dưới tiêu đề rồi chọn mốc, ví dụ Tháng này như ảnh dưới.

:::hinh so-tong-quan Nhìn từ khối Cần chú ý ngược lên hàng tiền
canh | [[Cần chú ý]] | Chỗ bất thường, nặng đứng trước. Bấm Mở để vào nơi cần xử lý.
tien | [[Đã giao xong]] | Tiền các đơn khách đã nhận.
duong | [[Đang trên đường]] | Tiền các đơn đang giao, chưa chắc thu được.
dubao | [[Dự báo hết tháng]] | Bán theo nhịp này thì cuối tháng được bao nhiêu, so với mục tiêu.
hoan | [[Hoàn, hủy]] | Phần trăm đơn không thành trong kỳ.
:::

Khối [[Cần chú ý]] do máy tự soi: doanh số giảm mạnh, đơn hoàn tăng, quảng cáo dưới hòa vốn, việc quá hạn dồn lại, dữ liệu POS chưa về. Mục nào có nút Mở thì bấm để vào thẳng nơi cần xử lý.

Ít đơn quá thì máy không nhận xét về tỷ lệ, vì một hai đơn cũng làm số nhảy.

### Doanh số chưa phải tiền đã về

| Con số | Nghĩa là gì |
|---|---|
| [[Đã giao xong]] | Đơn giao xong trong kỳ, kể cả đơn lên từ kỳ trước |
| [[Đã thu tiền]] | Tiền đã ghi nhận thu trong kỳ |
| [[Đang trên đường]] | Tiền các đơn đang giao, chưa chắc thu được |

:::vi-du
Tháng này bán 500.000.000đ, đã giao xong 320.000.000đ, đang trên đường 110.000.000đ. Đừng tính 110.000.000đ vào tiền sẽ chi, vì một phần có thể hoàn.
:::

Chỗ ghi "chưa có" nghĩa là dự án đó không có nguồn cho số này, không phải bằng 0.

## Bước 2: So các dự án

:::hinh so-tong-du-an Đổi góc nhìn ở góc trên bên phải
tab | [[Bán hàng]] | Doanh số, số đơn, khách mới, hoàn hủy, việc quá hạn.
tien | [[Dòng tiền]] | Tiền đã giao, đã thu và đang trên đường.
cu | [[Khách cũ]] | Dự án nào giữ được khách mua lại.
vao | [[Vào]] | Mở thẳng dự án đó để xem sâu.
:::

Khối [[Theo dự án]] có bốn góc nhìn: [[Bán hàng]], [[Dòng tiền]], [[Khách cũ]] và [[Quảng cáo, hoa hồng]]. Dự án bán nhiều nhất chưa chắc là dự án tốt nhất: xem thêm hoàn hủy và phần đơn đến từ khách cũ.

## Bước 3: Xem từng người

Khối [[Từng người]] cho biết ai còn việc quá hạn, đã làm bao nhiêu việc trong kỳ, đang giữ bao nhiêu khách và bán được bao nhiêu. Khối [[Lúc này]] cho biết ai đang mở CRM và đang ở màn nào.

## Xem văn phòng đang làm gì

Màn Văn phòng vẽ cả công ty nhìn từ trên cao: từng phòng, ai có mặt, đang mở màn nào, mang về bao nhiêu. Có đơn mới thì số tiền nổi lên ở chỗ người bán.

:::hinh so-van-phong Màn Văn phòng, đã tắt vị trí mẫu
so | Doanh số trong ngày | Kèm số đơn, số lần liên hệ, việc xong và bao nhiêu người có mặt.
nguoi | Từng người | Ai mang về bao nhiêu. Bấm vào để xem người đó làm gì hôm nay.
goc | Góc nhìn | Nhìn toàn cảnh, nhìn thẳng hoặc lại gần.
gio | Nút chạy | Xem lại cả ngày theo giờ.
:::

Trên máy tính, đưa chuột vào một người trong phòng hoặc một tên ở danh sách bên trái, thẻ của người đó hiện ngay. Số tự cập nhật khoảng 20 giây một lần. Trên điện thoại, chạm vào người đó để mở thẻ đầy đủ.

:::hinh so-van-phong-the Thẻ hiện ra khi đưa chuột vào một người
muc | Mục tiêu đang gánh | Con số người đó đứng tên và đang ở đâu so với đích. Vạch vàng là thời gian của quý đã qua.
uu | Đang ưu tiên làm | Việc được giao, tối đa 3 việc, chữ đỏ là đã trễ.
chat | Giao trong chat | Việc giao trong Chat nội bộ. Bạn không ở trong cuộc trò chuyện đó thì chỉ thấy số việc.
viec | Việc đang phụ trách | Việc chăm khách, xếp theo thứ tự nên làm trước: sự cố, đến giờ hẹn, quá hạn, rồi việc trong hôm nay.
nay | Kết quả hôm nay | Doanh số, đơn, cuộc liên hệ, việc đã xong.
suat | Hiệu suất và hiệu quả | Tính trong 7 ngày gần nhất. Đúng hẹn cho biết làm việc có trễ không, Chốt được cho biết khách nhận về có thành đơn không. Vạch trên thanh là mức chung của nhóm đang xem.
:::

Người chưa được giao việc, chưa đứng tên mục tiêu nào thì thẻ không có hai mục đầu. Không còn việc nào trong chat thì cũng không có mục Giao trong chat. Muốn giao việc ngay, bấm vào người đó rồi bấm [[Giao việc]], xem [Đặt mục tiêu quý và giao việc](giao-viec-theo-muc-tieu).

Dưới 10 việc hoặc dưới 10 khách thì màn không tính tỷ lệ, vì mẫu ít dễ hiểu sai.

- Bấm vào một người để xem đơn, cuộc liên hệ, việc đã xong trong ngày. Bấm tên phòng để chỉ xem phòng đó.
- Chuột trái kéo để dời, chuột phải kéo để xoay, lăn chuột để lại gần. Trên điện thoại dùng một ngón để dời, hai ngón để phóng to.
- Bấm nút chạy ở góc dưới để xem lại cả ngày theo giờ, từ đó thấy khung giờ nào ra đơn.
- [[Bảng số]] là cùng số liệu đó ở dạng bảng. [[Nguồn số]] nói rõ từng số lấy từ đâu.

:::luu-y
Có mặt, màn đang mở và đơn là số thật. Đi lại, họp và người gắn chữ "mẫu" chỉ để dễ hình dung, tắt được ở ô [[Hiện vị trí mẫu]]. Đừng dùng màn này để chấm công, công tính ở Bảng công.
:::

## Đặt mục tiêu để có cái so

Chủ hệ thống bấm [[Mục tiêu, hoa hồng]] và điền mức tháng cho từng dự án. CRM dự báo theo nhịp bán của các ngày đã qua. Vài ngày đầu tháng dự báo còn lệch nhiều. Mức hoa hồng ở đây chỉ để ước tính, không đổi bảng lương.

:::luu-y
Doanh số từng người chỉ đúng khi đơn đã ghi người bán. Có dòng báo đơn chưa rõ người bán thì xử lý phần đó trước khi so người với người.
:::

:::do
Bạn chọn được một dự án và một việc cần hỏi trong hôm nay.
:::
