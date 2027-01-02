"""Giao việc: mỗi việc một người phụ trách chính (và người phối hợp, xem viec_nguoi.py), qua bốn bước Chờ nhận, Đang làm, Chờ duyệt, Đã xong. Gắn được vào một kết quả của Mục tiêu.
Quyền theo người quản lý trực tiếp trong hồ sơ nhân viên: quản lý giao cho người dưới quyền, Giám đốc và Chủ hệ thống giao cho mọi người, ai cũng đề xuất được việc cho chính mình. Việc nhắc khách hằng ngày vẫn ở màn Việc hôm nay của từng dự án, không trộn vào đây."""
import datetime as dt

from . import muc_tieu, nen, thong_bao, viec_chat, viec_dv, viec_nguoi, viec_phan_hoi, viec_them
from . import ns_nen as N
from . import trao_doi as T
from .nen import Loi, bay_gio, chen, chuoi, ghi, nhat_ky, one, route, rows, so_nguyen, sua

CHO, LAM, DUYET, XONG = range(4)
UU_TIEN = 3  # số việc ưu tiên mỗi người mỗi tuần
MOI_LAN = 20  # số việc mỗi cột mỗi lần lấy
SCHEMA = """
CREATE TABLE IF NOT EXISTS giao_viec(
  id INTEGER PRIMARY KEY, ten TEXT NOT NULL, kq_id INTEGER REFERENCES ket_qua(id), giao INTEGER NOT NULL REFERENCES tai_khoan(id), ai INTEGER NOT NULL REFERENCES tai_khoan(id),
  han TEXT NOT NULL, uu INTEGER NOT NULL DEFAULT 0, xong_khi TEXT NOT NULL DEFAULT '', duyet INTEGER NOT NULL DEFAULT 1, tt INTEGER NOT NULL DEFAULT 0,
  tao TEXT NOT NULL, xong_luc TEXT NOT NULL DEFAULT '', tra TEXT NOT NULL DEFAULT '', lan INTEGER NOT NULL DEFAULT 0, bo INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS gv_ai ON giao_viec(ai, tt, han) WHERE bo=0;
CREATE INDEX IF NOT EXISTS gv_giao ON giao_viec(giao, tt) WHERE bo=0;
CREATE INDEX IF NOT EXISTS gv_kq ON giao_viec(kq_id) WHERE kq_id IS NOT NULL;
CREATE TABLE IF NOT EXISTS giao_viec_buoc(id INTEGER PRIMARY KEY, viec_id INTEGER NOT NULL REFERENCES giao_viec(id), ai INTEGER, viec TEXT NOT NULL, nd TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS gvb ON giao_viec_buoc(viec_id);
"""


def khoi_tao():
    muc_tieu.khoi_tao()
    nen.db().executescript(SCHEMA)
    viec_them.khoi_tao()


# ---------- Quyền ----------
def het(u):
    return u['vai_he_thong'] in ('chu', 'lanh_dao')


def duoi(u):
    """Id tài khoản của mọi người dưới quyền trong hồ sơ nhân viên."""
    n = N.cua(u)
    ds = N.cap_duoi(n['id']) if n else ()
    return {r[1] for r in N.db().execute('SELECT id,tai_khoan_id FROM nhan_vien WHERE tai_khoan_id IS NOT NULL') if r[0] in ds} if ds else set()


def _loc(u):
    """(điều kiện, tham số): những việc người này được thấy."""
    if het(u):
        return 'v.bo=0', ()
    ds = [u['id'], *duoi(u)]
    them, ts = viec_them.thay_them(u['id'])
    return f"v.bo=0 AND (v.ai IN({','.join('?' * len(ds))}) OR v.giao=? OR v.hm_id IS NOT NULL AND (v.tt=2 AND instr(v.dv_duyet,?) OR EXISTS(SELECT 1 FROM giao_viec_buoc b WHERE b.viec_id=v.id AND b.ai=? AND b.viec IN('duyet','tra'))){them})", (*ds, u['id'], f",{u['id']},", u['id'], *ts)


def _da_khoa():
    return {r[0] for r in nen.db().execute('SELECT id FROM tai_khoan WHERE hoat_dong=0')}


