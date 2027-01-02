---
ten: Phòng Marketing, Phòng Media, Phòng Quảng cáo
hoi: Đội Marketing, Media, Quảng cáo đang làm tới đâu, việc gì đang chờ tôi?
tom: Ba đội agent, mỗi đội đi theo sáu bước, hai cổng duyệt. Màn này cho biết bước nào đang kẹt, việc nào chờ duyệt, ngành nào ra khách.
ai: giam_doc
man: phong-marketing, phong-quang-cao
tep: trung_tam/mkt_gop.py, trung_tam/web/js/loc-da.js, trung_tam/phong_marketing.py, trung_tam/phong_quang_cao.py, trung_tam/doi_marketing.py, trung_tam/doi_media.py, trung_tam/doi_quang_cao.py, trung_tam/web/js/phong-quang-cao.js, trung_tam/web/js/phong-marketing.js, trung_tam/web/js/pmk-buoc.js, trung_tam/web/js/pmk-canh.js, trung_tam/web/js/luong-canh.js, loi/web/js/dv-tc.js, trung_tam/nv_ai_giao.py, trung_tam/nv_ai_tin.py, trung_tam/nv_ai_chuong.py, trung_tam/nv_ai_diem.py, trung_tam/nv_ai_phu_trach.py, trung_tam/nv_ai_nhan.py, trung_tam/web/js/trao-doi-ve.js
tiep: khach-tu-landing, lam-video-phong-media
---
Làm nội dung mà không có thứ tự thì hay viết trước, nghĩ sau. Màn này đặt mọi việc lên sáu bước, và chừa hai chỗ để người thật duyệt.

Cả ba phòng nằm trong nhóm **Phòng AI** của menu Quản trị, cùng với Phòng Công nghệ.

Ba phòng dùng cùng một cách xem như Phòng Công nghệ: dãy mũi tên ở trên cùng là thứ tự làm việc, bấm bước nào thì mở đúng bước đó.

## Xem cả luồng việc

:::hinh phong-marketing-va-media Toàn cảnh một phòng
buoc | Dãy mũi tên | Toàn cảnh và sáu bước, bấm để mở.
the | Thẻ con | Các màn nhỏ trong bước đang xem.
so | Hàng số | Đội đang làm gì, việc gì chờ bạn.
hinh | Hình luồng việc | Việc đang ở trạm nào, cổng nào.
:::

1. Mở phòng, màn đầu là [[Toàn cảnh]].
2. Nhìn hàng số: đội đang làm mấy việc, mấy việc chờ bạn duyệt, mấy việc bị dừng.
3. Nhìn hình: sáu trạm là sáu bước, hai khung vàng là hai cổng duyệt. Hạt sáng chạy tới đâu là đang có việc ở đó.
4. Bấm một trạm, một cổng hay một agent để xem và mở.
5. Đọc [[Việc cần làm trước]], bấm vào là tới đúng nơi xử lý.

### Chọn dự án để xem

Mở lên là số của [[Tất cả dự án]] cộng lại. Muốn xem riêng thì bấm ô đó ở đầu màn, tích một hay nhiều dự án rồi bấm [[Áp dụng]]. Đổi sang phòng khác, lựa chọn vẫn giữ. Ở Phòng Quảng cáo chọn được cả dự án bán hàng.

Đang xem nhiều dự án mà bấm [[Giao việc cho đội]] thì CRM hỏi giao vào dự án nào. Dự án nào chưa lấy được số thì có dòng vàng ghi rõ tên, số trên màn chưa gồm dự án đó.

### Đổi bối cảnh của hình

Bấm tên bối cảnh ở trên hình. Có bốn bối cảnh, số liệu như nhau. Máy nhớ bối cảnh bạn chọn và dùng chung cho cả ba phòng.

| Bối cảnh | Hợp để nhìn |
|---|---|
| [[Sàn làm việc]] | Cả phòng một lượt: sáu trạm, hai cổng, Leader ở phía sau |
| [[Dây chuyền nhà máy]] | Chỗ nghẽn: mỗi bước một máy, hồ sơ chồng cao cạnh agent nào là việc đang dồn ở đó |
| [[Đường lên đỉnh núi]] | Việc tới đâu: bước 1 ở chân núi, bước 6 ở đỉnh |
| [[Tuyến tàu điện]] | Ai làm ở bước nào: mỗi bước một ga, agent đứng trên sân ga |

Cảnh nào cũng vậy, cổng màu vàng là chỗ chờ bạn duyệt. Nút ở góc trên bên phải của hình mở hình ra toàn màn hình.

### Xem thử một việc đi qua phòng

Muốn hiểu phòng phối hợp ra sao, bấm [[Xem một việc đi qua phòng]]. Đó là việc mẫu, không giao việc thật.

Thẻ [[Đội]] bên cạnh cho xem đủ mọi agent, xếp theo bước.

## Làm từng bước

