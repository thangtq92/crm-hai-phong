---
ten: Mở CRM cho một công ty thuê phần mềm
hoi: Có công ty muốn thuê CRM, mở cho họ thế nào và quản gói ra sao?
tom: Tạo tên miền, kiểm đạt, chọn gói và lĩnh vực rồi bấm khởi tạo. Khách mở link kích hoạt, đặt mật khẩu xong vào thẳng dự án làm sẵn để dùng.
ai: giam_doc
man: khach-thue
tep: trung_tam/web/js/khach-thue.js, trung_tam/web/js/goi-thue.js, trung_tam/web/js/goi-y-thue.js, trung_tam/web/js/da-nhanh.js, trung_tam/khach_thue.py, trung_tam/goi_thue.py, trung_tam/goi_ban.py, trung_tam/tinh_nang.py, trung_tam/linh_vuc.py, trung_tam/mo_hinh.py, trung_tam/khach_ds.py, trung_tam/khach_mau.py
tiep: tai-khoan-du-an, ai-xem-duoc-gi, giu-ban-sao-du-lieu
---
Mỗi công ty thuê dùng một CRM riêng, dữ liệu để riêng. Người của công ty này không vào được công ty kia, và màn quản lý này cũng không xem được khách hàng hay đơn hàng của họ. Chỉ [[Chủ hệ thống]] thấy màn Khách thuê phần mềm.

## Mở CRM cho khách mới

1. Ở nơi quản lý tên miền, thêm bản ghi A cho tên của khách, ví dụ `hoasen`, trỏ về máy chủ CRM.
2. Mở màn Khách thuê phần mềm, bấm [[Thêm khách]].
3. Gõ [[Tên công ty]]. Tên này hiện ở trang đăng nhập, menu và logo của khách.
4. Gõ phần đầu tên miền rồi bấm [[Kiểm tên miền]]. Bước nào chưa đạt thì CRM nói rõ cần sửa gì.
5. Chọn [[Lĩnh vực]] và [[Mô hình kinh doanh]]. CRM liệt kê những phần khách nên có, còn thiếu phần nào thì nói rõ.
6. Chọn [[Gói]], hoặc bấm nút dùng gói được gợi ý. Số người, số dự án và tính năng tự điền theo gói, sửa riêng cho khách này được. Chọn tiếp ngày hết hạn.
7. Bấm [[Khởi tạo]]. CRM hiện link kích hoạt, bấm [[Chép]] rồi gửi cho chủ công ty.

:::hinh kt-them Thêm một công ty thuê
ten | [[Tên công ty]] | Hiện ở trang đăng nhập, menu và logo của khách.
mien | [[Kiểm tên miền]] | Kiểm tên đã trỏ đúng máy chủ chưa, còn khai báo cũ không.
goi | [[Gói]] | Chọn gói thì số người, số dự án, tính năng về đúng mức của gói.
lv | [[Lĩnh vực]] | Dự án đầu tiên có sẵn mốc chăm khách và ô thông tin hợp ngành.
da | [[Số dự án]] | Đủ số dự án đang bật thì khách không tạo thêm được, cho tới khi nâng gói.
han | [[Dùng tới hết ngày]] | Quá ngày này khách chỉ xem và tải được.
:::

:::luu-y
Link kích hoạt chỉ hiện một lần, dùng được một lần, trong 7 ngày. Quên chép thì mở nút ba chấm ở dòng của khách, chọn [[Cấp lại link kích hoạt]].
:::

:::do
Dòng của khách chuyển sang [[Đang chạy]]. Mở nút ba chấm, chọn [[Kiểm tên miền]] thấy đủ năm bước đạt là gửi link được.
:::

Khách do người khác giới thiệu thì gắn khách với người đó ở màn [Đối tác giới thiệu](doi-tac-gioi-thieu) để tính hoa hồng.

## Khách dùng được ngay sau khi kích hoạt

Chủ công ty mở link, đặt mật khẩu xong vào thẳng dự án mang tên công ty mình. Không phải tạo dự án, không phải chọn loại dự án.

