"""API ba kiểu xem Thẻ, Cây việc, Theo người của màn Kế hoạch dự án Dịch vụ. Bộ lọc như /api/dv/hm. Luật ở dv_kieu.py."""
from . import api_dich_vu as A, dv_kieu as K
from .core import doc_int, route


@route('GET', '/api/dv/the', quyen=A.MAN)
def the(x):
    """?trang= &moi_trang=1..100 → {ds [... con, con_xong], tong, trang, moi}"""
    d = K.the(x.db, A.COT, *A._dk(x), *A.dv.pham_vi(x), doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**5), doc_int(x.q.get('moi_trang') or 20, 'Số dòng', 1, 100))
    return d | {'ds': A.nut(x, d['ds'])}


@route('GET', '/api/dv/cay', quyen=A.MAN)
def cay(x):
    """?theo=nhom|gd → {theo, nhanh [{id, ten, cha, tong, xong, tre}], ds tới 500 theo thứ tự cây [... bac, ng, con, con_xong, nen], tong, thieu}"""
    d = K.cay(x.db, A.COT, *A._dk(x), *A.dv.pham_vi(x), x.q.get('theo') or 'nhom')
    return d | {'ds': A.nut(x, d['ds'])}


@route('GET', '/api/dv/theo-nguoi', quyen=A.MAN)
def nguoi(x):
    """?ky=2026-W53 → {ky, ten, tu, den, truoc, sau, nay, cot, nguoi, ds tới 600, tong, thieu}. Xem dv_kieu.nguoi."""
    lam = x.q.get('lam') or ''
    chi = f"u{x.user['id']}" if lam == 'toi' else f'u{int(lam)}' if lam.isdecimal() else f'u{int(lam[1:])}' if lam[:1] == 'c' and lam[1:].isdecimal() else lam if lam[:1] == 'k' and lam[1:].isdecimal() else None
    d = K.nguoi(x.db, A.COT, *A._dk(x), x.q.get('ky') or '', chi, x.co('xem_het'))
    return d | {'ds': A.nut(x, d['ds'])}
