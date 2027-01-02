---
ten: Chốt công và tính lương
hoi: Cuối tháng chốt công, tính lương theo thứ tự nào?
tom: Nhân sự chốt công, Kế toán trình, Giám đốc duyệt, rồi ghi ngày trả. Mỗi bước xong mới tới bước sau.
ai: quanly, giam_doc
man: bang-cong, bang-luong
tep: trung_tam/ns_bang_cong.py, trung_tam/ngoai_gio.py, trung_tam/ns_luong.py, trung_tam/ns_luong_soat.py, trung_tam/web/js/ns-bang-cong.js, trung_tam/web/js/ns-ngoai-gio.js, trung_tam/web/js/ns-luong.js
tiep: don-tu, ho-so-nhan-vien
---
Lương sai phần lớn vì công chưa sạch: thiếu giờ ra, đơn chưa duyệt, vắng không ai hỏi. Xem công mỗi ngày thì cuối tháng chốt rất nhanh.

:::luong
Chốt công | Nhân sự xử lý hết đơn và ngày thiếu giờ
Trình | Kế toán nhập các khoản thêm, rồi trình
Duyệt | Giám đốc xem và duyệt
Trả | Trả xong thì ghi ngày trả
:::

## Mỗi ngày: xem ai chưa tới

Màn Bảng công, mục [[Theo ngày]].

:::hinh ns-cong-ngay Bấm vào từng ô số để lọc đúng nhóm người
tuan | Bảy ngày trong tuần | Bấm một ngày để xem lại ngày đó.
so | Đang làm việc | Bao nhiêu người đã vào làm trên tổng số.
tre | Các nhóm cần để ý | Chưa bắt đầu, đi trễ, vắng, nghỉ có đơn. Bấm một ô để chỉ xem nhóm đó.
dai | Dải giờ của từng người | Bấm vào dòng để xem các lần chấm và sửa giờ.
:::

Lọc theo phòng thì thấy cả người kiêm nhiệm ở phòng đó, có nhãn riêng. Riêng Bảng lương chỉ hiện người có phòng chính là phòng đang lọc.

Quản lý, Quản trị nhân sự và Chủ hệ thống sửa được giờ. Sửa giờ phải ghi lý do, giờ cũ vẫn được giữ lại. Không ai tự sửa công của mình, trừ Chủ hệ thống, mà gửi đơn bổ sung giờ. Tháng đã chốt thì phải mở chốt trước. Người đó đã gửi đơn bổ sung thì duyệt đơn là đủ, không cần sửa tay.

Có người bấm Bắt đầu nhầm, ví dụ vào ngày nghỉ: bấm vào ngày đó, chọn [[Bỏ giờ của ngày này]], ghi lý do. Ngày đó hết thiếu giờ. Giờ đã bấm vẫn còn trong danh sách các lần chấm.

Mục [[Lỗi và điểm danh]] gom mọi lỗi trong tháng theo từng người, xem bài [Điểm danh trong ca](diem-danh).

## Mỗi tháng: xem ai hay làm ngoài giờ

Mở thẻ [[Ngoài giờ]] trong Bảng công. Mỗi dòng là một người có làm trước giờ vào, sau giờ tan hoặc làm ngày nghỉ: mấy ngày, bao nhiêu giờ. Bấm [[Xem ngày]] để biết ngày nào. Ngày lệch dưới {{trung_tam/ngoai_gio.py:TU}} phút thì bỏ qua.

Danh sách xếp theo tên, không xếp hạng. Dùng để chia lại việc cho người đang gánh nhiều. Số ở đây không cộng vào công hay lương, làm thêm có trả lương thì vẫn phải có đơn Làm thêm giờ. Bạn chỉ thấy người mình quản lý. Tháng đã chốt công thì số ở đây cũng đứng yên, sửa ca không đổi. Tháng chốt từ trước khi CRM giữ giờ ca thì đầu thẻ có câu báo đang so với ca hiện nay.

## Cuối tháng: chốt công

Mở mục [[Cả tháng]].

:::hinh ns-cong-thang Tìm ô vàng và ô đỏ trước
thang | Chọn tháng | Bấm mũi tên để lùi về tháng cần chốt.
loc | Các con số cần xử lý | Thiếu công, lượt trễ, thiếu giờ, công vắng, công nghỉ. Bấm một ô để lọc ra người liên quan.
o | Một ngày của một người | Bấm vào để xem và sửa. Dấu hỏi là thiếu giờ, chữ V là vắng.
excel | [[Tải Excel]] | Lấy bảng công về máy để đối chiếu. Cột Công chuẩn đếm từ ngày vào làm.
:::

