---
ten: Phần mềm có đang khỏe không
hoi: Không rành kỹ thuật thì làm sao biết CRM đang ổn hay sắp có chuyện?
tom: Nhìn màu. Xanh thì thôi, vàng thì xem trong tuần, đỏ thì gọi người phụ trách kỹ thuật ngay.
ai: giam_doc
man: suc-khoe, so-loi
tep: trung_tam/web/js/suc-khoe.js, trung_tam/web/js/so-loi.js, trung_tam/giam_sat.py, trung_tam/so_loi.py, trung_tam/suc_khoe.py
tiep: cai-dat-he-thong, nhat-ky-su-dung
---
CRM đứng một buổi là cả đội không lên được đơn. Phần lớn chuyện như vậy có dấu hiệu từ trước. Màn này gom các dấu hiệu lại và đổi thành ba màu, để bạn không cần hiểu kỹ thuật vẫn biết lúc nào phải gọi người.

## Thấy màu gì thì làm gì

| Màu | Nghĩa là | Bạn làm gì |
|---|---|---|
| Xanh, [[Tốt]] | Mọi thứ bình thường | Không phải làm gì |
| Vàng, [[Nên xem]] | Chưa ảnh hưởng, để lâu có thể thành chuyện | Nhắn người phụ trách kỹ thuật, xử lý trong tuần |
| Đỏ, [[Cần xử lý ngay]] | Có thể sắp chậm, dừng hoặc không lưu được | Gọi người phụ trách kỹ thuật ngay |

Chủ hệ thống nhận chuông khi có cảnh báo đỏ. Mức vàng chỉ hiện ở màn này, nên mỗi tuần mở xem một lần.

## Đọc màn này trong một phút

Chủ hệ thống và Giám đốc mở được màn này trong phần quản trị. Giám đốc chỉ xem, các nút nhận việc, kiểm lại và chỉnh mức dành cho Chủ hệ thống.

:::hinh ht-suc-khoe Nhìn từ trên xuống
chung | Dải màu trên cùng | Màu của việc nặng nhất. Xanh thì đóng màn lại được rồi.
nhom | Năm nhóm | Nhóm nào có màu vàng hay đỏ thì chuyện nằm ở đó.
chay | [[Thời gian web chạy]] | Càng gần 100% càng tốt. Dòng nhỏ ghi đã dừng mấy lần, bao lâu.
cb | [[Cảnh báo đang mở]] | Chuyện gì, bắt đầu lúc nào, kéo dài bao lâu.
lo | [[Tôi lo việc này]] | Bấm để ghi tên người đang xử lý, kèm ghi chú bao giờ xong.
nguong | [[Mức cảnh báo]] | Để người phụ trách kỹ thuật chỉnh.
:::

Cảnh báo tự chuyển sang [[Đã ổn lại]] sau khi mọi thứ bình thường {{trung_tam/giam_sat.py:ON}} phút liền. Bạn không phải tự đóng.

## Khi có vàng hoặc đỏ

Kéo xuống khung [[Việc nên làm]]. CRM xếp việc nặng lên trước và viết sẵn cách xử lý.

:::hinh ht-viec-nen-lam Khung Việc nên làm
viec | Chuyện đang có | Màu chữ cho biết gấp hay chưa.
lam | Cách xử lý | Chụp hoặc chép dòng này gửi cho người phụ trách kỹ thuật.
mo | [[Mở]] | Có nút này thì bấm để tới đúng màn cần xem.
:::

1. Hỏi nhân viên có đang làm việc được không.
2. Gửi khung này cho người phụ trách kỹ thuật, hỏi bao giờ xong.
3. Bấm [[Tôi lo việc này]], ghi tên người đang làm và giờ hẹn.
4. Tới giờ hẹn mở lại, bấm [[Kiểm lại]].

:::vi-du
Chuông báo ổ đĩa sắp đầy, màu đỏ. Đầy hẳn thì không lưu được đơn. Bạn gọi kỹ thuật ngay buổi sáng, đến trưa dải màu trở lại xanh, đội sale không bị ngắt lúc nào.
:::

## Sổ lỗi: chỗ nào của phần mềm hay hỏng

Khi một màn bị hỏng, CRM tự ghi lại, nhân viên không cần báo. Sổ không lưu tên, số điện thoại hay nội dung của khách. Chỉ Chủ hệ thống mở được màn này.

:::hinh ht-so-loi Màn Sổ lỗi
tt | [[Chưa sửa]] | Danh sách cần để ý. Hai thẻ bên cạnh là lỗi đã sửa và lỗi bỏ qua.
da | [[Mọi dự án]] | Lọc riêng một dự án.
ten | Tên lỗi | Bấm vào để xem gặp ở màn nào, lần đầu lúc nào.
lan | [[Số lần]] | Nhìn cùng cột [[Người gặp]]. Nhiều người gặp thì sửa trước.
sua | [[Tự sửa lỗi]] | CRM thử lại từng lỗi rồi nói lỗi nào đã xong.
:::

Bấm [[Tự sửa lỗi]] trước, rồi đọc kết quả:

- [[Đã tự sửa]]: xong, không phải làm gì.
- [[Chưa xong, lát nữa bấm lại]]: chờ một lúc rồi thử lại.
- [[Cần sửa mã, đã xếp hàng chờ]]: phải có người sửa phần mềm. Báo người phụ trách kỹ thuật.

Lỗi được giữ {{trung_tam/so_loi.py:GIU}} ngày. Lỗi đã sửa mà gặp lại thì tự quay về danh sách chưa sửa.

:::luu-y
Nhân viên nói CRM hỏng thì hỏi ba điều: đang ở màn nào, lúc mấy giờ, có ai khác bị không. Ba câu này đủ để tìm đúng dòng trong Sổ lỗi.
:::

:::do
Dải trên cùng màu xanh, không còn cảnh báo đang mở, Sổ lỗi không còn lỗi nào nhiều người gặp.
:::
