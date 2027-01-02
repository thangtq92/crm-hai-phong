---
ten: Trả hoa hồng cho đối tác giới thiệu khách
hoi: Có người giới thiệu khách thuê phần mềm, tính và trả hoa hồng cho họ thế nào?
tom: Ghi khách nào do ai giới thiệu, thu tiền tới đâu ghi tới đó. CRM tính hoa hồng, thuế khấu trừ và số thực trả. Đối tác có trang riêng để tự xem.
ai: giam_doc
man: gioi-thieu
tep: trung_tam/web/js/gioi-thieu.js, trung_tam/web/js/gioi-thieu-hop.js, trung_tam/web/js/doi-tac-gt.js, trung_tam/web/js/doi-tac.js, trung_tam/gioi_thieu.py, trung_tam/gt_tien.py, trung_tam/gt_cong.py, trung_tam/api_gioi_thieu.py, trung_tam/doi_tac_moi.py
tiep: khach-thue-phan-mem, cong-doi-tac
---
Đối tác giới thiệu là cộng tác viên đưa khách tới thuê phần mềm. Mỗi lần khách trả tiền, họ có một khoản hoa hồng: đơn đầu tiên một mức, mỗi lần gia hạn sau đó một mức. Chỉ [[Chủ hệ thống]] thấy màn Đối tác giới thiệu.

:::luong
Thêm đối tác | Tên, số hợp đồng cộng tác viên
Gắn khách | Mỗi khách một đối tác
Ghi khoản thu | Chỉ khi tiền đã về
Duyệt | Khi hợp đồng bao được khoản đó
Trả | Tự chuyển tiền, rồi ghi ngày trả
:::

## Tiền được tính thế nào

- Hoa hồng bằng tiền trước VAT nhân tỷ lệ. Mức có sẵn là 40% cho đơn đầu tiên, 15% cho mỗi lần gia hạn.
- Thuế khấu trừ bằng hoa hồng nhân tỷ lệ thuế. Mức có sẵn là 10%.
- Thực nhận bằng hoa hồng trừ thuế.
- Mỗi phép tính làm tròn tới đồng, từ nửa đồng thì lên.

:::vi-du
Khách ký 12.000.000đ trước VAT. Hoa hồng 40% là 4.800.000đ, thuế 10% là 480.000đ, đối tác nhận 4.320.000đ. Năm sau khách gia hạn cũng 12.000.000đ: hoa hồng 1.800.000đ, thuế 180.000đ, đối tác nhận 1.620.000đ.
:::

:::luu-y
CRM chỉ nhân theo tỷ lệ đã đặt. Trường hợp nào phải khấu trừ, khai theo tháng nào thì hỏi kế toán trước khi trả.
:::

## Thêm đối tác và gắn khách

1. Mở màn Đối tác giới thiệu, bấm [[Thêm đối tác]]. Gõ tên, chọn tình trạng ở [[Hợp đồng cộng tác viên]], rồi điền số hợp đồng và ngày ký.
2. Sang tab [[Khách]], bấm [[Gắn khách]]. Chọn đối tác, chọn khách có sẵn ở màn Khách thuê hoặc gõ tên.
3. Bấm [[Lưu]].

Đối tác thấy đúng tên khách bạn gõ, nên ghi vừa đủ để nhận ra. Khách đã có khoản hoa hồng thì không chuyển sang đối tác khác được.

:::luu-y
Đừng ghi số giấy tờ tùy thân, số tài khoản ngân hàng vào ô ghi chú. Những thứ đó giữ ở hồ sơ hợp đồng.
:::

## Ghi khoản đã thu

:::hinh gt-thu Hộp Ghi khoản đã thu
khach | [[Khách]] | Tên đối tác nằm trong ngoặc.
loai | [[Loại]] | Đơn đầu tiên chọn [[Ký mới]], các lần sau chọn [[Gia hạn]].
tien | [[Tiền trước VAT]] | Hoa hồng tính trên số này. VAT ghi ở ô bên cạnh.
so | [[Số phiếu thu, hóa đơn]] | Mỗi số chỉ ghi một lần, để không tính trùng.
tinh | Kết quả | CRM tính ngay hoa hồng, thuế và thực nhận.
:::

Mỗi khách chỉ có một khoản ký mới. Khách trả nhiều đợt cho cùng một đơn đầu thì chờ thu đủ rồi ghi một lần.

## Duyệt và trả

:::hinh gt-khoan Tab Hoa hồng
thu | [[Ghi khoản thu]] | Thêm một khoản vừa thu.
loc | Ô lọc | Lọc theo tháng, đối tác, tình trạng.
tt | Tình trạng | [[Chờ duyệt]], [[Đã duyệt]] hoặc [[Đã trả]].
chon | [[Ghi đã trả]] | Tích các khoản cùng tình trạng thì hiện nút cho bước kế tiếp.
hoan | [[Hoàn, hủy]] | Khách lấy lại tiền hoặc ghi nhầm.
tai | [[Tải Excel]] | Bảng của một tháng cho kế toán.
:::

1. Lọc [[Chờ duyệt]], tích các khoản đúng, bấm [[Duyệt]].
2. Chuyển tiền cho đối tác như bình thường. CRM không chuyển tiền.
3. Tích lại các khoản đó, bấm [[Ghi đã trả]], chọn ngày trả.

