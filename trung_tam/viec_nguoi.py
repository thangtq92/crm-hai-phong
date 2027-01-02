"""Người và tệp quanh một phiếu việc: người phối hợp, người được chia sẻ, ảnh, link đính kèm, ảnh và link kết quả.
Mỗi việc vẫn có đúng một người phụ trách chính (giao_viec.ai), người này nhận việc, báo xong và chịu hạn. Người phối hợp xem, trao đổi, tích việc cần làm và gửi tệp được. Người được chia sẻ chỉ xem và trao đổi."""
import json
import re

from . import muc_tieu, nen, thong_bao
from . import trao_doi as T
from . import trao_doi_anh as A
from .nen import Loi, bay_gio, chen, chuoi, ghi, route, rows, so_nguyen

PHOI, ANH, LINK, NOI = 20, 5, 20, 10  # người phối hợp, ảnh, link của một việc (kết quả mỗi lần gửi cũng 5 ảnh), nơi chia sẻ một lần
THU_MUC = A.THU_MUC[:-len('chat')] + 'viec'  # trong kho ảnh nên bản sao lưu tự có
_LINK = re.compile(r'https?://[^\s<>"\'\\]{3,}', re.I)
SCHEMA = """
-- loai phoi: ma là tài khoản phối hợp. chia: tài khoản được chia sẻ. phong: nhóm chat được chia sẻ
CREATE TABLE IF NOT EXISTS giao_viec_nguoi(viec_id INTEGER NOT NULL REFERENCES giao_viec(id), loai TEXT NOT NULL, ma INTEGER NOT NULL, boi INTEGER, luc TEXT NOT NULL, PRIMARY KEY(viec_id, loai, ma)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS gvn_ma ON giao_viec_nguoi(loai, ma);
-- buoc_id trống: đính kèm của việc. Có: kết quả gửi ở lần báo xong đó. nd: mã ảnh, hoặc đường dẫn
CREATE TABLE IF NOT EXISTS giao_viec_tep(id INTEGER PRIMARY KEY, viec_id INTEGER NOT NULL REFERENCES giao_viec(id), buoc_id INTEGER, kieu TEXT NOT NULL, nd TEXT NOT NULL, ten TEXT NOT NULL DEFAULT '', rong INTEGER, cao INTEGER, ai INTEGER, luc TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS gvt_viec ON giao_viec_tep(viec_id);
CREATE INDEX IF NOT EXISTS gvt_anh ON giao_viec_tep(nd) WHERE kieu='anh';
"""


def khoi_tao():
    nen.db().executescript(SCHEMA)


# ---------- Quyền xem ----------
def thay(uid):
    """Điều kiện thấy thêm: việc mình phối hợp hoặc được chia sẻ, riêng hay qua nhóm chat, và việc con của nó."""
    xem = f"""SELECT viec_id FROM giao_viec_nguoi WHERE loai IN('phoi','chia') AND ma=? UNION ALL SELECT g.viec_id FROM giao_viec_nguoi g JOIN tc_tv t ON t.phong_id=g.ma AND t.tk_id=? AND t.ra='' JOIN tc_phong p ON p.id=g.ma AND p.an=0 WHERE g.loai='phong' AND {T.TU_LUC.format('g.luc')}"""
    return f' OR v.id IN({xem}) OR v.cha_id IN({xem})', (uid,) * 4


def phoi_cua(ids):
    """{mã việc: [tài khoản phối hợp]} cho cả danh sách."""
    kq = {}
    for r in nen.db().execute(f"SELECT viec_id,ma FROM giao_viec_nguoi WHERE loai='phoi' AND viec_id IN({','.join('?' * len(ids))}) ORDER BY luc,ma", ids) if ids else ():
        kq.setdefault(r[0], []).append(r[1])
    return kq


def la_phoi(d, viec_id, uid):
    return bool(d.execute("SELECT 1 FROM giao_viec_nguoi WHERE viec_id=? AND loai='phoi' AND ma=?", (viec_id, uid)).fetchone())


# ---------- Người phối hợp ----------
def doc_phoi(b, cu, ai, duoc, phong_id):
    """Danh sách người phối hợp gửi lên, None nếu không gửi. duoc: id những người mình giao được."""
    if 'phoi' not in b:
        return None
    v = b['phoi']
    if not isinstance(v, list) or len(v) > PHOI:
        raise Loi(f'Mỗi việc tối đa {PHOI} người phối hợp')
    moi = {so_nguyen(i, 'Người phối hợp') for i in v} - {ai}
    san = set(phoi_cua([cu['id']]).get(cu['id'], ())) if cu else set()
    if moi - san - duoc - (set(T.nguoi_trong(phong_id)) if phong_id else set()):
        raise Loi('Có người phối hợp ngoài quyền giao việc của bạn', 403)
    return moi


