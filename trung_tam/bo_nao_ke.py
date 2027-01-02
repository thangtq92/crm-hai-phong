"""Phần làm việc trên Bản đồ bộ não: gom mọi bản đồ được xem, việc nào làm trước, quý nào, đã giao ai. Nội dung bản đồ vẫn đọc từ Claude (bo_nao.py), ở đây chỉ giữ lựa chọn của người dùng:
ghim ưu tiên hoặc để sau, quý đã chọn, phiếu giao việc đã nối, tên và đích từng chặng. Luật chấm ở bo_nao_uu.py."""
import json

from . import bo_nao, bo_nao_kn, bo_nao_uu as U, du_an, muc_tieu, nen
from . import ns_nen as N
from .nen import Loi, bay_gio, chuoi, ghi, nhat_ky, route, so_nguyen

SCHEMA = """
CREATE TABLE IF NOT EXISTS bo_nao_ke(ma TEXT NOT NULL, muc TEXT NOT NULL, ghim INTEGER NOT NULL DEFAULT 0, chang TEXT NOT NULL DEFAULT '', viec_id INTEGER, ai INTEGER NOT NULL, luc TEXT NOT NULL, PRIMARY KEY(ma,muc)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS bo_nao_chang(ma TEXT NOT NULL, quy TEXT NOT NULL, ten TEXT NOT NULL, dich TEXT NOT NULL, ai INTEGER NOT NULL, luc TEXT NOT NULL, PRIMARY KEY(ma,quy)) WITHOUT ROWID;
"""
CHUNG = '*'  # chặng của cả công ty, không thuộc riêng bản đồ nào


def khoi_tao():
    bo_nao.khoi_tao()
    nen.db().executescript(SCHEMA)
    bo_nao_kn.dong_bo()


# ---------- Gom ----------
def _ke(d, ma=None):
    kq = {}
    for r in d.execute('SELECT * FROM bo_nao_ke' + (' WHERE ma=?' if ma else ''), (ma,) if ma else ()):
        kq.setdefault(r['ma'], {})[r['muc']] = dict(r)
    return kq


def _viec(d, ke, nay):
    """Phiếu đã nối: {id: {id, ten, tt, han, tre, ai}}. Phiếu đã hủy coi như chưa giao."""
    ids = sorted({k['viec_id'] for b in ke.values() for k in b.values() if k['viec_id']})
    kq = {}
    for i in range(0, len(ids), 500):
        lo = ids[i:i + 500]
        for r in d.execute(f"SELECT v.id,v.ten,v.tt,v.han,t.ten ai FROM giao_viec v JOIN tai_khoan t ON t.id=v.ai WHERE v.bo=0 AND v.id IN({','.join('?' * len(lo))})", lo):
            kq[r['id']] = dict(r) | {'tre': r['tt'] < 2 and r['han'] < nay}
    return kq


def _gan(b, nay, ke, viec):
    """Gắn phần xếp hạng vào từng mục (khóa uu)."""
    x = U.xep(b, nay, ke, viec)
    for v in b['vung']:
        for m in v['muc']:
            if m['id'] in x:
                m['uu'] = x[m['id']]
    return b


def _chang(d, ban, chu):
    """{mã bản đồ hoặc '*': {quý: {ten, dich, de}}}. de: đề xuất đi kèm bản đồ, người dùng chưa sửa."""
    kq = {b['ma']: {c['quy']: {'ten': c['ten'], 'dich': c['dich'], 'de': True} for c in b.pop('chang', [])} for b in ban}
    if chu:
        kq[CHUNG] = {}
    for r in d.execute('SELECT ma,quy,ten,dich FROM bo_nao_chang'):
        if r['ma'] in kq:
            kq[r['ma']][r['quy']] = {'ten': r['ten'], 'dich': r['dich'], 'de': False}
    return kq


def _okr(d, quy):
    """Mục tiêu của từng quý kèm phần trăm: {quý: [{id, ten, p}]}. Ai vào Trung tâm cũng thấy phần này ở màn Mục tiêu."""
    cho = ','.join('?' * len(quy))
    p = {}
    for k in d.execute(f'{muc_tieu.COT} AND m.quy IN({cho})', quy):
        p.setdefault(k['muc_tieu_id'], []).append(muc_tieu.phan_tram(k))
    kq = {q: [] for q in quy}
    for r in d.execute(f"SELECT id,quy,ten FROM muc_tieu WHERE bo=0 AND cap IN('cty','da') AND quy IN({cho}) ORDER BY id", quy):
        co = [i for i in p.get(r['id'], []) if i is not None]
        kq[r['quy']].append({'id': r['id'], 'ten': r['ten'], 'p': round(sum(co) / len(co)) if co else None})
    return kq


def _ban(d, duoc, ma=None):
    return [{'ma': r['ma'], 'ten': r['ten'], 'luc': r['luc'], 'link': r['link'], 'logo': f"/tt/logo/{r['ma']}" if du_an.logo(r['ma']) else '', **json.loads(r['nd'])}
            for r in d.execute('SELECT * FROM bo_nao' + (' WHERE ma=?' if ma else '') + ' ORDER BY thu_tu,ma', (ma,) if ma else ()) if duoc(r['ma'])]


