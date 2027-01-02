---
ten: Trao đổi công việc trong Chat nội bộ
hoi: Làm sao để việc nhắn trong nhóm không trôi, và biết ai đã nhận?
tom: Nhắn nhóm hoặc nhắn riêng ngay trong CRM. Mỗi chuyện gom vào một chủ đề, việc giao đi có người nhận và hạn, CRM tự nhắc khi sắp tới giờ.
ai: moi_nguoi
man: chat-nb
tep: trung_tam/nv_ai_giao.py, trung_tam/nv_ai_tin.py, trung_tam/nv_ai_chuong.py, trung_tam/nv_ai_nhan.py, trung_tam/nv_ai_nhom.py, trung_tam/xem_link.py, trung_tam/trao_doi_link.py, trung_tam/chan_don.py, loi/crm/chong_don.py, loi/web/js/trao-doi.js, trung_tam/web/js/trao-doi-man.js, trung_tam/web/js/trao-doi-ve.js, trung_tam/web/js/trao-doi-soan.js, trung_tam/web/js/trao-doi-luu.js, trung_tam/web/js/trao-doi-ds.js, trung_tam/web/js/trao-doi-cu-chi.js, trung_tam/web/js/trao-doi-hop.js, trung_tam/web/js/trao-doi-giao.js, trung_tam/web/js/trao-doi-lenh.js, trung_tam/web/js/trao-doi-nhom.js, trung_tam/trao_doi.py, trung_tam/trao_doi_phong.py, trung_tam/trao_doi_tin.py, trung_tam/trao_doi_ghim.py, trung_tam/trao_doi_anh.py, trung_tam/trao_doi_viec.py, trung_tam/trao_doi_phieu.py, trung_tam/trao_doi_ht.py, trung_tam/trao_doi_du_an.py, trung_tam/nv_ai_noi.py, trung_tam/nv_ai_khoa.py, trung_tam/nv_ai_loc.py, trung_tam/web/js/pl-ai-noi.js, trung_tam/yc_tro_ly.py, trung_tam/viec_ket.py, trung_tam/web/js/viec-ket.js
tiep: thong-bao, mot-ngay-voi-crm
---
Trưởng nhóm nhắn "gọi lại khách giúp anh" vào nhóm chat. Mười tin sau, câu đó trôi mất, chiều hỏi lại thì không ai làm. Chat nội bộ giữ câu đó thành một việc có tên người, có hạn, và nhắc đúng lúc.

## Nhắn tin và trả lời theo chủ đề

Trên máy tính, trong dự án thì bấm Chat nội bộ ở menu trái. Trên điện thoại và ở Trung tâm, bấm nút [[Chat]] ở góc trên bên phải, màn nào cũng có. Số bên cạnh là số tin chưa đọc. Trên máy tính, menu bên trái tự thu gọn còn biểu tượng để màn chat rộng ra, rời màn thì menu trở lại như cũ.

:::hinh nb-chat Một nhóm đang trao đổi
tao | Nút dấu cộng | Tạo nhóm chat, hoặc nhắn riêng cho một người.
tin | Rê chuột vào tin | Thanh nút hiện ra: 👀 là đã xem, đã nhận. Nút ba chấm có đủ mọi thao tác.
cd | Số trả lời dưới tin | Bấm để mở cả chuyện đó ở bên phải.
soan | Ô nhắn tin | Gõ @ rồi chọn tên để nhắc đúng người.
xem | Chữ dưới tin của bạn | Bấm để xem ai đã xem, ai mới nhận, ai chưa nhận.
:::

1. Bấm một nhóm hoặc một người ở cột trái.
2. Gõ tin, bấm Enter để gửi. Muốn xuống dòng thì giữ Shift rồi bấm Enter.
3. Trả lời nhanh một tin thì bấm nút Trả lời của tin đó, trên điện thoại kéo tin sang phải. Câu trả lời mang theo đoạn trích của tin gốc. Chuyện cần bàn dài thì bấm nút Chủ đề, câu trả lời nằm riêng một chỗ, không chen vào chuyện khác của nhóm.
4. Câu trả lời cả nhóm cần thấy thì tích [[Gửi cả vào nhóm]].

