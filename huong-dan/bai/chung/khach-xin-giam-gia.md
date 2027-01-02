---
ten: Khách xin giảm giá
hoi: Khách mặc cả thì sale được quyết tới đâu?
tom: Trong mức quản lý cho phép thì sale tự giảm. Quá mức thì xin duyệt ngay trên đơn, quản lý trả lời một chạm.
ai: sale, truong_nhom, quanly
man: don, viec, cai-dat
tep: loi/web/js/cai-dat.js, loi/web/js/don.js, loi/web/js/viec.js, loi/crm/api_don.py, loi/crm/phieu_giam.py, loi/crm/quyen.py, du_an/msmile/chenh_giam.py, du_an/msmile/web/js/doi-hang.js
tiep: len-don-dung, doc-so-moi-sang
---
Giảm giá không ai kiểm thì lãi mất dần mà không biết mất ở đâu. CRM để sale chủ động trong một mức, phần vượt mức có người duyệt và có lý do.

## Sale làm gì

1. Lên đơn như thường, ghi số tiền giảm ở ô [[Giảm giá]].
2. Trong mức cho phép thì lưu được ngay. Mức này tính chung cho mỗi khách trong một ngày, tách làm hai đơn cũng không được giảm thêm.
3. Quá mức thì ghi lý do rồi bấm [[Xin duyệt]].
4. Quản lý đồng ý thì quay lại đơn và lưu.

:::hinh ban-xin-giam Xin duyệt ngay trên phiếu lên đơn
giam | [[Giảm giá]] | Nhập số tiền muốn giảm cho khách.
bao | Dòng báo màu vàng | Cho biết mức này cần quản lý duyệt. Ghi lý do ở ô ngay dưới.
xin | [[Xin duyệt]] | Gửi cho quản lý. Bấm [[Kiểm tra lại]] để xem đã được duyệt chưa.
:::

## Quản lý làm gì

Phiếu xin giảm hiện ở Việc hôm nay, mục [[Cần bạn quyết]]. Đọc lý do rồi bấm [[Đồng ý]] hoặc [[Từ chối]]. Người không có quyền [[Xem khách và số liệu cả đội]] thì chỉ thấy phiếu của khách mình phụ trách.

## Đổi hàng mà thu thiếu

Dự án có đổi hàng ở CRM thì CRM so giá món trả với món mới. Thu thấp hơn tiền chênh thì phải ghi [[Lý do thu thiếu]], và đơn đổi đứng ở Chờ giao tới khi có người duyệt.

Ví dụ món mới đắt hơn 120.000đ mà chỉ thu thêm 50.000đ: phiếu ghi thu thiếu 70.000đ, kèm lý do. Người duyệt bấm [[Đồng ý]] ở Việc hôm nay, hoặc mở đơn rồi bấm [[Duyệt thu thiếu]]. Đồng ý thì đơn đi tiếp được. Từ chối thì hủy đơn đổi đó rồi tạo lại với tiền đúng.

Người có quyền [[Giảm giá, duyệt xin giảm]] tự tạo đơn đổi thu thiếu thì đơn đi luôn, nhưng vẫn phải ghi lý do.

## Đặt mức và chính sách

Mở Cài đặt, mục Chính sách. Đặt một lần, sale nào cũng theo cùng một mức và trả lời khách giống nhau.

:::hinh ban-chinh-sach Mức sale được tự quyết và câu trả lời chung
giam | [[Sale tự giảm tối đa]] | Tính gộp cho mỗi khách trong một ngày. Để 0 thì đồng nào cũng phải xin duyệt.
nghe | [[Thôi gọi lại hằng ngày sau khi không nghe máy]] | Gọi đủ số lần này mà chưa được thì nhịp gọi giãn ra.
uu | [[Ưu đãi]] | Ghi ưu đãi đang chạy. Sale mở xem được ngay khi đang gọi.
doi | [[Đổi trả]] | Ghi rõ đổi trong mấy ngày, điều kiện gì, để sale không hứa quá.
:::

:::quan-ly
Nên từ chối nếu lý do chỉ là khách đòi. Nên đồng ý nếu giữ được khách mua nhiều lần, hoặc đơn lớn vẫn còn lãi. Người có quyền Giảm giá, duyệt xin giảm thì không bị giới hạn mức, nên chỉ giao quyền này cho ít người.
:::

:::do
Cuối tháng, đơn giảm sâu nào cũng có người duyệt và lý do.
:::

## Sale có giảm quá quy định không

Dự án có quy định giảm giá theo số bộ thì màn Đơn hàng có ô [[Chênh lệch giảm giá]], đứng sau ô Đã hủy. Ô cho biết phần giảm vượt quy định chiếm bao nhiêu phần trăm doanh số chốt.

- Tính theo ngày, nhân viên và các bộ lọc đang xem. Muốn xem riêng một sale thì chọn tên người đó.
- Sale tự xem thì ô tính trên đơn trong danh sách của mình, gồm cả đơn người khác bán cho khách đó. Vì vậy doanh số ở đây có thể khác số Doanh thu bạn bán ở đầu màn.
- Ô chuyển đỏ khi đạt {{du_an/msmile/chenh_giam.py:CANH_BAO}}%. Mức cho phép là dưới {{du_an/msmile/chenh_giam.py:TOI_DA}}%.
- Bấm vào ô để xem số tiền giảm quá, doanh số, bao nhiêu đơn giảm quá và mức giảm theo từng số bộ.
- Trong hộp đó có phần [[Lũy kế]]: cộng dồn từ đầu kỳ (ngày 15) tới ngày cuối đang xem, không quá hôm nay. Ví dụ Kỳ 11 chạy từ 15/12/2026 tới 14/01/2027. Các bộ lọc khác giữ nguyên.

Ví dụ một bộ giá gốc 675.000đ, quy định giảm 5% thì bán 641.000đ. Sale bán 608.000đ thì đơn đó chênh 33.000đ.

Giá sau giảm làm tròn về nghìn đồng: 641.250đ thành 641.000đ, 641.550đ thành 642.000đ. Giá đã bán cũng làm tròn như vậy trước khi so.

Giá gốc là giá cao hơn giữa giá ghi trong đơn và giá ở màn Sản phẩm. Gõ thẳng 608.000đ vào đơn mà không ghi ở ô Giảm giá thì vẫn tính chênh 33.000đ. Vừa tăng giá ở màn Sản phẩm thì đơn bán theo giá cũ cũng bị tính là bán thấp, xem dòng [[Đơn ghi giá món thấp hơn danh mục]] trong hộp chi tiết để soát.

Quà tặng và món không phải bộ thì không được đếm là bộ. Đơn còn món chưa khớp mã thì chưa so được, hộp chi tiết ghi rõ có mấy đơn như vậy.
