---
ten: Nhìn cả công ty trong một màn
hoi: Các dự án đang lãi hay đuối, chỗ nào cần tôi xem trước?
tom: Màn Tổng quan gom số mọi dự án. Đọc Cần chú ý trước, rồi tới tiền, mục tiêu tháng và từng người.
ai: giam_doc
man: tong-quan, bao-sang, van-phong, van-phong-ai
tep: trung_tam/web/js/tong-quan.js, trung_tam/toan_canh.py, trung_tam/tai_khoan.py, trung_tam/web/js/vp-khung.js, trung_tam/web/js/vp-phong.js, trung_tam/web/js/vp-boi-canh.js, trung_tam/web/js/van-phong-ai.js, trung_tam/web/js/va-san.js, trung_tam/web/js/canh-nho.js, trung_tam/web/js/ten-nhanh.js, trung_tam/van_phong.py, trung_tam/vp_phong.py, trung_tam/viec_nhac.py, trung_tam/web/js/bao-sang.js, trung_tam/bao_cao_sang.py, trung_tam/bao_sang_chon.py
tiep: doc-so-moi-sang, vi-sao-so-khac-nhau
---
Có nhiều dự án thì mở từng Dashboard rất mất thời gian. Màn Tổng quan đặt các dự án cạnh nhau để biết nên vào dự án nào trước. Chủ hệ thống, Giám đốc và Kế toán mở được màn này. Chủ hệ thống muốn biết ngay nên xử lý việc gì trước thì mở [Điều hành](dieu-hanh-mot-man).

Mở ra là số của hôm nay. Muốn xem cả tuần, cả tháng thì bấm ô ngày ở đầu trang. Xem hôm nay thì mức tăng giảm so với cả ngày hôm qua, nên buổi sáng thường thấy giảm. Dashboard của từng dự án so tới cùng giờ.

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
hoan | [[Hoàn, hủy]] | Trong các đơn lên trong kỳ, bao nhiêu phần trăm đã hoàn hoặc hủy. Đơn mới lên còn đang giao nên số này có thể còn tăng.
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

Cuối màn có dòng [[Chi phí lương tháng]]. Chưa duyệt lương thì đây là số tạm tính: công đã làm tới hôm nay, cộng ngày lễ và phép đã duyệt của cả tháng. Còn người chưa có mức lương thì dòng này ghi rõ chưa gồm mấy người.

### Khi một dự án chưa gửi được số

CRM không coi số chưa lấy được là 0. Bạn sẽ thấy:

- Ô của dự án đó ghi [[Chưa có số]], kèm giờ của lần lấy gần nhất.
- Dưới doanh số có dòng [[Chưa gồm đủ số của]] và tên dự án. Lúc này màn không ghi tăng hay giảm so với kỳ trước.
- Dự báo hết tháng ghi chưa có, kèm dòng [[Chưa dự báo được cho]] dự án nào. Từ đầu tháng và mục tiêu vẫn hiện, kèm tên dự án chưa đủ số. Dự án đã đặt mục tiêu mà chưa có đơn nào cũng làm dự báo chung để trống, vì mục tiêu chung có tính cả dự án đó.
- Biểu đồ [[Từng ngày]] có khung nét đứt ở ngày chưa đủ số. Bấm vào ngày đó để xem tên dự án còn thiếu.
- Dự án đã tắt thì ghi đã tắt, không tính là thiếu số. Dự báo và mục tiêu tháng chỉ gồm dự án đang bật. Từ đầu tháng vẫn gồm phần dự án đó đã bán, nên có thêm dòng [[Của dự án đang bật]]: vòng tròn tính trên số này.
- Người bán ở dự án không trả lời thì ghi [[Chưa lấy được số của]] dự án đó, không ghi Không bán hàng.

CRM tự lấy lại mỗi vài phút. Lát sau mở lại vẫn còn dòng nhắc thì báo người quản trị.