Mỗi bước đọc từ trái sang phải:

- [[Nhận vào]]: thứ phải có trước khi làm.
- [[Ai làm]]: các agent của bước. Bấm để giao việc.
- [[Trả ra]]: làm xong thì có gì, có phải qua cổng duyệt không, rồi sang bước nào.

Có chỗ kẹt ở bước đó thì hiện ở [[Làm ngay ở bước này]]. Nút [[Bước tiếp]] ở cuối màn đưa sang bước sau.

Vài bước có thêm thẻ con: [[Khách để lại tin]] và [[Bán CRM theo ngành]] ở Phòng Marketing, [[Camp từng dự án]] và [[Luật đã học]] ở Phòng Quảng cáo.

## Nạp đội vào dự án

Làm một lần cho mỗi dự án Dịch vụ. Chỉ Chủ hệ thống thấy màn này.

1. Mở Quản trị, nhóm **Phòng AI**, chọn phòng. Màn mở ra với mọi dự án, lọc lại được ở ô [[Tất cả dự án]]. Trong dự án, nút [[Các phòng AI]] ở màn Trợ lý chuyên môn cũng dẫn tới đây.
2. Thấy dòng [[Đội chưa được nạp vào]] dự án thì bấm link bên cạnh để sang Kho bối cảnh.
3. Bấm [[Nhập gói]], chọn tệp gói đội, xem danh sách rồi xác nhận.
4. Quay lại màn này, các gương mặt hết mờ là xong.

Nhập lại gói mới thì CRM cập nhật theo mã, không tạo trùng.

## Giao việc cho một agent

1. Bấm vào agent, đọc mục Nhận, Trả, Không làm. Mục [[Chất lượng]] cho biết bao nhiêu việc đạt ngay lần đầu, phải làm lại mấy lần; dưới 10 việc thì ghi Chưa đủ số.
2. Bấm [[Giao việc]], điền các ô rồi gửi.
3. Mỗi việc đều qua người làm, người kiểm chéo, bản chốt, rồi mới tới bạn duyệt.

