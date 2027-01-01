"""API màn Website của dự án Dịch vụ: nối WordPress, đưa bài đã duyệt lên website, đo sức khỏe, nạp kế hoạch mẫu. Dùng chung quyền màn với Lịch nội dung.
Luật đưa bài ở dv_web.py, câu đọc và kết nối ở dv_web_doc.py, đo ở dv_web_do.py, kế hoạch ở dv_web_kh.py."""
from . import dv_mkt as M, dv_web as V, dv_web_do as DO, dv_web_doc as D, dv_web_kh as KH
from .core import Loi, doc_int, route

MAN = 'lich-noi-dung'


@route('GET', '/api/dv/web', quyen=MAN)
def tong(x):
    return D.tong(x)


@route('POST', '/api/dv/web/noi', quyen=MAN)
def noi(x):
    """{dia_chi, tai_khoan, khoa, mat_khau} -> {chu}. Chỉ Chủ hệ thống."""
    return D.dat_noi(x, x.body)


@route('POST', '/api/dv/web/thu', quyen=MAN)
def thu(x):
    return D.thu(x)


@route('POST', '/api/dv/web/bo', quyen=MAN)
def bo(x):
    """{mat_khau} -> {chu}"""
    return D.bo_noi(x)


@route('GET', '/api/dv/web/chuyen-muc', quyen=MAN)
def chuyen_muc(x):
    return D.chuyen_muc(x)


@route('GET', '/api/dv/web/ds', quyen=MAN)
def ds(x):
    """?q= &tt=cho|nhap|hen|dang|loi &trang= &moi_trang="""
    return D.ds(x)


@route('GET', '/api/dv/web/bai', quyen=MAN)
def mot(x):
    return D.mot(x)


@route('POST', '/api/dv/web/bai', quyen=MAN)
def luu(x):
    return V.luu(x, x.body)


@route('POST', '/api/dv/web/dua', quyen=MAN)
def dua(x):
    """{id, viec: nhap|hen|dang|go, ma_gui, van_gui?} -> {tt, link, nhac}"""
    viec = M.doc_chon(x.body.get('viec'), V.VIEC, 'Việc')
    return M.mot_lan(x, f"web {doc_int(x.body.get('id'), 'Mã bài')} {viec}", lambda: V.dua(x, x.body))


@route('POST', '/api/dv/web/doc-lai', quyen=MAN)
def doc_lai(x):
    return D.doc_lai(x, x.body)


@route('GET', '/api/dv/web/do', quyen=MAN)
def xem_do(x):
    return DO.xem(x.db)


@route('POST', '/api/dv/web/do', quyen=MAN)
def do(x):
    if not x.co('hm_giao'):
        raise Loi('Cần quyền giao việc để đo website', 403)
    DO.bat_dau(x, V.can_noi(x.db)['dia_chi'])


@route('GET', '/api/dv/web/ke-hoach', quyen=MAN)
def ke_hoach(x):
    return KH.xem(x.db)


@route('POST', '/api/dv/web/ke-hoach', quyen=MAN)
def nap_ke_hoach(x):
    """{ma: [...]} -> {so}"""
    return KH.nap(x, x.body)