## Bước 2: So các dự án

:::hinh so-tong-du-an Đổi góc nhìn ở góc trên bên phải
tab | [[Bán hàng]] | Doanh số, số đơn, khách mới, hoàn hủy, việc quá hạn.
tien | [[Dòng tiền]] | Tiền đã giao, đã thu và đang trên đường.
cu | [[Khách cũ]] | Dự án nào giữ được khách mua lại.
vao | [[Vào]] | Mở thẳng dự án đó để xem sâu.
:::

Khối [[Theo dự án]] có bốn góc nhìn: [[Bán hàng]], [[Dòng tiền]], [[Khách cũ]] và [[Quảng cáo, hoa hồng]]. Dự án bán nhiều nhất chưa chắc là dự án tốt nhất: xem thêm hoàn hủy và phần đơn đến từ khách cũ.

Dự án Hải Phong nhận làm cho công ty khác nằm ở khối [[Dự án dịch vụ]] bên dưới: xem tiến độ, phần chờ duyệt và phần trễ hạn. Các dự án này không cộng vào doanh số. Đọc thêm bài [Làm dự án cho công ty khác](du-an-dich-vu).

## Bước 3: Xem từng người

Khối [[Từng người]] cho biết ai còn việc quá hạn, đã làm bao nhiêu việc trong kỳ, đang giữ bao nhiêu khách và bán được bao nhiêu. Khối [[Lúc này]] cho biết ai đang mở CRM và đang ở màn nào. Người có nhãn [[Trong ca, chưa mở CRM]] đã vào ca nhưng chưa động tới phần mềm, chưa chắc là không làm việc.

## Báo cáo sáng: hôm nay cần quyết gì

Màn [[Báo cáo sáng]] chọn sẵn nhiều nhất {{trung_tam/bao_sang_chon.py:SO_VIEC}} việc cần quyết, việc ảnh hưởng nhiều tiền đứng trước. Mỗi việc có một câu, một con số và một nút mở đúng nơi xử lý. Chủ hệ thống và Giám đốc mở được màn này, Giám đốc chỉ thấy dự án của mình.

CRM soạn từ {{trung_tam/bao_cao_sang.py:TU}} các ngày làm việc. Khoản nhỏ thì không đưa vào. Nhãn [[Chưa chốt]] nghĩa là con số còn có thể đổi.

Ban đầu báo cáo chỉ nằm sẵn trong màn, không báo chuông. Chủ hệ thống đổi ngay dưới báo cáo:

| [[Cách gửi]] | Có tác dụng gì |
|---|---|
| [[Tắt]] | Không soạn báo cáo |
| [[Soạn sẵn để xem]] | Ai cần thì tự mở màn. Đây là mức ban đầu |
| [[Tự gửi vào chuông]] | Mỗi sáng làm việc có một tin chuông. Không gửi ra ngoài CRM |

Dự án nào chưa cần xem thì tắt ở [[Dự án được xét]]. Dự án dịch vụ không nằm trong báo cáo này.

## Xem văn phòng đang làm gì

Màn Văn phòng vẽ cả công ty nhìn từ trên cao: ai đang làm, đang ở phòng nào, phối hợp với ai. Có đơn mới thì số tiền nổi lên ở phòng Sale. Chủ hệ thống, Giám đốc và Kế toán mở được màn này. Giám đốc và Kế toán chỉ thấy số của dự án mình tham gia.

Mỗi người đứng ở đâu là theo việc đang làm trên CRM:

| Bạn thấy | Nghĩa là |
|---|---|
| Ngồi ở phòng mình | Đang làm việc của phòng, hoặc mở màn chung như chấm công, báo cáo |
| Sang phòng khác | Đang mở màn của phòng đó để phối hợp. Ví dụ người Media mở lịch nội dung hay Phòng Media thì sang phòng Marketing |
| Vào Phòng họp dự án | Từ hai người cùng mở Chat nội bộ |
| Ở Phòng chờ | Không sẵn sàng làm việc: chưa mở CRM, đã ngừng thao tác, đang tạm dừng hoặc nghỉ. Chạm vào để xem lý do |

