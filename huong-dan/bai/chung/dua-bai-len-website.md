---
ten: Website: đưa bài lên và giữ web khỏe
hoi: Website có ổn không, còn gì phải sửa và ai làm?
tom: Nối CRM với website WordPress một lần. Từ đó bài đã duyệt lên web bằng một nút, CRM đo sức khỏe từng trang và chỉ việc nào nên sửa trước.
ai: quanly, giam_doc, truong_nhom, marketing
man: website
tep: loi/web/js/dv-web.js, loi/web/js/dv-web-noi.js, loi/web/js/dv-web-anh.js, loi/web/js/dv-web-bai.js, loi/web/js/dv-web-do.js, loi/web/js/dv-web-kh.js, loi/web/js/dv-bai.js, loi/crm/dv_web.py, loi/crm/dv_web_chu.py, loi/crm/dv_web_gui.py, loi/crm/dv_web_dua.py, loi/crm/dv_web_anh.py, loi/crm/dv_web_anh_sua.py, loi/crm/dv_web_anh_len.py, loi/crm/dv_web_hen.py, loi/crm/dv_web_cu.py, loi/crm/dv_web_doc.py, loi/crm/dv_web_do.py, loi/crm/dv_web_kh.py, loi/crm/api_dv_web.py
tiep: quan-tri-marketing, du-an-dich-vu, giao-viec-theo-muc-tieu
---
Màn Website có trong mọi dự án loại Dịch vụ. Ai xem được Lịch nội dung thì xem được màn này. Website phải chạy bằng WordPress.

:::hinh web-tong-quan Mở màn là biết website có ổn không
on | Câu kết luận | Có việc cần làm ngay, còn chỗ nên sửa, hay đang ổn.
diem | Bốn điểm | Tốc độ, tìm trên Google, được AI nhắc tới, ai cũng xem được. Thang 100.
ke | [[Việc kế tiếp]] | Việc nên làm trước nhất và phòng nào làm.
sau | [[Sau đó]] | Các việc còn lại, việc gấp đứng trước.
tab | Bốn tab | Xem bài, số đo từng trang và kế hoạch làm website.
:::

Kéo xuống dưới là số bài ở từng trạng thái và phần [[Kết nối]].

## Nối website

Chỉ Chủ hệ thống nối được, làm một lần.

1. Trong WordPress, tạo một tài khoản riêng cho CRM, vai trò Biên tập viên hoặc Tác giả.
2. Đăng xuất, đăng nhập lại bằng tài khoản vừa tạo, mở Hồ sơ.
3. Kéo xuống mục Mật khẩu ứng dụng, gõ tên CRM rồi bấm Thêm mật khẩu ứng dụng mới.
4. Chép dãy 24 ký tự vừa hiện. WordPress chỉ hiện một lần.
5. Về CRM, mở màn Website, bấm [[Nối website]], điền các ô rồi bấm [[Thử rồi lưu]].

:::hinh web-noi Hộp Nối website
buoc | Bốn bước | Làm lần lượt trong WordPress trước.
gap | [[Không thấy mục Mật khẩu ứng dụng?]] | Bấm để xem vì sao và cách bật.
web | [[Địa chỉ website]] | Chỉ tên miền, không kèm phần phía sau.
khoa | [[Mật khẩu ứng dụng]] | Dán cả dãy 24 ký tự, có dấu cách cũng được.
mk | Mật khẩu của bạn | Mật khẩu CRM của chính bạn, để chắc đúng là Chủ đang nối.
:::

:::luu-y
Đừng dùng tài khoản quản trị của website. Lỡ lộ khóa thì người khác chỉ đụng được vào bài viết, và bạn xóa riêng tài khoản đó là xong.
:::

Cần đổi sang website khác thì xem phần Đổi sang website mới ở dưới. Bấm [[Bỏ kết nối]] thì CRM xóa khóa, bài đang có trên website vẫn giữ nguyên và bài đã hẹn giờ vẫn tự lên.

## Đưa một bài lên web

