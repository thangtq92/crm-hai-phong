"""API kế hoạch theo kỳ và danh mục công việc của dự án Dịch vụ. Luật ở dv_ke_ky.py, dv_danh_muc.py."""
from . import api_dich_vu as A, dv_danh_muc as dm, dv_ke_ky as kk, dv_ky_hd as HD, dv_mkt as M
from .core import route


@route('GET', '/api/dv/ke-ky', quyen=A.MAN)
def ky(x):
    """?loai=hd|nam|quy|thang|tuan|ngay &ky=HD-<mã>|2026|2026-Q4|2026-12|2026-W53|2026-12-30 và bộ lọc như /api/dv/hm. hd chỉ có khi người xem mở được Hợp đồng và xem cả dự án; loại hd thì phải có quyền đó. Một ngày thì không đối chiếu điều khoản, vì cam kết tính theo tuần, tháng."""
    if x.q.get('loai') == 'hd':
        HD.can(x)
    d = kk.ky(x.db, A.COT, *A._dk(x), *A.dv.pham_vi(x), x.q.get('loai'), x.q.get('ky'))
    A.nut(x, d['ds'])
    A.nut(x, d['keo'])
    return d | {'hd': kk.doi_chieu(x.db, d['tu'], d['den'], int(d['ky'][3:]) if d['loai'] == 'hd' else None) if d['ky'] and d['loai'] != 'ngay' and x.co('hop-dong') and x.co('xem_het') else None}


@route('GET', '/api/dv/danh-muc', quyen='hm_giao')
def danh_muc(x):
    return dm.xem(x.db)


@route('POST', '/api/dv/danh-muc', quyen='hm_giao')
def luu(x):
    return M.mot_lan(x, 'dm', lambda: {'id': dm.luu(x, x.body)})


@route('POST', '/api/dv/danh-muc/xep', quyen='hm_giao')
def xep(x):
    dm.xep(x.db, x.body)


@route('POST', '/api/dv/danh-muc/bo', quyen='hm_giao')
def bo(x):
    dm.bo(x, x.body)