Danh sách dài thì bấm [[Chưa đọc]] để chỉ xem chỗ có tin mới. Bấm tên một phần như Đã ghim, Nhóm, Nhắn riêng để thu gọn phần đó, chỗ có tin mới vẫn hiện. Có người đang soạn thì tên họ hiện ngay trên ô nhắn tin.

Tin bạn gửi nằm bên phải, nền xanh. Tin của người khác nằm bên trái, có ảnh và tên. Tin nhắc tên bạn có nền vàng.

Tin dài bao nhiêu cũng gửi được, tối đa 20.000 chữ. Tin dài tự thu gọn trong khung chat, bấm [[Xem thêm]] để đọc hết.

Dán link vào tin rồi gửi thì dưới tin có thẻ gồm ảnh, tiêu đề, mô tả và tên trang. Tin gửi đi ngay, thẻ hiện sau vài giây. Tin có nhiều link thì thẻ là của link đầu tiên. Trang nào phải đăng nhập mới xem được, hoặc không cho lấy, thì không có thẻ, link vẫn bấm được. Link một màn trong CRM chỉ hiện tên màn, không hiện số liệu. Link bài hướng dẫn chỉ hiện tên bài với người đọc được bài đó.

Mỗi người thả một icon trên một tin. Thả icon khác thì icon mới thay icon cũ, bấm lại đúng icon đó là bỏ.

Trong nhóm, ảnh nhỏ của người đã xem nằm ngay dưới tin mới nhất họ đọc tới, sát bên phải. Ai xem trước đứng bên trái. Bấm vào ảnh nhỏ, hoặc chữ dưới tin của mình, để xem ai đã xem, ai mới nhận, ai chưa nhận.

:::luu-y
Ảnh nặng thì CRM tự nén lại trước khi gửi, vẫn đủ rõ để xem trên màn hình. Mỗi tin tối đa 6 ảnh. Chat không gửi được video, hãy dán link video vào tin.

Gửi quá nhiều tin trong vài giây, hoặc lặp đi lặp lại một câu, thì CRM bảo chờ một chút. Cố gửi tiếp nhiều lần thì phần gửi tin tạm khóa 5 phút, rồi tự mở lại. Làm việc bình thường không chạm tới mức này.

Mạng rớt lúc gửi thì tin vẫn nằm trong khung chat, có mạng lại CRM tự gửi tiếp, không ra hai tin. Tin nào CRM không nhận thì có nút [[Gửi lại]]. Máy dùng chung mà người khác đã đăng nhập thì tin đang chờ của bạn chưa gửi, không ra tên người kia. Đăng nhập lại tài khoản của bạn rồi bấm gửi lại. Chữ đang gõ dở được giữ riêng cho từng cuộc trò chuyện trên máy đó, đăng xuất thì xóa.
:::

Nhóm nào có nhân sự AI thì cạnh tên có nhãn AI kèm vai, hoặc nhãn Người. Mỗi nhân sự AI có tên người riêng, ví dụ Phan Trung Kiên, Kiểm thử. Nhân sự AI chào người mới, trong ngày nhắc người phụ trách chỗ nào đang kẹt, sáng và cuối ngày điểm việc.

Tin có nhắc bạn kèm nút [[Tôi nhận]] là việc đang chờ bạn:
- Bấm [[Mở để làm]] để xem, bấm [[Tôi nhận]] khi bạn làm. Chỉ bạn bấm được, bấm lại không đổi giờ nhận.
- Không làm được thì bấm [[Không nhận]], ghi lý do ngắn. Lý do chỉ gửi Chủ hệ thống, nhóm không thấy.
- Đã nhận mà không làm tiếp được thì bấm [[Trả lại việc]], cũng ghi lý do.
- Việc đã chuyển cho người khác thì bạn có chuông báo và nút ở tin cũ không còn.
- Chỗ gợi ý trong tin là của nhân sự AI, bạn quyết cách làm.