Phần cho Google được duyệt cùng nội dung, nên điền xong rồi mới gửi duyệt. Ai sửa tiêu đề hoặc mô tả thì cũng là người soạn bài, còn người khác duyệt được thì không tự duyệt.

1. Ở Lịch nội dung, mở bài kênh Website rồi bấm [[Lên website]].
2. Điền [[Tiêu đề trên Google]], [[Mô tả]], [[Đường dẫn]], [[Từ khóa chính]] và chọn [[Chuyên mục]]. Ô xem trước đổi theo từng chữ. Đừng dùng dấu ngoặc nhọn hay kẹp chữ giữa hai dấu %, website hiểu đó là mã. Bấm [[Lưu phần này]].
3. Ở phần Ảnh, bấm [[Thêm ảnh]]. Ảnh đầu tiên làm ảnh đại diện, muốn đổi thì bấm [[Làm ảnh đại diện]], không cần thì bấm [[Không dùng làm đại diện]]. Chọn chỗ đặt từng ảnh trong bài và viết chữ thay thế.
4. Xem phần [[Chấm bài]]. Mục ghi Bắt buộc chưa đạt thì chưa đưa lên được, mục Nên sửa thì không chặn. Mục nào cũng kèm cách sửa.
5. Gửi duyệt trong Lịch nội dung. Người duyệt thấy chữ bài, ảnh, phần cho Google, từ khóa và chuyên mục, đọc rồi mới bấm [[Duyệt]]. Bài bị sửa trong lúc đó thì CRM mở bản mới để đọc lại.
6. Mở lại bài ở màn Website, chọn một trong ba cách ở bảng dưới.

:::hinh web-bai Một bài đã duyệt
tt | Tình trạng | Bài đang ở đâu, lên web chưa.
nut | Các nút | Chỉ hiện việc bạn được làm.
gg | Xem trước trên Google | Khách sẽ thấy bài như thế này khi tìm.
de | [[Tiêu đề trên Google]] | Từ 30 đến 65 ký tự.
mo | [[Mô tả]] | Từ 110 đến 165 ký tự.
:::

| Nút | Chuyện gì xảy ra |
|---|---|
| [[Đưa bản nháp lên]] | Bài nằm trong WordPress, người ngoài chưa thấy |
| [[Hẹn đăng]] | Website tự đăng đúng ngày giờ của bài |
| [[Đăng ngay]] | Bài hiện công khai ngay, CRM chuyển bài sang Đã đăng |

### Ảnh lên web thế nào

CRM tải ảnh lên WordPress trước, đủ hết rồi mới gửi bài. Một ảnh không lên được thì bài chưa lên, CRM nói rõ ảnh số mấy và vì sao. Sửa xong bấm lại, ảnh đã lên không phải tải lại.

- Nhận ảnh JPG, PNG, WebP, mỗi bài tối đa 20 ảnh.
- Ảnh không đặt trong bài và không làm đại diện thì không gửi lên web.
- Trong chữ của bài, chỗ đặt ảnh hiện là một dòng có chữ anh:. Xóa dòng đó là lấy ảnh khỏi bài.
- Ảnh dán bằng link chỉ hiện thành link. Hãy tải ảnh lên bằng [[Thêm ảnh]].
- Đổi ảnh sau khi duyệt thì phải duyệt lại.

## Sau khi đưa lên

