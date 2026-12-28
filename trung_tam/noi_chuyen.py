"""Nói chuyện riêng: 15 phút, hai tuần một lần, giữa quản lý trực tiếp và từng người. CRM soạn sẵn việc xong, chỗ vướng, lời khen, điều đã hứa lần trước; người bấm hẹn, bấm đã nói chuyện.
Mỗi buổi gắn cứng với HAI TÀI KHOẢN lúc hẹn. Đổi quản lý thì quản lý mới mở buổi mới, không thấy gì của các buổi cũ; hai người cũ vẫn đọc được phần của mình.
Ghi chú, lời hứa: chỉ qua noi_rieng.py. Tệp này chỉ giữ lịch. Chủ hệ thống có thêm một đường (/so) trả ngày nói chuyện gần nhất, không gì khác. Không chấm điểm, không xếp hạng, không ghi nhật ký."""
import datetime as dt
import secrets
import sqlite3

from . import giao_viec, muc_tieu, nen, noi_rieng, thong_bao, tin_du_an, viec_chat
from . import ns_nen as N
from .nen import Loi, bay_gio, chen, chuoi, ghi, one, route, rows, so_nguyen

PHUT, CACH, XA = 15, 14, 60  # phút một buổi, ngày giữa hai buổi, hẹn xa nhất bao nhiêu ngày
MOI = 8  # dòng mỗi mục soạn sẵn
SCHEMA = """
-- ql, nv: id tài khoản quản lý và nhân viên lúc hẹn, không đổi về sau. tt: 0 đang hẹn, 1 đã nói chuyện (ngày thật ở hop). nhac: ngày nhắc gần nhất
CREATE TABLE IF NOT EXISTS nc_cuoc(ma TEXT PRIMARY KEY, ql INTEGER NOT NULL REFERENCES tai_khoan(id), nv INTEGER NOT NULL REFERENCES tai_khoan(id), ngay TEXT NOT NULL, gio TEXT NOT NULL,
  tt INTEGER NOT NULL DEFAULT 0, hop TEXT NOT NULL DEFAULT '', tao TEXT NOT NULL, nhac TEXT NOT NULL DEFAULT '', CHECK(ql<>nv)) WITHOUT ROWID;
CREATE UNIQUE INDEX IF NOT EXISTS nc_mo ON nc_cuoc(ql, nv) WHERE tt=0;
CREATE INDEX IF NOT EXISTS nc_ql ON nc_cuoc(ql, nv, hop);
CREATE INDEX IF NOT EXISTS nc_nv ON nc_cuoc(nv, hop);
CREATE INDEX IF NOT EXISTS nc_ngay ON nc_cuoc(ngay) WHERE tt=0;
"""


def khoi_tao():
    nen.db().executescript(SCHEMA)
    noi_rieng.khoi_tao()


def man(u):
    """Màn trên menu: người có hồ sơ nhân viên, và Chủ hệ thống."""
    return ['noi-chuyen'] if u['vai_he_thong'] == 'chu' or N.cua(u) else []


# ---------- Ai với ai ----------
_CAP = """FROM nhan_vien n LEFT JOIN phong p ON p.id=n.phong_id JOIN nhan_vien q ON q.id=COALESCE(n.quan_ly_id,p.truong_id) AND q.id<>n.id
    WHERE n.tai_khoan_id IS NOT NULL AND q.tai_khoan_id IS NOT NULL AND n.ngay_vao<=? AND (n.nghi_viec=0 OR n.ngay_nghi='' OR n.ngay_nghi>=?)"""


def cap(dk='1', ts=(), moi=100, trang=1):
    """[{ql, nv, ten, ten_ql, phong}] các cặp quản lý trực tiếp và người đang làm, theo tên. dk là hằng trong mã."""
    nay = N.nay()
    return rows(N.db().execute(f"SELECT q.tai_khoan_id ql,n.tai_khoan_id nv,n.ten,q.ten ten_ql,COALESCE(p.ten,'') phong {_CAP} AND {dk} ORDER BY n.ten,n.id LIMIT ? OFFSET ?", (nay, nay, *ts, moi, (trang - 1) * moi)))


def _dem(dk='1', ts=()):
    return N.db().execute(f'SELECT COUNT(*) {_CAP} AND {dk}', (N.nay(), N.nay(), *ts)).fetchone()[0]


