# Sao lưu mã hóa lên Google Drive công ty

> **Tạm hoãn (25/12/2026):** hỏi luật sư về việc lưu dữ liệu khách ở nước ngoài trước khi làm. Trong lúc chờ, dùng `HUONG-DAN-CHEP-VE-MAY.md`.

Mỗi đêm 1:45, VPS khóa bản sao lưu rồi gửi lên Drive. Bạn chỉ làm phần này một lần, khoảng 10 phút.

## Bước 1. Tạo ứng dụng Google (trên trình duyệt, đăng nhập tài khoản công ty)

1. Vào https://console.cloud.google.com, tạo dự án mới tên `CRM sao luu`.
2. Tìm **Google Drive API**, bấm **Enable** (Bật).
3. Vào **Google Auth Platform**, bấm **Get started**: đặt tên `CRM sao luu`, chọn email của bạn.
   - Audience: chọn **Internal** nếu có (tài khoản Google Workspace). Không có thì chọn **External**.
4. Nếu đã chọn External: vào **Audience**, bấm **Publish app**. Bỏ bước này thì quyền tự hết hạn sau 7 ngày và sao lưu sẽ dừng.
5. Vào **Clients**, bấm **Create client**, chọn loại **Desktop app**, bấm tạo rồi **Download JSON**. Để tệp ở thư mục Downloads.

Tên nút của Google có thể khác đôi chút.

## Bước 2. Chạy lệnh thiết lập

```powershell
python -X utf8 "C:\Users\ADMIN\Desktop\AGENT\crm-hai-phong\ban-cat\sao-luu\thiet-lap.py"
```

Lệnh sẽ hỏi lần lượt:
- Đặt mật khẩu cho khóa mở (ít nhất 12 ký tự). Bạn tự gõ, không gửi cho ai.
- Mở trình duyệt để chọn tài khoản công ty và bấm đồng ý. Ứng dụng chỉ thấy tệp do chính nó tạo, không đọc được tệp khác trong Drive.
- Cho xem địa chỉ email để bạn xác nhận, rồi gửi thử bản đầu tiên.

## Bước 3. Cất khóa

Chép thư mục `Documents\Khoa sao luu CRM` ra USB, cất mật khẩu ở nơi khác. **Mất khóa hoặc quên mật khẩu thì không ai mở được bản sao lưu.** Không để khóa trong cùng Drive với bản sao lưu.

## Giữ bao lâu

30 ngày gần nhất và bản đầu tiên của mỗi tháng trong 12 tháng. Bản cũ hơn vào thùng rác Drive. Ảnh chỉ gửi phần mới mỗi đêm và không tự bỏ.

Trong Drive có thể chuyển thư mục đi chỗ khác hoặc đổi tên, vẫn gửi bình thường. Đừng xóa nó.

## Khi cần mở lại một bản

Tải tệp `.cms` từ Drive về rồi chạy (thay đường dẫn cho đúng):

```powershell
powershell -ExecutionPolicy Bypass -File "C:\Users\ADMIN\Desktop\AGENT\crm-hai-phong\ban-cat\sao-luu\giai-ma.ps1" -Tep "C:\Users\ADMIN\Downloads\crm-….tgz.cms" -Khoa "C:\Users\ADMIN\Documents\Khoa sao luu CRM\khoa-mo.pfx"
```
