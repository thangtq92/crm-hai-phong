---
ten: Cài đặt chung cho cả công ty
hoi: Muốn đổi cách báo tin, giờ làm, thời gian tự đăng xuất thì vào đâu?
tom: Một màn cho mọi quy định chung. Đổi là lưu ngay, và luôn xem lại được ai đã đổi gì.
ai: giam_doc, quanly
man: cai-dat-ht
tep: trung_tam/web/js/cai-dat-ht.js, trung_tam/web/js/sao-luu.js, trung_tam/cai_dat_ht.py, trung_tam/thong_bao.py, loi/web/js/chuong.js, trung_tam/web/js/cua-vao.js, trung_tam/api_cua_vao.py, trung_tam/gio_nghi.py, trung_tam/web/js/cai-dat-trang-toi.js, trung_tam/web/js/loi-khen.js, trung_tam/web/js/hoi-tham.js, trung_tam/loi_khen.py, trung_tam/hoi_tham.py, loi/web/js/nhan-dien.js, loi/web/js/nhan-dien-tao.js, loi/web/js/cai-dat.js, loi/crm/nhan_dien.py, loi/crm/nd_mau.py, loi/crm/nd_doc_mau.py
tiep: thong-bao, tai-khoan-du-an, suc-khoe-he-thong
---
Báo nhiều quá thì nhân viên bỏ qua hết, kể cả tin gấp. Để đăng nhập quá lâu thì người lạ ngồi vào máy là xem được khách. Màn này chỉnh những quy định như vậy cho cả công ty.

Chỉ Chủ hệ thống mở được. Đổi ô nào là lưu ngay ô đó, không có nút lưu chung.

## Chín mục, cần gì vào đó

| Mục | Vào khi cần |
|---|---|
| [[Thông báo]] | Chọn loại tin nào được báo, tin nào là gấp |
| [[Công ty]] | Đổi tên công ty ở trang đăng nhập |
| [[Trang của tôi]] | Sửa câu của ngày, bật tin tức ngoài giờ, lời khen, hỏi thăm hằng tháng |
| [[Trợ lý]] | Bật tắt [Trợ lý nhắc việc](tro-ly-van-phong) cho công ty, từng dự án |
| [[Giờ làm]] | Xem ca làm, để yên chuông ngoài ca, nhắc người lâu không thao tác, mạng văn phòng, ngày lễ |
| [[Đăng nhập và bảo mật]] | Đổi thời gian tự đăng xuất, độ dài mật khẩu, chặn truy cập từ nước ngoài |
| [[Kết nối]] | Xem dự án nào đang chạy, mở phần kết nối của dự án |
| [[Sao lưu]] | Gửi bản sao lên Google Drive, xóa dữ liệu mẫu |
| [[Tải dữ liệu]] | Lấy khách, đơn, việc, sản phẩm về máy bằng Excel, xem [cách tải](tai-tron-du-lieu) |

## Chọn tin nào được báo

:::hinh ht-cai-dat Mục Thông báo
muc | Các mục cài đặt | Bấm để chuyển mục. Không nhớ nằm ở đâu thì gõ vào [[Tìm cài đặt]], bấm kết quả là tới đúng dòng.
loai | Loại thông báo | Mỗi loại một dòng, xếp theo nhóm. Đưa chuột vào để xem tin này tới ai. Bấm tên nhóm để gập hoặc mở.
chon | Mức báo | Gấp, Cần làm hay Để biết. Muốn đổi cả nhóm một lần thì dùng [[Đổi cả nhóm]] ở đầu nhóm.
bb | Ổ khóa | Bật thì loại tin này là [[Bắt buộc]], nhân viên không tự tắt được.
bat | Nút gạt | Tắt thì cả công ty không nhận loại tin này nữa. Nút gạt ở đầu nhóm bật tắt cả nhóm.
ai | [[Ai đã đổi gì]] | Xem lại từng lần đổi cài đặt.
:::

Chỉ để mức Gấp cho việc chậm một giờ là mất tiền, như đơn giao lỗi. Cái gì cũng gấp thì không còn gì là gấp.

Hàng trên cùng còn ba ô:

- Quy định ở đây là luật chung cho cả công ty. Quản lý từng dự án đặt luật riêng được cho dự án mình, trừ loại bạn đã đặt bắt buộc hoặc đã tắt. Xem [Thông báo](thong-bao).
- [[Gộp thông báo giống nhau]]: nhiều đơn tới sát nhau thì chỉ hiện một dòng. Ban đầu là {{trung_tam/cai_dat_ht.py:MAC_DINH[gop]}} phút.
- [[Giữ thông báo cũ]]: quá hạn thì tự xóa khỏi danh sách. Ban đầu là {{trung_tam/cai_dat_ht.py:MAC_DINH[giu]}} ngày.
- [[Tóm tắt buổi sáng]]: quản lý nhận số của dự án mình, Giám đốc nhận một tin cộng các dự án mình tham gia (chỉ tham gia dự án Dịch vụ thì nhận tiến độ), Chủ hệ thống nhận mọi dự án, vào ngày làm việc. Dự án chưa lấy đủ số thì tin ghi chưa có số, không cộng vào tổng.