def con_cap(ql, nv):
    return bool(cap('q.tai_khoan_id=? AND n.tai_khoan_id=?', (ql, nv), 1))


def _lich(ds):
    """{(ql, nv): {gan, hen}} của các cặp: ngày nói chuyện gần nhất và buổi đang hẹn."""
    ids = sorted({c['nv'] for c in ds})
    kq = {}
    if ids:
        o = ','.join('?' * len(ids))
        for r in nen.db().execute(f'SELECT ql,nv,MAX(hop) gan FROM nc_cuoc WHERE tt=1 AND nv IN({o}) GROUP BY ql,nv', ids):
            kq[r['ql'], r['nv']] = {'gan': r['gan'], 'hen': None}
        for r in nen.db().execute(f'SELECT ql,nv,ma,ngay,gio FROM nc_cuoc WHERE tt=0 AND nv IN({o})', ids):
            kq.setdefault((r['ql'], r['nv']), {'gan': ''})['hen'] = {k: r[k] for k in ('ma', 'ngay', 'gio')}
    return {(c['ql'], c['nv']): kq.get((c['ql'], c['nv']), {'gan': '', 'hen': None}) for c in ds}


def _buoi(u, ma):
    """Dòng lịch của buổi mà người gọi là một trong hai người; ai khác, kể cả Chủ hệ thống, nhận 404."""
    c = one(nen.db().execute('SELECT * FROM nc_cuoc WHERE ma=?', (chuoi(ma, 40),)))
    noi_rieng.cua_minh(u['id'], c)
    return c


def _dang_hen(u, ma):
    c = _buoi(u, ma)
    if c['tt']:
        raise Loi('Buổi này đã nói chuyện xong', 409)
    if not con_cap(c['ql'], c['nv']):
        raise Loi('Hai người không còn là quản lý và nhân viên trực tiếp, buổi hẹn này đã thôi', 409)
    return c


def _da_xong(i, moi, trang):
    """(các buổi đã nói chuyện mà tài khoản i ở trong, tổng số)."""
    d = nen.db()
    return (rows(d.execute('SELECT ma,ql,nv,hop FROM nc_cuoc WHERE tt=1 AND (ql=? OR nv=?) ORDER BY hop DESC,ma LIMIT ? OFFSET ?', (i, i, moi, (trang - 1) * moi))),
            d.execute('SELECT COUNT(*) FROM nc_cuoc WHERE tt=1 AND (ql=? OR nv=?)', (i, i)).fetchone()[0])


def _lan_truoc(c):
    """{ma, hop} buổi đã xong gần nhất của đúng cặp này."""
    return one(nen.db().execute('SELECT ma,hop FROM nc_cuoc WHERE tt=1 AND ql=? AND nv=? ORDER BY hop DESC,tao DESC LIMIT 1', (c['ql'], c['nv']))) or {'ma': '', 'hop': ''}


# ---------- CRM soạn sẵn ----------
def _co(ham):
    """Phần do mô-đun khác giữ (lời khen, chỗ vướng): chưa cài thì bảng chưa có, trả None để màn ghi là chưa có."""
    try:
        return ham()
    except sqlite3.OperationalError as e:
        if 'no such' not in str(e):
            raise
        return None


def _vuong(nv, tu):
    return _co(lambda: [{'nd': r['nd'], 'ngay': r['ngay'], 'go': r['tt'] >= giao_viec.DUYET} for r in nen.db().execute(
        'SELECT w.nd,w.ngay,p.tt FROM viec_ngay_vuong w JOIN giao_viec p ON p.id=w.phieu_id AND p.bo=0 WHERE w.ai=? AND w.ngay>=? ORDER BY p.tt>=2,w.id DESC LIMIT ?', (nv, tu, MOI))])


def _khen(nv, tu):
    return _co(lambda: rows(nen.db().execute('SELECT k.gia_tri,k.cau,k.luc,t.ten FROM loi_khen k JOIN tai_khoan t ON t.id=k.boi WHERE k.ai=? AND k.luc>=? ORDER BY k.id DESC LIMIT ?', (nv, tu, MOI))))


