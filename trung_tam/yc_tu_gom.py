"""CRM tự lấy tài liệu yêu cầu theo giờ, khỏi chờ người bấm nút Tổng hợp yêu cầu. Cùng một đường với nút đó (yc_duyet.gom): chỉ đọc tài liệu, mục mới vào ngăn Chờ duyệt, không tự duyệt.

Chỉ chạy trên máy chủ thật (có mã bản) của nhà mình: máy chạy thử, bài kiểm và khách thuê không tự gọi Google."""
import logging
import threading
import time

from . import goi_thue, nen, so_loi, yc_duyet as Y
from .nen import Loi, bay_gio

NHIP = 600  # giây giữa hai lần lấy
_loi = {'cau': '', 'luc': ''}


def mot_lan():
    """Lấy một lần. Hỏng thì giữ câu báo cho màn và chờ nhịp sau, không ném lỗi: danh sách cũ vẫn còn nguyên."""
    try:
        Y.gom(None, tu_dong=True)
        _loi.update(cau='', luc='')
    except Loi as e:
        _loi.update(cau=e.msg, luc=bay_gio())
    finally:
        nen.nha()


def tinh_trang():
    """{cau, luc} của lần tự lấy vừa hỏng, rỗng khi đang tốt."""
    return dict(_loi)


def _vong():
    lan = 0.0
    while True:
        nen.nghi(30)
        try:
            if not lan or time.monotonic() - lan >= NHIP:
                lan = time.monotonic()
                mot_lan()
        except Exception:
            logging.exception('Tự lấy tài liệu yêu cầu bị lỗi')


def khoi_tao():
    if so_loi.BAN and not goi_thue.LA_KHACH:
        threading.Thread(target=_vong, daemon=True, name='yc-tu-gom').start()