## Giữ tài khoản an toàn

:::hinh ht-bao-mat Mục Đăng nhập và bảo mật
gio | [[Tự đăng xuất khi không dùng]] | Bỏ máy lâu hơn mức này thì phải đăng nhập lại.
ngay | [[Phải đăng nhập lại sau]] | Dùng đều mỗi ngày cũng phải đăng nhập lại khi hết hạn.
mk | [[Mật khẩu tối thiểu]] | Chỉ áp dụng cho mật khẩu đặt từ nay về sau.
la | [[Báo khi đăng nhập ở máy lạ]] | Luôn bật, tin gửi cho chính người đó.
may | [[Xem và đăng xuất]] | Xem mọi máy đang vào và đăng xuất máy không nhận ra.
chan | [[Chặn truy cập lạ]] | Xem phần giải thích riêng bên dưới.
:::

:::luu-y
Rút ngắn thời gian tự đăng xuất có tác dụng ngay với người đang vào. Nên đổi ngoài giờ làm để không ai bị ngắt giữa lúc lên đơn.
:::

:::vi-du
Văn phòng dùng chung máy: chọn tự đăng xuất sau {{trung_tam/cai_dat_ht.py:CHON[phien_gio][2][0]}} giờ. Mỗi người một máy riêng: để {{trung_tam/cai_dat_ht.py:MAC_DINH[phien_gio]}} giờ như ban đầu là đủ.
:::

Công tắc [[Xem trước link trong Chat nội bộ]] cũng ở mục này. Bật thì máy chủ mở link nhân viên gửi để lấy tiêu đề, mô tả, ảnh. Tắt thì link gửi sau đó không có thẻ.

## Chặn truy cập lạ

Cuối mục [[Đăng nhập và bảo mật]] có khung [[Chặn truy cập lạ]]. Khách và nhân viên của mình ở Việt Nam, nên người lạ gõ cửa từ nước khác gần như chắc chắn không phải khách.

| [[Truy cập từ ngoài Việt Nam]] | Có tác dụng gì |
|---|---|
| [[Tắt]] | Không xét người dùng đang ở nước nào |
| [[Chỉ ghi lại]] | Chưa chặn ai, chỉ đếm. Đây là mức ban đầu |
| [[Chặn]] | Người ở nước ngoài chỉ thấy một trang từ chối, không thấy cả trang đăng nhập |

Nên để [[Chỉ ghi lại]] vài ngày, xem khối Bảo mật hôm nay ở [Sức khỏe hệ thống](suc-khoe-he-thong) có ai của mình bị tính là nước ngoài không, rồi mới chọn [[Chặn]]. CRM không cho bật Chặn khi chính bạn đang ở ngoài Việt Nam, để bạn không tự khóa mình.

CRM cần một bảng địa chỉ mạng theo nước mới biết ai đang ở nước ngoài. Chưa có bảng này thì dòng [[Truy cập từ ngoài Việt Nam]] ghi phần này đang tắt và không chọn được mức. Khi đó hãy nhờ kỹ thuật nạp bảng.

- **Có người đi công tác nước ngoài**: ở dòng [[Đi công tác nước ngoài]] bấm [[Mở cho một người]], chọn người và số ngày. Hết hạn thì tự đóng.
- **Khách của dự án ở nước ngoài**: khi cổng đối tác đang bật thì có thêm dòng [[Khách đối tác ở ngoài Việt Nam]]. Ban đầu họ vẫn vào được cổng, CRM ghi lại ai vào từ nước nào ở ngay dòng đó. Chọn [[Chặn]] nếu dự án không có khách nào ở nước ngoài.
- **Nơi khác ở nước ngoài cần vào**: thêm địa chỉ mạng của họ ở dòng [[Địa chỉ luôn cho qua]].
- **Có nơi phá liên tục**: thêm địa chỉ đó ở dòng [[Địa chỉ bị chặn tay]].
- **[[Máy quét, máy AI và nơi dò phá]]**: cũng ba mức, ban đầu là [[Chỉ ghi lại]]. Chọn [[Chặn]] thì máy tự khai tên như GPTBot, curl bị từ chối, nơi dò phá bị khóa tạm từ 10 phút tới 24 giờ. Link CRM gửi qua Facebook, Zalo vẫn hiện ảnh xem trước.

:::luu-y
Nhân viên bật phần mềm đổi mạng (VPN) sang nước khác thì CRM tính là đang ở nước đó. Ở mức [[Chặn]], CRM đăng xuất họ và không cho vào. Bảo họ tắt đi là vào được.
:::

