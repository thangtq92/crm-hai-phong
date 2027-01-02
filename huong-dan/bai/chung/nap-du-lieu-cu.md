---
ten: Đưa dữ liệu cũ vào và giữ dữ liệu an toàn
hoi: Khách, đơn cũ đang ở Excel, Google Sheet thì đưa vào CRM ra sao?
tom: Xem trước rồi mới nạp, biết cách sao lưu và chỉ xuất tệp khi thật cần.
ai: quanly, giam_doc, marketing
man: nap-so-lieu, cai-dat
tep: du_an/msmile/web/js/nap-so-lieu.js, du_an/msmile/web/js/nap-khach.js, loi/web/js/nhap.js, loi/web/js/cai-dat.js, loi/crm/api_nhap.py, loi/crm/doc_xlsx.py, loi/crm/sao_luu.py, loi/crm/quyen.py
tiep: chia-khach-cu, giu-ban-sao-du-lieu, vi-sao-so-khac-nhau
---
Danh sách khách cũ là tiền đang nằm trong tệp. Đưa vào CRM thì khách được chia người gọi, được nhắc lịch. CRM luôn cho xem trước, nên bạn không sợ nạp nhầm.

## Nhập danh sách khách từ Excel

Vào Cài đặt, mở [[Dữ liệu và sao lưu]], bấm [[Nhập khách]].

:::hinh mkt-nhap Ba bước: chọn nguồn, kiểm tra, nhập
tep | [[Chọn tệp Excel]] | Bấm để chọn, hoặc kéo tệp thả vào khung.
mau | [[Tải tệp mẫu]] | Chưa có tệp thì điền theo mẫu này.
cot | [[Các cột nhận được]] | Mở ra xem CRM hiểu những cột nào. Chỉ cột số điện thoại là bắt buộc.
sheet | [[Google Sheet]] | Bấm để dán link nếu danh sách đang ở Google Sheet.
:::

1. Chọn tệp. Mỗi tệp tối đa {{loi/crm/doc_xlsx.py:TOI_DA_DONG}} dòng, nhiều hơn thì tách ra.
2. Xem phần kiểm tra: bao nhiêu khách mới, bao nhiêu trùng, dòng nào lỗi. Sai cột thì sửa tệp rồi chọn lại.
3. Chọn chia đều cho những ai, mỗi người gọi bao nhiêu khách một ngày, rồi mới nhập.

Tệp dài được gửi từng lượt. Đang nhập mà mất mạng thì phần đã vào vẫn giữ, bấm [[Nhập tiếp]] hoặc chọn lại đúng tệp đó để nhập nốt. Bạn không có quyền [[Giao, chia khách]] thì khách nhập vào đứng tên bạn.

:::luu-y
Chia quá nhiều khách một ngày thì việc dồn lại, không ai gọi hết. Bắt đầu ít, theo kịp rồi tăng.
:::

## Nạp số quảng cáo, đơn, vận đơn cũ

Màn Nạp dữ liệu cũ chỉ hiện ở dự án có bật phần quảng cáo theo mã hàng.

:::hinh mkt-nap Dán link, kiểm tra, rồi nạp
link | [[Link Google Sheet]] | Dán link bảng tính đang dùng. CRM tự nhận phần nào là quảng cáo, đơn, khách.
nap | [[Kiểm tra và nạp]] | Cho xem trước dòng mới, dòng cập nhật, dòng bỏ qua. Bạn đồng ý mới nạp.
rieng | [[Giữ Sheet riêng tư]] | Nên dùng khi bảng có tên, số điện thoại khách. Làm một lần theo hướng dẫn hiện ra.
excel | Nạp bằng Excel | Mở phần này nếu không dùng Google Sheet.
moi | Số mới tới ngày nào | Ngày cũ hơn hôm qua là cần nạp thêm.
su | [[Lịch sử nạp]] | Ai nạp, lúc nào, bao nhiêu dòng, có gì cần xem lại.
:::

Nạp lại số quảng cáo của cùng một ngày thì số mới thay số cũ, không bị cộng hai lần. Bảng vẫn cập nhật hằng ngày thì đặt CRM tự lấy mới mỗi ngày hoặc mỗi giờ.

## Nạp khách và đơn cũ từ một tệp Excel

Phần này chỉ có ở dự án bật sẵn, dành cho người xem được khách cả đội. Dùng khi muốn đưa cả khách lẫn lịch sử mua vào một lần.

1. Ở màn Nạp dữ liệu cũ, mở [[Không dùng Sheet? Nạp bằng tệp Excel]], bấm [[Nạp khách và đơn]].
2. Chọn tệp .xlsx, tối đa 12 MB. Tên các tab phải đúng như hộp ghi.
3. Đọc phần xem trước, rồi bấm [[Nạp vào phần mềm]].
4. Nạp xong, bấm [[Đối chiếu tệp với phần mềm]] để chắc số hai bên khớp nhau.

:::hinh nap-khach-cu Xem trước, chưa ghi gì vào CRM
tep | [[Số dòng trong tệp]] | Mỗi tab đọc được bao nhiêu dòng. Thấy thiếu thì kiểm lại tên tab.
du | [[Dự kiến nạp]] | Bao nhiêu khách mới, khách đã có, đơn sẽ vào.
bo | Đơn không nạp | Từng đơn kèm lý do, để sửa trong tệp rồi nạp lại.
nap | [[Nạp vào phần mềm]] | Bấm khi số đã hợp lý.
:::

Khách đã có thì CRM chỉ điền vào ô đang trống, không sửa chỗ bạn đã ghi. Khách nạp kiểu này chưa tự có việc gọi. Nạp xong thì kiểm giá ở mục Sản phẩm trong Cài đặt, rồi giao khách cho từng người.

## Sao lưu và xuất dữ liệu

:::hinh mkt-dl Phần Dữ liệu và sao lưu trong Cài đặt
luu | [[Sao lưu ngay]] | CRM tự làm mới bản của hôm nay khoảng 2 giờ một lần khi đang mở, giữ {{loi/crm/sao_luu.py:GIU_NGAY}} ngày gần nhất và vài bản theo tuần. Bấm thêm trước khi nhập một tệp lớn.
lay | [[Lấy lại dữ liệu cũ]] | Các bước đưa CRM về bản đã sao lưu. Nhờ người quản trị làm trên máy chủ.
nhap | [[Nhập khách]] | Mở hộp nhập ở phần đầu bài.
xuat | [[Xuất Excel]] | Tải danh sách khách. Chỉ người được cấp quyền mới thấy.
mau | [[Xóa dữ liệu mẫu]] | Xóa khách dùng thử trước khi làm thật, để số liệu đúng. Khách mẫu đã sửa thành khách thật hoặc đã lên đơn thì được giữ.
:::

:::luu-y
Lấy lại bản cũ thì những gì ghi sau lúc sao lưu sẽ không còn. Chỉ làm khi thật cần, và báo cả đội trước.
:::
:::quan-ly
Tệp xuất ra có số điện thoại khách. Đừng gửi qua nhóm chat, dùng xong thì xóa. Chỉ cấp quyền xuất cho người thật sự cần.
:::
:::do
Tổng số khách sau khi nhập khớp với phần kiểm tra, không có khách trùng, và lần sao lưu gần nhất là trong ngày.
:::
