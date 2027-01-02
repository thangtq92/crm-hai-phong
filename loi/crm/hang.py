"""Sản phẩm và dòng đơn, dùng chung cho mọi dự án."""
import json
import re

from . import du_an
from .core import Loi, bo_dau, chuoi, doc_int, rows, sua


def _danh_sach(chu):
    """Cột lưu danh sách -> list. Một dòng hỏng thì coi như trống, để cả màn Sản phẩm vẫn mở được mà sửa lại dòng đó."""
    try:
        v = json.loads(chu or '[]')
    except ValueError:
        return []
    return v if isinstance(v, list) else []


def danh_muc(db, ca_ngung=False):
    """[{ma, ten, ngan, gia, gia_duyet, mau_sac[], size[], dang_ban, ...}] theo thứ tự quản lý xếp."""
    ds = rows(db.execute(f"SELECT * FROM san_pham {'' if ca_ngung else 'WHERE dang_ban=1 '}ORDER BY thu_tu, ten, ma"))
    for d in ds:
        for k in ('mau_sac', 'size', 'anh', 'thuoc_tinh'):
            d[k] = _danh_sach(d[k])
        d['ngan'] = d['ngan'] or d['ten'] or d['ma']
        for k in ('gia_von', 'gia_cho', 'gia_boi'):  # số nội bộ, không gửi xuống mọi máy; ai được xem thì lấy qua gia_von(), gia_cho()
            del d[k]
    return ds


_LA_MA = re.compile(r'[^\W\d_]{1,6}[-_.]?\d{2,}[\w.-]*')  # mã hàng: vài chữ cái rồi tới số
_MA_TRONG_TEN = re.compile(r'(?<!\w)[A-Z]{2,6}[-_.]?\d{3,6}(?!\w)')  # ít nhất ba số, để size hay chỉ số in trên hộp không thành mã


def ma_gon(ma, ten):
    """Chữ ngắn để chọn sản phẩm: chỉ mã, không kèm tên ('Bộ quần dài áo cộc BD522' -> 'BD522'). Mã đang lưu không giống mã hàng thì tìm trong tên; tên không có hoặc có nhiều mã thì giữ tên."""
    if _LA_MA.fullmatch(ma):
        return ma
    co = set(_MA_TRONG_TEN.findall(ten or ''))
    return co.pop() if len(co) == 1 else ten or ma


def tim_ma(db, ma):
    """Dòng sản phẩm có mã này, không phân biệt hoa thường; None nếu chưa có. lower() của SQLite không đổi chữ có dấu nên mã có dấu phải so ở đây."""
    r = db.execute('SELECT * FROM san_pham WHERE lower(ma)=lower(?) ORDER BY ma=? DESC', (ma, ma)).fetchone()
    if not r and not ma.isascii():
        cung = next((m for m, in db.execute('SELECT ma FROM san_pham') if m.lower() == ma.lower()), None)
        r = cung and db.execute('SELECT * FROM san_pham WHERE ma=?', (cung,)).fetchone()
    return dict(r) if r else None


def gia_von(db):
    """{mã: giá vốn một món} của các mã đã khai. Chỉ trả ra ngoài cho người có quyền xem lãi."""
    return {r['ma']: r['gia_von'] for r in db.execute('SELECT ma,gia_von FROM san_pham WHERE gia_von IS NOT NULL')}


def gia_cho(db):
    """{mã: (giá mới đang chờ duyệt hoặc None, mã người đặt giá gần nhất hoặc None)} của các mã còn phải duyệt giá. Chỉ trả cho người quản lý giá."""
    return {r['ma']: (r['gia_cho'], r['gia_boi']) for r in db.execute('SELECT ma,gia_cho,gia_boi FROM san_pham WHERE gia_duyet=0 OR gia_cho IS NOT NULL')}


def von_that(db):
    """Giá vốn đã khai và lớn hơn 0. Giá vốn 0 là chưa khai, như bản đồ và Kiểm tra dữ liệu. Mọi chỗ tính lãi lấy giá vốn ở đây."""
    return {ma: v for ma, v in gia_von(db).items() if v > 0}


