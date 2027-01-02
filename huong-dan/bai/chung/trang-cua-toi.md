---
ten: Trang của tôi và bảng vinh danh
hoi: Mở CRM lên thì nhìn vào đâu để biết hôm nay mình cần làm gì, đang đứng ở đâu?
tom: Đăng nhập xong là thấy số của mình hôm nay, việc được giao, công trong tháng và ai đang dẫn đầu công ty. Bấm tên dự án ở đầu trang để vào làm.
ai: moi_nguoi
man: trang-toi
tep: trung_tam/web/js/trang-toi.js, trung_tam/web/js/vinh-danh.js, trung_tam/web/js/cai-dat-trang-toi.js, trung_tam/web/js/tin-tuc.js, trung_tam/web/js/cai-dat-tin-tuc.js, trung_tam/web/js/loi-khen.js, trung_tam/web/js/trao-doi-lenh.js, trung_tam/web/js/hoi-tham.js, trung_tam/web/js/nguoi-moi.js, trung_tam/trang_toi.py, trung_tam/vinh_danh.py, trung_tam/cham_ngon.py, trung_tam/tin_tuc.py, trung_tam/tin_nguon.py, trung_tam/tin_bao.py, trung_tam/api_tin_bao.py, trung_tam/tin_thich.py, trung_tam/tai_ngoai.py, trung_tam/web/js/cai-dat-tin-bao.js, trung_tam/loi_khen.py, trung_tam/hoi_tham.py, trung_tam/nguoi_moi.py, loi/crm/thanh_tich.py, trung_tam/web/js/yc-nv.js
tiep: mot-ngay-voi-crm, viec-duoc-giao, cong-luong-cua-toi
---
Đầu ngày mở từng màn để xem đơn, xem việc, xem công thì mất chừng mười phút. Trang của tôi đặt cả ba cạnh nhau, và là màn đầu tiên sau khi đăng nhập.

## Đọc trang này trong nửa phút

:::hinh tto-dau Nửa trên của Trang của tôi
cau | Câu của ngày | Mỗi ngày một câu, mỗi người một câu khác nhau. Nút tròn ở góc phải đổi sang câu khác.
vao | Nút vào dự án | Bấm là vào thẳng dự án đó để làm việc.
ky | [[Hôm nay]] | Đổi sang 7 ngày hoặc tháng này, các ô số đổi theo.
so | Số của bạn | Doanh số, đơn, khách mới, khách cần gọi, việc quá hạn.
viec | [[Việc được giao]] | Việc sắp tới hạn đứng trước. Bấm vào việc để mở và báo xong.
cong | [[Công tháng này]] | Công hưởng lương trên công chuẩn của tháng, gồm ngày lễ và phép đã duyệt. Vào làm giữa tháng thì công chuẩn đếm từ ngày vào làm. Bằng số ở Bảng công.
:::

Trong thẻ Việc được giao có dòng [[Việc chính hôm nay, chỗ đang vướng]]. Bấm vào để chọn việc dồn sức trong ngày và báo chỗ cần người gỡ, xem [Nhận và báo xong việc được giao](viec-duoc-giao).

Thấy chỗ nào khó dùng thì mở [[Sổ yêu cầu]] ngay dưới Trang của tôi để [góp ý, báo lỗi](gop-y-phan-mem).

Ô [[Khách mới]] đếm khách được thêm trong kỳ đang xem, không phải tổng khách bạn đang giữ. Thẻ Việc được giao chỉ tính trễ với việc chưa nộp. Việc đã nộp thì ghi Chờ duyệt.

Ô [[Việc khách quá hạn]] có số đỏ thì làm trước việc khác: khách đã chờ từ hôm trước.

:::quan-ly
Chủ hệ thống, Giám đốc, Kế toán thấy số của công ty. Ai cũng có số bán hàng riêng thì có thêm nút [[Của tôi]] để đổi qua lại. Giám đốc và Kế toán chỉ thấy dự án mình tham gia.
:::

Công ty bật Trợ lý thì cạnh các nút chọn ngày có thêm nút [[Hỏi cách dùng]]. Gõ câu hỏi là ra bài hướng dẫn, xem [Trợ lý Văn phòng](tro-ly-van-phong).

## Tin tức ngoài giờ

Công ty bật phần này thì ngoài giờ làm, trang có thêm khối [[Tin tức ngoài giờ]]: tin trong nước từ các báo chính thống, có ảnh, tóm tắt ngắn, tên báo và giờ đăng. Vào ca thì khối tự ẩn. Nghỉ trưa, tan ca, ngày nghỉ theo lịch ca của bạn thì hiện lại.

