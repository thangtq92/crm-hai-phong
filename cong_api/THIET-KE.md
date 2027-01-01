# Cổng API cho đối tác

Chương trình riêng, viết bằng FastAPI. `loi/` và `trung_tam/` vẫn là Python thư viện chuẩn, không nạp FastAPI. Cổng hỏng hay tắt thì CRM không bị ảnh hưởng. **Mặc định tắt**, chỉ nghe ở 127.0.0.1.

## 1. Đối tác dùng để làm gì
Trang bán hàng, đại lý, đơn vị quảng cáo gửi khách họ kiếm được vào đúng một dự án bán hàng, rồi xem khách đó đã tới đâu. Ngoài hai việc này v1 không làm gì. Không có đường đọc danh sách khách, tên, số điện thoại, tiền hay người phụ trách.

## 2. Đường gọi v1
| Đường | Vào | Ra |
|---|---|---|
| `GET /v1/song` | không cần khóa | `{"ok": true}`: cổng còn sống. Không nói gì về CRM |
| `POST /v1/khach` | `Authorization: Bearer hpd_…`, `Idempotency-Key`, JSON `{ten, sdt, dong_y: true, nhu_cau?, chien_dich?}` | 201 `{"ma", "trang_thai": "da_nhan"}`, gửi lại thì 200 với đúng `ma` cũ |
| `POST /v1/webhook/khach` | như trên, thay khóa bằng chữ ký, xem mục 3 | như trên |
| `GET /v1/khach/{ma}` | khóa | `{"ma", "trang_thai", "don"}` |

- `dong_y` phải là `true`: khách đã đồng ý để được liên hệ. Trường lạ, ví dụ `du_an`, thì từ chối 422.
- `trang_thai`: `da_nhan`; `da_mua` (khách do đối tác này đưa vào đã có đơn); `dang_gui` (CRM chưa trả lời, gửi lại cùng mã); `du_lieu_sai` (sửa rồi gửi lại); `het_theo_doi` (quá 90 ngày, tính như nhau cho mọi khách).
- `don`: `null` cho tới khi có đơn, sau đó là số đơn bán tạo trong 90 ngày kể từ lúc gửi, `{cho_giao, dang_giao, thanh_cong, huy, hoan}`. Không có tiền.
- **Không dò được ai là khách.** Khách mới chưa mua, số đã có trong CRM, số đã từ chối liên hệ, khách đã xóa: câu trả lời lúc gửi và lúc xem giống hệt nhau. Lượt có khóa đúng chỉ trả lời ở mốc nửa giây để không đo giờ mà đoán; CRM chậm quá nửa giây thì che kém đi. Lý do thật chỉ nằm ở kho của cổng, xem bằng `ds`. Đổi lại, đối tác không thấy khách đang được gọi hay không.
- Lỗi luôn là `{"loi": "..."}`: 401 khóa, 404 không có, 409 mã chống trùng đã dùng cho nội dung khác, 413 thân quá 10 KB, 422 dữ liệu sai, 429 quá lượt (có `Retry-After`), 503 CRM chưa trả lời.

## 3. Xác thực, cấp và thu khóa
- Khóa `hpd_<mã khóa>_<43 ký tự ngẫu nhiên>`. Kho của cổng chỉ giữ SHA-256, so bằng `compare_digest`. Khóa hiện đúng một lần lúc cấp. Khóa ngẫu nhiên 256 bit nên không cần băm chậm như mật khẩu.
- Mọi lượt đều đọc lại kho: thu khóa hay tắt đối tác là có hiệu lực ngay, không phải mở lại cổng.
- Đổi khóa không đứt việc: cấp khóa mới, khóa cũ sống thêm số giờ mình chọn.
- Webhook là chiều đối tác gửi vào, tắt sẵn với từng đối tác. `X-Doi-Tac: <mã>`, `X-Thoi-Gian: <giây unix>`, `X-Chu-Ky: v1=<hex>`, chữ ký là HMAC-SHA256 của `<giây>.<Idempotency-Key>.<thân nguyên gốc>`. Lệch giờ quá 300 giây thì từ chối. Gửi lại trong 300 giây thì mã chống trùng chặn.
- Mã bí mật webhook không nằm trong kho: tính từ `HP_CONG_API_WEBHOOK` cùng mã đối tác và số lần đổi.
- v1 không gọi ra máy của đối tác. Muốn báo ngược trạng thái thì phải xét riêng: đó là mở chiều gọi ra ngoài.

