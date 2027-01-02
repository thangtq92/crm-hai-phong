"""API Phòng Media, nửa sau: nhận video về, góp ý, duyệt, đưa vào lịch đăng, nhập số, công thức đang thắng. Phép tính ở media_kq.py. Nửa trước ở api_media.py."""
from . import media as M
from . import media_kq
from .core import route

GHI, DUYET = (M.GHI, M.DUYET), M.DUYET


@route('GET', '/api/media/kq', quyen=M.MAN)
def kq(x):
    """Tab Kết quả: video đã duyệt, chờ nhập số hoặc đã có số, kèm bảng công thức."""
    return media_kq.danh_sach(x)


@route('GET', '/api/media/kq/kenh', quyen=M.MAN)
def kq_kenh(x):
    """Các kênh đăng được, để chọn khi đưa vào lịch."""
    return media_kq.kenh_dang(x)


@route('POST', '/api/media/kq', quyen=GHI)
def kq_them(x):
    return {'id': media_kq.them(x, x.body)}


@route('POST', '/api/media/kq/gop', quyen=M.MAN)
def kq_gop(x):
    media_kq.gop(x, x.body)


@route('POST', '/api/media/kq/gop/bo', quyen=M.MAN)
def kq_bo_gop(x):
    media_kq.bo_gop(x, x.body.get('id'))


@route('POST', '/api/media/kq/duyet', quyen=DUYET)
def kq_duyet(x):
    return media_kq.duyet(x, x.body)


@route('POST', '/api/media/kq/sua', quyen=DUYET)
def kq_sua(x):
    return media_kq.yeu_cau_sua(x, x.body)


@route('POST', '/api/media/kq/mo_lai', quyen=DUYET)
def kq_mo_lai(x):
    media_kq.mo_lai(x, x.body)


@route('POST', '/api/media/kq/lich', quyen=GHI)
def kq_lich(x):
    return media_kq.dua_lich(x, x.body)


@route('POST', '/api/media/kq/so', quyen=GHI)
def kq_so(x):
    media_kq.nhap_so(x, x.body)
