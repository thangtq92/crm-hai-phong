"""Combo giảm giá và khuyến mại của sản phẩm. Ưu đãi của một đơn chỉ tính ở tinh(): màn Lên đơn hỏi trước, lúc tạo đơn tính lại đúng hàm này."""
import json

from .core import hom_nay, rows
from .doanh_so import CON_HIEU_LUC, nhap

LOAI = ('combo', 'km')
RONG = {'tien': 0, 'ship': 0, 'tang': [], 'ds': []}


def tao_san(db):
    """Tạo bảng khi mở phần mềm. Chạy lại nhiều lần không hỏng gì."""
    # combo: dong = các mã phải mua, kieu gia (trọn gói) | tien | pt. km: dong = quà tặng, kieu tien | pt | ship | tang; ma trống = mọi mã
    db.execute("""CREATE TABLE IF NOT EXISTS uu_dai(id INTEGER PRIMARY KEY, loai TEXT NOT NULL, ten TEXT NOT NULL, bat INTEGER NOT NULL DEFAULT 1,
        tu TEXT NOT NULL DEFAULT '', den TEXT NOT NULL DEFAULT '', kieu TEXT NOT NULL, gia_tri INTEGER NOT NULL DEFAULT 0, toi_da INTEGER NOT NULL DEFAULT 0,
        dong TEXT NOT NULL DEFAULT '{}', ma TEXT NOT NULL DEFAULT '[]', tu_tien INTEGER NOT NULL DEFAULT 0, tu_mon INTEGER NOT NULL DEFAULT 0,
        khach TEXT NOT NULL DEFAULT '', cong INTEGER NOT NULL DEFAULT 0, created TEXT NOT NULL, created_by INTEGER)""")
    db.execute("CREATE INDEX IF NOT EXISTS ix_don_uu_dai ON orders(id) WHERE uu_dai_ct<>''")


def doc(r):
    d = dict(r)
    d['dong'], d['ma'] = json.loads(d['dong']), json.loads(d['ma'])
    return d


def tinh_trang(d):
    nay = hom_nay()
    return 'tat' if not d['bat'] else 'het' if d['den'] and d['den'] < nay else 'sap' if d['tu'] > nay else 'chay'


def dang_chay(db, loai=None):
    nay = hom_nay()
    return [doc(r) for r in db.execute("SELECT * FROM uu_dai WHERE bat=1 AND (tu='' OR tu<=?) AND (den='' OR den>=?) ORDER BY id", (nay, nay)) if loai in (None, r['loai'])]


def loai_khach(db, cid, bo=0):
    """'cu' = đã có đơn bán không bị hủy, hoàn; 'moi' = chưa có. bo = đơn đang sửa, không tính."""
    return 'cu' if db.execute(f"SELECT 1 FROM orders WHERE customer_id=? AND loai<>'Đổi' AND {CON_HIEU_LUC} AND NOT {nhap('')} AND id<>? LIMIT 1", (cid, bo)).fetchone() else 'moi'


