---
ten: Điểm danh trong ca
hoi: Đang làm thì CRM hỏi điểm danh, phải làm gì?
tom: Mỗi ngày làm CRM hỏi một lần vào phút bất kỳ trong ca. Bấm Tôi có mặt trên máy tính là xong. Lỡ thì gửi giải trình.
ai: moi_nguoi
man: cham-cong
tep: trung_tam/ns_diem_danh.py, trung_tam/ns_loi_ngay.py, loi/web/js/diem-danh.js, loi/web/js/cham-nhanh.js, loi/web/js/nhac-diem-danh.js, trung_tam/web/js/ns-loi.js, trung_tam/web/js/ns-cham-cong.js, trung_tam/web/js/ns-bang-cong.js
tiep: cham-cong, chot-cong-tinh-luong
---
Chỉ có khi công ty đã bật điểm danh. Lỗi ở đây dùng để theo dõi, không tự trừ công hay lương.

## Khi hộp điểm danh hiện ra

:::hinh ns-dd-hop Hộp hiện giữa màn, việc đang làm dở vẫn còn nguyên
gio | Đồng hồ | Thời gian còn lại để bấm.
han | Giờ hết hạn | Bấm trước giờ này.
nut | [[Tôi có mặt]] | Bấm một lần là xong cả ngày.
:::

1. Bấm [[Tôi có mặt]] trên máy tính. Mở nhiều thẻ thì chỉ cần bấm ở một thẻ.
2. Đang cầm điện thoại thì hộp chỉ nhắc. Bấm [[Tắt trên điện thoại này]] thì điện thoại thôi hỏi lượt đó, nhưng chưa tính là đã điểm danh. Mở CRM trên máy tính rồi bấm [[Tôi có mặt]].
3. Hết giờ mà chưa bấm thì CRM ghi lỗi vào ngày hôm đó.

CRM chỉ hỏi người đã bấm [[Bắt đầu làm việc]] hôm đó. Chưa bấm, hoặc đã chọn [[Hôm nay không điểm danh]], thì không hỏi và không ghi lỗi trượt. CRM cũng không hỏi ngoài giờ ca, trong giờ nghỉ trưa, lúc bạn đang tạm dừng, ngày lễ, và buổi nghỉ hoặc làm ngoài đã được duyệt đơn. Không ai biết trước giờ hỏi, kể cả quản lý.

:::luu-y
Rời máy lâu giữa ca thì bấm Tạm dừng trước khi đi. Bấm sau khi hộp đã hiện thì vẫn tính theo giờ hết hạn.
:::

## Lỡ điểm danh thì giải trình

1. Mở Chấm công, chọn [[Lịch sử lỗi]].
2. Ở dòng Trượt điểm danh, bấm [[Giải trình]], viết lúc đó bạn đang làm gì rồi gửi.

Mỗi lỗi chỉ gửi được một lần, trong {{trung_tam/ns_loi_ngay.py:GT_NGAY}} ngày. Người quản lý xem rồi bỏ lỗi hoặc giữ nguyên, bạn nhận thông báo kết quả. Hồ sơ không ghi quản lý thì trưởng phòng nhận. Người đó đã nghỉ thì cấp trên gần nhất còn làm nhận.

:::vi-du
Chị Lan đang họp với khách nên không thấy hộp. Chiều về chị gửi giải trình ghi rõ họp ở phòng nào, với ai. Trưởng nhóm bỏ lỗi, ngày đó không còn tính là trượt.
:::

## Quản lý xem và xét lỗi

:::hinh ns-dd-loi Lỗi của cả nhóm trong tháng, ở màn Bảng công
tab | [[Lỗi và điểm danh]] | Gom đi trễ, về sớm, vắng, quên bấm giờ, trượt điểm danh theo từng ngày.
loc | Loại lỗi | Chọn [[Chờ xem giải trình]] để xử lý trước.
the | Tóm tắt từng người | Số ngày đủ công và các lỗi trong tháng. Bấm vào để chỉ xem người đó.
xet | [[Xét lỗi]] | Bỏ lỗi thì phải ghi lý do, hoặc giữ nguyên. Không ai tự bỏ lỗi cho mình, trừ Chủ hệ thống.
:::

Ở lưới Cả tháng, ngày trượt điểm danh có chấm đỏ nhỏ ở góc ô.

## Bật điểm danh

Quản trị nhân sự hoặc Chủ hệ thống mở Ca làm việc trong trang Quản trị, bật [[Điểm danh ngẫu nhiên trong ca]] và chọn [[Thời hạn bấm]].

:::luu-y
Báo trước cho mọi người cách bấm, thời hạn và cách giải trình rồi hãy bật.
:::

:::do
Không còn giải trình nào chờ xem.
:::