- Bấm một tin để đọc tóm tắt ngay trong CRM. Câu đầu được tô nổi, các câu sau tách thành từng ý. Báo cho tóm tắt ngắn thì chỉ có một hai câu.
- Đang đọc thì bấm [[Bài trước]], [[Bài sau]], hoặc phím mũi tên trái, phải trên máy tính.
- Thích chủ đề của bài đang đọc thì bấm [[Lưu chủ đề]]. Tin cùng chủ đề sẽ được đưa lên trước. Bấm lại là bỏ lưu.
- Bấm [[Chọn chủ đề, báo]] để chọn thứ bạn thích, rồi [[Lưu lựa chọn]]. Từ lần sau, tin chỉ lấy theo lựa chọn đó.
- Tin về tai nạn, vụ án và chuyện buồn đã được lọc bớt theo danh sách từ của công ty.

:::quan-ly
Chủ hệ thống bật ở Cài đặt hệ thống, mục [[Trang của tôi]], khung [[Tin tức ngoài giờ]]. Ban đầu phần này tắt. Cũng ở đó sửa được [[Từ dùng để lọc tin]], xem báo nào đang lấy được tin và tin nào vừa bị lọc vì từ gì. Thấy một tin chưa hợp thì thêm từ của tin đó rồi bấm [[Lưu từ lọc]], tin đang có được lọc lại ngay.

Muốn lấy tin từ trang khác thì bấm [[Thêm báo]]:

1. Nhập tên báo và tên miền, ví dụ tenbao.vn.
2. Dán link RSS, chọn chủ đề, rồi bấm [[Lấy thử]]. Lấy được thì hiện vài tin mới nhất và số tin bị lọc. Chưa được thì có câu nói rõ vì sao.
3. Không biết link RSS thì dán link trang chủ rồi bấm [[Lấy thử]], CRM tìm giúp các link RSS trên trang đó.
4. Một báo có nhiều chuyên mục thì bấm [[Thêm link RSS]], mỗi link một chủ đề.

Tắt công tắc để tạm ngừng một báo, bấm Bỏ để xóa hẳn báo đã thêm. Báo có sẵn chỉ tắt được. Ai đã tự chọn báo thì phải tự chọn thêm báo mới ở [[Chọn chủ đề, báo]].
:::

## Khen đồng nghiệp

Thấy ai làm tốt, mở bảng lệnh của tin nhắn họ viết trong Chat nội bộ, hoặc phiếu việc họ đã xong, bấm [[Khen]]. Chọn một giá trị công ty rồi viết một câu nói rõ người đó đã làm việc gì. Người được khen đọc ở mục [[Lời khen bạn nhận]] trên Trang của tôi.

Mỗi người có {{trung_tam/loi_khen.py:MOI_NGAY}} lời khen một ngày. Không tự khen mình, không quy ra tiền, không xếp hạng.

:::luu-y
Công ty chọn đăng vào nhóm chat chung thì cả nhóm đọc được câu bạn viết. CRM không kèm nội dung tin hay việc gốc, nên bạn cũng đừng chép chuyện riêng vào câu khen.
:::

:::quan-ly
Ban đầu phần này tắt. Chủ hệ thống bật bằng cách nhập 4 hoặc 5 giá trị công ty ở Cài đặt hệ thống, mục [[Trang của tôi]], rồi bấm [[Lưu lời khen]]. Chưa nhập thì không ai thấy nút Khen. Xóa trống hết rồi lưu là tắt.
:::

## Bạn mới vào làm

CRM không tự bắt đầu cho ai. Quản lý bấm bắt đầu cho từng người thì đầu trang của người đó có tấm [[30 ngày đầu của bạn]], chia bốn mốc: ngày 1, 7, 14, 30.

1. Gặp người đi kèm ghi trên tấm. Vướng gì hỏi người này trước. Người đó đã nghỉ việc thì nhờ quản lý chọn người khác.
2. Bấm [[Đọc bài]] để đọc bài theo vị trí của bạn, đọc xong thì đánh dấu. Dòng nào chưa có nút này là bạn chưa được mở màn của bài đó, nhờ quản lý mở quyền.
3. Làm xong việc nhỏ đầu tiên quản lý giao. Việc được duyệt thì mục này tự xong.
4. Từ ngày 30, bấm [[Viết]] để ghi một điều nên sửa ở công ty. Ai đọc được ghi ngay dưới ô nhập.

## Bảng vinh danh tính thế nào

Chọn [[Tuần này]], [[Tháng này]] hoặc [[Tháng trước]]. Mỗi mục lên bảng tối đa {{trung_tam/vinh_danh.py:DAU}} người. Hạng 1 nhận huy hiệu [[Kim cương]], hạng 2 [[Vàng]], hạng 3 [[Bạc]], hạng 4 và 5 [[Đồng]].

:::hinh tto-vinh-danh Bảng vinh danh ở nửa dưới của Trang của tôi
ky | Kỳ đang xem | Tuần này, tháng này hoặc tháng trước.
nhat | Người đứng đầu | Mang huy hiệu Kim cương. Bạn không có quyền xem số tiền của người đó thì chỉ thấy chữ Hạng 1.
hang | Hạng 4 và 5 | Đứng cạnh ba người đầu.
mat | Các mục còn lại | Mỗi mục có luật xếp hạng ghi ở cuối thẻ.
:::

