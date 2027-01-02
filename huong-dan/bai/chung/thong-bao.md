---
ten: Nhận, gửi thông báo và giao việc nhanh
hoi: Làm sao để không sót việc gấp, và biết ai đã xem, ai đã làm xong?
tom: Chuông xếp việc gấp lên đầu, bấm Xem việc là đọc đủ rồi nhận hoặc báo xong ngay tại đó. Người gửi xem được ai chưa xem, ai đang làm, ai trễ hạn.
ai: moi_nguoi
man: thong-bao, gui-tb
tep: trung_tam/web/js/trao-doi-soan.js, trung_tam/web/js/thong-bao.js, trung_tam/web/js/gui-tin.js, trung_tam/web/js/theo-doi-tin.js, loi/web/js/chuong.js, loi/web/js/chuong-viec.js, loi/web/js/bao-may.js, trung_tam/day_may.py, trung_tam/thong_bao.py, trung_tam/ban_len.py, trung_tam/gio_nghi.py, trung_tam/web/js/cai-dat-ht.js, trung_tam/gui_tin.py, trung_tam/tra_loi_tin.py, trung_tam/theo_doi_tin.py
tiep: mot-ngay-voi-crm, cai-dat-he-thong
---
Đơn giao lỗi mà chiều mới biết thì khách đã đổi ý. Tin họp nhắn trong nhóm chat thì trôi mất, không rõ ai đã xem. Chuông của CRM gom mọi việc cần biết về một chỗ và xếp việc gấp lên trên.

## Đọc chuông trên điện thoại

Số trên chuông là số tin chưa đọc. Chuông nền đỏ là đang có việc gấp. Chạm vào chuông để mở.

:::hinh ht-thong-bao-dt Chuông trên điện thoại
chuong | Chuông | Ở góc trên, màn nào cũng có.
gap | Nhóm Gấp | Làm trước. Sau đó tới Cần làm, cuối cùng là Để biết.
mo | Tiêu đề hoặc nút trong tin | Chạm là tới đúng đơn, đúng việc.
tat | [[Xem tất cả, cách nhận]] | Mở danh sách đầy đủ và chọn loại tin muốn nhận.
:::

Tin chưa đọc đứng trên, xếp theo mức gấp. Mỗi mức một màu nền: đỏ là gấp, vàng là cần làm, xanh là để biết. Tin đã đọc nằm dưới, gom theo ngày.

Chỉ cần biết, chưa phải làm gì thì bấm [[Đã đọc]] ngay trên tin: tin xuống dưới, số trên chuông giảm, bạn vẫn ở nguyên màn đang làm.

Nhiều tin quá thì bấm [[Cần làm]] ở đầu khung. Lúc đó chỉ còn việc gấp và việc cần làm mà bạn chưa đọc.

Có việc mới được giao, việc sắp tới hạn, việc được duyệt hay bị trả lại cũng báo ở đây, xem [Nhận và báo xong việc được giao](viec-duoc-giao).

Công ty bật Trợ lý thì giữa chiều có thêm một tin gộp các việc bạn còn dở, xem [Trợ lý Văn phòng](tro-ly-van-phong).

Trên máy tính, trong dự án thì chuông nằm ở đầu menu bên trái. Ở Trung tâm thì là nút [[Thông báo]] ở góc trên bên phải.

## Xử lý ngay trên chuông

Tin về việc được giao chỉ có một nút chính là [[Xem việc]]. Bấm vào thì khung việc mở ngay tại chỗ: nội dung, thế nào là xong, hạn, ai giao. Đọc rồi mới bấm tiếp ở dưới khung.

:::hinh ht-xem-viec Khung mở ra khi bấm Xem việc
tt | Trạng thái, hạn | Chữ đỏ là đã trễ.
xong | [[Xong khi]] | Đọc kỹ dòng này trước khi nhận.
nhan | [[Nhận việc]] | Báo người giao là bạn bắt đầu làm.
hoi | [[Hỏi lại]] | Còn chưa rõ thì hỏi trước.
lui | [[Xin lùi hạn]] | Thấy không kịp thì xin sớm.
mo | [[Mở phiếu việc]] | Xem ảnh, link, việc con và lịch sử.
:::

