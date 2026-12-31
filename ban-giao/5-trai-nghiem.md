# Trải nghiệm trước khi thiết kế: Điều khiển đội

31/12/2026, nhánh trong `w-tu-giao`. Đi thử bằng Playwright, màn 390 và 1360, dữ liệu bịa, Claude giả. Không sửa mã, không chạy bộ kiểm.
Không có số đo người dùng thật. Kết luận là từ dùng thử và quan sát, không phải thói quen đo được.

## 1. Năm điểm nghẽn, nặng trước
1. **Máy hỏi mà không có chỗ trả lời (thử).** Điều phối ghi "lc hỏi: màu xanh hay cam?", bấm Xem việc ra hộp có 0 ô trả lời, nút chính lại là "Chuyển người khác". Câu này cũng không có ở Duyệt việc. Ảnh `hoi-390.png`.
2. **Giao xong mà màn Điều phối không có việc đó (thử).** Giao thật từ Duyệt việc, CRM báo "Đội đã nhận 1 việc", nhưng Điều phối không hiện vì nó chỉ vẽ theo nhánh và phiếu. Khớp với lời "không ai làm việc thật gì cả".
3. **Lệnh gõ ở Điều phối vẫn phải chép dán (thử).** Báo "Đã ghi YC-… cho qt. Mở phiên của qt để họ nhận". Không có ô ảnh. Máy còn tự gợi ý qt.
4. **Giao một việc phải bấm 5 lần, dễ giao nhầm cả hàng (thử).** Vừa thêm một việc, nút ghi "Giao 4 việc cho đội": gom luôn 3 việc khác.
5. **Mở màn ra không thấy ô ra lệnh (thử, 390).** Ô chữ ở điểm 1.820, tức sau hơn 2 màn; cả màn dài 3.912 điểm, 4,6 màn. Bốn thẻ cảnh báo chiếm trọn màn đầu.

## 2. Năm đường, đếm số lần bấm ở 390
Từ Tổng quan tới Điều phối: 3 bấm (Mở menu, cuộn xuống Phòng phát triển, bước Giao việc). Tới Duyệt việc: 4 bấm **(mã)**. Bảng dưới **chưa cộng** đoạn này. Gõ chữ không tính là bấm.

| Đường | Nay | Chép dán, chữ khó, chỗ nhầm | Mới |
|---|---|---|---|
| **1. Ra lệnh kèm ảnh**, qua Duyệt việc | 9: Thêm, ô tiêu đề, loại, ô ảnh, tấm ảnh, Thêm, chọn việc, Giao, xác nhận | Quên chọn loại thì không lưu được. Phải biết "Chờ đội nhận". Bỏ bước chọn việc thì giao cả hàng | **4**: ô chữ, nút ảnh, tấm ảnh, Gửi |
| 1b. Ra lệnh ở Điều phối | 3 trong CRM, rồi mở Claude, dán, gửi (ngoài CRM, đoán ít nhất 3) | **Một lần chép dán**, câu chép toàn lệnh máy. Không gửi được ảnh | như trên |
| **2. Duyệt rồi giao** một việc | 5: Duyệt, ngăn Chờ đội nhận, chọn việc, Giao, xác nhận | "Duyệt" xong chưa ai làm. Khóa giao, khóa đọc nằm lẫn cuối danh sách | **1**: "Duyệt và giao" |
| **3. Ai đang làm, việc tôi tới đâu** | 0 ở Điều phối nhưng thiếu việc giao từ CRM; muốn thấy phải sang Kế hoạch, Việc chờ làm, Đội đang làm: 3 | Hai màn hai số. "Chờ lượt", "Đã ghép", "đẩy lên", "token", "GitHub", "coder" | **0**, xem kỹ một việc: 1 |
| **4. Trả lời máy hỏi** | Câu ở Điều phối: **không làm được**. Câu có ở Duyệt việc: 1 (Đồng ý) hoặc 3 (Ý khác, ô chữ, Gửi) | Câu hỏi lẫn trong hàng chờ duyệt, có câu toàn chuyện byte, mã nhánh. "Chuyển người khác" dễ bấm nhầm | **1** đồng ý; **2** gõ ý khác (ô, Gửi) |
| **5. Đổi Trưởng, tắt tài khoản** | Chưa có chỗ nào | Gần nhất là ba vạch token: chạm một cái là ghi "sắp hết", không hỏi lại, hiện cảnh báo đỏ. Hộp chuyển việc chọn sẵn **qt** | đổi Trưởng **3** và mật khẩu; tắt **2** |

