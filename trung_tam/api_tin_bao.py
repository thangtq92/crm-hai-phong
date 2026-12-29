"""Màn Cài đặt hệ thống > Trang của tôi > Tin tức: Chủ hệ thống thêm, sửa, tắt, bỏ báo và lấy thử. Phần tính ở tin_bao.py. Mọi đường trừ lấy thử trả lại tình trạng như GET /tt/api/tin-tuc/cai-dat."""
from . import cai_dat_ht, chan_don, tin_bao, tin_tuc
from .nen import Loi, nhat_ky, route

_chan = chan_don.bo_dem()  # đếm riêng, không dính mức gửi tin của Chat
MUC_THU = [(60, 20, 'Bạn vừa lấy thử nhiều lần. Chờ một phút rồi thử tiếp')]


def _ghi(x, chu):
    nhat_ky(x.user['id'], cai_dat_ht.VIEC, f'Báo cho Tin tức ngoài giờ: {chu}')


@route('POST', '/tt/api/tin-tuc/nguon', vai=('chu',))
def luu(x):
    """{ma, ten, may, kenh: [{chu_de, link}]}. ma trống: thêm mới."""
    ma = x.body.get('ma') or ''
    if not isinstance(ma, str):
        raise Loi('Mã báo chưa đúng')
    moi = tin_bao.luu(x.user['id'], ma, x.body)
    b = tin_bao.tat_ca()[moi]
    _ghi(x, f"{'sửa' if ma else 'thêm'} {b['ten']} ({b['may']})")
    if tin_tuc.bat() and b['bat']:
        tin_tuc.lay_ngay(moi)
    return tin_tuc.tinh_trang()


@route('POST', '/tt/api/tin-tuc/nguon/bat', vai=('chu',))
def bat(x):
    """{ma, bat: true|false}, cả báo có sẵn."""
    ma, co = x.body.get('ma'), x.body.get('bat')
    ten = tin_bao.dat_bat(ma, co)
    _ghi(x, f"{'bật' if co else 'tắt'} {ten}")
    if co and tin_tuc.bat():
        tin_tuc.lay_ngay(ma)
    return tin_tuc.tinh_trang()


@route('POST', '/tt/api/tin-tuc/nguon/bo', vai=('chu',))
def bo(x):
    """{ma}: bỏ hẳn báo đã thêm, cùng tin của báo đó."""
    _ghi(x, f"bỏ {tin_bao.bo(x.body.get('ma'))}")
    return tin_tuc.tinh_trang()


@route('POST', '/tt/api/tin-tuc/nguon/thu', vai=('chu',))
def thu(x):
    """{may, link}: lấy thử, không lưu. Xem tin_bao.thu."""
    _chan.qua(x.user['id'], 'tin_thu', MUC_THU)
    return tin_bao.thu(x.body.get('may'), x.body.get('link'), tin_tuc.tu_loc(), tin_tuc.HIEN)