def _duyet_duoc(u, v, cap, khoa=None):
    """cap = duoi(u). khoa = _da_khoa(), nơi hỏi cho cả danh sách thì đưa sẵn. Không ai tự duyệt việc của mình, trừ Chủ hệ thống. Việc tự đề xuất, hoặc người giao đã nghỉ, thì quản lý của người làm duyệt."""
    if v['ai'] == u['id']:
        return u['vai_he_thong'] == 'chu'
    return het(u) or v['giao'] == u['id'] or v['ai'] in cap and (v['giao'] == v['ai'] or v['giao'] in (_da_khoa() if khoa is None else khoa))


def _sua_duoc(u, v, cap, khoa=None):
    return v['giao'] == u['id'] or _duyet_duoc(u, v, cap, khoa)


def _cac_nguoi_duyet(ds):
    """{(người làm, người giao): [ai nhận chuông khi việc chờ duyệt]} cho cả danh sách, số câu truy vấn không theo số việc."""
    khoa, kq = _da_khoa(), {}
    tim = {v['ai'] for v in ds if v['giao'] == v['ai'] or v['giao'] in khoa}
    tren = {r[0]: r[1] for r in N.db().execute(f"SELECT n.tai_khoan_id,q.tai_khoan_id FROM nhan_vien n LEFT JOIN phong p ON p.id=n.phong_id JOIN nhan_vien q ON q.id=COALESCE(n.quan_ly_id,p.truong_id) WHERE q.id<>n.id AND n.tai_khoan_id IN({','.join('?' * len(tim))})", [*tim])} if tim else {}
    thay = [thong_bao.vai('lanh_dao'), thong_bao.vai('chu')] if any(not tren.get(i) or tren[i] in khoa | {i} for i in tim) else []
    for ai, giao in {(v['ai'], v['giao']) for v in ds}:
        ql = tren.get(ai)
        kq[ai, giao] = [giao] if ai not in tim or giao != ai and giao not in khoa else [ql] if ql and ql not in khoa | {ai} else next((c for n in thay if (c := [i for i in n if i != ai])), [])
    return kq


def _nguoi_duyet(v):
    """Ai nhận chuông khi việc chờ duyệt."""
    return _cac_nguoi_duyet([v])[v['ai'], v['giao']]


# ---------- Đưa ra màn ----------
COT = 'SELECT v.*,k.ten kq_ten FROM giao_viec v LEFT JOIN ket_qua k ON k.id=v.kq_id'


def hien(ds, u):
    cap, nay, them = duoi(u), N.nay(), viec_them.kem(ds, u['id'])
    ng = muc_tieu.nguoi({i for v in ds for i in (v['ai'], v['giao'], *them[v['id']]['phoi'])})
    kq, noi, khoa, khuat = [], viec_dv.noi(ds), _da_khoa(), viec_them.khuat_ds(ds, u, cap)
    for v in ds:
        minh, duyet = v['ai'] == u['id'], _duyet_duoc(u, v, cap, khoa)
        lam = (['nhan'] if minh and v['tt'] == CHO else ['xong'] if minh and v['tt'] == LAM else ['duyet', 'tra'] if duyet and v['tt'] == DUYET else []) + (['sua', 'bo'] if v['tt'] < DUYET and _sua_duoc(u, v, cap, khoa) else [])
        if v['hm_id']:
            lam = viec_dv.nut(u, v)
        kq.append({'da': noi[v['da_id']] | {'hm': v['hm_id']} if v['hm_id'] else None} | {k: v[k] for k in ('id', 'ten', 'kq_id', 'kq_ten', 'han', 'uu', 'xong_khi', 'duyet', 'tt', 'xong_luc', 'tra')} | ({'xong_khi': ''} if v['id'] in khuat else {}) | {'ai': ng.get(v['ai']), 'giao': ng.get(v['giao']), 'tre': v['tt'] < DUYET and v['han'] < nay, 'lam': lam} | them[v['id']] | {'phoi': [ng[i] for i in them[v['id']]['phoi'] if i in ng]})
    return kq


def _giao_cho(u):
    """Người mình giao việc được, mình đứng đầu."""
    ds, cap = muc_tieu.nguoi(), None if het(u) else duoi(u)
    return sorted((n for i, n in ds.items() if i == u['id'] or cap is None or i in cap), key=lambda n: (n['id'] != u['id'], n['ten']))