def soan(u, c, gan):
    """Từ lần nói chuyện trước (chưa có thì hai tuần). Việc chỉ gồm những việc người đang xem vốn được xem."""
    tu = gan or (dt.date.fromisoformat(N.nay()) - dt.timedelta(CACH)).isoformat()
    dk, ts = giao_viec._loc(u)
    dk, ts = f'{dk} AND v.ai=? AND v.tt=? AND v.xong_luc>=?', (*ts, c['nv'], giao_viec.XONG, tu)
    return {'tu': tu, 'so_viec': nen.db().execute(f'SELECT COUNT(*) FROM giao_viec v WHERE {dk}', ts).fetchone()[0],
            'viec': rows(nen.db().execute(f'SELECT v.id,v.ten,v.xong_luc luc FROM giao_viec v WHERE {dk} ORDER BY v.xong_luc DESC,v.id DESC LIMIT ?', (*ts, MOI))),
            'chat': viec_chat.xong_tu(c['nv'], tu), 'vuong': _vuong(c['nv'], tu), 'khen': _khen(c['nv'], tu)}


def ngay_ke(nv, tu):
    """Hai tuần sau, rơi vào ngày nghỉ của người đó thì dời tới ngày làm gần nhất."""
    d = dt.date.fromisoformat(tu) + dt.timedelta(CACH)
    return next((n for n in ((d + dt.timedelta(i)).isoformat() for i in range(10)) if tin_du_an.di_lam(n, nv)), d.isoformat())


# ---------- Xem ----------
@route('GET', '/tt/api/noi-chuyen')
def xem(x):
    """?trang=&moi=. {nay, phut, cach, chu, ql: {nguoi, gan, hen} hoặc null, tong, ds: [{nguoi, gan, hen}]}. ql: buổi của mình với quản lý trực tiếp. ds: người mình trực tiếp quản lý."""
    i, (moi, trang) = x.user['id'], thong_bao.trang(x.q)
    tren, duoi = cap('n.tai_khoan_id=?', (i,), 1), cap('q.tai_khoan_id=?', (i,), moi, trang)
    lich, ng = _lich(tren + duoi), muc_tieu.nguoi({c[k] for c in tren + duoi for k in ('ql', 'nv')})
    mot = lambda c, k: {'nguoi': ng.get(c[k])} | lich[c['ql'], c['nv']]  # noqa: E731
    return {'nay': N.nay(), 'phut': PHUT, 'cach': CACH, 'chu': x.la('chu'), 'ql': mot(tren[0], 'ql') if tren else None, 'tong': _dem('q.tai_khoan_id=?', (i,)), 'ds': [mot(c, 'nv') for c in duoi]}


@route('GET', '/tt/api/noi-chuyen/cu')
def cu(x):
    """?trang=&moi=: các buổi đã nói chuyện mà mình ở trong. {tong, ds: [{ma, hop, nguoi}]}"""
    i, (moi, trang) = x.user['id'], thong_bao.trang(x.q)
    ds, tong = _da_xong(i, moi, trang)
    ng = muc_tieu.nguoi({c['ql'] + c['nv'] - i for c in ds})
    return {'tong': tong, 'ds': [{'ma': c['ma'], 'hop': c['hop'], 'nguoi': ng.get(c['ql'] + c['nv'] - i)} for c in ds]}


@route('GET', '/tt/api/noi-chuyen/buoi')
def buoi(x):
    """?ma=. {ma, ngay, gio, tt, hop, ql, nv, soan, ke, truoc, khoa, nd, ban, hua}. Chỉ hai người trong buổi. soan, truoc, ke chỉ có khi buổi đang hẹn và hai người vẫn là quản lý, nhân viên trực tiếp."""
    c, i = _buoi(x.user, x.q.get('ma')), x.user['id']
    ng = muc_tieu.nguoi({c['ql'], c['nv']})
    kq = {k: c[k] for k in ('ma', 'ngay', 'gio', 'tt', 'hop')} | {'nay': N.nay(), 'ql': ng.get(c['ql']), 'nv': ng.get(c['nv']), 'soan': None, 'truoc': None, 'ke': ''} | noi_rieng.doc(i, c)
    if not c['tt'] and con_cap(c['ql'], c['nv']):
        g = _lan_truoc(c)
        kq |= {'soan': soan(x.user, c, g['hop']), 'truoc': noi_rieng.hua_truoc(i, c, g['ma']), 'ke': ngay_ke(c['nv'], N.nay())}
    return kq


