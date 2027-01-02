---
ten: Mỗi ngày quyết tăng, tắt, lên camp nào
hoi: Ngày mai nên dồn tiền vào đâu và dừng chỗ nào?
tom: Xử lý camp lỗ trước, tăng camp lãi sau, rồi lên camp mới trong mức tiền cho phép.
ai: marketing, quanly
man: dao-ads
tep: du_an/msmile/web/js/dao-ads.js, du_an/msmile/web/js/len-camp.js, du_an/msmile/web/js/nhan-ban.js, du_an/msmile/api_camp.py, du_an/msmile/ads.py, du_an/msmile/api_mau_qc.py, du_an/msmile/mau_qc.py, du_an/msmile/mau_nham.py, du_an/msmile/theo_khuyen.py, du_an/msmile/so_thu_qc.py, du_an/msmile/api_so_thu_qc.py, du_an/msmile/web/js/dieu-khien.js, du_an/msmile/fb_lenh.py, loi/crm/quyen.py
tiep: doc-ads-theo-ma, quang-cao-co-lai-khong, xu-ly-don-hoan
---
Để camp lỗ chạy thêm một ngày là mất thêm một ngày tiền. Màn này xếp sẵn việc cho ngày mai và nói rõ vì sao, bạn chỉ cần xem lại rồi làm.

Màn này chỉ hiện ở dự án có bật phần quảng cáo theo mã hàng.

:::luong
Tắt, giảm | Chặn chỗ mất tiền trước
Tăng | Thêm tiền cho camp lãi đều
Cảnh báo | Theo dõi, chưa tăng
Lên mới | Dùng phần tiền còn lại
:::

## Bước 1: Xem việc của ngày mai

:::hinh mkt-dao Bốn ô màu là bốn nhóm việc
the | [[Quyết định ngày mai]] | Phần làm hằng ngày. Hai phần bên cạnh để nhân bản và tra cứu.
ky | Khoảng ngày | Xem hôm nay, hôm qua, 3 ngày hoặc 7 ngày. Hôm nay đơn còn về thêm.
tat | [[Tắt, giảm]] | Camp đang mất tiền. Làm nhóm này trước.
tang | [[Tăng ngân sách]] | Camp lãi đều, hoàn thấp.
canh | [[Cảnh báo]] | Chưa phải tắt, nhưng đừng tăng.
tran | Tiền chạy ngày mai | Còn được chi thêm bao nhiêu. Mức trần là trung bình 3 ngày gần nhất, thêm 20%.
:::

## Bước 2: Làm từng dòng

:::hinh mkt-dao-bang Đọc lý do trước khi làm
nen | [[Nên làm và vì sao]] | Tăng, giảm hay tắt, kèm lý do. Có dấu cảnh báo thì đọc kỹ.
ns | [[Ngân sách]] | Số gạch ngang là mức đang tiêu, số đậm là mức nên đặt.
ba | 3 ngày | Cột dùng để ra lời khuyên. Xanh là có lãi, đỏ là dưới hòa vốn.
hoan | [[Hoàn, hòa vốn]] | Hàng hoàn càng nhiều thì mức hòa vốn càng cao.
lam | [[Đã làm]] | Chỉnh trên Facebook xong thì đánh dấu, để người khác không làm lại.
:::

CRM khuyên theo những mốc này:

- Đã chi từ {{du_an/msmile/ads.py:NGUONG[camp]}}đ mà chưa có đơn: tắt.
- Dưới hòa vốn hai ngày liền, hoặc cộng ba ngày vẫn dưới hòa vốn: giảm 30%, lỗ nặng thì tắt.
- Tỷ lệ hoàn từ {{du_an/msmile/ads.py:HOAN_LOAI}}%: không tăng, không nhân bản, dù ROAS đẹp.
- Ba ngày chi chưa tới {{du_an/msmile/ads.py:NGUONG[camp]}}đ: chưa đủ để kết luận.

:::luu-y
CRM không tự bật, tắt hay đổi tiền. Khi Chủ hệ thống chưa mở phần điều khiển Facebook, bạn làm trên Facebook rồi quay lại đánh dấu Đã làm.
:::

## Bước 3: Lên camp mới

Kéo xuống phần lên mới, bấm [[Lập đề xuất]]. CRM chọn mã hàng, trang, tài khoản đang tốt và ghi lý do từng dòng.

