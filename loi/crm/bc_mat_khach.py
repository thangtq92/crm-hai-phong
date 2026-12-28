"""Báo cáo Vì sao mất khách: khách đang ở Không nhu cầu hoặc Từ chối liên hệ, tính theo ngày đóng. Luật bắt chọn lý do ở mat_khach.py.

Khách mở lại rồi thì không còn tính. Khách tính theo người phụ trách như các báo cáo khác.
Món và mức giá: món nhiều tiền nhất trong đơn gần nhất của khách (kể cả đơn hủy), không có đơn thì món ghi ở "Giải pháp đã tư vấn". Mỗi khách nằm đúng một dòng ở mỗi cách chia.
Dưới IT_MAU khách có lý do thì chỉ trả số đếm, không trả tỷ lệ, để không ai kết luận vội.
"""
import json
from collections import Counter

from . import du_an, hang
from .bc_chung import Ky
from .bc_khach_hang import IT_MAU, dong_khach
from .core import Loi, route, rows
from .doanh_so import KHACH
from .mat_khach import CHON, CHUA_CO, CHUA_GHI, DONG, KHAC

QUYEN = ('bc_khach_hang', 'bc_hoi_thoai')  # báo cáo Hội thoại đã cho xem lý do chần chừ của cùng những khách này
CHUA_MON, CHUA_GIA, CHUA_GIAO = 'Chưa rõ sản phẩm', 'Chưa rõ giá', 'Chưa giao cho ai'
MUC_GIA = ((100_000, 'Dưới 100 nghìn'), (200_000, 'Từ 100 tới dưới 200 nghìn'), (500_000, 'Từ 200 tới dưới 500 nghìn'), (1_000_000, 'Từ 500 nghìn tới dưới 1 triệu'))
TREN = 'Từ 1 triệu'
NHIEU = 3         # số lý do hay gặp nhất ghi ở mỗi dòng
TOI_DA_DONG = 200  # số sản phẩm, số sale trả về
# Khách đóng từ trước khi có dong_luc: lấy lần chuyển trạng thái cuối trong lịch sử, không có thì lần sửa cuối
LUC = """COALESCE(NULLIF(c.dong_luc,''), (SELECT MAX(a.created) FROM activities a WHERE a.customer_id=c.id AND a.type='trang_thai' AND a.content LIKE '%→ '||c.status||'%'), c.updated)"""


def _muc_gia(gia):
    return next((t for m, t in MUC_GIA if gia < m), TREN) if gia else CHUA_GIA


def _ly_do(c):
    s = c['ly_do']
    return (s if s in CHON else KHAC) if s else CHUA_CO if c['dong_luc'] else CHUA_GHI


def _mon_tu_van(db):
    """Hàm tìm (tên món, giá) từ chữ ghi ở Giải pháp đã tư vấn. Chỉ nhận khi chữ trùng đúng tên một món hoặc một bộ."""
    sp = {s['ma']: s for s in hang.danh_muc(db, True)}
    kho = {s['ten'].strip().lower(): (s['ten'], s['gia']) for s in sp.values() if s['ten']}
    for b in du_an.D['combo']:
        kho.setdefault(b['ten'].strip().lower(), (b['ten'], sum(sp[m]['gia'] * n for m, n in b['dong'].items() if m in sp)))
    return lambda chu: kho.get((chu or '').strip().lower(), (CHUA_MON, 0))


