---
ten: Làm video ở Phòng Media
hoi: Thấy video của người khác hay mà không biết bắt đầu từ đâu để làm cho mình?
tom: Đưa mẫu hoặc ý tưởng vào, CRM gợi ý dạng video hợp ngành, dựng khung kịch bản, chấm lỗi, đưa cho người dựng, nhận video về duyệt rồi nhập số để biết kiểu nào thắng.
ai: quanly, truong_nhom, marketing
man: phong-media
tep: loi/crm/media.py, loi/crm/media_mau.py, loi/crm/media_tep.py, loi/crm/media_bai.py, loi/crm/media_kb.py, loi/crm/media_ke.py, loi/crm/media_viec.py, loi/crm/media_kq.py, loi/crm/media_noi.py, loi/crm/api_media.py, loi/crm/api_media_lam.py, loi/web/js/media.js, loi/web/js/media-mau.js, loi/web/js/media-them.js, loi/web/js/media-xem.js, loi/web/js/media-kq.js, loi/crm/media_don.py, loi/crm/api_media_don.py, loi/web/js/media-don.js
tiep: ke-hoach-noi-dung, ai-xem-duoc-gi
---
Video hay bị kẹt ở chỗ không ai thấy: kịch bản chờ duyệt, người dựng chờ hình, video xong mà quên đăng. Màn này cho biết mỗi video đang ở chặng nào, ai giữ, có trễ ngày đăng không.

:::luong
Đề bài | Bán gì, cho ai, một nỗi đau
Kịch bản | Viết, chấm lỗi, sửa
Duyệt kịch bản | Người duyệt đồng ý mới làm
Làm video | Claude hoặc đội dựng
Duyệt video | Xem lại, góp ý từng giây
Đăng và đo | Vào lịch đăng, nhập số
:::

:::hinh media-bang Video nào đang kẹt ở đâu
loc | [[Trễ kế hoạch]] | Bấm vào ô để chỉ xem video trễ, chờ duyệt hoặc chờ duyệt chi.
cot | Cột theo bước | Video đi từ trái sang phải. Số đầu cột là số video đang ở bước đó.
the | Thẻ video | Nhãn trên thẻ nói việc kế tiếp. Bấm vào để mở mọi thứ của video.
ke | [[Kế hoạch]] | Xem theo dòng thời gian, bước nào trễ hiện màu đỏ.
them | [[Thêm video]] | Bắt đầu một video mới.
:::

Chưa có video nào thì người có quyền duyệt bấm [[Xem thử với dữ liệu mẫu]] để xem trước cách làm. Xem xong bấm [[Xóa dữ liệu mẫu]].

## Đưa mẫu vào

Bấm [[Thêm mẫu]] ở tab Kho mẫu. Có hai cách, dùng cách nào cũng được:

- Dán link TikTok, Facebook, YouTube. CRM chỉ giữ link, không tự mở và không tải video của người khác.
- Dán lời nói trong video, hoặc chọn [[Tệp lời .srt, .txt, .docx]]. CRM đọc lấy chữ rồi bỏ tệp, không lưu lại.

:::hinh media-mau Đưa một mẫu vào, có gì dán nấy
link | [[Link video]] | Để cả đội mở lại xem khi cần.
tep | [[Tệp lời .srt, .txt, .docx]] | Tải phụ đề của video về thì chọn tệp ở đây, khỏi gõ lại.
loi | [[Lời hoặc kịch bản của video đó]] | Có lời thì mới tách được cách họ mở đầu, dẫn dắt, kêu gọi.
cua | [[Của ai]] | Của mình, đối thủ hay tham khảo. Lọc kho mẫu theo mục này.
:::

:::luu-y
Mẫu dùng để học cách dẫn dắt, không chép lời, không lấy hình. Kịch bản trùng lời mẫu quá nhiều sẽ bị báo đỏ.
:::

## Ghi đề bài

1. Bấm [[Thêm video]], dán link hoặc lời của mẫu tham khảo. Không có mẫu thì bỏ qua, hoặc chọn ở mục [[Hoặc chọn mẫu đã có]].
2. Ghi video nói với ai, họ đang vướng gì, xem xong muốn họ làm gì.
3. Tích mục [[Đang có sẵn gì]]: ảnh thật, người thật, màn hình phần mềm. Phần này quyết định cách dựng nào làm được.

Bỏ dở giữa chừng vẫn còn bản nháp trên bảng.

## Viết và chấm kịch bản

Bấm [[Dựng khung kịch bản]], CRM chia cảnh theo dạng video đã chọn và điền sẵn lời từ đề bài. Đây là khung, chưa phải bản hoàn chỉnh.