- Cần thêm cửa hàng hay nhãn hàng khác: mở màn Dự án, bấm [[Tạo dự án]], gõ tên và chọn [[Bạn bán gì?]]. Bấm [[Tạo và vào dùng]] là xong.
- Muốn xem thử có số liệu: bật [[Thêm dữ liệu mẫu để xem thử]].
- Dữ liệu mẫu dùng hàng đúng lĩnh vực, tên nào cũng có chữ (mẫu). Xóa hết ở Cài đặt, mục Dữ liệu và sao lưu, khách thật giữ nguyên.
- Đầu màn Dự án của khách ghi rõ đang dùng gói nào, bao nhiêu dự án, bao nhiêu người.

## Chọn tính năng cho từng gói

Mở thẻ [[Gói và tính năng]]. Mỗi cột là một gói, mỗi dòng là một tính năng.

:::hinh kt-goi Bảng gói và tính năng
o | Ô tích | Tích là gói có tính năng đó. Bỏ tích thì khách không thấy trên menu và không mở được bằng link.
gia | [[Sửa giá, mức]] | Đổi tên gói, giá, số người, số dự án. Giá chỉ công ty mình thấy.
them | [[Thêm gói]] | Tạo gói mới cho một nhóm khách riêng.
luu | [[Lưu]] | Gói đang có khách thì CRM hỏi lại và nói rõ mấy khách bị ảnh hưởng.
:::

:::luu-y
Lưu xong, phần mềm của khách dùng gói đó mở lại trong vài giây để đổi menu. Nên đổi ngoài giờ bán hàng. Dữ liệu của tính năng bị tắt vẫn giữ, bật lại là thấy.
:::

Gói có Chat nội bộ mà chưa có Mục tiêu và giao việc thì khách vẫn giao, nhận, báo xong và duyệt việc từ chat. Phiếu việc không có nút Sửa, Thêm việc con, Chia sẻ. Khách cần các nút đó thì bật thêm tính năng Mục tiêu và giao việc.

## Bật tắt riêng cho một khách

1. Ở thẻ [[Khách]], bấm [[Sửa gói]] ở dòng của khách.
2. Mở [[Tính năng của khách này]], bật thêm hoặc tắt bớt.
3. Bấm Lưu. Dòng của khách ghi thêm chữ chỉnh riêng.

Khách đã chỉnh riêng thì giữ nguyên phần tính năng đó khi gói đổi. Muốn về như gói, bấm [[Trả về theo gói]].

## Nên có phần nào cho từng ngành

Mở thẻ [[Theo ngành]] khi tư vấn cho khách. Mỗi cột là một mô hình kinh doanh, dấu tích là phần nên có. Chọn thêm lĩnh vực để thấy phần riêng của ngành đó. Đầu cột ghi gói nhỏ nhất đủ dùng.

Đây chỉ là gợi ý, không tự đổi gói của ai.

## Xem thử bằng khách mẫu

1. Mở thẻ [[Khách mẫu]], bấm [[Thêm khách mẫu]]. CRM thêm các công ty bịa đủ ngành, đủ tình trạng.
2. Bấm thử lọc, sửa gói, khóa, mở lại. Máy chủ và khách thật không bị đụng.
3. Xem xong bấm [[Xóa hết khách mẫu]]. Khách thật giữ nguyên.

## Theo dõi gói và hạn dùng

:::hinh kt-ds Màn Khách thuê phần mềm
o | Các ô đầu màn | Bấm một ô để lọc: đang chạy, cần xem, cần hỏi thăm, sắp hết hạn, quá hạn. Bấm lại để bỏ lọc.
tt | Tình trạng | Đang chạy, đang khóa hay khởi tạo chưa xong. Dòng nhỏ bên dưới nói việc cần để ý.
dl | Dung lượng | Dữ liệu của khách nặng bao nhiêu, sao lưu lần cuối ngày nào.
nguoi | Tài khoản đang mở | Số tài khoản đang mở trên số người của gói. Có tài khoản chưa chắc có người dùng, xem cột Dùng gần nhất.
han | Hạn dùng | Khách sắp hết hạn nằm trên cùng.
sua | [[Sửa gói]] | Gia hạn, thêm người, thêm dự án, bật tắt tính năng. Lưu xong có hiệu lực sau vài giây.
:::

