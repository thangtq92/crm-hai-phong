"""API Khách mục tiêu (ABM) của dự án Dịch vụ, chỉ dùng nội bộ. Luật ở dv_abm.py, dv_abm_cham.py, dv_abm_tra.py, dv_abm_nhap.py; câu đọc ở dv_abm_doc.py. Dùng chung quyền màn với Chiến dịch."""
from . import core, dv_abm as A, dv_abm_cham as C, dv_abm_doc as doc, dv_abm_nhap as nhap, dv_abm_tra as T, dv_mkt as M
from .core import Loi, chuoi, route

MAN = 'chien-dich'
core.LON |= {'/api/dv/abm/nhap/xem'}


@route('GET', '/api/dv/abm/khai', quyen=MAN)
def khai(x):
    return doc.khai(x)


@route('GET', '/api/dv/abm', quyen=MAN)
def ds(x):
    """?q= &hang=A|B|C|- &thi_truong= &nhom= &gd=0..7 &ai=<id>|toi|- &avl= &tt=dang|bao_gia|qua|lau|thieu|chua &trang= &moi_trang="""
    return doc.ds(x)


@route('GET', '/api/dv/abm/bang', quyen=MAN)
def bang(x):
    """Mỗi giai đoạn một cột. ?cot=&tu= lấy tiếp một cột."""
    return doc.bang(x)


@route('GET', '/api/dv/abm/thi-truong', quyen=MAN)
def thi_truong(x):
    """Gom theo cụm thị trường. ?cum=&tu= lấy tiếp một cụm."""
    return doc.theo_tt(x)


@route('GET', '/api/dv/abm/pheu', quyen=MAN)
def pheu(x):
    """Đếm khách ở từng mốc. ?tg=<kỳ>"""
    return doc.pheu(x)


@route('GET', '/api/dv/abm/mot', quyen=MAN)
def mot(x):
    return doc.mot(x)


@route('POST', '/api/dv/abm', quyen=MAN)
def luu(x):
    return M.mot_lan(x, 'abm', lambda: {'id': A.luu(x, x.body)})


@route('POST', '/api/dv/abm/gd', quyen=MAN)
def giai_doan(x):
    return {'gd': A.doi_gd(x, x.body)}


@route('POST', '/api/dv/abm/diem', quyen=MAN)
def diem(x):
    return {'diem': A.cham_diem(x, x.body)}


@route('POST', '/api/dv/abm/bo', quyen=MAN)
def bo(x):
    A.bo(x)


@route('POST', '/api/dv/abm/loi', quyen=MAN)
def loi(x):
    k = A.lay(x, x.body.get('id'))
    A.cam_lien_he((chuoi(x.body.get('nd'), 2000) if isinstance(x.body.get('nd'), str) and len(x.body['nd']) <= 2000 else '', ''))  # dài quá thì loi_ghi báo
    M.loi_ghi(x, 'abm', k['id'])


@route('POST', '/api/dv/abm/nguoi', quyen=MAN)
def nguoi(x):
    return M.mot_lan(x, 'abm_nguoi', lambda: {'id': C.luu_nguoi(x, x.body)})


@route('POST', '/api/dv/abm/nguoi/bo', quyen=MAN)
def nguoi_bo(x):
    C.bo_nguoi(x, x.body)


@route('POST', '/api/dv/abm/cham', quyen=MAN)
def cham(x):
    return M.mot_lan(x, 'abm_cham', lambda: {'id': C.luu_cham(x, x.body)})


@route('POST', '/api/dv/abm/cham/xong', quyen=MAN)
def cham_xong(x):
    C.xong_tiep(x, x.body)


@route('POST', '/api/dv/abm/cham/bo', quyen=MAN)
def cham_bo(x):
    C.bo_cham(x, x.body)


@route('POST', '/api/dv/abm/chuoi', quyen=MAN)
def chuoi_90(x):
    return {'moi': C.tao_chuoi(x, x.body)}


@route('GET', '/api/dv/abm/tra', quyen=MAN)
def tra(x):
    """?loai=td (thông điệp theo vai trò) | tc (tiêu chuẩn theo thị trường) &q= &trang="""
    return T.ds(x)


@route('POST', '/api/dv/abm/tra', quyen=MAN)
def tra_luu(x):
    return M.mot_lan(x, 'abm_tra', lambda: {'id': T.luu(x, x.body.get('loai'), x.body)})


@route('POST', '/api/dv/abm/tra/bo', quyen=MAN)
def tra_bo(x):
    T.bo(x, x.body.get('loai'))


@route('POST', '/api/dv/abm/nhap/xem', quyen=MAN, raw=True)
def nhap_xem(x):
    """Thân là tệp .xlsx hoặc .csv → xem trước, không ghi gì."""
    if not x.raw:
        raise Loi('Chưa chọn tệp')
    return nhap.doc(x, x.raw)


@route('POST', '/api/dv/abm/nhap', quyen=MAN)
def nhap_ghi(x):
    """{bang kh|td|tc, ds [v], cap_nhat, ma_gui} → {moi, cap_nhat, giu}"""
    return M.mot_lan(x, 'abm_nhap', lambda: nhap.ghi(x, x.body))
