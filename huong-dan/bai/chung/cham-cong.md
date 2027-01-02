---
ten: Chấm công mỗi ngày
hoi: Chấm công thế nào, quên bấm thì sao?
tom: Bấm Bắt đầu và Kết thúc trên máy tính. Quên bấm thì bổ sung giờ ngay trên lịch công.
ai: moi_nguoi
man: cham-cong, xep-ca
tep: trung_tam/ns_cham_cong.py, trung_tam/ns_xep_ca.py, trung_tam/web/js/ns-xep-ca.js, trung_tam/web/js/ns-cham-cong.js, trung_tam/ns_khong_dung.py, trung_tam/gui_thu.py, trung_tam/web/js/ns-khong-dung.js, loi/web/js/cham-nhanh.js, trung_tam/ns_nhac_cham.py, loi/web/js/nhac-diem-danh.js
tiep: diem-danh, don-tu, cong-luong-cua-toi
---
Công của bạn tính từ giờ bấm trên CRM. Bấm đủ hai đầu thì cuối tháng không phải giải trình.

## Mỗi ngày

:::hinh ns-cham-vao Tới nơi thì mở máy tính, bấm Bắt đầu làm việc
ca | Tình trạng và giờ ca | Ca của bạn hôm nay bắt đầu và kết thúc lúc nào.
nut | [[Bắt đầu làm việc]] | Bấm khi tới. CRM hỏi lại một lần, cho biết đúng giờ hay trễ, rồi mới ghi.
quen | [[Bổ sung giờ công]] | Đã tới từ sớm mà quên bấm thì gửi đơn ở đây.
:::

1. Tới nơi thì bấm [[Bắt đầu làm việc]].
2. Ra ngoài một lúc giữa ca thì bấm [[Tạm dừng]], quay lại thì bấm [[Tiếp tục làm việc]].
3. Về thì bấm [[Kết thúc làm việc]]. Bấm nhầm hoặc ở lại làm thêm thì bấm lại lúc về, CRM lấy lần cuối.

Đang ở màn nào cũng bấm được các nút này. Trong dự án thì nút nằm ở đầu menu bên trái, ở Trung tâm thì nằm trên thanh đầu trang.

Chưa bấm vẫn dùng CRM bình thường. Ngày nghỉ, ngày lễ, ngoài giờ thì CRM không hỏi gì. Ngày không có ca mà muốn tính tăng ca thì bấm [[Bắt đầu làm việc]] và gửi thêm đơn [[Làm thêm giờ]].

### Khi CRM nhắc bạn điểm danh

Trong giờ ca, dùng CRM trên máy tính đủ 20 phút mà chưa bấm thì góc màn hiện lời nhắc nhỏ. Việc đang làm dở vẫn còn nguyên. Giờ nghỉ trưa và lúc không động tới CRM thì không tính vào 20 phút.

- [[Điểm danh]]: mở hộp [[Xác nhận bắt đầu làm việc]]. Giờ vào là giờ bạn bấm. Tới sớm hơn mà quên bấm thì chọn [[Tôi quên bấm lúc đến]] để gửi đơn đúng giờ.
- [[Hôm nay không điểm danh]]: cả ngày không nhắc nữa, ở mọi máy và mọi dự án.
- Dấu X: máy đang dùng không nhắc nữa trong hôm nay, máy khác vẫn nhắc.

Không điểm danh thì ngày đó chưa có giờ vào trong bảng công. Có đi làm thì gửi đơn [[Bổ sung giờ công]] sau. Nghỉ thì vẫn phải gửi đơn nghỉ, bấm [[Hôm nay không điểm danh]] không thay được đơn.

Đang Tạm dừng mà dùng CRM lại đủ từng đó phút trong giờ ca thì lời nhắc có nút [[Tiếp tục làm việc]].

:::luu-y
Bấm kết thúc trước giờ hết ca là tính về sớm. Nếu chỉ ra ngoài một lúc thì dùng Tạm dừng.
:::

Đang trong ca mà một tiếng liền không động tới CRM thì chuông nhắc bạn, và Bộ phận Nhân sự gửi thêm email nếu công ty đã nối hộp thư. Chỉ là lời nhắc, không trừ công. Đi gặp khách, họp lâu thì bấm [[Tạm dừng]] hoặc gửi đơn làm ngoài để không bị nhắc.

