---
ten: Đặt mục tiêu quý và giao việc
hoi: Giao việc rồi mà cuối tháng con số vẫn đứng yên thì sao?
tom: Đặt vài con số cần đạt trong quý, chia xuống từng dự án, phòng, người, giao việc phục vụ đúng con số đó, rồi mỗi tuần rà lại một lần.
ai: giam_doc, truong_nhom, quanly
man: muc-tieu
tep: trung_tam/muc_tieu.py, trung_tam/mt_so.py, trung_tam/mt_luu.py, trung_tam/mt_duyet.py, trung_tam/mt_ra.py, trung_tam/mt_cay.py, trung_tam/giao_viec.py, trung_tam/web/js/muc-tieu.js, trung_tam/web/js/mt-dat.js, trung_tam/web/js/mt-cay.js, trung_tam/web/js/mt-chi-tiet.js, trung_tam/web/js/mt-ra.js, trung_tam/web/js/mt-chung.js, trung_tam/web/js/giao-viec.js, trung_tam/viec_them.py, trung_tam/viec_bang.py, trung_tam/viec_mau.py, trung_tam/viec_nguoi.py, trung_tam/viec_phan_hoi.py, trung_tam/web/js/viec-chung.js, trung_tam/web/js/viec-giao.js, trung_tam/web/js/viec-phan-hoi.js, trung_tam/web/js/viec-phieu.js, trung_tam/web/js/viec-bang.js, trung_tam/web/js/viec-mau.js, trung_tam/viec_ngay.py, trung_tam/web/js/viec-ngay.js
tiep: viec-duoc-giao, nhin-ca-cong-ty
---
Ai cũng bận mà doanh số không tăng, thường vì việc không gắn với con số nào. Màn Mục tiêu và việc nối hai thứ đó lại: mỗi việc phục vụ một kết quả, mỗi kết quả là một con số có đích.

:::luong
Mục tiêu | Điều muốn đạt trong quý, cả công ty tối đa 3
Kết quả | Vài con số có đích cho mỗi mục tiêu
Chia xuống | Phần của từng dự án, phòng, người
Việc | Giao cho từng người, có hạn
Mỗi tuần | Rà một lần, số không nhích thì đổi việc
:::

## Chưa biết bắt đầu từ đâu thì làm theo mẫu

Tab [[Mẫu làm theo]] có 4 mục tiêu mẫu. Mỗi mục tiêu có sẵn kết quả, việc cho từng vị trí, việc con và việc cần làm.

:::hinh gv-mau Mục tiêu và việc mẫu
nhip | Nhịp làm việc | Đầu quý, thứ Hai, hằng ngày, thứ Sáu làm gì.
chon | Chọn mục tiêu mẫu | Bấm để đổi sang mục tiêu khác.
viec | Việc mẫu | Bấm để xem thế nào là xong, việc con và việc cần làm.
dung | [[Giao việc theo mẫu này]] | Mở phiếu đã điền sẵn. Bạn chọn người làm rồi mới giao.
:::

Chủ hệ thống và Giám đốc có thêm nút [[Đặt mục tiêu theo mẫu]]. Nút này mở hộp đặt mục tiêu đã điền sẵn. Mẫu để trống các con số, bạn nhập mức đầu quý và đích theo số thật của mình.

## Bước 1: Đặt mục tiêu quý

Chủ hệ thống và Giám đốc đặt được. Mở tab [[Mục tiêu]], bấm [[Đặt mục tiêu]].

:::hinh gv-dat Đặt một mục tiêu cùng các kết quả
ten | [[Mục tiêu]] | Nói điều muốn đạt bằng lời, chưa cần con số.
cap | [[Mục tiêu này của ai]] | Cả công ty, một dự án, một phòng hay một người.
gop | [[Góp vào mục tiêu]] | Chọn mục tiêu lớn hơn mà mục tiêu này phục vụ.
nguon | [[Lấy số từ đâu]] | Chọn số CRM tự lấy, hoặc [[Nhập tay]].
dich | [[Đích cuối kỳ]] | Tiền thì gõ 840tr hay 0,84 tỷ đều được. CRM ghi lại bên dưới nó hiểu là bao nhiêu.
kieu | [[Kiểu đích]] | [[Đạt tới đích]], hoặc giữ một giới hạn như tỷ lệ hoàn không quá 12%.
:::