:::hinh so-van-phong Màn Văn phòng
so | Doanh số trong ngày | Kèm số đơn, số lần liên hệ, việc xong và bao nhiêu người đang làm.
nguoi | Từng người | Người đang làm đứng trước. Bấm vào để xem người đó làm gì hôm nay.
goc | Góc nhìn | Nhìn toàn cảnh, nhìn thẳng hoặc lại gần.
gio | Nút chạy | Xem lại cả ngày theo giờ.
:::

Trên máy tính, đưa chuột vào một người trong phòng hoặc một tên ở danh sách bên trái, thẻ của người đó hiện ngay. Số tự cập nhật khoảng 20 giây một lần. Trên điện thoại, chạm giữ để xem thẻ nhỏ, chạm một cái để mở thẻ đầy đủ. Nút chỉ có hình thì rê chuột hoặc chạm giữ là hiện tên.

:::hinh so-van-phong-the Thẻ của một người phòng Sale
muc | Mục tiêu đang gánh | Con số người đó đứng tên và đang ở đâu so với đích. Vạch vàng là thời gian của quý đã qua.
uu | Đang ưu tiên làm | Việc được giao, tối đa 3 việc, chữ đỏ là đã trễ.
chat | Giao trong chat | Việc giao trong Chat nội bộ. Bạn không ở trong cuộc trò chuyện đó thì chỉ thấy số việc.
viec | Việc với khách | Việc chăm khách, xếp theo thứ tự nên làm trước: sự cố, đến giờ hẹn, quá hạn, rồi việc trong hôm nay.
nay | Kết quả hôm nay | Doanh số, đơn, cuộc liên hệ, việc đã xong.
suat | Hiệu suất và hiệu quả | Tính trong 7 ngày gần nhất. Đúng hẹn cho biết làm việc có trễ không, Chốt được cho biết khách nhận về có thành đơn không. Vạch trên thanh là mức chung của nhóm đang xem.
:::

Doanh số, đơn và tỷ lệ chốt chỉ có trên thẻ của người phòng Sale. Người phòng khác thì thẻ nói về việc của phòng đó: việc đang giữ, việc trễ, việc đã xong, đúng hạn bao nhiêu, và con số của phòng. Đúng hạn chỉ đếm việc người khác giao tới hạn trong 7 ngày, còn việc đã xong thì đếm cả việc tự giao. Việc chờ duyệt mà CRM không biết nộp ngày nào thì thẻ ghi [[Chưa có số]] ở dòng riêng, không tính vào đúng hạn.

Người chưa được giao việc, chưa đứng tên mục tiêu nào thì thẻ không có hai mục đầu. Không còn việc nào trong chat thì cũng không có mục Giao trong chat. Muốn giao việc ngay, bấm vào người đó rồi bấm [[Giao việc]], xem [Đặt mục tiêu quý và giao việc](giao-viec-theo-muc-tieu).

Dưới 10 việc hoặc dưới 10 khách thì màn không tính tỷ lệ, vì mẫu ít dễ hiểu sai.

Dưới cảnh văn phòng có thể có ô Trợ lý, nêu ai đang cần giúp và vì sao, xem [Trợ lý Văn phòng](tro-ly-van-phong).

### Đổi bối cảnh làm việc

Văn phòng có bảy bối cảnh. Bấm [[Bối cảnh]] ở góc trên bên phải của hình (trên điện thoại là hàng nút phía dưới) rồi chọn. Nút mở toàn màn hình nằm ở góc trên bên phải của hình, trên máy tính lẫn điện thoại; bấm lần nữa hoặc bấm phím Esc để thu lại.