| Nút trong khung việc | Dùng khi |
|---|---|
| [[Nhận việc]] | Bạn đã rõ việc và bắt đầu làm |
| [[Báo xong]] hoặc [[Gửi duyệt]] | Đã đạt điều ghi ở "Xong khi". Ghi kết quả, hoặc gửi ảnh, link kết quả |
| [[Hỏi lại]] | Chưa rõ việc. Câu hỏi tới thẳng người giao, họ trả lời ngay trên chuông |
| [[Xin lùi hạn]] | Không kịp. Chọn ngày mới, ghi lý do. Người giao đồng ý thì hạn mới đổi. Việc con không lùi quá hạn việc cha được |
| [[Duyệt]], [[Trả lại]] | Dành cho người giao, khi nhân viên báo xong |

Nhận việc xong thì khung vẫn mở, việc chuyển sang Đang làm. Ai hỏi lại bạn thì nút [[Trả lời]] có ngay trên tin. Câu hỏi và câu trả lời viết dài được, bấm [[Chèn icon]] để thêm biểu tượng.

Việc mới giao phải được phản hồi trong 30 phút giờ làm. Nhận việc hoặc hỏi lại đều được. Xem [Nhận và báo xong việc được giao](viec-duoc-giao).

Số tin chưa đọc hiện cả trên tên thẻ trình duyệt, đang ở thẻ khác vẫn thấy.

## Nghe tiếng ting ting, thấy tin ngay trên màn hình

Đang mở CRM mà có tin mới thì máy kêu ting ting và một thẻ báo hiện ở góc trên. Tin gấp nằm lại tới khi bạn bấm.

Tin cập nhật phần mềm có tiếng riêng: ba nốt trầm, chậm, đi xuống. Nghe tiếng đó thì biết CRM có bản mới, không phải khách hay việc gấp. Bấm [[Nghe tiếng thường]], [[Nghe tiếng cập nhật]] ở Cách nhận để nghe thử. Khi đã đóng CRM thì tiếng do điện thoại, máy tính quyết định nên vẫn giống nhau.

| Bấm trên thẻ báo | Kết quả |
|---|---|
| Tiêu đề tin, hoặc nút đầu tiên | Mở đúng đơn, đúng việc, đúng cuộc chat. Tin tự thành đã đọc |
| [[Đã đọc]] | Đóng thẻ, tính là đã đọc, không chuyển màn |
| [[Để sau]] | Đóng thẻ, tin vẫn chưa đọc và còn trên chuông |

Tin công ty cần xác nhận không có [[Đã đọc]] trên thẻ. Bấm tiêu đề để đọc đủ rồi xác nhận trong chuông. Thẻ báo của Chat nội bộ thì bấm tiêu đề hoặc [[Trả lời]] để mở cuộc chat.

Muốn thấy tin cả khi đang ở phần mềm khác hoặc đã đóng CRM thì bật một lần trên từng máy, cả máy tính lẫn điện thoại.

1. Mở Thông báo của tôi, chọn [[Cách nhận]].
2. Bật [[Hiện lên màn hình]]. Trình duyệt hỏi thì chọn Cho phép.
3. Bấm [[Báo thử]], khóa màn hình hoặc sang cửa sổ khác. Năm giây sau tin thử hiện ra là được.

:::hinh ht-cach-nhan Chọn cách máy này báo tin
tieng | [[Kêu ting ting trên máy này]] | Tắt khi đang họp hoặc ngồi chung phòng cần yên lặng.
ra | [[Hiện lên màn hình]] | Mỗi máy bật một lần. Chỉ tin cần làm và tin gấp mới hiện, tin để biết nằm ở chuông.
thu | [[Báo thử]] | Kiểm tra máy đã nhận được chưa.
may | [[Máy đang đăng nhập]] | Xem tài khoản của bạn đang mở ở đâu.
:::

Trên iPhone phải làm thêm một bước trước: mở CRM bằng Safari, bấm nút Chia sẻ, chọn Thêm vào Màn hình chính, rồi mở CRM từ biểu tượng đó và bật như trên.

:::luu-y
Bật rồi mà không thấy tin thì xem máy có đang ở chế độ Không làm phiền, hoặc trình duyệt đang bị tắt thông báo trong cài đặt của máy. Đóng hẳn trình duyệt trên máy tính thì tin tới khi mở lại.
:::

## Hết ca thì chuông để yên

Tin nội bộ gửi lúc bạn đã hết ca, ngày nghỉ, ngày lễ hoặc đang nghỉ có đơn vẫn vào chuông, nhưng không kêu và không hiện lên màn hình. Đầu ca sau CRM báo một lần: "Có 5 tin tới lúc bạn nghỉ". Tin nào đã đọc trong lúc nghỉ thì không nhắc lại.