@route('GET', '/tt/api/noi-chuyen/so', vai=('chu',))
def so(x):
    """?trang=&moi=: cả công ty, xếp theo tên, cho Chủ hệ thống. Mỗi dòng đúng năm mục: ten, phong, ten_ql, gan (ngày nói chuyện gần nhất với quản lý đang giữ), co (trong hai tuần qua có hay chưa)."""
    moi, trang = thong_bao.trang(x.q)
    ds = cap(moi=moi, trang=trang)
    lich, tu = _lich(ds), (dt.date.fromisoformat(N.nay()) - dt.timedelta(CACH)).isoformat()
    return {'tong': _dem(), 'cach': CACH, 'ds': [{k: c[k] for k in ('ten', 'phong', 'ten_ql')} | {'gan': g['gan'], 'co': g['gan'] >= tu} for c in ds for g in (lich[c['ql'], c['nv']],)]}


# ---------- Ghi ----------
def _ngay_gio(b):
    ngay, nay = N.ngay(b.get('ngay')), N.nay()
    if not nay <= ngay <= (dt.date.fromisoformat(nay) + dt.timedelta(XA)).isoformat():
        raise Loi(f'Chọn ngày từ hôm nay tới {XA} ngày nữa')
    return ngay, N.hh(b.get('gio'))


def _bao_hen(u, kia, ma, ngay, gio, tieu):
    thong_bao.bao('noi_chuyen', [kia], tieu, f'{gio} {tin_du_an._chu_ngay(ngay)}, khoảng {PHUT} phút với {u["ten"]}.', f'noi-chuyen?ma={ma}', 'Xem buổi hẹn', 'Nói chuyện riêng')


def _chen(d, ql, nv, ngay, gio):
    ma = secrets.token_hex(8)  # mã ngẫu nhiên: khôi phục crm.db bản cũ thì buổi mới không trùng mã với ghi chú của hai người khác
    chen(d, 'nc_cuoc', {'ma': ma, 'ql': ql, 'nv': nv, 'ngay': ngay, 'gio': gio, 'tao': bay_gio()})
    return ma


def dat(ql, nv, ngay, gio):
    """Quản lý ql hẹn nv, mỗi cặp một buổi đang hẹn. Trả mã buổi."""
    if not con_cap(ql, nv):
        raise Loi('Chỉ hẹn được người bạn trực tiếp quản lý', 403)
    with ghi() as d:
        if not d.execute('SELECT 1 FROM tai_khoan WHERE id=? AND hoat_dong=1', (nv,)).fetchone():
            raise Loi('Tài khoản của người này đang khóa')
        if d.execute('SELECT 1 FROM nc_cuoc WHERE ql=? AND nv=? AND tt=0', (ql, nv)).fetchone():
            raise Loi('Hai người đã có buổi hẹn rồi, mở buổi đó để dời lịch', 409)
        return _chen(d, ql, nv, ngay, gio)


def doi_lich(c, ngay, gio):
    with ghi() as d:
        if not d.execute("UPDATE nc_cuoc SET ngay=?,gio=?,nhac='' WHERE ma=? AND tt=0", (ngay, gio, c['ma'])).rowcount:
            raise Loi('Buổi này đã nói chuyện xong', 409)


def chot(c, nay, ke):
    """Ghi buổi c đã nói chuyện ngày nay; ke (ngày, giờ) thì đặt luôn buổi sau. Trả mã buổi sau hoặc ''."""
    with ghi() as d:
        if not d.execute('UPDATE nc_cuoc SET tt=1,hop=? WHERE ma=? AND tt=0', (nay, c['ma'])).rowcount:
            raise Loi('Người kia vừa bấm xong buổi này rồi', 409)
        return _chen(d, c['ql'], c['nv'], *ke) if ke else ''


@route('POST', '/tt/api/noi-chuyen/hen')
def hen(x):
    """{nv, ngay, gio}: quản lý hẹn người mình trực tiếp quản lý. {ma, ngay, gio}: một trong hai người dời buổi đang hẹn. Trả {ma}."""
    b, u = x.body, x.user
    ngay, gio = _ngay_gio(b)
    if b.get('ma'):
        c = _dang_hen(u, b['ma'])
        doi_lich(c, ngay, gio)
        _bao_hen(u, noi_rieng.cua_minh(u['id'], c), c['ma'], ngay, gio, 'Buổi nói chuyện riêng dời sang lúc khác')
        return {'ma': c['ma']}
    nv = so_nguyen(b.get('nv'), 'Người')
    ma = dat(u['id'], nv, ngay, gio)
    _bao_hen(u, nv, ma, ngay, gio, 'Bạn có lịch nói chuyện riêng')
    return {'ma': ma}