| Bối cảnh | Bạn thấy |
|---|---|
| Mặt bằng một tầng | Cả văn phòng nhìn từ trên xuống |
| Tháp kính mặt phố | Năm tầng kính bên phố nhiều cây, ban ngày |
| Khách sạn cổ điển | Ba tầng đá sáng, mái đón, đài nước, nắng chiều |
| Nhà vườn bên cảng | Năm tầng lùi dần, vườn trên từng bậc, bến thuyền lúc hoàng hôn |
| Trụ sở về đêm | Bốn tầng sáng đèn dưới chân tháp cao, phố đã lên đèn |
| Khu làm việc ven hồ | Ba tầng trắng trải dài, sàn gỗ ra mặt hồ, trưa nắng |
| Nhà gỗ đồi thông | Ba tầng gỗ trên chân đá, rừng thông, sương sớm |

Hình đổi ngay tại chỗ. Muốn lần nào mở cũng là cảnh đó, bấm [[Đặt mặc định]] trên cảnh (điện thoại là hình cái ghim). Lựa chọn theo tài khoản của bạn nên sang máy khác vẫn đúng, người khác không bị đổi theo. Chưa đặt mặc định thì từng máy nhớ cảnh bạn chọn gần nhất. Máy yếu bị tắt hình giữa chừng thì lần sau mở, CRM dùng Mặt bằng một tầng cho nhẹ.

Đổi bối cảnh không làm đổi con số nào. Mỗi phòng nằm ở một tầng hoặc một phần tầng, ai ngồi phòng nào vẫn theo CRM. Người sang phòng ở tầng khác thì đi thang máy. Tòa nhà, đường phố, cây, xe, thuyền và thang máy là hình minh họa.

Bấm tên phòng để máy quay lại gần phòng đó, bấm [[Toàn cảnh]] để lùi ra xem cả tòa nhà.

### Đồng phục, nội thất và nét mặt

Bàn ghế, cốc, sổ, bút, ấn phẩm và biển tên trong màn này theo nhận diện thương hiệu của công ty. Đồng phục tự đổi theo tháng:

| Tháng | Mọi người mặc |
|---|---|
| 11 đến tháng 3 | Vest xanh đậm cài ghim vàng. Phòng Vận hành có người mặc áo gió để đi kho |
| 4 và 10 | Như mùa lạnh |
| 5 đến 9 | Sơ mi trắng, Vận hành áo phông. Giám đốc và Lễ tân vẫn mặc vest |

Màu da và màu tóc của nhân vật lấy gần theo ảnh đại diện. Ai chưa có ảnh, hoặc ảnh không rõ mặt, thì dùng nét chung. Muốn giống hơn, hãy đổi ảnh đại diện sang ảnh chụp thẳng, đủ sáng. Nhân vật là hình minh họa, không phải ảnh chụp.

### Phòng này làm gì, ai đang ở đó

Bấm vào tên phòng để mở thẻ của phòng.

:::hinh so-van-phong-phong Thẻ của phòng Marketing
mo | Mô tả công việc | Phòng này lo những đầu việc nào.
so | Số của phòng | Marketing là tiền quảng cáo, Vận hành là đơn chờ giao, sự cố, đơn chưa thu tiền và đơn chờ xác nhận chuyển khoản nếu có. Phòng chưa có nguồn số thì không hiện mục này.
o | [[Đang làm ở phòng]] | Người của phòng đang làm việc.
chua | Chưa sẵn sàng | Người của phòng chưa vào ca, chưa mở CRM hoặc đang tạm dừng.
sua | [[Sửa mô tả]] | Chủ hệ thống và Giám đốc sửa cho đúng việc của công ty mình.
:::