@route('GET', '/tt/api/viec')
def ds_viec(x):
    """?ai= người làm, ?kq= kết quả. Trả bốn cột, mỗi cột 20 việc đầu và tổng số. ?cot=0..3&tu=20 lấy tiếp một cột."""
    dk, ts = _loc(x.user)
    for k, cot in (('ai', 'v.ai'), ('kq', 'v.kq_id')):
        if x.q.get(k):
            dk, ts = f'{dk} AND {cot}=?', (*ts, so_nguyen(x.q[k]))
    tu = str(x.q.get('tu') or 0)
    if not tu.isascii() or not tu.isdigit() or len(tu) > 6 or x.q.get('cot') not in (None, '', '0', '1', '2', '3'):
        raise Loi('Yêu cầu chưa đúng')
    tong = {r[0]: r[1] for r in x.db.execute(f'SELECT v.tt,COUNT(*) FROM giao_viec v WHERE {dk} GROUP BY 1', ts)}

    def cot(i, tu=0):
        return rows(x.db.execute(f"{COT} WHERE {dk} AND v.tt=? ORDER BY {'v.xong_luc DESC' if i == XONG else 'v.han'},v.uu DESC,v.id LIMIT ? OFFSET ?", (*ts, i, MOI_LAN, tu)))
    cac = [int(x.q['cot'])] if x.q.get('cot') else range(4)
    ds = {i: cot(i, int(tu) if x.q.get('cot') else 0) for i in cac}
    ra = {v['id']: v for v in hien([v for c in ds.values() for v in c], x.user)}
    return {'cot': [{'tt': i, 'tong': tong.get(i, 0), 'ds': [ra[v['id']] for v in c]} for i, c in ds.items()]}


@route('GET', '/tt/api/viec/toi')
def cua_toi(x):
    """Việc của mình: đang mở, giao trong chat, chờ mình duyệt, kết quả mình đứng tên. xong_tuan gồm cả việc trong chat. mo tối đa 100 việc; mo_tong, tre_tong là tổng thật."""
    u, nay = x.user, N.nay()
    mo = hien(rows(x.db.execute(f'{COT} WHERE v.bo=0 AND v.ai=? AND v.tt<3 ORDER BY v.uu DESC,v.han,v.id LIMIT 100', (u['id'],))), u)
    tong = x.db.execute('SELECT COUNT(*),COALESCE(SUM(tt<2 AND han<?),0) FROM giao_viec WHERE bo=0 AND ai=? AND tt<3', (nay, u['id'])).fetchone()
    t2 = _tuan(nay)[0]
    xong = x.db.execute('SELECT COUNT(*) FROM giao_viec WHERE bo=0 AND ai=? AND tt=3 AND xong_luc>=?', (u['id'], t2)).fetchone()[0] + viec_chat.xong_tu(u['id'], t2)
    phoi = hien(rows(x.db.execute(f"{COT} JOIN giao_viec_nguoi g ON g.viec_id=v.id AND g.loai='phoi' AND g.ma=? WHERE v.bo=0 AND v.tt<3 ORDER BY v.han,v.id LIMIT 50", (u['id'],))), u)
    return {'mo': mo, 'mo_tong': tong[0], 'tre_tong': tong[1], 'phoi': phoi, 'cham': viec_phan_hoi.cua_toi(u['id']), 'chat': viec_chat.cua_toi(u['id']), 'cho_duyet': hien(cho_duyet(u), u), 'kq': muc_tieu.hien(muc_tieu.cua_nguoi([u['id']]), u), 'xong_tuan': xong, 'quan_ly': het(u) or bool(duoi(u)), 'nay': nay}


def cho_duyet(u):
    """Việc đang chờ chính người này duyệt. Giám đốc duyệt được mọi việc nhưng chỉ bày việc mình giao và việc tự đề xuất chưa có ai quản lý."""
    cap = () if het(u) else tuple(duoi(u))
    tu_giao = '1' if het(u) else f"v.ai IN({','.join('?' * len(cap))})"
    ds = rows(nen.db().execute(f'{COT} WHERE v.bo=0 AND v.tt=2 AND v.ai<>? AND (v.giao=? AND (v.hm_id IS NULL OR length(v.dv_duyet)=0) OR v.hm_id IS NOT NULL AND instr(v.dv_duyet,?) OR v.hm_id IS NULL AND (v.giao=v.ai OR v.giao IN(SELECT id FROM tai_khoan WHERE hoat_dong=0)) AND {tu_giao}) ORDER BY v.han,v.id LIMIT 100', (u['id'], u['id'], f",{u['id']},", *cap)))
    ai = _cac_nguoi_duyet(ds)
    return [v for v in ds if v['hm_id'] or u['id'] in ai[v['ai'], v['giao']]]