Lệnh trên máy chủ, không có đường quản trị qua mạng:
`python -m cong_api.quan_ly them --ten "Đại lý A" --du-an <mã>`, `khoa-moi <đối tác> [--giu-cu-gio 24]`, `thu-hoi <mã khóa>`, `tat|bat <đối tác>`, `webhook <đối tác>`, `webhook-tat <đối tác>`, `ds`.

## 4. Cách ly
- Mỗi đối tác gắn cứng một dự án trong kho của cổng. Không đường nào nhận mã dự án từ đối tác.
- `GET /v1/khach/{ma}` chỉ tìm trong lượt gửi của chính đối tác đó. Mã của đối tác khác và mã bịa cùng ra 404.
- Công ty thuê có máy, dữ liệu, khóa riêng. Bản khách thuê (`HP_KHACH`) không mở cửa này. Khi bán tính năng này thì mỗi công ty một tiến trình cổng, một kho, một khóa nối, không dùng chung.

## 5. Đường vào CRM
Khóa ký của `/noi-bo` do Trung tâm sinh ngẫu nhiên mỗi lần mở dự án, chỉ nằm trong bộ nhớ, nên chương trình khác không ký thẳng được, và cũng không nên. `/nhan/<form>` có sẵn thì không trả mã để xem tình trạng, và đếm lượt theo địa chỉ mạng nên mọi đối tác sẽ chung một trần. Vì vậy thêm một cửa mỏng ở Trung tâm:

`đối tác → cổng (FastAPI) → POST /tt/cong-api/* ở Trung tâm → /noi-bo/khach-web/doi-tac của dự án (gọi vào đúng hàm nhận khách landing đang dùng)`

- `trung_tam/cua_cong_api.py`: không có `HP_CONG_API_KHOA` thì cửa như không tồn tại (404). Chỉ nhận từ chính máy này, không qua máy chủ web, có chữ ký HMAC trên giờ, đường dẫn và thân, hạn 60 giây.
- Khách vào CRM như khách landing: nguồn Landing, chưa giao ai, có việc Gọi lần đầu. Dòng lịch sử ghi "Trang: Đối tác <tên>". Số đã có thì chỉ thêm ghi chú, không sửa hồ sơ.
- Tình trạng đọc qua `GET /noi-bo/khach-web/doi-tac`, chỉ với mã bắt đầu bằng `dt:`.
- Cổng không mở tệp dữ liệu nào của CRM.

**Chưa nối được với CRM đang chạy.** Cửa trên là đề xuất, nằm ở `cong_api/de-xuat-cua-crm.patch`, chưa áp vào kho vì đụng `loi/`, `trung_tam/`: **cần chủ dự án duyệt riêng**. Duyệt thì chạy `git apply cong_api/de-xuat-cua-crm.patch`. Trước đó cổng trả 503 khi gửi khách và lệnh `them` từ chối khai đối tác. Bài kiểm áp bản vá vào bản chép tạm của CRM rồi thử thật trên đó.

## 6. Chống trùng
`Idempotency-Key` bắt buộc, 8 tới 64 ký tự, riêng từng đối tác. Lần đầu ghi kho một mã ngẫu nhiên rồi mới gọi CRM; mã đó là `ma_gui` mà dự án đã chống trùng sẵn. Mất mạng giữa chừng, gửi lại hay gửi hai lượt cùng lúc đều ra một khách. Cùng mã mà khác nội dung: 409. Dữ liệu sai thì sửa rồi gửi lại được cùng mã. Khóa dùng để so nội dung là khóa riêng trong kho, nên đổi khóa nối hay khóa đối tác không làm lượt gửi lại cũ bị 409. Không giữ khóa kho trong lúc chờ mạng.

## 7. Giới hạn
Mặc định mỗi đối tác 60 lượt mỗi phút (đếm trong bộ nhớ, tính mọi khóa của đối tác) và 500 lượt khách mỗi ngày (đếm trong kho, gửi lại sau khi bị từ chối cũng tính). Sai khóa quá 20 lần mỗi phút từ một địa chỉ thì 429; khóa đúng không bị vạ lây. Thân tối đa 10 KB, phải gửi xong trong 10 giây. Chỉ chạy một tiến trình con, chạy nhiều thì trần theo phút bị nhân lên.

