---
ten: Cổng đối tác: cho khách tự xem, tự duyệt
hoi: Làm sao để khách tự xem tiến độ và duyệt, mà không thấy chuyện nội bộ của mình?
tom: Cổng đối tác là một trang riêng cho người phía khách. Cổng tắt sẵn. Bật cổng, chọn mục cho khách xem, soi lại bằng Xem như khách, rồi mới gửi link mời.
ai: quanly, giam_doc
man: phoi-hop
tep: loi/web/js/dv-phoi-hop.js, loi/web/js/dv-chung.js, loi/web/js/dv-hop-dong.js, loi/web/js/dv-kpi.js, loi/web/js/dv-yeu-cau.js, loi/crm/dv_ht.py, loi/crm/dv_cong.py, loi/crm/dv_cong_bam.py, trung_tam/doi_tac.py, trung_tam/doi_tac_moi.py, trung_tam/web/js/doi-tac.js, trung_tam/web/js/doi-tac-man.js
tiep: phoi-hop-hai-ben, du-an-dich-vu, hop-dong-cam-ket, chi-so-cac-ky
---
Khách hỏi "làm tới đâu rồi", rồi duyệt qua tin nhắn, vài hôm sau không ai nhớ đã duyệt bản nào. Cổng đối tác cho khách tự xem và tự bấm duyệt. CRM giữ lại tên người duyệt, giờ duyệt và đúng bản họ đã xem.

Khách dùng một trang riêng, không vào CRM và không nằm trong danh sách nhân viên. Phần này chỉ có ở dự án loại Dịch vụ.

:::luu-y
Cổng **tắt sẵn** cho cả công ty. Chủ hệ thống bật thì khách mới vào được.
:::

:::luong
Bật cổng | Chủ hệ thống làm một lần
Chia mục | Chọn việc nào, hợp đồng nào khách được xem
Xem như khách | Soi lại đúng trang khách sẽ thấy
Mời | Tạo link, tự gửi cho đúng người
:::

## Bật cổng và mời khách

Mở màn Phối hợp, tab [[Người hai bên]], bấm vào tên một người phía khách. Chưa có tên thì bấm [[Thêm người]] trước.

:::hinh dt-cong Khối Cổng đối tác của một người phía khách
tt | Tình trạng | [[Cổng đang tắt]], [[Chưa mời]], [[Đã tạo link, chưa vào]] hoặc [[Đang mở]].
chia | Đang chia sẻ | Khách sẽ thấy bao nhiêu hạng mục, hợp đồng, chỉ số.
xem | [[Xem như khách]] | Mở đúng trang người này sẽ thấy. Bấm trước khi mời.
moi | [[Tạo link mời]] | Link riêng cho người này.
cong | [[Tắt cổng của cả công ty]] | Chỉ Chủ hệ thống thấy nút này. Lúc cổng tắt thì nút là [[Bật cổng đối tác]].
tien | [[Cho khách xem số tiền trong hợp đồng]] | Bình thường để trống.
:::

1. Chủ hệ thống bấm [[Bật cổng đối tác]]. Việc này áp dụng cho mọi dự án dịch vụ và cả [đối tác giới thiệu khách](doi-tac-gioi-thieu).
2. Chia những mục khách cần xem, theo phần dưới.
3. Bấm [[Xem như khách]], đọc hết một lượt.
4. Bấm [[Tạo link mời]], rồi [[Chép link]] và tự gửi cho đúng người đó. CRM không tự gửi.