- Sửa lời từng cảnh rồi bấm [[Lưu và chấm lại]]. CRM chỉ ra cảnh nói quá nhanh, chữ quá dài, câu không được phép nói.
- Muốn nhờ Claude viết thì chép lệnh, dán vào Claude, rồi quay lại bấm [[Dán kết quả từ Claude]].
- Bấm [[Thêm bản mở đầu khác]] để thử nhiều cách mở đầu cho cùng một video.

:::hinh media-kb Kịch bản được chấm từng cảnh
diem | Điểm | Chỉ gửi duyệt được khi không còn lỗi phải sửa.
canh | Từng cảnh | Lời nói, hình quay, chữ trên hình nằm cạnh nhau.
nut | Nút chính | Mỗi lúc chỉ một nút, đúng việc đang cần làm.
:::

:::quan-ly
Điểm kịch bản đo cách viết, không hứa video sẽ nhiều người xem. Hãy so với kết quả thật sau khi đăng.
:::

## Duyệt rồi đưa đi dựng

1. Bấm [[Gửi duyệt kịch bản]]. Người viết, người tạo và người đang giữ video không tự duyệt bản đó, trừ Quản lý hoặc khi dự án không còn ai khác duyệt được.
2. Duyệt xong, CRM tự đưa vào hàng đợi theo cách dựng đã chọn ở đề bài. Muốn cách khác thì bấm [[Đưa vào hàng đợi]] và chọn lại.
3. Cách ghi [[Tốn tiền, phải duyệt chi]] thì dừng ở [[Chờ duyệt chi]] tới khi có người duyệt mức chi.
4. Người dựng chép lệnh ở mục hàng đợi, dán vào Claude trên máy của mình.

## Nhận video về, duyệt, đăng

1. Dựng xong, để video trên Drive rồi bấm [[Nhận video về]] và dán link. CRM giữ link, không giữ tệp video.
2. Người duyệt mở link, ghi góp ý theo từng giây, rồi [[Yêu cầu sửa]] hoặc [[Duyệt video]]. Lúc duyệt phải trả lời hình, nhạc, giọng lấy từ đâu để tránh bị gỡ. CRM chưa báo chuông cho người duyệt, nên nhắn họ một câu. Người dán link, người tạo và người đang giữ video không tự duyệt video đó, trừ Quản lý hoặc khi dự án không còn ai khác duyệt được.
3. Dự án dịch vụ: duyệt video xong có ngay bài nháp ở Lịch nội dung, nếu người giữ video hoặc người duyệt mở được màn đó, rút lời duyệt thì bài nháp đó được bỏ. Dự án bán hàng: bấm [[Đưa vào lịch đăng]] rồi chọn kênh. Bài nháp vẫn phải duyệt và đăng như bài thường.

Video đã duyệt mà muốn dựng lại thì người duyệt rút lời duyệt trước, rồi mới đưa vào hàng đợi được.

## Nhập số để biết kiểu nào thắng

Đăng vài ngày thì mở tab [[Kết quả]] và bấm [[Nhập số]]. Số chép từ TikTok, Facebook, CRM không tự lấy.

:::hinh media-kq Kiểu video nào đang giữ được người xem
cho | [[Chờ nhập số]] | Video đã đăng mà chưa có số.
mo | [[Mở đầu nào giữ người xem]] | So các kiểu mở đầu với nhau.
dang | [[Dạng video nào thắng]] | Dưới {{loi/crm/media_kq.py:DU_KET_LUAN}} video, hoặc cả loại chưa đủ {{loi/crm/bc_tuy_chinh.py:DU_SO}} đơn, thì CRM nói thẳng là chưa đủ để kết luận.
so | [[Nhập số]] | Ô nào chưa có thì để trống, đừng ghi 0.
:::

## Xem video nào ra đơn

Tab [[Đơn từ video]] có ở dự án bán hàng nối POS Cake, dành cho người được xem số cả đội và có quyền xem báo cáo Hiệu quả hoặc chi phí quảng cáo.

1. Mở video đã duyệt, bấm [[Mã quảng cáo của video]] rồi dán mã quảng cáo hoặc link bài viết.
2. Đơn mang mã đó tự về đúng video. Mỗi đơn chỉ tính cho một video, xem mã quảng cáo trước rồi mới tới mã bài viết.
3. Đơn còn lại nằm ở [[Chưa rõ video]]. Bấm [[Xem mã chưa gắn]] để gắn nốt.

Cột Lãi chỉ hiện với người được xem giá vốn hoặc lợi nhuận quảng cáo, và lúc này còn ghi [[Chưa có lãi]]. Muốn xem lãi từng đơn thì mở màn Lãi thật.

:::do
Tuần này có ít nhất một video đi hết đường và có số, đúng ngày đăng đã đặt.
:::
