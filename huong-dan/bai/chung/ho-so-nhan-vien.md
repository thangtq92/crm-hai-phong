---
ten: Quản lý hồ sơ nhân viên
hoi: Nhận người mới, ký hợp đồng, cho nghỉ việc thì làm gì trong CRM?
tom: Một chỗ giữ hồ sơ, vị trí, hợp đồng, thiết bị. CRM nhắc trước khi hợp đồng hoặc thử việc hết hạn.
ai: quanly
man: nhan-vien
tep: trung_tam/ns_ho_so.py, trung_tam/ns_kiem_nhiem.py, trung_tam/ns_chuc_danh.py, trung_tam/ns_tep.py, trung_tam/ns_nen.py, trung_tam/web/js/ns-ho-so.js, trung_tam/web/js/ns-chuc-danh.js, trung_tam/nguoi_moi.py, trung_tam/web/js/nguoi-moi.js
tiep: chot-cong-tinh-luong, ai-xem-duoc-gi
---
Hợp đồng hết hạn không ai hay, người nghỉ rồi mà tài khoản vẫn mở. Màn Nhân viên gom những việc đó lên đầu trang để bạn xử lý trước. Màn này dành cho Quản trị nhân sự và Chủ hệ thống.

## Mở màn, nhìn chỗ nào trước

:::hinh ns-nv-ds Xử lý hết khối Cần xử lý rồi mới xem danh sách
can | [[Cần xử lý]] | Hợp đồng, thử việc sắp hết hạn và việc nhận người, nghỉ việc còn dở. Bấm nút bên phải để làm luôn.
tab | Nhóm nhân viên | Đang làm, thử việc, sắp hết hạn, đã nghỉ. Có người chưa tới ngày vào làm thì thêm ô Sắp vào. Bấm một ô để lọc.
tim | Ô tìm | Gõ tên, mã hoặc số điện thoại.
nguoi | Một nhân viên | Bấm vào dòng để mở hồ sơ.
phong | [[Phòng ban]] | Thêm phòng, chọn trưởng phòng.
chuc | [[Chức danh]] | Danh sách chức danh theo cấp bậc, ai đang giữ.
them | [[Thêm nhân viên]] | Tạo hồ sơ cho người mới.
:::

Cột [[Dự án phụ trách]] cho biết mỗi người đang ở những dự án nào. Người chưa có tài khoản hoặc chưa được thêm vào dự án thì ô này trống.

Trên điện thoại, khung Cần xử lý được thu gọn. Bấm nút có con số cạnh tên màn để mở. Phòng ban và Chức danh nằm chung một nút hình tòa nhà.

CRM nhắc hợp đồng và thử việc trước {{trung_tam/ns_nen.py:CAI_DAT[nhac_hd]}} ngày.

Ô Nhân sự AI liệt kê nhân sự AI của bốn phòng Công nghệ, Marketing, Media, Quảng cáo: tên, vai, phụ trách việc gì, ai duyệt. Phòng Công nghệ có số việc đang mở và đã xong, ba phòng kia có số chỗ kẹt đã báo cho người phụ trách trong 30 ngày. Đội này không tính lương, không chấm công, không tính vào quân số.

## Nhận người mới

Tạo tài khoản CRM thì hồ sơ có luôn, chỉ cần mở ra điền tiếp phòng, quản lý, ngày vào làm. Người chưa cần tài khoản thì bấm [[Thêm nhân viên]].

:::hinh ns-nv-them Những ô ảnh hưởng tới chấm công, đơn từ và phép
tk | [[Tài khoản CRM]] | Nối với tài khoản của người đó. Chưa nối thì họ chưa tự chấm công, gửi đơn được.
phong | [[Phòng chính]] | Người chưa chọn quản lý riêng thì theo trưởng phòng.
chuc | [[Chức danh]] | Chọn trong danh sách chung. Chưa có thì thêm ở nút Chức danh.
ql | [[Quản lý trực tiếp]] | Người này duyệt đơn và xem công.
vao | [[Ngày vào làm]] | Phép năm tính từ ngày này, nhập cho đúng. Rơi vào tháng đã chốt công thì CRM nhắc ngay khi lưu.
cham | [[Phải chấm công hằng ngày]] | Bỏ chọn với người không cần chấm công.
viec | Việc nhận người mới | Để chọn thì CRM tạo sẵn các việc cần làm, khỏi quên.
:::

Nối với tài khoản thì [[Email]], [[Ngày sinh]] đã khai ở tài khoản tự điền vào hồ sơ. Sau đó nhân viên tự sửa hai ô này được.

Người mới làm ở hai phòng thì bấm [[Kiêm nhiệm phòng khác]] ngay trong phiếu này.

## Đón người mới trong 30 ngày đầu

