"""Đường API của đối tác giới thiệu (YC-86).
/dt/api/gioi-thieu      đối tác tự xem số của mình, phiên của cổng đối tác. Chỉ đọc.
/tt/api/gioi-thieu/...  chỉ Chủ hệ thống. Nghiệp vụ ở gioi_thieu.py, gt_tien.py, gt_cong.py; ở đây chỉ nhận và trả."""
from . import gioi_thieu as G, gt_cong as C, gt_tien as T
from .cong_dt import khai
from .nen import route

U = '/tt/api/gioi-thieu'
CHU = ('chu',)


@khai('GET', '/dt/api/gioi-thieu')
def cua_toi(x):
    """?viec=tong|khach|chinh_sach&thang=&trang="""
    return C.cua_toi(x.user, x.q)


@route('GET', U, vai=CHU)
def ds_dt(x):
    """?q=&trang= : đối tác, kèm tổng tiền của mọi đối tác."""
    return G.ds_dt(x.db, x.q) | {'so': T.tong(x.db), 'hd': G.HD}


@route('GET', U + '/chon', vai=CHU)
def chon(x):
    return G.chon(x.db) | {'thang': T.da_ghi(x.db)}


@route('POST', U + '/luu', vai=CHU)
def luu_dt(x):
    return {'id': G.luu_dt(x.user['id'], x.body)}


@route('GET', U + '/khach', vai=CHU)
def ds_khach(x):
    return G.ds_khach(x.db, x.q)


@route('POST', U + '/khach/luu', vai=CHU)
def luu_khach(x):
    return {'id': G.luu_khach(x.user['id'], x.body)}


@route('GET', U + '/khoan', vai=CHU)
def ds_khoan(x):
    return T.ds_khoan(x.db, x.q, x.user['id'])


@route('GET', U + '/khoan/tinh', vai=CHU)
def tinh(x):
    """?loai=&ngay=&truoc_vat= : số sẽ ghi, chưa lưu gì."""
    return T.xem_truoc(x.db, x.q)


@route('POST', U + '/khoan/ghi', vai=CHU)
def ghi_thu(x):
    return {'id': T.ghi_thu(x.user['id'], x.body)}


@route('POST', U + '/khoan/hoan', vai=CHU)
def ghi_hoan(x):
    return {'id': T.ghi_hoan(x.user['id'], x.body)}


@route('POST', U + '/khoan/buoc', vai=CHU)
def doi_tt(x):
    return T.doi_tt(x.user['id'], x.body)


@route('GET', U + '/ty-le', vai=CHU)
def ty_le(x):
    return G.ds_ty_le(x.db)


@route('POST', U + '/ty-le', vai=CHU)
def dat_ty_le(x):
    G.dat_ty_le(x.user['id'], x.body)


@route('GET', U + '/chinh-sach', vai=CHU)
def chinh_sach(x):
    return G.ds_chinh_sach(x.db)


@route('POST', U + '/chinh-sach', vai=CHU)
def dat_chinh_sach(x):
    G.dat_chinh_sach(x.user['id'], x.body)


@route('GET', U + '/excel', vai=CHU)
def excel(x):
    """?thang=&theo=thu|tra&gom=1"""
    return T.bang_thang(x.db, x.q)


@route('GET', U + '/tk', vai=CHU)
def tai_khoan(x):
    return C.tai_khoan(x.db, x.q.get('dt'))


@route('POST', U + '/tk/moi', vai=CHU)
def moi(x):
    return C.moi(x.user['id'], x.body.get('dt'))


@route('POST', U + '/tk/thu-hoi', vai=CHU)
def thu_hoi(x):
    C.thu_hoi(x.user['id'], x.body.get('dt'))


@route('GET', U + '/xem', vai=CHU)
def xem_nhu(x):
    """?dt=&viec=&thang=&trang= : đúng câu trả lời đối tác sẽ nhận."""
    return C.xem(G.mot_dt(x.db, x.q.get('dt')), x.q.get('viec'), x.q)


def khoi_tao():
    G.khoi_tao()
