"""API hợp đồng, điều khoản, cam kết từng kỳ, đợt thanh toán của dự án Dịch vụ. Luật ở dv_hd.py, tính kỳ ở dv_hd_ky.py."""
from . import dv_hd as D
from . import dv_hd_doc as doc
from . import dv_hd_ky as K
from . import dv_mkt as M
from . import dv_thu as T
from . import dv_vuot as V
from .core import Loi, route


@route('GET', '/api/dv/hd', quyen='hop-dong')
def ds(x):
    """?q= &loc=hl|sap|nhap|het &trang= &moi_trang= → {ds: [hợp đồng gốc {..., con, con_het, nhac, dk, con_ds []}], tong, trang, moi, so, mu [{muc, chu, duong}]}. tien chỉ có khi hd_tien"""
    return doc.ds(x)


@route('GET', '/api/dv/hd/mot', quyen='hop-dong')
def mot(x):
    return doc.mot(x)


@route('GET', '/api/dv/hd/chon', quyen='hop-dong')
def chon(x):
    """→ {hd: [{id, loai, cha_id, so, ten, tt}], dt: [người phía khách]}"""
    return doc.chon(x)


@route('POST', '/api/dv/hd', quyen='hd_sua')
def luu(x):
    return M.mot_lan(x, 'hd', lambda: {'id': D.luu(x, x.body)})


@route('POST', '/api/dv/hd/tt', quyen='hd_sua')
def tt(x):
    D.doi_tt(x, x.body)


@route('POST', '/api/dv/hd/ra', quyen='hd_sua')
def ra(x):
    D.da_ra(x, x.body)


@route('POST', '/api/dv/hd/bo', quyen='hd_sua')
def bo(x):
    D.bo(x, x.body)


@route('POST', '/api/dv/hd/loi', quyen='hop-dong')
def loi(x):
    M.loi_ghi(x, 'hd', M.lay(x.db, 'hd', x.body.get('id'))['id'])


@route('POST', '/api/dv/hd/chia', quyen='dt_moi')
def chia(x):
    if not x.co('hop-dong'):
        raise Loi('Bạn chưa được xem hợp đồng nên không chia được', 403)
    D.chia(x, x.body)


@route('GET', '/api/dv/dk', quyen='hop-dong')
def ds_dk(x):
    """?q= &ben= &nhom= &hd_id= &loc=sap|thieu|cho_nt|vuot|khong_giu|chua_viec → điều khoản đang hiệu lực {ds: [{..., o_nay, thieu, chua_ghi, cho_nt, vuot}], tong, trang, moi, so}"""
    return doc.ds_dk(x)


@route('GET', '/api/dv/dk/mot', quyen='hop-dong')
def mot_dk(x):
    return doc.mot_dk(x)


@route('POST', '/api/dv/dk', quyen='hd_sua')
def luu_dk(x):
    return M.mot_lan(x, 'dk', lambda: {'id': D.luu_dk(x, x.body)})


@route('POST', '/api/dv/dk/loat', quyen='hd_sua')
def loat(x):
    """{hd_id, chu, nhom, thu} → thu=true: {ds, moi, sai}; ghi thật: {so, bo_qua}"""
    return D.loat(x, x.body) if x.body.get('thu') is True else M.mot_lan(x, 'dk-loat', lambda: D.loat(x, x.body))


@route('POST', '/api/dv/dk/bo', quyen='hd_sua')
def bo_dk(x):
    D.bo_dk(x, x.body)


@route('POST', '/api/dv/dk/loi', quyen='hop-dong')
def loi_dk(x):
    M.loi_ghi(x, 'dk', M.lay(x.db, 'dk', x.body.get('id'))['id'])


@route('GET', '/api/dv/dk/ky', quyen='hop-dong')
def bang_ky(x):
    """?chu_ky=thang|quy|tuan|nam|mot &lui= &q= &ben= &hd_id= &loc= → {cot: [{ky, ten, nay, thieu}], ds: [{..., o: [ô hoặc null]}], loai {chu kỳ: số cam kết}, so, tong, trang, moi}"""
    return doc.bang_ky(x)


@route('GET', '/api/dv/dk/ky/mot', quyen='hop-dong')
def ky_mot(x):
    return doc.ky_mot(x)


