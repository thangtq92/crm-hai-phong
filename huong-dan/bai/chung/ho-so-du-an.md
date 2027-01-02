---
ten: Hồ sơ dự án: cả đội và AI hiểu khách giống nhau
hoi: Khách bán gì, bán cho ai, muốn đi tới đâu, làm sao để ai vào dự án cũng nói đúng một ý?
tom: Viết những điều quan trọng nhất về doanh nghiệp khách vào một chỗ, có người xác nhận và có ngày rà lại. Phần nào chưa chốt thì ghi rõ là đề xuất.
ai: quanly, giam_doc, truong_nhom, marketing
man: ho-so-da
tep: loi/crm/dv_mc.py, loi/crm/dv_mc_nap.py, loi/crm/dv_ho_so.py, loi/crm/dv_dich.py, loi/crm/api_dv_ho_so.py, loi/crm/dv_tep.py, loi/crm/api_dv_tep.py, loi/web/js/dv-ho-so.js
tiep: skill-soan-lenh-ai, chi-so-cac-ky, quan-tri-marketing
---
Mỗi người hiểu khách một kiểu thì bài viết, quảng cáo và lời tư vấn cũng mỗi nơi một ý. Màn Hồ sơ dự án có năm tab: [[Master Context]], [[Gói sản phẩm]], [[Kênh]], [[Mục tiêu]] và [[Tài liệu]].

## Master Context

Đây là bản tóm tắt doanh nghiệp, chia thành từng phần: họ là ai, năng lực lõi, khách mục tiêu, định vị, lời được nói và không được nói.

:::hinh hs-mc Các phần của Master Context
ai | [[Bản cho AI]] | Chép cả hồ sơ thành một đoạn để dán vào lệnh cho AI.
loc | Hàng ô số | Phần đã chốt, chờ chốt, còn trống, cần rà lại.
mu | Điểm mù | Chỗ thiếu nguy hiểm nhất. Bấm để xem hết.
phan | Một phần | Bấm vào để đọc đủ, sửa hoặc chốt.
tt | [[Đề xuất]] | Mới là ý của đội, khách chưa xác nhận.
:::

1. Phần chưa ai viết nằm cuối trang. Bấm vào, trả lời câu hỏi gợi ý, ghi luôn nguồn: ai nói, tài liệu nào.
2. Lưu xong, phần đó là [[Đề xuất]], chưa phải sự thật.
3. Mở lại phần đó, bấm [[Chốt]], chọn người phía khách đã xác nhận và chọn ngày rà lại. Để trống ngày thì CRM hẹn {{loi/crm/dv_mc.py:RA_LAI}} ngày nữa.
4. Tới ngày rà lại mà nội dung không đổi thì bấm [[Vẫn đúng]].

Đã có sẵn tài liệu đủ các phần thì không phải dán từng phần. Bấm [[Nạp một lần]], dán cả tài liệu hoặc chọn tệp chữ. CRM chia theo tên phần, đưa dòng ghi nguồn sang ô [[Nguồn]] và cho xem trước. Phần đang có chữ khác thì phải tự tích mới thay. Phần đã chốt thì giữ nguyên.

Chưa ghi nguồn thì chưa chốt được. Người viết không tự chốt, không tự rà lại bài của mình khi còn người khác chốt được, kể cả khi khách đã xác nhận. Màn ghi tên người chốt được. Chỉ còn một mình bạn có quyền chốt thì bạn tự chốt, nhật ký ghi rõ điều đó. Người phía khách phải chọn trong danh sách, chỉ gồm người quyết định và đầu mối. Chưa có tên thì thêm ở màn Phối hợp. Sửa phần đã chốt phải ghi lý do, và phần đó quay về [[Đề xuất]]. Bản cũ vẫn còn để so lại.

:::luu-y
Bản cho AI đã giấu số điện thoại, email và tên người phía khách. Số tiền bạn tự gõ thì vẫn còn, nên đọc lại trước khi dán ra ngoài.
:::

## Gói sản phẩm

:::hinh hs-goi Gói nào đủ để bán
them | [[Thêm gói]] | Mỗi gói một dòng, ghi bán cho ai và giải quyết việc gì.
du | [[Đủ để bán]] | Đã có mấy trong 5 điều cần có. Đang bán mà thiếu thì hiện màu đỏ.
gia | [[Giá]] | Cả đội đều thấy. Đừng ghi giá vốn, giá sàn vào đây.
:::

Năm điều cần có: bán cho ai, giải quyết việc gì, gồm những gì, khách nhận được gì, bằng chứng.

## Kênh

:::hinh hs-kenh Kênh nào lo chặng nào
them | [[Thêm kênh]] | Ghi vai trò, nhịp đăng, cách đo và ngày xét giữ hay dừng.
luoi | [[Kênh theo chặng]] | Ô trống là chặng chưa có kênh nào lo.
tk | [[Tài khoản đứng tên]] | Phải là doanh nghiệp khách. Đứng tên bên khác thì hiện màu đỏ, vì hết hợp tác là họ mất kênh.
xet | Quá ngày xét | Đã tới lúc quyết giữ, sửa hay dừng kênh này.
:::

Chọn nhóm khách hoặc chặng thì các ô số đổi theo. Bảng kênh theo chặng vẫn hiện đủ để thấy chỗ trống.

## Mục tiêu

:::hinh hs-dich Mục tiêu lớn chia thành mục tiêu nhỏ
them | [[Thêm mục tiêu]] | Ghi mục tiêu năm hoặc 3 năm trước, rồi tới quý, tháng.
thanh | [[So với thời gian]] | Vạch đứng là thời gian đã qua. Thanh chưa chạm vạch là đang chậm.
con | Mục tiêu con | Thụt vào dưới mục tiêu mà nó phục vụ.
:::

Người chịu trách nhiệm bấm [[Ghi số]] để cập nhật, nên làm ít nhất mỗi tháng một lần. Mục tiêu không có số đầu hoặc số đích thì hiện [[Chưa đo được]]. Thanh chỉ tới 100% khi số thật đã đủ, thiếu một chút vẫn ghi 99%.

## Tài liệu

Tab [[Tài liệu]] giữ tệp Word, Excel, PDF của dự án: hồ sơ năng lực, đề xuất, kế hoạch, báo cáo. Bấm [[Tải tệp lên]], chọn được nhiều tệp một lúc. Bấm tên tệp để tải về.

Ai mở được Hồ sơ dự án đều thấy các tệp này, nên hợp đồng có ghi giá trị thì tải ở màn Hợp đồng. Mỗi tệp tối đa {{loi/crm/kho_tep.py:TOI_MB}} MB, nặng hơn thì CRM cảnh báo và không tải lên.

## Khách có thấy không

Mặc định là không. Quản lý hoặc điều phối bấm [[Cho khách thấy]] ở từng phần Master Context đã chốt thì khách mới thấy phần đó. Ai sửa nội dung hoặc nguồn của phần khách đang thấy, kể cả quản lý, thì phần đó tự về nội bộ. Muốn khách thấy lại thì người khác bấm [[Chốt]], rồi bấm [[Cho khách thấy]]. Người chia lại được có chuông mở đúng phần đó. Có người sửa đúng lúc bạn đang mở thì CRM chưa chia, tải bản mới để bạn đọc lại. Gói, kênh, mục tiêu, tài liệu hiện chưa đưa ra cổng của khách.

:::do
Người mới vào dự án đọc hồ sơ trong 15 phút là trả lời được: khách bán gì, cho ai, và điều gì không được nói.
:::
