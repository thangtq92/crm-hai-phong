# Sao lưu mã hóa lên Google Drive

Làm ngay trên CRM: **Quản trị > Cài đặt hệ thống > Sao lưu**. Chỉ tài khoản Chủ hệ thống thấy màn này.

1. Bấm **Nối Google Drive** và làm theo năm bước trong hộp hiện ra. Chỉ làm một lần, khoảng 10 phút. Nhớ bấm **Publish app** ở Google, không thì cứ 7 ngày phải nối lại.
2. Bấm **Tạo khóa**, đặt mật khẩu ít nhất 12 ký tự. Tệp `khoa-mo-sao-luu-….pfx` tải về một lần duy nhất. Cất tệp ở USB hoặc máy công ty, cất mật khẩu ở nơi khác. **Mất tệp hoặc quên mật khẩu thì không ai mở được bản sao lưu.**
3. Bấm **Sao lưu ngay** để gửi bản đầu tiên. Từ đó CRM tự gửi mỗi đêm.

CRM chỉ thấy tệp do chính nó tạo trong Drive. Có thể đổi tên hoặc chuyển thư mục đi chỗ khác, đừng xóa nó.

## Giữ bao lâu

- Trên Drive: số ngày chọn ở màn Sao lưu (mặc định 30), thêm bản đầu mỗi tháng trong 12 tháng. Bản cũ hơn vào thùng rác Drive. Ảnh và gói `ban-cu-…` không tự bỏ.
- Trên máy chủ: số ngày chọn ở màn Sao lưu (mặc định 7). Chỉ bỏ bản đã có trên Drive, và chỉ khi lần gửi gần nhất dưới 3 ngày. Bản mới nhất luôn còn và mở được ngay.
- Chưa nối Drive: chỉ nén lại, không xóa thêm.

## Khi cần mở lại một bản

Tải tệp `.cms` từ Drive về rồi chạy (thay đường dẫn cho đúng). Máy sẽ hỏi mật khẩu của khóa:

```powershell
powershell -ExecutionPolicy Bypass -File "C:\Users\ADMIN\Desktop\AGENT\crm-hai-phong\ban-cat\sao-luu\giai-ma.ps1" -Tep "C:\Users\ADMIN\Downloads\crm-….tgz.cms" -Khoa "C:\Users\ADMIN\Documents\khoa-mo-sao-luu-….pfx"
```

Trong gói `crm-…tgz` mỗi dự án là một tệp `.db`. Đưa dữ liệu cũ vào lại hệ thống là việc của người phụ trách phần mềm (`loi/khoi_phuc.py`), chưa có nút trên màn.

Đưa `crm.db` cũ của Trung tâm vào lại thì lúc mở máy CRM tự nhận ra và đặt lại mốc: việc giao nhân sự AI đã duyệt từ trước không tự chạy lại, người duyệt bấm **Mở ở dự án** từng việc. Đừng chép tệp `yc-tro-ly-dau.json` từ nơi khác sang, cũng đừng xóa tệp đang có.

Lúc đó CRM cũng tắt **Duyệt xong tự giao đội** và báo chuông cho người giao việc, vì dữ liệu cũ không nhớ những việc đã giao sau lúc sao lưu. Trước khi bật lại:

1. Mở claude.ai/code, xem các phiên mở sau lúc sao lưu đang làm hay đã làm việc nào.
2. Vào **Sổ yêu cầu > Duyệt việc > Chờ đội nhận**, đưa các việc đó ra khỏi hàng (**Lưu tạm** hoặc **Loại trừ**). Còn để trong hàng thì bật lại là CRM giao lần hai.
3. Bấm **Bật**, nhập mật khẩu.

Khởi động lại máy hay lên bản mới thì công tắc giữ nguyên.

Chép bản mã hóa về máy này thay cho Drive: xem `HUONG-DAN-CHEP-VE-MAY.md`.
