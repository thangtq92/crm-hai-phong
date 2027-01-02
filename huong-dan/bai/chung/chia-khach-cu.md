---
ten: Chia khách cũ cho sale gọi lại
hoi: Có cả danh sách khách cũ mà không ai gọi, bắt đầu thế nào?
tom: Chọn nhóm khách, chọn người nhận, mỗi người mỗi ngày một số vừa sức. Xem trước rồi mới chia.
ai: truong_nhom, quanly
man: chia-khach
tep: loi/crm/khach_cu.py, loi/crm/api_chia_khach.py, loi/web/js/chia-khach.js
tiep: khach-mua-mot-lan, quy-trinh-cham-lai, do-cham-lai
---
Đưa cả nghìn khách cho sale một lúc thì không ai gọi hết. Màn Chia khách cũ giao mỗi ngày một ít và xếp người dễ mua lại lên trước.

:::luong
Nhóm khách | Chọn ai gọi trước
Người nhận | Ai gọi, mỗi ngày bao nhiêu
Xem trước | Kiểm lại, chưa giao gì cho ai
Chia | Việc gọi hiện ở từng người
:::

## Bước 1: Chọn nhóm khách

:::hinh so-chia-chon Nhóm số 1 gọi trước, rồi tới 2, 3
cho | [[Khách chờ chia]] | Khách gọi được mà chưa giao cho ai.
het | [[Gọi hết khách chờ]] | Ước tính mấy ngày thì gọi xong với đội đang chọn.
nhom | [[1. Chia nhóm khách nào]] | Bấm vào ô để chọn hoặc bỏ chọn một nhóm.
san | [[Nên chia trước]] | Ba nhóm dễ mua lại nhất, máy đã chọn sẵn.
nguoi | Đang nguội | Để sau, khi đã gọi hết ba nhóm trên.
:::

| Nhóm | Là ai |
|---|---|
| Vừa mua lần đầu | Mua 1 đơn, trong {{loi/crm/khach_cu.py:MOI_MUA}} ngày gần đây |
| Nên kéo mua lần 2 | Mua 1 đơn, đã qua {{loi/crm/khach_cu.py:MOI_MUA}} ngày, vẫn trong thời gian chăm |
| Khách quen | Từ 2 đơn, trong {{loi/crm/khach_cu.py:MAT}} ngày gần đây |
| Đang nguội, Lâu chưa mua | Đã qua thời gian chăm |
| Chưa mua | Từng hỏi, hoặc đơn bị hoàn, hủy |

CRM tự bỏ ra khách đang có đơn, đang khiếu nại, đã từ chối, hoặc vừa được liên hệ trong {{loi/crm/khach_cu.py:NGHI_GOI}} ngày.

## Bước 2: Chọn người nhận

:::hinh so-chia-nguoi Xem ai còn sức rồi mới giao thêm
ai | Từng người trong đội | Thanh xanh là còn nhận được, thanh đỏ là hôm nay đã kín việc.
ngay | [[Mỗi người mỗi ngày]] | Mức gợi ý là {{loi/crm/khach_cu.py:MOI_NGAY}} khách. Việc có sẵn đã được trừ ra.
may | [[Chia cho mấy ngày]] | Nhiều khách thì tăng số ngày, đừng tăng số khách mỗi ngày.
ve | [[Khách từng mua của ai thì về lại người đó, nếu còn chỗ]] | Nên bật. Khách nói chuyện với người quen dễ hơn.
tin | Dòng ước tính | Cho biết chia được bao nhiêu khách, còn lại bao nhiêu.
xem | [[Xem trước]] | Bấm để có số đúng. Lúc này chưa giao gì cho ai.
:::

## Bước 3: Xem lại rồi mới chia

:::hinh so-chia-xem Kiểm ba cột trên, rồi lướt danh sách dưới
so | Số khách sẽ chia | Có dòng ghi còn khách để dành đợt sau thì chia tiếp vào đợt khác.
nguoi | [[Theo người]] | Xem có ai bị giao quá nhiều không.
nhom | [[Theo nhóm]] | Mỗi nhóm khách được chia bao nhiêu.
ngay | [[Theo ngày gọi]] | Mỗi ngày cả đội gọi bao nhiêu khách.
ds | [[Người nhận]] | Từng khách sẽ do ai gọi, gọi ngày nào.
viec | [[Việc đầu tiên]] | Việc cần nói khi gọi. Các lần nhắc sau đã xếp sẵn.
:::

Thấy ổn thì bấm Chia khách ở thanh dưới cùng. Việc gọi hiện ở Việc hôm nay của từng người, đúng ngày đã xếp. Đổi lựa chọn thì phải xem trước lại.

:::vi-du
Có 39 khách ở ba nhóm nên chia trước. Đội 5 người, mỗi người 20 khách một ngày, bạn chọn chia trong 5 ngày. Hai người hôm nay đã kín việc nên máy xếp khách của họ sang ngày sau.
:::

## Theo dõi đợt đã chia

Bảng [[Các đợt đã chia]] ở cuối màn cho biết mỗi đợt đã gọi được bao nhiêu, bao nhiêu khách mua lại và doanh số. Doanh số đếm cùng cách với màn Báo cáo, nên đơn còn chờ xác nhận chưa được cộng ở dự án để riêng đơn chờ. Đợt nào ghi Trễ thì hỏi người nhận đang vướng gì.

Chia nhầm thì bấm [[Thu hồi]]. Chỉ khách chưa ai gọi mới bị lấy lại. Khách đã gọi hoặc đã có đơn vẫn thuộc về sale đó.

:::do
Mỗi sale có việc gọi khách cũ trong Việc hôm nay, và sau vài ngày đợt chia ghi Gọi xong.
:::