def ghi_phoi(d, viec_id, moi, uid):
    """Gọi trong khóa ghi. Trả (người vừa thêm, có đổi hay không)."""
    if moi is None:
        return set(), False
    cu = {r[0] for r in d.execute("SELECT ma FROM giao_viec_nguoi WHERE viec_id=? AND loai='phoi'", (viec_id,))}
    d.executemany("DELETE FROM giao_viec_nguoi WHERE viec_id=? AND loai='phoi' AND ma=?", [(viec_id, i) for i in cu - moi])
    d.executemany("INSERT INTO giao_viec_nguoi VALUES(?,'phoi',?,?,?)", [(viec_id, i, uid, bay_gio()) for i in sorted(moi - cu)])
    return moi - cu, moi != cu


def bao_phoi(ai, v_id, ten, chinh, u):
    if ai:
        ten_chinh = (muc_tieu.nguoi({chinh}).get(chinh) or {}).get('ten', '')
        thong_bao.bao('viec_moi', ai - {u['id']}, 'Bạn được mời phối hợp một việc', f'{ten}\nPhụ trách chính: {ten_chinh}', f'muc-tieu?tab=toi&viec={v_id}', 'Xem việc', u['ten'], khoa=f'viec-phoi:{v_id}')


# ---------- Ảnh, link ----------
def doc_tep(b):
    """{anh: [[mã, rộng, cao]], link: [{url, ten?}]} thành các dòng để ghi."""
    anh, link = A.anh_gui(b.get('anh') or [], THU_MUC, ANH, 'việc'), b.get('link') or []
    if not isinstance(link, list) or len(link) > LINK:
        raise Loi(f'Mỗi lần tối đa {LINK} link')
    kq = [{'kieu': 'anh', 'nd': m, 'rong': r, 'cao': c} for m, r, c in dict.fromkeys(anh)]
    for i in link:
        url = chuoi(i.get('url'), 1001) if isinstance(i, dict) else ''
        if len(url) > 1000 or not _LINK.fullmatch(url):
            raise Loi('Link phải bắt đầu bằng http:// hoặc https:// và không có khoảng trắng')
        kq.append({'kieu': 'link', 'nd': url, 'ten': chuoi(i.get('ten'), 100)})
    return kq


def ghi_tep(d, viec_id, tep, uid, buoc_id=None):
    """Gọi trong khóa ghi. Đính kèm của việc tối đa 5 ảnh, 20 link; kết quả mỗi lần báo xong cũng vậy."""
    for kieu, tran, ten in (('anh', ANH, 'ảnh'), ('link', LINK, 'link')):
        them = sum(t['kieu'] == kieu for t in tep)
        if them and them + d.execute('SELECT COUNT(*) FROM giao_viec_tep WHERE viec_id=? AND buoc_id IS ? AND kieu=?', (viec_id, buoc_id, kieu)).fetchone()[0] > tran:
            raise Loi(f'Mỗi việc tối đa {tran} {ten} đính kèm')
    for t in tep:
        chen(d, 'giao_viec_tep', {'viec_id': viec_id, 'buoc_id': buoc_id, 'kieu': t['kieu'], 'nd': t['nd'], 'ten': t.get('ten', ''), 'rong': t.get('rong'), 'cao': t.get('cao'), 'ai': uid, 'luc': bay_gio()})


@route('POST', '/tt/api/viec/anh', raw=1_500_000)
def tai_anh(x):
    return {'ma': A.nhan(x, THU_MUC)}


@route('GET', '/tt/api/viec/anh')
def xem_anh(x):
    """Chỉ người xem được việc có ảnh này."""
    from . import giao_viec as G
    ma, (dk, ts) = x.q.get('ma') or '', G._loc(x.user)
    if not x.db.execute(f"SELECT 1 FROM giao_viec_tep t JOIN giao_viec v ON v.id=t.viec_id WHERE t.kieu='anh' AND t.nd=? AND {dk} LIMIT 1", (ma, *ts)).fetchone():
        raise Loi('Không có ảnh', 404)
    return A.dua(x, THU_MUC, ma)


