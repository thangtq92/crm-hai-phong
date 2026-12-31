"""Màn Khách từ landing: xem, xử lý, xóa khách; khai nơi nhận (chỉ Chủ hệ thống). Nghiệp vụ ở khach_web.py, đường nhận từ trang ngoài ở nhan_khach.py."""
from . import khach_web as K
from .nen import route

khoi_tao = K.khoi_tao


@route('GET', '/tt/api/khach-web')
def ds(x):
    """Chủ hệ thống, hoặc người được chọn ở ít nhất một nơi nhận; người khác 403. Xem khach_web.ds."""
    return K.ds(x)


@route('POST', '/tt/api/khach-web')
def luu(x):
    return K.luu(x)


@route('POST', '/tt/api/khach-web/chuyen')
def chuyen(x):
    """Chuyển một khách sang dự án bán hàng gắn ở nơi nhận."""
    return K.chuyen(x)


@route('POST', '/tt/api/khach-web/xoa', vai=('chu',))
def xoa(x):
    return K.xoa(x)


@route('GET', '/tt/api/khach-web/form', vai=('chu',))
def cac_form(x):
    return K.cac_form(x)


@route('POST', '/tt/api/khach-web/form', vai=('chu',))
def luu_form(x):
    return K.luu_form(x)
