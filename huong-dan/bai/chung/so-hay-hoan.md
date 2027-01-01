---
ten: Nhận ra số hay hoàn hàng trước khi gửi
hoi: Làm sao tránh gửi hàng cho khách hay bom?
tom: Mỗi sáng lọc đơn chờ gửi của khách từng hoàn, hay hủy. Gọi xác nhận kỹ hoặc xin cọc rồi mới gửi.
ai: sale, truong_nhom
man: don
tep: loi/crm/don_chan.py, loi/web/js/don-chan.js, loi/web/js/don-chan-do.js, loi/crm/don_pos.py, loi/crm/don_xl.py, loi/crm/muc_don.py, loi/web/js/don.js, loi/crm/api_don_chan.py, loi/crm/quyen.py
tiep: don-dang-o-dau, len-don-dung
---
Mỗi đơn hoàn mất tiền giao hai chiều và công đóng gói. CRM xét lịch sử nhận, hoàn, hủy của từng khách để chỉ ra đơn nên cẩn thận.

## Ai bị xếp vào khách rủi ro

| Nhóm | Nghĩa là gì |
|---|---|
| {{loi/crm/don_xl.py:RUI_RO[bom]}} | Hoàn từ {{loi/crm/don_pos.py:HAY_HOAN[0]}} đơn và chiếm từ {{loi/crm/don_pos.py:HAY_HOAN[1]}}% trở lên, hoặc bị POS Cake báo xấu |
| {{loi/crm/don_xl.py:RUI_RO[hoan]}} | Đã hoàn ít nhất một đơn |
| {{loi/crm/don_xl.py:RUI_RO[huy]}} | Hủy từ {{loi/crm/don_xl.py:HAY_HUY}} đơn và nhiều hơn số đơn đã nhận |

Một khách có thể thuộc nhiều nhóm. Tỷ lệ hoàn tính trên tổng đơn đã nhận và đã hoàn.

## Đơn phải gọi mới gửi được

Phần này tắt sẵn. Khi tắt, CRM chỉ gợi ý đơn rủi ro cao nên gọi, đơn vẫn gửi như thường.

Muốn bật: mở [[Việc hôm nay]], bấm [[Số đo đơn dễ hoàn]], gạt [[Chặn gửi đơn dễ hoàn]]. Cần hai quyền Giá và chính sách, Xem khách và số liệu cả đội. Ban đầu chỉ Quản lý có đủ. Bật là áp dụng cho cả dự án.

Khi bật, CRM giữ đơn lại khi khách hoàn từ {{loi/crm/don_pos.py:HAY_HOAN[0]}} đơn và từ {{loi/crm/don_pos.py:HAY_HOAN[1]}}% trở lên, hoặc đơn thiếu địa chỉ. Khách chưa có đơn nào nhận hay hoàn thì chỉ bị giữ khi đơn thiếu địa chỉ.

1. Mở [[Việc hôm nay]], bấm [[Xem đơn]] ở dòng báo đơn phải gọi. Ở màn Đơn hàng thì bấm [[Gọi xác nhận]] ngay trên đơn.
2. Gọi khách, đọc lại món, giá, địa chỉ. Khách đồng ý thì bấm [[Đã gọi xác nhận]]. Việc cập nhật giao hàng của đơn đó rời danh sách hôm nay, mai hiện lại nếu đơn vẫn chưa giao.
3. Gửi đơn như thường. Đơn thiếu địa chỉ thì sửa địa chỉ trước.

Người có quyền Sửa đơn đã xong, ban đầu là Quản lý và Trưởng nhóm, bấm [[Bỏ qua]] được nhưng phải ghi lý do.

Dù bật hay tắt, mỗi đơn chờ gửi còn có điểm rủi ro kèm lý do. Điểm chỉ để gợi ý gọi trước, không tự giữ đơn. Lý do theo tỉnh so tỷ lệ hoàn trong {{loi/crm/don_chan.py:NGAY_NEN}} ngày qua.

