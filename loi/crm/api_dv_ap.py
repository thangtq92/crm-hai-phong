"""API Xưởng ấn phẩm của dự án Dịch vụ. Luật ở dv_ap.py, câu đọc ở dv_ap_doc.py. Dùng chung quyền màn với Lịch nội dung. Duyệt, trả lại, gửi sang Claude, chạy lại đi qua /api/dv/tc/luot."""
from . import dv_ap as A, dv_ap_doc as D, dv_ap_goi_y as GY, dv_mkt as M
from .core import route

MAN = 'lich-noi-dung'


@route('GET', '/api/dv/ap/tong', quyen=MAN)
def tong(x):
    return D.tong(x)


@route('GET', '/api/dv/ap', quyen=MAN)
def ds(x):
    return D.ds(x)


@route('GET', '/api/dv/ap/mot', quyen=MAN)
def mot(x):
    return D.mot(x)


@route('GET', '/api/dv/ap/so', quyen='kpi')
def so(x):
    return D.so(x)


@route('GET', '/api/dv/ap/goi-y', quyen=MAN)
def goi_y(x):
    return GY.mot(x) if x.q.get('id') else GY.san(x)


@route('POST', '/api/dv/ap/goi-y', quyen=MAN)
def hoi_goi_y(x):
    return GY.hoi(x, x.body)


@route('POST', '/api/dv/ap', quyen=MAN)
def dat(x):
    return M.mot_lan(x, 'ap', lambda: A.dat(x, x.body))


@route('POST', '/api/dv/ap/sua', quyen=MAN)
def sua(x):
    A.sua_don(x, x.body)


@route('POST', '/api/dv/ap/khuon', quyen=MAN)
def khuon(x):
    return M.mot_lan(x, 'ap_khuon', lambda: A.dat_khuon(x, x.body))


@route('POST', '/api/dv/ap/bo', quyen=MAN)
def bo(x):
    A.bo(x, x.body)
