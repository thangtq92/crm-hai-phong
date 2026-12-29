"""Mức gửi tối đa của chat nội bộ. Bộ đếm nằm ở loi/crm/chong_don.py, dùng chung với phần trả lời khách của dự án."""
import importlib.util
import os

from . import nen
from .nen import Loi, nhat_ky


def _nap(ten):
    s = importlib.util.spec_from_file_location(ten, os.path.join(nen.LOI, 'crm', ten + '.py'))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


_m, MOT_LAN = _nap('chong_don'), _nap('mot_lan').MotLan(Loi)
anh_an_toan, kich_thuoc = _m.anh_an_toan, _m.kich_thuoc
MB = 1024 * 1024
NHANH = 'Bạn gửi nhanh quá, chờ vài giây rồi gửi tiếp'
MUC = {
    'tin': [(10, 25, NHANH), (60, 60, 'Bạn gửi hơn 60 tin trong một phút. Chờ một phút rồi gửi tiếp'), (3600, 800, 'Bạn gửi quá nhiều tin trong một giờ. Nghỉ một lát rồi gửi tiếp')],
    'chuyen': [(60, 200, 'Bạn vừa chuyển tiếp rất nhiều tin, chờ một phút rồi chuyển tiếp'), (3600, 800, 'Bạn chuyển tiếp quá nhiều tin trong một giờ. Nghỉ một lát rồi làm tiếp')],  # số tin x số nơi nhận; một lượt lớn nhất là 20 x 10
    'ca_nhom': [(3600, 10, 'Bạn đã gọi cả nhóm 10 lần trong một giờ. Hãy nhắc đúng người cần xem')],
    'khan': [(3600, 10, 'Bạn đã gửi 10 tin khẩn trong một giờ. Bỏ dấu Khẩn, hoặc gọi điện cho người cần gặp')],
    'sua': [(10, 25, NHANH), (60, 90, 'Bạn thao tác nhanh quá, chờ một phút rồi làm tiếp')],
    'yc': [(60, 60, 'Bạn thao tác nhanh quá, chờ một phút rồi làm tiếp')],  # gửi, sửa, rút yêu cầu ở Sổ yêu cầu
    'tim': [(60, 90, 'Bạn tìm nhanh quá, chờ một phút rồi tìm tiếp')],
    'anh': [(60, 60, 'Bạn gửi quá nhiều ảnh trong một phút. Chờ một phút rồi gửi tiếp')],
    'anh_nang': [(86400, 100 * MB, 'Hôm nay bạn đã gửi hơn 100 MB ảnh. Hãy gửi link thư mục ảnh thay cho từng tấm')],
}
TEN = {'tin': 'gửi tin', 'chuyen': 'chuyển tiếp tin', 'ca_nhom': 'gọi cả nhóm', 'khan': 'gửi tin khẩn', 'sua': 'sửa tin, thả icon', 'yc': 'sửa yêu cầu', 'tim': 'tìm tin', 'anh': 'gửi ảnh', 'anh_nang': 'gửi ảnh'}
_chan = _m.ChongDon(Loi, lambda uid, loai: nhat_ky(uid, 'Chat nội bộ', f'Tạm khóa gửi 5 phút vì {TEN[loai]} dồn dập'))


def qua(uid, loai, nang=1, noi_dung=None):
    _chan.qua(uid, loai, MUC[loai], nang, noi_dung)


def bo_dem():
    """Bộ đếm riêng cho việc ngoài gửi tin, để vượt mức ở đó không làm khóa phần gửi tin."""
    return _m.ChongDon(Loi)
