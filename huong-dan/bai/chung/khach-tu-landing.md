---
ten: Khách từ landing page tự về CRM
hoi: Khách để lại số ở trang giới thiệu thì làm sao không bị bỏ quên?
tom: Dán một đoạn mã vào landing page, khách để lại thông tin sẽ tự về CRM, báo chuông cho người nhận, có trạng thái và người phụ trách.
ai: giam_doc, truong_nhom, sale
man: khach-web
tep: trung_tam/chuyen_khach.py, trung_tam/web/js/khach-web.js, trung_tam/web/js/khach-web-noi.js, trung_tam/web/js/khach-web-ma.js, trung_tam/khach_web.py, trung_tam/api_khach_web.py, trung_tam/nhan_khach.py
tiep: ket-noi-va-khoa, thong-bao, khach-moi-bi-nguoi
---
Khách để lại số ở landing là lúc đang quan tâm nhất. Nằm trong email hay bảng tính thì dễ bị quên. Màn Khách từ landing gom mọi khách về một chỗ và báo chuông ngay.

:::hinh khach-tu-landing Màn Khách từ landing
tab | [[Nơi nhận]] | Nối thêm landing, lấy mã, tạm dừng. Chỉ Chủ hệ thống thấy.
tt | Hàng ô trạng thái | Vừa đếm vừa lọc. Bấm [[Mới]] để gọi khách chưa ai liên hệ.
tim | Ô tìm | Gõ tên, số điện thoại, email hoặc công ty.
mo | Tên khách | Bấm để gọi, đổi trạng thái, giao người, ghi chú.
nguon | [[Từ đâu]] | Landing nào, gửi lúc nào, gửi mấy lần.
:::

## Nối một landing

Chỉ Chủ hệ thống làm được, một lần cho mỗi trang.

1. Mở Quản trị, Khách từ landing, thẻ [[Nơi nhận]], bấm [[Tạo nơi nhận]].
2. Ghi tên và địa chỉ trang, ví dụ https://tencongty.vn. Chỉ các trang ghi ở đây gửi được khách về. Trang có cả bản www thì ghi thêm một dòng.
3. Chọn người được xem và nhận chuông, bấm [[Tạo và lấy mã]].
4. Bấm [[Chép mã]], dán vào trang. Trang đã có form thì chọn [[Trang có form rồi]] và làm theo lời dẫn ở đó.
5. Mở landing, gửi thử một lượt. Thẻ chuyển sang [[Đang nhận]] là đã thông.

:::luu-y
Form phải có ô khách tích đồng ý cho liên hệ. Chưa tích thì CRM không nhận. Đoạn mã lấy từ CRM đã có sẵn ô này.
:::

## Xử lý khách mới

1. Bấm chuông hoặc mở màn, bấm tên khách.
2. Bấm số điện thoại để gọi.
3. Chọn [[Trạng thái]], [[Người phụ trách]], ghi chú, rồi bấm [[Lưu]].

Khách gửi lại trong vòng một ngày thì CRM gộp vào dòng cũ và ghi số lần gửi. Số hoặc email khác với lần trước thì thành một dòng mới, để không mất số khách vừa để lại.

## Đưa khách sang dự án bán hàng

Nơi nhận có gắn một dự án bán hàng thì khách chuyển sang màn Khách hàng của dự án đó được.

1. Mở khách, bấm [[Chuyển sang dự án]].
2. Số chưa có ở dự án thì thành khách mới, chưa giao ai. Số đã có thì CRM ghi thêm một dòng vào hồ sơ cũ, không tạo khách trùng.
3. Chuyển rồi thì có nút [[Mở ở dự án]]. Khách gửi thêm lần nữa thì nút chuyển hiện lại để gửi tiếp phần mới.

Không muốn bấm từng người thì vào tab [[Nơi nhận]], bấm [[Sửa]], tích [[Tự chuyển khách mới sang màn Khách hàng của dự án]]. Mặc định đang tắt. Chỉ khách gửi từ lúc bật mới tự sang, khách cũ thì bấm từng người. Một khách gửi dồn nhiều lần thì chỉ ba lần đầu tự sang, sau đó chờ bạn bấm.

Dự án đang tắt hay báo lỗi thì khách vẫn ở nguyên đây, có chữ [[Chưa chuyển được]] kèm lý do. Khách chỉ để email, hoặc đang ở ngăn Nghi gửi rác, thì chưa chuyển được.

## Trang bị gửi rác

Một trang nhận quá nhiều lượt trong một giờ thì các lượt sau vào ngăn [[Nghi gửi rác]], không báo từng khách. Chủ hệ thống nhận một chuông. Xem lướt ngăn này, khách thật thì đổi trạng thái sang [[Mới]], còn lại bấm [[Xóa hết ngăn này]].

Ngăn này của mỗi trang giữ tối đa {{trung_tam/khach_web.py:SO_RAC}} lượt. Gần đầy thì người nhận khách và Chủ hệ thống có chuông, mỗi ngày một lần. Đầy thì CRM bỏ lượt cũ nhất, và ghi ngay trên ngăn đã bỏ bao nhiêu lượt. Thấy chuông này thì xem ngăn sớm.

Khách trong ngăn này gửi lại khi trang đã hết bị gửi dồn thì CRM tự đưa về [[Mới]] và báo chuông. Khách do bạn tự xếp vào ngăn rác thì vẫn nằm yên ở đó.

Khách yêu cầu xóa thông tin của họ: Chủ hệ thống mở khách đó, bấm [[Xóa khách này]]. Xóa rồi không lấy lại được.

## Ai xem được

Chủ hệ thống xem mọi khách. Người khác chỉ xem khách của nơi nhận mình được chọn. Không được chọn ở đâu thì không thấy màn này.

Muốn khách sang màn Khách hàng của dự án thì xem mục Đưa khách sang dự án bán hàng.

:::do
Không còn khách nào ở ô Mới quá nửa ngày, và mỗi landing đang chạy đều ghi Đang nhận.
:::