## 8. Nhật ký
Bảng `nhat_ky` trong kho của cổng: lúc, đối tác, việc, mã trả lời, mã lượt, mili giây. Không có tên, số điện thoại, nội dung, khóa. Giữ 90 ngày. Lỗi lập trình chỉ ghi loại lỗi và dòng mã.

## 9. Bật, tắt, chạy trên máy chủ
Chưa làm trên máy chủ thật. Mở ra ngoài là việc phải hỏi riêng chủ dự án.

| Biến | Ý nghĩa |
|---|---|
| `HP_CONG_API=1` | bật. Không có thì chương trình thoát ngay |
| `HP_CONG_API_KHOA` | khóa nối, 64 chữ số hex trở lên. Đặt giống nhau ở cổng và ở dịch vụ `crm` |
| `HP_CONG_API_DU_LIEU` | thư mục kho riêng của cổng |
| `HP_CONG_API_CRM` | mặc định `http://127.0.0.1:8686`, chỉ nhận địa chỉ trong máy |
| `HP_CONG_API_PORT` | mặc định 8690 |
| `HP_CONG_API_WEBHOOK` | gốc để tính mã bí mật webhook. Không có thì tắt webhook |
| `HP_CONG_API_THU=1` | máy thử: mở `/docs`. Không đặt trên máy chủ |

1. Chép `cong_api/` tới `/opt/cong-api/cong_api`, tạo venv, `pip install -r cong_api/requirements.txt`. Gói đưa lên của CRM không mang thư mục này.
2. Tạo người dùng `cong-api` không đọc được thư mục của `crm`. Khóa để trong tệp chỉ root đọc, nạp bằng `EnvironmentFile`.
3. systemd: `ExecStart=/opt/cong-api/venv/bin/python -m cong_api.chay`, `WorkingDirectory=/opt/cong-api`, `User=cong-api`, `StateDirectory=cong-api`, `NoNewPrivileges=yes`, `ProtectSystem=strict`, `MemoryMax=256M`, `Restart=on-failure`.
4. Chủ dự án đồng ý rồi mới thêm tên miền ở máy chủ web, chỉ chuyển `/v1/*` sang cổng 8690.

**Sao lưu kho.** Mất kho là mất mọi khóa đối tác và mã chống trùng: phải cấp lại khóa, và khách gửi lại có thể thêm ghi chú trùng. Mỗi đêm chạy `python -m cong_api.quan_ly sao-luu <thư mục>` bằng systemd timer: chép trọn vẹn lúc đang chạy, tự kiểm, từ chối ghi đè. Bản sao có dạng băm của khóa và khóa so nội dung, không có khóa gốc hay tên khách, nhưng vẫn giữ kín như kho. Chép bản sao sang máy khác và dọn bản cũ do người cài đặt lo. Ba biến khóa nằm ngoài kho nên cất riêng. Khôi phục: dừng cổng, xóa `cong-api.db-wal`, `cong-api.db-shm`, đặt bản sao thành `cong-api.db`, mở lại, chạy `ds`. Khóa đã thu sau lúc sao lưu sẽ sống lại: thu lại ngay.

**Báo khi cổng chết.** `Restart=on-failure` tự mở lại. Thêm một systemd timer mỗi phút gọi `curl -fsS -m 5 http://127.0.0.1:8690/v1/song`, hỏng 3 lần liền thì báo người trực; `OnFailure=` trỏ cùng chỗ báo. Kênh báo chưa chọn, CRM chưa có màn nào hiện cổng này sống hay chết. Đặc tả SP-12 đòi màn báo rõ hỏng ở đâu, nên đây là phần còn thiếu, phải làm trong `trung_tam/` sau khi được duyệt.

**Tắt nhanh, từ nhẹ tới nặng:** `quan_ly tat <đối tác>`; dừng dịch vụ `cong-api`; bỏ `HP_CONG_API_KHOA` khỏi dịch vụ `crm` rồi mở lại.
**Quay lại:** dừng dịch vụ cổng là xong, CRM không phải đổi bản. Khách đã nhận nằm trong CRM như khách landing. Giữ kho của cổng để lần sau bật lại không tạo trùng. Cổng không đổi bảng nào của CRM.
