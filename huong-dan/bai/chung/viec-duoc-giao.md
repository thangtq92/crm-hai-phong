---
ten: Nhận và báo xong việc được giao
hoi: Hôm nay sếp giao gì, việc nào phải làm trước?
tom: Mở Việc của tôi. Nhận việc trong 30 phút, làm việc ưu tiên trước, xong thì gửi kèm kết quả.
ai: moi_nguoi
man: muc-tieu
tep: trung_tam/viec_dv.py, trung_tam/giao_viec.py, trung_tam/viec_nhac.py, trung_tam/viec_chat.py, trung_tam/web/js/giao-viec.js, trung_tam/viec_them.py, trung_tam/web/js/viec-phieu.js, trung_tam/web/js/viec-chung.js, trung_tam/web/js/muc-tieu.js, trung_tam/viec_nguoi.py, trung_tam/viec_phan_hoi.py, trung_tam/web/js/mt-chi-tiet.js, trung_tam/web/js/mt-ra.js, trung_tam/viec_ngay.py, trung_tam/web/js/viec-ngay.js, trung_tam/tra_loi_tin.py, loi/web/js/chuong.js, loi/web/js/chuong-viec.js, trung_tam/web/js/viec-ket.js
tiep: mot-ngay-voi-crm, thong-bao
---
Việc giao miệng thì dễ quên, nhắn trong nhóm chat thì trôi. Trong CRM, việc được giao nằm một chỗ, có hạn và ghi rõ thế nào là xong.

Mở màn Mục tiêu và việc ở trang làm việc chung. Đang ở trong một dự án thì bấm vào tên mình, chọn Việc của tôi, mục tiêu.

:::hinh gv-toi Việc của tôi trên điện thoại
uu | [[Ưu tiên tuần này]] | Làm nhóm này trước, nhiều nhất {{trung_tam/giao_viec.py:UU_TIEN}} việc.
han | Hạn | Chữ đỏ là đã trễ.
gui | [[Gửi duyệt]] | Xong thì bấm, gửi kèm kết quả.
them | [[Thêm việc của tôi]] | Tự đề xuất một việc. Quản lý trực tiếp sẽ duyệt.
:::

Màn bày tối đa 100 việc đang mở. Còn nhiều hơn thì cuối danh sách có nút mở Bảng việc để xem đủ.

## Từ lúc nhận tới lúc xong

1. Có việc mới thì chuông báo. Bấm [[Xem việc]], đọc phần Xong khi, rồi bấm [[Nhận việc]]. Chưa rõ thì viết bình luận hỏi lại.
2. Làm xong, bấm [[Gửi duyệt]]. Phải ghi một dòng kết quả, hoặc gửi ảnh, link kết quả. Việc không cần duyệt thì nút là [[Đã xong]].
3. Bị trả lại thì lý do hiện ngay trên việc. Sửa rồi gửi lại.

### Phản hồi trong 30 phút

Việc mới giao phải được phản hồi trong 30 phút giờ làm. Nhận việc hay hỏi lại đều tính là phản hồi. Còn 10 phút CRM nhắc một lần. Người giao đã nghỉ thì câu hỏi lại tới người duyệt thay. Quá hạn thì ghi một lần chậm, quản lý xem được. Được giao từ ba việc của dự án trong một lượt thì chỉ có một chuông chung và không tính hạn phản hồi từng việc.

Bận họp, đi gặp khách nên không kịp thì báo quản lý, họ bỏ lần chậm đó được. Tháng này có lần chậm thì đầu màn hiện một dòng nhắc. Xem từng lần ở tab [[Phản hồi việc]].

Mỗi sáng ngày làm việc, CRM gộp việc trễ, việc tới hạn hôm nay và ngày mai vào một tin chuông.

:::luu-y
Thấy không kịp hạn thì xin sớm. Bấm [[Xem việc]] ở tin báo việc trên chuông, chọn [[Xin lùi hạn]], chọn ngày mới và ghi lý do. Người duyệt việc đồng ý thì hạn mới đổi, bạn không tự đổi được. Việc từ kế hoạch của dự án thì không có nút này, bấm [[Hỏi lại]] để nhờ đổi hạn ở hạng mục.
:::

## Việc chính trong ngày và chỗ đang vướng

Tab [[Hôm nay]] mất chừng hai phút mỗi ngày.

1. Đầu ca, đánh dấu một tới ba việc sẽ dồn sức, bấm [[Chọn làm việc chính]].
2. Cuối ca, việc đã báo xong tự hiện sẵn. Đang vướng gì thì ghi vào ô, chọn người gỡ được, rồi bấm [[Khép ngày]]. Không vướng thì để trống. Mỗi ngày báo tối đa {{trung_tam/viec_ngay.py:VUONG}} chỗ vướng.

