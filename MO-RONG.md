# Mở rộng để chịu triệu đơn mỗi ngày, hàng vạn khách thuê

Bản trình chủ dự án chọn, 31/12/2026. Chưa sửa lõi, chưa đổi dữ liệu, chưa thuê gì.
Đây là phần nối thêm của Kế hoạch tổng thể 6 đợt (YC-116 đến YC-121, màn Cấu trúc mã), không phải kế hoạch thứ hai.

## 1. Kết luận
- Đơn không phải chỗ gãy trước. Một dự án ghi được khoảng 200 đơn mỗi giây trên máy thử, trong khi 1 triệu đơn mỗi ngày trung bình là 11,6 đơn mỗi giây.
- **Hàng vạn khách nhỏ gãy trước, vì RAM.** Mỗi khách thuê đang chạy riêng 2 tiến trình, khoảng 87 MB kể cả lúc trống. 10.000 khách cần khoảng 870 GB RAM.
- **Một khách rất lớn gãy ở báo cáo và sao lưu trước, rồi mới tới ghi đơn.** Bàn điều hành mất 2,5 giây khi có 1 triệu đơn, tức mới một ngày dữ liệu của khách cỡ đó.
- Khuyên: làm Chặng 0 ngay, rồi **phương án A**. Phương án C chỉ dùng riêng cho khách nào chạm mốc. Phương án B để dành khi A tốn máy quá.

## 2. Hiện chạy thế nào
- Trung tâm nhận mọi yêu cầu rồi chuyển vào từng dự án. Mỗi dự án là một tiến trình, một tệp SQLite, mỗi lúc một người ghi, nhiều người đọc.
- Mỗi khách thuê là một bản CRM riêng: một Trung tâm và tối thiểu một dự án (gói mặc định cho 2). Tài khoản máy, thư mục, tên miền phụ đều riêng. Trần 400 MB RAM mỗi khách.
- Máy chủ chỉ nhận khách mới khi còn trống trên 300 MB, tính 180 MB cho mỗi khách thêm.

## 3. Số đo
Máy đo: máy cloud 4 nhân 2,6 GHz, 16 GB RAM, **không phải máy chủ thật**, có việc khác chạy cùng nên lệch vài phần mười là thường.
Dữ liệu bịa hoàn toàn, dự án An Cung. Đo qua HTTP thật: đăng nhập, quyền, luật bán, ghi xuống đĩa. Đo lại bằng `ban-cat/do-suc-chiu.py`.

| Một dự án | Trống | 100.000 đơn | 1 triệu đơn |
|---|---|---|---|
| Tạo đơn, 8 người bấm liên tục, mỗi đơn một khách mới | 213 đến 250 đơn/giây | 198 đến 217 | 195 đến 224 |
| 95% số đơn lưu xong trong | 38 đến 73 ms | 44 đến 46 ms | 40 đến 58 ms |
| Lật danh sách khách, 8 người | 606 đến 619 lượt đọc/giây | 233 | 56 lượt đọc/giây |
| Danh sách đơn sau khi có đơn mới | 5 đến 17 ms | 91 ms | 775 ms |
| Tìm khách theo số, theo tên | 1 đến 5 ms | 1 và 5 ms | 1 và 32 ms |
| Việc hôm nay | 2 đến 7 ms | 14 ms | 92 ms |
| Báo cáo | 4 đến 6 ms | 85 ms | 1,4 đến 1,5 giây |
| Bàn điều hành | 5 đến 9 ms | 149 ms | 2,5 đến 2,7 giây |
| Tệp dữ liệu | 1 MB | 89 MB | 902 MB |
| Mở lại bình thường | | 0,6 giây | 2,1 giây |
| Mở lại sau bản mới có đổi cách tính sổ | | 5,8 giây | 55 giây |
| Một lần sao lưu đủ | | 6 giây | 44 giây |