1. Đọc lý do, sửa ngân sách ngay tại ô nếu cần. Muốn thêm camp riêng thì bấm [[Thêm dòng]].
2. Duyệt từng dòng, hoặc bấm [[Duyệt tất cả]].
3. Bấm [[Chép bảng]] để gửi cho người lên camp.
4. Lên xong thì đánh dấu đã lên.

Dòng đã duyệt mà đổi mã hàng, loại camp, ngân sách, tài khoản, Page hoặc camp gốc thì tự về chờ duyệt, trên dòng ghi rõ đã đổi gì. Ví dụ duyệt 250.000đ rồi sửa thành 400.000đ thì phải duyệt lại mới đưa lên được. Hộp Đưa lên Facebook lấy đúng số đã duyệt, không sửa ở đó được. Muốn đổi thì sửa ở dòng kế hoạch rồi duyệt lại.

CRM duyệt đúng số bạn đang nhìn. Nếu có người vừa đổi dòng đó thì CRM chưa duyệt, báo số cũ, số mới và hiện lại bảng để bạn xem rồi bấm lần nữa.

Camp đang đưa lên dở mà dòng bị xóa hoặc đổi mã hàng, loại camp, ngân sách, tài khoản, Page, camp gốc thì CRM dừng. Bấm [[Làm tiếp]] cũng không chạy cho tới khi dòng về đúng số cũ và được duyệt lại.

Hai người cùng tăng tiền một camp thì CRM làm lần lượt. Ví dụ mức cao nhất 1.000.000đ, camp đang 800.000đ, hai người cùng tăng 150.000đ: người đầu được, người sau bị báo vượt mức.

CRM xem lại mức tiền cao nhất một lần nữa ngay trước khi bật camp. Vượt mức thì bản mới nằm tắt, chưa tiêu tiền. Hạ ngân sách hoặc nhờ quản lý nâng mức rồi bấm làm tiếp.

Camp đang lãi có dòng nhắc nên nhân bản. Mở phần [[Nhân bản]] để chọn camp, bài và số bản. Phần này chỉ dùng được khi đã mở quyền điều khiển Facebook.

## Bật, tắt, nhân bản camp ngay trên CRM

Ban đầu phần này khóa. Khi chưa mở, bạn làm trên Facebook rồi đánh dấu Đã làm.

### Mở quyền điều khiển

Người mở cần hai quyền: [[Sao lưu, dữ liệu mẫu]] và [[Bật kết nối, đặt trần tiền]]. Ban đầu chỉ Chủ hệ thống có quyền thứ hai. Dự án phải nối Facebook trước, xem [Đọc quảng cáo tới từng mã hàng](doc-ads-theo-ma). Sau đó bấm [[Thiết lập]] ở khung điều khiển. Mở rồi thì nút này tên là [[Thiết lập quyền]], nằm trong mục [[Việc trên Facebook]].

:::hinh fb-quyen Ai được bấm, tới mức tiền nào
mo | [[Cho CRM điều khiển Facebook]] | Khóa Facebook cần có thêm quyền sửa quảng cáo.
tk | [[Tài khoản được điều khiển]] | Chỉ tích tài khoản muốn bấm từ CRM.
tran | [[Ngân sách cao nhất cho một camp]] | Lệnh nào vượt mức này thì CRM không gửi.
ai | [[Ai được bấm]] | Chỉ quản lý, hoặc mọi người có quyền lên camp.
page | [[Kiểm tra quyền Page]] | Xem trang nào đã đủ quyền để nhân bản bài.
:::

Muốn dừng khẩn thì vào lại hộp này, tắt ô đầu tiên rồi lưu. Tắt không cần quyền tiền.

### Bấm lệnh

:::luu-y
Lệnh đổi thật trên Facebook ngay khi bạn xác nhận. Đọc lại tên camp và số tiền trước khi bấm.
:::

- Bật, tắt, đổi ngân sách ngày: bấm ngay trên dòng của camp. Ngân sách ngày từ {{du_an/msmile/fb_lenh.py:IT_NHAT}}đ trở lên.
- Lỡ tay thì bấm [[Hoàn tác]] trong 24 giờ. Có người đổi tiếp camp đó rồi thì không hoàn tác được nữa.
- Camp đặt ngân sách trọn đời thì chỉnh trên Facebook.

### Nhân bản camp

Bản mới mặc định để tắt, bạn xem lại trên Facebook rồi bật. Cũng hẹn được ngày chạy, từ ngày mai tới 14 ngày sau. Mỗi lần tối đa 30 bài. Đang chạy mà đứt giữa chừng thì bấm [[Làm tiếp]], CRM làm nốt phần còn thiếu.

