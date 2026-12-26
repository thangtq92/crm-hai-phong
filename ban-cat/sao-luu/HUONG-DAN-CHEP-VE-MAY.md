# Chép bản sao lưu CRM về máy này

Bản sao được mã hóa ngay trên máy chủ rồi mới gửi về. Không đụng Google Drive, không sửa gì trên máy chủ.

## Bước 1. Chép về

```powershell
python -X utf8 "C:\Users\ADMIN\Desktop\AGENT\crm-hai-phong\ban-cat\sao-luu\chep-ve-may.py"
```

Lần đầu, lệnh hỏi bạn đặt mật khẩu cho khóa mở: ít nhất 12 ký tự, gõ hai lần, chữ không hiện ra. Bạn tự gõ, không gửi cho ai, kể cả trong chat. Các lần sau không hỏi nữa.

**Xong khi thấy** dòng "Đã chép crm-….tgz.cms, đối chiếu khớp".

## Bước 2. Mở thử

```powershell
python -X utf8 "C:\Users\ADMIN\Desktop\AGENT\crm-hai-phong\ban-cat\sao-luu\chep-ve-may.py" --mo-thu
```

Gõ lại mật khẩu ở bước 1. Lệnh mở bản mới nhất, kiểm tệp, đếm khách và đơn từng dự án, rồi xóa phần đã mở ra.

**Xong khi thấy** chữ "ĐẠT" và số khách, số đơn gần bằng số trong CRM. Chưa qua bước này thì chưa coi là có bản sao lưu.

## Bước 3. Cất khóa

Chép thư mục `Documents\Khoa sao luu CRM` ra USB. Ghi mật khẩu cất ở nơi khác với USB.

**Mất khóa hoặc quên mật khẩu thì không ai mở được bản sao lưu.** Máy này hỏng mà khóa chỉ nằm ở đây thì các bản trên ổ cứng ngoài cũng vô dụng.

## Tệp nằm ở đâu

| Thư mục | Có gì |
|---|---|
| `Documents\Sao luu CRM` | Các bản đã mã hóa: `crm-…` là dữ liệu, `anh-…` là ảnh. `so-ban.json` là sổ theo dõi |
| `Documents\Khoa sao luu CRM` | Khóa mở |

Muốn có thêm bản ở ổ cứng ngoài thì chép nguyên thư mục `Sao luu CRM` sang đó.

## Lưu ý

- Chạy lại bước 1 ít nhất mỗi tuần, và trước khi thay đổi lớn. Lệnh chưa tự chạy hằng đêm.
- Lệnh lấy bản máy chủ tạo lúc 1:30 sáng. Đơn nhập sau giờ đó chưa có trong bản sao.
- Thấy "CẢNH BÁO: bản mới nhất đã cũ" thì sao lưu hằng đêm có thể đang hỏng, cần xem ngay.
- Bản cũ không tự xóa. Đừng xóa tệp `anh-…`: mỗi tệp chỉ chứa ảnh mới của lần đó, phải đủ các tệp mới đủ ảnh.
- Lệnh báo lỗi thì bản cũ vẫn nguyên, chạy lại là được.

## Khi cần lấy lại dữ liệu thật

Thay tên tệp cho đúng, rồi gõ mật khẩu:

```powershell
powershell -ExecutionPolicy Bypass -File "C:\Users\ADMIN\Desktop\AGENT\crm-hai-phong\ban-cat\sao-luu\giai-ma.ps1" -Tep "C:\Users\ADMIN\Documents\Sao luu CRM\crm-….tgz.cms" -Khoa "C:\Users\ADMIN\Documents\Khoa sao luu CRM\khoa-mo.pfx"
```

Kết quả là tệp `.tgz` chứa tên và số điện thoại khách, **không còn mã hóa**. Dùng xong phải xóa, không gửi qua Slack hay Zalo. Đừng tự chép đè lên máy chủ: làm vậy sẽ mất khách và đơn mới nhập sau giờ sao lưu.
