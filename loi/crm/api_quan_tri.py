"""API phần Quản trị trên Dashboard. Cách đếm nằm ở quan_tri.py, phần quảng cáo ở luật của dự án."""
import copy

from . import du_an, quan_tri
from .api_don import loc_don
from .bc_chung import _ky, _ky_truoc, thieu_truoc
from .core import route


@route('GET', '/api/dashboard/quan_tri', quyen='dashboard', nho_ca=True)
def xem(x):
    """{co: False} khi dự án không bật hoặc người gọi chỉ xem được số của mình. Thiếu quyền phần nào thì phần đó là None."""
    luat = du_an.luat()
    if not luat.dashboard_quan_tri or not x.co('xem_het'):
        return {'co': False}
    tu, den, so = _ky(x.q)
    truoc = _ky_truoc(tu, den, so)
    y = copy.copy(x)
    y.q = {'no': '1', 'chi_id': '1'}  # đúng bộ lọc của màn Đơn hàng khi bấm Nợ hàng, mọi ngày
    no, nguoi = quan_tri.no_hang(x.db, loc_don(y)) if x.co('don') else (None, {})
    return dict(co=True, tu=tu, den=den, truoc=truoc, thieu=thieu_truoc(tu, den, truoc[0]), sale=quan_tri.sale(x.db, tu, den, truoc, nguoi), no=no, thang=quan_tri.thang(x.db, den),
                ads=luat.ads_quan_tri(x.db, tu, den, truoc) if luat.quyen_ads_ma and x.co(*luat.quyen_ads_ma) else None)
