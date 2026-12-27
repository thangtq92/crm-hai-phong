"""Mục tiêu theo quý (OKR): tối đa 3 mục tiêu, mỗi mục tiêu 2 tới 4 kết quả đo bằng số. Điểm mục tiêu KHÔNG đi vào lương.
Mọi người đều thấy mục tiêu và phần trăm; con số của một dự án chỉ người thuộc dự án đó, người đứng tên và Chủ hệ thống thấy. Số tự lấy ở mt_so.py, việc ở giao_viec.py."""
from . import du_an, mt_so, nen, tai_khoan
from . import ns_nen as N
from .nen import Loi, bay_gio, chen, chuoi, ghi, nhat_ky, one, route, rows, so_nguyen, sua

DAT = ('lanh_dao',)  # Chủ hệ thống luôn được
SCHEMA = """
CREATE TABLE IF NOT EXISTS muc_tieu(
  id INTEGER PRIMARY KEY, quy TEXT NOT NULL, ten TEXT NOT NULL, ai INTEGER NOT NULL REFERENCES tai_khoan(id), bo INTEGER NOT NULL DEFAULT 0, tao TEXT NOT NULL, tao_boi INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS mt_quy ON muc_tieu(quy) WHERE bo=0;
-- nguon rỗng = nhập tay; ma rỗng = mọi dự án
CREATE TABLE IF NOT EXISTS ket_qua(
  id INTEGER PRIMARY KEY, muc_tieu_id INTEGER NOT NULL REFERENCES muc_tieu(id), ten TEXT NOT NULL, dau REAL NOT NULL, dich REAL NOT NULL, dv TEXT NOT NULL DEFAULT '',
  ai INTEGER NOT NULL REFERENCES tai_khoan(id), nguon TEXT NOT NULL DEFAULT '', ma TEXT NOT NULL DEFAULT '', thu_tu INTEGER NOT NULL DEFAULT 0, bo INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS kq_mt ON ket_qua(muc_tieu_id);
CREATE INDEX IF NOT EXISTS kq_ai ON ket_qua(ai) WHERE bo=0;
CREATE TABLE IF NOT EXISTS ket_qua_so(kq_id INTEGER NOT NULL REFERENCES ket_qua(id), ngay TEXT NOT NULL, gia_tri REAL NOT NULL, luc TEXT NOT NULL, ai INTEGER, PRIMARY KEY(kq_id, ngay)) WITHOUT ROWID;
"""
COT = """SELECT k.*,m.quy,m.ten mt_ten,m.ai mt_ai,(SELECT gia_tri FROM ket_qua_so s WHERE s.kq_id=k.id ORDER BY ngay DESC LIMIT 1) nay,(SELECT luc FROM ket_qua_so s WHERE s.kq_id=k.id ORDER BY ngay DESC LIMIT 1) luc
    FROM ket_qua k JOIN muc_tieu m ON m.id=k.muc_tieu_id WHERE k.bo=0 AND m.bo=0"""


def khoi_tao():
    nen.db().executescript(SCHEMA)


def nguoi(ids=None):
    """{id tài khoản: {id, ten, anh, gioi, chuc, mo}} để hiện. ids bỏ trống: mọi tài khoản đang hoạt động."""
    chuc = {r[0]: r[1] for r in N.db().execute('SELECT tai_khoan_id,chuc_danh FROM nhan_vien WHERE tai_khoan_id IS NOT NULL')}
    ds = rows(nen.db().execute('SELECT id,ten,anh,gioi,vai_he_thong vai,hoat_dong mo FROM tai_khoan ORDER BY ten'))
    return {t['id']: {k: t[k] for k in ('id', 'ten', 'anh', 'gioi', 'mo')} | {'chuc': chuc.get(t['id']) or (nen.VAI[t['vai']] if t['vai'] != 'thanh_vien' else '')} for t in ds if (t['mo'] if ids is None else t['id'] in ids)}