| Lúc nào | Khách thấy gì |
|---|---|
| Còn {{trung_tam/goi_thue.py:NHAC}} ngày | Chủ công ty thấy dòng nhắc trên đầu trang |
| Quá hạn | Cả công ty vẫn đăng nhập, xem, tải dữ liệu, nhưng không ghi thêm được. Chủ công ty tự [tải trọn dữ liệu](tai-tron-du-lieu) được |
| Gia hạn xong | Dùng tiếp ngay, dữ liệu còn nguyên |

## Khách nào đang bỏ bê phần mềm

Bấm ô [[Cần hỏi thăm]]. Danh sách còn lại các khách đang mở mà không ai vào {{trung_tam/khach_ds.py:VANG}} ngày, gọi hỏi họ vướng gì trước khi họ bỏ hẳn.

- Cột Dùng gần nhất ghi lần cuối có người dùng, dòng nhỏ là số người đã dùng trong 7 ngày, tính cả hôm nay.
- Khách đang khóa không nằm trong ô này. Khách mới mở, chưa ai vào thì chờ đủ {{trung_tam/khach_ds.py:VANG}} ngày mới tính.
- CRM chỉ lấy ngày và số đếm, không lấy tên người hay việc họ làm.

## Mỗi khách tốn bao nhiêu tiền AI

Cột AI tháng này cộng mọi dự án của khách từ ngày 1: số tiền, số lượt gọi, và lượng chữ AI đọc, viết. Tổng của các khách nằm cạnh dung lượng, phía trên bảng.

- Có dự án dùng tới {{trung_tam/khach_ds.py:GAN_TRAN}}% trần AI trong ngày thì dòng của khách báo ngay, và khách nằm trong ô [[Cần xem]].
- Trần do khách tự đặt trong dự án của họ. Màn này chỉ xem, không tự nâng trần.
- Có lần gọi chưa nhập giá thì CRM nói rõ mấy lần, số tiền thật cao hơn số đang hiện.

:::luu-y
Ghi [[Chưa có số]] nghĩa là máy chủ chưa gửi số của khách đó, không phải khách không dùng.
:::

## Tạm khóa một khách

Mở nút ba chấm ở dòng của khách, chọn [[Khóa khách này]]. Cả công ty không vào được cho tới khi bấm [[Mở lại]]. Dữ liệu vẫn giữ nguyên, màn này không có nút xóa.

CRM tự sao lưu từng khách mỗi đêm. Cần bản sao ngay, ví dụ trước khi khách nạp dữ liệu lớn, thì bấm [[Sao lưu ngay]].

## Thử xem bản sao có mở lại được không

Làm mỗi tháng một lần cho từng khách. Quá {{trung_tam/khach_ds.py:THU_CU}} ngày chưa thử thì dòng của khách có lời nhắc và nằm trong ô Cần xem. CRM chỉ nhắc, không tự chạy.

1. Mở nút ba chấm ở dòng của khách, chọn [[Thử khôi phục]].
2. CRM mở bản sao gần nhất ở chỗ tạm, so với bản đang chạy rồi xóa chỗ tạm. Khách vẫn làm việc bình thường, dữ liệu đang chạy không bị đụng.
3. Cột Dung lượng ghi Đang thử khôi phục, xong thì hiện giờ thử, đạt hay hỏng, đã so mấy bảng và lệch mấy bảng. Trong lúc thử lại, kết quả cũ ghi là Lần trước.

| Kết quả | Nghĩa là gì |
|---|---|
| Đạt | Bản sao mở được và đủ dữ liệu tới lúc sao lưu. Khách, đơn có thêm sau đó không tính là lệch |
| Hỏng | Bản sao không mở trọn, thiếu dữ liệu hoặc sai số. Bấm [[Sao lưu ngay]] rồi thử lại. Vẫn hỏng thì báo người lo máy chủ |

Màn này chỉ nói đạt hay hỏng, không hiện số khách, số đơn hay doanh thu của công ty thuê.