def thieu_mon(so_luong, dat):
    """Đơn có món mà CRM không biết là món gì: không có dòng hàng, hoặc dòng hàng (dat = số đặt từng dòng) ít hơn số món ghi trên đơn.
    Đơn như vậy chưa tính được giá vốn, lãi (YC-214). Mọi chỗ tính lãi xét ở đây."""
    return not dat or so_luong > sum(dat)


def doc_dong(db, dong, duoc_ban_chua_duyet=False, cu=None, sua_gia=False):
    """Kiểm các dòng khách đặt, giá lấy từ danh mục (không tin giá trình duyệt gửi). Trả [{ma, mau_sac, size, so_luong, gia}].
    cu = dòng đang có của đơn được sửa: mã đã ngừng bán vẫn giữ được, giá đã báo khách giữ được cho đúng số món đã đặt. sua_gia: được đặt giá khác danh mục."""
    if not isinstance(dong, list) or len(dong) > 100:
        raise Loi('Danh sách sản phẩm chưa đúng')
    cu, con_gia = cu or [], {}
    for c in cu:
        con_gia[c['ma'], c['gia']] = con_gia.get((c['ma'], c['gia']), 0) + c['so_luong']
    ma_cu, loai_cu = {c['ma'] for c in cu}, {(c['ma'], k, c[k]) for c in cu for k in ('mau_sac', 'size')}
    kho, gop = {s['ma']: s for s in danh_muc(db, bool(cu)) if s['dang_ban'] or s['ma'] in ma_cu}, {}
    for d in dong:
        if not isinstance(d, dict):
            raise Loi('Danh sách sản phẩm chưa đúng')
        s = kho.get(chuoi(d.get('ma'), 40))
        if not s:
            raise Loi('Có sản phẩm không còn bán. Tải lại trang rồi chọn lại')
        n = doc_int(d.get('so_luong'), f'Số lượng {s["ten"].lower()}', 0, 1000)
        if not n:
            continue
        bt = {}
        for k, ten in (('mau_sac', 'màu'), ('size', 'size')):
            v = chuoi(d.get(k), 40) if k in du_an.D['bien_the'] else ''
            if v and s[k] and v not in s[k] and (s['ma'], k, v) not in loai_cu:
                raise Loi(f'{s["ten"]} không có {ten} {v}')
            bt[k] = v
        gia = doc_int(d['gia'], f'Giá {s["ten"].lower()}', 0, 10**9) if cu and d.get('gia') not in (None, '') else s['gia']
        if gia != s['gia'] and not sua_gia:
            con_gia[s['ma'], gia] = con_gia.get((s['ma'], gia), 0) - n
            if con_gia[s['ma'], gia] < 0:
                raise Loi(f'{s["ten"]}: giá cũ chỉ giữ cho số món đã đặt. Bấm vào sản phẩm để thêm món theo giá đang bán, hoặc nhờ quản lý sửa giá')
        if not s['gia_duyet'] and not duoc_ban_chua_duyet and s['ma'] not in ma_cu:
            raise Loi(f'Giá {s["ten"].lower()} chưa được quản lý duyệt. Nhờ quản lý duyệt giá ở màn Sản phẩm')
        if gia <= 0 and (s['ma'], gia) not in con_gia:
            raise Loi(f'{s["ten"]} chưa có giá bán. Vào màn Sản phẩm để nhập giá')
        g = gop.setdefault((s['ma'], bt['mau_sac'], bt['size'], gia), dict(ma=s['ma'], **bt, so_luong=0, gia=gia))
        g['so_luong'] += n
    if not gop:
        raise Loi('Chọn ít nhất một sản phẩm')
    return list(gop.values())


def dong_tang(db, tang, chon=None):
    """Dòng quà tặng của chương trình, giá 0. chon = {mã: {mau_sac, size}} khách chọn; mã chỉ có một màu, size thì tự điền."""
    kho, ra = {s['ma']: s for s in danh_muc(db)}, []
    for t in tang:
        s, c, d = kho[t['ma']], (chon or {}).get(t['ma']) if isinstance(chon, dict) else None, dict(t, gia=0, tang=1)
        for k in du_an.D['bien_the']:
            v = chuoi((c if isinstance(c, dict) else {}).get(k), 40)
            if v and s[k] and v not in s[k]:
                raise Loi(f"Quà tặng {s['ten']} không có loại {v}")
            d[k] = v or (s[k][0] if len(s[k]) == 1 else '')
        ra.append(d)
    return ra