Giao việc cho nhân sự AI ngay trong nhóm của họ:
- Gõ @ rồi gõ tên hoặc vai, ví dụ @kiên hay @kiểm thử, chọn người, viết kèm việc cần làm. Việc vào Sổ yêu cầu ở ngăn Chờ duyệt, người đó trả lời mã việc. Được duyệt, đội nhận, làm xong đều báo lại trong đúng chủ đề.
- Việc giao cho đội Marketing, Media, Quảng cáo chạy ở Trợ lý chuyên môn của dự án. Còn thiếu ô nào thì người đó hỏi lại trong chủ đề, trả lời mỗi ô một dòng, ví dụ Chủ đề bài: quản lý kho. Muốn bỏ thì trả lời Bỏ. Được duyệt là CRM mở việc trong vài phút, gửi link, rồi báo khi chờ duyệt, xong hoặc vướng.
- Việc đã duyệt từ trước khi có cách làm này không tự mở. Người duyệt bản vào Duyệt việc, ngăn Chờ đội nhận, bấm [[Mở ở dự án]] ở từng việc cần làm. Dự án đang tắt thì dòng việc ghi CRM thử lại lúc mấy giờ, không phải bấm lại.
- Muốn chạy ở dự án khác thì viết đúng tên dự án đó trong tin, bạn phải có hồ sơ ở đó. Nhắc tên Leader của đội thì cả chuỗi việc chạy lần lượt.
- Nhắc tên rồi hỏi tới đâu rồi: người đó trả lời việc bạn giao đang tới đâu, chỗ kẹt nào đã có người nhận, chỗ nào chưa.
- Chào cả nhóm: Leader của đội trả lời tình hình chung.

Hỏi nhân sự AI bằng lời thường: gõ @ chọn tên, viết câu hỏi, ví dụ Theo bạn nên viết bài về kho trước hay về sản xuất trước? Người đó trả lời trong đúng chủ đề. Phần này chỉ chạy khi người duyệt bản đã bật. Chưa bật, hoặc tháng này hết mức tiền, thì nhân sự AI nói rõ và chỉ trả lời theo sổ việc.

Câu hỏi rõ ràng thì được trả lời, không ghi thành việc. Câu chưa rõ là hỏi hay giao, ví dụ Viết bài về kho được không?, thì nhân sự AI trả lời như câu hỏi và chỉ thêm cách giao việc. Muốn giao thì viết thẳng việc cần làm, ví dụ Viết giúp tôi bài về quản lý kho.

- Câu hỏi và tối đa 12 tin trước đó của chính bạn trong chủ đề được gửi tới AI Claude. Không gửi tin của người khác, ảnh, tin nhóm khác, tin riêng.
- Câu có dấu hiệu nói về khách, tiền, mật khẩu, số điện thoại, địa chỉ, đường dẫn thì CRM không gửi, nhân sự AI nói rõ để bạn hỏi lại.
- Máy chỉ chặn được câu có dấu hiệu dễ nhận. Tên viết thường, số tiền viết bằng chữ, mật khẩu không ghi rõ vẫn có thể gửi đi. Đừng viết thông tin khách khi hỏi AI.
- Mỗi người hỏi được 20 câu một giờ, mỗi nhóm 60 câu một ngày.

Chú ý: AI có thể trả lời sai, số liệu quan trọng thì kiểm lại. AI chỉ trả lời, không tạo việc, không duyệt, không đăng bài. Tin trong nhóm không bao giờ tự được duyệt.

Bật trò chuyện, dành cho người duyệt bản: mở Phòng Công nghệ, thẻ Báo cáo đội AI, khối Trò chuyện bằng AI. Bấm [[Dán khóa AI]], rồi [[Bật trò chuyện]] và đặt mức tiền mỗi tháng. Bấm [[Thử một câu]] để chắc là chạy. Khối này cho biết tháng này đã dùng bao nhiêu, ghi Đã hết mức tháng này khi phần còn lại không đủ cho một câu. Bấm [[Tắt]] là dừng ngay.

## Gửi tin khẩn