- Bấm vào một người để xem đơn, cuộc liên hệ, việc đã xong trong ngày. Bấm tên phòng để chỉ xem phòng đó, bấm dấu đóng để về cả công ty.
- Chuột trái kéo để dời, chuột phải kéo để xoay, lăn chuột để lại gần. Trên điện thoại dùng một ngón để dời, hai ngón để phóng to.
- Bấm nút chạy ở góc dưới để xem lại cả ngày theo giờ, từ đó thấy khung giờ nào ra đơn.
- Người phòng khác đang mở màn của phòng này thì nằm ở mục [[Sang phối hợp]] trong thẻ phòng.

## Xem đội agent trong một văn phòng

Màn **Văn phòng Agent** nằm đầu nhóm **Phòng AI** trong menu Quản trị, chỉ Chủ hệ thống mở được. Cả bốn phòng AI là Công nghệ, Marketing, Media, Quảng cáo ngồi chung một văn phòng, mỗi agent một chỗ.

1. Đọc dãy sáu bước ở đầu màn: [[Giao việc]], [[Đang làm]], [[Chờ duyệt]], [[Gỡ vướng]], [[Báo cáo]], [[Bài học]]. Ba bước giữa ghi số agent đang ở đó, bấm vào thì danh sách dưới hình chỉ còn những người ấy. Ba bước còn lại mở đúng nơi làm của Phòng Công nghệ.
2. Đọc góc trên bên trái của hình: bao nhiêu agent đang làm, đang chờ, đang vướng. Số là số thật, tự đổi khi đang mở màn.
3. Nhìn vòng quanh mặt agent: xanh lá là đang làm, vàng là đang chờ, đỏ là đang vướng. Agent có việc thì gõ máy, việc đang chờ thì sang **Phòng chờ**, bốn Leader ngồi ở **Ban điều hành**, người Tiếp nhận khách ngồi ở **Sảnh**.
4. Bấm một agent để xem người đó lo việc gì, nhận gì, trả gì, rồi bấm nút mở phòng để vào nơi làm việc.
5. Bấm tên một phòng ở hàng nút dưới hình để chỉ xem phòng đó, bấm [[Cả văn phòng]] để xem lại tất cả.
6. Bấm [[Bối cảnh]] để đổi cảnh, có đủ các cảnh như màn Văn phòng. Hai màn nhớ cảnh riêng.

Danh sách đủ mọi agent nằm ngay dưới hình, máy không vẽ được hình vẫn đọc được. Agent ghi **Chưa nạp vào dự án** hay **Đang tắt** thì chưa nhận việc được, bấm [[Mở phòng]] để bật. Màn ghi bạn không có quyền xem tình trạng của đội agent thì vẫn mở được các phòng bên dưới, cần xem thì hỏi Chủ hệ thống. Bạn là Chủ hệ thống mà vẫn không xem được thì màn ghi tên người xem được.
- [[Bảng số]] là cùng số liệu đó ở dạng bảng. [[Nguồn số]] nói rõ từng số lấy từ đâu.

:::luu-y
Màn chỉ biết việc làm trên CRM. Người đang gọi điện, quay phim hay gặp khách mà không động tới CRM vẫn nằm ở Phòng chờ, nên hỏi trước khi kết luận. Đừng dùng màn này để chấm công, công tính ở Bảng công. Người gắn chữ "mẫu" chỉ hiện khi bạn bật [[Thêm vị trí mẫu]].
:::

## Đặt mục tiêu để có cái so

Chủ hệ thống bấm [[Mục tiêu, hoa hồng]] và điền mức tháng cho từng dự án. CRM dự báo theo nhịp bán của các ngày đã qua. Vài ngày đầu tháng dự báo còn lệch nhiều. Mức hoa hồng ở đây chỉ để ước tính, không đổi bảng lương.

:::luu-y
Doanh số từng người chỉ đúng khi đơn đã ghi người bán. Có dòng báo đơn chưa rõ người bán thì xử lý phần đó trước khi so người với người.
:::

:::do
Bạn chọn được một dự án và một việc cần hỏi trong hôm nay.
:::