@route('POST', '/tt/api/noi-chuyen/ghi')
def luu_ghi(x):
    """{ma, nd, hua: [{id?, ai, nd}], ban}. Trả {ban}, không trả lại chữ vì câu trả lời của lệnh lưu được máy chủ giữ ít phút."""
    c = _buoi(x.user, x.body.get('ma'))
    return {'ban': noi_rieng.luu(x.user['id'], c, *noi_rieng.kiem(x.body, c))}


@route('POST', '/tt/api/noi-chuyen/hua')
def lam_hua(x):
    """{id, xong}: đánh dấu một điều đã hứa. Một trong hai người."""
    noi_rieng.danh_dau(x.user['id'], so_nguyen(x.body.get('id'), 'Điều hứa'), x.body.get('xong') is True)


@route('POST', '/tt/api/noi-chuyen/xong')
def xong(x):
    """{ma, ngay, gio}: đã nói chuyện, và hẹn luôn buổi sau. ngay trống thì chưa hẹn buổi sau. Trả {ma} buổi sau hoặc ''."""
    b, u, nay = x.body, x.user, N.nay()
    c = _dang_hen(u, b.get('ma'))
    ke = _ngay_gio(b) if b.get('ngay') else None
    if ke and ke[0] <= nay:
        raise Loi('Buổi sau phải từ ngày mai')
    ma = chot(c, nay, ke)
    if ke:
        _bao_hen(u, noi_rieng.cua_minh(u['id'], c), ma, *ke, 'Đã hẹn buổi nói chuyện riêng lần sau')
    return {'ma': ma}


@route('POST', '/tt/api/noi-chuyen/mo-khoa')
def mo_khoa(x):
    """{ma}: người kia vừa được đặt lại mật khẩu; mình đã hỏi trực tiếp và xác nhận đúng họ đang dùng tài khoản."""
    noi_rieng.mo_khoa(x.user['id'], noi_rieng.cua_minh(x.user['id'], _buoi(x.user, x.body.get('ma'))))


# ---------- Nhắc ----------
def nhac():
    """Vòng của thong_bao gọi mỗi phút: từ 8 giờ ngày hẹn báo cả hai; hôm sau chưa bấm xong thì hỏi quản lý một lần. Không kèm chữ nào của ghi chú."""
    nay = N.nay()
    if N.gio().hour < 8:
        return
    qua = (dt.date.fromisoformat(nay) - dt.timedelta(3)).isoformat()
    ds = rows(nen.db().execute("SELECT ma,ql,nv,ngay,gio,nhac FROM nc_cuoc WHERE tt=0 AND ngay BETWEEN ? AND ? AND nhac<>? AND (nhac='' OR nhac<=ngay) ORDER BY ngay LIMIT 200", (qua, nay, nay)))
    if not ds:
        return
    con = {(c['ql'], c['nv']) for c in cap(f"n.tai_khoan_id IN({','.join('?' * len(ds))})", [c['nv'] for c in ds], len(ds))}
    with ghi() as d:
        d.executemany('UPDATE nc_cuoc SET nhac=? WHERE ma=?', [(nay, c['ma']) for c in ds])
    ten = muc_tieu.nguoi({c[k] for c in ds for k in ('ql', 'nv')})
    for c in ds:
        if (c['ql'], c['nv']) not in con:
            continue
        duong = f"noi-chuyen?ma={c['ma']}"
        if c['ngay'] == nay:
            for ai, kia in ((c['ql'], c['nv']), (c['nv'], c['ql'])):
                thong_bao.bao('noi_chuyen', [ai], f"{c['gio']} hôm nay nói chuyện riêng với {ten[kia]['ten']}", f'Khoảng {PHUT} phút. CRM đã soạn sẵn việc xong và điều đã hứa.', duong, 'Mở buổi hẹn', 'Nói chuyện riêng', khoa=f"nc:{c['ma']}:{nay}")
        else:
            thong_bao.bao('noi_chuyen', [c['ql']], f"Đã nói chuyện riêng với {ten[c['nv']]['ten']} chưa?", 'Lịch hẹn đã qua. Rồi thì bấm Đã nói chuyện, chưa thì dời lịch.', duong, 'Mở buổi hẹn', 'Nói chuyện riêng', khoa=f"nc-qua:{c['ma']}:{c['ngay']}")