Nhân bản không có hoàn tác. Nhân nhầm thì tắt hoặc xóa bản mới trên Facebook.

## Xem lại camp cũ

Mở [[Tra cứu camp]]. Mỗi camp có kết quả Không ra đơn, Yếu, Đạt, Tốt hoặc Chi còn ít. Xem được theo mã hàng, Page và tài khoản, cả camp đã tắt.

## Thử mẫu và ghi lại việc đã làm

Mở [[Mẫu và theo dõi]]. Phần này chỉ hiện với người có quyền Tăng, tắt, lên camp. CRM chỉ ghi lại, không gửi lệnh nào sang Facebook.

- [[Thử mẫu]]: đặt tên bài có mã hàng và số mẫu theo ví dụ ghi trên màn, để CRM tự nhận. Tên khác thì bấm [[Gắn mẫu]]. Bấm [[Tạo lần thử]], chọn {{du_an/msmile/mau_qc.py:SO_MAU[0]}} đến {{du_an/msmile/mau_qc.py:SO_MAU[1]}} mẫu và số đơn cần có. Bấm [[Bắt đầu]] thì tính từ ngày mai, và không đổi được mẫu, bài, số đơn nữa.
- Kết quả: [[Chưa kết luận]] là chưa đủ số. [[Hòa]] là đủ đơn nhưng chênh lệch có thể do may rủi. [[Có mẫu hơn]] là một mẫu hơn rõ các mẫu còn lại. Tài khoản nào chưa lấy đủ số thì CRM bỏ những ngày đó ra và ghi rõ bỏ mấy ngày.
- [[Mẫu sắp nhàm]]: xem bài có tỷ lệ bấm giảm 3 ngày liền. CRM chưa có tần suất nên chưa kết luận mẫu nào sắp nhàm.
- [[Làm theo lời khuyên]]: bấm [[Đã làm]], hoặc [[Không làm]] kèm lý do. Lời khuyên giống phần Quyết định ngày mai, chưa tính lãi thật.
- [[Sổ thử nghiệm]]: mỗi lần lên, nhân, tăng, giảm, tắt camp có một dòng. Xem mục dưới.

## Ghi giả thuyết, xem kết quả, rút bài học

1. Khi bấm lệnh trong hộp xác nhận, ghi luôn ô [[Giả thuyết]]: bạn nghĩ sẽ xảy ra gì, vì sao. Làm tay trên Facebook thì đánh dấu Đã làm, hoặc đã lên, rồi ghi ở Sổ thử nghiệm.
2. CRM tự điền kết quả sau {{du_an/msmile/so_thu_qc.py:MOC[0]}}, {{du_an/msmile/so_thu_qc.py:MOC[1]}} và {{du_an/msmile/so_thu_qc.py:MOC[2]}} ngày, đếm từ ngày trọn đầu tiên. Mốc chưa đến ghi Chưa tới mốc, thiếu số thì ghi Chưa có số.
3. Lọc [[Cần bài học]] để thấy lần đã đủ 7 ngày, rồi bấm [[Ghi bài học]]: kết quả đúng hay sai so với giả thuyết, lần sau làm gì.

Hai cột ROAS khác nhau. [[ROAS ước tính sau hoàn]] lấy mọi đơn đã chốt rồi trừ tỷ lệ hoàn. [[ROAS đơn đã giao]] chỉ tính đơn giao xong, nên mấy ngày đầu luôn thấp. Đừng dựa vào cột này để tắt camp trong {{du_an/msmile/so_thu_qc.py:GIAO_SOM}} ngày đầu.

Hôm nay camp chi quá 150% ngân sách ngày thì chuông báo. Bấm tên camp để xem ở Tra cứu camp. CRM chỉ báo, không tự tắt. CRM chưa biết trang đích của camp còn mở được hay không, camp dẫn ra website thì bạn tự mở thử. Chỉ người làm lần đó hoặc người quản lý dữ liệu mới ghi được vào dòng của sổ.

:::vi-du
Một camp có ROAS 3 ngày là 2,49, hòa vốn 2,79. CRM khuyên giảm từ 240.000đ xuống 170.000đ mỗi ngày. Bạn giảm trên Facebook, đánh dấu Đã làm. Ngày mai xem lại cột 3 ngày.
:::
:::do
Cuối ngày, nhóm Tắt, giảm đã xong hết và tiền ngày mai không vượt mức trần.
:::
