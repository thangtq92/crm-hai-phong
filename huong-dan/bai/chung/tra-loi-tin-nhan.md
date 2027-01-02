---
ten: Trả lời tin nhắn và lên đơn từ tin nhắn
hoi: Khách nhắn nhiều Page, làm sao không bỏ sót ai?
tom: Tin nhắn mọi Page về một màn. Trả lời khách sắp mua trước, xin đủ thông tin rồi lên đơn ngay tại chỗ.
ai: sale, cskh, truong_nhom
man: tin-nhan
tep: loi/web/js/chat.js, loi/web/js/chat-soan.js, loi/web/js/cho-khach.js, loi/crm/api_chat.py, loi/crm/cho_khach.py, loi/crm/api_cho_khach.py, loi/crm/nguon/pk_chat.py, loi/crm/nguon/chat_nhac.py, loi/crm/nguon/ai_soan.py, loi/crm/nguon/ai_chat.py, loi/crm/quyen.py, trung_tam/cho_khach.py
tiep: len-don-dung, khach-moi-bi-nguoi
---
Khách nhắn hỏi mua mà chờ lâu thì sang chỗ khác. Màn Tin nhắn khách gom tin của mọi Page và chỉ ra ai đang chờ, ai sắp mua, để bạn trả lời đúng người trước.

:::luu-y
Màn này chỉ hiện ở dự án có bật nối tin nhắn Pancake.
:::

## Trả lời đúng người trước

:::hinh ban-chat Chọn khách bên trái, trả lời bên phải
tiem | [[Khách tiềm năng]] | Bấm ngôi sao để chỉ xem khách có ý mua. Ai đang chờ thì đứng trên.
cho | Khách đang chờ | Dòng này ghi mức Nóng, Quan tâm và số phút khách đã chờ.
nhan | Nút Nhận | Bấm để mọi người biết bạn đang lo khách này. Bấm Trả lại nếu nhận nhầm.
the | Thẻ | Chạm để gắn thẻ hoặc bỏ thẻ. Thẻ này cũng đổi bên Pancake.
soan | Ô trả lời | Gõ rồi bấm [[Gửi]]. Gõ dấu / để lấy câu trả lời nhanh.
tt | [[Thông tin]] | Khách muốn gì, ghi chú, các đơn đã mua.
:::

1. Bấm ngôi sao, làm từ trên xuống. Khách [[Nóng]] là khách đã để lại số, hỏi mua, hỏi giá.
2. Trả lời, xin nốt điều còn thiếu: số điện thoại, địa chỉ, màu, size.
3. Khách chưa mua ngay thì gắn thẻ và ghi chú, để người sau đọc là hiểu.
4. Xong câu chuyện thì bấm [[Xong]]. Khách nhắn tiếp thì tự hiện lại.

Tìm theo tên, số điện thoại hoặc chữ trong tin thì kết quả chỉ gồm khách bạn phụ trách và khách chưa ai nhận, tối đa 500 khách mới nhất. Nhiều hơn thì gõ thêm chữ.

Khách chờ quá {{trung_tam/cho_khach.py:NGUONG}} phút mà chưa ai trả lời thì chuông báo người phụ trách. Khách chưa ai phụ trách thì báo mọi người đang trong ca. Quá {{trung_tam/cho_khach.py:NGUONG_TRUONG}} phút thì báo thêm trưởng nhóm. Trả lời hoặc bấm [[Xong]] là tin tự hết. Khách nhắn ngoài giờ thì tính từ đầu ca sau. Bấm [[Báo ra máy]] để nhận báo cả khi đang mở trang khác.

:::luu-y
- Khách im quá 7 ngày thì có thể không gửi được tin nữa. Nên xin số điện thoại sớm.
- Trả lời bình luận thì mọi người đều thấy. Đừng ghi số điện thoại, địa chỉ của khách ở đó.
:::

:::luu-y
Mỗi ảnh gửi khách tối đa 500 KB. Gửi quá nhanh, hoặc gửi một câu tới lần thứ sáu trong một phút, thì CRM bảo chờ một chút và tin đó chưa tới khách. Mức này để khách không bị dội tin và Page không bị Facebook hạn chế.
:::

## Lên đơn từ tin nhắn

Khách đồng ý mua thì bấm [[Tạo đơn]]. CRM gom sẵn món, tên, số điện thoại, địa chỉ tìm thấy trong tin nhắn.

:::hinh ban-chat-don Xem lại đơn nháp trước khi lên đơn
mon | Món khách chọn | Kiểm mã, màu, size, số lượng.
nguoi | [[Người nhận]] | Tên và số điện thoại khách đã nhắn.
thieu | [[Còn thiếu:]] | Hỏi khách nốt những điều này.
len | [[Lên đơn]] | Mở phiếu lên đơn, đã điền sẵn phần có rồi. Đọc lại cho khách rồi mới lưu.
:::

:::vi-du
Chị Lan nhắn "lấy cho chị 1 áo xanh size M" kèm số điện thoại. Mục Còn thiếu ghi địa chỉ. Bạn nhắn xin địa chỉ, chị gửi, bạn bấm Lên đơn.
:::

