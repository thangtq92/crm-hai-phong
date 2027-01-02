"""Sổ lượt hỏi GitHub dùng chung cho mọi việc nền đọc kho mã (pl_git.py, pl_github.py).
Không có khóa thì GitHub cho một máy 60 lượt mỗi giờ, cộng mọi chỗ gọi api.github.com. Mỗi tệp tự giữ trần riêng thì cộng lại vẫn quá, nên đếm chung ở đây."""
import threading
import time

TRAN = 54  # lượt mỗi giờ, chừa vài lượt phòng khi vừa mở lại máy nên chưa nhớ các lượt trước
_luot, _khoa = [], threading.Lock()


def _bo_cu():
    nay = time.monotonic()
    _luot[:] = [t for t in _luot if nay - t < 3600]
    return nay


def con():
    """Số lượt còn hỏi được lúc này."""
    with _khoa:
        _bo_cu()
        return max(0, TRAN - len(_luot))


def xin():
    """Lấy một lượt. False: đã hết, đừng gọi."""
    with _khoa:
        nay = _bo_cu()
        if len(_luot) >= TRAN:
            return False
        _luot.append(nay)
        return True
