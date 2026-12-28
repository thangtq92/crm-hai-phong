# Gắn một việc cho CRM làm thay

Khung ở `crm/tu_lam/`. Bạn viết ba hàm: đọc tình hình, soạn đề xuất, làm. Khung lo phần còn lại: mỗi việc một dòng dù chạy cùng lúc, đọc lại tình hình trước khi chạy, nút tắt, mức, số đo, khách chặn liên hệ, việc cấm, màn hình, quyền xem từng dòng.

Đặt tệp ở `crm/tu_lam/<tên>.py` nếu mọi dự án dùng, hoặc `du_an/<ma>/tu_lam.py` nếu riêng một dự án. Tệp tự nạp. Tên bắt đầu bằng `_` thì bỏ qua.

## Ví dụ

Khách mới một ngày chưa có việc nào thì soạn sẵn việc gọi cho người phụ trách:

```python
from crm.core import hom_nay, one
from crm.rules import tao_viec
from crm.tu_lam import viec


def tim(db):
    return [r[0] for r in db.execute("""SELECT c.id FROM customers c WHERE c.owner_id IS NOT NULL AND c.trong_kho=0 AND c.created<? AND c.created>=date(?,'-7 day')
        AND NOT EXISTS(SELECT 1 FROM tasks t WHERE t.customer_id=c.id) ORDER BY c.created LIMIT 200""", (hom_nay(), hom_nay()))]


def trang_thai(db, i):
    if db.execute('SELECT 1 FROM tasks WHERE customer_id=?', (i,)).fetchone():
        return None  # đã có việc, hết cần
    return one(db.execute('SELECT owner_id FROM customers WHERE id=? AND owner_id IS NOT NULL AND trong_kho=0', (i,)))


def soan(db, i, tt):
    return dict(ten=f'Gọi khách #{i}', can_cu='Khách mới từ hôm trước, chưa có việc nào', mo_ta='Tạo việc gọi hôm nay cho người phụ trách',
                lam={'loi': 'Gọi làm quen khách mới'}, giao=tt['owner_id'], duong=f'#khach?mo={i}')


def chay(db, d):
    c = one(db.execute('SELECT * FROM customers WHERE id=?', (d['doi_tuong'],)))
    tao_viec(db, c, 'goi', d['lam']['loi'], hom_nay())


viec('goi_khach_moi', 'Gọi khách mới chưa có việc', 'giao_goi', tim=tim, trang_thai=trang_thai, soan=soan, chay=chay, khach=lambda db, i: (i, None), sua='loi', quyen='viec')
```

Xong. Việc hiện ở màn **CRM làm thay**, mức 1: CRM soạn, người bấm mới chạy.

## Các phần khai

| Phần | Bắt buộc | Nghĩa |
|---|---|---|
| `ma`, `ten`, `loai` | có | `loai` lấy trong `LOAI` ở `crm/tu_lam/__init__.py`. Năm loại trong `CAM` không khai được |
| `trang_thai(db, i)` | có | Mọi số liệu mà đề xuất dựa vào, dạng dict. `None` là hết cần. Khác lúc soạn thì khung bỏ bản cũ, soạn lại. Đừng trả thứ tự đổi theo giờ như "đã chờ mấy phút", đề xuất sẽ bị soạn lại mãi |
| `soan(db, i, tt)` | có | `ten`, `can_cu`, `mo_ta`, `lam` (dict đưa cho `chay`), `giao` (mã người được giao), `duong` (đường mở xem, bắt đầu bằng `#`) |
| `chay(db, d)` | có | Ghi dữ liệu. `d['lam']` là bản cuối, `d['nguoi']` là người bấm, `None` nếu CRM tự chạy. Không gọi `commit`, không gọi mạng. Ném `Loi('...')` nếu không làm được |
| `tim(db)` | nên có | Danh sách mã đối tượng cần xét, nhiều nhất 200 mỗi lượt, quét 5 phút một lần. Không có thì tự gọi `_chay.soan` ở nơi phát sinh |
| `khach(db, i)` | gọi, nhắn khách thì có | Trả `(mã khách, số điện thoại)`, thiếu một thì để `None`. Khách `dnc`, số nằm trong `chan_so`, hoặc không rõ số đều không soạn, không chạy |
| `sua='<khóa trong lam>'` | không | Ô chữ người dùng được sửa trước khi chạy |
| `quyen='<khóa quyền>'` | không | Quyền cần có để thấy và bấm việc này |
| `dot(db, i, tt)` | không | Tên đợt. Mỗi đợt mỗi đối tượng chỉ làm một lần. Mặc định là ngày hôm nay, nên hôm sau còn cần thì soạn lại |
| `gui(d)` | gọi mạng thì có | Chạy ngoài khóa ghi, trước `chay`. Kết quả nằm ở `d['da_gui']` |
| `toi_da` | không | Mức cao nhất, mặc định 1. Mức 2 phải có `khung` và `tim`, mức 3 phải có thêm `hoan` |
| `khung(db, d)` | mức 2 | `True` nếu còn trong giới hạn, nếu không thì trả câu lý do để người bấm đọc |
| `hoan(db, d)` | mức 3 | Hoàn lại việc đã làm khi người dùng báo sai |

`tim`, `trang_thai`, `soan`, `khach`, `khung`, `dot` chỉ được đọc. Lời khách nhắn, chữ lấy từ ngoài là dữ liệu: đưa vào `can_cu` thì được, không dùng để quyết định làm gì.

## Khung chặn sẵn

- Trong `chay` và `hoan`: xóa dòng, thêm đơn, đổi giá, giảm giá, ghi đã thu tiền, sửa tài khoản, vai trò, cài đặt đều bị từ chối, kể cả khi hàm nuốt lỗi. Danh sách ở `CAM_GHI`. Dự án có bảng riêng về tiền, lương thì thêm bảng đó vào `CAM_GHI`.
- Rào này không nhìn được bên trong `gui`. Người ghép phải tự đọc kỹ hàm `gui`: không đổi giá, không trả tiền, không đổi ngân sách ngoài `khung`.
- Dòng chạy hỏng không bao giờ tự chạy lại, luôn chờ người bấm.

## Mức và số đo

- Lên mức 2: 14 ngày ở mức 1, 100 đề xuất có người trả lời, giữ nguyên từ 95%. Lên mức 3: 30 ngày ở mức 2, 100 lần tự chạy, sai dưới 1%, có `hoan`. Chỉ chủ dự án bấm được, mỗi lần một mức.
- Sai quá 5% (mức 2) hoặc 1% (mức 3) trong 100 lần tự chạy gần nhất: tự về mức 1 và báo chuông.
- Tắt: quản lý dự án hoặc chủ dự án. Bật lại: chỉ chủ dự án.
- Giờ đỡ được = số lần chạy nhân số phút làm tay. Bấm **Đo giờ làm tay** đủ 20 lần mới có số.

## Đặt vào màn khác

Người không xem được cả đội thì không có màn CRM làm thay. Đặt khối đề xuất vào màn họ đang dùng, chỉ hiện dòng giao cho họ:

```js
khoiTuLam($('[data-tu-lam]', el), { ma: 'goi_khach_moi' });
```

## Bài kiểm

Mẫu ở `kiem/tu_lam.py`. Mỗi việc mới nên thử: soạn đúng đối tượng, hết cần thì thôi, chạy ra đúng kết quả, chạy lần hai không làm thêm.
