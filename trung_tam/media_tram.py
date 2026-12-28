"""Cửa vào của trạm dựng video: máy của công ty có Claude, chạy cong-cu/tram_media.py. Chỉ ba đường: lấy việc, báo tiến độ, trả kết quả.
Không cần đăng nhập nhưng phải có khóa trạm, tạo và thu hồi trong Phòng Media của từng dự án (loi/crm/media_viec.py giữ băm và kiểm khóa).
Khóa nằm trong thân gói gửi lên, không nằm trên đường dẫn nên không lọt vào nhật ký. Sai kiểu gì cũng trả cùng một câu."""
import json
import re
import threading
import time

from . import du_an
from .nen import Loi, route

MA_KHOA = re.compile(r'hpt_([a-z][a-z0-9-]{1,30})_\d{1,9}_[0-9a-f]{48}')  # cùng dạng với media_viec.DANG_KHOA
SAI = 'Khóa trạm không đúng hoặc đã bị thu hồi'
TRA_LON = 700_000  # byte: ảnh bìa đã thu nhỏ kèm vài dòng chữ
LUOT, SAI_NHIEU = (40, 60), (10, 600)  # (số lần, trong bao nhiêu giây) cho mỗi địa chỉ máy
_khoa, _luot, _sai = threading.Lock(), {}, {}


def _day(bang, ip, muc, ghi):
    """Đã chạm mức chưa. ghi: tính luôn lần này."""
    nay, (so, giay) = time.monotonic(), muc
    if len(bang) > 2000:  # nhiều địa chỉ lạ gọi vào: bỏ những chỗ đã nguội
        for k in [k for k, v in bang.items() if not v or nay - v[-1] >= giay]:
            del bang[k]
    ds = bang[ip] = [t for t in bang.get(ip, ()) if nay - t < giay]
    if len(ds) >= so:
        return True
    if ghi:
        ds.append(nay)
    return False


def _goi(x, viec, b, cho=15):
    with _khoa:
        if _day(_sai, x.ip, SAI_NHIEU, False):
            raise Loi('Sai khóa quá nhiều lần. Thử lại sau 10 phút', 429)
        if _day(_luot, x.ip, LUOT, True):
            raise Loi('Trạm gọi quá dày. Chờ một phút', 429)
    k = b.get('khoa')
    m = MA_KHOA.fullmatch(k) if isinstance(k, str) else None
    try:
        if not m or not du_an.co_khai(m[1]):
            raise Loi(SAI, 403)
        if not du_an.dang_chay(m[1]):
            raise Loi('Phần mềm đang khởi động lại, chờ vài phút rồi thử', 503)
        return du_an.goi(m[1], 'POST', f'/noi-bo/media/{viec}', b, cho=cho)
    except Loi as e:
        if e.code == 403:
            with _khoa:
                _day(_sai, x.ip, SAI_NHIEU, True)
        raise


@route('POST', '/tt/api/tram/lay', mo=True)
def lay(x):
    """{khoa, them?} -> một việc kèm lệnh, kịch bản, khung hình mẫu; hoặc {trong: true}."""
    return _goi(x, 'lay', x.body)


@route('POST', '/tt/api/tram/bao', mo=True)
def bao(x):
    """{khoa, ma, phan_tram, chu, hong?}"""
    return _goi(x, 'bao', x.body)


@route('POST', '/tt/api/tram/tra', raw=TRA_LON, mo=True)
def tra(x):
    """{khoa, ma, link, anh_bia (base64), ghi_chu}. Gửi lại nhiều lần vẫn là một phiên bản."""
    try:
        b = json.loads(x.raw or b'{}')
    except (ValueError, RecursionError):
        raise Loi('Dữ liệu gửi lên chưa đúng') from None
    if not isinstance(b, dict):
        raise Loi('Dữ liệu gửi lên chưa đúng')
    return _goi(x, 'tra', b, 30)
