---
ten: Tìm chỗ số liệu bất thường
hoi: Có đơn quên thu tiền, khách bị bỏ rơi hay số lệch mà mình chưa biết không?
tom: Mỗi đêm CRM tự soi tiền, đơn, kho, khách, phân quyền rồi xếp việc gấp lên trên. Bạn chỉ sửa từ trên xuống.
ai: quanly, giam_doc, truong_nhom
man: kiem-so
tep: loi/web/js/kiem-so-chung.js, loi/web/js/kiem-so.js, loi/crm/api_kiem_so.py, loi/crm/kiem_so/__init__.py, trung_tam/web/js/kiem-so.js, trung_tam/kiem_so.py, trung_tam/kiem_so_phep.py, trung_tam/kiem_so_khop.py, trung_tam/kiem_so_viec.py
tiep: doi-chieu-pos, vi-sao-so-khac-nhau, khach-bi-bo-quen
---
Tiền thất thoát thường không nằm ở báo cáo, mà nằm ở vài đơn giao xong quên ghi thu, vài khách không ai gọi. Màn này tự đi tìm những chỗ đó thay bạn.

CRM kiểm một lượt sau {{loi/crm/kiem_so/__init__.py:GIO_CHAY}} giờ sáng mỗi ngày. Màn chỉ đọc, không tự sửa đơn hay khách nào.

## Bước 1: Nhìn ba ô trên cùng

:::hinh ht-kiem-so Màn Kiểm tra dữ liệu
nguy | [[Cần xử lý ngay]] | Chỗ đang mất tiền hoặc mất khách. Làm trong ngày.
canh | [[Cần chú ý]] | Chưa gấp, xem trong tuần.
tien | [[Số tiền liên quan]] | Cộng tiền ở các chỗ có vấn đề. Một đơn dính hai chỗ thì được cộng hai lần.
nhom | Hàng nhóm | Chỉ xem tiền, kho, khách hay phân quyền.
dong | Từng loại bất thường | Bấm để xem vì sao đáng lo, cách sửa và từng dòng.
lai | [[Kiểm lại]] | Sửa xong bấm để có số mới ngay. Người chỉ được xem không có nút này.
:::

## Bước 2: Mở từng loại và sửa

Bấm loại nằm trên cùng để mở ra.

:::hinh ht-kiem-mo Một loại bất thường khi mở ra
cach | [[Cách sửa:]] | Đọc trước để biết phải làm gì.
dong | Từng chỗ cần xem | Tên đơn hoặc tên khách, kèm người phụ trách nếu có.
mo | [[Mở để sửa]] | CRM đưa tới đúng đơn hoặc khách đó.
bo | [[Đúng là vậy]] | Dòng này vốn đúng thì bấm đây và ghi lý do.
:::

Sửa vài dòng rồi quay lại bấm [[Kiểm lại]]. Dòng đã đúng tự mất khỏi danh sách.

:::vi-du
Loại "Đơn đã giao lâu chưa ghi thu tiền" có 3 dòng. Bạn mở từng đơn, hai đơn khách đã trả thì ghi đã thu, đơn còn lại gọi hãng vận chuyển hỏi. Kiểm lại còn một dòng.
:::

## Dòng đó vốn đúng thì sao

Bấm [[Đúng là vậy]], ghi một câu lý do. Dòng này thôi báo trong {{loi/crm/kiem_so/__init__.py:HAN_BO}} ngày, số thay đổi thì báo lại. Muốn xem lại thì mở phần [[Đang bỏ qua]].

:::luu-y
Đừng bấm bỏ qua cho hết danh sách. Lý do bạn ghi có lưu trong nhật ký, người sau đọc lại phải hiểu được.
:::

## Hỏng và chưa có nguồn khác với đạt

- Phép đạt: đã kiểm và không thấy gì bất thường.
- [[Kiểm hỏng]]: chưa biết đúng hay sai. Báo người phụ trách kỹ thuật.
- Phép chưa có nguồn số: chưa nối nơi có số đó, như chưa nối quảng cáo.

:::quan-ly
Chủ hệ thống và Giám đốc mở màn [[Số liệu]] ở phần quản trị thì thấy mọi dự án mình được xem, kèm phần nhân sự và cài đặt chung. Người thường chỉ mở được khi có quyền xem cả đội.
:::

## Màn Số liệu ở phần quản trị

Bốn ô trên cùng bấm được, bấm lại để bỏ:

- [[Khớp]]: phép đã kiểm, không thấy lệch.
- [[Lệch]]: phép có dòng cần xem.
- [[Chưa kiểm được]]: chưa biết đúng hay sai. Dự án không trả lời cũng nằm ở đây.
- [[Đã thành việc]]: việc CRM đã tạo từ chỗ lệch.

Bấm tên dự án hoặc mảng số để lọc danh sách. Cột theo ngày chỉ có từ hôm CRM bắt đầu lưu.

CRM còn so cùng một số ở hai nơi. Dự án quá {{trung_tam/kiem_so_khop.py:TRE}} phút chưa gom số thì các số lệch từ ngày đó xếp chung dưới một gốc. Xử lý gốc trước, số bên dưới tự khớp.

## Chỗ lệch tự thành việc

- Mức [[Cần xử lý ngay]] thành việc sau lượt kiểm đêm hoặc khi bấm [[Kiểm lại]]. Mức [[Cần chú ý]] phải còn nguyên qua hai lượt.
- Chỉ lệch ở Giữa các nơi, Tiền và đơn, Kho và giá, Đồng bộ POS, Quảng cáo mới thành việc. Chăm khách, nhân sự, phân quyền, cấu hình thì người phụ trách tự xử lý theo cách ghi trong từng dòng.
- Mỗi gốc một việc, mỗi lượt tối đa {{trung_tam/kiem_so_viec.py:MOI_LUOT}} việc. Việc nằm ở Duyệt việc, chờ chủ dự án duyệt mới làm.
- Hết lệch thì CRM ghi giờ đã khớp vào việc. CRM không tự duyệt, không tự đóng, không tự sửa số.

:::do
Ô [[Cần xử lý ngay]] giảm dần từng tuần, và không loại nào nằm trên cùng quá hai ngày.
:::
