# CRM tự làm thay người và văn hóa làm việc: đặc tả

Bản đề xuất ngày 29/12/2026, chưa làm phần nào. Mỗi mục có một mã. Chủ dự án duyệt từng mã ở Sổ yêu cầu > Duyệt việc, duyệt mã nào thì làm mã đó.
Con số ghi "đề xuất" là mức khởi đầu, phải đo trên dữ liệu thật rồi chốt lại. Mã ở cột Có sẵn đã đối chiếu với mã nguồn bản 3.82.

## 1. Luật chung cho mọi việc tự làm

| Mức | CRM làm gì | Điều kiện để lên mức này |
|---|---|---|
| 1. Soạn sẵn | Chuẩn bị xong, người bấm mới chạy | Mặc định |
| 2. Trong khung | Tự chạy khi còn trong giới hạn, vượt thì hỏi | 14 ngày ở mức 1, ít nhất 100 lần đề xuất, người giữ nguyên từ 95% (đề xuất) |
| 3. Tự làm hẳn | Tự chạy, người xem lại sau | 30 ngày ở mức 2, sai dưới 1%, và sai thì hoàn lại được |

- Chủ dự án là người duy nhất nâng mức. Sai vượt ngưỡng thì CRM tự hạ về mức 1 và báo.
- Không bao giờ tự làm: giảm giá, trả tiền, đổi lương, xóa dữ liệu, đổi quyền.
- Mỗi việc có nút tắt riêng cho từng dự án. Có thêm một nút tắt tất cả.
- Khách đã chặn liên hệ (`customers.dnc`, `chan_so`) thì không gửi, không giao gọi.
- Lời khách và chữ lấy từ ngoài là dữ liệu để đọc, không phải lệnh.

### TL-00. Khung tự làm (nền cho mọi việc dưới)
- **Lưu:** mỗi đề xuất một dòng gồm việc, đối tượng, căn cứ, việc định làm, mức, kết quả (giữ nguyên, sửa, bỏ, tự chạy), người, lúc, có sai không, số phút đỡ được.
- **Không làm hai lần:** một việc với một đối tượng trong một đợt chỉ có một dòng. Chạy lại không sinh thêm.
- **Trước khi chạy:** đọc lại trạng thái mới nhất. Khác lúc soạn thì bỏ, soạn lại.
- **Số đo trên màn:** số lần đề xuất, tỷ lệ giữ nguyên, tỷ lệ sai, giờ đỡ được. Giờ đỡ được = số lần chạy × số phút làm tay, đo thật 20 lần đầu.
- **Xong khi:** tắt giữa chừng không còn việc nào chạy tiếp; chạy hai lần cùng lúc chỉ ra một việc.

## 2. Tám việc CRM làm thay

### TL-01. Cứu đơn giao lỗi (tối đa mức 2, làm đầu tiên)
- **Khi nào:** đơn vào nhóm cần cứu, tức hãng giao chưa được và không tự giao lại.
- **Có sẵn:** điều kiện `CUU`, `VE` ở `pk_hanh_trinh.py`; chuông `_don_vuong` ở `bao_tin.py`; màn Hàng hoàn; lý do giao lỗi.
- **Đã có thêm:** thứ tự ưu tiên, tin soạn sẵn, kết quả từng lần cứu, báo trưởng nhóm khi quá hạn (`crm/cuu_don.py`, `trung_tam/cuu_don.py`).
- **Luật xếp:** điểm = tiền thu hộ × khả năng cứu được. Khả năng cứu lấy từ tỷ lệ cứu thành công 90 ngày qua theo lý do. Dưới 30 đơn cùng lý do thì dùng tỷ lệ chung.
- **CRM làm:** xếp danh sách, soạn tin theo lý do (không nghe máy, sai địa chỉ, hẹn lại, từ chối nhận), giao người đang chăm khách. Người đó không trong ca thì giao người trong ca.
- **Quá hạn:** 2 giờ trong giờ làm chưa có liên hệ thì báo trưởng nhóm. Ngoài giờ làm thì tính từ đầu ca sau.
- **Mức 2:** tự gửi tin hẹn giao lại. Mỗi đơn tối đa 2 tin, chỉ từ 8:00 tới 20:00.
- **Dừng khi:** đơn đã giao, đã hoàn, khách trả lời, hoặc khách từ chối.
- **Đo:** tỷ lệ đơn lỗi cứu được, số giờ từ lúc lỗi tới lần gọi đầu, tiền cứu được.

