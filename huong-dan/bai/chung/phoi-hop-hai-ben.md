---
ten: Phối hợp hai bên: việc đang nằm ở ai
hoi: Việc đang chờ mình hay chờ khách, hôm nay phải giục ai, khách nhờ thêm việc thì nhận thế nào?
tom: Mở màn Phối hợp mỗi sáng là thấy hai cột, chờ phía mình và chờ khách. Khách nhờ gì thì ghi thành yêu cầu, có người trả lời và có ngày hẹn.
ai: quanly, giam_doc, truong_nhom, marketing
man: phoi-hop
tep: loi/crm/dv_phoi.py, loi/crm/dv_phoi_mang.py, loi/web/js/dv-phoi-mang.js, loi/crm/dv_yc.py, loi/crm/dv_yc_doc.py, loi/crm/dv_ma_tran.py, loi/crm/api_dv_phoi.py, loi/crm/api_dv_yc.py, loi/web/js/dv-phoi-hop.js, loi/web/js/dv-yeu-cau.js
tiep: cong-doi-tac, hop-dong-cam-ket, du-an-dich-vu, chi-so-cac-ky
---
Dự án chậm thường vì một việc nằm im mà bên này tưởng bên kia đang làm. Màn Phối hợp trả lời đúng một câu: việc đang nằm ở ai, từ bao giờ.

## Đang chờ ai

:::hinh ph-cho Việc chờ hai bên trên một màn
loc | Hàng ô số | Bấm [[Quá hạn]], [[Đang chặn việc khác]] hoặc [[Chưa rõ ai]] để lọc.
cham | Số ngày trễ mỗi bên | Tính riêng từng bên. Ngày khách giữ không tính vào phần của mình.
minh | Một việc | Việc gì, ai đang giữ, đã chờ mấy ngày. Bấm vào để mở.
han | Hạn | Việc trễ nhất đứng trên cùng.
chep | [[Chép lời nhắc]] | Có sẵn danh sách việc đang chờ khách, dán vào nhóm chat.
:::

1. Mở màn mỗi sáng, xem cột bên trái trước: đó là việc phía mình phải làm.
2. Việc ghi "chưa rõ ai" thì sửa ngay. Bấm vào, chọn người làm hoặc người duyệt.
3. Sang cột khách, bấm [[Chép lời nhắc]], đọc lại rồi gửi. CRM không tự gửi gì cho khách.

Ngày trễ phía mình tính từ hạn đặt lúc đầu. Lùi hạn thì phải ghi lý do, và số ngày đã trễ vẫn còn.

Trên điện thoại hai cột nằm chồng nhau, bấm tên cột để đổi.

### Dự án đông người: xem riêng phần của ai

- Bấm [[Việc của tôi]] để chỉ thấy việc mình đang giữ và việc của mình đang chờ bên kia.
- Chọn nhóm việc hoặc tên một người ở hai ô bên cạnh. Số trong ngoặc là số việc đang nằm ở đó.
- Trên máy tính có thêm ô [[Cả hai bên]] để xem riêng một bên cho rộng.

### Ai lo mảng nào

Tab [[Ai lo mảng nào]] gom theo loại hạng mục: mỗi mảng có ai hai bên tham gia, việc đang chờ bên nào, bao nhiêu việc trễ hoặc chưa rõ ai. Bấm tên người hay tên mảng để xem từng việc.

Bảng tự tính từ người làm, người duyệt ghi ở hạng mục. Muốn đổi thì sửa ở hạng mục, không phải nhập riêng.

## Yêu cầu của khách

Khách nhắn, gọi hay gửi mail nhờ việc gì thì bấm [[Ghi yêu cầu]] và chép đúng lời khách. Khách dùng [Cổng đối tác](cong-doi-tac) thì tự gửi, yêu cầu hiện sẵn ở đây.

:::hinh ph-yeu-cau Danh sách yêu cầu
them | [[Ghi yêu cầu]] | Ghi việc khách cần, ngày khách mong, mức gấp.
tra | [[Chờ mình trả lời]] | Phải trả lời trong {{loi/crm/dv_yc.py:TRA_LOI}} ngày làm việc.
hen | [[Mình hẹn]] | Ngày mình cam kết. Màu đỏ là đã quá ngày hẹn.
tt | Trạng thái | Kèm việc còn phải làm, ví dụ [[Cần báo khách]].
:::