Dự án có bật AI thì CRM còn tóm tắt khách muốn gì và gợi ý câu trả lời. Chạm vào câu gợi ý để đưa xuống ô trả lời, sửa rồi mới gửi. CRM không bao giờ tự nhắn khách.

Khi khách đang chờ và có nhắc tới một món, ngay trên ô trả lời CRM ghi món đó còn hay hết, kèm giờ lấy số từ POS Cake. Ghi "chưa có số tồn" thì hỏi kho. Xem dòng này trước khi hứa với khách.

:::luu-y
Khách đang bực, khiếu nại, xin giảm giá hoặc hỏi về sức khỏe, công dụng thì CRM hiện khung vàng và không đưa câu gợi ý. Bạn đọc kỹ rồi tự trả lời.
:::

## Trên điện thoại

:::hinh ban-chat-dt Chạm một khách để mở, chuyển phần ở hàng trên
tab | [[Tin nhắn]], [[Thông tin]], [[Tạo đơn]] | Ba phần nằm chung một hàng, chạm để chuyển.
the | Thẻ | Vuốt ngang nếu có nhiều thẻ.
soan | Ô trả lời | Gõ, kèm ảnh rồi gửi như trên máy tính.
:::

## Trưởng nhóm: giao khách và xem ca nào bỏ sót

Bấm [[Khách chờ]] ở đầu màn. Nút này chỉ hiện với người được chia khách.

1. Mục [[Chưa ai phụ trách]] xếp khách chờ lâu nhất lên trên. CRM chọn sẵn người đang trong ca và giữ ít khách chờ nhất.
2. Đổi người khác nếu cần, rồi bấm [[Giao]]. CRM không tự giao.
3. Mục [[Theo ca]] cho biết mỗi ca có bao nhiêu khách nhắn, bao lâu thì trả lời, bỏ sót mấy khách. Chọn ngày để xem lại.

Khách [[Bỏ sót]] là khách chờ quá {{trung_tam/cho_khach.py:NGUONG_TRUONG}} phút trong giờ làm mà chưa ai trả lời. Trả lời muộn vẫn tính là bỏ sót. Hết ca cuối, chuông gửi một tin tổng kết cho trưởng nhóm và Chủ hệ thống.

:::quan-ly
Nối Page, bật lấy tin và cho phép trả lời ở nút [[Cài đặt]] ngay trên màn này. Các công tắc đó do Chủ hệ thống, hoặc người được cấp quyền [[Bật kết nối, đặt trần tiền]]. Nội dung tin tự xóa sau {{loi/crm/nguon/pk_chat.py:GIU}} ngày. Khách và đơn hàng vẫn giữ.

Ghép người bên Pancake với nhân viên CRM cũng ở [[Cài đặt]]. Mỗi lần ghép hay bỏ ghép đều ghi vào Nhật ký: ai làm, ghép ai với ai.

Tắt lấy tin mà vẫn cho trả lời thì tin gửi từ CRM vẫn tới khách, nhưng tin mới của khách không về màn này nữa. Mở Pancake để xem.

AI đang tắt sẵn. Chủ hệ thống dán khóa Claude trước. Có khóa rồi thì Chủ, hoặc người được cấp quyền [[Bật kết nối, đặt trần tiền]], mở [[Cài đặt]], phần [[AI đọc tin, soạn đơn]], gạt công tắc sang [[Đang bật]]. Bật lên là nội dung chat được gửi sang Claude để đọc; CRM che tên, số điện thoại, địa chỉ trước khi gửi nhưng cách viết lạ có thể lọt. AI trả lời sai mẫu thì CRM báo lỗi và giữ nguyên kết quả đọc lần trước. Không nối được tới Claude thì CRM thử lại sau và không trừ lượt trong ngày.

Đang bật mà khóa hỏng hay hết tiền thì AI tự tắt. Người có quyền trên thấy dải báo ở đầu màn, bấm [[Ẩn]] để đóng. Lý do vẫn nằm trong [[Cài đặt]].

Cũng trong phần đó, mở [[Câu AI soạn được dùng tới đâu]] để xem bao nhiêu câu được gửi nguyên, sửa rồi gửi hoặc bỏ, khách hỏi lại bao nhiêu và tiền AI mỗi đơn chốt. Dưới {{loi/crm/nguon/ai_soan.py:DU_CAU}} câu thì màn ghi Chưa đủ số.

Ngay dưới là [[AI đọc đúng tới đâu, so với đơn thật]]. CRM lấy lần AI đọc gần nhất trước khi đơn lên, so mã hàng, màu, size, số lượng với đơn thật. Phần này còn cho biết khách AI xếp nóng, ấm, nguội có mua trong {{loi/crm/nguon/ai_cham.py:HAN}} ngày sau không, và giá trong câu soạn có khớp danh mục không. Mỗi dòng ghi rõ tính trên bao nhiêu đơn hay lần hỏi, ít hơn {{loi/crm/nguon/ai_cham.py:DU}} thì ghi Chưa đủ số, chưa có gì thì ghi Chưa có số. Xem các số này không gọi AI, không tốn tiền.
:::

:::do
- Mục Khách tiềm năng không còn ai ghi Chờ màu đỏ.
- Khách đã chốt nào cũng có đơn.
:::
