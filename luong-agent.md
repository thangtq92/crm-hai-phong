# Luồng agent: chữ cần chép vào tệp chung

## trung_tam/DOC.md
- Dòng nhóm chat của đội AI: `CHAT.tai_khoan(d)` chỉ trả 15 agent Phòng Công nghệ (trước là 13).
- Thêm: đội có 58 agent: Công nghệ 15, Marketing 14, Media 16, Quảng cáo 13. `doi_lap_trinh.VAN_HANH` là hai vai trông bản đang chạy (`so-cuu`, `canh-han-muc`), không vào đội viết mã của việc cỡ lớn.
- Thêm: `nv_ai_phong.vao_them(doi)`: nhóm đã lập mà đội có vai mới thì vai đó vào nhóm, chào một lần. Ai từng ở nhóm, kể cả đã bị mời ra, thì không đưa vào lại.

## BAN-TIEP.md, mục Cập nhật
- Đội AI thêm bốn người: Tiếp nhận khách, Soạn tin trả lời khách, Sơ cứu sự cố khách thuê, Canh hạn mức AI. Soạn tin chỉ viết sẵn, người bấm mới gửi. [màn: van-phong-ai, phong-marketing, phong-lap-trinh; dự án: trung-tam]
- Mô tả việc của các agent đang có được viết rõ hơn: nhận gì, trả gì, không làm gì. [màn: phong-lap-trinh, phong-marketing, phong-media, phong-quang-cao; dự án: trung-tam]
- Các dòng ghi 54 đã đổi thành 58 (xem mục cuối).

## Sổ yêu cầu, trường agent
Người làm: `lap-trinh-man`. Bài học: khung `May` của bài kiểm tự chọn cổng trống, kịch bản mở trình duyệt phải đọc `m.cong`, viết cứng số cổng là không vào được.
Vì sao đặt phòng như vậy: Tiếp nhận và Soạn tin làm với khách nên về Marketing, bước 5 đón khách, cạnh Chăm khách. Sơ cứu và Canh hạn mức trông phần mềm đang chạy nên về Công nghệ, bước 5. Không lập phòng mới, không dựng lại hình 3D.

## Sau khi ghép a2ff27a8
- `pl_hang.KHONG_LAM` thêm `so-cuu`, `canh-han-muc`: hai vai trông bản đang chạy, không viết bài nên không đo phần trăm chất lượng.
- `mkt-tiep-nhan`, `mkt-soan-tin` có làm ra bài nhưng Sổ yêu cầu chỉ ghi việc của đội Công nghệ, nên không nằm trong bảng đo này.
- Canh hạn mức AI ngồi phòng Đưa lên (sàn 3D Phòng Công nghệ), vì ở phòng Ban dự án thẻ tên bị mặt người bên cạnh che.
- Chưa chạy `huong-dan/dung.py` ghi mốc soát, vì `huong-dan/soat*` là tệp chung. Ba bài cần ghi mốc: nhin-ca-cong-ty, phong-marketing-va-media, suc-khoe-he-thong, đã đọc lại và sửa chữ.

## Sau khi ghép 12.8
- BAN-TIEP.md đã đổi 54 thành 58 ở bốn dòng, không cần sửa nữa.
- Lỗi 400 ghi trước đó là do kịch bản thử gửi 1 luồng, luật đòi 2 hoặc 3; không phải lỗi mã. Gói chưa có vai thì Trợ lý nay nói rõ thiếu ai và phải Nhập gói.
- `trung_tam/ho-so-san-pham/bo-sung-2027-01-02.md` dòng 31 còn ghi "Giữ 54 agent": đặc tả, chờ chủ dự án sửa.