def khach_dong(db, k):
    """Khách đóng trong kỳ: [{id, luc, ly_do, sale, sale_ten, san_pham, gia}]."""
    tg, a = k.trong('luc')
    s, b = k.cua('c.owner_id')
    ds = rows(db.execute(f"""SELECT * FROM (SELECT c.id, c.dong_luc, TRIM(COALESCE(c.lost_reason,'')) ly_do, COALESCE(c.owner_id,0) sale, u.name sale_ten, c.solution, {LUC} luc
        FROM customers c LEFT JOIN users u ON u.id=c.owner_id WHERE c.status IN({','.join('?' * len(DONG))}) AND {KHACH}{s}) WHERE {tg}""", [*DONG, *b, *a]))
    mon = {r[0]: r[1:] for r in db.execute("""SELECT kh, ten, gia FROM (SELECT o.customer_id kh, COALESCE(NULLIF(p.ten,''),d.ma) ten, d.gia gia,
          ROW_NUMBER() OVER(PARTITION BY o.customer_id ORDER BY o.created DESC, o.id DESC, d.so_luong*d.gia DESC, d.id) stt
        FROM orders o JOIN don_dong d ON d.order_id=o.id LEFT JOIN san_pham p ON p.ma=d.ma
        WHERE o.customer_id IN(SELECT value FROM json_each(?)) AND d.ma<>'' AND d.tang=0) WHERE stt=1""", (json.dumps([c['id'] for c in ds]),))}
    tu_van = _mon_tu_van(db)
    for c in ds:
        ten, gia = mon.get(c['id']) or tu_van(c['solution'])
        c.update(ly_do=_ly_do(c), san_pham=ten, gia=_muc_gia(gia), sale_ten=c['sale_ten'] or CHUA_GIAO)
    return ds


def _dong(khoa, ten, ds):
    """Một dòng của bảng. Chưa đủ khách có lý do thì ly_do để trống, du = False."""
    dem = Counter(c['ly_do'] for c in ds if c['ly_do'] not in (CHUA_CO, CHUA_GHI))
    co = sum(dem.values())
    return dict(khoa=khoa, ten=ten, tong=len(ds), co=co, du=co >= IT_MAU, ly_do=_xep(dem)[:NHIEU] if co >= IT_MAU else [])


def _xep(dem):
    return [dict(ten=t, so=n) for t, n in sorted(dem.items(), key=lambda x: (x[0] == KHAC, -x[1], x[0]))]


def _chia(ds, cot, ten=None):
    nhom = {}
    for c in ds:
        nhom.setdefault(c[cot], []).append(c)
    return [_dong(str(k), v[0][ten] if ten else k, v) for k, v in nhom.items()]


def tinh(db, k):
    ds = khach_dong(db, k)
    dem = Counter(c['ly_do'] for c in ds)
    ghi, co = dem.pop(CHUA_GHI, 0), dem.pop(CHUA_CO, 0)
    thu_tu = [t for _, t in MUC_GIA] + [TREN, CHUA_GIA]
    return {'tu': k.tu, 'den': k.den, 'it_mau': IT_MAU, 'tong': len(ds), 'co': len(ds) - ghi - co, 'chua_ghi': ghi, 'chua_co': co, 'du': len(ds) - ghi - co >= IT_MAU, 'ly_do': _xep(dem),
            # Sale xếp theo tên, không xếp theo số khách mất: đây không phải bảng thi đua
            'sale': sorted(_chia(ds, 'sale', 'sale_ten'), key=lambda r: (r['khoa'] == '0', r['ten'].lower(), r['khoa']))[:TOI_DA_DONG],
            'gia': sorted(_chia(ds, 'gia'), key=lambda r: thu_tu.index(r['ten'])),
            'san_pham': sorted(_chia(ds, 'san_pham'), key=lambda r: (r['ten'] == CHUA_MON, -r['tong'], r['ten']))[:TOI_DA_DONG]}


@route('GET', '/api/bao_cao/mat_khach', quyen=QUYEN, nho_ca=True)
def mat_khach(x):
    return tinh(x.db, Ky(x))


@route('GET', '/api/bao_cao/mat_khach/ds', quyen=QUYEN)
def ds_sau_so(x):
    """?loai=ly_do|sale|gia|san_pham&khoa=...: những khách đứng sau một con số."""
    if not x.co('khach'):
        raise Loi('Bạn chưa có quyền xem danh sách khách', 403)
    loai, khoa = x.q.get('loai'), x.q.get('khoa') or ''
    if loai not in ('ly_do', 'sale', 'gia', 'san_pham'):
        raise Loi('Không có danh sách này')
    return dong_khach(x, [c['id'] for c in khach_dong(x.db, Ky(x)) if str(c[loai]) == khoa], 'c.updated DESC')