Tìm nhanh: gõ tên, chọn phòng hoặc dự án. Bấm chữ Công, Trễ, Nghỉ, Cần xem ở đầu bảng để xếp người nhiều nhất lên đầu. Trên điện thoại, các ô này nằm trong nút Lọc.

- [[Thiếu công]] so công hưởng lương với mức phải có, cả hai đều tính tới hết hôm qua. Công hôm nay, ngày phép và ngày lễ sắp tới không bù vào. Nghỉ không lương cũng làm thiếu công.
- [[Công chuẩn trong thời gian làm việc]] là số công phải làm trong tháng. Người vào làm hay nghỉ việc giữa tháng chỉ đếm những ngày còn làm. Bảng lương thì chia cho công chuẩn của trọn tháng, nên hai số khác nhau với người vào giữa tháng.
- Bấm vào tên để mở lịch của một người, xem các [[Ngày cần xem]]. Bấm [[Người sau]] để sang người kế tiếp. Tháng đã chốt ghi hai số phép: [[Phép còn lúc chốt]] và [[Phép còn hiện nay]], số sau bằng số ở Hồ sơ và Đơn từ.
- Khi lọc theo phòng, các ô số và biểu đồ của cả tháng chỉ tính người có phòng chính ở đó. Người kiêm nhiệm vẫn hiện trong bảng, nhưng không hiện khi bấm một ô số.
- Lọc theo dự án lấy người đang vào được dự án đó lúc này. [[Tải Excel]] chỉ tải những người đang tìm, đang lọc theo phòng và dự án.

1. Duyệt hết đơn đang chờ của tháng.
2. Xử lý từng ngày thiếu giờ và ngày vắng chưa có đơn.
3. Hết tháng thì nút [[Chốt công]] hiện ra. Bấm nút, đọc danh sách việc còn sót. Xử lý hết rồi chốt. Vẫn muốn chốt khi còn đơn chờ hoặc ngày thiếu giờ thì phải ghi lý do.

Chốt công rồi thì sửa ca làm không đổi công và lương của tháng đó nữa, kể cả khi lương chưa duyệt. Muốn tính theo ca mới thì Chủ hệ thống mở chốt, rồi chốt lại. Tháng chốt từ trước ngày 02/01/2027 chưa lưu lịch ca, nên trước khi duyệt lương tháng đó thì đừng sửa ca.

:::luu-y
Chốt xong thì giờ công, đơn từ và ngày lễ của tháng đó không đổi được nữa. Cần mở lại thì chỉ Chủ hệ thống làm được, và chỉ khi lương tháng đó chưa duyệt. Mở chốt thì bản lương đã trình bị hủy, chốt lại xong Kế toán phải trình lại.
:::

## Tính lương, trình và duyệt

Màn Bảng lương. Công chốt xong thì mới trình được lương. Người làm nhiều phòng chỉ có một phiếu lương, tính ở phòng chính.

:::hinh ns-luong Hàng bốn bước cho biết tháng này đang ở đâu
buoc | Bốn bước | Dấu tích là đã xong. Số đang sáng là bước đang chờ.
tong | Tổng cả công ty | Thực lĩnh, tổng thu nhập, khoản trừ, tổng chi phí.
nguoi | Một nhân viên | Bấm vào để xem cách tính từng dòng.
cach | [[Cách tính]] | Mở ra khi có người hỏi vì sao ra số đó.
lai | [[Trả lại]] | Thấy sai thì trả lại, ghi rõ lý do để Kế toán sửa.
duyet | [[Duyệt lương]] | Duyệt xong thì nhân viên thấy phiếu lương.
:::

| Ai | Làm gì |
|---|---|
| Nhân sự | Nhập và đổi mức lương từng người |
| Kế toán | Bấm vào tên, chọn [[Thêm hoa hồng, thưởng, tạm ứng]], rồi [[Trình duyệt]] |
| Giám đốc | Xem, rồi duyệt hoặc trả lại |
| Kế toán | Trả lương xong thì bấm [[Ghi ngày trả]] |

