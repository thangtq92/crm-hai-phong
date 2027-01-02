---
ten: Chăm khách chưa mua theo mốc
hoi: Khách hỏi rồi im lặng, làm sao không bị nguội?
tom: Khách đã tư vấn mà chưa mua được nhắc lại theo từng mốc ngày, mỗi mốc một lý do liên hệ khác nhau.
ai: sale, cskh, truong_nhom
man: viec, tien-trinh, khach
tep: loi/crm/api_viec.py, loi/crm/rules.py, loi/crm/du_an.py, loi/crm/core.py, loi/web/js/viec.js, loi/web/js/tien-trinh.js, loi/web/js/khoi-dong.js, loi/web/js/quy-trinh.js, loi/web/js/tro-ly.js, loi/web/js/bc-mat-khach.js, loi/web/js/mat-khach.js, loi/crm/quyen.py, loi/crm/bc_mat_khach.py, loi/web/js/bc-khach-vang.js, loi/crm/khach_vang.py, loi/crm/bc_khach_hang.py
tiep: khach-khong-nghe-may, khach-bi-bo-quen
---
Phần lớn khách không mua ở lần nói chuyện đầu tiên. Người bán thường gọi thêm một lần rồi quên. CRM giữ nhịp thay bạn.

## Khách mới vào

1. Bấm dấu cộng cạnh ô Tìm khách ở đầu menu trái, hoặc [[Thêm khách]] ở màn Khách hàng. Nhập tên và số điện thoại. Số đã có thì CRM báo để khỏi tạo trùng. Số chép từ tin nhắn có chữ số kiểu lạ thì CRM báo sai số, bạn gõ lại bằng tay. Số của người từng từ chối liên hệ thì không thêm mới được.
2. Việc gọi lần đầu tự xuất hiện ở Việc hôm nay. Gọi càng sớm càng tốt.
3. Ghi kết quả. Khách còn quan tâm mà chưa mua thì chuyển sang [[Đang Follow]].

Sửa hồ sơ thì bấm vào tên khách rồi chọn sửa. Đổi người phụ trách cần quyền [[Giao, chia khách]]. Người khác vừa sửa cùng ô đó thì CRM báo, bạn mở lại hồ sơ để thấy bản mới.

## Các mốc nhắc lại

Mốc tính từ ngày tư vấn đầu. Đây là bộ mốc mặc định, quản lý sửa được cho từng dự án.

| Ngày thứ | Việc cần làm | Vì sao |
|---|---|---|
| 1 | {{loi/crm/du_an.py:MAC_DINH[moc_follow][1]}} | Khách còn nhớ cuộc nói chuyện |
| 3 | {{loi/crm/du_an.py:MAC_DINH[moc_follow][3]}} | Lúc này khách hay so giá, hỏi người nhà |
| 7 | {{loi/crm/du_an.py:MAC_DINH[moc_follow][7]}} | Giữ liên lạc mà không ép mua |
| 15 | {{loi/crm/du_an.py:MAC_DINH[moc_follow][15]}} | Nhu cầu có thể đã đổi |
| 30 | {{loi/crm/du_an.py:MAC_DINH[moc_follow][30]}} | Lần cuối trước khi giãn nhịp |

:::vi-du
Chị Lan hỏi hôm mùng 1, nói để hỏi chồng. Bạn ghi lý do chưa mua là {{loi/crm/du_an.py:MAC_DINH[ly_do][7]}}. Mùng 2 CRM nhắc gửi thông tin qua Zalo. Mùng 4 nhắc gọi giải đáp, bạn mở hồ sơ thấy ngay lý do cũ nên hỏi đúng chuyện.
:::

## Ghi lý do chưa mua

Khi khách chưa mua, luôn chọn [[Lý do chưa mua]]. Một khách thì giúp bạn gọi lần sau đúng ý. Nhiều khách thì cho quản lý biết đang mất đơn vì giá, vì niềm tin hay vì cách tư vấn. Khách đã dừng hẳn thì xem ở Báo cáo, tab [[Vì sao mất khách]].

