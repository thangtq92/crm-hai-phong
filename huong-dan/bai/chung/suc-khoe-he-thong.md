---
ten: Phần mềm có đang khỏe không
hoi: Không rành kỹ thuật thì làm sao biết CRM đang ổn hay sắp có chuyện?
tom: Nhìn màu. Xanh thì thôi, vàng thì xem trong tuần, đỏ thì gọi người phụ trách kỹ thuật ngay.
ai: giam_doc
man: suc-khoe, so-loi
tep: trung_tam/web/js/suc-khoe.js, trung_tam/web/js/so-loi.js, trung_tam/giam_sat.py, trung_tam/so_loi.py, trung_tam/suc_khoe.py, trung_tam/nhip_song.py, trung_tam/web/js/sa-ban.js, trung_tam/web/js/sa-ban-so.js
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

:::hinh ht-suc-khoe Phòng điều hành ở đầu màn
chung | Dòng chữ góc trái | Việc nặng nhất đang có. Màu xanh thì đóng màn lại được rồi.
nut | Từng dự án | Bao nhiêu lượt dùng mỗi phút. Có vòng đỏ hoặc vàng thì bấm vào xem lý do.
may | Máy chủ ở giữa | Các chấm chạy về đây là lượt dùng thật. Chấm đi chậm là CRM đang trả lời lâu.
dh | Bốn đồng hồ | Máy đang gánh nặng tới đâu và trả lời mất mấy giây.
tin | [[Vừa diễn ra]] | Việc mới xảy ra, mới nhất ở trên.
:::

Hình tự cập nhật, bạn không phải tải lại. Bấm vào một dự án, máy chủ hay bản sao lưu thì hiện số chi tiết, việc cần làm và nút đi tới nơi xử lý. Lúc không ai dùng thì không có chấm nào chạy, như vậy là bình thường.

Đồng hồ trên hình và khối [[Máy chủ đang dùng]] là số ngay lúc này nên lên xuống liên tục. Khung Việc nên làm tính CPU, RAM theo trung bình một giờ qua, nên con số có thể khác.

Ngay dưới hình là năm nhóm, nhóm nào vàng hay đỏ thì chuyện nằm ở đó. Kéo xuống nữa có khung cảnh báo.

:::hinh ht-canh-bao Khung cảnh báo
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
Chuông báo ổ đĩa sắp đầy, màu đỏ. Đầy hẳn thì không lưu được đơn. Bạn gọi kỹ thuật ngay buổi sáng, đến trưa màn trở lại xanh, đội sale không bị ngắt lúc nào.
:::

## Xem cả tháng, xuất báo cáo

Chọn [[24 giờ]], [[7 ngày]] hoặc [[30 ngày]] ở đầu màn, số lượt dùng và thời gian web chạy đổi theo. Chủ hệ thống bấm nút xuất ở cạnh đó:

- [[Tệp CSV, mở bằng Excel]] khi cần tính thêm hoặc gửi kỹ thuật.
- [[In hoặc lưu PDF]] khi cần đính kèm báo cáo tháng.

Muốn biết CRM vừa có gì mới, Chủ hệ thống mở thẻ Lịch sử Golive cũng ở màn này.

## Chất lượng mã: hỏi đội làm phần mềm

Khối [[Chất lượng mã]] chỉ Chủ hệ thống thấy. CRM tự đọc phần mềm của chính nó, tìm chỗ dễ bị tấn công, thiếu kiểm quyền hoặc dễ chậm. Bạn không cần hiểu từng dòng: dòng nào đỏ thì gửi kỹ thuật và hỏi bao giờ sửa. Khối này không thay cho việc thử tấn công trước khi đưa bản mới lên.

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
Dòng chữ đầu màn màu xanh, không còn cảnh báo đang mở, Sổ lỗi không còn lỗi nào nhiều người gặp.
:::