1. Mỗi kết quả chọn một [[Người đứng tên]]. Muốn thêm kết quả thì bấm [[Thêm kết quả]].
2. Đọc dòng gợi ý dưới mỗi kết quả: cách tính, số kỳ trước, số tới nay. Dựa vào đó để đặt đích vừa sức.
3. Bấm [[Đặt mục tiêu]]. CRM thấy chỗ chưa ổn thì nói ra trước. Sửa, hoặc bấm lần nữa để vẫn lưu.

Mỗi quý, cả công ty đặt tối đa 3 mục tiêu. Từng dự án, từng phòng, từng người cũng vậy. Mục tiêu đứng riêng của công ty hay dự án có 2 tới 4 kết quả. Mục tiêu của phòng, của người, hoặc góp vào mục tiêu khác thì một kết quả cũng được. Muốn đặt đích cho cả năm thì bấm [[Cả năm]] trước.

### Con số nào CRM tự lấy

| Loại dự án | CRM tự lấy được |
|---|---|
| Bán hàng | Doanh số, số đơn bán, khách mới, doanh số từ khách mua lại, tỷ lệ đơn hoàn hủy, việc chăm khách đúng hẹn, khách đã mua quay lại mua tiếp, giá trị một đơn, tiền quảng cáo trên doanh số, khách nhắn tin từ quảng cáo |
| Dịch vụ | Hạng mục được nghiệm thu, làm xong đúng hạn, được duyệt ngay lần đầu, chỉ số cam kết với khách đạt mức |

Khách đã mua quay lại mua tiếp là khách có từ hai lần mua. Nhiều đơn cùng ngày là một lần.

Con số khác, như số video, thì người đứng tên tự nhập. Mục tiêu của phòng, của người chỉ cộng phần họ làm ra, với số tách được theo người như doanh số, số đơn.

:::vi-du
Mục tiêu quý: bán được nhiều hơn cho khách đã mua. Ba kết quả: khách quay lại mua tiếp từ 8% lên 20%, việc chăm khách đúng hẹn từ 60% lên 90%, có 30 video khách thật chia sẻ.
:::

### Trưởng phòng đề xuất mục tiêu

Trưởng phòng và người quản lý trực tiếp có nút [[Đề xuất mục tiêu]] cho phòng mình, người mình quản lý. Giám đốc hoặc Chủ hệ thống bấm [[Duyệt]] thì mục tiêu mới có hiệu lực. Bấm [[Trả lại]] thì phải ghi cần sửa gì, người đề xuất sửa rồi gửi lại. Không ai tự duyệt đề xuất của mình. Đề xuất có số của dự án mà Giám đốc không thuộc thì nhờ Chủ hệ thống duyệt. Nơi đó đã đủ {{trung_tam/mt_luu.py:TOI_DA}} mục tiêu trong kỳ thì phải bớt một mục tiêu trước.

## Bước 2: Nhìn mục tiêu có kịp nhịp không

:::hinh gv-muc-tieu Tab Mục tiêu
ky | [[Cả năm]] | Đổi qua lại giữa mục tiêu quý và mục tiêu năm.
loc | Bốn ô lọc | [[Của tôi]], [[Chậm nhịp]], [[Cần xử lý]], [[Chưa rà tuần này]]. Bấm lại để bỏ lọc.
can | Khối [[Cần xử lý]] | Chỗ CRM thấy chưa ổn, như chậm nhiều, có con số mà chưa có việc nào.
lam | Nút làm ngay | Bấm là tới đúng chỗ sửa, giao việc, chia tiếp hoặc rà.
the | Một mục tiêu | Mục tiêu lớn ở trên, phần góp vào nằm bên dưới. Bấm để xem chi tiết.
nhip | Thanh và vạch đứng | Thanh là phần đường đã đi, vạch là thời gian đã qua. Thanh chưa tới vạch là đang chậm.
:::