Công ty có bật điểm danh thì mỗi ngày CRM hỏi thêm một lần giữa ca, xem bài [Điểm danh trong ca](diem-danh).

## Trên điện thoại

:::hinh ns-cham-dt Điện thoại chỉ để xem công và gửi đơn
bao | Lời nhắc | Bấm trên điện thoại hoặc máy tính bảng không được ghi nhận. Mở CRM trên máy tính để bấm.
ba | Giờ đã ghi | Xem hôm nay đã có giờ bắt đầu, kết thúc chưa.
can | [[Cần bổ sung]] | Ngày thiếu giờ thì gửi đơn được ngay trên điện thoại.
:::

## Xem công của mình

:::hinh ns-cham-lich Lịch công tô màu từng ngày
dung | [[Tạm dừng]] | Dùng khi ra ngoài giữa ca.
ra | [[Kết thúc làm việc]] | Bấm khi về.
can | [[Cần bổ sung]] | Xem chỗ này trước. Đây là những ngày thiếu giờ hoặc vắng chưa có đơn.
tong | Tổng của tháng | Công làm trên công chuẩn, công hưởng lương, ngày nghỉ, số lần trễ. Vào làm giữa tháng thì công chuẩn đếm từ ngày vào làm.
ngay | Ngày thiếu giờ | Dấu hỏi là thiếu giờ. Bấm vào ngày để xem chi tiết và gửi đơn.
:::

Ngày nào nằm trong ô Cần bổ sung thì xử lý ngay, đừng để tới cuối tháng. Đơn bổ sung chỉ gửi được trong {{trung_tam/ns_cham_cong.py:LUI_SUA}} ngày trở lại. Cách gửi từng loại đơn ở bài [Gửi đơn và duyệt đơn](don-tu).

:::vi-du
Hôm qua chị Lan về lúc 17:35 mà quên bấm. Sáng nay chị thấy ngày đó trong ô Cần bổ sung, bấm [[Bổ sung]], điền giờ ra 17:35 và lý do rồi gửi. Trưởng nhóm duyệt xong, giờ tự vào lịch công.
:::

## Đặt ca làm

Phần này dành cho Quản trị nhân sự và Chủ hệ thống, ở màn Ca làm việc trong trang Quản trị.

:::hinh ns-ca Mỗi ca ghi rõ ngày làm, giờ làm và ai đang làm ca đó
them | [[Thêm ca]] | Tạo ca mới khi có nhóm làm giờ khác.
gio | Giờ của ca | Ngày làm trong tuần, giờ vào, giờ ra, nghỉ trưa.
tre | Mức trễ cho phép | Tới trễ trong số phút này thì không tính trễ.
sua | [[Sửa]] | Đổi giờ, đổi mức trễ, chọn người làm ca này.
bat | [[Nhắc điểm danh khi dùng CRM trong giờ làm]] | Ban đầu đang bật, nhắc sau 20 phút dùng CRM. Đổi được từ {{trung_tam/ns_nhac_cham.py:IT}} tới {{trung_tam/ns_nhac_cham.py:NHIEU}} phút. Chỉ nhắc, không chặn ai dùng CRM.
:::

:::luu-y
Đổi giờ ca thì công của những tháng chưa chốt được tính lại theo giờ mới, đơn nghỉ cũng tính lại số công. Người có đơn đã duyệt nhận một tin báo, dù nhiều đơn. Báo cho mọi người trước khi đổi.
:::

Sửa giờ hoặc mức trễ của chính ca mình đang làm thì chưa áp dụng ngay. CRM gửi đề nghị cho Chủ hệ thống, giờ cũ vẫn dùng tới khi được duyệt. Đề nghị hiện ngay đầu màn này, người gửi rút lại được. Chủ hệ thống tự sửa ca của mình thì áp dụng ngay và có ghi nhật ký.

Ca còn người đang làm thì chưa xóa được, chuyển họ sang ca khác trước. Ca mặc định không xóa được, chỉ sửa giờ.

## Chỉ cho chấm công tại văn phòng

Phần này nằm dưới cùng màn Ca làm việc, chỉ Chủ hệ thống đổi được. Ban đầu chưa bật, ai bấm ở đâu cũng được ghi.

