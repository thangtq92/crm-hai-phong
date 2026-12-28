"""API lịch nội dung của dự án Dịch vụ. Luật ở dv_bai.py."""
import datetime as dt

from . import dv_bai as bai
from . import dv_mkt as M
from .core import Loi, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, one, route, rows

MAN = 'lich-noi-dung'
COT = """SELECT b.id,b.ten,b.kenh,b.cd_id,c.ten cd,b.viet_id,b.duyet_id,b.boi,b.ngay,b.gio,b.tt,b.tra,b.link,b.thiet_ke,b.nd<>'' co_nd,b.dang_ngay,b.goc_id,b.gui_luc,b.updated
    FROM dv_bai b LEFT JOIN dv_cd c ON c.id=b.cd_id AND c.bo=0"""
CHUA_DUYET, TRE = "b.tt<4 AND b.ngay<>'' AND b.ngay<=?", "b.tt<5 AND b.ngay<>'' AND b.ngay<?"
MOI_COT, TOI_DA_THANG = 20, 400
XEP_NGAY, XEP_DANG = "b.ngay='',b.ngay,b.gio,b.id", 'b.dang_ngay DESC,b.id DESC'


def _dk(x):
    q, (dk, a) = x.q, bai.pham_vi(x)
    dks = [dk]
    if t := chuoi(q.get('q'), 80):
        dks.append('instr(bo_dau(b.ten),bo_dau(?))>0')
        a.append(t)
    if q.get('kenh'):
        dks.append('b.kenh=?')
        a.append(M.doc_chon(q['kenh'], M.KENH, 'Kênh'))
    if q.get('cd'):
        dks.append('b.cd_id=?')
        a.append(doc_int(q['cd'], 'Chiến dịch'))
    if q.get('viet'):
        dks.append('b.viet_id=?')
        a.append(x.user['id'] if q['viet'] == 'toi' else doc_int(q['viet'], 'Người viết'))
    return ' AND '.join(dks), a


def _so(x, dk, a):
    nay = hom_nay()
    return one(x.db.execute(f"""SELECT COUNT(*) tong, COALESCE(SUM(b.tt<3),0) lam, COALESCE(SUM(b.tt=3),0) cho, COALESCE(SUM(b.tt=4),0) lich, COALESCE(SUM(b.tt=5),0) dang,
        COALESCE(SUM({CHUA_DUYET} AND b.ngay>=?),0) gap, COALESCE(SUM({TRE}),0) tre FROM dv_bai b WHERE {dk}""", (cong_ngay(nay, bai.NHAC), nay, nay, *a)))


@route('GET', '/api/dv/bai', quyen=MAN)
def ds(x):
    """?q= &kenh= &cd= &viet=<id>|toi &tt=0..5|lam|gap|tre &trang= &moi_trang= → {ds, tong, trang, moi, so {tong, lam, cho, lich, dang, gap, tre}}"""
    q, (dk, a) = x.q, _dk(x)
    so, nay, tt = _so(x, dk, a), hom_nay(), q.get('tt') or ''
    if tt == 'lam':
        dk += ' AND b.tt<3'
    elif tt == 'gap':
        dk += f' AND {CHUA_DUYET} AND b.ngay>=?'
        a += [cong_ngay(nay, bai.NHAC), nay]
    elif tt == 'tre':
        dk += f' AND {TRE}'
        a.append(nay)
    elif tt:
        dk += ' AND b.tt=?'
        a.append(doc_int(tt, 'Trạng thái', 0, 5))
    moi, trang = M.trang(q)
    n = x.db.execute(f'SELECT COUNT(*) FROM dv_bai b WHERE {dk}', a).fetchone()[0]
    d = rows(x.db.execute(f"{COT} WHERE {dk} ORDER BY b.tt=5, CASE WHEN b.tt<5 THEN b.ngay='' END, CASE WHEN b.tt<5 THEN b.ngay END, b.dang_ngay DESC, b.id DESC LIMIT ? OFFSET ?", (*a, moi, (trang - 1) * moi)))
    return {'ds': bai.trang_thai(x, d), 'tong': n, 'trang': trang, 'moi': moi, 'so': so}