**Lỗi thấy thêm khi thử**
- Mất mạng 35 giây mà màn vẫn ghi "Trực tiếp" kèm chấm xanh. Câu "Mất kết nối" chỉ hiện chốc lát rồi bị đồng hồ mỗi giây ghi đè (`pl-dieu-phoi.js`, `setInterval` gọi `luc()`).
- Đang gõ lệnh mà sang màn khác rồi về thì mất chữ. Gửi lúc mất mạng thì chữ còn.
- Việc và ảnh lưu hai lần gọi: ảnh hỏng thì việc vẫn vào hàng, thành "Sửa cái này" không ảnh **(mã)**.

## 3. Hai chỗ khung phải bù, nếu không người dùng kẹt
1. **Thiếu đường gửi câu trả lời.** Mục 6 của khung không có việc `tra`. `yc_quyet` chỉ nhận câu ở Sổ trên máy chủ, mà Sổ đó chỉ đổi khi lên bản **(mã)**. Câu hỏi nằm trong nhánh thì người thấy mà không trả lời được. Cần: câu hỏi trong nhánh trả lời được ngay, phiên đọc được câu trả lời; phiên cũ đã nghỉ thì trả lời xong tự vào hàng giao tiếp.
2. **Bảng trạng thái chưa có chỗ cho "máy đang kiểm" và "kiểm hỏng".** Đề xuất không thêm trạng thái: vẫn là Đang làm, dòng phụ ghi "Máy đang thử lại phần vừa làm" hoặc "Thử thấy lỗi, đội đang sửa". Hỏng mà im quá 120 phút thì thành Đứng im.

Lệnh gõ nên nhận từ 2 chữ, hoặc chỉ có ảnh: chủ dự án hay gửi ảnh kèm câu rất ngắn, nay Điều phối đòi từ 5 chữ cái trở lên.

## 4. Chốt cho người thiết kế
**Màn đầu ở 390, không cuộn, theo thứ tự:** tên màn và giờ cập nhật; một dòng tóm "2 việc đang làm, 1 chờ bạn, 1 đứng im"; ô ra lệnh gọn (một dòng, nút ảnh, nút Gửi, chạm mới nở); thẻ Chờ bạn quyết đầu tiên.
Sáu bước của phòng thu thành một hàng, nay chiếm 98 điểm.

**Thứ tự khối:** 1 Ra lệnh. 2 Chờ bạn quyết: câu hỏi, bản chờ duyệt, Đứng im; hiện 3, còn lại bấm Xem thêm. 3 Việc của tôi: mỗi việc một dòng, việc đang chạy trước, Xong gập lại. 4 Đội: ba dòng tài khoản, Trưởng có nhãn. 5 Cài đặt và khóa: gập, chỉ tự mở khi hỏng. 6 Lịch sử: gập.
Bản 1360: cột trái 1, 2, 3; cột phải 4, 5, 6. Bỏ bảng sáu cột trên điện thoại và ba vạch token.

| Một chạm | Hỏi lại một câu | Nhập mật khẩu |
|---|---|---|
| Gửi lệnh, Duyệt và giao, Đồng ý đề xuất, Gửi ý khác, bật lại tài khoản đã có khóa, mở phiên, xem ảnh | Giao tiếp ("Phiên cũ có thể còn chạy. Giao tiếp có thể làm trùng"), Đóng việc, tắt tài khoản (kèm "chuyển N việc chưa bắt đầu cho ai"), giao cả hàng | Đổi Trưởng, tăng số phiên, dán, tạo, bỏ khóa, duyệt bản lên trang chính (nay đã đòi) |

- Bật tài khoản chưa có khóa: không cho bật, nút ghi "Dán khóa cho th".
- Gửi xong hiện ngay dòng việc ở khối 3 kèm ảnh nhỏ, có "Rút lại" khi chưa phiên nào nhận.
- Không hiện hộp xác nhận khi Gửi. Hết chỗ thì nói thẳng: "Đã nhận. Chờ lc xong việc YC-12."
- Ảnh lên đủ mới cho Gửi. Tấm nào hỏng thì có nút thử lại đúng tấm đó, chữ giữ nguyên.
- Nút giao nhiều việc phải nêu tên việc, không chỉ số lượng. Không gợi ý tài khoản đang tắt.

**Chữ cho từng trạng thái** (nhãn, câu phụ, bạn cần làm gì)