Mở Trang của tôi, xem tấm [[Người mới]]. Tấm này chỉ hiện khi có người mới, hoặc có hồ sơ thiếu ngày vào làm. Quản lý trực tiếp, Quản trị nhân sự và Chủ hệ thống bấm được. CRM không tự bắt đầu cho ai.

1. Xem lại ngày vào làm. CRM tính ngày 1, 7, 14, 30 từ ngày này. Người đã làm lâu mà ngày vào trùng ngày lập hồ sơ thì sửa hồ sơ trước, đừng bấm.
2. Bấm [[Bắt đầu]], chọn người đi kèm. Chỉ bấm được trong {{trung_tam/nguoi_moi.py:HAN}} ngày đầu.
3. Bấm [[Giao việc đầu tiên]]. Chọn việc nhỏ, làm xong được trong tuần đầu.

Người đi kèm nhận một tin báo và không được thêm quyền xem nào. Muốn đổi người thì bấm nút ba chấm, chọn [[Đổi người đi kèm]]. Người đi kèm nghỉ việc thì dòng của người mới ghi "đã nghỉ việc, cần đổi người", bạn đổi sớm. Bắt đầu nhầm thì cũng ở đó, chọn [[Dừng theo dõi]].

Từ ngày 30, người mới viết một điều nên sửa ở công ty. Chỉ người viết, Quản trị nhân sự và Chủ hệ thống đọc được. Quản lý trực tiếp chỉ thấy là đã viết.

## Danh sách chức danh

Cả công ty dùng chung một danh sách, nên cùng một việc không còn mỗi nơi ghi một kiểu. Có sẵn bảy chức danh từ Giám đốc tới Cộng tác viên, xếp theo năm cấp bậc.

:::hinh ns-chuc-danh Bấm Chức danh ở đầu màn Nhân viên
them | [[Thêm chức danh]] | Đặt tên, chọn cấp bậc. Chỉ một phòng dùng thì chọn phòng đó.
cap | Cấp bậc | Cấp 1 cao nhất. Trong ô chọn, chức danh xếp theo thứ tự này.
nguoi | Ai đang giữ | Số người và tên, gồm cả người kiêm nhiệm.
sua | [[Sửa]] | Đổi tên thì mọi hồ sơ đang giữ đổi theo. Ngừng dùng thì người đang giữ vẫn giữ, chỉ không chọn mới được.
xep | [[Xem và xếp]] | Hiện khi còn tên gõ tay từ trước.
:::

Lần đầu dùng, bấm [[Xem và xếp]]. Mỗi tên gõ tay là một dòng, chọn giữ tên đó hay đổi sang chức danh có sẵn, rồi bấm [[Lưu cách xếp]]. Chưa bấm thì chưa hồ sơ nào đổi.

:::luu-y
Chức danh chỉ để gọi tên và xếp cấp. Đặt ai làm Giám đốc cũng không mở thêm quyền trong CRM, quyền đổi ở màn Tài khoản.
:::

## Một người làm ở nhiều phòng

Mỗi người có một vị trí chính và có thể kiêm nhiệm thêm tới {{trung_tam/ns_kiem_nhiem.py:TOI_DA}} vị trí, ở phòng khác hoặc cùng phòng với chức danh khác.

:::hinh ns-kiem-nhiem Khối Vị trí nằm đầu hồ sơ
chinh | Vị trí chính | Công, lương và người duyệt đơn tính theo dòng này.
kn | [[Kiêm nhiệm]] | Phòng, chức danh làm thêm và ngày bắt đầu.
doi | [[Đặt làm chính]] | Đổi hai vị trí cho nhau. Vị trí chính cũ thành kiêm nhiệm.
sua | Nút ba gạch | Sửa, hoặc thôi kiêm nhiệm.
them | [[Thêm kiêm nhiệm]] | Chọn phòng, chọn chức danh, chọn ngày bắt đầu. Biết ngày hết thì điền luôn.
:::

| Việc | Tính theo |
|---|---|
| Sĩ số, ngày công, lương | Phòng chính, đếm một lần |
| Duyệt đơn, xem công | Quản lý của vị trí chính |
| Lọc danh sách, bảng công theo phòng | Hiện cả người kiêm nhiệm, có nhãn riêng |
| Thông báo gửi theo phòng | Người kiêm nhiệm cũng nhận, mỗi người một lần |

:::luu-y
Đổi vị trí chính thì quản lý trực tiếp vẫn là người cũ. Cần đổi thì bấm [[Sửa]] để chọn lại.
:::

## Hợp đồng, thiết bị, việc cần làm

:::hinh ns-nv-mo Mỗi hồ sơ có năm mục
nhac | Lời nhắc | Sắp hết hạn thì hiện ngay đầu hồ sơ, kèm nút xử lý.
tab | Năm mục | Thông tin, hợp đồng, tài liệu, tài sản, việc cần làm.
tin | Thông tin công việc | Phòng, quản lý, ca làm, ngày phép.
sua | [[Sửa]] | Đổi phòng, chức danh, quản lý, ca làm.
khac | Nút ba gạch | Ghi nghỉ việc nằm ở đây.
:::