Người xem được cả đội bấm [[Số đo đơn dễ hoàn]] ở Việc hôm nay để so tỷ lệ hoàn trước và sau một tháng. Chưa bật chặn thì chưa có số để so.

## CRM nhắc lúc lên đơn

Ở dự án có nối POS Cake, gõ số điện thoại là thấy cảnh báo ngay:

- [[Số này từng hoàn hàng]]: tỷ lệ hoàn cao nhưng mới ít đơn.
- [[Số này hay hoàn hàng]]: đủ cả số đơn lẫn tỷ lệ, nên xin cọc.
- [[POS Cake đang cảnh báo số này]].

:::vi-du
Số 0900000 101 nhận 1 đơn, hoàn 2 đơn, tức hoàn khoảng 67%. CRM xếp vào hay hoàn. Số 0900000 102 nhận 9 đơn, hoàn 1 đơn, tức 10%: không cảnh báo.
:::

## Nên làm gì

1. Đừng từ chối khách ngay. Gọi xác nhận lại món, giá, địa chỉ, ngày nhận.
2. Hỏi khéo lần trước vì sao không nhận hàng. Nhiều khi do bưu tá không gọi được.
3. Khách hay hoàn thì đề nghị chuyển khoản trước một phần.
4. Ghi kết quả gọi vào đơn để người đóng hàng biết đã được gửi chưa.

## Lọc cả loạt trước giờ gửi

Ở màn Đơn hàng, bấm [[Khách bom, hoàn]]. Trên điện thoại nút này ghi gọn là "bom, hoàn". Bạn sẽ thấy mọi đơn đang chờ gửi của khách rủi ro, không kể ngày lên đơn. Gọi lần lượt trước khi giao cho hãng.

:::hinh kho-rui-ro Đơn chờ gửi của khách rủi ro
nut | [[Khách bom, hoàn]] | Số bên cạnh là số đơn chưa gửi của khách rủi ro. Bấm để lọc.
loc | Ô [[Khách rủi ro]] | Bấm [[Thêm lọc]] để mở. Chỉ muốn xem một nhóm thì chọn ở đây, ví dụ {{loi/crm/don_xl.py:RUI_RO[huy]}}.
chang | {{loi/crm/muc_don.py:TEN[cho]}} | Chỉ đơn ở mục này là còn kịp giữ lại. Mục khác thì hàng đã đi hoặc đã xong.
tyle | [[Tỷ lệ hoàn]] của khách | Có cột riêng, đứng trước cột Thu COD. Số lấy từ POS Cake. Màu đỏ kèm chữ Hoàn nhiều hoặc Báo xấu là số cần cẩn thận, nên xin cọc. Rê chuột vào để thấy số đơn thành công, đơn hoàn. Dấu gạch ngang là POS Cake chưa ghi số này nhận hay hoàn đơn nào.
:::

Gọi xong thì ghi kết quả ngay trên đơn. Dự án đã bật đồng bộ Đã xác nhận thì đơn ở POS Cake cũng sang bước đó, xem [So số giữa POS Cake và CRM](doi-chieu-pos). Trên điện thoại mỗi đơn là một thẻ:

:::hinh kho-rui-ro-dt Ghi kết quả gọi trên điện thoại
tyle | Tỷ lệ hoàn | Nhìn trước khi gọi để biết nên hỏi gì.
goi | [[Chưa gọi]] | Bấm vào để ghi: đã xác nhận, không nghe máy, hẹn gọi lại, sai số hoặc khách báo hủy.
gui | [[Đã gửi hàng]] | Chỉ bấm khi khách đã xác nhận và hàng đã giao cho hãng.
:::

:::luu-y
Lịch sử này chỉ gồm đơn dự án của bạn biết. Khách từng bom ở nơi khác có thể chưa hiện, nên đơn lớn vẫn nên gọi xác nhận.
:::

:::do
Đơn có cảnh báo nào cũng đã có kết quả gọi xác nhận trước khi gửi.
:::
