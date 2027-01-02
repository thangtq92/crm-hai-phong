"""API Trợ lý chuyên môn của dự án Dịch vụ, chỉ dùng nội bộ. Luật ở dv_tc.py (skill, bối cảnh), dv_tc_luot.py, dv_tc_chay.py, dv_tc_cong.py, dv_tc_phien.py. Dùng chung quyền màn với Lịch nội dung."""
from . import core, dv_mkt as M, dv_tc as T, dv_tc_chay as R, dv_tc_chuoi as CH, dv_tc_cong as C, dv_tc_goi as goi, dv_tc_luot as LU, dv_tc_mo, dv_tc_phien as P
from .core import route

MAN = 'lich-noi-dung'
core.LON |= {'/api/dv/tc/goi/xem', '/api/dv/tc/goi/nhap'}


@route('GET', '/api/dv/tc/tong', quyen=MAN)
def tong(x):
    return dict(skill=T.ds_skill(x), cong=C.ds(x.db), mac_dinh=C.mac_dinh(x.db), han=R.han(x.db), dem=LU.dem(x), tu_gui=not dv_tc_mo.ly_do(x.db), chuoi=CH.mo_duoc(x.db), quyen=dict(dung=x.co('ghi'), duyet=x.co('hm_duyet'), ql=T.la_ql(x)))


@route('GET', '/api/dv/tc/luot', quyen=MAN)
def ds(x):
    """?tt= &skill= &cua=toi|het &q= &trang= &moi_trang="""
    return LU.ds(x)


@route('GET', '/api/dv/tc/luot/mot', quyen=MAN)
def mot(x):
    d = LU.mot(x)
    return d | {'chuoi': CH.xem(x, d['luot']['id'])}


@route('POST', '/api/dv/tc/uoc', quyen=MAN)
def uoc(x):
    return LU.uoc(x, x.body)


@route('POST', '/api/dv/tc/luot', quyen=MAN)
def tao(x):
    """Có chuoi: true thì mở cả chuỗi, dừng ở các cổng duyệt."""
    return M.mot_lan(x, 'tc', lambda: (CH.mo if x.body.get('chuoi') is True else LU.tao)(x, x.body))


@route('POST', '/api/dv/tc/chuoi/dung', quyen=MAN)
def chuoi_dung(x):
    CH.dung(x, x.body)


@route('POST', '/api/dv/tc/chuoi/tiep', quyen=MAN)
def chuoi_tiep(x):
    """{id, dau_vao?} -> {id}"""
    return CH.tiep(x, x.body)


@route('POST', '/api/dv/tc/luot/duyet', quyen=MAN)
def duyet(x):
    CH.duyet(x, x.body)


@route('POST', '/api/dv/tc/luot/chay-lai', quyen=MAN)
def chay_lai(x):
    LU.chay_lai(x, x.body)


@route('POST', '/api/dv/tc/luot/huy', quyen=MAN)
def huy(x):
    LU.huy(x, x.body)


@route('POST', '/api/dv/tc/luot/gui', quyen=MAN)
def gui(x):
    """{id}: CRM tự mở một phiên Claude làm các bước đang chờ."""
    LU.gui(x, x.body)


@route('POST', '/api/dv/tc/luot/dua', quyen=MAN)
def dua(x):
    return CH.dua(x, x.body)


@route('GET', '/api/dv/tc/lenh', quyen=MAN)
def lenh(x):
    """?id= &buoc=<mã bước>|het"""
    return LU.lenh(x)


@route('POST', '/api/dv/tc/dan', quyen=MAN)
def dan(x):
    LU.dan(x, x.body)


# ---------- Skill, bối cảnh, gói ----------
@route('GET', '/api/dv/tc/skill', quyen=MAN)
def skill(x):
    """?ma= &ban="""
    return T.mot(x, 'skill')


@route('POST', '/api/dv/tc/skill', quyen=MAN)
def luu_skill(x):
    return T.luu_skill(x, x.body)


@route('GET', '/api/dv/tc/ctx', quyen=MAN)
def ctx(x):
    """?ma= &ban=. Không có mã thì trả danh sách tệp, không kèm nội dung."""
    return T.mot(x, 'ctx') if x.q.get('ma') else T.ds_ctx(x)


@route('POST', '/api/dv/tc/ctx', quyen=MAN)
def luu_ctx(x):
    return T.luu_ctx(x, x.body)


@route('POST', '/api/dv/tc/goi/xem', quyen=MAN)
def goi_xem(x):
    return goi.xem(x, x.body)


@route('POST', '/api/dv/tc/goi/nhap', quyen=MAN)
def goi_nhap(x):
    return M.mot_lan(x, 'tc_goi', lambda: goi.nhap(x, x.body))


# ---------- Cổng AI: chỉ quản lý ----------
@route('GET', '/api/dv/tc/cong', quyen=MAN)
def cong(x):
    T.can_ql(x)
    h, p = R.han(x.db), P.tinh_trang(x.db)
    return dict(cong=[c | (dict(han=p['het']) if c['ma'] == 'phien' and p['co'] else {}) for c in C.ds(x.db, True)], han=h, phien=p, **h)


@route('POST', '/api/dv/tc/cong', quyen=MAN)
def luu_cong(x):
    C.luu(x, x.body)


@route('POST', '/api/dv/tc/cong/tran', quyen=MAN)
def tran(x):
    T.dat_tran(x, x.body)


@route('GET', '/api/dv/tc/cong/phien', quyen=MAN)
def phien(x):
    T.can_ql(x)
    return P.tinh_trang(x.db)


@route('POST', '/api/dv/tc/cong/phien', quyen=MAN)
def dat_phien(x):
    """{viec: tao|bo, mat_khau} -> {khoa?, han?}; {viec: noi, dia_chi, khoa, mat_khau}; {viec: cat, mat_khau}"""
    return P.dat(x, x.body)


# ---------- Đường mở, kiểm khóa hpa_ ----------
@route('GET', '/api/dv/tc/tu-xa')
def tu_xa(x):
    """Cần dòng Authorization: Bearer <khóa>. ?luot=<mã> lấy riêng một lượt. -> {ds: [{id, de, buoc, ten, lenh}]}"""
    return P.viec(x)


@route('POST', '/api/dv/tc/tu-xa')
def nop(x):
    """{id, buoc, ket_qua} -> {ok}"""
    return P.nop(x, x.body)