| Một khách thuê trống | Số đo |
|---|---|
| Tiến trình, tệp dữ liệu | 2 tiến trình, 27 tệp, 7 MB |
| RAM vừa mở | 87 đến 89 MB (Trung tâm 41, dự án 46) |
| RAM sau 4 phút không ai dùng | 77 MB |
| Tạo mới tới lúc dự án có đủ bảng | 1,2 đến 2,3 giây |
| Tạo đơn qua Trung tâm | 199 đến 285 đơn/giây, Trung tâm chỉ dùng 15 đến 19% một nhân |
| 300 kho dữ liệu riêng mở chung trong một tiến trình (thử riêng) | 1,2 MB mỗi kho, mở 5 ms |

Đọc số: ghi đơn dùng gần trọn một nhân máy, nên thêm nhân không làm một dự án ghi nhanh hơn. Trung tâm chưa phải chỗ nghẽn. Đọc danh sách ở 1 triệu đơn chậm đi khoảng 11 lần. Khách mở dự án thứ hai thì cộng thêm khoảng 46 MB.

## 4. Quy mục tiêu ra số
1 triệu đơn / 86.400 giây = 11,6 đơn mỗi giây trung bình.
**Giả định, chưa có số thật:** giờ cao điểm gấp 10 lần trung bình (116 đơn/giây), mỗi đơn có 4 lượt ghi trong đời nó (tạo, gửi, giao xong, thu tiền), mỗi lượt nặng như tạo đơn. Khi đó là 46 lượt ghi mỗi giây trung bình, 460 lúc cao điểm.

**Bài toán 1: một khách rất lớn, 1 triệu đơn mỗi ngày trong một dự án**

| Thứ tự gãy | Vì sao |
|---|---|
| 1. Bàn điều hành, báo cáo | 2,5 giây ở 1 triệu đơn, tăng gần thẳng theo số đơn. 30 ngày có thể quá 1 phút |
| 2. Lên bản mới | Dựng lại sổ 55 giây mỗi triệu đơn, trong lúc đó dự án không mở. 30 ngày: khoảng 27 phút |
| 3. Sao lưu | Chép cả tệp 2 giờ một lần. Khoảng 150 triệu đơn thì một lần chép đã gần 2 giờ. Tệp khoảng 27 GB mỗi tháng |
| 4. Ghi lúc cao điểm | Cần 460, có khoảng 200. Theo giả định trên, một dự án chịu chừng 400.000 đơn mỗi ngày |

Các số 30 ngày, 150 triệu đơn là nhân lên từ 1 triệu, chưa đo.

**Bài toán 2: hàng vạn khách nhỏ.** 10.000 khách chia nhau 1 triệu đơn là 100 đơn mỗi khách mỗi ngày: rất nhẹ với từng kho.

| Thứ tự gãy | Vì sao |
|---|---|
| 1. RAM | Máy 16 GB chừa 2 GB: khoảng 160 khách. Theo mức 180 MB đang đặt: khoảng 80 khách. 10.000 khách cần chừng 60 máy 16 GB |
| 2. Lên bản mới | Mở lại lần lượt từng khách, mỗi khách khoảng 6 giây: 10.000 khách mất gần 17 giờ |
| 3. Sao lưu hằng ngày | Lần lượt từng khách, hết giờ sau 2 giờ: mỗi khách chỉ được 0,7 giây |
| 4. Soát tình trạng 5 phút một lần | Đi hết từng khách, mỗi khách chỉ được 0,03 giây |

## 5. Chặng 0: làm ngay, không đổi hạ tầng
Nối vào 6 đợt đã có, không đổi thứ tự của 6 đợt.

**Đợt 1 còn thiếu gì.** Hai nhánh `viec/qt-luoi-an-toan`, `viec/th-luoi-ban-hang` đã vào main hết, không còn mã nằm ngoài.
- Bước "Chụp số đang chạy để đối chiếu" chưa làm. Đợt 5 cần nó.
- Đợt 1 trên màn Cấu trúc mã (tính lại ở main 8.1) còn 9 tệp hay phải sửa lỗi.
- Lần đo gần nhất có 536 trên 581 đường ghi được gọi thành công; sau đó đã viết bù nhưng chưa thấy ai đo lại tổng.
- Hai dòng sổ chưa đóng: bước giao cho th đã xong, bước Lên Golive chưa ghi giờ.

**Việc cho mở rộng, gắn vào đợt nào.** Mỗi việc một bản, chủ dự án duyệt rồi mới làm vì đụng lõi.

