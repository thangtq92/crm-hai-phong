"""API chỉ số tháng của dự án Dịch vụ. Luật ở dv_kpi.py."""
from . import dv_cs, dv_ky
from . import dv_kpi as kpi
from . import dv_mkt as M
from .core import bo_dau, hom_nay, route


@route('GET', '/api/dv/kpi', quyen='kpi')
def ds(x):
    """?thang=YYYY-MM → {thang, nay, so_tuan, tuan_xong, ngay_cuoi [ngày cuối từng tuần], ds, thang_ds [6 tháng], co_truoc, sua, nhap [mã chỉ số được nhập]}.
    Mỗi chỉ số: so {tuần: số}, thuc, dat, can, muc_do, chu, thieu, xu_huong [6 tháng], ho_so, vd, doi_muc, do_lien (xem dv_cs.kem, dv_ky.tong_hop)."""
    th, nay = kpi.doc_thang(x.q.get('thang')), hom_nay()
    d = kpi.thang(x.db, th, nay)
    ths, xh = kpi.xu_huong(x.db, th)
    truoc = dv_ky.cham_truoc(x.db, th, nay) if any(k['muc_do'] == 'do' for k in d) else {}
    for k in dv_cs.kem(x, d):
        k['xu_huong'] = xh.get(bo_dau(k['ten']))
        k['do_lien'] = 0 if k['muc_do'] != 'do' else 1 + (truoc.get(bo_dau(k['ten'])) == 'do')
    ghi, minh = x.co('ghi'), x.user['id']
    return {'thang': th, 'nay': nay, 'so_tuan': kpi.so_tuan(th), 'tuan_xong': kpi.tuan_xong(th, nay), 'ngay_cuoi': [kpi.cuoi_tuan(th, t) for t in range(1, kpi.so_tuan(th) + 1)], 'ds': d, 'thang_ds': ths,
            'co_truoc': kpi.co_truoc(x.db, th), 'sua': x.co('hm_giao'),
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