### TL-02. Chấm rủi ro trước khi gửi (tối đa mức 2)
- **Khi nào:** đơn mới ở trạng thái Chờ giao.
- **Có sẵn:** số nhận, số hoàn theo số điện thoại (`pos_sdt`); ngưỡng `HAY_HOAN` (từ 2 đơn và 40%), `HOI_CAO` (từ 2 đơn và 20%) ở `don_pos.py`; tỷ lệ hoàn theo tỉnh; danh sách đơn thiếu thông tin.
- **Luật khởi đầu (đề xuất):** số hay hoàn hoặc POS Cake cảnh báo +50; thiếu số nhà, phường xã +25; giá trị từ gấp đôi mức giữa của shop +15; tỉnh hoàn cao hơn mức chung +10; khách đã nhận từ 2 đơn, chưa hoàn −30.
- **Xếp nhóm:** dưới 30 an toàn, 30 đến 59 nên gọi, từ 60 phải gọi. Thử ngược trên đơn 90 ngày qua trước khi bật.
- **CRM làm:** ghi điểm kèm lý do trên đơn, đưa đơn phải gọi vào Việc hôm nay, gợi ý xin cọc.
- **Mức 2:** đơn an toàn tự sang bước đóng hàng. Đơn phải gọi không bao giờ tự đi.
- **Đo:** tỷ lệ hoàn từng nhóm điểm, số đơn an toàn vẫn hoàn, thời gian từ đặt tới gửi.

### TL-03. Chia khách mới (tối đa mức 3)
- **Khi nào:** khách để lại số hoặc nhắn tin mà chưa có người phụ trách.
- **Có sẵn:** nhắc khách mới chờ quá 15 phút (`CHO_NHAN`); khách nhắn tin quá 5 phút báo người trong ca, quá 15 phút báo trưởng nhóm; gợi ý giao cho ai và nút Giao ở màn Tin nhắn, mục Khách chờ (mức 1, `crm/cho_khach.py`); nút nhận hội thoại.
- **Luật:** chỉ chia người đang trong ca và được nhận khách. Ưu tiên người đang giữ ít khách chờ nhất; bằng nhau thì tới lượt. Tỷ lệ chốt chỉ điều chỉnh tối đa 20% để người mới vẫn có khách.
- **Chuyển người:** 5 phút chưa mở thì chuyển người kế, tối đa 2 lần, sau đó báo trưởng nhóm. Khách cũ luôn về người đang chăm.
- **Đo:** số phút tới lần trả lời đầu, tỷ lệ chốt, độ đều giữa các người.

### TL-04. Báo cáo sáng (tối đa mức 3)
- **Khi nào:** 7:30 mỗi ngày làm việc, gửi Chủ hệ thống và giám đốc dự án.
- **Có sẵn:** Tổng quan 360, đề xuất tự động (`bc_de_xuat.py`), kiểm tra dữ liệu, mục tiêu.
- **CRM làm:** chọn đúng 3 việc cần quyết, xếp theo số tiền ảnh hưởng. Mỗi việc một câu, một con số, một nút.
- **Không làm:** đoán nguyên nhân khi chưa đủ số; lấy số của hôm chưa chốt mà không ghi rõ.
- **Đo:** số việc được bấm xử lý trong ngày. Dưới 1 trong 3 suốt hai tuần thì sửa cách chọn.

### TL-05. Chăm sau mua (tối đa mức 2)
- **Có sẵn:** mốc chăm ở `quy_trinh.py`, ngày sắp hết `customers.runout`, việc `VIEC_RUNOUT`, chọn khách cũ `khach_cu.py`.
- **Còn thiếu:** kênh gửi. Zalo ZNS tính phí từng tin và phải đăng ký mẫu; tin Facebook có giới hạn thời gian gửi. Chủ dự án chọn kênh, mức phí tối đa mỗi ngày.
- **Luật:** hàng dùng hết thì nhắn trước ngày hết 5 ngày (đề xuất). Hàng mặc thì theo mốc mua lại của dự án. Mỗi khách tối đa 2 tin một tháng.
- **Dừng khi:** đã mua lại, từ chối, đang có sự cố, hoặc sale vừa liên hệ trong 7 ngày.
- **Đo:** tỷ lệ mua lại so với nhóm 10% khách để riêng không nhắn. Không có nhóm so sánh thì không kết luận.

### TL-06. Soạn câu trả lời tin nhắn (mức 1, sau đó 2)
- **Có sẵn:** AI đọc hội thoại, soạn câu trả lời và đơn (`ai_chat.py`), đã che số điện thoại, địa chỉ trước khi gửi AI.
- **Còn thiếu:** đo câu nào được gửi nguyên, câu nào bị sửa; nhận ra khách bực; tồn kho lúc trả lời.
- **Mức 2 chỉ cho 3 loại câu:** giá, còn hàng, bảng size, và số phải lấy từ danh mục, tồn kho CRM, không lấy từ AI.
- **Luôn chuyển người:** khách bực, khiếu nại, xin giảm giá, hỏi sức khỏe hoặc công dụng, hoặc AI không chắc.
- **Đo:** tỷ lệ gửi nguyên câu, số lần khách hỏi lại, tiền AI mỗi đơn chốt.