def _mot(x, id_):
    dk, ts = _loc(x.user)
    v = one(x.db.execute(f'{COT} WHERE {dk} AND v.id=?', (*ts, so_nguyen(id_, 'Việc'))))
    if not v:
        raise Loi('Không tìm thấy việc này', 404)
    return v


@route('GET', '/tt/api/viec/mot')
def mot(x):
    v = _mot(x, x.q.get('id'))
    buoc = viec_them.lich_su(x.db, v, x.user)
    ng = muc_tieu.nguoi({b['ai'] for b in buoc})
    from . import goi_thue, loi_khen, tra_loi_tin
    ct, w = viec_them.chi_tiet(x, v), hien([v], x.user)[0]
    if not goi_thue.co('muc-tieu'):  # mở phiếu từ Chat ở gói chưa có Mục tiêu và giao việc: bỏ các nút mà gói sẽ chặn
        ct |= {'them_con': False, 'chia_duoc': False}
        w['lam'] = [k for k in w['lam'] if k != 'sua']
    return ct | {'khen': loi_khen.khen_phieu_duoc(x.user['id'], v), 'viec': w, 'nhanh': tra_loi_tin.kem([{'id': 0, 'duong': f"?viec={v['id']}"}], x.user)[0]['viec'], 'buoc': [b | {'ai': (ng.get(b['ai']) or {}).get('ten', '')} for b in buoc]}


def _kq_giao(u, quy):
    """Các kết quả chọn được khi giao việc: quý này, quý sau; mục tiêu cá nhân của người khác thì không hiện."""
    from . import mt_so
    thay = muc_tieu.thay_mt(u)
    ds = rows(nen.db().execute("""SELECT k.id,k.ten,k.ai,m.id mt_id,m.ten mt_ten,m.quy,m.cap,m.ai mt_ai,c.ai cha_ai FROM ket_qua k JOIN muc_tieu m ON m.id=k.muc_tieu_id LEFT JOIN muc_tieu c ON c.id=m.cha_id
        WHERE k.bo=0 AND m.bo=0 AND m.quy IN(?,?) ORDER BY m.quy,m.id,k.thu_tu LIMIT 800""", (quy, mt_so.cong_quy(quy, 1))))
    return [{i: k[i] for i in ('id', 'ten', 'ai', 'mt_id', 'mt_ten', 'quy', 'cap')} for k in ds if thay(k | {'ai': k['mt_ai']}) or k['ai'] == u['id']]


@route('GET', '/tt/api/viec/giao')
def de_giao(x):
    """Để mở hộp Giao việc: giao được cho ai, mỗi người đang có bao nhiêu việc ưu tiên từng tuần, các kết quả của quý này và quý sau."""
    from . import mt_so
    nay, ng = N.nay(), _giao_cho(x.user)
    ids = [n['id'] for n in ng]
    uu = {}
    for r in x.db.execute(f"SELECT ai,han FROM giao_viec WHERE bo=0 AND uu=1 AND tt<2 AND ai IN({','.join('?' * len(ids))})", ids):
        t = _tuan(max(r[1], nay))[0]
        uu.setdefault(r[0], {})[t] = uu.get(r[0], {}).get(t, 0) + 1
    q = mt_so.quy_cua(nay)
    kq = _kq_giao(x.user, q)
    return {'nguoi': [n | {'uu': uu.get(n['id'], {})} for n in ng], 'kq': kq, 'nay': nay, 'uu_tien': UU_TIEN}


# ---------- Giao, sửa ----------
def _tuan(ngay):
    """(thứ Hai, Chủ nhật) của tuần chứa ngày này."""
    d = dt.date.fromisoformat(ngay)
    a = d - dt.timedelta(days=d.weekday())
    return a.isoformat(), (a + dt.timedelta(days=6)).isoformat()


def _da_du(d, ai, han, tru=0):
    """Mỗi người tối đa 3 việc ưu tiên mỗi tuần. Việc trễ hạn tính vào tuần này; việc đã gửi duyệt không tính."""
    nay = N.nay()
    a, b = _tuan(max(han, nay))
    if a <= nay:
        a = ''
    return d.execute('SELECT COUNT(*) FROM giao_viec WHERE bo=0 AND ai=? AND uu=1 AND tt<2 AND han BETWEEN ? AND ? AND id<>?', (ai, a, b, tru)).fetchone()[0] >= UU_TIEN


