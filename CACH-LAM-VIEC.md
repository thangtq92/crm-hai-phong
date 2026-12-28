# Cách làm việc: mỗi phiên độc lập, không chờ nhau

Chủ dự án yêu cầu ngày 26/12/2026. Áp dụng cho mọi phiên sửa mã trong `crm-hai-phong`.

1. **Mở việc riêng.** Đứng ở `crm-hai-phong`, chạy `python -X utf8 -B ban-cat/viec.py moi <ten-viec>`. Sửa và commit trong `AGENT\crm-viec\<ten-viec>`. Không sửa thẳng trong `crm-hai-phong`: thư mục đó chỉ giữ bản chính.
2. **Xong thì tự gộp.** Trong thư mục việc, chạy `python -X utf8 -B ban-cat/viec.py gop`. Lệnh lấy bản chính mới nhất, chạy đủ bài kiểm, đạt mới gộp và đẩy GitHub. Trùng chỗ sửa thì lệnh dừng và nêu tên tệp: ghép tay trong thư mục việc rồi gọi lại. Phần làm dở thì đừng gộp.
3. **Được duyệt thì tự đẩy.** Chạy `viec.py xem` để biết những gì sẽ lên, nói cho người dùng nghe, chờ họ đồng ý, rồi chạy `viec.py len <mã 8 ký tự> --so ... --tom ... --ghi ... --duyet "nguyên văn"`. Bản chính đổi sau lúc duyệt thì lệnh dừng: xem và hỏi lại.
   **Một lệnh cho cả gộp lẫn đẩy** (gõ trong PowerShell, đứng ở gốc kho). Hai lệnh `gop`, `len` ở trên vẫn dùng được.
   - Chạy thử: `.\len.cmd <ten-viec> [<ten-viec> ...] --thu`. Ghép và kiểm ở thư mục tạm, in kế hoạch, không đụng bản chính và máy chủ.
   - Chạy thật: `.\len.cmd <ten-viec> --so 3.74 --tom "..." --ghi ghi-chu.md --duyet "nguyên văn"`. Không nêu tên việc thì đưa bản chính hiện có lên.
   - Dừng giữa chừng: sửa xong gọi `.\len.cmd --tiep`. Bài nào mà mọi tệp nó đọc còn nguyên thì không chạy lại.
   - Thấy "ĐÃ LÊN, bước cuối có cảnh báo": bản mới đang chạy rồi, đừng lên lại. Chỉ còn sao lưu sau khi lên hoặc mở lại khách thuê bị hỏng, làm theo lệnh ghi trong dòng cảnh báo. Lệnh `viec.py len` cũng báo như vậy: nó hỏi mã bản thật trên máy chủ chứ không đoán theo mã thoát.
   - Quay lại bản trước: `.\len.cmd --quay-lai` chỉ in việc sẽ làm, thêm `--that --duyet "..."` mới đổi. Dữ liệu không lùi.
   - Nhật ký từng lần ở `ban-cat/nhat-ky/`, giữ 30 lần. Đừng nối ống `| tail` sau lệnh: ống nuốt mất mã thoát.
   - Không có cờ bỏ qua bài kiểm. Không gửi riêng phần đã đổi: gói đủ chỉ tốn thêm khoảng 9 giây (tính với đường truyền 20 Mbit/s).
4. **Không cần nhắn nhau để xin lượt.** Hai phiên gộp, kiểm hay đẩy cùng lúc thì khóa tự xếp lượt. Chỉ nhắn khi trùng chỗ sửa mà không rõ nên giữ bên nào.

**Không bao giờ:** `push --force`, `reset --hard`, `stash`, đổi nhánh trong `crm-hai-phong`; đưa dữ liệu khách, mật khẩu, khóa, tệp Excel vào kho; chạy thẳng `len.sh` (lệnh `len` mới kiểm được bản đang chạy có bị mất phần nào không).

`du_an.json`, `kich_ban.json` không nằm trong gói vì quản trị sửa ngay trên máy chủ. Có đổi hai tệp này thì viết tệp sửa và thêm `--cau-hinh`.

**Lần đẩy đầu theo cách này:** máy chủ chưa ghi mã bản. Phải so gói đang chạy với bản chính, chắc chắn bản chính có đủ, rồi thêm `--lan-dau`.

**Tài liệu hướng dẫn đi cùng phần mềm.** Đổi màn, nút, con số hay cách tính thì chạy `python -X utf8 -B huong-dan/dung.py soat`, sửa các bài được nhắc rồi commit cùng đợt. Cách viết: `huong-dan/DOC.md`. Lệnh `xem` và `len` cũng tự nhắc.