- Màn báo [[Cần xử lý trước khi trình]] thì bấm từng dòng để xử lý, ví dụ người chưa có mức lương.
- Dòng [[Thiếu công]] là người có ngày vào làm trong tháng nhưng hồ sơ thêm sau khi chốt công. Người đó có làm thì mở chốt công, rồi chốt lại. Không tính lương tháng đó thì Kế toán bấm tên, chọn [[Ghi không tính lương tháng này]] và ghi lý do. Giám đốc thấy lý do khi duyệt. Tệp Excel cũng có dòng của người này kèm lý do.
- Thêm khoản cho một người rồi mới đổi ngày vào làm hoặc ngày nghỉ của họ ra ngoài tháng thì Bảng lương báo còn khoản và chưa cho trình. Sửa lại ngày, hoặc mở tên người đó rồi bỏ khoản.
- Người thiếu công còn khoản thưởng, tạm ứng trong tháng thì chưa ghi không tính lương được. Mở tên người đó, xem mục [[Khoản đang chờ trong tháng]], bỏ từng khoản rồi ghi lại. Đã ghi không tính lương thì muốn thêm khoản phải bấm [[Bỏ ghi không tính lương]] trước.
- Khung [[Có ngày làm chưa tính lương]] hiện khi ngày vào làm được sửa sớm hơn sau lúc chốt công. Khung ghi rõ ai, mấy ngày, và hộp trình, hộp duyệt nhắc lại lần nữa. Cần tính các ngày đó thì mở chốt công rồi chốt lại. Không cần thì vẫn duyệt được.
- Người nghỉ việc mà phép đang âm thì có dòng lưu ý. CRM không tự trừ tiền, Kế toán xem lại trước khi trả.
- [[Tải Excel]] tải đúng phòng đang lọc, tên tệp ghi rõ phòng. Cần cả công ty thì chọn Tất cả phòng trước. Mỗi lần tải bảng công, bảng lương có một dòng trong Nhật ký, mục Việc đã làm: ai tải, tháng nào, lúc nào.
- Trên điện thoại, Cách tính, Mức đóng và Tải Excel nằm trong nút ba gạch ở đầu màn.
- Đổi mức lương thì chọn tháng áp dụng. Các tháng trước giữ nguyên mức cũ. Tháng đã duyệt lương thì không đổi mức lùi về tháng đó được.
- Không ai tự nhập mức lương, khoản thưởng của mình. Việc này nhờ Chủ hệ thống.
- Chủ hệ thống duyệt thẳng được, không cần chờ Kế toán trình.
- Duyệt rồi mới thấy sai thì Giám đốc hoặc Chủ hệ thống bấm [[Mở lại]], ghi lý do. Phiếu lương tạm ẩn với nhân viên tới khi duyệt lại.

### Tiền làm thêm giờ

Chỉ tính khi có đơn Làm thêm giờ đã duyệt. Tiền một giờ nhân với mức của ngày hôm đó:

| Làm thêm vào | Mức đặt sẵn |
|---|---|
| Ngày thường | {{trung_tam/ns_luong.py:QUY_DINH[0][1][tl_thuong]}}% |
| Ngày nghỉ trong tuần | {{trung_tam/ns_luong.py:QUY_DINH[0][1][tl_nghi]}}% |
| Ngày lễ | {{trung_tam/ns_luong.py:QUY_DINH[0][1][tl_le]}}% |

Kế toán và Chủ hệ thống xem, đổi mức ở [[Mức đóng, mức thuế]], không đặt thấp hơn mức đặt sẵn được.

- Sửa số của bất kỳ ai sau khi trình thì phải trình lại, kể cả khi tổng cả công ty không đổi. Màn nêu tên người đã đổi, và Giám đốc chưa duyệt được. Bảng trình từ bản CRM cũ cũng phải trình lại một lần.
- Làm thêm vào ngày lễ trùng ngày nghỉ tuần: lúc đầu tính như ngày nghỉ. Kế toán xem luật, mở Mức đóng, bấm nút xác nhận rồi chọn tháng bắt đầu, CRM điền sẵn tháng đang chạy. Từ tháng đó tính theo mức ngày lễ. Không chọn được tháng đã duyệt lương. Tháng đã duyệt giữ nguyên. Chưa xác nhận thì màn ghi [[Chờ kế toán xác nhận]].

:::luu-y
CRM chỉ ghi nhận ngày trả, không chuyển tiền. Kế toán vẫn chuyển khoản như thường.
:::

:::vi-du
Cả tháng có 27 công chuẩn, chị Lan đi làm 24 công, nghỉ phép 2 ngày, vắng 1 ngày. Công hưởng lương là 26. Lương tháng 10.000.000đ thì lương theo công là 9.629.630đ.
:::

:::do
Cả bốn bước đều có dấu tích, không còn dòng nào trong phần cần xử lý.
:::