@route('GET', '/api/dv/bai/lich', quyen=MAN)
def lich(x):
    """?thang=YYYY-MM và bộ lọc như danh sách → {tu, den, ds, so, chua_ngay}: mọi bài trong các tuần chứa tháng đó, tới 400 bài."""
    thang = doc_ngay((x.q.get('thang') or hom_nay()[:7]) + '-01', 'Tháng')
    d1 = dt.date.fromisoformat(thang)
    tu = d1 - dt.timedelta(days=d1.weekday())
    cuoi = (d1.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
    den = cuoi + dt.timedelta(days=6 - cuoi.weekday())
    dk, a = _dk(x)
    d = rows(x.db.execute(f'{COT} WHERE {dk} AND b.ngay>=? AND b.ngay<=? ORDER BY b.ngay,b.gio,b.id LIMIT {TOI_DA_THANG + 1}', (*a, tu.isoformat(), den.isoformat())))
    return {'thang': thang[:7], 'tu': tu.isoformat(), 'den': den.isoformat(), 'thieu': len(d) > TOI_DA_THANG, 'ds': bai.trang_thai(x, d[:TOI_DA_THANG]), 'so': _so(x, dk, a),
            'chua_ngay': x.db.execute(f"SELECT COUNT(*) FROM dv_bai b WHERE {dk} AND b.ngay='' AND b.tt<5", a).fetchone()[0]}


@route('GET', '/api/dv/bai/bang', quyen=MAN)
def bang(x):
    """Sáu cột trạng thái, mỗi cột 20 bài. ?cot=&tu= lấy tiếp một cột."""
    dk, a = _dk(x)
    cot, kq = x.q.get('cot'), {}
    so = dict(x.db.execute(f'SELECT b.tt,COUNT(*) FROM dv_bai b WHERE {dk} GROUP BY 1', a).fetchall())
    for t in range(6):
        if cot in (None, str(t)):
            tu = doc_int(x.q.get('tu') or 0, 'Dòng', 0, 10**5) if cot else 0
            d = rows(x.db.execute(f"{COT} WHERE {dk} AND b.tt=? ORDER BY {XEP_DANG if t == bai.DANG else XEP_NGAY} LIMIT ? OFFSET ?", (*a, t, MOI_COT, tu)))
            kq[str(t)] = {'so': so.get(t, 0), 'ds': bai.trang_thai(x, d)}
    return {'cot': kq, 'so': _so(x, dk, a)}


@route('GET', '/api/dv/bai/mot', quyen=MAN)
def mot(x):
    b = bai.lay(x, x.q.get('id'))
    bai.trang_thai(x, [b])
    goc = b['goc_id'] or b['id']
    ten = lambda bang, i: (one(x.db.execute(f'SELECT ten FROM {bang} WHERE id=? AND bo=0', (i,))) or {}).get('ten')  # noqa: E731
    b.pop('bo')
    return b | {'cd': ten('dv_cd', b['cd_id']), 'hm': ten('dv_hm', b['hm_id']), 'cam': bai.cau_cam(x.db, b['ten'], b['nd']), 'lich_su': M.ds_nk(x.db, 'bai', b['id']),
                'kenh_khac': rows(x.db.execute('SELECT id,kenh,tt FROM dv_bai WHERE bo=0 AND id<>? AND (id=? OR goc_id=?) ORDER BY id LIMIT 20', (b['id'], goc, goc)))}


@route('GET', '/api/dv/bai/chon', quyen=MAN)
def chon(x):
    """Ô chọn trong hộp soạn bài: chiến dịch, hạng mục, người duyệt được."""
    from . import dich_vu, dv_cd
    (dk, a), (dkh, ah) = dv_cd.pham_vi(x), dich_vu.pham_vi(x)
    return {'cd': rows(x.db.execute(f'SELECT c.id,c.ten FROM dv_cd c WHERE {dk} AND c.tt<3 ORDER BY c.ten LIMIT 200', a)), 'hm': rows(x.db.execute(f'SELECT h.id,h.ten FROM dv_hm h WHERE {dkh} AND h.tt<3 ORDER BY h.ten LIMIT 300', ah)),
            'nguoi_duyet': sorted(dich_vu.nguoi_duyet(x.db)), 'xem_het': x.co('xem_het')}


@route('POST', '/api/dv/bai', quyen=MAN)
def luu(x):
    return M.mot_lan(x, 'bai', lambda: {'id': bai.luu(x, x.body)})


@route('POST', '/api/dv/bai/buoc', quyen=MAN)
def buoc(x):
    return {'tt': bai.buoc(x, x.body)}


@route('POST', '/api/dv/bai/nhan-ban', quyen=MAN)
def nhan_ban(x):
    return {'so': bai.nhan_ban(x, x.body)}


@route('POST', '/api/dv/bai/ngay', quyen=MAN)
def ngay(x):
    """{id, ngay}: kéo bài sang ngày khác trên lịch."""
    b = bai.lay(x, x.body.get('id'))
    if 'sua' not in bai.duoc_lam(b, x.user, set()) or b['tt'] == bai.DANG:
        raise Loi('Bài đã đăng, hoặc không phải bài của bạn', 403)
    moi = doc_ngay(x.body.get('ngay'), 'Ngày đăng')
    M.ghi(x.db, 'bai', b, {'ngay': moi}, x.user['id'])
    M.nk(x.db, 'bai', b['id'], x.user['id'], 'Dời ngày đăng', f'Sang {moi[8:]}/{moi[5:7]}')


@route('POST', '/api/dv/bai/loi', quyen=MAN)
def loi(x):
    M.loi_ghi(x, 'bai', bai.lay(x, x.body.get('id'))['id'])


@route('POST', '/api/dv/bai/bo', quyen=MAN)
def bo(x):
    if 'bo' not in bai.duoc_lam(bai.lay(x, x.body.get('id')), x.user, set()):
        raise Loi('Bạn không bỏ được bài này', 403)
    M.bo(x, 'bai')