| Vẫn kêu ngay | Để im tới đầu ca |
|---|---|
| Tin [[Gấp]], tin khẩn trong chat | Chat riêng, nhắc tên, việc giao trong chat |
| Khách, đơn, quảng cáo, dự án dịch vụ | Việc mới, việc tới hạn, kết quả việc, hỏi đáp, mục tiêu, lịch nói chuyện riêng |
| Sự cố hệ thống, đăng nhập máy lạ | Đơn từ, phiếu lương, hợp đồng, đón người mới, hỏi thăm, lời khen, Sổ yêu cầu |
| Nhắc chấm công, điểm danh, báo cáo sáng | Tin công ty mức thường, tóm tắt sáng, báo cáo cuối ngày |

Đã bấm Bắt đầu mà chưa bấm Kết thúc thì CRM hiểu là bạn còn làm, chuông vẫn kêu tới 4 giờ sau giờ tan. Ai không phải chấm công thì chuông kêu như thường. Ở [[Cách nhận]], loại nào ghi "Để im ngoài ca" là loại được để yên. Không thấy loại nào ghi vậy là công ty đang tắt phần này.

:::quan-ly
Phần này bật sẵn. Chủ hệ thống tắt hoặc bật lại ở [Cài đặt hệ thống](cai-dat-he-thong), mục [[Giờ làm]], công tắc [[Để yên chuông ngoài ca]].
:::

## Xem lại mọi thông báo

:::hinh ht-thong-bao Màn Thông báo của tôi
chua | [[Chưa đọc]] | Chỉ hiện tin còn sót.
gap | Màu của nhóm | Đỏ là gấp, vàng là cần làm, xanh là để biết.
mo | Tiêu đề hoặc nút trong tin | Mở đúng chỗ cần xử lý.
xn | [[Đã đọc]] nền đậm | Tin công ty cần xác nhận. Bấm nút này thì người gửi mới biết bạn đã đọc. Tin thường thì nút nền trắng, chỉ để dọn tin.
het | [[Đã đọc hết]] | Dọn các tin thường. Tin cần xác nhận vẫn phải bấm từng tin.
cach | [[Cách nhận]] | Tắt bớt loại tin không cần.
:::

Làm ở nhiều dự án thì đổi ô [[Mọi nơi]] thành tên một dự án để chỉ xem tin của dự án đó, số trên các tab cũng đổi theo. Số trên chuông vẫn là của mọi nơi. Bạn rời dự án nào thì tin của dự án đó không hiện nữa.

## Bản mới lên thì ai được báo

CRM lên bản mới thì mỗi người nhận nhiều nhất một tin, mức [[Để biết]]:

- **Bạn từng gửi yêu cầu** và yêu cầu đó vừa xong: tin nêu đúng yêu cầu của bạn, đã sửa gì, ở bản nào. Bấm [[Mở màn vừa sửa]] để thử ngay. Vẫn sai thì bấm [[Còn lỗi]], CRM mở sẵn phiếu gửi lại, bạn chỉ ghi thêm đang ra sao.
- **Bạn dùng màn vừa đổi**: tin liệt kê các thay đổi ở màn bạn mở được, trong dự án bạn đang làm. Phần bạn không dùng thì không báo.
- **Quản lý** nhận tóm tắt cả bản như trước.

Không muốn nhận thì tắt loại [[Bản mới đổi phần bạn dùng]] ở [[Cách nhận]], tắt chung hoặc tắt riêng từng dự án.

## Mỗi dự án nhận tin một kiểu

Ở [[Cách nhận]], ô trên cùng chọn nơi muốn chỉnh: tin chung của công ty, hoặc từng dự án. Tắt một loại ở dự án A thì dự án B vẫn báo. Danh sách chỉ có loại tin mà vai trò của bạn ở dự án đó được nhận.

:::quan-ly
Quản lý dự án bấm [[Luật của dự án]] để đổi mức báo hoặc tắt hẳn một loại cho mọi người ở dự án mình. Không đụng được dự án khác. Loại công ty đã đặt bắt buộc hoặc đã tắt thì dự án không đổi lại được. Muốn bỏ luật riêng thì bấm [[Về luật chung]].
:::

Ở [[Cách nhận]], loại nào ghi [[Bắt buộc]] thì không tắt được. Cũng tại đây có nút [[Máy đang đăng nhập]] để xem tài khoản của bạn đang mở ở đâu.

:::luu-y
Nhận tin báo đăng nhập ở máy lạ mà không phải bạn thì mở [[Máy đang đăng nhập]], bấm [[Đăng xuất mọi máy khác]] rồi đổi mật khẩu ngay.
:::