Người nhận đã hết ca thì tin của bạn vẫn tới, nhưng máy họ không kêu, đầu ca sau CRM mới báo gộp. Việc không chờ được thì bấm nút [[Đánh dấu tin khẩn]] ở ô nhắn tin rồi mới gửi. Tin có chữ Khẩn màu đỏ và kêu ngay.

Trong nhóm, tin khẩn phải nhắc tên người cần xem. Mỗi giờ gửi được 10 tin khẩn. Xem loại nào để im, loại nào vẫn kêu ở [Nhận, gửi thông báo](thong-bao).

## Ghim, chép, thu hồi và xóa tin

Máy tính: bấm chuột phải vào tin, hoặc bấm nút ba chấm. Điện thoại: chạm giữ tin.

:::hinh nb-lenh Bảng thao tác với một tin
dau | Tin ghim | Nằm trên đầu, cả nhóm cùng thấy. Bấm để nhảy tới tin.
ghim | [[Ghim]] | Đưa tin lên đầu cuộc trò chuyện.
chon | [[Chọn nhiều]] | Chọn vài tin rồi làm một lần.
thu | [[Thu hồi]] | Gỡ tin cho cả nhóm.
xoa | [[Xóa]] | Chỉ ẩn ở phía bạn.
:::

| Nút | Ai không còn thấy tin | Ai bấm được |
|---|---|---|
| [[Thu hồi]] | Cả nhóm, chỉ còn dòng "Tin đã thu hồi" | Người gửi. Trưởng nhóm gỡ được tin của người khác |
| [[Xóa]] | Chỉ mình bạn, trên mọi máy của bạn | Ai cũng xóa được ở phía mình |

Nhắn nhầm thì dùng Thu hồi. Muốn khung chat của mình gọn lại thì dùng Xóa. Cả hai đều không lấy lại được.

Gõ sai thì bấm [[Sửa]] ở tin của mình, không cần thu hồi. Tin chuyển tiếp thì không sửa được. Tin giao việc đã có phiếu chi tiết mà việc chưa xong thì mở phiếu, hủy việc trước rồi mới thu hồi được tin.

Công ty bật lời khen thì bảng thao tác có thêm nút [[Khen]], để khen người viết tin hoặc người đã làm xong việc trong tin. Cách khen xem [Trang của tôi](trang-cua-toi).

Mỗi cuộc trò chuyện ghim được 5 tin. Ai trong nhóm cũng ghim được, còn bỏ ghim thì là người đã ghim hoặc trưởng nhóm. Nhắn riêng thì cả hai người đều bỏ được.

:::hinh nb-chon Chọn nhiều tin trên điện thoại
tin | Ô chọn | Chạm vào tin để chọn hoặc bỏ chọn.
nut | Thanh thao tác | [[Chép]], [[Chuyển tiếp]], [[Thu hồi]], [[Xóa]] cho mọi tin đã chọn.
huy | [[Hủy chọn]] | Trở lại nhắn tin.
:::

Chép nhiều tin thì mỗi tin có kèm tên người nhắn và giờ. Mỗi lần chọn được 50 tin, chuyển tiếp được 20 tin, tới nhiều nhất 10 nơi.

Tìm tin cũ: gõ vài chữ vào ô [[Tìm người, nhóm, tin]] ở đầu danh sách, không cần dấu. Chỉ tìm trong một cuộc trò chuyện thì mở cuộc đó, bấm hình kính lúp [[Tìm trong cuộc trò chuyện này]]. CRM chỉ tìm ở nơi bạn đang có mặt.

:::luu-y
Nút Thu hồi mờ đi khi trong các tin đã chọn có tin của người khác. Việc bạn chưa làm xong thì chưa xóa được, để không quên việc.
:::

## Giao việc ngay trong nhóm