# ---------- Tiến độ ----------
def phan_tram(k):
    """Đi được bao nhiêu phần đường từ đầu quý tới đích; đúng cả khi đích thấp hơn đầu quý (tỷ lệ hoàn)."""
    return None if k['nay'] is None else max(0, min(100, round((k['nay'] - k['dau']) * 100 / (k['dich'] - k['dau']))))


def muc(p, quy):
    if N.nay() < mt_so.khoang(quy)[0]:
        return 'sau'
    n = mt_so.nhip(quy)
    return 'chua' if p is None else 'kip' if p >= n - 4 else 'cham' if p >= n * .6 else 'nguy'


def _xem_so(u):
    """Hàm: người này có được thấy con số của kết quả k không."""
    if u['vai_he_thong'] == 'chu':
        return lambda k: True
    cua = {r[0] for r in nen.db().execute('SELECT d.ma FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.tai_khoan_id=? AND v.mo>0', (u['id'],))}
    het = set(mt_so.cac_du_an('')) <= cua
    return lambda k: not k['nguon'] or u['id'] in (k['ai'], k['mt_ai']) or (k['ma'] in cua if k['ma'] else het)


def _nhap_duoc(u, k):
    return not k['nguon'] and (u['vai_he_thong'] in ('chu', *DAT) or u['id'] in (k['ai'], k['mt_ai']))


def hien(ds, u, ng=None):
    """Kết quả trả cho trình duyệt: thêm phần trăm, mức nhịp, giấu số nếu người xem không thuộc dự án."""
    thay, ten = _xem_so(u), {r[0]: r[1] for r in nen.db().execute('SELECT ma,ten FROM du_an')}
    ng, kq = ng or nguoi({k['ai'] for k in ds}), []
    for k in ds:
        p, an = phan_tram(k), not thay(k)
        kq.append({i: k[i] for i in ('id', 'muc_tieu_id', 'ten', 'dv', 'nguon', 'ma', 'quy', 'mt_ten')} | {'ai': ng.get(k['ai']), 'p': p, 'muc': muc(p, k['quy']), 'an': an, 'luc': k['luc'], 'nhap': _nhap_duoc(u, k),
                  'nhip': mt_so.nhip(k['quy']), 'du_an': ten.get(k['ma'], k['ma']) if k['ma'] else '', 'nguon_ten': mt_so.NGUON[k['nguon']][0] if k['nguon'] in mt_so.NGUON else '', 'loi': mt_so.ly_do(k['id']) if k['nguon'] and not an else ''}
                  | {i: None if an else k[i] for i in ('dau', 'dich', 'nay')})
    return kq


def cua_nguoi(ids, quy=None):
    """Các kết quả của quý đang chạy mà những người này đứng tên."""
    ids = list(ids)
    return rows(nen.db().execute(f"{COT} AND m.quy=? AND k.ai IN({','.join('?' * len(ids))}) ORDER BY m.id,k.thu_tu,k.id", (quy or mt_so.quy_cua(N.nay()), *ids)))


# ---------- Xem ----------
def _quy_mo(q):
    """Quý mở lên đầu tiên. Quý này chưa đặt gì mà quý sau đã đặt, hoặc quý sắp hết, thì mở quý sau."""
    if q:
        return mt_so.doc_quy(q)
    nay = mt_so.quy_cua(N.nay())
    sau, co = mt_so.cong_quy(nay, 1), {r[0] for r in nen.db().execute('SELECT DISTINCT quy FROM muc_tieu WHERE bo=0')}
    return sau if nay not in co and (sau in co or mt_so.nhip(nay) >= 78) else nay


