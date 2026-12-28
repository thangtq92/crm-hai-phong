---
ten: Skill và soạn lệnh cho AI
hoi: Làm sao để việc lặp lại lần nào cũng làm đúng cách, và nhờ AI làm mà không phải giải thích lại từ đầu?
tom: Viết cách làm một loại việc thành skill để cả đội dùng lại. Khi cần nhờ AI, CRM ghép skill, hồ sơ dự án và hạng mục thành một lệnh, bạn chép rồi dán.
ai: quanly, truong_nhom, marketing
man: skill
tep: loi/crm/dv_skill.py, loi/crm/dv_lenh.py, loi/crm/dv_sk_mau.py, loi/crm/api_dv_skill.py, loi/web/js/dv-skill.js
tiep: ho-so-du-an, quan-tri-marketing, nguon-luc-don-vi-ngoai
---
Skill là cách làm một loại việc, viết ra để người khác làm theo được: dùng khi nào, cần đầu vào gì, làm mấy bước, kết quả phải ra sao, kiểm thế nào.

## Thư viện skill

:::hinh sk-ds Skill của dự án
them | [[Thêm]] | Chọn [[Lấy từ mẫu]] hoặc [[Viết mới]].
soan | [[Soạn lệnh]] | Ghép skill với hồ sơ dự án thành lệnh cho AI.
dung | [[Dùng ngay]] | Bao nhiêu lần kết quả dùng được luôn, không phải sửa.
sua | [[Cần sửa]] | Đã dùng từ {{loi/crm/dv_skill.py:IT_LAN}} lần mà dưới {{loi/crm/dv_skill.py:DAT}}% dùng được ngay.
:::

1. Bấm [[Thêm]], chọn [[Lấy từ mẫu]]. Skill mới luôn là nháp.
2. Sửa cho hợp dự án, dùng thử một lần trên việc thật, ghi kết quả.
3. Mở skill, bấm [[Bật dùng]] để cả đội dùng được. Người viết phải dùng thử rồi mới tự bật được, người khác thì bật được ngay.

Sửa cách làm của skill đang dùng thì thành bản mới: về nháp, số đo tính lại từ đầu.

## Soạn lệnh cho AI

:::hinh sk-soan Hộp soạn lệnh
hm | [[Cho hạng mục]] | Chọn hạng mục để AI biết phải đạt điều gì, xong khi nào.
vao | [[Đầu vào]] | Dán tài liệu, số liệu của lần này.
ho | Chỗ hở của lệnh | Thiếu mục tiêu, thiếu hạn, hồ sơ còn trống. Bấm vào để tới chỗ sửa.
chep | [[Chép lệnh]] | Chép rồi dán vào công cụ AI bạn đang dùng.
:::

CRM không tự gửi gì cho AI. Số tiền, số điện thoại và tên người phía khách được ẩn sẵn, nhưng vẫn nên đọc lại một lượt trước khi dán.

## Ghi kết quả sau khi dùng

Dùng xong, quay lại màn Skill và bấm [[Dùng ngay]], [[Phải sửa]] hoặc [[Bỏ]]. Chép lệnh mà chưa dùng tới thì bấm [[Chưa dùng]]. Có ghi thì mới biết skill nào tốt.

Skill bị báo [[Cần sửa]] thì xem lý do trước:

- **Sai sự thật về khách.** Sửa ở Hồ sơ dự án, không phải ở skill.
- **Sai cách làm.** Lúc đó mới sửa skill.

:::do
Việc nào làm từ ba lần trở lên đều có một skill đang dùng và có người giữ.
:::