| Nhãn | Câu phụ | Bạn cần làm gì |
|---|---|---|
| Đang mở phiên | Đã gọi lc lúc 14:05, chờ nhận việc | Chưa cần làm gì. Quá 15 phút CRM sẽ báo |
| Đang làm | lc đang làm, tin mới 6 phút trước | Không cần làm gì |
| Đứng im | lc không có tin từ 12:10 | Mở phiên xem. Phiên dừng rồi thì bấm Giao tiếp |
| Chờ bạn quyết | lc hỏi: (nguyên câu hỏi, kèm đề xuất) | Bấm Đồng ý, hoặc gõ ý khác |
| Chờ ghép | Làm xong, thử đạt. Chờ Trưởng ghép vào bản chung | Không cần làm gì |
| Chờ lên | Đã nằm trong bản 7.5, người dùng chưa thấy | Bấm Duyệt, nhập mật khẩu, bản lên trang chính |
| Xong | Đã lên trang chính lúc 16:20 | Mở màn đó xem thử. Chưa đúng thì bấm Báo lại |

Hai trạng thái còn lại trong khung: "Chờ duyệt", bấm Duyệt và giao; "Sẵn sàng", ghi rõ đang chờ gì.
Không dùng: token, GitHub, nhánh, commit, đẩy, ghép vào main, coder, lượt, phiếu, "Chờ lượt". Mã lc, th luôn đi kèm "Tài khoản hai", "Tài khoản ba" ở khối Đội.

**Trống, mất mạng, lỗi**
- Chưa có việc: "Chưa có việc nào đang chạy. Gõ việc cần làm ở trên, đội nhận ngay." Khối Chờ bạn quyết trống thì ẩn hẳn, dòng tóm ghi "Không có gì chờ bạn".
- Có việc chờ mà không ai làm: "3 việc chờ, chưa ai làm vì lc hết lượt tới 18:00", kèm một nút gỡ. Không để danh sách im lặng.
- Mất mạng: dải vàng "Mất mạng. Số dưới đây là lúc 14:05", chấm xanh tắt, giữ nội dung cũ, chữ và ảnh đang soạn còn nguyên, có mạng tự nối. Không tự gửi lại lệnh.
- CRM không đọc được kho mã: "Chưa cập nhật được từ 14:05", không đổi việc sang Đứng im vì lỗi này.
- Chưa rõ đã mở phiên: "Chưa rõ lc đã nhận chưa. Đừng gửi lại", nút "Xem các phiên" và "Đã thấy phiên".
- Khóa hỏng: "lc không mở được phiên vì khóa hỏng", nút "Dán khóa mới", vào thẳng tài khoản đó. Lỗi 409: "Vừa có người đổi, đã tải lại", không mất chữ đang gõ.

## 5. Nghiệm thu, đo bằng Playwright
1. Ở 390x844 khi mới mở: ô ra lệnh và thẻ Chờ bạn quyết đầu tiên nằm trọn phía trên thanh dưới.
2. Ra lệnh kèm một ảnh: tối đa 4 bấm, 0 lần chép dán; ảnh hỏng thì không sinh việc thiếu ảnh.
3. Duyệt và giao một việc: 1 bấm, chỉ đúng việc đó đi, việc khác trong hàng không đổi.
4. Mọi câu Chờ bạn quyết trả lời được tại chỗ, đồng ý 1 bấm; phiên đọc được câu trả lời mà không phải chờ lên bản.
5. Giao từ cửa nào thì trong 5 giây việc cũng hiện ở khối Việc của tôi, cùng một nhãn ở mọi màn.
6. Mỗi trạng thái có đủ nhãn, giờ của tin cuối và câu "bạn cần làm gì"; thiếu bằng chứng thì không ghi Đang làm.
7. Ngắt mạng 10 giây: hiện Mất mạng và giữ nguyên tới khi có mạng, chữ đang gõ còn; sang màn khác rồi về chữ vẫn còn.
8. Tắt tài khoản, đổi Trưởng, Giao tiếp, Đóng: không việc nào chạy khi mới chạm một lần; qt đang tắt thì không xuất hiện ở gợi ý.
9. Ở 390: không tràn ngang, nút từ 44x44, chữ ô nhập từ 16; cả màn không quá 2,5 màn với 5 việc, ba tài khoản.
10. Quét chữ trên màn: không có từ nào ở danh sách không dùng, trừ khối khóa đang mở.

## 6. Chưa chắc
- Chưa thử: điện thoại thật, iPhone, bàn phím ảo che nút, dán ảnh từ bộ nhớ tạm, bấm duyệt bản ở Lịch sử Golive, phiên Claude thật, máy đọc màn hình. Chọn ảnh tính 2 bấm vì hộp chọn của điện thoại không mở được trong Playwright.
- Số bấm của đường mới là thiết kế đặt ra, chưa có màn để đo. Ngưỡng 2,5 màn và 5 giây là số tự đặt.
- Chưa có số đo chủ dự án hay vào cửa nào trước.
