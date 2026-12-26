---
ten: Chăm khách chưa mua theo mốc
hoi: Khách hỏi rồi im lặng, làm sao không bị nguội?
tom: Khách đã tư vấn mà chưa mua được nhắc lại theo từng mốc ngày, mỗi mốc một lý do liên hệ khác nhau.
ai: sale, cskh, truong_nhom
man: viec, tien-trinh, khach
tep: loi/crm/rules.py, loi/crm/du_an.py, loi/crm/core.py, loi/web/js/viec.js, loi/web/js/tien-trinh.js, loi/web/js/khoi-dong.js, loi/web/js/quy-trinh.js
tiep: khach-khong-nghe-may, khach-bi-bo-quen
---
Phần lớn khách không mua ở lần nói chuyện đầu tiên. Người bán thường gọi thêm một lần rồi quên. CRM giữ nhịp thay bạn.

## Khách mới vào

1. Bấm [[Thêm khách]], nhập tên và số điện thoại. Số đã có thì CRM báo để khỏi tạo trùng.
2. Việc gọi lần đầu tự xuất hiện ở Việc hôm nay. Gọi càng sớm càng tốt.
3. Ghi kết quả. Khách còn quan tâm mà chưa mua thì chuyển sang [[Đang Follow]].

## Các mốc nhắc lại

Mốc tính từ ngày tư vấn đầu. Đây là bộ mốc mặc định, quản lý sửa được cho từng dự án.

| Ngày thứ | Việc cần làm | Vì sao |
|---|---|---|
| 1 | {{loi/crm/du_an.py:MAC_DINH[moc_follow][1]}} | Khách còn nhớ cuộc nói chuyện |
| 3 | {{loi/crm/du_an.py:MAC_DINH[moc_follow][3]}} | Lúc này khách hay so giá, hỏi người nhà |
| 7 | {{loi/crm/du_an.py:MAC_DINH[moc_follow][7]}} | Giữ liên lạc mà không ép mua |
| 15 | {{loi/crm/du_an.py:MAC_DINH[moc_follow][15]}} | Nhu cầu có thể đã đổi |
| 30 | {{loi/crm/du_an.py:MAC_DINH[moc_follow][30]}} | Lần cuối trước khi giãn nhịp |

:::vi-du
Chị Lan hỏi hôm mùng 1, nói để hỏi chồng. Bạn ghi lý do chưa mua là {{loi/crm/du_an.py:MAC_DINH[ly_do][7]}}. Mùng 2 CRM nhắc gửi thông tin qua Zalo. Mùng 4 nhắc gọi giải đáp, bạn mở hồ sơ thấy ngay lý do cũ nên hỏi đúng chuyện.
:::

## Ghi lý do chưa mua

Khi khách chưa mua, luôn chọn [[Lý do chưa mua]]. Một khách thì giúp bạn gọi lần sau đúng ý. Nhiều khách thì cho quản lý biết đang mất đơn vì giá, vì niềm tin hay vì cách tư vấn.

## Nhìn cả nhóm khách

Màn Tiến trình xếp khách thành các cột theo bước đang ở. Xếp theo [[Ở cột lâu nhất]] để thấy ai đang đứng yên. Đầu mỗi cột ghi số khách trễ hẹn, nên làm cột có nhiều khách trễ trước. Cột nào dồn khách là chỗ đội đang vướng.

:::quan-ly
Sửa mốc ở Cài đặt, mục Quy trình chăm lại. Mốc mới chỉ áp dụng cho lịch tạo từ lúc đó, việc đã giao giữ nguyên.
:::
