"""API chiến dịch của dự án Dịch vụ. Luật ở dv_cd.py."""
from . import dv_cd as cd
from . import dv_mkt as M
from .core import Loi, chuoi, doc_int, hom_nay, one, route, rows

COT = 'c.id,c.ten,c.muc_tieu,c.kenh,c.tu,c.den,c.lam_id,c.tt,c.ngan_sach,c.da_chi,c.updated'


@route('GET', '/api/dv/cd', quyen='chien-dich')
def ds(x):
    """?q= &tt=0..3|mo &kenh= &trang= &moi_trang= → {ds, tong, trang, moi, so {tat_ca, chuan_bi, chay, dung, het}, tien {ngan_sach, da_chi, chua_nhap} chỉ khi có hm_giao}"""
    q, (dk, a) = x.q, cd.pham_vi(x)
    if t := chuoi(q.get('q'), 80):
        dk += ' AND instr(bo_dau(c.ten),bo_dau(?))>0'
        a.append(t)
    if q.get('kenh'):
        dk += " AND instr(','||c.kenh||',', ','||?||',')>0"
        a.append(M.doc_chon(q['kenh'], M.KENH, 'Kênh'))
    so = one(x.db.execute(f'SELECT COUNT(*) tat_ca, COALESCE(SUM(c.tt=0),0) chuan_bi, COALESCE(SUM(c.tt=1),0) chay, COALESCE(SUM(c.tt=2),0) dung, COALESCE(SUM(c.tt=3),0) het FROM dv_cd c WHERE {dk}', a))
    tien = one(x.db.execute(f'SELECT SUM(c.ngan_sach) ngan_sach, SUM(c.da_chi) da_chi, COALESCE(SUM(c.ngan_sach IS NULL),0) chua_nhap FROM dv_cd c WHERE {dk} AND c.tt<3', a)) if x.co('hm_giao') else None
    tt = q.get('tt') or ''
    if tt == 'mo':
        dk += ' AND c.tt<3'
    elif tt:
        dk += ' AND c.tt=?'
        a.append(doc_int(tt, 'Trạng thái', 0, 3))
    moi, trang = M.trang(q, 12)
    n = x.db.execute(f'SELECT COUNT(*) FROM dv_cd c WHERE {dk}', a).fetchone()[0]
    d = rows(x.db.execute(f"SELECT {COT} FROM dv_cd c WHERE {dk} ORDER BY CASE c.tt WHEN 1 THEN 0 WHEN 0 THEN 1 ELSE c.tt END, c.den='', c.den, c.id LIMIT ? OFFSET ?", (*a, moi, (trang - 1) * moi)))
    return {'ds': cd.day_du(x, d), 'tong': n, 'trang': trang, 'moi': moi, 'so': so, 'tien': tien, 'sua': x.co('hm_giao')}


@route('GET', '/api/dv/cd/chon', quyen=('chien-dich', 'lich-noi-dung', 'rui-ro'))
def chon(x):
    """Tên chiến dịch đang mở, cho các ô chọn."""
    dk, a = cd.pham_vi(x)
    return {'ds': rows(x.db.execute(f'SELECT c.id,c.ten FROM dv_cd c WHERE {dk} AND c.tt<3 ORDER BY c.ten LIMIT 200', a))}


@route('GET', '/api/dv/cd/mot', quyen='chien-dich')
def mot(x):
    dk, a = cd.pham_vi(x)
    c = one(x.db.execute(f'SELECT c.* FROM dv_cd c WHERE c.id=? AND {dk}', (doc_int(x.q.get('id'), 'Mã'), *a)))
    if not c:
        raise Loi('Không có chiến dịch này, hoặc bạn không được xem', 404)
    cd.day_du(x, [c])
    het, minh = x.co('xem_het'), x.user['id']
    loc_hm, loc_bai, m = ('', '', []) if het else (' AND h.lam_id=?', ' AND viet_id=?', [minh])
    return c | {'ds_hm': rows(x.db.execute(f"SELECT h.id,h.ten,h.lam_id,h.lam_ngoai,h.han,h.tt,h.tt<3 AND h.han<>'' AND h.han<? tre,h.tt=0 AND h.lam_id IS NULL AND h.lam_ngoai='' chua FROM dv_hm h WHERE h.bo=0 AND h.cd_id=?{loc_hm} ORDER BY h.tt=3,h.han='',h.han LIMIT 60", (hom_nay(), c['id'], *m))),
                'ds_bai': rows(x.db.execute(f"SELECT id,ten,kenh,ngay,gio,tt,viet_id FROM dv_bai WHERE bo=0 AND cd_id=?{loc_bai} ORDER BY ngay='',ngay,gio LIMIT 60", (c['id'], *m))), 'lich_su': M.ds_nk(x.db, 'cd', c['id'])}


@route('POST', '/api/dv/cd', quyen='hm_giao')
def luu(x):
    return M.mot_lan(x, 'cd', lambda: {'id': cd.luu(x.db, x.user, x.body)})


@route('POST', '/api/dv/cd/so', quyen='chien-dich')
def so(x):
    cd.ghi_so(x)


@route('POST', '/api/dv/cd/loi', quyen='chien-dich')
def loi(x):
    dk, a = cd.pham_vi(x)
    i = doc_int(x.body.get('id'), 'Mã')
    if not x.db.execute(f'SELECT 1 FROM dv_cd c WHERE c.id=? AND {dk}', (i, *a)).fetchone():
        raise Loi('Không có chiến dịch này, hoặc bạn không được xem', 404)
    M.loi_ghi(x, 'cd', i)


@route('POST', '/api/dv/cd/bo', quyen='hm_giao')
def bo(x):
    """Bỏ chiến dịch. Hạng mục và bài vẫn còn, chỉ thôi gắn."""
    c = M.bo(x, 'cd')
    x.db.execute('UPDATE dv_hm SET cd_id=NULL WHERE cd_id=?', (c['id'],))
    x.db.execute('UPDATE dv_bai SET cd_id=NULL WHERE cd_id=?', (c['id'],))
    x.db.execute('UPDATE dv_rr SET cd_id=NULL WHERE cd_id=?', (c['id'],))