| Việc | Tệp chính | Gắn đợt | Xong khi |
|---|---|---|---|
| Khách thuê lên bản mới nhanh hơn: đừng nhớ 5 giây câu trả lời "chưa sẵn sàng" | `trung_tam/giam_sat.py`, hàm `khoe` | riêng, nhỏ nhất | Thời gian mở lại một khách từ 6 giây về dưới 3; câu trả lời "tốt" vẫn nhớ 5 giây |
| Khách không đổi dữ liệu thì khỏi sao lại, vẫn giữ đủ bản ngày và bản tuần | `loi/crm/sao_luu.py`, `ban-cat/khach/khach_crm.py` | 5 | Dữ liệu đứng yên: không chép lại. Đổi một dòng: chép. Khôi phục thử đạt |
| Bàn điều hành, báo cáo đọc từ số cộng sẵn theo ngày | `loi/crm/api_bao_cao.py`, `san_so.py` | 5 | 1 triệu đơn: dưới 0,5 giây, số khớp từng đồng với cách cũ |
| Đổi cách tính sổ thì dựng dần, không bắt chờ | `loi/crm/san_so.py` | 5 | 1 triệu đơn: mở dưới 5 giây, số trong lúc dựng không sai |
| Ghi số thật mỗi ngày: đơn/giây cao nhất, cỡ tệp, RAM mỗi khách | màn Sức khỏe | riêng | Có 14 ngày số thật để thay phần giả định ở mục 4 |

Thời gian: 5 bản. Theo luật đang có, mỗi bản lõi theo dõi một ngày, nên khoảng 1 đến 2 tuần, chưa kể 6 đợt. Quay lại: lùi bản như thường, dữ liệu gốc không đổi dạng.

## 6. Ba phương án sau Chặng 0
Cả ba đều giữ **mỗi khách một kho dữ liệu riêng**. Gộp mọi khách vào một kho bị loại: một câu hỏi quên lọc là lộ dữ liệu khách khác, và số đo cho thấy tách kho không phải thứ gây tốn (1,2 MB mỗi kho).

| | A. Ngủ khi vắng, chia nhiều máy | B. Nhiều khách chung tiến trình | C. Khách lớn dùng PostgreSQL riêng |
|---|---|---|---|
| Giải bài toán | Hàng vạn khách nhỏ | Hàng vạn khách nhỏ, ít máy hơn | Một khách rất lớn |
| Cách làm | Khách không ai dùng thì tắt, có người vào thì mở. Sổ chung ghi khách nào ở máy nào | Một tiến trình phục vụ nhiều khách, mỗi khách vẫn một tệp riêng | Khách chạm mốc được chuyển sang một kho PostgreSQL của riêng họ |
| Chịu được | Khoảng 160 khách **đang dùng cùng lúc** mỗi máy 16 GB. Giả định 10% dùng cùng lúc thì 1.600 khách mỗi máy | Theo RAM: 10.000 kho mở cùng lúc khoảng 12 GB. Chưa đo CPU | Chưa đo. Nhiều người ghi cùng lúc được, nhưng mã hiện giữ một khóa ghi chung nên phải sửa mới nhanh hơn |
| Cỡ máy cho 10.000 khách | 7 máy 16 GB và 1 máy dự phòng | 2 đến 3 máy 16 GB, kể cả dự phòng | Thêm 1 máy riêng cho mỗi khách lớn, cỡ chốt sau khi đo |
| Chi phí mỗi tháng | Chưa có giá | Chưa có giá | Chưa có giá |
| Thời gian (ước theo số bản, mỗi bản theo dõi một ngày) | 4 đến 6 bản, khoảng 2 tuần | Sau khi xong đợt 5. Thêm 8 đến 10 bản, ít nhất 1 tháng | Ít nhất 1 tháng |
| Phải đụng | Phần mở, tắt khách ở `ban-cat/khach`, `trung_tam/khach_thue.py`. Lõi gần như giữ nguyên | 103 chỗ dùng khóa ghi, kết nối chung; 58 tệp lõi đọc khai báo dự án như biến chung | 289 chỗ viết riêng cho SQLite; 293 tệp có câu lệnh dữ liệu phải soát lại |
| Rủi ro | Người vào đầu tiên chờ thêm vài giây. Việc chạy nền (nhắc việc, kéo đơn) phải có giờ tự thức | Lỗi một khách kéo theo khách chung tiến trình. Nhầm kho là lộ dữ liệu | Số tiền lệch khi chuyển. Phải nuôi hai loại kho |
| Quay lại | Tắt chế độ ngủ, khách chạy như nay. Chép kho về máy cũ | Tệp dữ liệu y nguyên, mở lại bản riêng cho khách đó | Giữ kho SQLite cũ, ghi song song 7 ngày rồi mới bỏ |

