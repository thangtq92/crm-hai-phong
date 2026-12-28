"""API rủi ro, vấn đề, cuộc họp của dự án Dịch vụ. Luật ở dv_rr.py."""
from . import dv_mkt as M
from . import dv_rr as rr
from .core import Loi, chuoi, doc_int, hom_nay, one, route, rows


@route('GET', '/api/dv/rr', quyen='rui-ro')
def ds(x):
    """?q= &loai=rr|vd &tt=0..2|mo|cao|tre &kha= &anh= &trang= &moi_trang= → {ds, tong, trang, moi, so {mo, cao, tre, xong, rr, vd}, o {"kha-anh": số rủi ro đang mở}}"""
    q, (dk, a) = x.q, rr.pham_vi(x)
    if t := chuoi(q.get('q'), 80):
        dk += ' AND instr(bo_dau(r.ten),bo_dau(?))>0'
        a.append(t)
    nay = hom_nay()
    so = one(x.db.execute(f"""SELECT COALESCE(SUM(r.tt<2),0) mo, COALESCE(SUM(r.tt<2 AND {rr.DIEM}>=?),0) cao, COALESCE(SUM(r.tt<2 AND r.han<>'' AND r.han<?),0) tre, COALESCE(SUM(r.tt=2),0) xong,
        COALESCE(SUM(r.tt<2 AND r.loai='rr'),0) rr, COALESCE(SUM(r.tt<2 AND r.loai='vd'),0) vd FROM dv_rr r WHERE {dk}""", (rr.CAO, nay, *a)))
    o = {f'{r[0]}-{r[1]}': r[2] for r in x.db.execute(f"SELECT CASE r.loai WHEN 'vd' THEN 5 ELSE r.kha END,r.anh,COUNT(*) FROM dv_rr r WHERE {dk} AND r.tt<2 GROUP BY 1,2", a)}
    if q.get('loai'):
        dk += ' AND r.loai=?'
        a.append(M.doc_chon(q['loai'], rr.LOAI, 'Loại'))
    tt = q.get('tt') or ''
    if tt in ('mo', 'cao', 'tre'):
        dk += ' AND r.tt<2'
        if tt == 'cao':
            dk += f' AND {rr.DIEM}>=?'
            a.append(rr.CAO)
        elif tt == 'tre':
            dk += " AND r.han<>'' AND r.han<?"
            a.append(nay)
    elif tt:
        dk += ' AND r.tt=?'
        a.append(doc_int(tt, 'Trạng thái', 0, 2))
    for k, cot in (('kha', "CASE r.loai WHEN 'vd' THEN 5 ELSE r.kha END"), ('anh', 'r.anh')):
        if q.get(k):
            dk += f' AND {cot}=?'
            a.append(doc_int(q[k], 'Mức', 1, 5))
    moi, trang = M.trang(q)
    n = x.db.execute(f'SELECT COUNT(*) FROM dv_rr r WHERE {dk}', a).fetchone()[0]
    d = rows(x.db.execute(f"""SELECT r.id,r.loai,r.ten,r.mo_ta,r.kha,r.anh,r.cach,r.xl_id,r.boi,r.han,r.tt,r.cd_id,c.ten cd,r.kq,r.xong_luc,r.updated FROM dv_rr r LEFT JOIN dv_cd c ON c.id=r.cd_id AND c.bo=0
        WHERE {dk} ORDER BY r.tt=2, {rr.DIEM} DESC, r.han='', r.han, r.id LIMIT ? OFFSET ?""", (*a, moi, (trang - 1) * moi)))
    return {'ds': rr.them(x, d), 'tong': n, 'trang': trang, 'moi': moi, 'so': so, 'o': o}


@route('GET', '/api/dv/rr/mot', quyen='rui-ro')
def mot(x):
    r = rr.lay(x, x.q.get('id'))
    c = one(x.db.execute('SELECT ten FROM dv_cd WHERE id=? AND bo=0', (r['cd_id'],))) or {}
    r.pop('bo')
    return rr.them(x, [r])[0] | {'cd': c.get('ten'), 'lich_su': M.ds_nk(x.db, 'rr', r['id'])}


@route('POST', '/api/dv/rr', quyen='rui-ro')
def luu(x):
    return M.mot_lan(x, 'rr', lambda: {'id': rr.luu(x, x.body)})


@route('POST', '/api/dv/rr/tt', quyen='rui-ro')
def tt(x):
    rr.doi_tt(x, x.body)


@route('POST', '/api/dv/rr/loi', quyen='rui-ro')
def loi(x):
    M.loi_ghi(x, 'rr', rr.lay(x, x.body.get('id'))['id'])


@route('POST', '/api/dv/rr/bo', quyen='hm_giao')
def bo(x):
    M.bo(x, 'rr')


@route('GET', '/api/dv/hop', quyen='cuoc-hop')
def hop(x):
    """?q= &trang= &moi_trang= → {ds [{..., viec []}], tong, trang, moi, so {tat_ca, thang, viec, viec_mo}}"""
    q, dk, a = x.q, 'bo=0', []
    if t := chuoi(q.get('q'), 80):
        dk += ' AND (instr(bo_dau(ten),bo_dau(?))>0 OR instr(bo_dau(nd),bo_dau(?))>0 OR instr(bo_dau(quyet),bo_dau(?))>0)'
        a += [t] * 3
    moi, trang = M.trang(q)
    n = x.db.execute(f'SELECT COUNT(*) FROM dv_hop WHERE {dk}', a).fetchone()[0]
    d = rows(x.db.execute(f'SELECT id,ten,ngay,gio,du,nd,quyet,link,updated FROM dv_hop WHERE {dk} ORDER BY ngay DESC,gio DESC,id DESC LIMIT ? OFFSET ?', (*a, moi, (trang - 1) * moi)))
    v = rr.viec_cua(x.db, [h['id'] for h in d]) if d else {}
    for h in d:
        h['viec'] = v.get(h['id'], [])
    so = one(x.db.execute('SELECT COUNT(*) tat_ca, COALESCE(SUM(ngay>=?),0) thang FROM dv_hop WHERE bo=0', (hom_nay()[:7] + '-01',)))
    so |= one(x.db.execute("SELECT COUNT(*) viec, COALESCE(SUM(tt<3),0) viec_mo, COALESCE(SUM(tt<3 AND han<>'' AND han<?),0) viec_tre FROM dv_hm WHERE bo=0 AND hop_id IS NOT NULL", (hom_nay(),)))
    return {'ds': d, 'tong': n, 'trang': trang, 'moi': moi, 'so': so, 'sua': x.co('hm_giao')}


@route('POST', '/api/dv/hop', quyen='hm_giao')
def luu_hop(x):
    def lam():
        i, so = rr.luu_hop(x, x.body)
        return {'id': i, 'so_viec': so}
    return M.mot_lan(x, 'hop', lam)


@route('POST', '/api/dv/hop/viec', quyen='hm_giao')
def viec(x):
    h = M.lay(x.db, 'hop', x.body.get('id'))
    so = rr.viec(x, h['id'], x.body.get('viec'))
    if not so:
        raise Loi('Các việc này đã được tạo từ cuộc họp, hoặc chưa ghi tên việc')
    return {'so': so}


@route('POST', '/api/dv/hop/bo', quyen='hm_giao')
def bo_hop(x):
    """Bỏ biên bản. Hạng mục đã tạo từ cuộc họp vẫn còn trong kế hoạch."""
    M.bo(x, 'hop')