## Giờ làm và chấm công

Ở mục [[Giờ làm]], phần [[Nhắc điểm danh khi dùng CRM trong giờ làm]] ban đầu đang bật, nhắc sau 20 phút. Ai dùng CRM trên máy tính đủ số phút đó trong giờ ca mà chưa bấm Bắt đầu thì thấy lời nhắc nhỏ ở góc màn, tắt được. Không ai bị chặn, ngày nghỉ và ngoài giờ không nhắc. Đổi số phút ngay cạnh công tắc. Ca làm và ngày lễ có nút mở sang đúng màn để sửa.

Cũng ở đây có [[Để yên chuông ngoài ca]], ban đầu đang bật: tin nội bộ tới lúc nhân viên nghỉ thì không kêu, [đầu ca sau báo gộp một lần](thong-bao). Tin mức Gấp, khách, đơn và sự cố vẫn kêu ngay. Tắt thì mọi tin kêu ngay, kể cả ban đêm. Tin đang để yên lúc bạn tắt được báo gộp ngay cho từng người, nên tránh tắt lúc khuya.

## Bật lời khen và hỏi thăm hằng tháng

Hai phần này ban đầu đang tắt. Chủ hệ thống bật ở mục [[Trang của tôi]]:

- [[Lời khen gắn với giá trị công ty]]: nhập {{trung_tam/loi_khen.py:IT}} tới {{trung_tam/loi_khen.py:NHIEU}} giá trị rồi bấm [[Lưu lời khen]]. Từ đó mọi người có nút Khen trên tin nhắn và việc đã xong. Để trống hết rồi lưu là tắt. Muốn cả nhóm cùng đọc thì chọn nhóm ở ô [[Đăng lời khen vào nhóm chat chung]].
- [[Hỏi thăm hằng tháng]]: bấm [[Bật]]. Sau đó Chủ hệ thống hoặc Giám đốc mở từng đợt ở Trang của tôi. Chỉ bật khi lãnh đạo sẵn sàng đổi một việc sau mỗi đợt.

Nhân viên dùng thế nào và ai đọc được gì, xem [Trang của tôi](trang-cua-toi).

## Màu và logo riêng cho từng dự án

Mỗi dự án có một bộ nhận diện: màu, logo, kiểu chữ, góc bo. Ban đầu dự án nào cũng dùng bộ [[Hải Phong (mặc định)]]. Chỉ người có vai Quản lý của dự án đổi được.

Vào Cài đặt của dự án, mục [[Bộ nhận diện]]:

1. Bấm [[Xem thử]] ở một bộ rồi mở vài màn quen. Lúc này chỉ mình bạn thấy, tải lại trang là hết.
2. Ưng thì bấm [[Dùng cho dự án]]. Người khác thấy màu mới sau khi tải lại trang. Màu và logo này cũng hiện ở cổng đối tác của dự án.
3. Muốn trở lại như cũ thì bấm [[Quay về mặc định]].

Khách có bộ nhận diện riêng thì bấm [[Tạo bộ riêng]]:

1. Tải logo dạng PNG, JPG hoặc WebP. Tệp SVG thì lưu lại thành PNG trước.
2. Tải trang bảng màu (ảnh hoặc PDF), hoặc dán mã như #1b3a6b rồi bấm [[Đọc mã]]. CRM liệt kê các màu tìm được để bạn chọn màu chính, màu nhấn, màu phụ.
3. Chọn góc bo, thanh bên sáng hay tối, kiểu chữ, đặt tên rồi bấm [[Lưu bộ này]].

Màu gốc quá nhạt để làm chữ thì CRM tự dùng bản đậm hơn cho chữ và nói rõ đã đổi gì. Màu đỏ báo trễ, xanh lá báo đạt, cam nhắc việc giữ nguyên ở mọi bộ. Mỗi dự án giữ tối đa {{loi/crm/nhan_dien.py:TOI_DA}} bộ riêng, không xóa được bộ đang dùng.

:::luu-y
PDF chỉ có ảnh chụp thì CRM không đọc được màu. Chụp màn hình trang bảng màu rồi tải ảnh lên, hoặc dán mã màu.
:::

## Kiểm tra sao lưu

Mở mục [[Sao lưu]], nhìn dòng [[Kiểm tra dữ liệu và bản sao]]. [[Đều tốt]] thì không phải làm gì, có nơi hỏng thì báo người phụ trách kỹ thuật trong ngày. Nối Google Drive, tạo khóa và xóa dữ liệu mẫu cũng ở mục này, xem [cách giữ bản sao dữ liệu](giu-ban-sao-du-lieu).

:::do
Đổi xong thấy chữ Đã lưu. Vài ngày sau hỏi lại nhân viên xem có tin nào thừa, tin nào thiếu.
:::