Mỗi yêu cầu trả lời bằng một trong ba nút:

- [[Nhận]]: chọn trong hay ngoài hợp đồng, hẹn ngày, tạo việc.
- [[Hỏi thêm]]: chưa đủ thông tin. Đồng hồ dừng tới khi khách bổ sung.
- [[Từ chối]]: ghi lý do để gửi khách.

:::hinh ph-nhan Nhận một yêu cầu
pv | Trong hay ngoài hợp đồng | Ngoài hợp đồng thì chọn phụ lục đang hiệu lực. Chưa có phụ lục thì người có quyền duyệt phải xác nhận làm không tính phí và ghi lý do.
hen | [[Ngày mình hẹn khách]] | Khác với ngày khách mong. Chỉ hẹn ngày mình làm được.
viec | [[Hạng mục mới]] hoặc [[Hạng mục có sẵn]] | Yêu cầu luôn đi kèm một hạng mục, để có người làm và có hạn.
lui | Việc nào nhường chỗ | Chỉ hiện khi yêu cầu gấp. Chọn việc lùi lại, hoặc tích [[Không ảnh hưởng việc nào]].
:::

Làm xong hạng mục, yêu cầu hiện [[Cần báo khách]]. Bấm [[Xong, báo khách]] để khép lại. Khách không dùng cổng đối tác thì mở yêu cầu, bấm [[Chép]] ở phần lời trả lời rồi gửi qua chat.

## Người hai bên

1. Mở tab [[Người hai bên]], bấm [[Thêm người]] để ghi người quyết định, đầu mối, người duyệt chuyên môn phía khách.
2. Chưa rõ chọn vai nào thì bấm [[Mỗi vai làm được gì]].
3. Bấm một người để xem họ đang giữ việc nào. Danh sách dài thì gõ tên, chức danh, mảng vào ô tìm, hoặc chọn vai ở ô [[Tất cả vai trò]]. Người nghỉ việc thì bỏ khỏi danh sách, rồi gán lại việc của họ. Kênh họ đang giữ cũng về chưa ai giữ.
4. Muốn khách tự vào xem và duyệt thì mời họ ngay trong hộp này, cách làm ở bài [Cổng đối tác](cong-doi-tac).

## Ma trận việc

:::hinh ph-ma-tran Mỗi nhóm việc, vai nào làm, vai nào duyệt
them | [[Thêm nhóm]] | Thêm một nhóm việc riêng của dự án.
dong | Một nhóm việc | Bấm vào để sửa. Bấm lại chữ đang chọn để bỏ.
chu | Bốn chữ | L là làm, D là duyệt, G là góp ý, B là được báo.
:::

Dự án mới thì bấm [[Dùng mẫu 8 nhóm việc rồi sửa]], sửa cho đúng, rồi thống nhất với khách ở buổi họp đầu. Dòng chữ cam dưới tên nhóm là chỗ còn thiếu, ví dụ chưa vai nào làm.

:::luu-y
Ma trận để hai bên thống nhất với nhau. Bảng này không cấp quyền trong CRM.
:::

## Hay gặp

- **Không thấy nút Nhận.** Bạn chưa có quyền giao hạng mục, nhờ quản lý dự án.
- **Không khép được yêu cầu.** Còn hạng mục của yêu cầu chưa xong.
- **Không đổi được ngày hẹn.** Ngày mới sớm hơn hạn của việc đang làm. Đổi hạn của việc đó trước.
- **Báo có người vừa sửa.** Mở lại để xem bản mới rồi sửa hoặc bỏ tiếp.
- **Bỏ nhầm một mục.** Màn chưa có nút lấy lại. Dữ liệu vẫn còn, nhờ người quản trị phần mềm khôi phục.

:::do
Không còn việc nào ghi chưa rõ ai, và không yêu cầu nào quá hạn trả lời.
:::
