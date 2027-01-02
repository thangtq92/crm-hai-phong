---
ten: Giao hạng mục cho nhân sự AI và duyệt bài AI làm
hoi: Việc soạn thảo nhiều quá, giao bớt cho AI rồi kiểm lại ra sao?
tom: Giao hạng mục cho nhân sự AI như giao cho người. AI làm xong thì nộp, người thật đọc rồi mới duyệt hoặc trả sửa.
ai: quanly, truong_nhom, marketing
man: ke-hoach, cho-duyet
tep: loi/web/js/dv-ai.js, loi/web/js/dv-xem.js, loi/web/js/dv-cung-lam.js, loi/web/js/dv-ke-hoach.js, loi/web/js/dv-duyet.js, loi/crm/dv_ai.py, loi/crm/dv_ai_duyet.py, loi/crm/dv_ai_nhip.py, loi/crm/dv_quyen.py
tiep: du-an-dich-vu, quan-tri-marketing, phong-marketing-va-media
---
Bản nháp đầu tiên thường tốn giờ nhất. Để AI viết nháp, soát lỗi, còn người của dự án giữ phần quyết định.

:::luu-y
Ban đầu phần này đang tắt, vì mỗi lượt AI làm đều tốn tiền. Khi tắt, bạn không thấy chỗ chọn nhân sự AI ở màn Kế hoạch. Phần này bật trên máy chủ, muốn dùng thì báo Chủ hệ thống.
:::

Phần này chỉ có ở dự án loại Dịch vụ. Bạn cần quyền [[Lập kế hoạch, giao người làm]].

:::luong
Giao | Chọn hạng mục, chọn nhân sự AI
AI làm | Viết, tự soát, rồi gửi duyệt
Người duyệt | Duyệt, hoặc trả sửa kèm góp ý
Người làm nốt | Lo phần AI không làm được
:::

## Giao việc

:::hinh ai-giao Hộp Giao, đặt hạn
ai | [[Giao cho nhân sự AI]] | Chuyển từ giao cho người sang giao cho AI.
goi | Chọn ai làm | Chọn một nhân sự AI, hoặc để CRM [[Tự chọn đúng người cho từng việc]].
cho | Dòng nhắc | Chưa nối AI thì vẫn giao được, việc nằm chờ tới khi nối xong.
nguoi | Giao cho người | Chọn lại chỗ này nếu muốn giao cho người thật.
ap | [[Áp dụng]] | Giao hết các hạng mục đã tích.
:::

1. Mở màn Kế hoạch, tích các hạng mục cần giao. Mỗi lượt tối đa 100 hạng mục.
2. Bấm [[Giao, đặt hạn]], chọn [[Giao cho nhân sự AI]].
3. Chọn người, rồi bấm [[Áp dụng]].

Giao một việc thì mở hạng mục, bấm Sửa và chọn ở ô [[Nhân sự AI]].

CRM bỏ qua những hạng mục sau và ghi rõ lý do:

- Việc do phía khách làm.
- Việc đã gửi duyệt hoặc đã xong.
- Ấn phẩm, vì đã có [Xưởng ấn phẩm](quan-tri-marketing#xuong-an-pham) lo.
- Việc đang có một chuỗi của Trợ lý chuyên môn chạy.

Ghi rõ "thế nào là xong" trong hạng mục trước khi giao. AI chỉ biết những gì bạn ghi và những gì có trong kho bối cảnh của dự án.

## Xem AI đang làm tới đâu

:::hinh ai-dang-lam Khối Đội AI làm trong một hạng mục
xong | Bước đã xong | Bấm xem bài để đọc bản của từng bước.
hong | Bước bị hỏng | Có ghi lý do. CRM tự thử lại vài lần trước khi dừng hẳn.
lai | [[Cho chạy lại]] | Bấm khi đã gỡ xong chỗ vướng.
dung | [[Dừng AI]] | Hạng mục về chưa giao. Bài đã làm xong vẫn xem được.
:::

Nhiều việc cùng lúc thì AI làm vài việc một, các việc còn lại xếp hàng. Hết mức lượt hay mức tiền trong ngày thì việc cũng chờ, không mất.

Cần gấp mà AI chưa chạy thì bấm [[Dừng AI]] rồi giao cho người làm như thường.

## Duyệt bài AI nộp

Bài AI nộp nằm ở màn Chờ duyệt, chung chỗ với bài của người.

1. Đọc cả bài, đối chiếu từng con số và tên riêng với tài liệu gốc. AI có thể viết trôi chảy mà vẫn sai.
2. Đạt thì bấm duyệt. Chưa đạt thì trả sửa và ghi rõ cần đổi chỗ nào. AI làm lại theo đúng góp ý đó.
3. Duyệt xong, phần AI ghi là cần người làm được tách thành hạng mục mới, tên bắt đầu bằng "Người làm nốt". Giao tiếp cho người thật.

Khách trả lời muốn sửa thì AI cũng sửa theo lời khách. Bản sửa này có dòng nhắc bạn xem lại từng số trước khi gửi lại.

:::vi-du
Bạn giao ba bài giới thiệu thiết bị cho AI. Hai bài đạt. Bài thứ ba ghi công suất không có trong tài liệu, bạn trả sửa: "Bỏ số công suất, chỉ dùng số ở trang 4 tài liệu gốc". AI nộp bản mới, bạn đọc lại rồi duyệt. CRM tách ra một việc "Người làm nốt" là chụp ảnh thiết bị.
:::

:::quan-ly
Nhân sự AI không tự duyệt, không đăng bài, không gửi cho khách và không trả tiền. Những việc đó luôn do người bấm.
:::

:::do
Không có bài nào của AI ra ngoài mà chưa có người đọc hết, và hàng Chờ duyệt không để qua đêm.
:::