- [[Cây mục tiêu]]: từ công ty xuống dự án, phòng, người.
- [[Theo tuần]]: mục tiêu nào chậm, ai chưa rà, tuần tới làm gì. Dùng bảng này để họp đầu tuần.

### Xem sâu một mục tiêu

:::hinh gv-chi-tiet Chi tiết một mục tiêu
duong | Góp vào đâu | Bấm để lên mục tiêu phía trên.
can | [[Mỗi ngày còn cần]] | Để đạt đích thì từ nay mỗi ngày phải được bao nhiêu. So với số đang được mỗi ngày trong 28 ngày qua.
uoc | [[Ước tính cuối kỳ]] | Giữ nhịp này thì cuối kỳ tới đâu. Số của hôm nay không bị cộng hai lần.
dau | [[Diễn biến]] | Đường thực tế so với kế hoạch, và đích của từng mốc.
xich | [[Chậm ở đâu]] | So số khách, tỷ lệ chốt, giá trị đơn, hoàn để biết hụt chỗ nào.
chia | [[Chia thêm]] | Chia phần cho dự án, phòng, người. CRM cho biết cộng lại còn thiếu bao nhiêu so với đích.
:::

Bấm nút ba chấm để sửa hoặc bỏ mục tiêu. Bỏ mục tiêu thì việc đã giao và các mục tiêu bên dưới vẫn còn.

Phần trăm tính theo con số kết quả, không theo số việc đã làm. Xong hết việc mà số không nhích nghĩa là chọn sai việc, cần đổi cách làm. Kết quả kiểu giữ giới hạn không cộng vào phần trăm, nhưng vượt mức thì mục tiêu không còn được tính là kịp nhịp.

Số tự lấy cập nhật khoảng 10 phút một lần. Có dự án chưa lấy đủ số thì CRM giữ số lần trước, ghi lý do và tên dự án, không cộng thiếu. Hết quý, CRM cập nhật thêm {{trung_tam/mt_so.py:THEM_NGAY}} ngày vì đơn cuối quý còn có thể hoàn.

:::quan-ly
Điểm mục tiêu không tính vào lương. Gắn vào lương thì mọi người sẽ xin đặt đích thấp cho chắc.
:::

## Mỗi tuần rà một lần

Ai chịu trách nhiệm một mục tiêu thì mỗi tuần gửi một phiếu ngắn, hạn 12 giờ trưa thứ Sáu. Bấm [[Rà của tôi]] trong [[Theo tuần]], hoặc nút nhắc ở Việc của tôi.

:::hinh gv-ra Phiếu rà mục tiêu tuần
tin | Ba mức | Xanh là [[Tự tin đạt]], vàng là [[Có thể trượt]], đỏ là [[Khó đạt, cần giúp]].
vuong | [[Đang vướng gì, cần ai giúp]] | Chọn vàng hoặc đỏ thì phải ghi.
toi | [[Tuần tới làm gì]] | Một, hai việc quan trọng nhất.
gui | [[Gửi phiếu rà]] | Gửi rồi vẫn mở lại sửa được trong tuần.
:::

Báo đỏ thì quản lý trực tiếp thấy ngay để giúp sớm. Mục tiêu mới đặt trong tuần thì tuần sau mới phải rà.

## Bước 3: Giao việc

Trưởng nhóm giao cho người mình quản lý trong hồ sơ nhân viên. Giám đốc và Chủ hệ thống giao cho mọi người. Bấm [[Giao việc]] ở góc trên, hoặc ở mục [[Việc được giao]] trong Chat nội bộ. Nhân viên không có nút này.

