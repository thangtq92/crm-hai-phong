---
ten: Chấm công mỗi ngày
hoi: Chấm công thế nào, quên bấm thì sao?
tom: Bấm Bắt đầu và Kết thúc trên máy tính. Quên bấm thì bổ sung giờ ngay trên lịch công.
ai: moi_nguoi
man: cham-cong
tep: trung_tam/ns_cham_cong.py, trung_tam/web/js/ns-cham-cong.js, loi/web/js/cham-nhanh.js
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

Các nút này cũng có sẵn trên thanh đầu trang, đang ở màn nào cũng bấm được.

Mở CRM trên máy tính mà chưa bấm thì màn [[Xác nhận bắt đầu làm việc]] hiện ra trước, ngày nào cũng vậy, kể cả Chủ nhật, ngày lễ và buổi tối. Ngày không có ca thì gửi thêm đơn [[Làm thêm giờ]] để được tính tăng ca.

:::luu-y
Bấm kết thúc trước giờ hết ca là tính về sớm. Nếu chỉ ra ngoài một lúc thì dùng Tạm dừng.
:::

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
tong | Tổng của tháng | Công làm, công hưởng lương, ngày nghỉ, số lần trễ.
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
bat | [[Phải bấm Bắt đầu làm việc mới dùng CRM]] | Bật thì ngày nào mở CRM trên máy tính cũng phải bấm Bắt đầu trước, cả Chủ nhật và ngoài giờ ca. Người đang nghỉ hoặc làm ngoài có đơn đã duyệt thì không bị hỏi.
:::

:::luu-y
Đổi giờ ca thì công của những tháng chưa chốt được tính lại theo giờ mới. Báo cho mọi người trước khi đổi.
:::

:::do
Ô Cần bổ sung không còn ngày nào.
:::