@route('POST', '/api/dv/dk/ky', quyen='hop-dong')
def luu_ky(x):
    """{id, ky, cam, giao, nhan, dt_id, bang, ghi_chu, luc}. Người sửa hợp đồng hoặc người giữ điều khoản ghi được."""
    return M.mot_lan(x, 'dk-ky', lambda: {'id': K.luu_ky(x, x.body)})


@route('POST', '/api/dv/dk/ky/loat', quyen='hop-dong')
def luu_ca_ky(x):
    """{ky, ds: [{id, giao, nhan, luc}], dt_id, bang, ghi_chu} → {so}: cả kỳ chung một báo cáo đã ký"""
    return M.mot_lan(x, 'dk-ca-ky', lambda: {'so': K.luu_ca_ky(x, x.body)})


@route('GET', '/api/dv/dot', quyen='hd_tien')
def ds_dot(x):
    """?hd_id= &loc=mo|qua|sap|xong|chua_nhac → {ds: [{..., cho_nt, tre, con, nhac {so, ngay, cach, hen, boi}, lo_hen}], tong, trang, moi, so {so_qua, tien_qua...}}"""
    return doc.ds_dot(x)


def _ghi_tien(x):
    if not (x.co('hd_sua') and x.co('hd_tien')):
        raise Loi('Cần cả quyền sửa hợp đồng và quyền xem giá trị, đợt thanh toán', 403)


@route('POST', '/api/dv/dot', quyen='hd_tien')
def luu_dot(x):
    _ghi_tien(x)
    return M.mot_lan(x, 'dot', lambda: {'id': D.luu_dot(x, x.body)})


@route('POST', '/api/dv/dot/xong', quyen='hd_tien')
def xong_dot(x):
    _ghi_tien(x)
    D.xong_dot(x, x.body)


@route('POST', '/api/dv/dot/bo', quyen='hd_tien')
def bo_dot(x):
    _ghi_tien(x)
    if M.lay(x.db, 'dot', x.body.get('id'))['xong']:
        raise Loi('Đợt đã ghi thanh toán nên không bỏ được')
    M.bo(x, 'dot')


@route('GET', '/api/dv/dot/tien-do', quyen='hd_tien')
def tien_do(x):
    """→ {ds: [{id, so, ten, loai, tt, tong, thu, tong_dot, dot, xong, trong, qua, tien_qua}], tong, trang, moi}: đã thu trên tổng của từng hợp đồng"""
    return T.tien_do(x)


@route('GET', '/api/dv/dot/nhac', quyen='hd_tien')
def xem_nhac(x):
    """?id= → {id, ten, hd, tien, han, xong, con, lo_hen, cho_nt, tin, ds [{id, ngay, cach, dt_ten, hen, ghi_chu, boi, luc}], dt}"""
    return T.xem(x)


@route('POST', '/api/dv/dot/nhac', quyen='hd_tien')
def ghi_nhac(x):
    """{id, ngay, cach, dt_id, hen, ghi_chu, ma_gui}: ghi lại một lần đã nhắc. CRM không gửi gì cho đối tác."""
    return M.mot_lan(x, 'nhac', lambda: {'id': T.ghi(x, x.body)})


@route('POST', '/api/dv/dot/nhac/bo', quyen='hd_tien')
def bo_nhac(x):
    T.bo(x, x.body)


@route('GET', '/api/dv/vuot', quyen='hop-dong')
def ds_vuot(x):
    """?loc=cho|nhan|tu_choi|bao_phi → {ds: [{loai: ky|hm, doi_id, ky, ma, ten, chu, so, quyet, ly_do, boi, luc}], tong, trang, moi, so, sua}"""
    return V.ds(x)


@route('POST', '/api/dv/vuot', quyen='hm_duyet')
def quyet_vuot(x):
    """{loai, doi_id, ky, quyet: nhan|tu_choi|bao_phi hoặc trống để bỏ quyết định, ly_do, luc, so}. luc, so là bản màn đang hiện, đã khác thì 409"""
    if not x.co('hop-dong'):
        raise Loi('Bạn chưa được xem hợp đồng nên không quyết được', 403)
    V.quyet(x, x.body)