@route('GET', '/tt/api/muc-tieu')
def xem(x):
    """?quy=2027-1. Quý có tối đa 3 mục tiêu nên không cần phân trang."""
    quy, sua_duoc = _quy_mo(x.q.get('quy')), x.la('chu', *DAT)
    mt = rows(x.db.execute('SELECT id,ten,ai FROM muc_tieu WHERE quy=? AND bo=0 ORDER BY id', (quy,)))
    kq = rows(x.db.execute(f'{COT} AND m.quy=? ORDER BY k.thu_tu,k.id', (quy,)))
    viec = {r['kq_id']: dict(r) for r in x.db.execute("""SELECT v.kq_id,SUM(v.tt<3) mo,SUM(v.tt=3) xong,SUM(v.tt<2 AND v.han<?) tre FROM giao_viec v JOIN ket_qua k ON k.id=v.kq_id JOIN muc_tieu m ON m.id=k.muc_tieu_id
        WHERE v.bo=0 AND m.quy=? GROUP BY 1""", (N.nay(), quy))}
    ng = nguoi({i['ai'] for i in (*mt, *kq)})
    hienra = [k | {'viec': viec.get(k['id'], {'mo': 0, 'xong': 0, 'tre': 0})} for k in hien(kq, x.user, ng)]
    for m in mt:
        m['kq'] = [k for k in hienra if k['muc_tieu_id'] == m['id']]
        co = [k['p'] for k in m['kq'] if k['p'] is not None]
        m['p'] = round(sum(co) / len(co)) if co else None
        m['muc'], m['ai'], m['thieu'] = muc(m['p'], quy), ng.get(m['ai']), len(m['kq']) - len(co)
    tu, den = mt_so.khoang(quy)
    nay = mt_so.quy_cua(N.nay())
    return {'quy': quy, 'nay': nay, 'tu': tu, 'den': den, 'nhip': mt_so.nhip(quy), 'ds': mt, 'sua': sua_duoc, 'tuan': N.nay() if nay == quy else ''} | (_de_dat(x) if sua_duoc else {})


def _du_an_dat(x):
    """Các dự án người này được lấy số; thêm 'mọi dự án' nếu thuộc hết."""
    ds = [d for d in du_an.danh_sach() if d['bat'] and d['loai'] != 'dich_vu' and (x.la('chu') or tai_khoan.la_thanh_vien(x.user['id'], d['ma']))]
    return [{'ma': d['ma'], 'ten': d['ten']} for d in ds], len(ds) == len(mt_so.cac_du_an('')) and bool(ds)


def _de_dat(x):
    ds, het = _du_an_dat(x)
    return {'nguoi': list(nguoi().values()), 'du_an': ds, 'moi_du_an': het, 'nguon': [{'khoa': k, 'ten': v[0], 'dv': v[1], 'cong': v[2], 'mo': v[3]} for k, v in mt_so.NGUON.items()] if ds else []}


@route('GET', '/tt/api/muc-tieu/so', vai=DAT)
def thu_so(x):
    """Số quý trước và quý này của một chỉ số, để điền sẵn mức đầu quý. ?nguon=&ma=&quy="""
    nguon, ma = _nguon(x, x.q.get('nguon'), x.q.get('ma'))
    quy, nay = mt_so.doc_quy(x.q.get('quy')), N.nay()
    kq = {}
    for ten, q in (('truoc', mt_so.cong_quy(quy, -1)), ('nay', quy)):
        tu, den = mt_so.khoang(q)
        kq[ten] = None if tu > nay or nguon == 'mua_lai' and den < nay else mt_so.tinh(nguon, ma, tu, min(den, nay))[0]
    return kq


# ---------- Đặt ----------
def _nguon(x, nguon, ma):
    nguon, ma = str(nguon or ''), str(ma or '')
    if not nguon:
        return '', ''
    ds, het = _du_an_dat(x)
    if nguon not in mt_so.NGUON or not (ma in {d['ma'] for d in ds} if ma else het):
        raise Loi('Chọn lại nguồn số và dự án cho kết quả này')
    return nguon, ma


