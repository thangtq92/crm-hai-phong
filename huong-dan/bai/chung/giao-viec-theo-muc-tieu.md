---
ten: Đặt mục tiêu quý và giao việc
hoi: Giao việc rồi mà cuối tháng con số vẫn đứng yên thì sao?
tom: Đặt vài con số cần đạt trong quý, giao việc phục vụ đúng con số đó, rồi mỗi tuần nhìn con số có nhích không.
ai: giam_doc, truong_nhom, quanly
man: muc-tieu
tep: trung_tam/muc_tieu.py, trung_tam/mt_so.py, trung_tam/giao_viec.py, trung_tam/web/js/muc-tieu.js, trung_tam/web/js/mt-dat.js, trung_tam/web/js/mt-cay.js, trung_tam/web/js/mt-chi-tiet.js, trung_tam/web/js/mt-ra.js, trung_tam/web/js/giao-viec.js, trung_tam/viec_them.py, trung_tam/viec_bang.py, trung_tam/viec_mau.py, trung_tam/viec_nguoi.py, trung_tam/viec_phan_hoi.py, trung_tam/web/js/viec-chung.js, trung_tam/web/js/viec-giao.js, trung_tam/web/js/viec-phan-hoi.js, trung_tam/web/js/viec-phieu.js, trung_tam/web/js/viec-bang.js, trung_tam/web/js/viec-mau.js
tiep: viec-duoc-giao, nhin-ca-cong-ty
---
Ai cũng bận mà doanh số không tăng, thường vì việc không gắn với con số nào. Màn Mục tiêu và việc nối hai thứ đó lại: mỗi việc phục vụ một kết quả, mỗi kết quả là một con số có đích.

:::luong
Mục tiêu | Điều muốn đạt trong quý, tối đa 3
Kết quả | 2 tới 4 con số cho mỗi mục tiêu
Việc | Giao cho từng người, có hạn
Mỗi tuần | Nhìn con số, đổi việc nếu số không nhích
:::

## Chưa biết bắt đầu từ đâu thì làm theo mẫu

Tab [[Mẫu làm theo]] có 4 mục tiêu mẫu. Mỗi mục tiêu có sẵn kết quả, việc cho từng vị trí, việc con và việc cần làm.

:::hinh gv-mau Mục tiêu và việc mẫu
nhip | Nhịp làm việc | Đầu quý, thứ Hai, hằng ngày, thứ Sáu làm gì.
chon | Chọn mục tiêu mẫu | Bấm để đổi sang mục tiêu khác.
viec | Việc mẫu | Bấm để xem thế nào là xong, việc con và việc cần làm.
dung | [[Giao việc theo mẫu này]] | Mở phiếu đã điền sẵn. Bạn chọn người làm rồi mới giao.
:::

Chủ hệ thống và Giám đốc có thêm nút [[Đặt mục tiêu theo mẫu]]. Con số trong mẫu là ví dụ, nhớ sửa đích cho hợp với mình.

## Bước 1: Đặt mục tiêu quý

Chủ hệ thống và Giám đốc đặt được. Mở tab [[Mục tiêu]], bấm [[Đặt mục tiêu]].

:::hinh gv-dat Đặt một mục tiêu cùng các kết quả
ten | [[Mục tiêu]] | Nói điều muốn đạt bằng lời, chưa cần con số.
nguon | [[Lấy số từ đâu]] | Chọn số CRM tự lấy, hoặc [[Nhập tay]].
dau | Đầu quý và đích | CRM điền sẵn mức quý trước nếu có. Đích thấp hơn đầu quý cũng được, ví dụ tỷ lệ hoàn.
ai | [[Người đứng tên]] | Mỗi kết quả một người chịu trách nhiệm.
goi | Dòng gợi ý | Cách tính và số quý trước, để đặt đích vừa sức.
:::

CRM tự lấy được: doanh số, số đơn bán, khách mới, doanh số từ khách mua lại, tỷ lệ đơn hoàn và hủy, việc chăm khách làm đúng hẹn, khách đã mua quay lại mua tiếp. Con số khác, như số video, thì người đứng tên tự nhập.

:::vi-du
Mục tiêu quý: bán được nhiều hơn cho khách đã mua. Ba kết quả: khách quay lại mua tiếp từ 8% lên 20%, việc chăm khách đúng hẹn từ 60% lên 90%, có 30 video khách thật chia sẻ.
:::