def _con(d, id_):
    """Dòng việc đọc trong khóa ghi."""
    v = one(d.execute('SELECT * FROM giao_viec WHERE id=? AND bo=0', (id_,)))
    if not v:
        raise Loi('Việc này vừa được hủy', 409)
    return v


def _ngay(s):
    return f'{s[8:]}/{s[5:7]}'


def _buoc(d, viec_id, ai, viec, nd=''):
    if viec != 'giao':
        viec_phan_hoi.tra(d, 'phieu', viec_id, ai)  # người được giao làm gì trên phiếu cũng là đã phản hồi
    return chen(d, 'giao_viec_buoc', {'viec_id': viec_id, 'ai': ai, 'viec': viec, 'nd': nd, 'luc': bay_gio()})


def _doc(b, cu):
    nay = N.nay()
    han = N.ngay(b.get('han'), 'Hạn')
    if han < nay and (not cu or han != cu['han']) or han > nen.lui_ngay(-366, nay)[:10]:
        raise Loi('Hạn phải từ hôm nay tới một năm nữa')
    o = {'ten': chuoi(b.get('ten'), 120), 'xong_khi': chuoi(b.get('xong_khi'), 200), 'han': han, 'uu': int(b.get('uu') is True), 'duyet': int(b.get('duyet') is not False), 'kq_id': None}
    if len(o['ten']) < 3:
        raise Loi('Ghi việc cần làm')
    if len(o['xong_khi']) < 3:
        raise Loi('Ghi thế nào là xong, để hai bên hiểu giống nhau')
    if b.get('kq_id'):
        o['kq_id'] = so_nguyen(b['kq_id'], 'Kết quả')
        if not (cu and cu['kq_id'] == o['kq_id']) and not nen.db().execute('SELECT 1 FROM ket_qua k JOIN muc_tieu m ON m.id=k.muc_tieu_id WHERE k.id=? AND k.bo=0 AND m.bo=0', (o['kq_id'],)).fetchone():
            raise Loi('Kết quả này không còn, chọn kết quả khác')
    return o