def _so(v, ten):
    if type(v) not in (int, float) or not abs(v) <= 1e12:
        raise Loi(ten + ' phải là con số')
    return round(float(v), 3)


def _tk(v, ten):
    r = nen.db().execute('SELECT 1 FROM tai_khoan WHERE id=? AND hoat_dong=1', (so_nguyen(v, ten),)).fetchone()
    if not r:
        raise Loi(ten + ' chưa đúng')
    return int(v)


def _ten(v, loi, dai=120):
    v = chuoi(v, dai)
    if len(v) < 3:
        raise Loi(loi)
    return v


def _doc_kq(x, k, cu, giau):
    """giau: id các kết quả mà người sửa không được thấy số."""
    if not isinstance(k, dict):
        raise Loi('Kết quả chưa đúng')
    ten = _ten(k.get('ten'), 'Đặt tên cho từng kết quả')
    ai, giu = k.get('ai'), cu.get(k.get('id')) if isinstance(k.get('id'), int) else None
    # Giữ nguyên nguồn cũ thì không xét lại quyền: Giám đốc sửa tên mà không thuộc dự án đó vẫn lưu được
    nguon, ma = (giu['nguon'], giu['ma']) if giu and (giu['nguon'], giu['ma']) == (str(k.get('nguon') or ''), str(k.get('ma') or '')) else _nguon(x, k.get('nguon'), k.get('ma'))
    if giu and giu['id'] in giau and (nguon, ma) == (giu['nguon'], giu['ma']):  # không thấy số thì chỉ sửa được tên và người đứng tên
        if ai == x.user['id']:
            raise Loi(f'Bạn không thuộc dự án của "{ten}" nên không tự đứng tên được. Nhờ Chủ hệ thống thêm bạn vào dự án trước')
        dau, dich = giu['dau'], giu['dich']
    else:
        dau, dich = _so(k.get('dau'), f'Mức đầu quý của "{ten}"'), _so(k.get('dich'), f'Đích của "{ten}"')
    if dau == dich:
        raise Loi(f'"{ten}": đích phải khác mức đầu quý')
    ai = giu['ai'] if giu and giu['ai'] == ai else _tk(ai, f'Người đứng tên "{ten}"')
    return giu and giu['id'], {'ten': ten, 'dau': dau, 'dich': dich, 'dv': mt_so.NGUON[nguon][1] if nguon else chuoi(k.get('dv'), 16), 'ai': ai, 'nguon': nguon, 'ma': ma}


