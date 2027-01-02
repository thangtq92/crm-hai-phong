---
ten: Chọn đúng khách để mời mua tiếp
hoi: Hôm nay nên gọi khách cũ nào, mời mẫu gì?
tom: Máy chấm điểm từng khách và gợi ý mẫu nên mời. Chọn khách, lên việc gọi, chia đều cho từng ngày.
ai: sale, cskh, truong_nhom, quanly
man: khai-thac
tep: du_an/msmile/web/js/khai-thac.js, du_an/msmile/api_khai_thac.py, du_an/msmile/gop.py, loi/crm/khach_cu.py
tiep: khach-mua-mot-lan, chia-khach-cu, do-cham-lai
---
Gọi khách cũ theo trí nhớ thì hay gọi trùng người và mời sai mẫu. Màn Khai thác khách xếp sẵn ai nên gọi trước, vì sao, và nên mời mẫu nào.

Màn này chỉ hiện ở dự án có bật phần khai thác khách. Nhân viên chỉ thấy khách của mình.

## Bước 1: Xem ai nên gọi trước

:::hinh so-khai-thac Đọc từ trên xuống, khách điểm cao đứng trước
tab | [[Nên gọi hôm nay]] | Thẻ mở sẵn. Hai thẻ bên cạnh dùng khi có hàng mới, hoặc kéo khách mua lần 2.
nhom | Nhóm khách | Chia theo số ngày từ lần mua cuối. Bấm vào nhóm để chỉ xem nhóm đó.
diem | [[Điểm]] | Từ 0 đến 100. Càng cao càng nên gọi sớm.
ly | [[Vì sao nên gọi]] | Lần mua cuối cách đây bao lâu, đã mua mấy đơn, hay mua mẫu nào.
moi | [[Mẫu nên mời]] | Mẫu hợp với màu, size khách hay mua.
tick | Ô chọn | Đánh dấu những khách muốn gọi.
:::

| Nhóm | Mua lần cuối |
|---|---|
| Mới mua | Trong {{du_an/msmile/gop.py:MOC_NHOM_MUA[0]}} ngày gần đây |
| Cần chăm | Quá {{du_an/msmile/gop.py:MOC_NHOM_MUA[0]}} ngày, chưa quá {{du_an/msmile/gop.py:MOC_NHOM_MUA[1]}} ngày |
| Nguội | Quá {{du_an/msmile/gop.py:MOC_NHOM_MUA[1]}} ngày, chưa quá {{du_an/msmile/gop.py:MOC_NHOM_MUA[2]}} ngày |
| Ngủ đông | Quá {{du_an/msmile/gop.py:MOC_NHOM_MUA[2]}} ngày |

Điểm cao khi khách đang đúng lúc mua lại, mua nhiều lần và mua nhiều tiền. Khách hay hoàn hàng bị trừ điểm. Khách vừa được liên hệ trong {{loi/crm/khach_cu.py:NGHI_GOI}} ngày hoặc đang có đơn chưa giao thì không hiện.

## Bước 2: Biết nhóm khách này thích gì

Bấm [[Khách này mua gì]] để mở phần thống kê. Quản lý mở trên máy tính thì phần này đã mở sẵn. Trên điện thoại, bấm nút hình biểu đồ cạnh tên màn.

:::hinh so-khai-mua Bấm vào size, màu hay mẫu để lọc danh sách bên dưới
tien | [[Đã mua]] | Nhóm này đã mua bao nhiêu tiền, bao nhiêu người mua từ 2 lần. Nhiều đơn lên cùng một ngày là một lần mua, như Dashboard.
size | [[Size]] | Size khách mua nhiều nhất.
mau | [[Màu]] | Màu khách hay chọn.
ma | [[Mẫu mua nhiều]] | Mẫu bán chạy trong nhóm này.
:::

## Bước 3: Gọi ngay hoặc lên việc gọi

Gọi một khách thì bấm số hoặc biểu tượng điện thoại sau tên, rồi chọn cách gọi. Nói chuyện xong bấm nút Gọi ở cuối dòng để ghi kết quả. Màn hẹp thì kéo bảng sang phải để thấy nút này.

Nhiều khách thì đánh dấu họ, rồi bấm [[Lên việc gọi]] ở thanh dưới cùng.

:::hinh so-khai-viec Hộp Lên việc gọi
ten | [[Tên việc]] | Ghi rõ mời gì, để người gọi đọc là hiểu.
tu | [[Bắt đầu từ ngày]] | Ngày đầu tiên cần gọi.
chia | [[Chia đều trong mấy ngày]] | Đông khách thì chia nhiều ngày cho kịp gọi.
ok | [[Lên việc]] | Việc hiện ở Việc hôm nay của người phụ trách từng khách.
:::

Khách chưa có ai phụ trách thì việc về người đang bấm. Muốn gửi danh sách cho người khác thì bấm [[Chép danh sách]].

:::vi-du
Chị Lan mua 5 đơn, lần cuối cách đây 48 ngày, hay chọn màu đen. Máy cho 87 điểm và gợi ý ba mẫu có màu đen. Bạn gọi hỏi thăm món lần trước chị có ưng không, rồi mới giới thiệu một mẫu.
:::

## Có hàng mới về thì báo ai

1. Mở thẻ [[Hàng mới về]].
2. Nhập mã hàng, chọn thêm màu hoặc size nếu cần, rồi bấm [[Tìm khách]].
3. Khách hợp nhất đứng trước. Khách đã có đúng mẫu đó xếp cuối.
4. Chọn khách rồi lên việc gọi như trên.

## Kéo khách mua lần 2

Thẻ [[Kéo mua lần 2]] gom khách mới mua đúng 1 lần, cách đây {{du_an/msmile/api_khai_thac.py:KEO[0]}} đến {{du_an/msmile/api_khai_thac.py:KEO[1]}} ngày. Thẻ này còn cho biết mẫu nào, Page nào kéo được khách quay lại nhiều hơn. Trên điện thoại, bấm dòng [[Theo tháng, theo mẫu, theo Page]] để mở phần đó.

:::do
Mỗi sale có danh sách khách cần gọi trong ngày, kèm mẫu để mời.
:::