Chỗ vướng thành một phiếu việc cho người gỡ, quản lý của bạn cũng được báo. Một trong hai người phải trả lời trong một ngày làm việc, quá hạn thì CRM nhắc họ. Có người chờ bạn gỡ thì tab này hiện khối [[Chờ bạn trả lời]], bấm [[Trả lời]] để viết cách gỡ. Người gỡ báo xong thì bạn duyệt phiếu, tức là xác nhận đã làm tiếp được.

Phần này không bắt buộc, không dùng để chấm công, tính lương hay tính thưởng. Bạn, quản lý của bạn, Giám đốc và Chủ hệ thống xem được, riêng chỗ vướng thì người gỡ cũng thấy.

## Mở phiếu để xem chi tiết

Bấm vào tên việc để mở phiếu. Trên máy tính có nút xem toàn màn hình ở góc trên.

:::hinh gv-phieu Phiếu một việc
tien | Thanh tiến độ | Tính theo việc cần làm và việc con đã xong.
nguoi | Người trong việc | Ai phụ trách chính, ai giao, ai phối hợp.
tep | Ảnh, link đính kèm | Người phụ trách và người phối hợp gửi thêm được.
con | Việc con | Bấm để mở phiếu của việc con.
tab | Ba tab | Bình luận để hỏi, báo tiến độ. Việc cần làm để tích từng dòng. Lịch sử để xem ai làm gì lúc nào.
:::

Công ty bật lời khen thì phiếu đã xong có nút [[Khen]] để khen người làm, xem [Trang của tôi](trang-cua-toi).

Việc bạn chỉ phối hợp nằm ở mục [[Việc tôi phối hợp]]. Bạn tích việc cần làm và gửi tệp được, còn báo xong là phần của người phụ trách chính.

Việc có việc con thì phải đợi các việc con xong hết mới gửi duyệt được.

## Việc giao trong Chat nội bộ

Việc ai đó giao cho bạn trong nhóm chat hay nhắn riêng cũng hiện ở đây, mục [[Giao trong chat]], việc gần hạn đứng trước. Mỗi việc ghi rõ ai giao, ở nhóm nào.

- Làm xong thì bấm [[Đã xong]] ngay tại đây và ghi kết quả, không cần quay lại nhóm. Loại việc này không phải chờ duyệt.
- Chưa rõ thì bấm [[Mở chat]], CRM đưa tới đúng tin giao việc để hỏi lại.
- Đã rời nhóm thì việc vẫn ở đây, nhưng bạn không đọc được lời sửa và bình luận viết sau lúc rời. Nếu bạn chỉ phối hợp thì mô tả, việc cần làm cũng không hiện nữa. Làm xong thì báo người giao đánh dấu giúp.

Gói phần mềm chỉ có Chat, chưa có phần Mục tiêu và giao việc, thì vẫn mở phiếu từ chat, nhận việc, báo xong và duyệt được. Phiếu không có nút [[Sửa]], [[Thêm việc con]], Chia sẻ.

Bạn là trưởng nhóm mà thấy mục [[Việc nhóm không còn ai theo]]: người giao và người nhận đều đã rời nhóm. Bấm [[Giao lại]] để chọn người trong nhóm, hoặc [[Đóng việc]] và ghi lý do. Đóng thì thôi nhắc hạn, không tính là đã làm xong.

## Việc từ kế hoạch của dự án

Bạn được gán vào một hạng mục của dự án dịch vụ thì hạng mục đó tự hiện thành một việc, có ghi tên dự án. Nhận việc và gửi duyệt ngay trên phiếu như việc thường. Bấm [[Mở hạng mục]] để xem đủ nội dung và lịch sử.

Tên việc, người làm và hạn đi theo kế hoạch của dự án nên không sửa trên phiếu. Cần thêm ngày thì nhắn người lập kế hoạch. Hạn mới là ngày bạn phải nộp và CRM nhắc theo ngày đó. Còn đúng hạn hay không, từ tháng 01/2027 tính theo hạn đặt lúc đầu.

## Mục tiêu và con số mình đứng tên

Mục [[Mục tiêu của tôi]] cho biết bạn đang chịu trách nhiệm con số nào, con số đó góp vào mục tiêu nào lớn hơn, và mỗi ngày còn cần bao nhiêu.

- Kết quả nhập tay thì bấm [[Nhập số]]. Ghi tổng từ đầu kỳ tới nay, không phải số của riêng tuần này.
- Có nút Rà mục tiêu nghĩa là tuần này bạn chưa gửi phiếu rà. Bấm vào, chọn mức tự tin, ghi chỗ đang vướng và việc tuần tới. Hạn là 12 giờ trưa thứ Sáu.
- Bấm tên mục tiêu để xem chi tiết: đang nhanh hay chậm, chậm ở đâu.

Cách đặt và chia mục tiêu xem bài [Giao việc theo mục tiêu](giao-viec-theo-muc-tieu).

Việc gọi, nhắn khách hằng ngày không nằm ở đây. Vẫn làm ở màn Việc hôm nay của từng dự án, xem [Một ngày với CRM](mot-ngay-voi-crm).