@route('POST', '/tt/api/viec')
def luu(x):
    """{id?, ten, xong_khi, han, uu, duyet, kq_id?, ai, phoi?: [id], anh?, link?, mo_ta?, muc?, con?, cha_id?, phong_id?, tin?}. Có id là sửa: không đổi người làm, muốn đổi thì hủy rồi giao lại."""
    b, u = x.body, x.user
    cu = _mot(x, b['id']) if b.get('id') else None
    if cu and not (cu['tt'] < DUYET and _sua_duoc(u, cu, duoi(u))):
        raise Loi('Chỉ người giao việc sửa được, và chỉ khi việc chưa gửi duyệt', 403)
    if cu and cu['hm_id']:
        raise Loi('Việc này thuộc kế hoạch của dự án. Mở hạng mục trong dự án để sửa', 409)
    o = _doc(b, cu)
    ai = cu['ai'] if cu else so_nguyen(b.get('ai'), 'Người làm')
    duoc, minh = set() if cu else {n['id'] for n in _giao_cho(u)}, ai == u['id']
    if not cu and not b.get('tin') and ai not in duoc:  # từ chat: việc đã được giao ở đó, viec_them kiểm người gọi có phần trong việc
        raise Loi('Bạn chỉ giao được cho người mình quản lý trực tiếp hoặc gián tiếp', 403)
    if not cu and ai not in duoc and b.get('cha_id'):
        raise Loi('Bạn chỉ giao được cho người mình quản lý trực tiếp hoặc gián tiếp', 403)
    if minh and u['vai_he_thong'] != 'chu':
        o['duyet'] = 1  # không ai tự duyệt việc của mình
    them = viec_them.doc(x, b, cu, ai, o, duoc)
    if not cu and ai not in duoc and not them['chat']:
        raise Loi('Bạn chỉ giao được cho người mình quản lý trực tiếp hoặc gián tiếp', 403)
    phoi = viec_nguoi.doc_phoi(b, cu, ai, {n['id'] for n in _giao_cho(u)} if cu else duoc, cu['phong_id'] if cu else o.get('phong_id'))
    tep = [] if cu else viec_nguoi.doc_tep(b)
    with ghi() as d:
        if cu:  # đọc lại trong khóa: người làm có thể vừa gửi duyệt
            cu = _con(d, cu['id'])
            if cu['tt'] >= DUYET:
                raise Loi('Việc này vừa đổi bước, tải lại để xem', 409)
            if cu['han'] != o['han']:
                viec_them.giu_han(d, cu, o['han'])
        else:
            viec_them.giu_cha(d, o)
        if o['uu'] and not (cu and cu['uu'] and cu['han'] == o['han']):
            if _da_du(d, ai, o['han'], cu['id'] if cu else 0):
                raise Loi(f'Người này đã đủ {UU_TIEN} việc ưu tiên trong tuần đó. Chọn Bình thường, hoặc hạ bớt một việc ưu tiên trước')
        if cu:
            doi = [t for k, t in (('ten', 'tên việc'), ('xong_khi', 'thế nào là xong'), ('kq_id', 'kết quả'), ('uu', 'ưu tiên'), ('duyet', 'cách duyệt'), ('mo_ta', 'mô tả')) if cu[k] != o[k]] + ([f"hạn {_ngay(cu['han'])} thành {_ngay(o['han'])}"] if cu['han'] != o['han'] else [])
            i = cu['id']
            phoi_moi, doi_phoi = viec_nguoi.ghi_phoi(d, i, phoi, u['id'])
            doi += ['người phối hợp'] if doi_phoi else []
            if not doi:
                return {'id': i}
            sua(d, 'giao_viec', i, o)
            b_id = _buoc(d, i, u['id'], 'sua', 'Đổi ' + ', '.join(doi))
        else:
            i = chen(d, 'giao_viec', o | {'giao': them['boi'], 'ai': ai, 'tt': them['tt'], 'tao': bay_gio()})
            _buoc(d, i, them['boi'], 'giao')
            con = viec_them.ghi_them(d, i, ai, o, them, u)
            phoi_moi, _ = viec_nguoi.ghi_phoi(d, i, phoi, u['id'])
            viec_nguoi.ghi_tep(d, i, tep, u['id'])
    viec_nguoi.bao_phoi(phoi_moi, i, o['ten'], ai, u)
    if not cu:
        nhat_ky(u['id'], 'Giao việc', o['ten'])
        for ng, ma, ten in con:
            thong_bao.bao('viec_moi', [ng], f"Bạn có việc mới, hạn {_ngay(o['han'])}", ten, f'muc-tieu?tab=toi&viec={ma}', 'Xem việc', u['ten'], khoa=f'viec-moi:{ma}')
        if them['chat']:  # chuông của việc trong chat nhường chỗ cho phiếu
            thong_bao.xong([ai], khoa=f"tcv:{them['chat']['id']}")
        phong = them['bao_phong'] or (them['chat'] or {}).get('phong_id')
        if phong:
            T.danh_thuc(T.nguoi_trong(phong))
    if not minh and (not cu or cu['han'] != o['han']):
        thong_bao.bao('viec_moi', [ai], f"{'Việc đổi hạn sang' if cu else 'Bạn có việc mới, hạn'} {_ngay(o['han'])}", o['ten'], f'muc-tieu?tab=toi&viec={i}', 'Xem việc', u['ten'], khoa=f'viec-doi:{i}:{b_id}' if cu else f'viec-moi:{i}')
    return {'id': i}


