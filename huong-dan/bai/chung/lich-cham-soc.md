---
ten: Xem và sắp lịch chăm khách
hoi: Tuần này ngày nào đông việc, có dời bớt được không?
tom: Lịch chăm sóc cho thấy ngay việc quá hạn, hôm nay và 7 ngày tới. Bấm một việc để gọi, nhắn, ghi xong hoặc dời ngày. Việc dồn nhiều thì dời một lượt, máy rải đều giúp.
ai: sale, cskh, truong_nhom
man: lich
tep: loi/web/js/lich.js, loi/web/js/lich-hop.js, loi/crm/api_lich.py, loi/crm/rules.py
tiep: quy-trinh-cham-lai, khach-mua-mot-lan
---
Việc hôm nay cho biết bây giờ làm gì. Lịch chăm sóc cho biết những ngày tới có kịp không, để bạn sắp trước khi việc dồn lại.

## Đọc lịch

:::hinh ban-lich Nhìn ô Quá hạn trước, rồi tới ngày đông
qua | [[Quá hạn]] | Bấm để gom mọi việc đã trễ vào một danh sách. Xử lý chỗ này trước. Bấm lần nữa để quay lại. Hai ô bên cạnh mở việc hôm nay và 7 ngày tới.
them | [[Thêm việc]] | Tự đặt một việc cho khách, như hẹn gọi sau Tết.
loai | Loại việc | Lọc theo từng loại. Mỗi loại một màu, vạch màu trong ô ngày càng dài là loại đó càng nhiều việc.
ngay | Ô ngày | Số bên phải là số việc. Ô đỏ là ngày đã qua mà còn việc chưa làm.
kieu | [[Ngày]], [[Tuần]], [[Tháng]] | Xem gần để làm, xem xa để sắp. Máy nhớ kiểu bạn chọn lần trước.
moc | [[Lịch tự đặt theo mốc nào?]] | Xem vì sao CRM đặt việc vào ngày đó.
:::

Kiểu Tuần bày sẵn tên khách của từng ngày. Ngày đông thì bấm vào ngày để xem đủ.

## Xử lý một việc

Bấm vào việc, một hộp nhỏ hiện ra với đủ thứ cần dùng:

- [[Gọi]] và [[Nhắn]] khách. Có lời nhắn mẫu của mốc đó thì chép được luôn.
- [[Xong]] để ghi kết quả. Ghi xong thì CRM tự đặt việc tiếp theo.
- Dời sang ngày khác, mở hồ sơ, hoặc bỏ việc.

## Dời một việc

1. Bấm vào việc, chọn [[Ngày mai]], [[3 ngày nữa]] hoặc [[1 tuần nữa]]. Dưới mỗi nút có số việc ngày đó đang có, chọn ngày còn thưa.
2. Muốn chọn ngày khác hoặc đổi giờ thì bấm [[Ngày khác]].
3. Trên máy tính có thể kéo việc thả sang ngày mới. Giờ hẹn cũ được giữ nguyên. Không thả được vào ngày đã qua.

:::luu-y
Việc bị dời từ 2 lần trở lên sẽ ghi rõ đã dời mấy lần. Khách bị dời mãi thường là khách bạn đang ngại gọi. Gọi một cuộc cho rõ, hoặc ghi kết quả để dừng.
:::

## Dời nhiều việc một lúc

1. Mở một ngày, hoặc mở ô [[Quá hạn]], rồi bấm [[Chọn nhiều]].
2. Đánh dấu từng việc, hoặc chọn cả danh sách. Mỗi lượt tối đa {{loi/crm/api_lich.py:TOI_DA}} việc.
3. Bấm [[Dời ngày]], chọn [[Cùng một ngày]] hoặc [[Rải đều nhiều ngày]]. Hộp cho xem trước mỗi ngày sẽ có bao nhiêu việc.

Việc quá hạn dồn nhiều thì bấm thẳng [[Rải đều]]. Máy xếp việc trễ lâu nhất làm trước, ngày nào đang đông thì nhận ít hơn, và không xếp vào Chủ nhật nếu bạn để dấu chọn đó.

## Thêm việc cho khách

Bấm [[Thêm việc]], tìm khách, ghi việc cần làm rồi chọn ngày. Giờ hẹn không bắt buộc. Đến ngày, việc tự hiện ở Việc hôm nay.

:::vi-du
Chị Lan nói ra Tết mới mua. Bạn thêm việc "Gọi lại, chị hẹn ra Tết" vào mùng 10. Không cần ghi sổ, đúng ngày CRM nhắc.
:::

## Trên điện thoại

:::hinh ban-lich-dt Điện thoại mở sẵn lịch theo ngày
qua | [[Quá hạn]] | Số việc đã trễ. Bấm để mở danh sách.
ngay | Chọn ngày | Chạm vào ngày nào thì danh sách bên dưới đổi theo.
ds | Danh sách việc | Chạm nút điện thoại để gọi, chạm vào việc để nhắn, ghi xong hoặc dời.
tuan | Chuyển ngày | Bấm mũi tên ở chân màn, hoặc vuốt ngang.
:::

:::do
- Ô Quá hạn về 0 vào cuối ngày.
- Không có ngày nào đông gấp đôi các ngày khác.
:::