:::hinh gv-giao Phiếu giao một việc
viec | [[Việc chính]] | Một việc cụ thể, làm xong trong vài ngày.
ai | [[Người phụ trách chính]] | Một người nhận việc, báo xong và chịu hạn.
phoi | [[Người phối hợp]] | Chọn bao nhiêu người cũng được, tối đa {{trung_tam/viec_nguoi.py:PHOI}}. Họ xem, bình luận, tích việc cần làm và gửi tệp. Ai rời nhóm chat của việc thì không thấy mô tả và việc cần làm nữa.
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

Tab [[Tổng hợp]] dành cho người quản lý: hôm nay cần làm gì, ai đang trễ, ai xong nhiều, bao nhiêu việc xong đúng hạn. Đúng hạn tính theo ngày người làm nộp, bạn duyệt muộn thì họ không bị tính trễ. Hạng mục dự án đang chờ duyệt mà CRM không biết nộp ngày nào thì phiếu ghi Chưa có số, không tính đúng hạn cũng không tính trễ. Việc của dự án dịch vụ đã lùi hạn thì tính theo hạn đầu. Số này đếm việc đã duyệt xong trong 30 ngày, gồm cả việc tự giao, nên khác số ở Điểm và thứ hạng. Ô [[Đang mở]] gồm cả việc chờ nhận và chờ duyệt. Bấm [[Xong hôm nay]] thì danh sách chỉ có việc xong trong hôm nay.

- Việc ai giao thì người đó duyệt. Giám đốc và Chủ hệ thống duyệt được mọi việc.
- Hạng mục của dự án dịch vụ thì ai có quyền duyệt trong dự án đó đều có nút [[Duyệt]] ngay trên phiếu. Người làm thì không.
- Việc nhân viên tự đề xuất thì quản lý trực tiếp duyệt, không ai tự duyệt việc của mình. Người giao đã nghỉ thì cũng chuyển sang quản lý trực tiếp.
- Bấm vào tên việc để mở phiếu: xem tiến độ, trao đổi, sửa, hủy, hoặc xem ai đã làm gì lúc nào. Muốn đổi người làm thì hủy rồi giao lại.

### Ai đang vướng, chờ bạn gỡ

Mở tab [[Hôm nay]]. Phần này có sẵn, không phải bật.

- [[Nhóm đã ghi]]: ai đã chọn việc chính, ai đã khép ngày, ai có chỗ vướng. Bấm vào tên để xem ngày của họ. Người không ghi thì không bị nêu tên.
- [[Chờ bạn trả lời]]: chỗ vướng của người trong nhóm. Bấm [[Trả lời]], ghi cách gỡ hoặc khi nào có. Phải trả lời trong một ngày làm việc, quá hạn CRM nhắc mỗi ngày làm một lần, tối đa {{trung_tam/viec_ngay.py:NHAC}} ngày.

Đừng dùng phần này để chấm công hay tính thưởng. Nhân viên thấy bị soi thì sẽ không báo vướng nữa.

## Việc giao rồi có ai trả lời không?

Người được giao phải phản hồi trong 30 phút giờ làm, kể cả việc giao cho nhiều người một lần. Nghỉ trưa, ngày nghỉ và đơn nghỉ đã duyệt không tính. Giao việc lúc 9 giờ tối thì tính từ đầu giờ làm hôm sau.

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
| Mục tiêu và phần trăm của công ty, dự án, phòng | Cả công ty |
| Mục tiêu cá nhân | Người đó, cấp trên của họ, người giữ mục tiêu phía trên, Giám đốc, Chủ hệ thống |
| Con số của một dự án, lời ghi trong phiếu rà | Người thuộc dự án, người đứng tên, Chủ hệ thống |
| Việc của một người | Chính họ, quản lý của họ, người giao, Giám đốc, Chủ hệ thống |
| Việc có người phối hợp, việc được chia sẻ | Thêm những người đó |
| Việc giao cho một nhóm chat | Thêm mọi người trong nhóm đó |
| Việc cha, việc con | Người làm việc này xem được việc kia |

:::luu-y
Nhân viên chưa có người quản lý trong hồ sơ thì chỉ Giám đốc và Chủ hệ thống giao việc được. Vào màn Nhân viên để chọn quản lý cho họ.
:::
