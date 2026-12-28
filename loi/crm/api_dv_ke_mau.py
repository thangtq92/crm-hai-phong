"""API kế hoạch marketing có sẵn. Nội dung và luật ở dv_ke_mau.py."""
from . import dv_ke_mau as ke
from . import dv_mkt as M
from .core import route


@route('GET', '/api/dv/ke-mau', quyen='hm_giao')
def ds(x):
    return {'ds': ke.ds(), 'phan': ke.PHAN}


@route('POST', '/api/dv/ke-mau', quyen='hm_giao')
def ap(x):
    return M.mot_lan(x, 'ke-mau', lambda: ke.ap(x, x.body))
