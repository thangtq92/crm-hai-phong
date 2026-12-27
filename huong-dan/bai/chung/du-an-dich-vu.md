---
ten: Làm dự án cho công ty khác
hoi: Nhận làm dự án cho khách là công ty, theo dõi ai làm, ai duyệt, trễ ở đâu bằng cách nào?
tom: Tạo dự án loại Dịch vụ, ghi từng hạng mục phải giao, gán người làm và hạn. Mỗi hạng mục đi qua hai lần duyệt, nhìn một màn là biết đang chờ ai.
ai: quanly, giam_doc, truong_nhom, marketing
man: ke-hoach, cho-duyet, tri-thuc
tep: trung_tam/web/js/du-an-dv.js, trung_tam/web/js/du-an.js, trung_tam/web/js/tong-quan.js, trung_tam/viec_dv.py, trung_tam/du_an_dv.py, loi/crm/dv_quyen.py, loi/crm/dich_vu.py, loi/crm/api_dich_vu.py, loi/crm/api_tri_thuc.py, loi/web/js/dv-chung.js, loi/web/js/dv-ke-hoach.js, loi/web/js/dv-duyet.js, loi/web/js/dv-tri-thuc.js, loi/web/js/dv-tong-quan.js
tiep: giao-viec-theo-muc-tieu, viec-duoc-giao, tai-khoan-du-an
---
Làm cho khách là công ty thì không có đơn hàng hay doanh số mỗi ngày. Điều cần biết là: còn phải giao những gì, ai đang làm, phần nào chờ duyệt và chờ từ bao giờ. Dự án loại Dịch vụ có bộ màn riêng cho việc này. Tài khoản, chấm công, thông báo vẫn dùng chung.

## Tạo dự án

Chủ hệ thống mở màn Dự án, bấm [[Tạo dự án]] và chọn loại trước.

:::hinh dv-loai Chọn loại dự án
le | [[Bán lẻ]] | Bán sản phẩm cho người mua, có khách, đơn, quảng cáo.
dv | [[Dịch vụ cho công ty khác]] | Làm theo kế hoạch, giao người làm, hai bên duyệt.
tiep | [[Tiếp]] | Loại dự án tạo xong không đổi được, nên chọn đúng từ đầu.
:::

Các bước còn lại:

1. **Tên và khách hàng.** Tên khách hiện ở bước khách duyệt. Khách có đội cùng làm thì ghi vào [[Đội làm phía khách]].
2. **Giai đoạn.** Mỗi giai đoạn một dòng, có ngày bắt đầu và kết thúc. Chưa rõ ngày thì để trống.
3. **Hạng mục.** Gõ từng dòng, hoặc bấm [[Dán từ Excel]] với bốn cột Tên, Giai đoạn, Loại, Hạn. Hạn ghi ngày/tháng/năm. Bỏ tích [[Khách duyệt]] ở hạng mục nội bộ.
4. **Người tham gia.** Chọn người và vai trò.
5. **Xem lại** rồi bấm [[Tạo dự án]]. Muốn tập dùng trước thì bật [[Nhập dữ liệu mẫu để dùng thử]]: có thêm hạng mục mẫu ở đủ các bước duyệt, xóa sạch được trong Cài đặt.

| Vai trò | Làm được gì |
|---|---|
| [[Quản lý dự án]] | Toàn quyền, gồm phân quyền |
| [[Người duyệt]] | Lập kế hoạch, giao việc, duyệt, ghi kết quả khách duyệt |
| [[Nhân viên làm]] | Chỉ thấy phần được giao, gửi duyệt |
| [[Kế toán]] | Xem tiến độ, không sửa |

## Lập kế hoạch và giao người làm

:::hinh dv-ke-hoach Màn Kế hoạch và hạng mục
loc | Hàng ô trạng thái | Vừa đếm vừa lọc. Bấm [[Trễ hạn]] để xem ngay phần đang chậm.
tim | Ô tìm và bộ lọc | Lọc theo giai đoạn, người làm, loại.
gd | [[Giai đoạn]] | Thêm, sửa, bỏ giai đoạn.
them | [[Thêm hạng mục]] | Ghi tên, thế nào là xong, người làm, hạn.
dong | Một hạng mục | Bấm vào để xem chi tiết, lịch sử và các nút duyệt.
:::

Chọn người làm xong, CRM tự tạo một phiếu trong Việc của tôi của người đó và báo chuông. Đổi hạn hay đổi người trong kế hoạch thì phiếu đổi theo. Người làm có thể bấm ngay trên phiếu, không cần mở dự án.

:::luu-y
Người giữ quyền lập kế hoạch giao được cho mọi thành viên của dự án, kể cả người không phải nhân viên dưới quyền mình. Vì vậy chỉ cho vai [[Người duyệt]] với người thật sự điều phối dự án.
:::

## Hai lần duyệt

:::luong
Người làm | Gửi duyệt, kèm link bản làm
Hải Phong duyệt | Đạt thì chuyển sang chờ khách. Chưa đạt thì trả lại, ghi rõ cần sửa gì
Khách duyệt | Khách chưa đăng nhập CRM. Người của Hải Phong ghi tên người duyệt bên khách và ngày duyệt
Xong | Tính vào tiến độ dự án
:::

:::hinh dv-duyet Màn Chờ duyệt
hp | Chờ Hải Phong | Phần nội bộ phải xem. Cái chờ lâu nhất nằm trên cùng.
khach | Chờ khách | Phần đã gửi khách, cần nhắc khách trả lời.
viec | Nút duyệt và trả lại | Trả lại thì phải ghi lý do, người làm đọc được ngay trên phiếu.
:::

:::do
Mỗi sáng mở màn Chờ duyệt. Hàng Chờ Hải Phong trống nghĩa là không ai bên mình đang giữ chân dự án.
:::

## Kho tri thức

Nơi cả đội dùng chung một bản, để không ai viết sai về khách:

- Tài liệu: link tới bản gốc.
- Số liệu: số nào được dùng và lấy từ đâu. Số chưa rõ nguồn thì để chờ, đừng đưa vào bài.
- Câu cấm: những câu khách không cho viết. Dán bài vào ô [[Soi trước khi gửi khách]] rồi bấm [[Soi câu cấm]]. Máy chỉ bắt đúng câu đã ghi, người duyệt vẫn phải đọc lại.

## Nhìn mọi dự án dịch vụ cùng lúc

:::hinh dv-tong-quan Khối Dự án dịch vụ ở Tổng quan công ty
tien | [[Tiến độ]] | Số hạng mục xong trên tổng số.
hp | [[Chờ Hải Phong duyệt]] | Việc đang nằm ở phía mình.
tre | [[Trễ hạn]] | Đã quá hạn mà chưa xong.
vao | [[Vào]] | Mở thẳng dự án.
:::

Số ở khối này là số lúc đang xem, không theo kỳ chọn ở đầu trang. Dự án dịch vụ không cộng vào doanh số công ty.
