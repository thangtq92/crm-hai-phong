"""Tài liệu kỹ thuật trong Kho tri thức: bản vẽ, thông số, chứng chỉ, hướng dẫn, theo nhóm thiết bị và phiên bản. API ở api_dv_bc.py, nhập từ bảng cũ ở dv_nhap.py.

tt nói tài liệu được dùng tới đâu. Mặc định là chờ xác nhận: chưa ai xác nhận thì không đưa ra ngoài."""
from . import core, dv_loc_ky, dv_mkt as M
from .core import Loi, chuoi, doc_int, doc_ngay, nhat_ky, one, rows, sua

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_tl_kt(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, nhom TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', phien_ban TEXT NOT NULL DEFAULT '', ngay TEXT NOT NULL DEFAULT '', tt TEXT NOT NULL DEFAULT 'cho',
  ghi_chu TEXT NOT NULL DEFAULT '', boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS dvtk_loc ON dv_tl_kt(bo, tt, nhom);
"""
M.BANG['kt'] = ('dv_tl_kt', 'tài liệu kỹ thuật')
TT = {'cong_khai': 'Dùng công khai', 'noi_bo': 'Chỉ nội bộ', 'cho': 'Chờ xác nhận'}
DAY = 5000


def dem(db):
    return db.execute('SELECT COUNT(*) FROM dv_tl_kt WHERE bo=0').fetchone()[0]


def ds(x):
    """?q= &nhom= &tt= &tg=<kỳ, theo ngày tài liệu> &trang= &moi_trang= → {ds, tong, trang, moi, so {tt: số}, nhom [], sua}"""
    q, dk, a = x.q, ['bo=0'], []
    if t := chuoi(q.get('q'), 80):
        dk.append('(instr(bo_dau(ten),bo_dau(?))>0 OR instr(bo_dau(ghi_chu),bo_dau(?))>0)')
        a += [t, t]
    if q.get('nhom'):
        dk.append('nhom=?')
        a.append(chuoi(q['nhom'], 80))
    k, ak = dv_loc_ky.loc(q, 'ngay')
    dk[0], a = dk[0] + k, ak + a
    so = dict(x.db.execute(f"SELECT tt,COUNT(*) FROM dv_tl_kt WHERE {' AND '.join(dk)} GROUP BY 1", a).fetchall())
    if q.get('tt'):
        dk.append('tt=?')
        a.append(M.doc_chon(q['tt'], TT, 'Trạng thái'))
    (moi, trang), o = M.trang(q), ' AND '.join(dk)
    return {'ds': rows(x.db.execute(f'SELECT id,ten,nhom,link,phien_ban,ngay,tt,ghi_chu,boi,updated FROM dv_tl_kt WHERE {o} ORDER BY nhom=\'\',nhom,ten,id LIMIT ? OFFSET ?', (*a, moi, (trang - 1) * moi))),
            'tong': x.db.execute(f'SELECT COUNT(*) FROM dv_tl_kt WHERE {o}', a).fetchone()[0], 'trang': trang, 'moi': moi, 'so': {k: so.get(k, 0) for k in TT},
            'nhom': [r[0] for r in x.db.execute("SELECT DISTINCT nhom FROM dv_tl_kt WHERE bo=0 AND nhom<>'' ORDER BY nhom LIMIT 200")], 'sua': x.co('tri_sua')}


def luu(x, b):
    from .dich_vu import doc_link
    db = x.db
    cu = M.lay(db, 'kt', b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Tài liệu')
    d = dict(ten=chuoi(b.get('ten'), 200), nhom=' '.join(chuoi(b.get('nhom'), 80).split()), link=doc_link(b.get('link'), 'Link tài liệu'), phien_ban=chuoi(b.get('phien_ban'), 40), ngay=doc_ngay(b.get('ngay'), 'Ngày tài liệu', False),
             tt=M.doc_chon(b.get('tt') or 'cho', TT, 'Trạng thái'), ghi_chu=chuoi(b.get('ghi_chu'), 4000))
    if not d['ten']:
        raise Loi('Nhập tên tài liệu')
    if d['tt'] == 'cong_khai' and not d['link']:
        raise Loi('Tài liệu dùng công khai phải có link bản gốc')
    if not cu and dem(db) >= DAY:
        raise Loi('Kho đã đầy 5.000 tài liệu. Bỏ bớt tài liệu cũ')
    i = M.ghi(db, 'kt', cu, d, x.user['id'])
    nhat_ky(db, x.user['id'], f"{'Sửa' if cu else 'Thêm'} tài liệu kỹ thuật", d['ten'])
    return i


def bo(x, b):
    r = one(x.db.execute('SELECT id,ten FROM dv_tl_kt WHERE id=? AND bo=0', (doc_int(b.get('id'), 'Mã'),)))
    if not r:
        raise Loi('Không có tài liệu này', 404)
    sua(x.db, 'dv_tl_kt', r['id'], dict(bo=1))
    nhat_ky(x.db, x.user['id'], 'Bỏ tài liệu kỹ thuật', r['ten'])