## Bước 2: Nhìn kết quả có kịp nhịp không

:::hinh gv-muc-tieu Mục tiêu của quý
vong | Phần trăm mục tiêu | Trung bình của các kết quả đã có số.
thanh | Thanh và vạch đứng | Thanh là phần đường đã đi. Vạch là thời gian của quý đã qua. Thanh chưa tới vạch là đang chậm.
nhan | Nhãn nhịp | Kịp nhịp, Hơi chậm hoặc Chậm nhiều.
viec | Số việc | Bấm vào kết quả để xem các việc đang làm cho nó.
giao | [[Giao việc]] | Giao thêm việc cho đúng kết quả này.
:::

Tab [[Mục tiêu]] có hai cách xem:

- [[Cây mục tiêu]]: mục tiêu của công ty ở trên, phần của từng dự án, phòng, người nằm bên dưới. Bấm một mục tiêu để xem mỗi ngày còn cần bao nhiêu, ước tính cuối kỳ và phần chia xuống còn thiếu bao nhiêu so với đích chung.
- [[Theo tuần]]: mục tiêu nào chậm, ai chưa rà, tuần tới làm gì. Dùng bảng này để họp đầu tuần.

Mục [[Cần xử lý]] gom chỗ CRM thấy chưa ổn, như chậm nhiều so với nhịp hoặc có con số mà chưa có việc nào phục vụ.

Phần trăm tính theo con số kết quả, không theo số việc đã làm. Xong hết việc mà số không nhích nghĩa là chọn sai việc, cần đổi cách làm.

Số tự lấy cập nhật khoảng 10 phút một lần. Hết quý, CRM cập nhật thêm {{trung_tam/mt_so.py:THEM_NGAY}} ngày vì đơn cuối quý còn có thể hoàn.

:::quan-ly
Điểm mục tiêu không tính vào lương. Gắn vào lương thì mọi người sẽ xin đặt đích thấp cho chắc.
:::

## Bước 3: Giao việc

Trưởng nhóm giao cho người mình quản lý trong hồ sơ nhân viên. Giám đốc và Chủ hệ thống giao cho mọi người. Bấm [[Giao việc]] ở góc trên, hoặc ở mục [[Việc được giao]] trong Chat nội bộ. Nhân viên không có nút này.

:::hinh gv-giao Phiếu giao một việc
viec | [[Việc chính]] | Một việc cụ thể, làm xong trong vài ngày.
ai | [[Người phụ trách chính]] | Một người nhận việc, báo xong và chịu hạn.
phoi | [[Người phối hợp]] | Chọn bao nhiêu người cũng được, tối đa {{trung_tam/viec_nguoi.py:PHOI}}. Họ xem, bình luận, tích việc cần làm và gửi tệp.
xong | [[Thế nào là xong]] | Điều nhìn vào là biết xong hay chưa. Phần này giúp đỡ cãi nhau nhất.
buoc | [[Việc cần làm]] | Bấm Enter để thêm dòng, hoặc dán cả danh sách. Người làm tích từng dòng.
con | [[Việc con]] | Việc lớn thì chia cho từng người, mỗi người một phần.
tep | [[Ảnh, link đính kèm]] | Tối đa {{trung_tam/viec_nguoi.py:ANH}} ảnh và {{trung_tam/viec_nguoi.py:LINK}} link. Video thì dán link.
kq | [[Giúp kết quả nào của mục tiêu]] | Chọn con số mà việc này sẽ đẩy lên.
uu | [[Ưu tiên của tuần]] | Mỗi người tối đa {{trung_tam/giao_viec.py:UU_TIEN}} việc ưu tiên một tuần. Đủ rồi thì phải hạ bớt một việc.
duyet | [[Xong thì chờ duyệt]] | Tắt đi thì người làm tự đánh dấu xong.
:::

Chọn người xong, bấm [[Xong, đã chọn]] ở cuối danh sách để thu gọn lại. Chọn nhầm thì bấm lần nữa vào tên đó để bỏ.

### Việc con hay việc cần làm?

| Dùng | Khi nào |
|---|---|
| Việc cần làm | Một nhóm cùng làm chung, chỉ cần nhớ đủ các đầu việc |
| Việc con | Mỗi người một phần, có hạn và báo xong riêng |

