---
ten: Xử lý khiếu nại và sự cố
hoi: Khách phàn nàn sản phẩm thì làm gì trước?
tom: Ghi phiếu sự cố để việc bán hàng tạm dừng, có người chịu trách nhiệm và không ai gọi mời khách mua thêm.
ai: sale, cskh, truong_nhom
man: khach, so-khieu-nai
tep: loi/crm/api_su_co.py, loi/crm/loi_lo.py, loi/web/js/so-khieu-nai.js, loi/web/js/ho-so.js, loi/crm/rules.py
tiep: do-cham-lai, mot-ngay-voi-crm
---
Khách đang bực mà vẫn nhận cuộc gọi mời mua thêm thì rất dễ mất hẳn. Ghi phiếu sự cố là để cả nhóm biết: lúc này lo cho khách trước, chưa bán.

:::luong
Nghe | Xin lỗi, hỏi rõ chuyện gì xảy ra
Ghi phiếu | Bấm nút báo sự cố trong hồ sơ
Xử lý | Quản lý nhận việc, gọi lại khách
Kết thúc | Ghi cách đã giải quyết, lịch chăm chạy lại
:::

## Bước 1: Ghi phiếu ngay khi khách báo

Mở hồ sơ khách, bấm nút ba chấm ở góc trên rồi chọn nút báo sự cố. Tên nút tùy dự án, ví dụ [[Báo kích ứng]] hoặc Báo hàng lỗi. Nút này cũng có trong tab [[Sự cố]] của hồ sơ và trong hộp Ghi kết quả.

:::hinh kho-su-co-bao Phiếu báo sự cố
dan | Lời dặn trên đầu | Các bước cần nói với khách. Đọc và làm đủ trước khi cúp máy.
muc | Mức độ | Nhẹ, Vừa hoặc Nặng. Sự cố nặng được xếp lên trước.
sp | Sản phẩm | Món khách đang phàn nàn.
ngay | Ngày xảy ra | Ngày khách gặp chuyện, không phải ngày khách gọi.
ta | Khách gặp chuyện gì | Ghi đúng lời khách: bị sao, từ lúc nào, khách muốn gì.
gui | [[Gửi quản lý]] | Bấm xong, phiếu chuyển cho quản lý.
:::

Hai ô cuối phiếu giúp tìm ra lô hàng bị lỗi:

- [[Loại lỗi]]: chọn đúng loại, vì CRM đếm theo loại này để biết có cả lô bị lỗi hay không.
- [[Mã lô hoặc đợt nhập]]: hỏi khách mã in trên hộp. Bấm vào ô thì có gợi ý các lô đã ghi.

:::luu-y
Chưa hứa mức đền bù khi quản lý chưa trả lời. Hẹn khách giờ gọi lại, rồi giữ đúng hẹn.
:::

## Bước 2: CRM tự làm gì sau khi gửi

- Một quản lý nhận việc xử lý sự cố, hạn trong hôm nay.
- Các lịch gọi, nhắn, chăm sóc khác của khách tạm dừng.
- Khách chuyển sang trạng thái Khiếu nại và chưa lên đơn mới được.

Mở lại hồ sơ, bạn sẽ thấy phần báo đỏ. Ô Nên làm tiếp cũng ghi [[Xử lý sự cố trước]].

:::hinh kho-su-co-hs Hồ sơ của khách đang có sự cố
tt | Trạng thái Khiếu nại | Ai mở hồ sơ cũng biết ngay khách đang gặp chuyện.
sc | Sự cố đang xử lý | Món nào, mức nào, khách nói gì.
don | [[Lên đơn]] bị khóa | Chờ xử lý xong mới bán tiếp.
lich | [[Lịch khác tạm dừng]] | Không cần tự dời từng việc.
xong | [[Đã xử lý xong]] | Chỉ người được giao quyền kết thúc sự cố mới thấy nút này.
tab | Tab [[Sự cố]] | Xem lại mọi lần khách từng phàn nàn.
:::

Mỗi khách chỉ có một phiếu đang xử lý. Khách báo thêm chuyện mới thì ghi vào hồ sơ và báo quản lý.

## Bước 3: Kết thúc phiếu

Người có quyền bấm [[Đã xử lý xong]] và ghi rõ đã giải quyết thế nào, ví dụ "Đã gửi bù hộp mới, khách nhận ngày 26 và hài lòng". Không ghi thì chưa lưu được.

Lưu xong:

- Khách trở lại trạng thái theo đơn của họ.
- Lịch chăm còn hạn chạy lại. Mốc đã trôi qua không dồn lại một lúc.
- Khách chưa có lịch nào thì CRM đặt việc hỏi thăm sau sự cố.

## Nhiều khách cùng báo một lỗi

Từ 3 khách khác nhau báo cùng một loại lỗi ở cùng một sản phẩm trong 7 ngày, quản lý nhận tin trên chuông. Màn [[Sổ khiếu nại]] cho thấy lỗi dồn vào lô nào và từng khách nói gì.

1. Bấm [[Xem từng khách]] để đọc lời khách và mã lô.
2. Cần dừng bán thì bấm [[Mở Sản phẩm để dừng bán]] rồi chọn ngừng bán. CRM chỉ báo, không tự dừng bán.
3. Xong thì bấm [[Đã xử lý]] và ghi đã làm gì. Có thêm 3 khách báo nữa thì CRM báo lại.

Loại lỗi Khác thì không được đếm chung, nên chỉ chọn khi không loại nào đúng.

:::vi-du
Chị Lan báo hộp hàng bị móp. Bạn xin lỗi, xin ảnh, ghi phiếu mức Nhẹ. Quản lý gọi trong ngày, gửi bù hộp mới. Chị nhận hàng thì quản lý kết thúc phiếu. Vài hôm sau bạn gọi hỏi thăm trước, chưa mời mua.
:::

:::quan-ly
Mỗi sáng xem nhóm Sự cố ở màn Việc hôm nay. Phiếu Nặng nằm trên cùng. Việc sự cố chỉ quản lý dời ngày được, và không ai hủy tay được.
:::

:::do
Phiếu nào cũng có người gọi lại khách trong ngày, và phiếu đã kết thúc nào cũng ghi rõ cách giải quyết.
:::
