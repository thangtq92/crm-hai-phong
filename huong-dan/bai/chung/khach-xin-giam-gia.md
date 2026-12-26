---
ten: Khách xin giảm giá
hoi: Khách mặc cả thì sale được quyết tới đâu?
tom: Trong mức quản lý cho phép thì sale tự giảm. Quá mức thì xin duyệt ngay trên đơn, quản lý trả lời một chạm.
ai: sale, truong_nhom, quanly
man: don, viec
tep: loi/web/js/don.js, loi/web/js/viec.js, loi/crm/api_don.py, loi/crm/quyen.py
tiep: len-don-dung, doc-so-moi-sang
---
Giảm giá không ai kiểm thì lãi mất dần mà không biết mất ở đâu. CRM để sale chủ động trong một mức, phần vượt mức có người duyệt và có lý do.

## Sale làm gì

1. Lên đơn như thường, ghi số tiền giảm ở ô [[Giảm giá]].
2. Trong mức cho phép thì lưu được ngay.
3. Quá mức thì CRM báo [[Mức giảm này cần xin duyệt]]. Ghi lý do rồi bấm [[Xin duyệt]].
4. Quản lý đồng ý thì quay lại đơn và lưu.

## Quản lý làm gì

Phiếu xin giảm hiện ở Việc hôm nay, mục [[Cần bạn quyết]]. Đọc lý do rồi bấm [[Đồng ý]] hoặc [[Từ chối]].

:::quan-ly
Nên từ chối nếu lý do chỉ là khách đòi. Nên đồng ý nếu giữ được khách mua nhiều lần, hoặc đơn lớn vẫn còn lãi. Người có quyền Giảm giá, duyệt xin giảm thì không bị giới hạn mức, nên chỉ giao quyền này cho ít người.
:::

:::do
Cuối tháng, đơn giảm sâu nào cũng có người duyệt và lý do.
:::
