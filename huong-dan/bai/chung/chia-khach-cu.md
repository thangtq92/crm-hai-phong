---
ten: Chia khách cũ cho sale gọi lại
hoi: Có cả danh sách khách cũ mà không ai gọi, bắt đầu thế nào?
tom: Chọn nhóm khách, chọn người nhận, mỗi người mỗi ngày một số vừa sức. Xem trước rồi mới chia.
ai: truong_nhom, quanly
man: chia-khach
tep: loi/crm/khach_cu.py, loi/crm/api_chia_khach.py, loi/web/js/chia-khach.js
tiep: khach-mua-mot-lan, do-cham-lai
---
Đưa cả nghìn khách cho sale một lúc thì không ai gọi hết. Màn Chia khách cũ giao mỗi ngày một ít và xếp người dễ mua lại lên trước.

## Nên gọi nhóm nào trước

| Nhóm | Là ai |
|---|---|
| Vừa mua lần đầu | Mua 1 đơn, trong {{loi/crm/khach_cu.py:MOI_MUA}} ngày gần đây |
| Nên kéo mua lần 2 | Mua 1 đơn, đã qua {{loi/crm/khach_cu.py:MOI_MUA}} ngày, vẫn trong thời gian chăm |
| Khách quen | Từ 2 đơn, trong {{loi/crm/khach_cu.py:MAT}} ngày gần đây |
| Đang nguội, Lâu chưa mua | Đã qua thời gian chăm, gọi sau khi hết ba nhóm trên |

Ba nhóm đầu được chọn sẵn, có nhãn [[Nên chia trước]]. CRM tự bỏ ra khách đang có đơn, đang khiếu nại, đã từ chối, hoặc vừa được liên hệ trong {{loi/crm/khach_cu.py:NGHI_GOI}} ngày.

## Các bước

1. Chọn nhóm khách ở phần [[1. Chia nhóm khách nào]].
2. Ở phần [[2. Ai nhận, bao nhiêu]], chọn sale và số khách mỗi ngày. Mức gợi ý là {{loi/crm/khach_cu.py:MOI_NGAY}} khách một người một ngày, đã trừ việc có sẵn.
3. Nên bật [[Khách từng mua của ai thì về lại người đó, nếu còn chỗ]]. Khách nói chuyện với người quen dễ hơn.
4. Nhìn thanh dưới cùng: CRM ước tính chia được bao nhiêu khách, còn lại bao nhiêu. Muốn chia hết thì thêm người hoặc thêm ngày.
5. Bấm [[Xem trước]] để có số đúng. Lúc này chưa giao gì cho ai. Đổi lựa chọn thì phải xem trước lại.
6. Thấy ổn thì bấm Chia khách. Việc gọi hiện ở Việc hôm nay của từng người, đúng ngày đã xếp.

## Chia nhầm thì sao

Mở [[Các đợt đã chia]], bấm [[Thu hồi]]. Chỉ khách chưa ai gọi mới bị lấy lại. Khách đã gọi hoặc đã có đơn vẫn thuộc về sale đó.

:::do
Sau vài ngày, bảng các đợt đã chia ghi Gọi xong. Đợt nào ghi Trễ thì hỏi người nhận đang vướng gì. Bảng này cũng có số khách mua lại và doanh số của từng đợt.
:::