Người ghi hoặc duyệt một khoản thì không tự ghi đã trả khoản đó. Một Chủ hệ thống khác bấm giúp, màn ghi sẵn tên người bấm được. Công ty chỉ có một Chủ hệ thống, hoặc mọi Chủ hệ thống đều đã ghi hay duyệt khoản đó, thì vẫn tự bấm được và nhật ký ghi rõ lý do.

Bấm nhầm thì tích lại khoản đó, bấm [[Bỏ duyệt]] hoặc [[Bỏ ghi đã trả]]. Lần bấm nào cũng có trong nhật ký.

## Đối tác thôi hợp tác

Sửa hồ sơ đối tác, chọn [[Đã chấm dứt]] và điền [[Ngày chấm dứt]].

- Khoản thu tới hết ngày chấm dứt: vẫn duyệt, vẫn trả như thường.
- Khoản thu sau ngày đó: không tính. CRM không cho ghi thêm. Khoản đã lỡ ghi thì hiện [[Không tính]], không nằm trong số còn lại chưa trả.
- Khoản thu sau ngày đó mà đã ghi trả: bấm [[Bỏ ghi đã trả]] thì nó thành Không tính và không ghi trả lại được. CRM nêu rõ khoản nào, bao nhiêu tiền rồi mới hỏi bạn.
- Khách lấy lại tiền của khoản cũ: vẫn ghi hoàn và trừ như bình thường.

:::vi-du
Hợp đồng chấm dứt ngày 20. Khoản thu ngày 15 vẫn duyệt, vẫn trả. Khoản thu ngày 25 không tính.
:::

## Khách lấy lại tiền

Bấm [[Hoàn, hủy]] ở khoản gốc, ghi số tiền hoàn và lý do. Khoản cũ giữ nguyên, CRM thêm một khoản âm theo đúng tỷ lệ của khoản cũ. Duyệt khoản âm rồi trả chung với khoản khác, CRM tự trừ.

Ghi nhầm cũng làm như vậy: hoàn hết số tiền, rồi ghi lại khoản đúng.

## Bảng cho kế toán

Ở tab [[Hoa hồng]], chọn tháng, chọn [[Theo ngày thu]] hoặc [[Theo ngày trả]], bấm [[Tải Excel]]. [[Mỗi đối tác một dòng]] để xem tổng, [[Từng khoản]] để đối chiếu.

Ở bảng mỗi đối tác một dòng, khoản Không tính đã được loại khỏi mọi cột và nằm riêng ở cột cuối, không phải tự trừ. Ở bảng từng khoản, khoản đó vẫn có dòng riêng, cột Tình trạng ghi Không tính.

## Đổi tỷ lệ, sửa chính sách

Mở tab [[Chính sách và tỷ lệ]]. Bấm [[Đổi tỷ lệ]] hoặc [[Sửa chính sách]], chọn ngày áp dụng từ hôm nay trở đi. Khoản đã ghi giữ nguyên tỷ lệ cũ. Khoản thu từ ngày áp dụng thì theo tỷ lệ mới, kể cả của khách cũ.

## Trang riêng của đối tác

:::hinh gt-trang Trang đối tác tự xem
thang | Chọn tháng | Xem từ đầu tới nay hoặc từng tháng.
con | [[Còn lại chưa trả]] | Kèm số đã trả, hoa hồng, thuế khấu trừ, thực nhận.
khach | Khách của họ | Tiền ký và từng lần gia hạn. Không thấy khách của đối tác khác.
cs | [[Chính sách]] | Nội dung và tỷ lệ đang áp dụng, tình trạng hợp đồng.
:::

1. Ở tab [[Đối tác]], bấm [[Tài khoản]] rồi [[Xem như đối tác]] để đọc trước.
2. Bấm [[Tạo link mời]], bấm [[Chép]] và gửi riêng cho họ. Link dùng một lần, trong {{trung_tam/doi_tac_moi.py:HAN_MOI}} giờ.
3. Thôi hợp tác thì bấm [[Thu hồi]]. Họ bị đăng xuất ngay, số liệu vẫn giữ.

:::luu-y
Trang này dùng chung [cổng đối tác](cong-doi-tac), đang tắt thì chưa mời được. Bật cổng là bật cho cả khách của dự án dịch vụ.
:::

## Hay gặp

- **Không duyệt được.** Hợp đồng của đối tác chưa ký hoặc đang tạm dừng, hoặc đã chấm dứt mà chưa ghi ngày. Sửa hồ sơ đối tác trước.
- **Không ghi trả được.** Khoản đó có hoàn tiền chưa trừ. Duyệt khoản hoàn rồi tích cả hai.
- **Hai đối tác trùng tên.** Ô chọn có thêm số hợp đồng sau tên. CRM tính tiền riêng từng người.
- **CRM báo số phiếu đã ghi.** Tìm số đó ở tab [[Hoa hồng]] trước khi ghi thêm.

:::do
Cuối tháng: không còn khoản nào chờ duyệt quá lâu, và tổng [[Đã trả]] khớp với số tiền đã chuyển.
:::
