"""API năm việc ngày đầu và trang kết quả tuần đầu, chỉ cho chủ công ty ở bản khách thuê. Cách tính ở ngay_dau.py, tuan_dau.py; số tuần đầu lấy nguyên từ Báo cáo."""
from . import ngay_dau as N, tuan_dau as T
from .api_bao_cao import _hai_ky
from .core import Ctx, Loi, route


def _chu(x):
    if not N.CO:
        raise Loi('Không có chức năng này', 404)
    if not N.cua(x.user):
        raise Loi('Phần này dành cho chủ công ty', 403)


@route('GET', '/api/ngay_dau', quyen='dashboard')
def xem(x):
    """{viec: [{khoa, xong}], tuan: {tu, den, tron} | None, co_khach, cho_duyet}"""
    _chu(x)
    return N.tinh_hinh(x.db, x.user)


@route('POST', '/api/ngay_dau/an', quyen='dashboard')
def an(x):
    """{phan: 'viec' | 'tuan', an: true | false}: ẩn hoặc hiện lại, riêng cho người bấm."""
    _chu(x)
    phan, an_ = x.body.get('phan'), x.body.get('an')
    if not isinstance(phan, str) or phan not in N.PHAN or not isinstance(an_, bool):
        raise Loi('Phần cần ẩn chưa đúng')
    N.dat(x.db, x.user['id'], N.PHAN[phan], int(an_))
    return {'ok': True}


@route('GET', '/api/tuan_dau', quyen='bc_tong_quan')
def ket_qua(x):
    """?trang=&moi_trang=. Chưa tới ngày thứ 7: {mo_tu}. Tới rồi: {tu, den, tron, khach, da_goi, so_don, co_mau, chua_goi: {tong, khong_hen, ds}}; chua_goi là None khi không được xem khách."""
    _chu(x)
    m = N.moc(x.db)
    if m['ngay'] < N.TUAN:
        return {'mo_tu': m['mo_tu']}
    k = Ctx(x.db, x.user, {}, {**{i: x.q[i] for i in ('trang', 'moi_trang') if i in x.q}, 'tu': m['tu'], 'den': m['den']}, b'', x.ip)
    bc = _hai_ky(k, None if x.co('xem_het') else x.user['id'], False)[0]
    return {**{i: m[i] for i in ('tu', 'den', 'tron')}, 'khach': bc['tong']['data_moi'], 'da_goi': bc['tong']['da_lien_he'], 'so_don': bc['tong']['so_don'], 'co_mau': bc['co_mau'],
            'chua_goi': T.chua_goi(k) if x.co('khach') else None}