Màu và logo khách thấy ở cổng theo bộ nhận diện của dự án, đổi ở [Cài đặt của dự án](cai-dat-he-thong#mau-va-logo-rieng-cho-tung-du-an). Chưa chọn bộ nào thì cổng dùng màu và logo Hải Phong.

Chủ hệ thống và Quản lý dự án mời được. Link chỉ hiện một lần, dùng một lần và hết hạn sau {{trung_tam/doi_tac_moi.py:HAN_MOI}} giờ. Lỡ mất thì bấm [[Tạo lại link]], link cũ hết dùng.

:::luu-y
Ai cầm link mời cũng mở được cổng bằng tên người đó. Gửi riêng cho từng người, đừng dán vào nhóm chat.
:::

## Chọn vai cho người phía khách

Vai đặt lúc thêm người. Vai quyết định họ thấy gì và bấm được gì.

| Vai | Làm được gì ở cổng |
|---|---|
| [[Người quyết định]] | Duyệt mọi hạng mục chờ khách, xem hợp đồng đã chia |
| [[Đầu mối]] | Gửi yêu cầu, duyệt, phân việc phía khách, xem hợp đồng đã chia |
| [[Người duyệt chuyên môn]] | Chỉ thấy và duyệt hạng mục có tên mình |
| [[Đội nội bộ của khách]] | Làm phần việc được giao, gửi yêu cầu |
| [[Chỉ xem]] | Xem tiến độ, không bấm được gì |

Hạng mục ghi tên người duyệt thì chỉ người đó hoặc người quyết định duyệt được. Không ghi tên thì đầu mối hoặc người quyết định duyệt.

## Gán việc và chọn mục cho khách xem

Mục nào không bật thì khách không thấy. Với hạng mục, mở [[Thêm hạng mục]] hoặc sửa hạng mục đang có, tìm khối Hai bên.

:::hinh dt-chia Khối Hai bên khi thêm hạng mục
hai | [[Hai bên]] | Bấm để mở khối này.
ben | [[Bên làm]] | Việc khách phải làm, như gửi ảnh, thì chọn phía khách và chọn tên người làm.
duyet | [[Người duyệt phía khách]] | Người này thấy hạng mục ở mục Cần bạn trả lời.
chia | [[Cho khách xem]] | Bật thì khách thấy tên, hạn và link kết quả.
:::

| Muốn khách xem | Làm ở đâu |
|---|---|
| Hợp đồng, điều khoản | Màn Hợp đồng, bấm [[Cho khách xem]]. Chia hợp đồng thì bạn phải xem được giá trị của nó. Bấm [[Thôi cho khách xem]] để gỡ. Sửa chỗ khách đang thấy thì mục tự gỡ, người chia được nhận chuông, mở đúng mục, đọc lại rồi bấm [[Cho khách xem]] lần nữa. Có người sửa đúng lúc bạn đang mở thì CRM chưa chia, tải bản mới để bạn đọc lại |
| Chỉ số | Sửa chỉ số, bật [[Cho khách xem chỉ số này ở cổng đối tác]] |
| Yêu cầu mình ghi hộ | Tích [[Cho khách theo dõi việc này ở cổng đối tác]] |
| Hồ sơ | Phần đã chốt và đã chia ở màn [Hồ sơ dự án](ho-so-du-an) |

Việc giao cho phía khách thì tự chia, vì họ phải thấy mới làm được. Nhập việc từ bảng cũ cũng vậy: dòng chỉ có người phía khách phụ trách thì khách thấy ngay ở cổng.

## Khách thấy gì

:::hinh dt-trang-chinh Trang chính của khách, xem bằng Xem như khách
can | [[Cần bạn trả lời]] | Hạng mục chờ duyệt, câu hỏi chờ khách đáp.
dong | Một việc | Ghi hạn trả lời. Bấm để mở.
viec | [[Việc của bên bạn]] | Phần việc khách nhận làm.
menu | Các màn | Công việc, Yêu cầu, Hợp đồng, Chỉ số, Hồ sơ. Mục nào chưa có gì để xem thì không hiện.
:::

:::hinh dt-duyet Khách mở một hạng mục chờ duyệt
mo | [[Mở nội dung cần duyệt]] | Mở link kết quả mình đã gửi.
nhan | Lời nhắn | Khách hỏi, mình trả lời ngay ở hạng mục.
sua | [[Yêu cầu sửa]] | Khách phải ghi rõ cần sửa gì.
duyet | [[Duyệt]] | CRM lưu tên người duyệt và giờ. Nội dung vừa đổi thì khách phải xem lại mới duyệt được.
:::

Khách không trả lời thì hạng mục vẫn chờ, không tự thành đã duyệt. Khách bấm duyệt, yêu cầu sửa hay nhắn thì người giữ việc nhận chuông.

### Khách không thấy những gì

- Tên nhân viên, giờ làm, ghi chú nội bộ, chỗ đang vướng, mức ưu tiên, rủi ro.
- Hạng mục, hợp đồng, chỉ số chưa chia.
- Lý do Hải Phong trả sửa trong nội bộ và link bản đang làm dở.
- Số tiền trong hợp đồng, trừ khi bật [[Cho khách xem số tiền trong hợp đồng]]. Bật thì chỉ người quyết định và đầu mối thấy. Hợp đồng, điều khoản thanh toán nào đã sửa số hoặc link từ lần chia gần nhất thì CRM kể tên trước khi bật. Hộp hiện luôn giá trị mới. Mở từng mục đọc lại, rồi bấm [[Đã xem lại, cho xem]]. Có ai sửa tiếp lúc hộp đang mở thì CRM chưa bật, hiện lại danh sách với số mới nhất.

:::luu-y
Lời viết ở ô nhắn cho khách thì khách đọc được. Chuyện nội bộ ghi vào Ghi chú nội bộ.
:::

## Khách vào cổng ra sao

1. Khách mở link mời, tự đặt tên đăng nhập và mật khẩu của mình.
2. Lần sau khách đăng nhập ở trang Cổng đối tác. {{trung_tam/doi_tac.py:GIU}} giờ không dùng thì phải đăng nhập lại.
3. Khách quên mật khẩu thì nhờ mình. Mở tên họ, bấm [[Link đặt lại mật khẩu]], chép và gửi riêng. Người đang theo nhiều dự án thì chỉ Chủ hệ thống tạo được link này.

Khách đang theo một dự án khác của công ty thì dùng luôn tên và mật khẩu cũ để thêm dự án mới.

:::quan-ly
Khách chưa được báo khi có việc mới. Có hạng mục cần duyệt thì vẫn nên nhắn họ một câu.
:::

## Đóng quyền

- **Một người nghỉ hoặc đổi việc.** Mở tên họ, bấm [[Thu hồi]]. Họ bị đăng xuất ngay, link chưa dùng cũng hết dùng. Lời duyệt và yêu cầu cũ vẫn còn.
- **Đóng cả cổng.** Chủ hệ thống bấm [[Tắt cổng của cả công ty]]. Mọi người phía khách bị đăng xuất ngay.
- **Thôi chia một mục.** Tắt [[Cho khách xem]] ở mục đó. Khách tải lại trang là hết thấy.

## Hay gặp

- **Khách nói trang trống.** Chưa chia mục nào cho họ, hoặc vai của họ không xem được mục đó. Bấm [[Xem như khách]] để thấy đúng như vậy.
- **Khách báo link không dùng được.** Link đã dùng hoặc đã hết hạn. Xem tình trạng rồi tạo lại link nếu cần.
- **Khách thấy [[Cổng đối tác đang tắt]].** Lỗi không nằm ở link. Chủ hệ thống bật cổng, rồi khách bấm [[Thử lại]].
- **Không thấy nút Tạo link mời.** Bạn không phải Chủ hệ thống hay Quản lý dự án, hoặc cổng đang tắt.

:::do
Trước khi gửi link: đã bấm Xem như khách và đọc hết. Sau một tuần: không còn hạng mục nào phải ghi hộ lời duyệt của khách.
:::
