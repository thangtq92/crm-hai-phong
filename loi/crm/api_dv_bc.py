"""API báo cáo công việc theo người, báo cáo tháng gửi khách, tài liệu kỹ thuật của dự án Dịch vụ. Luật ở dv_bc_nguoi.py, dv_bct_thang.py, dv_tl_kt.py. Sửa, lấy lại số, duyệt báo cáo tháng dùng chung đường /api/dv/bct/... của báo cáo tuần."""
from . import dv_bc_nguoi as N, dv_bct_thang as T, dv_mkt as M, dv_tl_kt as K
from .core import route


@route('GET', '/api/dv/bc-nguoi', quyen='ke-hoach')
def nguoi(x):
    return N.xem(x)


@route('POST', '/api/dv/bc-nguoi', quyen='ke-hoach')
def nguoi_ghi(x):
    N.ghi(x)


@route('GET', '/api/dv/bct/thang', quyen='xem_het')
def thang(x):
    return T.xem(x, x.q.get('thang'))


@route('POST', '/api/dv/bct/thang/soan', quyen='hm_giao')
def thang_soan(x):
    return T.tao(x, x.body)


@route('POST', '/api/dv/bct/thu', quyen='hm_giao')
def thu(x):
    T.luu_thu(x, x.body)


@route('POST', '/api/dv/bct/da-gui', quyen='hm_giao')
def da_gui(x):
    T.da_gui(x, x.body)


@route('GET', '/api/dv/tl-kt', quyen='tri-thuc')
def kt(x):
    return K.ds(x)


@route('POST', '/api/dv/tl-kt', quyen='tri_sua')
def kt_luu(x):
    return M.mot_lan(x, 'kt', lambda: {'id': K.luu(x, x.body)})


@route('POST', '/api/dv/tl-kt/bo', quyen='tri_sua')
def kt_bo(x):
    K.bo(x, x.body)
