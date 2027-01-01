---
ten: Đặt lịch chăm khách tự nhắc
hoi: Làm sao để không khách nào bị quên sau khi tư vấn hoặc sau khi mua?
tom: Đặt các mốc ngày cần gọi. CRM tự tạo việc cho sale đúng ngày, kèm lời nhắn mẫu.
ai: quanly, giam_doc
man: cai-dat
tep: loi/web/js/quy-trinh.js, loi/web/js/khach-roi.js, loi/crm/quy_trinh.py, loi/crm/api_quy_trinh.py, loi/crm/khach_cu.py, loi/crm/sau_mua.py, loi/web/js/sau-mua.js
tiep: chia-khach-cu, khach-mua-mot-lan, do-cham-lai
---
Khách quên bạn vì không ai gọi lại đúng lúc. Ở đây bạn đặt một lần: ngày nào gọi, gọi để làm gì. Từ đó CRM tự nhắc từng sale.

Vào Cài đặt, chọn Quy trình chăm lại.

## Bước 1: Xem khách nào đang bị bỏ rơi

:::hinh so-quy-roi Bấm vào từng ô để mở danh sách khách
ai | [[Khách chờ chia]] | Khách gọi được mà chưa giao cho sale nào.
trong | [[Đã giao nhưng trống lịch]] | Có người phụ trách nhưng không có ngày gọi, nên không ai được nhắc.
han | [[Quá hạn chưa gọi]] | Đã qua ngày hẹn gọi, nhắn mà sale chưa làm. Việc theo dõi giao hàng không tính ở đây.
:::

Có khách chờ chia thì bấm [[Chia khách cho sale]]. Cách chia xem ở bài [Chia khách cũ cho sale gọi lại](chia-khach-cu).

## Bước 2: Đặt các mốc ngày

Có hai bộ mốc riêng:

| Bộ mốc | Tính từ ngày |
|---|---|
| [[Khách chưa mua]] | Ngày tư vấn đầu |
| [[Khách đã mua]] | Ngày khách nhận hàng |

:::hinh so-quy-trinh Bộ mốc của khách đã mua
nhip | Nhịp mua lại thật | Khách của bạn thường quay lại sau bao nhiêu ngày. Nên đặt mốc mời mua quanh đó.
ngay | Ngày và việc cần làm | Bấm vào mốc để mở ra sửa. Dòng dưới cho biết sẽ rơi vào thứ mấy.
loi | Lời nhắn mẫu | Viết sẵn câu nhắn, sale chép gửi khách.
moi | [[Mời mua lại]] | Chọn đúng một mốc để mời khách mua tiếp.
them | [[Thêm mốc]] | Tối đa {{loi/crm/quy_trinh.py:TOI_DA_MOC}} mốc. Ít mốc mà gọi đủ vẫn hơn nhiều mốc bỏ dở.
ky | Hết mốc thì sao | Khách chưa mua lại vẫn được hỏi thăm đều, cách nhau chừng này ngày.
:::

Mở mốc ra rồi bấm [[Bỏ mốc này]] để bỏ. Trong mỗi bộ, hai mốc không được trùng ngày. Tên việc không được trùng nhau, kể cả giữa hai bộ.

:::vi-du
Chị Lan nhận hàng hôm nay. Ngày 3, sale được nhắc hỏi chị dùng có hợp không. Ngày 15 hỏi mức hài lòng. Ngày 30 mời mua thêm. Chị mua đơn mới thì lịch tính lại từ đầu theo đơn đó.
:::

## Bước 3: Lưu và biết điều gì thay đổi

Sửa xong, thanh dưới cùng ghi [[Có thay đổi chưa lưu]]. Bấm Lưu để dùng, hoặc [[Bỏ thay đổi]] để quay về như cũ.

- Mốc mới chỉ áp dụng cho lịch tạo từ lúc lưu.
- Việc đã lên lịch trước đó giữ nguyên ngày.
- Việc hôm nay, Chia khách cũ và báo cáo cùng đổi theo.
- Dự án bán hàng theo size thì danh sách [[Chăm sau mua]] ở Việc hôm nay lấy theo mốc [[Mời mua lại]]. Chưa ai chọn mốc thì danh sách để trống. Khách đang tạm dừng bán theo luật của dự án thì không vào danh sách.

:::luu-y
Phần nhịp mua lại chỉ hiện con số khi đã có đủ khách mua lại. Dự án mới thì cứ dùng mốc có sẵn, vài tháng sau quay lại xem.
:::

:::do
Sale mở Việc hôm nay là thấy đúng khách cần gọi, không phải tự nhớ. Số ở ba ô đầu màn giảm dần mỗi tuần.
:::