def _phan_tram(so, pt, toi_da):
    """Giảm theo phần trăm, làm tròn tới 1.000đ gần nhất, không vượt mức tối đa và không vượt số tiền."""
    t = min(so, (so * pt + 50_000) // 100_000 * 1000)
    return min(t, toi_da) if toi_da else t


def giam_combo(c, gia):
    """(giá lẻ của một bộ, số tiền bớt cho một bộ)."""
    le = sum(gia.get(m, 0) * n for m, n in c['dong'].items())
    bot = le - c['gia_tri'] if c['kieu'] == 'gia' else _phan_tram(le, c['gia_tri'], c['toi_da']) if c['kieu'] == 'pt' else c['gia_tri']
    return le, max(0, min(le, bot))


def _combo(c, sl, gia):
    lan = min(sl.get(m, 0) // n for m, n in c['dong'].items())
    le, bot = giam_combo(c, gia)
    if lan and bot:
        return dict(id=c['id'], loai='combo', ten=c['ten'], tien=bot * lan, ship=0, tang=[], loi=bot * lan, cong=0, _le=le * lan, _dong={m: n * lan for m, n in c['dong'].items()})


def _km(c, sl, gia, ship, khach, cb, qua):
    """Ưu đãi của một chương trình, None nếu đơn chưa đủ điều kiện. cb = combo đã áp trước, tiền tính trên phần còn lại."""
    if c['khach'] and c['khach'] != khach:
        return None
    mon = {m: n for m, n in sl.items() if not c['ma'] or m in c['ma']}
    con = sum(gia[m] * n for m, n in mon.items())
    if cb:
        con -= -(-cb['tien'] * sum(gia[m] * n for m, n in cb['_dong'].items() if m in mon) // cb['_le'])
    if not mon or con < c['tu_tien'] or sum(mon.values()) < c['tu_mon']:
        return None
    k = dict(id=c['id'], loai='km', ten=c['ten'], tien=0, ship=0, tang=[], cong=c['cong'])
    if c['kieu'] == 'tien':
        k['tien'] = min(con, c['gia_tri'])
    elif c['kieu'] == 'pt':
        k['tien'] = _phan_tram(con, c['gia_tri'], c['toi_da'])
    elif c['kieu'] == 'ship':
        k['ship'] = min(ship, c['toi_da'] or ship)
    elif all(m in qua for m in c['dong']):  # quà đã ngừng bán thì chương trình không chạy
        k['tang'] = [dict(ma=m, so_luong=n) for m, n in c['dong'].items()]
    k['loi'] = k['tien'] + k['ship'] + (max(1, sum(qua[t['ma']] * t['so_luong'] for t in k['tang'])) if k['tang'] else 0)
    return k if k['loi'] else None


def tinh(db, dong, ship, khach=None):
    """Mức lợi nhất cho khách: một combo, hoặc một khuyến mại, hoặc cả hai nếu khuyến mại cho cộng.
    dong = [{ma, so_luong, gia}] theo giá danh mục; khach = 'moi' | 'cu' | None (chưa biết). Trả tien (bớt tiền hàng), ship (bớt phí giao), tang, ds."""
    ct = dang_chay(db)
    if not ct or not dong:
        return RONG
    sl, gia = {}, {}
    for d in dong:
        sl[d['ma']], gia[d['ma']] = sl.get(d['ma'], 0) + d['so_luong'], d['gia']
    qua = {r['ma']: r['gia'] for r in db.execute('SELECT ma,gia FROM san_pham WHERE dang_ban=1')} if any(c['kieu'] == 'tang' for c in ct) else {}
    combo = [k for k in (_combo(c, sl, gia) for c in ct if c['loai'] == 'combo') if k]
    km = [c for c in ct if c['loai'] == 'km']
    chon = [[k] for k in combo] + [[k] for k in (_km(c, sl, gia, ship, khach, None, qua) for c in km) if k]
    chon += [[cb, k] for cb in combo for k in (_km(c, sl, gia, ship, khach, cb, qua) for c in km if c['cong']) if k]
    if not chon:
        return RONG
    tot = max(chon, key=lambda ds: (sum(k['loi'] for k in ds), -len(ds), -ds[0]['id']))
    return {'tien': sum(k['tien'] for k in tot), 'ship': sum(k['ship'] for k in tot), 'tang': [t for k in tot for t in k['tang']],
            'ds': [{k_: k[k_] for k_ in ('id', 'loai', 'ten', 'tien', 'ship', 'tang')} for k in tot]}


def da_dung(db):
    """{id chương trình: (số đơn, tiền đã giảm)} của các đơn còn hiệu lực."""
    return {r[0]: (r[1], r[2]) for r in db.execute("""SELECT json_extract(j.value,'$.id'), COUNT(*), SUM(json_extract(j.value,'$.tien')+json_extract(j.value,'$.ship'))
        FROM orders o, json_each(o.uu_dai_ct) j WHERE o.uu_dai_ct<>'' AND o.status NOT IN('Hủy đơn','Hoàn hàng') GROUP BY 1""")}


def co_ma(db, ma):
    """Tên các combo, khuyến mại đang dùng mã này."""
    return [d['ten'] for d in map(doc, rows(db.execute('SELECT * FROM uu_dai'))) if ma in d['dong'] or ma in d['ma']]