:::hinh ns-van-phong Khối Mạng văn phòng
dung | [[Dùng mạng này làm mạng văn phòng]] | Chỉ bấm khi bạn đang ngồi ở công ty và nối wifi công ty.
mang | Mạng bạn đang dùng | Địa chỉ mạng CRM đang thấy ở máy này.
chi | [[Chỉ cho chấm công tại văn phòng]] | Thêm mạng xong mới bật được. Ai ở ngoài mạng đó thì không bấm bắt đầu, kết thúc được.
:::

1. Ngồi ở công ty, nối wifi công ty rồi bấm thêm mạng. Công ty có nhiều nơi thì tới từng nơi, làm lại bước này.
2. Chỉ muốn biết ai bấm ở ngoài thì dừng ở đây. CRM ghi lần bấm đó là ngoài văn phòng.
3. Muốn chặn hẳn thì bật công tắc. Báo mọi người trước khi bật.

Người có đơn [[Làm ngoài]] đã duyệt thì hôm đó vẫn bấm được ở ngoài. Cả phòng bỗng bị ghi là ngoài văn phòng thì nhà mạng đã đổi địa chỉ, vào đây thêm lại mạng đang dùng.

## Xem gợi ý xếp ca

Dự án đã nối tin nhắn khách thì Nhân sự, Chủ hệ thống và quản lý của dự án có thêm màn [[Gợi ý xếp ca]]. Giám đốc, Kế toán thấy dự án mình tham gia.

- [[Giờ thiếu người]]: khách nhắn nhiều hơn sức người đang trực, hoặc chưa có ai trực. Kèm số khách phải chờ hơn 15 phút. Khách nhắn còn quá ít thì màn ghi chưa đủ số, chỉ nêu giờ có khách mà chưa ai trực.
- [[Giờ thừa người]]: người trực nhiều hơn số tin cần trả lời.
- Bảng [[Từng giờ trong tuần]]: số trên là tin mỗi giờ, số dưới là người trực. Bấm vào ô để xem chi tiết.

Cần ít nhất 4 tuần tin nhắn mới có gợi ý. CRM lấy số đứng giữa các tuần nên một ngày khách dồn về bất thường không làm lệch.

:::luu-y
Đây chỉ là gợi ý, CRM không tự đổi ca của ai. Hỏi người trực trước, rồi mới sửa ở màn Ca làm việc.
:::

## Nhắc người lâu không thao tác

Cũng ở màn Ca làm việc. Phần này đang bật sẵn, nhắc sau 60 phút.

:::hinh ns-nhac Nhắc khi lâu không thao tác
bat | Công tắc nhắc | Tắt đi thì không nhắc ai nữa.
phut | [[Nhắc sau]] | Từ {{trung_tam/ns_khong_dung.py:IT}} tới {{trung_tam/ns_khong_dung.py:NHIEU}} phút.
thu | [[Gửi thêm email từ Bộ phận Nhân sự]] | Gửi cùng lúc với chuông, tới email trong hồ sơ nhân viên.
khai | [[Khai hộp thư gửi]] | Chủ hệ thống làm một lần. Chưa khai thì chỉ báo chuông.
:::

CRM chỉ tính lúc người đó đang trong ca: đã bấm Bắt đầu, không ở giờ nghỉ trưa, không Tạm dừng, không có đơn nghỉ hay làm ngoài.

Để gửi được email:

1. Chủ hệ thống bấm [[Khai hộp thư gửi]], điền địa chỉ hộp thư công ty, mật khẩu ứng dụng, và mật khẩu đăng nhập CRM của mình. Với Gmail, trong hộp khai có sẵn từng bước lấy mật khẩu này.
2. Bấm [[Gửi thư thử]] để chắc thư đi được.
3. Quản trị nhân sự điền email cho từng người ở màn Nhân viên. Ai còn thiếu thì tên hiện ngay trong khung vàng.

[[Đã nhắc gần đây]] cho biết nhắc ai, từ mấy giờ, mấy giờ người đó làm lại. Nhắc nhiều lần cùng một người thì nên hỏi họ đang vướng gì, có thể họ làm việc ngoài CRM.

:::do
Ô Cần bổ sung không còn ngày nào.
:::