# ---------- Bốn bước ----------
@route('POST', '/tt/api/viec/buoc')
def buoc(x):
    """{id, viec: nhan | xong | duyet | tra | bo, ly_do, anh?, link?}. xong: gửi duyệt, hoặc xong luôn nếu việc không cần duyệt; phải kèm kết quả là lời ghi, ảnh hoặc link."""
    b, u, viec = x.body, x.user, x.body.get('viec')
    v = _mot(x, b.get('id'))
    ly_do, minh, cap = chuoi(b.get('ly_do'), 1000 if viec == 'xong' else 300), v['ai'] == u['id'], duoi(u)
    duyet = viec_dv.duyet_duoc(u, v) if v['hm_id'] else _duyet_duoc(u, v, cap)
    quyen = {'nhan': minh, 'xong': minh, 'duyet': duyet, 'tra': duyet, 'bo': _sua_duoc(u, v, cap)}
    tu = {'nhan': (CHO,), 'xong': (LAM,), 'duyet': (DUYET,), 'tra': (DUYET,), 'bo': (CHO, LAM)}
    if not isinstance(viec, str) or viec not in quyen:
        raise Loi('Bước chưa đúng')
    if not quyen[viec]:
        raise Loi('Việc này không phải phần bạn được làm', 403)
    if viec == 'tra' and len(ly_do) < 3:
        raise Loi('Ghi lý do trả lại, để người làm biết cần sửa gì')
    tep = viec_nguoi.doc_tep(b) if viec == 'xong' else []
    if viec == 'xong' and len(ly_do) < 2 and not tep:
        raise Loi('Ghi kết quả hoặc ghi chú, hoặc gửi ảnh, link kết quả')
    if v['hm_id'] and viec != 'nhan':
        if viec == 'bo':
            raise Loi('Việc này thuộc kế hoạch của dự án. Mở hạng mục trong dự án để bỏ', 409)
        if v['tt'] not in tu[viec]:
            raise Loi('Việc này vừa đổi bước, tải lại để xem', 409)
        if viec in ('xong', 'duyet'):
            viec_them.truoc_xong(x.db, v)
        return viec_dv.buoc(x, v, viec, ly_do, tep)
    with ghi() as d:
        v = _con(d, v['id'])
        if v['tt'] not in tu[viec]:
            raise Loi('Việc này vừa đổi bước, tải lại để xem', 409)
        if viec in ('xong', 'duyet'):
            viec_them.truoc_xong(d, v)
        het_viec = viec == 'duyet' or viec == 'xong' and not v['duyet']
        o = {'nhan': {'tt': LAM}, 'xong': {'tt': XONG if het_viec else DUYET, 'lan': v['lan'] + 1}, 'duyet': {'tt': XONG}, 'tra': {'tt': LAM, 'tra': ly_do}, 'bo': {'bo': 1}}[viec] | ({'xong_luc': bay_gio(), 'tra': ''} if het_viec else {})
        if viec == 'tra' and v['uu'] and _da_du(d, v['ai'], v['han'], v['id']):
            o['uu'], ly_do = 0, ly_do + f' (đã đủ {UU_TIEN} việc ưu tiên nên việc này chuyển sang bình thường)'
        sua(d, 'giao_viec', v['id'], o)
        b_id = _buoc(d, v['id'], u['id'], 'gui' if viec == 'xong' and v['duyet'] else viec, ly_do if viec in ('tra', 'bo', 'xong') else '')
        viec_nguoi.ghi_tep(d, v['id'], tep, u['id'], b_id)
        huy, phong = viec_them.theo_buoc(d, v, viec, het_viec, u)
    for c in (v, *(c for c in huy if c['ai'] != v['ai'])):
        _bao_buoc(v | c, viec, u, ly_do)
    if phong:
        T.danh_thuc(T.nguoi_trong(phong))
    return {'tt': o.get('tt', v['tt'])}


def _bao_buoc(v, viec, u, ly_do):
    khoa, duong = f"viec-duyet:{v['id']}:", f"muc-tieu?tab=toi&viec={v['id']}"
    if viec in ('nhan', 'xong', 'bo'):
        thong_bao.xong([v['ai']], khoa=f"viec-moi:{v['id']}")
    if viec == 'xong' and v['duyet']:
        thong_bao.bao('viec_duyet', _nguoi_duyet(v), f"{u['ten']} gửi duyệt một việc", v['ten'], duong, 'Xem và duyệt', 'Giao việc', khoa=f"{khoa}{v['lan'] + 1}")
    if viec in ('duyet', 'tra'):
        thong_bao.xong({u['id'], *_nguoi_duyet(v)}, khoa=f"{khoa}{v['lan']}")
        thong_bao.bao('viec_kq', [v['ai']], 'Việc của bạn đã được duyệt' if viec == 'duyet' else 'Việc của bạn bị trả lại', v['ten'] + (f'. Cần sửa: {ly_do}' if viec == 'tra' else ''), duong, 'Xem việc', u['ten'])
    if viec == 'bo':
        thong_bao.bao('viec_kq', {*viec_nguoi.phoi_cua([v['id']]).get(v['id'], ())} - {u['id']}, 'Một việc bạn phối hợp đã được hủy', v['ten'], 'muc-tieu?tab=toi', 'Xem việc của tôi', u['ten'])
    if viec == 'bo' and v['ai'] != u['id']:
        thong_bao.bao('viec_kq', [v['ai']], 'Một việc của bạn đã được hủy', v['ten'], 'muc-tieu?tab=toi', 'Xem việc của tôi', u['ten'])
