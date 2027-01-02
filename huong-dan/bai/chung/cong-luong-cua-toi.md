---
ten: Xem phiếu lương và hồ sơ của mình
hoi: Lương tháng này tính ra sao, sai thì báo ai?
tom: Phiếu lương ghi rõ từng dòng cộng, từng dòng trừ. Hồ sơ của tôi giữ số điện thoại, hợp đồng, ngày phép.
ai: moi_nguoi
man: phieu-luong, ho-so-toi
tep: trung_tam/ns_luong.py, trung_tam/ns_luong_soat.py, trung_tam/web/js/ns-luong.js, trung_tam/web/js/ns-ho-so.js, loi/web/js/thong-tin-toi.js
tiep: cham-cong, don-tu
---
Nhận lương mà không biết vì sao ra con số đó thì dễ sinh nghi ngờ. Phiếu lương trong CRM ghi cách tính từng dòng, bạn tự đối chiếu được.

## Đọc phiếu lương

Mở màn Phiếu lương, chọn tháng. Phiếu chỉ hiện sau khi Giám đốc duyệt lương tháng đó. Bạn chỉ thấy phiếu của mình. Ô trên cùng là số bạn thực nhận, thanh màu cho biết tổng thu nhập đã chia vào đâu.

:::hinh ns-phieu Đọc từ trên xuống: phần cộng, phần trừ, rồi số thực lĩnh
tra | Tình trạng trả | Đã trả ngày nào, hay đã duyệt và đang chờ trả.
linh | Số tiền nhận | Bằng đúng dòng Thực lĩnh ở cuối phiếu.
cong | [[Lương theo công]] | Lương tháng chia công chuẩn cả tháng, nhân số công của bạn.
bh | [[Bảo hiểm]] | Dòng nhỏ ghi mức đóng và từng phần trăm.
thue | [[Thuế thu nhập cá nhân]] | Dòng nhỏ ghi thu nhập chịu thuế và mức giảm trừ.
cuoi | [[Thực lĩnh]] | Tổng thu nhập trừ các khoản trừ.
:::

:::vi-du
Lương tháng 10.000.000đ, tháng có 27 công chuẩn, chị Lan có 26 công. Lương theo công là 10.000.000 chia 27 nhân 26, ra 9.629.630đ.
:::

Vào làm hay nghỉ việc giữa tháng cũng chia cho công chuẩn của cả tháng. Dòng [[Làm thêm giờ]] lấy lương tháng chia số giờ làm của tháng, nhân số giờ làm thêm, nhân hệ số.

Làm thêm vào ngày lễ trùng ngày nghỉ tuần thì CRM đang tính theo mức ngày nghỉ, tới khi kế toán xác nhận mức ngày lễ. Tháng đó có giờ làm thêm như vậy thì hỏi Kế toán đã xác nhận chưa.

## Khi thấy số chưa đúng

1. Xem số công trên phiếu trước. So với lịch ở màn Chấm công của tháng đó.
2. Báo Kế toán, nói rõ tên dòng cần xem lại, ví dụ dòng Lương theo công.
3. Lương được sửa và duyệt lại thì phiếu mới hiện lại.

## Hồ sơ của tôi

:::hinh ns-ho-so-toi Phần liên hệ bạn tự sửa, phần công việc thì báo nhân sự
phep | Phép năm | Còn mấy ngày, đã duyệt mấy ngày.
sua | [[Sửa]] | Đổi số điện thoại, email, ngày sinh, địa chỉ, người liên hệ khẩn.
khan | [[Người liên hệ khẩn]] | Nên có. Công ty gọi số này khi bạn gặp chuyện.
hd | [[Hợp đồng]] | Loại hợp đồng, ngày hết hạn. Có tệp thì bấm tên tệp để tải bản của mình về.
ts | [[Thiết bị đang giữ]] | Những thứ công ty giao cho bạn. Thiếu hoặc thừa thì báo ngay.
:::

Còn thiếu số điện thoại, địa chỉ hay người liên hệ khẩn thì có dòng nhắc màu vàng. Bấm Sửa để điền.

Sai phòng, chức danh, ngày vào làm hay quản lý trực tiếp thì báo Quản trị nhân sự sửa. Ngày vào làm sai có thể làm sai số ngày phép.

## Đổi avatar, mật khẩu

Bấm tên của bạn ở góc màn hình, chọn [[Thông tin của tôi]]. Trên điện thoại, trong dự án thì bấm Thêm rồi bấm hình người cạnh tên bạn.

:::hinh ns-thong-tin-toi Hộp Thông tin của tôi
anh | Chọn ảnh | Đổi avatar.
ten | [[Email]] | Nơi nhận thư nhắc của công ty.
ngay | [[Ngày sinh]] | Chọn trên lịch hoặc gõ thẳng.
mk | [[Đổi mật khẩu]] | Mở hộp nhập mật khẩu đang dùng và mật khẩu mới.
luu | [[Lưu]] | Bấm thì thay đổi mới được ghi.
:::

- Muốn đổi avatar thì bấm Chọn ảnh, rồi Lưu.
- Sửa [[Email]], [[Ngày sinh]], [[Giới tính]] ngay trong hộp đó.
- Muốn đổi mật khẩu thì bấm [[Đổi mật khẩu]], nhập mật khẩu đang dùng rồi nhập mật khẩu mới. Các máy khác đang vào sẽ bị đăng xuất.

[[Tên đăng nhập]] là email hoặc số điện thoại của bạn, chỉ quản trị nhân sự đổi được.

:::do
Số điện thoại và người liên hệ khẩn đúng, số công trên phiếu khớp với lịch công.
:::