Nội dung không ghi tên khách, số điện thoại hay tiền lương, nên người ngồi cạnh nhìn thấy cũng không sao.

## Gửi tin cho nhân viên

Chủ hệ thống, Giám đốc và Quản trị nhân sự gửi được. Mở màn Gửi thông báo, giao việc trong phần quản trị.

:::hinh ht-gui-tb Soạn tin
kieu | [[Gửi tin]] hoặc [[Giao việc]] | Tin là để biết. Việc thì có hạn và theo dõi tới khi xong.
noi | Gửi cho ai | Từng người, theo phòng, theo dự án hoặc cả công ty. Người hay gửi tự lên đầu, bấm [[Chọn hết]] để lấy cả danh sách. Gửi theo phòng thì người kiêm nhiệm ở phòng đó cũng nhận.
muc | Hàng tùy chọn | Mức báo, xác nhận đã đọc, [[Đính kèm link]] và lúc gửi. Tin [[Gấp]] kêu cả khi người nhận đã hết ca; sau 30 phút còn người chưa xem thì CRM nhắc lại một lần và báo bạn.
xem | Người nhận sẽ thấy | Tin hiện ra thế nào, đổi theo chữ bạn gõ.
mau | Mẫu hay dùng | Bấm một cái là có sẵn chữ. Bấm [[Lưu làm mẫu]] để thêm.
:::

1. Chọn người nhận, viết tiêu đề đủ ý: việc gì, lúc nào.
2. Bật [[Cần xác nhận đã đọc]] cho quy định, lịch họp.
3. Muốn gửi sau thì đổi ô [[Gửi ngay]] thành sáng mai hoặc ngày giờ khác. Tin hẹn giờ có thể lặp mỗi ngày hoặc mỗi tuần, và còn [[Hủy]] được. Người hẹn nghỉ việc thì tin lặp tự dừng, Chủ hệ thống được báo để hẹn lại nếu còn cần.
4. Bấm nút gửi, trên nút ghi sẵn số người nhận. Tin đã gửi thì không thu lại được.

## Giao việc cho nhiều người một lần

1. Chọn [[Giao việc]]. Chủ hệ thống và Giám đốc giao được cho mọi người. Quản trị nhân sự chỉ giao được cho người mình quản lý, trực tiếp hoặc qua cấp dưới, theo Hồ sơ nhân viên.
2. Viết việc cần làm và thế nào là xong. Ví dụ: "Đủ 40 cuộc, có ghi chú từng khách".
3. Chọn hạn. Bật [[Ưu tiên của tuần]] nếu cần làm trước.
4. Bấm giao. Mỗi người nhận một việc riêng, bấm [[Xem việc]] trên chuông để đọc rồi nhận trong 30 phút giờ làm.

:::luu-y
Mỗi người tối đa 3 việc ưu tiên mỗi tuần. Ai đã đủ thì việc mới vào ở mức bình thường, CRM báo lại cho bạn có mấy người như vậy.
:::

## Theo dõi ai đã xem, ai đã làm xong

Mở thẻ [[Theo dõi]]. Mặc định là hôm nay.

:::hinh ht-theo-doi-tin Bảng theo dõi
loc | Bộ lọc | Đổi khoảng ngày, chọn riêng tin hay việc, chọn phòng.
nhom | Hàng ô số | Bấm một ô để chỉ xem nhóm đó, ví dụ [[Chưa xem]] hoặc [[Trễ hạn]].
nhac | Người cần nhắc | Ai còn nhiều tin, việc chưa xử lý nhất.
theo | Cách xem | Từng tin một, gộp theo người hoặc theo phòng.
bang | Bảng | Giờ nhận, giờ xem, lúc bắt đầu làm, lúc xong.
:::

"Chưa tới máy" nghĩa là người đó chưa mở CRM từ lúc bạn gửi. "Chưa xem" là máy đã nhận nhưng chưa mở chuông. Hai trường hợp này nên gọi điện nếu việc gấp.

Xem theo người hoặc theo phòng thì có cột [[Xong đúng hạn]]. Cột này đếm việc gửi trong khoảng ngày đang chọn, tính theo lúc người làm nộp.

Tích các dòng cần nhắc rồi bấm nút nhắc. Hai lần nhắc cách nhau ít nhất 10 phút.

:::vi-du
Sáng giao "Gọi lại khách mua cách đây 60 ngày" cho 4 người. Trưa mở bảng: 1 xong, 1 đang làm, 2 chưa xem. Tích hai dòng chưa xem, bấm nhắc, hai người đó nhận chuông lần nữa.
:::
