"""API phần Quản trị trên Dashboard. Cách đếm nằm ở quan_tri.py, phần quảng cáo ở luật của dự án."""
import copy

from . import du_an, quan_tri
from .api_don import loc_don
from .bc_chung import _ky, _ky_truoc, thieu_truoc
from .core import route


def _di(x, tu, den):
    """Số đơn, số tiền của các đơn rời kho trong kỳ: đúng bộ lọc Ngày đi đơn của màn Đơn hàng, kể cả đơn sau đó bị hoàn."""
    y = copy.copy(x)
    y.q = {'ngay_theo': 'di', 'tu': tu, 'den': den, 'chi_id': '1'}
    nhom = loc_don(y).moi_muc
    return dict(don=sum(g[2] for g in nhom), tien=sum(g[3] for g in nhom))


def _chot(luat, db, tu, den, truoc):
    """Doanh số chốt của kỳ này, kỳ trước: {nay, truoc} mỗi phần {tien, don, hoan_tien, hoan_don}. None khi dự án không khai doanh_so_chot."""
    ky = [luat.doanh_so_chot(db, *k) for k in ((tu, den), truoc)]
    return None if ky[0] is None else dict(zip(('nay', 'truoc'), ({k: sum(n[k] for n in t.values()) for k in ('tien', 'don', 'hoan_tien', 'hoan_don')} for t in ky)))


@route('GET', '/api/dashboard/quan_tri', quyen='dashboard', nho_ca=True)
def xem(x):
    """{co: False} khi dự án không bật hoặc người gọi chỉ xem được số của mình. Thiếu quyền phần nào thì phần đó là None."""
    luat = du_an.luat()
    if not luat.dashboard_quan_tri or not x.co('xem_het'):
        return {'co': False}
    tu, den, so = _ky(x.q)
    truoc = _ky_truoc(tu, den, so, bool(x.q.get('theo_ky')))
    y = copy.copy(x)
    y.q = {'no': '1', 'chi_id': '1'}  # đúng bộ lọc của màn Đơn hàng khi bấm Nợ hàng, mọi ngày
    no, nguoi = quan_tri.no_hang(x.db, loc_don(y)) if x.co('don') else (None, {})
    sale, thang, ads = quan_tri.sale(x.db, tu, den, truoc, nguoi), quan_tri.thang(x.db, den), None
    if luat.quyen_ads_ma and x.co(*luat.quyen_ads_ma):
        ads = luat.ads_quan_tri(x.db, tu, den, truoc)
    return dict(co=True, tu=tu, den=den, truoc=truoc, thieu=thieu_truoc(tu, den, truoc[0]), sale=sale, chot=_chot(luat, x.db, tu, den, truoc), no=no, di=dict(nay=_di(x, tu, den), truoc=_di(x, *truoc)) if x.co('don') else None, thang=thang, ads=ads)