:::hinh nb-viec Hộp Giao việc
nd | [[Việc chính]] | Một câu, bắt đầu bằng động từ. Gõ @ để chọn cả nhóm hoặc từng người.
ai | [[Người phụ trách chính]] | Bấm [[Chọn người]], hoặc [[Cả nhóm]]. Nhiều người thì mỗi người báo xong riêng.
han | [[Hạn]] | Chọn giờ, hoặc bấm nút giờ có sẵn.
phoi | [[Người phối hợp]] | Cùng làm, không phải báo xong.
xong | [[Thế nào là xong]] | Cần ghi khi việc có chi tiết.
gui | [[Giao việc]] | Việc hiện trong nhóm và báo riêng cho người nhận.
:::

Việc nhỏ chỉ cần ba mục: việc chính, người phụ trách, hạn. Việc lớn hơn thì điền thêm người phối hợp, việc cần làm, việc con, mô tả, ảnh hoặc link ngay trong hộp này. Có một trong các mục đó thì CRM mở luôn phiếu việc cho từng người phụ trách.

| Bạn muốn | Cách chọn |
|---|---|
| Ai cũng phải làm và báo xong | [[Cả nhóm]] ở Người phụ trách chính |
| Một người lo, mọi người góp sức | Một người ở Người phụ trách chính, [[Cả nhóm]] ở Người phối hợp |

Việc giao từ ba người trở lên hiện gọn: bao nhiêu người đã xong, còn chờ ai. Bấm [[Xem từng người]] để xem kết quả của từng người.

CRM nhắc trước hạn 30 phút và khi tới hạn. Người nhận thả 👀 hoặc trả lời tin trong 30 phút giờ làm. Làm xong thì tích vào ô cạnh tên mình, ghi kết quả hoặc gửi ảnh, người giao nhận được báo. Xem lại mọi việc ở mục [[Việc được giao]].

Việc này cũng hiện ở màn Việc của tôi của người làm, chung chỗ với việc quản lý giao, xem [Nhận và báo xong việc được giao](viec-duoc-giao). Đánh dấu xong ở chỗ nào thì chỗ kia cũng xong.

Đã giao nhanh rồi mới cần ghi thêm thì bấm [[Chi tiết]] cạnh tên người làm. CRM mở phiếu đã điền sẵn tên việc, người làm và hạn. Từ lúc đó báo xong ở phiếu việc, trong chat tự đổi theo. Gói phần mềm chỉ có Chat thì phiếu không có nút Sửa, Thêm việc con, Chia sẻ.

:::luu-y
Phiếu chép lại lời việc trong chat. Quản lý của người làm, Giám đốc và Chủ hệ thống đọc được phiếu, kể cả khi việc giao qua tin nhắn riêng.
:::

Muốn xem mọi việc có phiếu của một nhóm thì mở phần thông tin nhóm, chọn [[Công việc của nhóm]].

Quản lý xem Văn phòng thấy mỗi người còn mấy việc trong chat. Lời của việc thì chỉ người đang ở trong cuộc trò chuyện đó đọc được.

Nhắn riêng cho người đang không mở CRM thì chuông của họ cũng báo, chỉ ghi ai nhắn, không ghi nội dung.

## Dùng trên điện thoại

:::hinh nb-chat-dt Chat trên điện thoại
lui | Nút quay lại | Về danh sách. Nút Lùi của điện thoại cũng làm như vậy.
soan | Ô nhắn tin | Có nút gửi ảnh, icon, nhắc tên và giao việc.
viec | Việc trong nhóm | Tích ngay tại đây khi làm xong, kèm kết quả.
:::

Trên máy tính, đưa chuột vào tin thì các nút thả icon, trả lời, chuyển tiếp hiện ngay cạnh tin. Trên điện thoại, chạm giữ một tin để mở bảng thao tác: thả icon, trả lời, ghim, chép, chọn nhiều, thu hồi, xóa.

## Giữ kín chuyện của từng dự án

Ai không ở trong nhóm thì không đọc được tin, không xem được ảnh, tìm cũng không ra, kể cả Chủ hệ thống. Nhóm bàn việc dự án thì nên khóa thêm một lớp:

1. Lúc tạo nhóm, chọn dự án ở ô [[Nhóm của dự án nào]]. Danh sách mời chỉ còn người trong dự án đó.
2. Nhóm đã có sẵn: trưởng nhóm mở thông tin nhóm, bấm [[Nhóm chung công ty]] rồi chọn dự án. Ai không ở dự án thì CRM nêu tên và hỏi trước khi mời ra.

