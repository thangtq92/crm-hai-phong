---
ten: Giữ bản sao dữ liệu trên Google Drive
hoi: Máy chủ hỏng thì khách, đơn có mất không?
tom: Nối Google Drive một lần, tạo khóa và cất kỹ, mỗi đêm CRM tự gửi bản sao đã khóa lên đó.
ai: giam_doc
man: cai-dat-ht
tep: trung_tam/web/js/sao-luu.js, trung_tam/api_sao_luu.py, trung_tam/kho_sao.py, trung_tam/cai_dat_ht.py, trung_tam/noi_rieng.py
tiep: cai-dat-he-thong, nap-du-lieu-cu, suc-khoe-he-thong
---
Bản sao nằm chung máy với dữ liệu thì hỏng máy là mất cả hai. Gửi thêm một bản lên Google Drive thì vẫn còn đường lấy lại khách và đơn.

Phần này nằm ở Cài đặt hệ thống, mục Sao lưu. Chỉ Chủ hệ thống mở được.

:::hinh ht-sao-luu Mục Sao lưu
noi | [[Nối Google Drive]] | Làm một lần. Nối xong ô này ghi email đang giữ bản sao.
khoa | [[Khóa mở bản sao]] | Chưa có khóa thì CRM chưa gửi gì lên Drive.
ngay | [[Sao lưu ngay]] | Bấm sau khi nối xong để chắc là gửi được.
giu | [[Giữ trên Google Drive]] | Bản cũ hơn số ngày này tự dọn, bản đầu tháng giữ lâu hơn.
kiem | [[Kiểm tra dữ liệu và bản sao]] | Nhìn dòng này mỗi tuần. Phải là Đều tốt.
mau | [[Dữ liệu mẫu]] | Xóa phần dùng thử trước khi chạy thật.
:::

## Bước 1: Nối Google Drive

Dùng tài khoản Google của công ty, không dùng tài khoản riêng của nhân viên. Bấm [[Nối Google Drive]], hộp hiện ra có đủ đường mở từng trang của Google:

1. Tạo một dự án ở Google Cloud, đặt tên bất kỳ.
2. Mở Google Drive API, bấm [[Enable]].
3. Mở Google Auth Platform, điền tên và email, chọn [[External]]. Xong vào [[Audience]], bấm [[Publish app]].
4. Vào [[Clients]], tạo loại [[Web application]]. Bấm [[Chép]] trong hộp của CRM rồi dán địa chỉ đó vào ô Google hỏi.
5. Tải tệp JSON về, chọn tệp đó trong hộp của CRM, nhập mật khẩu đăng nhập CRM của bạn, bấm [[Lưu và nối]]. Google hỏi có đồng ý không thì bấm đồng ý.

:::luu-y
Đừng bỏ qua nút [[Publish app]]. Thiếu bước này thì cứ 7 ngày Google ngắt một lần, bản sao dừng gửi.
:::

## Bước 2: Tạo khóa và cất kỹ

Bấm [[Tạo khóa]], đặt mật khẩu riêng cho khóa, nhập thêm mật khẩu đăng nhập CRM của bạn, CRM tải về một tệp. Bản sao được khóa trước khi gửi, nên người khác vào được Drive cũng không đọc được khách của bạn.

:::luu-y
Tệp khóa chỉ tải về một lần, CRM không giữ lại. Mất tệp hoặc quên mật khẩu thì không ai mở được bản sao. Cất tệp ở USB hoặc máy công ty, đừng để cùng chỗ với bản sao trên Drive.
:::

## Bước 3: Gửi thử một lần

Bấm [[Sao lưu ngay]], chờ báo xong rồi bấm [[Xem trên Drive]]. Thấy tệp mới của hôm nay là được. Từ đó mỗi đêm CRM tự gửi.

Gửi hỏng {{trung_tam/kho_sao.py:HONG_LAU}} ngày liền thì Chủ hệ thống nhận chuông, ghi rõ vì sao. Thấy ô đỏ và nút [[Kết nối lại]] thì bấm nút đó, nhập mật khẩu của bạn, đồng ý lại với Google.

Đổi hay ngắt Google Drive, tạo khóa mới thì mọi Chủ hệ thống đều nhận được chuông. Thấy chuông mà không phải người của mình làm thì vào ngắt ngay và đổi mật khẩu.

## Cần lấy lại dữ liệu

Báo người phụ trách kỹ thuật, đưa họ tệp khóa và cho biết muốn quay về ngày nào. Trên màn chưa có nút tự khôi phục, vì quay về bản cũ sẽ mất những gì ghi sau lúc đó.

Ghi chú của [nói chuyện riêng](noi-chuyen-rieng) không nằm trong bản sao, để người giữ khóa không đọc được. Hỏng máy là mất phần này.

## Xóa dữ liệu mẫu để chạy thật

Khối [[Dữ liệu mẫu]] cho biết từng dự án còn bao nhiêu khách, đơn, nhân viên giả. Dự án dịch vụ thì đếm hạng mục và người mẫu. Bấm [[Xóa dữ liệu mẫu]], đọc kỹ số sắp xóa, gõ XÓA để xác nhận. Khách thật được giữ nguyên. Khách mẫu đã được đổi số, bỏ chữ (mẫu) hoặc có người lên đơn cũng được giữ, cùng các đơn đó; lượt gọi, việc, đơn giả cũ của họ thì xóa. CRM sao lưu và mở thử bản sao trước khi xóa; không sao lưu được thì không xóa gì.

:::do
Dòng gửi gần nhất là đêm qua, dòng kiểm tra ghi Đều tốt, và bạn biết tệp khóa đang nằm ở đâu.
:::