@route('GET', '/tt/api/bo-nao/het', vai=('lanh_dao',))
def het(x):
    """Mọi bản đồ người này được xem, đã xếp ưu tiên và quý. Số bản đồ tối đa 30, mỗi bản tối đa 150 mục nên trả một lần."""
    nay, chu = N.nay(), x.la('chu')
    ban, ke = _ban(x.db, bo_nao._duoc(x)), _ke(x.db)
    viec, quy = _viec(x.db, ke, nay), U.cac_quy(nay)
    for b in ban:
        _gan(b, nay, ke.get(b['ma'], {}), viec)
        if b['ma'] == bo_nao_kn.MA:
            b['tom'] = bo_nao_kn.tom()
        if not chu:
            bo_nao.giau_goc(b)
    return {'nay': nay, 'quy': quy, 'chang': _chang(x.db, ban, chu), 'ban': ban, 'okr': _okr(x.db, quy), **bo_nao.tinh_trang()}


# ---------- Người dùng chọn ----------
def _mot(x):
    """Bản đồ và mục người này được đụng. Không có và không được xem trả như nhau."""
    ma, muc = chuoi(x.body.get('ma'), 40), chuoi(x.body.get('muc'), 40)
    ds = _ban(x.db, bo_nao._duoc(x), ma) if ma else []
    m = next((m for b in ds for v in b['vung'] for m in v['muc'] if m['id'] == muc), None)
    if not m:
        raise Loi('Không tìm thấy mục này', 404)
    return ds[0], m


def _luu(x, b, m, **k):
    """Ghi lựa chọn rồi trả phần xếp hạng mới của cả bản đồ (đổi một mục có thể đẩy mục khác sang quý khác)."""
    with ghi() as d:
        d.execute('INSERT OR IGNORE INTO bo_nao_ke(ma,muc,ai,luc) VALUES(?,?,?,?)', (b['ma'], m['id'], x.user['id'], bay_gio()))
        for cot in ('ghim', 'chang', 'viec_id'):
            if cot in k:
                d.execute(f'UPDATE bo_nao_ke SET {cot}=?,ai=?,luc=? WHERE ma=? AND muc=?', (k[cot], x.user['id'], bay_gio(), b['ma'], m['id']))
        d.execute("DELETE FROM bo_nao_ke WHERE ma=? AND muc=? AND ghim=0 AND chang='' AND viec_id IS NULL", (b['ma'], m['id']))
    nay, ke = N.nay(), _ke(x.db, b['ma'])
    return {'ma': b['ma'], 'xep': U.xep(b, nay, ke.get(b['ma'], {}), _viec(x.db, ke, nay))}


def _quy(v, them=()):
    if v not in (*U.cac_quy(N.nay()), *them):
        raise Loi('Quý chưa đúng')
    return v


@route('POST', '/tt/api/bo-nao/ke', vai=('lanh_dao',))
def dat_ke(x):
    """{ma, muc, ghim?: 1 ưu tiên, -1 để sau, 0 theo gợi ý; chang?: '2027-1', 'sau', '' theo gợi ý}"""
    b, m = _mot(x)
    k = {}
    if 'ghim' in x.body:
        k['ghim'] = x.body['ghim']
        if type(k['ghim']) is not int or k['ghim'] not in (-1, 0, 1):
            raise Loi('Mức ưu tiên chưa đúng')
    if 'chang' in x.body:
        k['chang'] = _quy(x.body['chang'], (U.SAU, ''))
    if not k:
        raise Loi('Chưa chọn gì để lưu')
    return _luu(x, b, m, **k)


@route('POST', '/tt/api/bo-nao/noi-viec', vai=('lanh_dao',))
def noi_viec(x):
    """{ma, muc, viec_id}: nối phiếu giao việc vừa tạo vào mục. viec_id 0 là bỏ nối, phiếu vẫn còn ở Giao việc."""
    b, m = _mot(x)
    i = 0 if x.body.get('viec_id') == 0 else so_nguyen(x.body.get('viec_id'), 'Phiếu')
    if i and not x.db.execute('SELECT 1 FROM giao_viec WHERE id=? AND bo=0', (i,)).fetchone():
        raise Loi('Không tìm thấy phiếu việc này', 404)
    return _luu(x, b, m, viec_id=i or None)


@route('POST', '/tt/api/bo-nao/chang', vai=('lanh_dao',))
def dat_chang(x):
    """{ma, quy, ten, dich}: đặt tên và đích một chặng. ma '*' là chặng của cả công ty, chỉ Chủ hệ thống. Bỏ trống cả hai thì về đề xuất ban đầu."""
    ma, quy = chuoi(x.body.get('ma'), 40), _quy(x.body.get('quy'))
    ten, dich = chuoi(x.body.get('ten'), 80), chuoi(x.body.get('dich'), 500)
    if not (x.la('chu') if ma == CHUNG else _ban(x.db, bo_nao._duoc(x), ma) if ma else False):
        raise Loi('Không tìm thấy bản đồ này', 404)
    if dich and not ten:
        raise Loi('Ghi tên chặng')
    with ghi() as d:
        if ten:
            d.execute('INSERT OR REPLACE INTO bo_nao_chang VALUES(?,?,?,?,?,?)', (ma, quy, ten, dich, x.user['id'], bay_gio()))
        else:
            d.execute('DELETE FROM bo_nao_chang WHERE ma=? AND quy=?', (ma, quy))
        nhat_ky(x.user['id'], 'Đặt chặng trên roadmap', f'{quy}: {ten}' if ten else quy)
    ban = _ban(x.db, bo_nao._duoc(x), None if ma == CHUNG else ma)
    return {'ma': ma, 'chang': _chang(x.db, ban, x.la('chu'))[ma]}
