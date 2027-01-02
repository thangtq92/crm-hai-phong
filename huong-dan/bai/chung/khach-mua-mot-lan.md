---
ten: Chăm sau mua để khách quay lại
hoi: Khách mua một lần rồi thôi, làm sao để họ mua tiếp?
tom: Sau khi khách nhận hàng, CRM nhắc chăm theo mốc. Có một mốc được chọn làm lúc mời mua lại.
ai: sale, cskh, quanly
man: viec, cai-dat
tep: loi/crm/sau_mua.py, loi/web/js/sau-mua.js, loi/crm/rules.py, loi/crm/du_an.py, loi/crm/quy_trinh.py, loi/web/js/quy-trinh.js, loi/web/js/cai-dat.js, loi/crm/quyen.py
tiep: chia-khach-cu, do-cham-lai
---
Khách cũ đã tin bạn nên bán lại dễ hơn tìm khách mới. Việc cần làm là liên hệ đúng lúc, có lý do, không chỉ gọi khi muốn bán.

## Các mốc sau khi nhận hàng

Mốc tính từ ngày khách nhận hàng. Đây là bộ mặc định, mỗi dự án có thể khác.

| Ngày thứ | Việc cần làm |
|---|---|
| 0 | {{loi/crm/du_an.py:MAC_DINH[moc_cskh][0]}} |
| 7 | {{loi/crm/du_an.py:MAC_DINH[moc_cskh][7]}} |
| 15 | {{loi/crm/du_an.py:MAC_DINH[moc_cskh][15]}} |
| 30 | {{loi/crm/du_an.py:MAC_DINH[moc_cskh][30]}} |
| 45 | {{loi/crm/du_an.py:MAC_DINH[moc_cskh][45]}} |
| 90 | {{loi/crm/du_an.py:MAC_DINH[moc_cskh][90]}} |

Hết các mốc, CRM vẫn nhắc hỏi thăm lại sau mỗi {{loi/crm/quy_trinh.py:DINH_KY}} ngày nếu quản lý không đổi số này. Khách mua đơn mới thì lịch chạy lại theo đơn mới.

:::vi-du
Chị Lan nhận hàng mùng 5. Mùng 5 bạn hướng dẫn cách dùng. Ngày 12 hỏi dùng thấy thế nào. Sang tháng sau hỏi còn nhiều không, sắp hết thì gợi ý mua thêm.
:::

## Nói gì ở mỗi mốc

Mỗi mốc có lời nhắn mẫu, bấm chép rồi gửi. Nên thêm một câu nhắc tới món khách đã mua để khách thấy bạn nhớ họ.

## Nhắn khách tới lúc mua lại

Ở màn Việc hôm nay, bấm [[Chăm sau mua]]. CRM chọn sẵn khách nên nhắn hôm nay và soạn sẵn tin.

1. Bấm [[Chép tin]], dán vào Zalo hoặc Facebook, đọc lại rồi gửi. CRM không tự gửi tin.
2. Gửi xong mới bấm [[Đã gửi]]. Lúc đó CRM mới tính là đã nhắn một tin, và việc mời mua lại đã tới hạn của khách đó tự đóng. Việc còn đúng hạn thì tính cho bạn, việc đã quá hạn thì vẫn tính cho người đang giữ. Mốc chăm khác, việc có hẹn giờ, việc giao hàng hay sự cố vẫn giữ nguyên.

Hàng dùng hết thì khách hiện trước ngày dự kiến hết {{loi/crm/sau_mua.py:TRUOC}} ngày. Hàng mặc thì khách hiện đúng mốc mời mua lại; quản lý chưa chọn mốc thì danh sách ghi [[Chưa đặt mốc mua lại]]. Người có quyền [[Giá và chính sách]] bấm nút [[Dùng ngày]] để lấy mốc gợi ý, hoặc [[Chọn ngày khác]].

Khách nằm trong danh sách {{loi/crm/sau_mua.py:CUA_SO}} ngày kể từ mốc. Nhân viên chỉ thấy khách mình phụ trách.

CRM tự bỏ qua khách đã mua lại, đã từ chối, đang có sự cố, đang tạm dừng bán theo luật của dự án, vừa được liên hệ trong {{loi/crm/khach_cu.py:NGHI_GOI}} ngày, hoặc đã nhận {{loi/crm/sau_mua.py:TOI_DA}} tin trong tháng.

:::quan-ly
Khoảng 1 trong 10 khách được để riêng, không hiện trong danh sách. Cuối danh sách, CRM so khách có nhắn với khách để riêng xem bên nào mua lại nhiều hơn. Chưa đủ khách thì CRM nói chưa đủ số, bạn đừng vội kết luận.
:::

## Chọn đúng ngày mời mua lại

:::quan-ly
1. Mở Cài đặt, mục [[Quy trình chăm lại]].
2. Ở phần [[Khách đã mua]], bấm vào một mốc để mở, rồi chọn [[Mời mua lại ở mốc này]].
3. Khi đã có đủ khách mua lại, CRM cho biết khách thường quay lại sau bao nhiêu ngày. Đặt mốc mời ở quanh ngày đó.
:::

:::hinh ban-moc Chọn mốc mời mua theo ngày khách hay quay lại
goi | Khách quay lại sau bao lâu | CRM tính từ đơn thật của bạn. Dùng số này để đặt ngày mời.
ngay | Ngày | Tính từ lúc khách nhận hàng. Bên cạnh là việc cần làm hôm đó.
loi | Lời nhắn mẫu | Sửa câu nhắn cho mốc này. Sale chỉ việc chép và gửi.
moi | [[Mời mua lại]] | Chỉ một mốc được chọn. Mốc đang chọn có nền vàng.
het | Sau mốc cuối | Khách chưa mua lại thì cứ cách từng này ngày CRM nhắc hỏi thăm.
:::

:::do
Khách vừa nhận hàng nào cũng có lịch chăm, và bạn biết trước ngày nào sẽ mời mua lại.
:::