**Khuyên A** vì sửa ít nhất, giữ nguyên lớp ngăn từng khách đang có và lùi được theo từng khách. B rẻ máy hơn nhưng phải sửa khắp lõi khi 6 đợt chưa xong.

## 7. Các chặng và mốc để đi tiếp
Chưa chạm mốc thì chưa làm. Đọc mốc từ số thật, không theo cảm giác. Các mốc là mức đề xuất, đặt thấp hơn sức chịu đo được; chỉnh lại sau khi đo máy chủ thật.

| Chặng | Bắt đầu khi | Dữ liệu chuyển thế nào | Xong khi |
|---|---|---|---|
| 0. Làm ngay | Chủ dự án duyệt | Không chuyển | Đủ cột "Xong khi" ở mục 5, đo lại trên máy chủ thật |
| 1. Ngủ khi vắng (A) | Có 40 khách thuê, hoặc RAM máy chủ dùng trên 70% suốt 3 ngày | Không chuyển, chỉ tắt mở | 200 khách bịa trên máy thử 16 GB, 10% đang dùng: mở lại dưới 3 giây, việc nền không sót |
| 2. Nhiều máy (A) | Một máy có trên 100 khách đang dùng cùng lúc, hoặc sao lưu đêm quá 90 phút | Từng khách: khóa ghi, chép kho, so số dòng và tổng tiền, đổi tên miền, giữ bản cũ 14 ngày | Chuyển đi, chuyển về một khách thử, số khớp; mất một máy thì khôi phục được từ bản sao ở nơi khác |
| 3a. Khách lớn (C) | Một dự án trên 100.000 đơn mỗi ngày, hoặc cao điểm trên 60 lượt ghi/giây, hoặc tệp trên 10 GB | Chép, ghi song song 7 ngày, đối chiếu từng ngày rồi mới chuyển hẳn | Đo 460 lượt ghi/giây với 30 triệu đơn bịa, trọn bộ kiểm đạt trên cả hai loại kho |
| 3b. Chung tiến trình (B) | Trên 3.000 khách và đã xong đợt 5 | Không chuyển, tệp giữ nguyên | Phép thử cố ý hỏi sai khách bị chặn ở mọi đường; 1.000 kho chung một tiến trình |

## 8. Không làm lúc này
- Đổi hết sang PostgreSQL: khách nhỏ không cần, mà phải thử lại mọi màn có tiền.
- Viết lại bằng ngôn ngữ khác, tách thành nhiều dịch vụ nhỏ: số đo không cho thấy cần.
- Thuê thêm máy trước: chưa chạm mốc nào ở mục 7.

## 9. Chưa đo được
- Máy chủ thật: RAM trống, tốc độ đĩa, số đơn cao điểm thật. Phiên cloud không vào máy chủ.
- Trên 1 triệu đơn trong một dự án; đọc và ghi cùng lúc; nhiều chục khách cùng bận.
- PostgreSQL. Giá máy chủ.

## 10. CẦN DUYỆT
1. Chọn phương án sau Chặng 0: **A (khuyên)**, B, hoặc C.
2. Cho làm Chặng 0 ở mục 5, mỗi việc một bản. Các việc này đụng lõi và sao lưu.
3. Một tháng tới dự kiến bao nhiêu khách thuê, và có khách nào trên 100.000 đơn mỗi ngày không. Con số này quyết định chặng nào tới trước.
4. Khi tới chặng 2: chọn nhà cung cấp, mức tiền mỗi tháng. Lúc đó mới xin báo giá.