@route('POST', '/tt/api/viec/tep')
def tep(x):
    """{id, viec: them | xoa, anh?, link?, tep?}: người phụ trách, người phối hợp, người giao thêm; xóa thì chỉ tệp mình gửi, hoặc người giao."""
    from . import giao_viec as G
    from . import viec_phan_hoi
    b, u = x.body, x.user
    v = G._mot(x, b.get('id'))
    chu = G._sua_duoc(u, v, G.duoi(u))
    if not (chu or u['id'] == v['ai'] or la_phoi(x.db, v['id'], u['id'])):
        raise Loi('Chỉ người giao, người phụ trách và người phối hợp đính kèm được', 403)
    moi = doc_tep(b) if b.get('viec') == 'them' else None
    if moi == [] or b.get('viec') not in ('them', 'xoa'):
        raise Loi('Chọn ảnh hoặc dán link')
    with ghi() as d:
        if G._con(d, v['id'])['tt'] >= G.DUYET:
            raise Loi('Việc đã gửi duyệt hoặc đã xong, không đổi được tệp', 409)
        if moi:
            ghi_tep(d, v['id'], moi, u['id'])
            viec_phan_hoi.tra(d, 'phieu', v['id'], u['id'])
        else:
            r = d.execute('SELECT ai FROM giao_viec_tep WHERE id=? AND viec_id=? AND buoc_id IS NULL', (so_nguyen(b.get('tep'), 'Tệp'), v['id'])).fetchone()
            if not r or not chu and r[0] != u['id']:
                raise Loi('Chỉ xóa được tệp mình gửi', 403)
            d.execute('DELETE FROM giao_viec_tep WHERE id=?', (b['tep'],))
    return {'tep': chi_tiet(x, v)['tep']}


def cac_tep(viec_id, buoc_id=None):
    return rows(nen.db().execute('SELECT id,kieu,nd,ten,rong,cao,ai,luc FROM giao_viec_tep WHERE viec_id=? AND buoc_id IS ? ORDER BY id', (viec_id, buoc_id)))


def ket_qua(viec_id):
    """Kết quả ở lần báo xong gần nhất: {nd, luc, ai, tep}, None nếu chưa báo xong lần nào."""
    r = nen.db().execute("SELECT id,nd,luc,ai FROM giao_viec_buoc WHERE viec_id=? AND viec IN('gui','xong') ORDER BY id DESC LIMIT 1", (viec_id,)).fetchone()
    return {'nd': r['nd'], 'luc': r['luc'], 'ai': (muc_tieu.nguoi({r['ai']}).get(r['ai']) or {}).get('ten', ''), 'tep': cac_tep(viec_id, r['id'])} if r else None


# ---------- Chia sẻ ----------
def _chia_duoc(u, v):
    from . import giao_viec as G
    return u['id'] in (v['ai'], v['giao']) or G._sua_duoc(u, v, G.duoi(u))


def chi_tiet(x, v):
    """Phần người và tệp của phiếu."""
    from . import giao_viec as G
    from . import viec_them
    u, chia = x.user, []
    ra = '' if u['id'] in (v['ai'], v['giao']) else viec_them.moc_roi(u, v)  # người phối hợp, người được chia sẻ đã rời nhóm: không đưa tệp, kết quả gửi sau lúc rời
    tep_, kq = [t for t in cac_tep(v['id']) if not ra or t['luc'] < ra or t['ai'] == u['id']], ket_qua(v['id'])
    ds = x.db.execute("SELECT loai,ma FROM giao_viec_nguoi WHERE viec_id=? AND loai<>'phoi' ORDER BY luc", (v['id'],)).fetchall()
    ng = muc_tieu.nguoi({r['ma'] for r in ds if r['loai'] == 'chia'})
    ph = [r['ma'] for r in ds if r['loai'] == 'phong']
    ten = {r[0]: r[1] for r in x.db.execute(f"SELECT p.id,p.ten FROM tc_phong p JOIN tc_tv t ON t.phong_id=p.id AND t.tk_id=? AND t.ra='' WHERE p.id IN({T.dau_hoi(ph)})", (u['id'], *ph))} if ph else {}
    for r in ds:
        t = (ng.get(r['ma']) or {}).get('ten') if r['loai'] == 'chia' else ten.get(r['ma'], 'Một nhóm chat')
        if t:
            chia.append({'loai': r['loai'], 'ma': r['ma'], 'ten': t})
    chu = _chia_duoc(u, v)
    return {'tep': tep_, 'ket_qua': None if ra and kq and kq['luc'] >= ra else kq, 'chia': chia, 'chia_duoc': chu, 'xoa_tep': G._sua_duoc(u, v, G.duoi(u)), 'gui_tep': v['tt'] < 2 and (chu or la_phoi(x.db, v['id'], u['id']))}


