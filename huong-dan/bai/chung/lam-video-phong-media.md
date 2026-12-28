---
ten: Làm video ở Phòng Media
hoi: Thấy video của người khác hay mà không biết bắt đầu từ đâu để làm cho mình?
tom: Đưa mẫu hoặc ý tưởng vào, CRM gợi ý dạng video hợp ngành, dựng khung kịch bản, chấm lỗi, lập kế hoạch rồi đưa vào hàng đợi cho người dựng.
ai: quanly, truong_nhom, marketing
man: phong-media
tep: loi/crm/media.py, loi/crm/media_mau.py, loi/crm/media_bai.py, loi/crm/media_kb.py, loi/crm/media_ke.py, loi/crm/media_viec.py, loi/crm/api_media.py, loi/web/js/media.js, loi/web/js/media-them.js, loi/web/js/media-xem.js
tiep: ke-hoach-noi-dung
---
Một video đi qua bốn chặng: đề bài, kịch bản, duyệt kịch bản, làm video. Màn này cho biết mỗi video đang ở chặng nào, ai giữ, có trễ ngày đăng không.

Chưa có video nào thì người có quyền duyệt bấm [[Xem thử với dữ liệu mẫu]] để xem trước cách làm. Xem xong bấm [[Xóa dữ liệu mẫu]].

## Ghi đề bài

1. Thêm video, dán link hoặc lời của mẫu tham khảo. Không có mẫu thì bỏ qua, hoặc chọn ở mục [[Hoặc chọn mẫu đã có]].
2. Ghi video nói với ai, họ đang vướng gì, xem xong muốn họ làm gì.
3. Tích mục [[Đang có sẵn gì]]: ảnh thật, người thật, màn hình phần mềm. Phần này quyết định cách dựng nào làm được.

CRM không tự mở link và không tải video của người khác. Mẫu dùng để học cách dẫn dắt, không chép lời hay hình.

## Viết và chấm kịch bản

Bấm [[Dựng khung kịch bản]], CRM chia cảnh theo dạng video đã chọn và điền sẵn lời từ đề bài. Đây là khung, chưa phải bản hoàn chỉnh.

- Sửa lời từng cảnh rồi bấm [[Lưu và chấm lại]]. CRM chỉ ra cảnh nói quá nhanh, chữ quá dài, câu không được phép nói.
- Muốn nhờ Claude viết thì chép lệnh, dán vào Claude, rồi quay lại bấm [[Dán kết quả từ Claude]].
- Bấm [[Thêm bản mở đầu khác]] để thử nhiều cách mở đầu cho cùng một video.

:::quan-ly
Điểm kịch bản đo cách viết, không hứa video sẽ nhiều người xem. Hãy so với kết quả thật sau khi đăng.
:::

## Duyệt rồi đưa đi dựng

1. Bấm [[Gửi duyệt kịch bản]]. Người viết không tự duyệt bản của mình, trừ Quản lý.
2. Duyệt xong, bấm [[Đưa vào hàng đợi]] và chọn cách dựng.
3. Cách ghi [[Tốn tiền, phải duyệt chi]] thì dừng ở [[Chờ duyệt chi]] tới khi có người duyệt mức chi.
4. Người dựng chép lệnh ở mục hàng đợi, dán vào Claude trên máy của mình.

:::do
Tuần này có ít nhất một video qua đủ bốn chặng, đúng ngày đăng đã đặt.
:::