:::hinh nb-nhom-du-an Tạo nhóm của một dự án
ten | [[Tên nhóm]] | Đặt theo việc cho dễ tìm.
da | [[Nhóm của dự án nào]] | Để [[Nhóm chung công ty]] nếu không bàn riêng dự án nào.
moi | Mời vào nhóm | Chỉ hiện người trong dự án đã chọn.
:::

| Tình huống | CRM làm gì |
|---|---|
| Người rời dự án | Ra khỏi mọi nhóm của dự án ngay |
| Thêm người mới | Chỉ trưởng nhóm thêm được. Người mới chỉ thấy tin từ lúc vào, trừ khi trưởng nhóm tích [[Cho xem cả tin cũ]]. Phiếu việc của nhóm cũng theo luật này. Việc giao cho chính bạn hoặc do bạn giao thì luôn thấy |
| Đổi nhóm sang dự án khác, hoặc gỡ dự án | Người thêm sau đó không đọc được tin trước lúc đổi, kể cả khi trưởng nhóm cho xem tin cũ |
| Trưởng nhóm nghỉ, tài khoản bị khóa | Người vào nhóm sớm nhất còn dùng CRM lên thay |
| Chuyển tiếp tin của nhóm dự án | Chỉ chuyển được cho người trong dự án |

:::luu-y
CRM không chặn được ảnh chụp màn hình hay việc gõ lại nội dung sang chỗ khác.
:::

### Mở Chat trong một dự án thì thấy nhóm nào

Đang ở dự án nào, Chat chỉ hiện nhóm của dự án đó, nhóm chung công ty và nhắn riêng. Tìm kiếm, chủ đề, việc trong nhóm và nơi chuyển tiếp cũng theo luật này. Nhờ vậy mở màn hình cho khách hay đối tác xem thì không lộ tên nhóm của dự án khác.

Bạn còn nhóm khác thì có dòng [[Nhóm ngoài dự án này]] kèm số tin mới. Bấm vào để mở ở Trung tâm, nơi hiện đủ mọi nhóm bạn đang ở. Tin báo nổi cũng chỉ ghi có tin mới ở nhóm ngoài dự án này, không nêu tên nhóm. Mở link tới một nhóm như vậy thì CRM mời bạn bấm [[Mở ở Trung tâm]].

Nhóm chưa gắn dự án nhưng tên có nhắc tới một dự án thì CRM tạm coi là của dự án đó khi hiển thị. Luật chặn người ngoài chỉ có sau khi trưởng nhóm gắn dự án, nên hãy gắn sớm.

## Đưa tin của CRM vào nhóm

Trưởng nhóm mở [[Thông tin nhóm]], chọn [[Tin hệ thống vào nhóm]], rồi tích loại tin cần nhận. Từ đó khi có khách mới hay đơn giao lỗi, CRM tự nhắn vào nhóm kèm nút mở đúng màn. Tin chỉ có số lượng, không có tên hay số điện thoại khách.

Nhóm của một dự án chỉ nhận được tin của chính dự án đó.

:::quan-ly
Mỗi dự án nên có một nhóm chung và một nhóm cho từng ca. Đừng nhắn lương thưởng trong nhóm. Người rời nhóm thì không xem được nhóm nữa. Việc người khác đã giao cho họ trong nhóm vẫn nằm ở Việc của tôi và vẫn nhắc hạn, tới khi người giao đánh dấu xong hoặc thu hồi. Lời việc sửa sau lúc họ rời, bình luận viết sau đó thì họ không đọc được.

Người giao và người nhận cùng rời nhóm thì việc hiện ở Việc của tôi của trưởng nhóm, mục [[Việc nhóm không còn ai theo]]. Bấm [[Giao lại]] để chọn người khác trong nhóm, hoặc [[Đóng việc]] và ghi lý do. Chủ hệ thống cũng xử lý được, nhưng không đọc được lời việc nếu không ở trong nhóm.
:::
