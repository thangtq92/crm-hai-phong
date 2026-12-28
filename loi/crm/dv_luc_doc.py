"""Đọc nguồn lực cho màn: tổng hợp cả dự án, bảng kỹ năng x người, một người. Luật chấm ở dv_luc.py."""
from . import dv_ht as ht, dv_luc as luc, dv_mkt as M
from .core import Loi, cong_ngay, hom_nay, rows
from .dv_luc import BEN, CU_NGAY, TU_LAM


def tong(x):
    """Cả dự án: mỗi kỹ năng trong khung đang có ai làm được, thiếu ở đâu."""
    k, ds = luc.khung(x.db), luc.ca_du_an(x.db)
    so = {t: sum(d['tt'] == t for d in ds) for t in ('trong', 'mot', 'chua', 'thue', 'du')}
    return {'ds': ds, 'so': so | {'tat_ca': len(ds)}, 'luc': k['luc'], 'mau': [dict(zip(('ten', 'mang', 'can'), m)) for m in luc.KHUNG_MAU], 'mang': luc.MANG, 'sua': x.co('nl_sua')}


def bang(x):
    """?loai=dt|u &q= &trang= &moi_trang= : bảng kỹ năng x người của một bên, chia trang theo người."""
    db, loai, tim, (moi, trang) = x.db, x.q.get('loai'), (x.q.get('q') or '')[:60], M.trang(x.q, 8)
    if loai not in BEN:
        raise Loi('Chọn đội của khách hoặc đội mình')
    ten, vai, chuc, tu, cot = ('name', 'role', "''", 'users WHERE active=1', 'lam_id') if loai == 'u' else ('ten', 'vai', 'chuc', 'dv_dt WHERE bo=0', 'dt_lam')
    loc, a = (f' AND instr(bo_dau({ten}),bo_dau(?))>0', [tim]) if tim else ('', [])
    tong_ = db.execute(f'SELECT COUNT(*) FROM {tu}{loc}', a).fetchone()[0]
    ng = rows(db.execute(f"SELECT id,{ten} ten,{vai} vai,{chuc} chuc FROM {tu}{loc} ORDER BY {ten},id LIMIT ? OFFSET ?", (*a, moi, (trang - 1) * moi)))
    viec = dict(db.execute(f'SELECT {cot},COUNT(*) FROM dv_hm WHERE bo=0 AND tt<3 GROUP BY 1').fetchall())
    khung = luc.khung(db)['ds']
    co, cu = {k['ten'] for k in khung}, cong_ngay(hom_nay(), -CU_NGAY)
    het, o, doi = [r for r in luc.diem(db) if r['loai'] == loai and r['ky_nang'] in co], {}, {}
    for r in het:
        o.setdefault(r['ai'], {})[r['ky_nang']] = {i: r[i] for i in ('muc', 'can', 'huong', 'chan')} | {'cu': r['ngay'] < cu, 'hd': bool(r['co_bang'])}
        d = doi.setdefault(r['ky_nang'], {'so': 0, 'lam': 0, 'cao': 0})
        doi[r['ky_nang']] = {'so': d['so'] + 1, 'lam': d['lam'] + (r['muc'] >= TU_LAM), 'cao': max(d['cao'], r['muc'])}
    for n in ng:
        cua = o.get(n['id'], {})
        n |= {'viec': viec.get(n['id'], 0), 'da': len(cua), 'thieu': sum(v['muc'] < v['can'] for v in cua.values()), 'vai': ht.VAI[n['vai']][0] if loai == 'dt' else ''}
    thieu = [r for r in het if r['muc'] < r['can']]
    return {'khung': khung, 'ds': ng, 'o': {n['id']: o.get(n['id'], {}) for n in ng}, 'doi': doi, 'tong': tong_, 'trang': trang, 'moi': moi, 'sua': x.co('nl_sua'),
            'so': {'da': len(o), 'thieu': len(thieu), 'huong': sum(not r['huong'] for r in thieu), 'cu': sum(r['ngay'] < cu for r in het), 'xn': sum(loai == 'dt' and not r['xn'] for r in thieu)}}


def mot(x):
    """?id=dt-5 hoặc u-3: một người, mọi kỹ năng trong khung, kèm bằng chứng và lịch sử chấm."""
    db, (loai, _, ai) = x.db, (x.q.get('id') or '').partition('-')
    ng = luc.nguoi(db, loai, ai)
    co = {r['ky_nang']: r for r in rows(db.execute('SELECT * FROM dv_nl WHERE loai=? AND ai=?', (loai, ng['id'])))}
    cu, ds = cong_ngay(hom_nay(), -CU_NGAY), []
    for k in luc.khung(db)['ds']:
        d, r = {'ky_nang': k['ten'], 'mang': k['mang'], 'can_da': k['can'], 'muc': None, 'can': None, 'updated': ''}, co.get(k['ten'])
        if r:
            d |= {i: r[i] for i in ('muc', 'can', 'bang', 'huong', 'chan', 'xn', 'boi', 'ngay', 'updated')} | {'cu': r['ngay'] < cu, 'tu': loai == 'u' and r['boi'] == r['ai']}
        ds.append(d)
    ls = rows(db.execute("SELECT k.user_id,k.viec,k.nd,k.luc FROM dv_nl n JOIN dv_nk k ON k.loai='nl' AND k.doi_id=n.id WHERE n.loai=? AND n.ai=? ORDER BY k.id DESC LIMIT 60", (loai, ng['id'])))
    viec = db.execute(f"SELECT COUNT(*) FROM dv_hm WHERE bo=0 AND tt<3 AND {'lam_id' if loai == 'u' else 'dt_lam'}=?", (ng['id'],)).fetchone()[0]
    return {'loai': loai, 'ai': ng['id'], 'ten': ng['ten'], 'chuc': ng['chuc'], 'vai': ht.VAI[ng['vai']][0] if loai == 'dt' else '', 'viec': viec, 'ds': ds, 'lich_su': ls, 'sua': x.co('nl_sua')}


def ky_nang(x):
    """?id=tên kỹ năng: ai hai bên biết tới đâu, đơn vị nào đang làm. Để chọn người thay, người kèm."""
    db, ten = x.db, x.q.get('id') or ''
    k = next((i for i in luc.ca_du_an(db) if i['ten'] == ten), None)
    if not k:
        raise Loi('Kỹ năng này không còn trong khung', 404)
    ng = rows(db.execute(f"""SELECT n.loai,n.ai,COALESCE(u.name,t.ten) ten,COALESCE(t.chuc,'') chuc,n.muc,n.can,n.huong,n.chan,n.bang,n.ngay FROM dv_nl n LEFT JOIN users u ON n.loai='u' AND u.id=n.ai LEFT JOIN dv_dt t ON n.loai='dt' AND t.id=n.ai
        WHERE n.ky_nang=? AND {luc.CON_LAM.replace('(loai', '(n.loai').replace('ai IN', 'n.ai IN')} ORDER BY n.muc DESC,ten LIMIT 200""", (ten,)))
    return k | {'nguoi': ng, 'don_vi': rows(db.execute('SELECT id,ten FROM dv_ag WHERE bo=0 AND tt=1 AND mang=? ORDER BY ten LIMIT 20', (k['mang'],)))}
