"""Đường API của cổng đối tác. Hai nửa không bao giờ dùng chung phiên:
/dt/api/...         người phía khách gọi, sổ đường riêng và cookie riêng ở cong_dt.py. Không đọc cookie nhân viên.
/tt/api/doi-tac/... nhân viên gọi để mời, thu hồi, xem như khách. Đi qua route() như mọi API khác của Trung tâm. Không đọc cookie đối tác."""
from . import doi_tac as D, doi_tac_moi as M
from .cong_dt import khai
from .nen import route


# ---------- Người phía khách ----------
@khai('GET', '/dt/api/toi', mo=True)
def toi(x):
    return {'user': x.user and {'ten': x.user['ten'], 'ten_dang_nhap': x.user['ten_dang_nhap']}, 'du_an': D.du_an_cua(x.user['id']) if x.user else []} | ({'gt': True} if x.user and D.la_gt(x.user['id']) else {})


khai('POST', '/dt/api/vao', mo=True)(D.vao)
khai('POST', '/dt/api/ra')(D.ra)
khai('POST', '/dt/api/doi-mk')(D.doi_mk)
khai('POST', '/dt/api/moi/xem', mo=True)(M.xem_moi)
khai('POST', '/dt/api/moi/nhan', mo=True)(M.nhan_moi)


@khai('GET', '/dt/api/xem')
def xem(x):
    """?da=<mã dự án>&viec=tong|ds|mot|yeu_cau|hop_dong|chi_so|ho_so&b=<json>"""
    return D.xem(x.user, x.q.get('da'), x.q.get('viec'), x.q.get('b'))


@khai('POST', '/dt/api/bam')
def bam(x):
    """{da, viec: buoc|loi|gui_yc|bo_sung, b}"""
    return D.bam(x.user, x.body.get('da'), x.body.get('viec'), x.body.get('b'))


# ---------- Nhân viên ----------
@route('GET', '/tt/api/doi-tac')
def tinh_trang(x):
    """?da=&dt= : người này đã vào cổng chưa, link còn hạn không. Không được quản lý thì chỉ nhận {duoc: false}."""
    return M.tinh_trang(x, x.q.get('da'), x.q.get('dt'))


@route('POST', '/tt/api/doi-tac/moi')
def moi(x):
    return M.moi(x, x.body.get('da'), x.body.get('dt'))


@route('POST', '/tt/api/doi-tac/cong', vai=('chu',))
def dat_cong(x):
    """{bat}: mở hoặc đóng cổng cho cả công ty."""
    return M.dat_cong(x.user['id'], x.body.get('bat') is True)


@route('POST', '/tt/api/doi-tac/thu-hoi')
def thu_hoi(x):
    M.thu_hoi(x, x.body.get('da'), x.body.get('dt'))


@route('POST', '/tt/api/doi-tac/tien')
def dat_tien(x):
    """{da, dt, bat, xac_nhan: {khoa: dau_ban} của từng mục trong tien_doi đã xem lại}"""
    return M.dat_tien(x, x.body.get('da'), x.body.get('dt'), x.body.get('bat'), x.body.get('xac_nhan'))


@route('GET', '/tt/api/doi-tac/xem')
def xem_nhu(x):
    """?da=&dt=&viec=&b= : đúng câu trả lời khách sẽ nhận, chỉ đọc."""
    return M.xem_nhu(x, x.q.get('da'), x.q.get('dt'), x.q.get('viec'), x.q.get('b'))


def khoi_tao():
    D.khoi_tao()