Dưới {{loi/crm/bc_khach_hang.py:IT_MAU}} khách thì tab này chỉ đếm, chưa nói tỷ lệ.

## Hôm nay nên chăm ai

Trong Báo cáo, tab [[Chăm khách]], khối [[Hôm nay nên chăm ai]] gom sẵn những khách đáng gọi. Mỗi nhóm có một lý do riêng để mở lời.

:::hinh bc-cham-khach Chọn một nhóm rồi gọi lần lượt
de | Tên khối | Danh sách tính tới lúc đang xem.
nhom | Một nhóm khách | Bấm để mở danh sách. Nhóm này là khách hủy hoặc hoàn, chưa mua lại.
moi | Nhóm nên mời mua thêm | Khách đã mua, hợp để giới thiệu món đi kèm.
lam | Nên làm gì | Gợi ý cách mở lời cho nhóm này.
goi | Gọi khách | Bấm để gọi, rồi ghi kết quả như thường.
:::

Khách đã được liên hệ trong 7 ngày qua thì không hiện lại. Khách đang có sự cố thì chờ xử lý xong mới hiện, để không mời mua lúc khách đang bực.

## Đổi trạng thái khách

Trạng thái đúng thì CRM nhắc đúng việc. Mở hồ sơ, bấm vào nhãn trạng thái ở đầu hồ sơ, chọn trạng thái mới rồi bấm [[Chuyển]].

:::hinh khach-trang-thai Hộp Đổi trạng thái
nay | Đang ở đâu | Trạng thái hiện tại của khách.
tv | Nhóm Tư vấn | Dùng khi khách còn đang cân nhắc.
nl | [[Không nhu cầu]] | Khách không cần nữa. Phải chọn lý do.
tc | [[Từ chối liên hệ]] | Khách không muốn được gọi. Phải chọn lý do, các lịch gọi chăm bị hủy.
chuyen | [[Chuyển]] | Bấm để lưu.
:::

| Trạng thái | Ai đổi |
|---|---|
| Đã chốt đơn, đang giao, giao thành công, hủy, hoàn | CRM tự đổi theo đơn |
| Khiếu nại | CRM tự đổi theo phiếu sự cố |
| Khách đã từ chối, nay muốn nghe lại | Người có quyền [[Mở lại khách đã từ chối]], kèm lý do |
| Các trạng thái tư vấn | Bạn đổi tay |

Khách còn đơn chưa giao xong hoặc đang có sự cố thì chưa đổi tay được. Xử lý xong đơn hoặc phiếu đó trước.

## Nhìn cả nhóm khách

Màn Tiến trình xếp khách thành các cột theo bước đang ở. Cột nào dồn khách là chỗ đội đang vướng.

:::hinh ban-tien-trinh Tìm cột nhiều khách trễ, rồi mở từng khách
ngay | Khoảng ngày | Màn chỉ hiện khách trong khoảng đang chọn. Muốn thấy đủ thì chọn mọi ngày.
xep | Cách xếp | Chọn [[Ở cột lâu nhất]] để thấy ai đang đứng yên.
tab | Bốn nhóm bước | Tư vấn, đơn hàng, chăm sóc, ngoại lệ. Bấm để đổi nhóm cột.
tre | Số khách trễ | Làm cột có nhiều khách trễ trước.
the | Thẻ khách | Ghi việc sắp tới và khách đã ở cột này bao lâu. Bấm để mở hồ sơ.
doi | Nút ba chấm | Chuyển khách sang bước khác. Trên máy tính, kéo thẻ sang cột mới cũng được.
:::

Cột có hình ổ khóa thì không kéo tay được. Khách tự vào, tự ra theo đơn hàng hoặc phiếu sự cố.

Chuyển khách sang Không nhu cầu hoặc Từ chối liên hệ thì phải chọn một lý do ở [[Vì sao khách dừng?]].

:::quan-ly
Sửa mốc ở Cài đặt, mục Quy trình chăm lại. Mốc mới chỉ áp dụng cho lịch tạo từ lúc đó, việc đã giao giữ nguyên.
:::