- Hết thử việc: bấm [[Chuyển chính thức]].
- Hợp đồng sắp hết: mở mục Hợp đồng, bấm [[Gia hạn, ký mới]]. Hợp đồng cũ vẫn được giữ.
- Giao máy, điện thoại: mở mục Tài sản, bấm [[Giao thiết bị]]. Nhận lại thì bấm [[Ghi đã trả]].

## Tải tệp Word, Excel, PDF vào hồ sơ

1. Mở hồ sơ. Hợp đồng lao động thì vào mục Hợp đồng, bấm [[Tải tệp lên]] ngay dưới hợp đồng đó. Giấy tờ khác thì vào mục [[Tài liệu]].
2. Chọn một hoặc nhiều tệp. Tải xong, bấm tên tệp để lấy về máy.
3. Tải nhầm thì bấm hình thùng rác cạnh tệp.

| Tệp nằm ở | Ai xem được |
|---|---|
| Mục Hợp đồng | Quản trị nhân sự, Chủ hệ thống và chính nhân viên đó |
| Mục Tài liệu | Chỉ Quản trị nhân sự và Chủ hệ thống |

:::luu-y
Mỗi tệp tối đa {{loi/crm/kho_tep.py:TOI_MB}} MB. Tệp nặng hơn thì CRM cảnh báo, ghi rõ tên và dung lượng, và không tải tệp đó lên. Nén lại hoặc tách nhỏ rồi tải lại. Tệp có macro hoặc đang đặt mật khẩu mở cũng không nhận.
:::

## Khi có người nghỉ việc

1. Mở hồ sơ, bấm nút ba gạch, chọn [[Ghi nghỉ việc]].
2. Nhập ngày làm việc cuối và lý do. Người đó đang quản lý ai thì chọn người thay.
3. Vào [Tài khoản](tai-khoan-du-an), chia lại khách người đó đang giữ trước khi hết ngày cuối.
4. Mở mục Việc cần làm, làm lần lượt: thu thiết bị, khóa tài khoản, bàn giao. Còn thiết bị chưa ghi trả thì chưa đánh dấu xong việc thu thiết bị được. Tài khoản còn mở thì chưa đánh dấu xong việc khóa tài khoản được.

:::luu-y
Hết ngày làm việc cuối, từ 0 giờ hôm sau tài khoản CRM của người đó tự khóa, đang mở CRM cũng bị thoát. Chọn ngày đã qua thì khóa ngay. CRM không tự chia khách cho ai: còn khách thì Chủ hệ thống và Quản trị nhân sự nhận chuông kèm số khách cần chia lại.
:::

CRM không tự khóa Chủ hệ thống duy nhất. Quản trị nhân sự ghi nghỉ việc cho một Chủ hệ thống thì CRM chỉ báo Chủ hệ thống, không khóa. Người đã ghi nghỉ từ trước khi có tính năng này: Chủ hệ thống nhận danh sách trước, {{trung_tam/ns_nghi_khoa.py:CHO_CU}} giờ sau mới khóa.

### Ghi nhầm nghỉ việc, hoặc người cũ quay lại

Mở hồ sơ ở nhóm đã nghỉ, bấm nút ba gạch, chọn [[Ghi đi làm lại]].

:::hinh ns-di-lam-lai Chọn ngày đi làm lại
ngay | [[Đi làm lại từ ngày]] | Ngày đầu tiên người đó làm trở lại.
nham | Ba cách CRM tính | CRM tự chọn theo ngày bạn vừa điền.
luu | Lưu | Lưu xong thì xem lại người quản lý và mở khóa tài khoản CRM.
:::

Ghi đi làm lại trước ngày tài khoản tự khóa thì không bị khóa. Đã khóa rồi thì vào Tài khoản bấm [[Mở khóa]]. Chưa ghi đi làm lại thì không mở khóa được.

- Ghi nhầm thì chọn ngày liền sau ngày làm cuối. CRM coi như chưa nghỉ.
- Nghỉ trong {{trung_tam/ns_ho_so.py:NGHI_NGAN}} ngày thì khoảng giữa thành nghỉ không lương, ngày vào làm giữ nguyên.
- Nghỉ lâu hơn thì tính là đợt làm mới. Ngày vào làm đổi theo ngày bạn chọn.
- Tháng có ngày đi làm lại đã chốt công thì mở chốt trước.
- Nghỉ lâu mà còn tháng đi làm chưa chốt công thì chốt tháng đó trước.
- Vị trí kiêm nhiệm đã kết thúc lúc nghỉ. Còn làm thì thêm lại.

:::do
Ô Cần xử lý không còn dòng nào quá hạn.
:::
