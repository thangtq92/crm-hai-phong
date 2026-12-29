"""Các câu đọc của bảng sản xuất nội dung. Gọi từ api_dv_sx.py."""
from . import dv_mkt as M, dv_sx as sx
from .core import Loi, chuoi, doc_int, hom_nay, one, rows

COT = 'SELECT s.id,s.loai,s.ten,s.tt,s.xong,s.nd,s.hm_id,s.lam_id,s.lam2_id,s.dang_id,s.duyet_id,s.boi,s.tu,s.han,s.ngay,s.xong_ngay,s.tra,s.gui_luc,s.khach_ten,s.updated FROM dv_sx s'
MOI_COT = 20


def _cho(loai):
    return ','.join(str(i) for i, b in enumerate(sx.LOAI[loai]['buoc']) if b[1] == 'duyet')


def _tre(loai):
    return f"s.xong=0 AND (s.han<>'' AND s.han<? AND s.tt NOT IN({_cho(loai)}) OR s.ngay<>'' AND s.ngay<?)"


def _dk(x):
    q, (dk, a), loai = x.q, sx.pham_vi(x), sx.doc_loai(x.q.get('loai') or 'web')
    dk += ' AND s.loai=?'
    a.append(loai)
    if t := chuoi(q.get('q'), 80):
        dk += ' AND (instr(bo_dau(s.ten),bo_dau(?))>0 OR instr(bo_dau(s.nd),bo_dau(?))>0)'
        a += [t, t]
    if q.get('ai'):
        dk += ' AND ? IN(s.lam_id,s.lam2_id,s.dang_id,s.duyet_id)'
        a.append(x.user['id'] if q['ai'] == 'toi' else doc_int(q['ai'], 'Người làm'))
    return loai, dk, a


def _so(x, loai, dk, a):
    nay = hom_nay()
    return one(x.db.execute(f"""SELECT COUNT(*) tong, COALESCE(SUM(s.xong=0 AND s.tt NOT IN({_cho(loai)})),0) lam, COALESCE(SUM(s.tt IN({_cho(loai)})),0) cho, COALESCE(SUM(s.xong),0) xong,
        COALESCE(SUM({_tre(loai)}),0) tre, COALESCE(SUM(s.xong=0 AND s.lam_id IS NULL AND s.lam2_id IS NULL),0) chua FROM dv_sx s WHERE {dk}""", (nay, nay, *a)))


def ds(x):
    """?loai= &q= &ai=<id>|toi &tt=0..n|lam|cho|xong|tre|chua &trang= &moi_trang= → {ds, tong, trang, moi, so {tong, lam, cho, xong, tre, chua}}"""
    loai, dk, a = _dk(x)
    so, tt, nay = _so(x, loai, dk, a), x.q.get('tt') or '', hom_nay()
    loc = {'': '1', 'lam': f's.xong=0 AND s.tt NOT IN({_cho(loai)})', 'cho': f's.tt IN({_cho(loai)})', 'xong': 's.xong=1', 'tre': _tre(loai), 'chua': 's.xong=0 AND s.lam_id IS NULL AND s.lam2_id IS NULL'}.get(tt)
    if loc is None:
        loc = 's.tt=?'
        a.append(doc_int(tt, 'Bước', 0, len(sx.LOAI[loai]['buoc']) - 1))
    elif tt == 'tre':
        a += [nay, nay]
    moi, trang = M.trang(x.q)
    n = x.db.execute(f'SELECT COUNT(*) FROM dv_sx s WHERE {dk} AND {loc}', a).fetchone()[0]
    d = rows(x.db.execute(f"{COT} WHERE {dk} AND {loc} ORDER BY s.xong, s.han='', s.han, s.xong_ngay DESC, s.id LIMIT ? OFFSET ?", (*a, moi, (trang - 1) * moi)))
    return {'ds': sx.them(x, d), 'tong': n, 'trang': trang, 'moi': moi, 'so': so}


def bang(x):
    """Mỗi bước một cột, mỗi cột 20 mục. ?cot=&tu= lấy tiếp một cột."""
    loai, dk, a = _dk(x)
    cot, kq = x.q.get('cot'), {}
    so = dict(x.db.execute(f'SELECT s.tt,COUNT(*) FROM dv_sx s WHERE {dk} GROUP BY 1', a).fetchall())
    for i in range(len(sx.LOAI[loai]['buoc'])):
        if cot in (None, str(i)):
            tu = doc_int(x.q.get('tu') or 0, 'Dòng', 0, 10**5) if cot else 0
            d = rows(x.db.execute(f"{COT} WHERE {dk} AND s.tt=? ORDER BY s.xong_ngay DESC, s.han='', s.han, s.id LIMIT ? OFFSET ?", (*a, i, MOI_COT, tu)))
            kq[str(i)] = {'so': so.get(i, 0), 'ds': sx.them(x, d)}
    if not kq:
        raise Loi('Cột không hợp lệ')
    return {'cot': kq, 'so': _so(x, loai, dk, a)}


def mot(x):
    s = sx.lay(x, x.q.get('id'))
    h = one(x.db.execute('SELECT ten FROM dv_hm WHERE id=? AND bo=0', (s['hm_id'],))) or {}
    s.pop('bo')
    return sx.them(x, [s])[0] | {'hm': h.get('ten'), 'lich_su': M.ds_nk(x.db, 'sx', s['id'])}


def khai(x):
    """Các loại kèm số mục còn mở, cho hàng nút chọn loại."""
    dk, a = sx.pham_vi(x)
    mo = dict(x.db.execute(f'SELECT s.loai,SUM(s.xong=0) FROM dv_sx s WHERE {dk} GROUP BY 1', a).fetchall())
    return {'ds': [k | {'mo': mo.get(k['ma'], 0)} for k in sx.khai()]}