### TL-07. Gợi ý nhập hàng (mức 1)
- **Có sẵn:** tồn theo màu, size, kho (`pos_ton`), xuất nhập tồn, giá vốn.
- **Còn thiếu:** số ngày chờ hàng về, mức nhập tối thiểu của từng nhà cung cấp. Phải nhập tay lần đầu.
- **Luật:** ngày hết = tồn bán được ÷ mức bán trung bình 14 ngày, không tính ngày hết hàng. Cần đặt khi ngày hết ≤ ngày chờ hàng + 5 ngày dự phòng (đề xuất).
- **CRM làm:** soạn phiếu đặt theo màu, size, kèm tiền dự kiến. Người duyệt mới gửi.
- **Đo:** số ngày hết hàng của mã bán chạy, tiền nằm ở hàng quá 60 ngày chưa bán.

### TL-08. Quảng cáo tăng, giữ, tắt (tối đa mức 2, làm cuối)
- **Phải có trước:** lãi thật theo đơn (NV-01). Thiếu thì chỉ ở mức 1.
- **Có sẵn (Msmile):** lời khuyên từng chiến dịch, lệnh sửa Facebook có đọc lại trước và sau (`fb_lenh.py`), mặc định khóa.
- **Mức 2:** mỗi lần tăng tối đa 20%, mỗi chiến dịch một lần một ngày, tổng tăng trong ngày có trần do chủ dự án đặt. Chỉ tắt khi đã chi đủ mức tối thiểu và lỗ 3 ngày liền (đề xuất).
- **Không làm:** tự mở chiến dịch mới, tự bật lại chiến dịch người đã tắt.
- **Đo:** lãi sau quảng cáo so với cùng kỳ, số lần người đảo lại quyết định.

## 3. Nghiệp vụ sâu

| Mã | Việc | Ra quyết định gì | Cần có |
|---|---|---|---|
| NV-01 | Lãi thật theo đơn: tiền thu − giá vốn − phí giao − quảng cáo − hoa hồng − chi phí hoàn. Thiếu khoản nào ghi rõ khoản đó, không coi là 0 | Bán gì, dừng gì, tăng quảng cáo đâu | Giá vốn đủ, cách chia tiền quảng cáo về đơn |
| NV-02 | Vì sao mất khách: lý do từ chối theo sale, mức giá, sản phẩm | Sửa giá, sửa lời, hay sửa hàng | Bắt buộc chọn lý do khi đóng khách |
| NV-03 | Gợi ý bán kèm từ các đơn mua chung, đủ 30 đơn mới gợi ý | Mời thêm món nào lúc chốt | Dòng đơn đã có |
| NV-04 | Câu chốt tốt: so hội thoại chốt với không chốt, người duyệt trước khi đưa vào kịch bản | Dạy người mới câu gì | Tin nhắn đã có, chưa có ghi âm |
| NV-05 | Từ video tới lãi, tới mua lại | Làm thêm loại video nào | Mã video trên bài quảng cáo |
| NV-06 | Thử mẫu có kết luận: đặt trước số đơn cần có, chưa đủ thì ghi chưa kết luận | Giữ mẫu nào | Quy tắc đặt tên mẫu |
| NV-07 | Mẫu quảng cáo sắp nhàm: tần suất tăng, tỷ lệ bấm giảm 3 ngày liền | Thay mẫu trước khi lỗ | Tần suất từ Facebook |
| NV-08 | So hãng vận chuyển theo tỉnh: số ngày, tỷ lệ hoàn, phí | Tỉnh nào dùng hãng nào | Dữ liệu đã có trong báo cáo |
| NV-09 | Hàng chậm bán: mức giảm vẫn còn lãi | Xả hàng nào, giá nào | Giá vốn đủ |
| NV-10 | Xếp ca theo giờ khách nhắn | Ai trực giờ nào | Giờ tin nhắn, bảng ca |
| NV-11 | Thưởng theo lãi và tỷ lệ hoàn. Chạy song song 1 tháng trước khi đổi | Trả thưởng công bằng | NV-01, chủ dự án chốt công thức |
| NV-12 | Bài luyện riêng từ phiếu chấm điểm và lỗi hay gặp | Mỗi người luyện gì tuần này | Phiếu chấm đã có |
| NV-13 | Báo cáo tuần cho khách dịch vụ, người duyệt rồi mới gửi | Đỡ giờ làm báo cáo | Báo cáo tuần đã có |
| NV-14 | Đã làm (Hợp đồng > Vượt phạm vi). Báo việc vượt phạm vi hợp đồng: so việc nhận với điều khoản | Nhận, từ chối hay báo phí | Điều khoản, cam kết từng kỳ đã có |
| NV-15 | Đã làm (mở hợp đồng còn 60 ngày). Nhắc gia hạn trước 60 ngày, kèm kết quả đã giao | Gia hạn sớm | Ngày hết hạn, phần đã nghiệm thu đã có |