def ten_sp(db):
    return {r['ma']: r['ten'] or r['ma'] for r in db.execute('SELECT ma,ten FROM san_pham')}


def ghep_ten(ten):
    """Hàm đổi chữ người ta ghi (mã, tên, hoặc câu có tên) thành mã sản phẩm; không chỉ đúng một mã thì ''. ten = {mã: tên}."""
    tim, nho = [(m, f' {bo_dau(m)} ', f' {bo_dau(t)} ') for m, t in ten.items()], {}

    def ghep(chu):
        if chu not in nho:
            t = f' {bo_dau(chu)} '
            co = [m for m, a, b in tim if t in (a, b)] or [m for m, a, b in tim if a in t or b in t]
            nho[chu] = co[0] if len(co) == 1 else ''
        return nho[chu]
    return ghep


def mo_ta(dong, ten):
    """'Dầu gội x2, Dầu xả x1'. ten = {mã: tên}."""
    return ', '.join(' '.join(x for x in (ten.get(d['ma'], d['ma']), d.get('mau_sac'), d.get('size')) if x) + f" x{d['so_luong']}" + (' (tặng)' if d.get('tang') else '') for d in dong)


def ghi_dong(db, oid, dong):
    """Ghi (hoặc ghi lại) dòng của đơn, cập nhật số món và chữ tóm tắt trên đơn. Trả chữ tóm tắt."""
    db.execute('DELETE FROM don_dong WHERE order_id=?', (oid,))
    db.executemany('INSERT INTO don_dong(order_id,ma,mau_sac,size,so_luong,gia,tra,tang) VALUES(?,?,?,?,?,?,?,?)',
                   [(oid, d['ma'], d.get('mau_sac') or '', d.get('size') or '', d['so_luong'], d.get('gia') or 0, d.get('tra') or 0, d.get('tang') or 0) for d in dong])
    chu = mo_ta(dong, ten_sp(db))
    sua(db, 'orders', oid, dict(so_luong=sum(d['so_luong'] for d in dong), hang=chu))
    return chu


def dong_cua(db, ids):
    """{id đơn: [dòng]} kèm tên sản phẩm."""
    ids, kq = [int(i) for i in ids], {}
    for i in range(0, len(ids), 500):
        lo = ids[i:i + 500]
        for r in db.execute(f"""SELECT d.*, COALESCE(NULLIF(s.ten,''),d.ma) ten, COALESCE(NULLIF(s.ngan,''),NULLIF(s.ten,''),d.ma) ngan FROM don_dong d
                LEFT JOIN san_pham s ON s.ma=d.ma WHERE d.order_id IN({','.join('?' * len(lo))}) ORDER BY d.id""", lo):
            kq.setdefault(r['order_id'], []).append(dict(r))
    return kq


def kem_dong(db, ds):
    """Gắn `dong` vào từng đơn của một trang danh sách."""
    dong = dong_cua(db, [d['id'] for d in ds])
    for d in ds:
        d['dong'] = dong.get(d['id'], [])


def tao_san(db):
    """Nạp sản phẩm khai trong du_an.json khi danh mục còn trống. Giá khai sẵn vẫn phải được quản lý duyệt."""
    if du_an.D['san_pham'] and not db.execute('SELECT 1 FROM san_pham').fetchone():
        db.executemany('INSERT INTO san_pham(ma,ten,ngan,gia,mau_sac,size,thu_tu) VALUES(?,?,?,?,?,?,?)',
                       [(s['ma'], s['ten'], s.get('ngan', ''), s.get('gia', 0), json.dumps(s.get('mau_sac', []), ensure_ascii=False),
                         json.dumps(s.get('size', []), ensure_ascii=False), i) for i, s in enumerate(du_an.D['san_pham'])])
