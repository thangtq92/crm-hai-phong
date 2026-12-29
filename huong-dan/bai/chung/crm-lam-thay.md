---
ten: Để CRM làm thay việc lặp lại
hoi: Việc lặp đi lặp lại có để CRM làm thay được không, làm sai thì sao?
tom: CRM soạn sẵn, người xem rồi bấm mới chạy. Làm đúng đủ lâu thì chủ dự án mới cho tự chạy, và tắt được bất cứ lúc nào.
ai: quanly, truong_nhom, giam_doc
man: tu-lam
tep: loi/web/js/tu-lam.js, loi/crm/api_tu_lam.py, loi/crm/tu_lam/__init__.py, loi/crm/tu_lam/_chay.py, loi/crm/tu_lam/_do.py, loi/crm/tu_lam/_xem.py, loi/crm/quyen.py, trung_tam/thong_bao.py
tiep: tim-cho-bat-thuong, ai-xem-duoc-gi
---
Màn [[CRM làm thay]] nằm ở nhóm Số liệu trên menu. Người có quyền [[Xem khách và số liệu cả đội]] mới thấy màn này.

:::luu-y
Hiện chưa có việc nào được gắn vào, nên màn ghi [[Chưa có việc nào giao cho CRM]]. Gắn việc mới phải nhờ người làm phần mềm, trên màn không có nút tự thêm. Việc nào cũng bắt đầu ở mức 1.
:::

## Xem đề xuất rồi bấm

:::hinh tlt-viec Khi đã có một việc được gắn vào (việc trong hình là ví dụ)
tat | [[Tắt tất cả]] | Dừng ngay mọi việc CRM đang làm thay.
viec | Khung của từng việc | Đang ở mức mấy, đã đề xuất bao nhiêu lần, sai bao nhiêu.
cho | [[Chờ bấm]] | Các đề xuất đang đợi người xem.
chay | [[Chạy]] | Đồng ý, CRM làm ngay.
bo | [[Bỏ]] | Không làm, ghi lý do.
:::

1. Mở mục [[Chờ bấm]]. Mỗi dòng ghi đề xuất gì, [[Vì sao]] và [[Sẽ làm]] gì.
2. Đúng thì bấm [[Chạy]]. Việc nào cho sửa chữ thì có nút [[Sửa]]. Không cần thì bấm [[Bỏ]] và ghi lý do.
3. Chạy rồi mới thấy sai thì vào [[Đã xong]], bấm [[Báo sai]]. Việc nào hoàn lại được thì có sẵn ô [[Hoàn lại việc đã làm]].

Lần chạy trước bị hỏng hoặc chưa xong thì CRM không tự làm lại, kể cả việc đang tự chạy. Đề xuất nằm ở Chờ bấm và ghi rõ lý do. Bạn xem việc đó đã tới đâu rồi mới bấm chạy lại. Chữ bạn đã sửa vẫn được giữ.

Tình hình đã đổi so với lúc soạn thì CRM chưa chạy, soạn lại để bạn xem. Khách đã chặn liên hệ thì CRM không soạn, không chạy việc gọi hay nhắn.

## Ba mức

| Mức | CRM làm gì | Điều kiện lên mức này |
|---|---|---|
| 1, [[Soạn sẵn]] | Soạn, người bấm mới chạy | Mọi việc đều bắt đầu ở đây |
| 2, [[Trong khung]] | Tự chạy khi còn trong giới hạn, vượt thì hỏi | 14 ngày ở mức 1, {{loi/crm/tu_lam/_do.py:IT_NHAT}} đề xuất đã trả lời, giữ nguyên từ 95% |
| 3, [[Tự làm hẳn]] | Tự chạy, không hỏi | 30 ngày ở mức 2, {{loi/crm/tu_lam/_do.py:IT_NHAT}} lần tự chạy, sai dưới 1%, hoàn lại được |

Có việc chỉ dừng ở mức 1 hoặc 2. Tự chạy mà sai quá mức cho phép thì CRM đưa việc đó về mức 1 và báo chuông.

CRM không được tự giảm giá, trả tiền, đổi lương, xóa dữ liệu hay đổi quyền.

## Ai bật, ai tắt

- Quản lý dự án và Chủ hệ thống bấm [[Tắt tất cả]], gạt tắt từng việc hoặc bấm [[Về mức 1]].
- Chỉ Chủ hệ thống bật lại và nâng mức. Trên màn ghi là chủ dự án.

:::quan-ly
Muốn biết đỡ được bao nhiêu giờ thì bấm [[Đo giờ làm tay]], tự làm một lần rồi bấm [[Làm tay xong]]. Đủ {{loi/crm/tu_lam/_do.py:DO_DU}} lần mới có số.
:::

:::do
Mục Chờ bấm không dồn lại, và tỷ lệ Sai của từng việc gần bằng 0.
:::
