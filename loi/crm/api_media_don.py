"""API Phòng Media, đơn từ video: số đơn, doanh thu, mua lại của từng video, gắn mã quảng cáo vào video. Phép tính ở media_don.py. Chỉ dự án bán lẻ nạp tệp này."""
from . import media as M
from . import media_don
from .core import route

GHI = (M.GHI, M.DUYET)


@route('GET', '/api/media/don', quyen=M.MAN)
def don(x):
    """Cần thêm xem_het và bc_hieu_qua hoặc mkt_tien. Lãi chỉ có trong kết quả khi người gọi được xem giá vốn, lãi."""
    return media_don.tinh(x)


@route('GET', '/api/media/don/chua', quyen=M.MAN)
def chua(x):
    return media_don.ma_chua_gan(x)


@route('GET', '/api/media/don/video', quyen=GHI)
def video(x):
    return media_don.chon_video(x)


@route('GET', '/api/media/don/ma', quyen=M.MAN)
def ma(x):
    return media_don.cua_video(x, x.q.get('id'))


@route('POST', '/api/media/don/ma', quyen=GHI)
def ma_gan(x):
    return media_don.gan(x, x.body)


@route('POST', '/api/media/don/ma/bo', quyen=GHI)
def ma_go(x):
    media_don.go(x, x.body)