- **Bài hẹn giờ đã lên chưa?** Qua giờ hẹn, CRM tự hỏi website vài lần, cách nhau thưa dần. Lên rồi thì bài tự sang Đã đăng. Chừng mười phút mà chưa lên thì chuông báo người viết và quản lý. Muốn biết ngay thì bấm [[Kiểm lại]].
- **Muốn sửa bài đang hẹn giờ.** Bấm [[Gỡ khỏi website]] trước, rồi mở lại bài trong Lịch nội dung, sửa và gửi duyệt lại.
- **Gỡ bài đang hiện.** Link bài báo không tìm thấy, kể cả với người bấm từ Google hay Facebook. Bài về bản nháp trong WordPress, không bị xóa. Bước của bài trong CRM không tự đổi.
- **Mất mạng giữa chừng.** Bài ghi Chưa rõ kết quả. Bấm [[Kiểm lại]] để hỏi website đang có gì, xong mới làm tiếp. Lúc đó CRM cũng gửi nốt phần cho Google nếu lượt trước chưa kịp gửi. Chưa kiểm lại thì CRM chưa cho mở lại, bỏ hay đổi kênh. CRM tìm đúng bài cũ nên không đăng hai lần.
- **Có người sửa bài ngay trong WordPress.** CRM hỏi trước khi thay, kể cả khi lượt đưa lên trước chưa rõ kết quả. Muốn giữ phần đã sửa thì chép nó vào Lịch nội dung trước.
- **Bài đã đăng tay.** CRM không đưa lên nữa, vì đưa thêm sẽ thành hai bài giống nhau.
- **Bài duyệt từ trước khi có màn này.** Mở lại trong Lịch nội dung, xem phần cho Google rồi gửi duyệt lại.

## Đổi sang website mới

1. Bấm [[Nối lại]], điền địa chỉ và khóa của website mới.
2. Phần [[Kết nối]] hiện số bài còn gắn với website cũ. Bấm [[Bỏ theo dõi ở website cũ]] rồi gõ mật khẩu CRM của bạn. Muốn làm từng bài thì bấm nút cùng tên trong bài.
3. Các bài về Chờ đưa lên. Mở từng bài để đưa lên website mới.

Chỉ Chủ hệ thống làm được. Bài ở website cũ để nguyên, không bị xóa, bài đã hẹn giờ ở đó vẫn tự đăng. Bài đã đăng vẫn giữ ngày đăng thật trong báo cáo. Bài ghi Chưa rõ kết quả thì website cũ có thể đã có bài, nên vào đó xem lại.

## Đo sức khỏe website

Mở tab [[Sức khỏe web]], bấm [[Đo ngay]] hoặc [[Đo lại]]. CRM mở xem tối đa 20 trang như người xem thường, không sửa gì. Bạn rời màn cũng được.

1. Xem bốn điểm và phần tăng giảm so với lần trước.
2. Làm theo [[Việc nên sửa]] từ trên xuống: Làm ngay, Nên làm sớm, Khi rảnh. Việc nào cũng ghi cách sửa và phòng làm.
3. Ở [[Từng trang]], bấm một trang để xem riêng trang đó thiếu gì.
4. Sửa xong thì đo lại.

Chỗ ghi Chưa đo được là lượt đó CRM không mở được trang hoặc không đủ số liệu, không phải điểm 0.

## Sáu đợt việc có sẵn

Tab Kế hoạch có sẵn sáu đợt việc, mỗi việc ghi ai làm và thế nào là xong. Chọn việc hợp với website của bạn, hoặc bấm [[Chọn cả đợt]], rồi bấm [[Nạp vào Kế hoạch]]. Việc vào màn Kế hoạch của dự án, ở đó bạn giao người và đặt hạn. Việc đã nạp thì không nạp lại lần hai.

Nạp vào Kế hoạch mới chỉ là tạo đầu việc, CRM không tự sửa website. Mỗi việc đã nạp ghi đúng tình trạng ở màn Kế hoạch: Chưa giao ai, Đang làm, Đang hoãn, Đang vướng, Chờ duyệt, Chờ khách hoặc Xong, kèm hạn.

- **Có việc trễ.** Số việc trễ hiện ở đầu tab và ở màn Tổng quan của Website, đợt có việc trễ mở sẵn. Nhãn đỏ Trễ hạn là phần mình trễ, Khách trễ hạn là đang chờ bên khách mà đã quá hạn.
- **Còn việc chưa giao.** Người có quyền giao việc bấm [[Giao người làm]] ở đầu tab. Màn Kế hoạch mở ra đúng các việc website chưa giao để giao người và đặt hạn.
- **Không có quyền giao việc.** Bạn không thấy nút này. Số ở đây là của cả dự án, nên có thể nhiều hơn số việc bạn thấy ở màn Kế hoạch.