@route('GET', '/tt/api/viec/chia')
def noi_chia(x):
    """Danh bạ để chọn nơi chia sẻ: {nguoi: [{id, ten, anh, gioi, chuc}], nhom: [{id, ten, so}]}, nhóm chat chỉ gồm nhóm mình đang ở trong."""
    nhom = rows(x.db.execute("""SELECT p.id,p.ten,(SELECT COUNT(*) FROM tc_tv n WHERE n.phong_id=p.id AND n.ra='') so FROM tc_phong p JOIN tc_tv t ON t.phong_id=p.id AND t.tk_id=? AND t.ra='' WHERE p.kieu='nhom' AND p.an=0 ORDER BY p.ten LIMIT 200""", (x.user['id'],)))
    return {'nguoi': [n for i, n in muc_tieu.nguoi().items() if i != x.user['id']], 'nhom': nhom}


@route('POST', '/tt/api/viec/chia')
def chia_se(x):
    """{id, nguoi: [id], phong: [id], kem}: gửi thẻ việc vào chat và cho người nhận xem được phiếu. Người giao, người phụ trách và quản lý chia sẻ được."""
    from . import giao_viec as G
    from .trao_doi_phong import ds_nguoi, phong_rieng
    from .trao_doi_tin import _nguoi_nhan_con, _qua_nhanh
    b, u = x.body, x.user
    v = G._mot(x, b.get('id'))
    if not _chia_duoc(u, v):
        raise Loi('Chỉ người giao, người phụ trách việc và quản lý chia sẻ được', 403)
    ph, ng, kem = b.get('phong') or [], [i for i in ds_nguoi(b.get('nguoi') or [], NOI) if i != u['id']], chuoi(b.get('kem'), 1000)
    if not isinstance(ph, list) or not 0 < len(ph) + len(ng) <= NOI:
        raise Loi(f'Chọn từ 1 đến {NOI} người hoặc nhóm khác bạn')
    noi = [T.trong_phong(u['id'], so_nguyen(i, 'Nhóm')) for i in ph]
    for p in noi:
        if p['kieu'] != 'nhom':
            raise Loi('Chọn người thay vì cuộc trò chuyện riêng')
        _nguoi_nhan_con(x, p)
    _qua_nhanh(u['id'])
    the = json.dumps({'phieu': v['id'], 'ten': v['ten'], 'ai': (muc_tieu.nguoi({v['ai']}).get(v['ai']) or {}).get('ten', ''), 'han': v['han']}, ensure_ascii=False)
    co = {v['ai'], v['giao'], *phoi_cua([v['id']]).get(v['id'], ())}
    with ghi() as d:
        G._con(d, v['id'])
        d.executemany('INSERT OR IGNORE INTO giao_viec_nguoi VALUES(?,?,?,?,?)', [(v['id'], 'chia', i, u['id'], bay_gio()) for i in ng if i not in co] + [(v['id'], 'phong', p['id'], u['id'], bay_gio()) for p in noi])
        ids = [*dict.fromkeys([p['id'] for p in noi] + [phong_rieng(d, u['id'], i) for i in ng])]
        for pid in ids:
            T.ghi_tin(d, pid, u['id'], f"Chia sẻ việc V{v['id']}: {v['ten']}" + (f'\n{kem}' if kem else ''), chuyen=the)
        G._buoc(d, v['id'], u['id'], 'chia', ', '.join((['nhóm chat'] if noi else []) + [n['ten'] for n in muc_tieu.nguoi(set(ng)).values()])[:300])
    T.danh_thuc({i for pid in ids for i in T.nguoi_trong(pid)})
    return {'so': len(ids)}


@route('POST', '/tt/api/viec/chia/bo')
def bo_chia(x):
    """{id, loai: chia | phong, ma}: thôi cho xem."""
    from . import giao_viec as G
    b = x.body
    v = G._mot(x, b.get('id'))
    if not _chia_duoc(x.user, v):
        raise Loi('Chỉ người giao, người phụ trách việc và quản lý đổi được', 403)
    if b.get('loai') not in ('chia', 'phong'):
        raise Loi('Yêu cầu chưa đúng')
    with ghi() as d:
        d.execute('DELETE FROM giao_viec_nguoi WHERE viec_id=? AND loai=? AND ma=?', (v['id'], b['loai'], so_nguyen(b.get('ma'), 'Người')))
    return {'ok': True}


def don():
    """Ảnh tải lên rồi bỏ, không việc nào giữ, cũ hơn một ngày thì xóa."""
    return A.don(THU_MUC, lambda: {r[0] for r in nen.db().execute("SELECT DISTINCT nd FROM giao_viec_tep WHERE kieu='anh'")})
