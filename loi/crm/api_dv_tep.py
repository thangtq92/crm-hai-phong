"""API tệp Word, Excel, PDF của dự án Dịch vụ. Luật và quyền theo từng loại tệp ở dv_tep.py."""
from . import core, dv_ho_so as hs, dv_tep as T
from .core import route

core.LON |= {'/api/dv/tep'}  # giới hạn thật là kho_tep.TOI_DA, báo lỗi rõ hơn


@route('GET', '/api/dv/tep', quyen='ho-so-da')
def ds(x):
    """?q= &trang= &moi_trang= → tệp hồ sơ dự án {ds: [{id, ten, duoi, nang, luc, boi}], tong, trang, moi, tab, mu [], sua}. Tệp hợp đồng nằm trong /api/dv/hd/mot"""
    return T.ds(x) | {'tab': hs.tab(x.db), 'mu': [], 'sua': T.duoc(x, 'hs', T.SUA)}


@route('POST', '/api/dv/tep', quyen=('hs_sua', 'hd_sua'), raw=True)
def them(x):
    """?loai=hd|hs &id=mã hợp đồng (chỉ hd) &ten=tên tệp, thân là nội dung tệp → {id, da_co?}"""
    return T.them(x)


@route('GET', '/api/dv/tep/tai', quyen=('ho-so-da', 'hop-dong'))
def tai(x):
    """?id= → tải tệp về"""
    return T.tai(x)


@route('POST', '/api/dv/tep/bo', quyen=('hs_sua', 'hd_sua'))
def bo(x):
    T.bo(x)