| Mục | Ai đứng đầu | Cần ít nhất |
|---|---|---|
| [[Ngôi sao doanh số]] | Tổng doanh số ở mọi dự án cao nhất | Có đơn trong kỳ |
| [[Quảng cáo tối ưu]] | Tiền quảng cáo trên doanh thu thấp nhất | 1 triệu tiền quảng cáo và {{trung_tam/vinh_danh.py:IT_DON}} đơn |
| [[Chuyên cần]] | Nhiều công nhất trong số người không vắng, không đi muộn, không ngày nào thiếu giờ vào, giờ ra | Có chấm công |
| [[Phản hồi nhanh]] | Khách nhắn tin phải chờ ít nhất | {{trung_tam/vinh_danh.py:IT_LUOT}} lượt trả lời |
| [[Hiệu suất công việc]] | Tỷ lệ việc xong đúng hẹn cao nhất | {{trung_tam/vinh_danh.py:IT_VIEC}} việc tới hạn |

Doanh số của cấp quản lý không xếp ở mục Ngôi sao doanh số. Phản hồi nhanh chỉ tính khách nhắn từ 8 giờ tới 22 giờ, nên khách nhắn lúc nửa đêm không làm bạn bị tính chậm. Số công ở mục Chuyên cần lấy từ Bảng công, tháng đã chốt thì theo bản chốt. Hiệu suất công việc tính theo ngày bạn nộp, quản lý duyệt muộn không làm bạn bị tính trễ. Mục này đếm việc người khác giao cho bạn và việc chăm khách ở các dự án, không đếm việc bạn tự giao cho mình. Riêng tháng 12/2026 còn đếm cả việc tự giao. Chưa vào năm người đầu thì cuối mục có dòng ghi bạn đang hạng mấy.

:::luu-y
Có dự án chưa trả lời thì đầu bảng ghi rõ xếp hạng chưa gồm phần đó. Mở lại sau vài phút để xem đủ. Ai cũng thấy tên và thứ hạng. Số tiền chỉ hiện với chính người đó, Chủ hệ thống, và người cùng làm ở các dự án đã tạo ra số tiền ấy.
:::

## Hỏi thăm hằng tháng

Công ty bật phần này và có đợt đang mở thì đầu trang có dải [[Hỏi thăm]]. Bấm [[Trả lời]], chọn mức 1 tới 5 cho ba câu, viết góp ý nếu muốn rồi bấm [[Gửi]]. Mỗi đợt mở {{trung_tam/hoi_tham.py:MO_NGAY}} ngày, mỗi người gửi một lần.

CRM không ghi ai trả lời thế nào. Kết quả chỉ hiện sau khi đợt đóng và khi có từ {{trung_tam/hoi_tham.py:NGUONG}} người trả lời, ít hơn thì mọi phiếu bị xóa. Phiếu gom đủ {{trung_tam/hoi_tham.py:NGUONG}} người mới lưu, nên nếu thấy lời mời hiện lại sau khi đã gửi thì nhờ bạn gửi lần nữa.

:::luu-y
Lãnh đạo đọc góp ý nguyên văn. Đừng ghi tên mình hay chuyện chỉ mình bạn biết.
:::

:::quan-ly
Ban đầu phần này tắt. Chủ hệ thống bật ở Cài đặt hệ thống, mục [[Trang của tôi]], dòng [[Hỏi thăm hằng tháng]], nút [[Bật]]. Bật rồi cũng chưa hỏi ai: Chủ hệ thống hoặc Giám đốc phải tự mở từng đợt. Hai vai trò này đọc kết quả, rồi đăng một việc sẽ đổi trong {{trung_tam/hoi_tham.py:HAN_VIEC}} ngày để mọi người cùng thấy. Chưa đăng thì không mở được đợt sau.
:::

## Chỗ ghi Chưa có số là gì

CRM chỉ hiện số thật. Chỗ nào chưa lấy được số thì ghi [[Chưa có số]], không hiện 0 và không hiện số ví dụ. Trong biểu đồ 7 ngày, ngày chưa có số không tính vào trung bình. Số công ty mà còn thiếu dự án thì vẫn hiện phần đã có, bằng số ở màn Tổng quan. Đầu trang ghi tên dự án thiếu và giờ lấy số gần nhất, và không so tăng giảm với kỳ trước. Ngày chưa đủ số cũng không tính vào trung bình 7 ngày. Dự án đã tắt thì ghi đã tắt. Khách mẫu, đơn mẫu để tập dùng cũng không tính vào đây.

:::quan-ly
Chủ hệ thống sửa câu của ngày ở Cài đặt hệ thống, mục [[Trang của tôi]]: bấm từng chủ đề để thêm hoặc sửa câu cho hợp với công ty.
:::
