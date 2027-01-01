---
ten: Lên đơn nhanh mà không sai
hoi: Làm sao để đơn không sai giá, sai địa chỉ?
tom: Chọn khách, chọn món, để CRM tính ưu đãi, rồi đọc lại đơn cho khách trước khi lưu.
ai: sale, cskh
man: don
tep: loi/web/js/don.js, loi/web/js/dong-bo.js, loi/web/js/ban-kem.js, loi/crm/ban_kem.py, loi/crm/api_don.py, loi/crm/du_an.py, loi/crm/don_chan.py
tiep: khach-xin-giam-gia, so-hay-hoan
---
Đơn sai một số nhà hay một mức giá là mất tiền ship và mất khách. Phiếu lên đơn kiểm giúp bạn từng phần trước khi lưu.

:::luong
Khách | Tìm theo số, hoặc thêm mới ngay trên đơn
Món | Chạm vào sản phẩm hoặc combo
Giao | Địa chỉ, phí giao, ngày hẹn
Đọc lại | Khách đồng ý rồi mới lưu
:::

## Bước 1: Chọn khách, chọn món

Ở màn Đơn hàng, bấm [[Lên đơn]]. Phiếu mở ra, bên trái là khách, bên phải là hàng.

Dự án lấy đơn từ POS Cake phải bật đẩy đơn một lần thì mới lên đơn ở CRM được:

- Chủ hệ thống bấm [[Lên đơn]]: CRM hỏi kho xuất hàng và quyền của khóa, bấm [[Bật đẩy đi]] là xong, phiếu lên đơn mở ra luôn. Từ đó đơn lên, sửa, hủy ở CRM tự sang POS Cake.
- Có người bật trước thì CRM giữ kho của người đó và báo tên kho. Mạng đứt lúc bấm thì CRM tự kiểm lại đã bật hay chưa, bạn không phải bấm lại để dò.
- Người khác bấm mà chỉ hiện lời giải thích thì lên đơn ở POS Cake, CRM tự lấy về sau ít phút, và nhờ Chủ hệ thống bật.

Mỗi dự án bật riêng. Bật rồi thì đừng lên lại cùng một đơn ở POS Cake, sẽ thành hai đơn.

:::hinh don-len-khach Chọn khách bên trái, chọn hàng bên phải
tim | Gõ số điện thoại hoặc tên | Khách đã có trong CRM thì hiện ngay để chọn.
them | [[Thêm khách mới]] | Khách chưa có thì thêm ngay trên đơn, không phải thoát ra.
dan | [[Dán tin nhắn của khách]] | Dán nguyên đoạn khách nhắn, CRM điền tên, số, địa chỉ. Xem lại rồi hãy đi tiếp.
combo | Chọn combo | Chạm một lần là đủ các món trong combo, giá ưu đãi tự tính.
mon | Chọn món lẻ | Chạm vào món để thêm vào đơn.
:::

Chọn món xong, có khi hiện thêm dòng [[Khách hay lấy cùng]]. Đó là những món được mua chung ít nhất {{loi/crm/ban_kem.py:DU}} đơn, và nhiều hơn hẳn mức tình cờ. Hỏi khách một câu, khách ưng thì bấm vào món đó để thêm. Không thấy dòng này nghĩa là chưa đủ đơn để gợi ý.

## Bước 2: Kiểm địa chỉ, tiền, đọc lại cho khách

:::hinh don-len-tien Đọc lại từng phần trước khi bấm Lên đơn
dc | Địa chỉ giao | Đủ số nhà, phường xã, tỉnh thành. Gõ tên phường, xã là có gợi ý theo địa chỉ mới và cũ, bấm để chọn.
phi | [[Phí giao]] | Nhập số tiền, hoặc bấm [[Miễn phí]].
hen | [[Thanh toán, hẹn giao]] | Khách trả khi nhận hay chuyển khoản, hẹn ngày nào.
loi | [[Lời đọc]] | Mở ra để đọc nguyên đơn cho khách nghe.
ok | [[Đã đọc lại đơn, khách đồng ý]] | Chỉ đánh dấu khi khách đã đồng ý.
tong | Tổng tiền khách trả | Đúng với số vừa đọc cho khách thì bấm [[Lên đơn]].
:::
:::vi-du
Chị Lan mua 2 hộp giá 200.000đ, phí giao 30.000đ. Lời đọc ghi đủ tên món, tổng 430.000đ, địa chỉ và ngày giao. Chị sửa lại số nhà, bạn sửa ngay và đọc lại lần nữa.
:::

## Khách từng mua

Bấm [[Mua lại đơn trước]] để chép món của đơn cũ. Ưu đãi đã hết thì CRM tính theo giá hiện tại và báo cho bạn biết.

## Nếu chưa lưu được

- [[Giá bán chưa được duyệt]]: quản lý chưa duyệt giá món đó, nhắn quản lý trước khi báo khách.
- Khách đang có đơn chưa giao xong: CRM hỏi lại có đúng khách muốn đặt thêm không, tránh lên trùng.
- Khách đang có khiếu nại chưa xử lý xong: giải quyết xong mới bán tiếp.

## Lên đơn xong mà chưa gửi được

Chỉ gặp khi quản lý đã bật chặn gửi đơn dễ hoàn, ban đầu phần này tắt. Khi bật, khách từng hoàn nhiều hoặc đơn thiếu địa chỉ thì phải gọi xác nhận rồi mới gửi được. Đơn đó có nút [[Gọi xác nhận]], cách làm và chỗ bật xem [Nhận ra số hay hoàn hàng](so-hay-hoan).

:::do
Đơn nằm ở mục Chờ chuyển hàng, khách có việc theo dõi giao hàng.
:::
