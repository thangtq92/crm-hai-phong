"""API phối hợp hai bên ở dự án Dịch vụ: đang chờ ai, ai lo mảng nào, người hai bên, ma trận việc. Luật ở dv_phoi.py, dv_phoi_mang.py, dv_ht.py, dv_ma_tran.py."""
from . import dich_vu
from . import dv_ht as H
from . import dv_ma_tran as T
from . import dv_mkt as M
from . import dv_phoi as P
from . import dv_phoi_mang as G
from .core import route


@route('GET', '/api/dv/phoi/cho', quyen='phoi-hop')
def cho(x):
    return P.dang_cho(x)


@route('GET', '/api/dv/phoi/nguoi', quyen='phoi-hop')
def nguoi(x):
    return P.nguoi(x)


@route('GET', '/api/dv/phoi/mang', quyen='phoi-hop')
def mang(x):
    return G.xem(x)


@route('GET', '/api/dv/phoi/dt/mot', quyen='phoi-hop')
def mot_dt(x):
    return P.mot_dt(x, x.q.get('id'))


@route('POST', '/api/dv/phoi/dt', quyen='dt_moi')
def luu_dt(x):
    """{ten, chuc, vai, phan, ma_gui} → {id}. Sửa thì thêm id, updated."""
    return M.mot_lan(x, 'dt', lambda: {'id': H.luu_dt(x.db, x.user, x.body)})


@route('POST', '/api/dv/phoi/dt/bo', quyen='dt_moi')
def bo_dt(x):
    H.bo_dt(x, dich_vu.TEN_KHACH)


@route('GET', '/api/dv/phoi/ma-tran', quyen='phoi-hop')
def ma_tran(x):
    return T.xem(x.db) | {'sua': x.co('hm_giao')}


@route('POST', '/api/dv/phoi/ma-tran', quyen='hm_giao')
def luu_ma_tran(x):
    """{hang: [{ten, o: {cột: L|D|G|B}}], updated} hoặc {mau: true, updated} → {updated}"""
    return {'updated': T.luu(x.db, x.user, x.body)}
