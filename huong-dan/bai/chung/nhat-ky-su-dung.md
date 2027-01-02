---
ten: Ai đã làm gì, ai chưa dùng CRM
hoi: Làm sao biết nhân viên có dùng CRM thật không, và ai đã sửa dữ liệu?
tom: Xem ai dùng bao lâu, vào từ đâu, đã sửa gì. Hỏi thăm đúng người thay vì nhắc cả đội.
ai: quanly, giam_doc
man: nhat-ky, cai-dat
tep: trung_tam/web/js/nhat-ky.js, trung_tam/su_dung.py, trung_tam/tai_khoan.py, loi/web/js/cai-dat.js, trung_tam/bat_thuong.py, loi/crm/dau_vet.py
tiep: tai-khoan-du-an, ai-xem-duoc-gi
---
Mua phần mềm mà nhân viên vẫn ghi sổ tay thì số trên CRM không tin được. Ngược lại, khi một đơn bị sửa hay một khách bị chuyển, bạn cần biết ai làm và lúc nào. Nhật ký trả lời cả hai câu.

Có hai nơi xem:

| Nơi | Xem được gì | Ai mở được |
|---|---|---|
| Màn Nhật ký ở phần quản trị | Cả công ty: ai dùng, vào từ đâu, việc quản trị | Chủ hệ thống, Quản trị nhân sự |
| Cài đặt của dự án, mục [[Nhật ký]] | Việc trong dự án đó: ai làm gì với khách nào | Người được cấp quyền xem nhật ký |

## Ai đang dùng, ai chưa

:::hinh ht-nhat-ky Thẻ Sử dụng
the | Ba thẻ | [[Sử dụng]], [[Truy cập]] và [[Việc đã làm]].
ky | Khoảng ngày | Chọn 7 ngày để nhìn đủ một tuần.
nguoi | [[Người đã dùng]] | Bao nhiêu người đã dùng trên tổng số tài khoản đang bật.
bang | Tên nhân viên | Bấm vào để xem riêng người đó.
cuoi | [[Lần cuối]] | Quá {{trung_tam/su_dung.py:LAU}} ngày chưa dùng thì có nhãn nhắc ở đây.
xuat | [[Xuất Excel]] | Tải bảng về để họp hoặc lưu lại.
:::

Người đã khóa tài khoản không nằm trong bảng. Dòng [[Tài khoản đã khóa]] ngay dưới bảng ghi giờ dùng của họ, cộng với bảng là đúng bằng ô tổng.

Cũng ở thẻ này có tính năng nào dùng nhiều, giờ nào hay dùng, tính năng chưa ai mở, và khung [[Ít vào gần đây]] gom sẵn những người lâu chưa dùng để bạn hỏi thăm trước.

:::vi-du
Một bạn sale có thời gian dùng bằng một phần ba người khác. Bấm vào tên thấy bạn ấy chỉ mở Đơn hàng, không mở Việc hôm nay. Bạn ngồi cạnh chỉ cách làm 10 phút là xong.
:::

:::luu-y
Thời gian dùng không phải là điểm làm việc. Người gọi giỏi có thể mở CRM ít hơn. Dùng số này để biết ai cần giúp, rồi xem kết quả ở báo cáo.
:::

CRM chỉ ghi tên màn, thời gian và số lần lưu. Không ghi nội dung nhân viên gõ.

## Có ai vào lạ không

:::hinh ht-truy-cap Thẻ Truy cập
tim | Tìm người | Gõ tên để xem riêng một người.
vao | [[Lúc vào]] | Mỗi dòng là một lượt vào. Nghỉ quá {{trung_tam/su_dung.py:NGHI}} phút thì tính lượt mới.
lau | [[Dùng bao lâu]] | Thời gian dùng của lượt đó.
may | [[Thiết bị]] | Máy tính hay điện thoại.
la | [[Nơi mới]] | Người đó chưa vào từ mạng này trong 30 ngày trước.
:::

[[Ngoài giờ]] là vào trước {{trung_tam/sd_noi.py:SOM}}:00 hoặc từ {{trung_tam/sd_noi.py:MUON}}:00. Một nhãn riêng lẻ thường không sao, ví dụ nhân viên về quê. Gặp cả hai nhãn cùng lúc thì hỏi người đó. Không phải họ thì [đặt lại mật khẩu](tai-khoan-du-an) ngay.

## Có ai mở hoặc xuất quá nhiều không

CRM so mỗi người với chính họ các ngày trước. Ai bỗng mở, lật xem hoặc xuất nhiều hơn hẳn ngày thường thì Chủ hệ thống nhận chuông ngay trong ngày. Tải nhiều tệp hợp đồng, tài liệu của dự án về cũng được tính. CRM chỉ đếm số lượng, không ghi lại tên khách nào.

1. Hỏi người đó đang làm gì. Phần lớn là việc thật, như gọi lại khách cũ theo danh sách.
2. Không rõ lý do thì đăng xuất máy của họ ở [Cài đặt hệ thống](cai-dat-he-thong) và đặt lại mật khẩu.

Có tệp Excel mà không biết từ đâu ra thì mở trang [[Nguồn tệp]] trong tệp, có ghi ai xuất và lúc nào.

## Ai đã sửa gì

Việc quản trị như thêm tài khoản, khóa người, đổi cài đặt nằm ở thẻ [[Việc đã làm]], xếp theo từng ngày, mới nhất ở trên. Một việc làm cùng lúc ở nhiều dự án thì gộp một dòng, ghi rõ tên các dự án. Gõ chữ để tìm mà chưa chọn ngày thì CRM chỉ tìm trong {{trung_tam/tai_khoan.py:TIM_NGAY}} ngày gần nhất, chọn khoảng ngày để tìm xa hơn. Việc với khách và đơn thì xem trong dự án: mở Cài đặt, mục Nhật ký.

:::hinh ht-nhat-ky-du-an Nhật ký trong một dự án
muc | Mục Nhật ký | Nằm trong Cài đặt của dự án. Khó thấy thì gõ vào ô [[Tìm mục cài đặt]].
ky | Khoảng ngày | Chọn quanh ngày xảy ra chuyện.
nv | [[Tất cả nhân viên]] | Lọc riêng việc của một người.
dong | Một việc | Ai làm, việc gì, lúc nào.
khach | Tên khách | Bấm vào để mở hồ sơ khách đó.
:::

1. Khách hỏi vì sao đổi người chăm, hoặc đơn bị sửa: mở Nhật ký của dự án.
2. Chọn khoảng ngày, chọn nhân viên nếu đã đoán được ai.
3. Tìm dòng có tên khách, xem ai làm và lúc mấy giờ.
4. Hỏi người đó lý do trước khi sửa lại.

## Nhật ký được giữ bao lâu

- Việc đã làm: giữ mãi.
- Từng lượt vào và từng màn đã mở: {{trung_tam/su_dung.py:GIU_CHI_TIET}} ngày.
- Số tổng theo ngày: {{trung_tam/su_dung.py:GIU_TONG}} ngày.

:::do
Mỗi tuần mở một lần, trả lời được ba câu: ai chưa dùng, có lượt vào lạ không, tính năng nào cả đội bỏ quên.
:::