@route('POST', '/tt/api/muc-tieu', vai=DAT)
def luu(x):
    """{id?, quy, ten, ai, kq: [{id?, ten, dau, dich, dv, ai, nguon, ma}]}. Lưu cả mục tiêu lẫn các kết quả một lần."""
    b, quy = x.body, mt_so.doc_quy(x.body.get('quy'))
    if not b.get('id') and mt_so.khoang(quy)[1] < N.nay():
        raise Loi('Quý này đã qua, chọn quý khác')
    mt = _mt(b['id']) if b.get('id') else None
    ds = b.get('kq')
    if not isinstance(ds, list) or not 2 <= len(ds) <= 4:
        raise Loi('Mỗi mục tiêu cần từ 2 tới 4 kết quả đo được')
    cu = {k['id']: k for k in rows(x.db.execute('SELECT * FROM ket_qua WHERE muc_tieu_id=? AND bo=0', (mt['id'],)))} if mt else {}
    o = {'ten': _ten(b.get('ten'), 'Đặt tên cho mục tiêu'), 'ai': mt['ai'] if mt and mt['ai'] == b.get('ai') else _tk(b.get('ai'), 'Người chịu trách nhiệm')}
    thay = _xem_so(x.user)
    giau = {i for i, k in cu.items() if not thay(k | {'mt_ai': mt['ai']})}
    if giau and o['ai'] == x.user['id']:  # người chịu trách nhiệm thấy mọi con số của mục tiêu
        raise Loi('Mục tiêu này có số của dự án bạn không thuộc nên bạn không tự nhận được. Nhờ Chủ hệ thống thêm bạn vào dự án trước')
    kq = [_doc_kq(x, k, cu, giau) for k in ds]
    giu = [i for i, _ in kq if i]
    if len(giu) != len(set(giu)):
        raise Loi('Kết quả bị trùng, tải lại màn rồi thử lại')
    moi = []
    with ghi() as d:
        if mt:
            sua(d, 'muc_tieu', mt['id'], o)
        else:
            if d.execute('SELECT COUNT(*) FROM muc_tieu WHERE quy=? AND bo=0', (quy,)).fetchone()[0] >= 3:
                raise Loi('Mỗi quý tối đa 3 mục tiêu, để cả công ty dồn sức. Sửa hoặc bỏ bớt một mục tiêu trước')
            mt = {'id': chen(d, 'muc_tieu', o | {'quy': quy, 'tao': bay_gio(), 'tao_boi': x.user['id']})}
        d.executemany('UPDATE ket_qua SET bo=1 WHERE id=?', [(i,) for i in cu if i not in giu])
        for tt, (i, k) in enumerate(kq):
            if i:
                sua(d, 'ket_qua', i, k | {'thu_tu': tt})
                if (cu[i]['nguon'], cu[i]['ma']) != (k['nguon'], k['ma']):  # đổi cách đo thì số cũ không còn nghĩa
                    d.execute('DELETE FROM ket_qua_so WHERE kq_id=?', (i,))
            else:
                i = chen(d, 'ket_qua', k | {'muc_tieu_id': mt['id'], 'thu_tu': tt})
            moi.append(i)
    nhat_ky(x.user['id'], 'Sửa mục tiêu' if b.get('id') else 'Đặt mục tiêu', f"Quý {quy[5]}/{quy[:4]}: {o['ten']}")
    mt_so.lam_tuoi(set(moi))
    return {'id': mt['id']}


def _mt(id_):
    m = one(nen.db().execute('SELECT * FROM muc_tieu WHERE id=? AND bo=0', (so_nguyen(id_, 'Mục tiêu'),)))
    if not m:
        raise Loi('Không tìm thấy mục tiêu này', 404)
    return m


@route('POST', '/tt/api/muc-tieu/bo', vai=DAT)
def bo(x):
    """Bỏ một mục tiêu. Việc đã giao vẫn còn."""
    m = _mt(x.body.get('id'))
    x.db.execute('UPDATE muc_tieu SET bo=1 WHERE id=?', (m['id'],))
    nhat_ky(x.user['id'], 'Bỏ mục tiêu', f"Quý {m['quy'][5]}/{m['quy'][:4]}: {m['ten']}")


@route('POST', '/tt/api/muc-tieu/nhap')
def nhap(x):
    """{id, gia_tri}: số mới nhất của một kết quả nhập tay. Người đứng tên, người chịu trách nhiệm mục tiêu, Giám đốc, Chủ hệ thống."""
    k = one(x.db.execute(f'{COT} AND k.id=?', (so_nguyen(x.body.get('id'), 'Kết quả'),)))
    if not k:
        raise Loi('Không tìm thấy kết quả này', 404)
    if k['nguon']:
        raise Loi('Kết quả này CRM tự lấy số, không nhập tay')
    if not _nhap_duoc(x.user, k):
        raise Loi('Chỉ người đứng tên kết quả này nhập được số', 403)
    v, (tu, den) = _so(x.body.get('gia_tri'), 'Con số'), mt_so.khoang(k['quy'])
    if N.nay() < tu:
        raise Loi('Quý chưa bắt đầu, chưa nhập được số')
    mt_so.dat(k['id'], min(N.nay(), den), v, x.user['id'])
    nhat_ky(x.user['id'], 'Nhập số mục tiêu', f"{k['ten']}: {v:g} {k['dv']}".strip())
