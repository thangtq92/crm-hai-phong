"""Kho ảnh của dự án (avatar, ảnh sản phẩm) và tùy chọn riêng từng tài khoản.
Ảnh nằm ngoài CSDL cho nhẹ: <thư mục dữ liệu>/anh/<mã>, bản nhỏ là <mã>.nho. Mã là mã băm của nội dung nên ảnh trùng chỉ lưu một lần
và trình duyệt giữ được mãi. Trình duyệt tự thu nhỏ trước khi gửi (App.taiAnh trong core.js)."""
import json

from . import core, nen_anh
from .anh import doc_anh, ghi_anh, loai, ma_hop_le, thu_muc  # noqa: F401  ma_hop_le: nơi khác gọi qua đây
from .core import Loi, Tep, route



core.LON |= {'/api/anh', '/api/anh/gon'}  # giới hạn thật là NANG_NHAT, báo lỗi rõ hơn


@route('POST', '/api/anh', raw=True)
def tai_len(x):
    # Người quản lý sản phẩm tải ảnh hàng loạt: 133 mã, mỗi mã tới 8 ảnh là hơn 1.000 ảnh một lượt
    return {'ma': ghi_anh(thu_muc(), x.raw, x.q.get('nho', ''), x.user['id'], 3000 if x.co('cd_gia') else 100)}


@route('GET', '/api/anh')
def xem(x):
    d = doc_anh(thu_muc(), x.q.get('ma'), x.q.get('nho') == '1')
    t = Tep('anh', loai(d), d)
    t.xem = True  # hiện ngay trong trang và cho trình duyệt giữ lại
    return t


@route('GET', '/api/anh/nang', quyen='cd_du_lieu')
def nang(x):
    """Ảnh cũ quá cỡ còn phải thu nhỏ: {ds: tối đa 20 mã, nặng nhất trước, so, byte}."""
    ds, so, byte = nen_anh.can_nen(thu_muc())
    return {'ds': ds, 'so': so, 'byte': byte}


@route('POST', '/api/anh/gon', quyen='cd_du_lieu', raw=True)
def gon(x):
    """Nhận bản thu nhỏ của một ảnh cũ. Trả số byte bớt được; 0 là bản gửi lên chưa đạt, ảnh cũ giữ nguyên."""
    return {'bot': nen_anh.thay(thu_muc(), x.q.get('ma'), x.raw)}


@route('POST', '/api/tuy_chon')
def tuy_chon(x):
    """Tùy chọn hiển thị theo tài khoản, đi theo người dùng sang máy khác. Hiện có: dong = số dòng mỗi trang."""
    cu = json.loads(x.user.get('tuy_chon') or '{}')
    if x.body.get('dong') not in (10, 20, 50, 100):
        raise Loi('Số dòng không hợp lệ')
    cu['dong'] = x.body['dong']
    x.db.execute('UPDATE users SET tuy_chon=? WHERE id=?', (json.dumps(cu), x.user['id']))