Thợ ảnh, thợ báo cáo, thợ slide ở Phòng Media, thợ landing page ở Phòng Marketing. Giao việc cho họ thì hộp đặt mở ngay tại phòng, không phải sang dự án. Muốn xem mọi đơn thì bấm [[Đặt ấn phẩm]] hoặc thẻ [[Ấn phẩm]] ở Toàn cảnh. Thẻ [[Ấn phẩm]] xem từng dự án một: bấm dự án ở hàng nút có logo phía trên, số ở hàng bước cũng đổi theo, cách dùng ở [Xưởng ấn phẩm](quan-tri-marketing#xuong-an-pham).

Chưa gắn khóa AI thì vẫn làm được: chọn cách chép lệnh, dán sang Claude, dán kết quả về.

Agent chỉ soạn và soát. Đăng bài, gửi tin, bật quảng cáo, tạo ảnh hay clip tốn tiền đều do người bấm.

### Ba người đón khách ở bước 5 Phòng Marketing

| Ai | Làm gì | Bạn làm gì |
|---|---|---|
| Tiếp nhận khách | Ghi đúng nguồn, chỉ ra khách trùng, ô còn thiếu | Bấm gộp, hỏi khách ô còn thiếu |
| Chăm khách tiềm năng | Chấm điểm, xếp ai cần gọi trước | Gọi theo thứ tự |
| Soạn tin trả lời khách | Viết sẵn câu trả lời đúng giá, đúng chính sách | Đọc lại, sửa, rồi tự bấm gửi |

Không ai trong ba người này tự gửi tin cho khách. Gói đội nạp từ trước chưa có Tiếp nhận khách và Soạn tin: màn ghi còn thiếu vai thì nhập lại gói mới.

## Phòng Quảng cáo: tiền đang lãi hay lỗ

Đội 13 agent lo từ chọn hàng, lên kế hoạch, làm mẫu, soát, trực số tới tính lãi thật. Đội học từ dự án đang chạy quảng cáo nhiều nhất của công ty.

1. Ở [[Toàn cảnh]], xem [[Việc cần làm trước]]: camp nên tắt, camp đáng tăng, dự án đang dưới hòa vốn. Bấm vào là tới đúng màn.
2. Mở bước 5, thẻ [[Camp từng dự án]]: tiền chi, tiền bán, số đơn, ROAS so với mức hòa vốn trong 7 ngày, tính tới ngày cuối đã có tiền chi. Thiếu ngày thì thẻ ghi rõ thiếu mấy ngày và không nói lãi hay lỗ.
3. Dự án có màn Tăng, tắt, lên camp thì hiện thêm số camp nên tắt, nên tăng. Số này bằng đúng màn Tăng, tắt, lên camp, trừ camp bạn đã đánh dấu Đã làm.
4. Bước 6, thẻ [[Luật đã học]] có mười điều cả đội theo, rút từ quảng cáo đã chạy thật. Mỗi luật có một agent giữ.

Số quảng cáo đã cũ thì màn chỉ nhắc lấy số mới, không khuyên tắt hay tăng. Dự án chưa nhập chi quảng cáo được ghi ở dòng Chưa có số.

Phòng này chỉ xem. Bật, tắt, đổi tiền vẫn do người làm ở dự án.

## Biết ngành nào ra khách

1. Ở Phòng Marketing, mở bước 6, thẻ [[Bán CRM theo ngành]], bấm mã của ngành để chép.
2. Dán vào cuối link landing, sau dấu ? hoặc dấu &.
3. Đăng link đó. Khách vào từ link và để lại tin sẽ được đếm đúng ngành.

Khách vào từ link không có mã vẫn nằm ở Khách từ landing, chỉ không tính vào ngành nào.

## Số chưa có thì ghi chưa có

Dự án đang tắt hay chưa trả lời thì màn ghi [[Chưa có số]], không thay bằng 0.

:::do
Không còn khách mới nào quá một ngày chưa liên hệ, và hai cổng duyệt không để việc qua đêm.
:::

## Nhóm chat của ba phòng

CRM tự lập ba nhóm: HPG - Phòng Marketing, HPG - Phòng Media, HPG - Phòng Quảng cáo. Chủ dự án làm trưởng nhóm, đủ nhân sự AI của phòng ở trong, mỗi người có tên riêng kèm vai. Muốn thêm người thì mở nhóm rồi thêm như nhóm thường.

- Từ 7:30 đến 21:00 các ngày làm việc, cứ 10 phút phòng xem số một lần. Chỗ nào có số đang kẹt thì Leader nhắc người phụ trách, nêu dự án, số đo, giờ đo và gợi ý cách làm của một nhân sự AI. Mỗi lượt nhắc tối đa hai việc.
- Người được nhắc bấm [[Tôi nhận]] ngay ở tin. Bấm rồi tin mới ghi ai nhận lúc mấy giờ, trước đó tin ghi Chưa ai nhận. Không làm được thì bấm [[Không nhận]] và ghi lý do, Chủ hệ thống nhận lý do đó ngay. Đã nhận mà không làm tiếp được thì bấm [[Trả lại việc]] và ghi lý do.
- Chủ hệ thống đổi người phụ trách lúc nào cũng được, kể cả khi đã có người nhận. Trong khoảng 10 phút việc sang người mới, tin ghi chuyển từ ai, người cũ có chuông báo. Người phụ trách bị khóa tài khoản, nghỉ việc hoặc không còn vào được dự án thì việc cũng rời người đó.
- Quá 2 giờ làm việc chưa ai nhận thì Chủ hệ thống có chuông, mỗi lần giao một chuông. Nhiều việc quá giờ cùng lúc thì chung một chuông.
- Chưa chọn người phụ trách thì mỗi ngày nhóm chỉ có một tin đếm số việc. Dự án nào cả nhóm đều vào được thì tin ghi tên, các dự án khác chỉ ghi chung số việc. Nút [[Chọn người]] chỉ Chủ hệ thống thấy.
- Số đổi thì số và giờ đo sửa ngay ở tin đang mở, không nhắn thêm. Tăng từ gấp đôi trở lên mới có một tin trong chủ đề, mỗi việc tối đa một tin một ngày. Nhóm đã nhiều tin trong ngày thì việc mới gửi riêng cho người phụ trách. Đo hai lượt liền đều về 0 thì tin đó ghi Đã hết kẹt, số từ mấy về 0, lúc mấy giờ.
- Sáng, đầu giờ chiều và sau 17:30 có tin điểm việc: đã nhận, chưa ai nhận, hết kẹt. Không có chỗ nào kẹt, Chủ nhật, ngày lễ thì không nhắn.
- Người phụ trách không ở trong nhóm thì nhận tin riêng và chuông. Trong nhóm có người không vào được một dự án thì tin nhóm chỉ ghi là việc ở dự án khác, không nêu tên và số. Người phụ trách xem chi tiết ở tin riêng, bấm [[Mở tin riêng]].
- Việc hết kẹt rồi kẹt lại trong ngày thì vẫn là việc cũ: đã nhận thì không phải nhận lại, không có chuông mới. Sang ngày khác mới tính là lần giao mới.

Chọn người phụ trách ở Phòng Công nghệ, thẻ Báo cáo đội AI, khối Người phụ trách. Chỉ Chủ hệ thống chọn được.

Chú ý: nhân sự AI chỉ báo và gợi ý, người làm là người phụ trách. Nhân sự AI không tự duyệt, không đăng bài, không đổi tiền quảng cáo. Dự án không trả lời, hoặc số quảng cáo đã cũ, thì phòng giữ nguyên việc, không báo là đã hết kẹt. Muốn tắt một phòng thì mời Leader của phòng đó ra khỏi nhóm.
