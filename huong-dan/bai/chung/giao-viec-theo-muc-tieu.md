---
ten: Đặt mục tiêu quý và giao việc
hoi: Giao việc rồi mà cuối tháng con số vẫn đứng yên thì sao?
tom: Đặt vài con số cần đạt trong quý, giao việc phục vụ đúng con số đó, rồi mỗi tuần nhìn con số có nhích không.
ai: giam_doc, truong_nhom, quanly
man: muc-tieu
tep: trung_tam/muc_tieu.py, trung_tam/mt_so.py, trung_tam/giao_viec.py, trung_tam/web/js/muc-tieu.js, trung_tam/web/js/mt-dat.js, trung_tam/web/js/giao-viec.js
tiep: viec-duoc-giao, nhin-ca-cong-ty
---
Ai cũng bận mà doanh số không tăng, thường vì việc không gắn với con số nào. Màn Mục tiêu và việc nối hai thứ đó lại: mỗi việc phục vụ một kết quả, mỗi kết quả là một con số có đích.

:::luong
Mục tiêu | Điều muốn đạt trong quý, tối đa 3
Kết quả | 2 tới 4 con số cho mỗi mục tiêu
Việc | Giao cho từng người, có hạn
Mỗi tuần | Nhìn con số, đổi việc nếu số không nhích
:::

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

Phần trăm tính theo con số kết quả, không theo số việc đã làm. Xong hết việc mà số không nhích nghĩa là chọn sai việc, cần đổi cách làm.

Số tự lấy cập nhật khoảng 10 phút một lần. Hết quý, CRM cập nhật thêm {{trung_tam/mt_so.py:THEM_NGAY}} ngày vì đơn cuối quý còn có thể hoàn.

:::quan-ly
Điểm mục tiêu không tính vào lương. Gắn vào lương thì mọi người sẽ xin đặt đích thấp cho chắc.
:::

## Bước 3: Giao việc

Trưởng nhóm giao cho người mình quản lý trong hồ sơ nhân viên. Giám đốc và Chủ hệ thống giao cho mọi người. Bấm [[Giao việc]] ở góc trên.

:::hinh gv-giao Phiếu giao một việc
viec | [[Việc cần làm]] | Một việc cụ thể, làm xong trong vài ngày.
ai | [[Giao cho]] và hạn | Người làm nhận chuông ngay.
xong | [[Thế nào là xong]] | Điều nhìn vào là biết xong hay chưa. Phần này giúp đỡ cãi nhau nhất.
kq | [[Phục vụ kết quả nào]] | Chọn con số mà việc này sẽ đẩy lên.
uu | [[Ưu tiên của tuần]] | Mỗi người tối đa {{trung_tam/giao_viec.py:UU_TIEN}} việc ưu tiên một tuần. Đủ rồi thì phải hạ bớt một việc.
duyet | [[Xong thì chờ duyệt]] | Tắt đi thì người làm tự đánh dấu xong.
:::

## Bước 4: Theo dõi và duyệt

:::hinh gv-cot Tab Giao việc, bốn cột theo bước
loc | Lọc theo người | Xem việc của riêng một người.
tre | Hạn | Chữ đỏ là đã trễ.
sua | Cần sửa | Việc từng bị trả lại, kèm lý do.
duyet | [[Duyệt]] hoặc [[Trả lại]] | Trả lại phải ghi cần sửa gì, người làm nhận chuông.
:::

- Việc ai giao thì người đó duyệt. Giám đốc và Chủ hệ thống duyệt được mọi việc.
- Việc nhân viên tự đề xuất thì quản lý trực tiếp duyệt, không ai tự duyệt việc của mình. Người giao đã nghỉ thì cũng chuyển sang quản lý trực tiếp.
- Bấm vào tên việc để sửa, hủy hoặc xem ai đã làm gì lúc nào. Muốn đổi người làm thì hủy rồi giao lại.

## Ai xem được gì

| Nội dung | Ai thấy |
|---|---|
| Mục tiêu và phần trăm | Cả công ty |
| Con số của một dự án | Người thuộc dự án, người đứng tên, Chủ hệ thống |
| Việc của một người | Chính họ, quản lý của họ, người giao, Giám đốc, Chủ hệ thống |

:::luu-y
Nhân viên chưa có người quản lý trong hồ sơ thì chỉ Giám đốc và Chủ hệ thống giao việc được. Vào màn Nhân viên để chọn quản lý cho họ.
:::