- Việc cha chỉ báo xong được khi mọi việc con đã xong. Hạn việc con không sau hạn việc cha.
- Hủy việc cha thì các việc con chưa xong cũng hủy theo.
- Quên chia lúc giao thì mở phiếu việc, bấm [[Thêm việc con]].

## Bước 4: Theo dõi và duyệt

:::hinh gv-cot Bảng việc, xếp theo hạn
so | Các ô số | Bấm một ô để xem danh sách đúng nhóm việc đó.
tim | Ô tìm | Gõ tên việc, không cần dấu, hoặc mã như V12.
xep | Cách xếp | Theo hạn, theo bước, theo ưu tiên hoặc theo người.
loc | [[Bộ lọc]] | Lọc người làm, người giao, mục tiêu, hoặc ẩn việc con.
sua | Cần sửa | Việc từng bị trả lại, kèm lý do.
duyet | [[Duyệt]] hoặc [[Trả lại]] | Trả lại phải ghi cần sửa gì, người làm nhận chuông.
:::

### Chia sẻ việc cho người khác

Mở phiếu, bấm biểu tượng chia sẻ ở góc trên, chọn người hoặc nhóm chat. Họ nhận một thẻ việc trong chat, mở ra xem và bình luận được, không đổi được hạn hay người làm. Muốn dừng thì bấm [[Thôi chia sẻ]].

Biểu tượng bên cạnh để chép link. Người mở link vẫn phải có quyền xem việc đó.

Tab [[Tổng hợp]] dành cho người quản lý: hôm nay cần làm gì, ai đang trễ, ai xong nhiều, bao nhiêu việc xong đúng hạn.

- Việc ai giao thì người đó duyệt. Giám đốc và Chủ hệ thống duyệt được mọi việc.
- Việc nhân viên tự đề xuất thì quản lý trực tiếp duyệt, không ai tự duyệt việc của mình. Người giao đã nghỉ thì cũng chuyển sang quản lý trực tiếp.
- Bấm vào tên việc để mở phiếu: xem tiến độ, trao đổi, sửa, hủy, hoặc xem ai đã làm gì lúc nào. Muốn đổi người làm thì hủy rồi giao lại.

## Việc giao rồi có ai trả lời không?

Người được giao phải phản hồi trong 30 phút giờ làm. Nghỉ trưa, ngày nghỉ và đơn nghỉ đã duyệt không tính. Giao việc lúc 9 giờ tối thì tính từ đầu giờ làm hôm sau.

Tính là đã phản hồi: bấm [[Nhận việc]], viết bình luận, xin lùi hạn; việc trong chat thì thả icon 👀 hoặc trả lời tin đó.

:::hinh gv-phan-hoi Tab Phản hồi việc
thang | Tháng | Xem lại các tháng trước.
so | Các ô số | Bao nhiêu việc được phản hồi đúng hạn, bao nhiêu lần chậm.
ai | Từng người | Bấm vào một người để chỉ xem các lần chậm của họ.
bo | [[Bỏ lần này]] | Người đó có lý do chính đáng thì bỏ, phải ghi lý do.
:::

Còn 10 phút CRM nhắc người được giao. Quá hạn thì báo cả hai bên và ghi một lần chậm. Từ 3 lần trong một tháng thì vào nhóm chậm nhiều lần. Giám đốc và Chủ hệ thống đổi được số phút, số lần ở nút [[Đặt hạn]].

:::luu-y
Số lần chậm mới dùng để theo dõi. CRM chưa tự trừ lương hay KPI.
:::

## Ai xem được gì

| Nội dung | Ai thấy |
|---|---|
| Mục tiêu và phần trăm | Cả công ty |
| Con số của một dự án | Người thuộc dự án, người đứng tên, Chủ hệ thống |
| Việc của một người | Chính họ, quản lý của họ, người giao, Giám đốc, Chủ hệ thống |
| Việc có người phối hợp, việc được chia sẻ | Thêm những người đó |
| Việc giao cho một nhóm chat | Thêm mọi người trong nhóm đó |
| Việc cha, việc con | Người làm việc này xem được việc kia |

:::luu-y
Nhân viên chưa có người quản lý trong hồ sơ thì chỉ Giám đốc và Chủ hệ thống giao việc được. Vào màn Nhân viên để chọn quản lý cho họ.
:::