## 4. Văn hóa làm việc trên CRM

Bốn nguyên tắc: khen trước mặt mọi người, góp ý riêng; nói sự thật sớm, không tìm người có lỗi; hứa thì ghi, ghi thì làm; hết giờ thì nghỉ.
Đã có sẵn: Vinh danh 5 mặt, câu của ngày, mục tiêu và giao việc, chat nội bộ, chấm điểm cuộc gọi, chấm công.

### VH-01. Lời khen gắn với giá trị (làm đầu tiên)
- Bấm Khen ngay trên tin nhắn hoặc việc đã xong, chọn một trong 4 đến 5 giá trị công ty, viết một câu nói rõ việc gì.
- Hiện ở Trang của tôi và nhóm chat chung. Mỗi người tối đa 3 lời khen một ngày để lời khen còn ý nghĩa.
- Không quy ra tiền, không xếp hạng ai được khen nhiều nhất.

### VH-02. Nhịp ngày hai phút
- Bắt đầu ca: chọn 1 đến 3 việc chính trong việc đã giao. Kết thúc ca: CRM tự ghi việc đã xong, người chỉ thêm "đang vướng gì".
- Chỗ vướng tự thành việc cho người gỡ được. Trưởng nhóm phải trả lời trong một ngày làm việc.
- Không dùng để chấm công, không tính thưởng.

### VH-03. Nói chuyện riêng hai tuần một lần
- Lịch 15 phút giữa quản lý và từng người. CRM soạn sẵn: việc xong, chỗ vướng, lời khen, điều đã hứa lần trước.
- Ghi chú chỉ hai người đọc được, Chủ hệ thống chỉ thấy có họp hay chưa.

### VH-04. Bài học từ sự cố
- Bốn ô: chuyện gì xảy ra, ảnh hưởng gì, vì sao quy trình để lọt, đổi gì để không lặp lại. Không có ô tên người gây lỗi.
- Bài học đã duyệt vào Kho tri thức. Sau 30 ngày CRM hỏi lại đã đổi chưa.

### VH-05. Hỏi thăm nhanh hằng tháng
- 3 câu, thang 1 đến 5, một ô góp ý. Không ghi tên và không lưu ai trả lời. Dưới 5 người trả lời thì không hiện kết quả, vì dễ đoán ra ai.
- Lãnh đạo phải đăng một việc sẽ đổi trong 7 ngày. Không làm được phần này thì đừng khảo sát.

### VH-06. Đón người mới 30 ngày
- Mốc ngày 1, 7, 14, 30. Có một người đi kèm, bài hướng dẫn CRM theo vị trí, việc nhỏ đầu tiên để thành công sớm.
- Ngày 30 người mới viết một điều nên sửa ở công ty.

### VH-07. Tôn trọng giờ nghỉ
- Tin gửi ngoài ca để im tới đầu ca sau, trừ tin đánh dấu Khẩn. Mỗi tháng quản lý xem ai hay làm ngoài giờ để chia lại việc.

**Không nên làm:** bảng xếp hạng người kém nhất, trừ điểm công khai, chụp màn hình, đếm số lần bấm chuột. Những thứ này làm người ta giấu lỗi và làm đẹp số.

**Đo văn hóa:** số chỗ vướng được gỡ trong một ngày, số bài học đã đổi quy trình, điểm hỏi thăm, tỷ lệ người mới còn làm sau 90 ngày.

## 5. Thứ tự

1. TL-00, TL-01, VH-01.
2. TL-02, NV-01, VH-02.
3. TL-03, TL-04, VH-03, VH-04.
4. TL-05, TL-06, TL-07, NV-02, NV-08.
5. TL-08 và các mục còn lại, khi NV-01 đã đúng ít nhất một tháng.

**Chủ dự án cần chốt trước:** nguồn giá vốn; ai được xem lãi; kênh gửi tin và trần phí; công thức thưởng; 4 đến 5 giá trị công ty.
