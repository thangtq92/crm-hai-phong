---
ten: Báo cáo sáng: việc cần quyết hôm nay
hoi: Sáng nay có việc gì đáng tiền mà mình phải quyết ngay?
tom: Mỗi sáng làm việc, CRM soạn sẵn nhiều nhất ba việc cần quyết ở các dự án bán hàng, xếp theo số tiền, mỗi việc có một nút mở đúng chỗ.
ai: giam_doc
man: bao-sang
tep: trung_tam/bao_cao_sang.py, trung_tam/bao_sang_chon.py, trung_tam/web/js/bao-sang.js
tiep: doc-so-moi-sang, nhin-ca-cong-ty
---
Đi hết báo cáo của từng dự án thì mất cả buổi sáng. Màn Báo cáo sáng trong trang Quản trị chỉ giữ lại việc đáng tiền nhất. Màn này dành cho Chủ hệ thống và Giám đốc.

## Đọc trong một phút

Báo cáo soạn từ 7:30 mỗi ngày làm việc của bạn, tối đa {{trung_tam/bao_sang_chon.py:SO_VIEC}} việc. Mỗi việc có tên dự án, một câu, một số tiền và một nút.

:::hinh bs-viec Màn Báo cáo sáng của Chủ hệ thống
cau | Việc cần quyết | Tên dự án ở trên, việc ở dưới. Có nhãn Chưa chốt thì số còn có thể đổi.
tien | Số tiền | Việc này đang ảnh hưởng bao nhiêu tiền.
mo | Nút của việc | Mở đúng màn để xem và xử lý.
cach | [[Cách gửi]] | Chỉ Chủ hệ thống thấy. Chọn tắt, soạn sẵn hoặc tự gửi vào chuông.
da | [[Dự án được xét]] | Chỉ Chủ hệ thống thấy. Gạt tắt dự án không cần xét.
:::

1. Đọc từ trên xuống. Việc ảnh hưởng nhiều tiền đứng trước.
2. Bấm nút của việc, như [[Xem quảng cáo]], [[Xem doanh số]], [[Xem đơn]], để mở đúng chỗ cần xem.
3. Việc có nhãn "Chưa chốt" là số còn có thể đổi. Đọc lý do cạnh nhãn rồi hãy quyết.

CRM xét quảng cáo chưa đủ hòa vốn, doanh số giảm hẳn, dự báo thiếu mục tiêu tháng, đơn hoặc đề xuất để lâu, số liệu lệch. Số so theo 7 ngày trọn, tới hết hôm qua. Việc dưới 1 triệu thì không đưa vào.

:::luu-y
Màn ghi "Chưa lấy đủ số" thì có thể còn thiếu việc. Chỉ khi ghi [[Sáng nay không có việc nào cần quyết]] mới là không có gì. Dự án dịch vụ không được xét ở đây.
:::

Giám đốc chỉ thấy việc của dự án mình tham gia.

## Bật tự gửi vào chuông

Ban đầu CRM chỉ soạn sẵn, muốn đọc thì tự mở màn. Phần tự gửi đang tắt. Chủ hệ thống bật ở cuối màn này, ô [[Cách gửi]]:

| Chọn | CRM làm gì |
|---|---|
| [[Tắt]] | Không soạn |
| [[Soạn sẵn để xem]] | Soạn mỗi sáng, không báo chuông. Đây là mức ban đầu |
| [[Tự gửi vào chuông]] | Thêm một tin chuông từ 7:30 cho Chủ hệ thống và từng Giám đốc, không gửi ra ngoài CRM |

:::quan-ly
Cũng ở cuối màn, Chủ hệ thống bỏ bớt dự án ở [[Dự án được xét]]. Khung [[Có được dùng không]] đếm hai tuần qua bao nhiêu việc được bấm. Ít người bấm thì nên về mức soạn sẵn.
:::
