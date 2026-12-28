"""API chỉ số tháng của dự án Dịch vụ. Luật ở dv_kpi.py."""
from . import dv_kpi as kpi
from . import dv_mkt as M
from .core import hom_nay, route


@route('GET', '/api/dv/kpi', quyen='kpi')
def ds(x):
    """?thang=YYYY-MM → {thang, nay, so_tuan, tuan_xong, ngay_cuoi [ngày cuối từng tuần], ds, thang_ds [6 tháng], co_truoc, sua, nhap [mã chỉ số được nhập]}.
    Mỗi chỉ số: so {tuần: số}, thuc, dat, can, muc_do, chu, thieu, xu_huong [6 tháng]."""
    th, nay = kpi.doc_thang(x.q.get('thang')), hom_nay()
    d = kpi.thang(x.db, th, nay)
    ths, xh = kpi.xu_huong(x.db, th)
    for k in d:
        k['xu_huong'] = xh.get(k['ten'].lower())
    ghi, minh = x.co('ghi'), x.user['id']
    return {'thang': th, 'nay': nay, 'so_tuan': kpi.so_tuan(th), 'tuan_xong': kpi.tuan_xong(th, nay), 'ngay_cuoi': [kpi.cuoi_tuan(th, t) for t in range(1, kpi.so_tuan(th) + 1)], 'ds': d, 'thang_ds': ths,
            'co_truoc': bool(x.db.execute('SELECT 1 FROM dv_kpi WHERE bo=0 AND thang<? LIMIT 1', (th,)).fetchone()), 'sua': x.co('hm_giao'),
            'nhap': [k['id'] for k in d if not k['tu_dem'] and (x.co('hm_giao') or ghi and k['nhap_id'] == minh)]}


@route('POST', '/api/dv/kpi', quyen='hm_giao')
def luu(x):
    return M.mot_lan(x, 'kpi', lambda: {'id': kpi.luu(x.db, x.user, x.body)})


@route('POST', '/api/dv/kpi/so', quyen='kpi')
def so(x):
    return {'so': kpi.nhap(x, x.body)}


@route('POST', '/api/dv/kpi/chep', quyen='hm_giao')
def chep(x):
    return {'so': kpi.chep(x.db, x.user, x.body)}


@route('POST', '/api/dv/kpi/bo', quyen='hm_giao')
def bo(x):
    M.bo(x, 'kpi')
