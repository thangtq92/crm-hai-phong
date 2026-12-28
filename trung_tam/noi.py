"""Kết nối dữ liệu của Trung tâm, và chỗ nạp các tệp dùng chung với dự án.

Mỗi luồng mượn một kết nối khi cần (muon) và trả lại khi xong yêu cầu (nha); việc nền trả trước khi ngủ (nghi). Trước 28/12 mỗi luồng giữ riêng một kết nối
tới lúc luồng tắt: ba chục trình duyệt đang mở và hơn chục việc nền là hơn 90 tệp mở cùng lúc, mỗi kết nối một bộ đệm và một bản sơ đồ bảng riêng."""
import importlib.util
import os
import sqlite3
import threading
import time

LOI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'loi')
SAN = 3  # mỗi tệp dữ liệu giữ sẵn ngần này kết nối cho lượt sau, thừa thì đóng
TRAN_MB = 16  # trần bộ đệm dữ liệu của cả Trung tâm, mọi kết nối cộng lại


def nap_loi(ten, tep):
    """Nạp đúng một tệp của loi/crm, không nạp gói crm của dự án."""
    s = importlib.util.spec_from_file_location(ten, os.path.join(LOI, 'crm', tep))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


don_may, san, nen_tep = nap_loi('don_may', 'don_may.py'), nap_loi('san_gui_tin', 'san.py'), nap_loi('nen_tep', 'nen_tep.py')


class Giu:
    """Giữ một kết nối, không ai giữ nữa là đóng ngay. Để trần thì Python 3.14 chờ đợt dọn rác mới đóng: 28/12 trang chính hết chỗ mở tệp sau bốn giờ."""
    __slots__ = ('c',)

    def __init__(self, tep):
        self.c = sqlite3.connect(tep, timeout=15, isolation_level=None, check_same_thread=False, cached_statements=64)
        self.c.row_factory = sqlite3.Row
        don_may.dat_tran_dem(self.c, TRAN_MB)
        self.c.execute('PRAGMA cache_size=-1024')  # tệp vài MB, hệ điều hành đã giữ sẵn trong RAM
        self.c.execute('PRAGMA synchronous=NORMAL')
        self.c.execute('PRAGMA foreign_keys=ON')

    def __del__(self):
        if hasattr(self, 'c'):  # mở không được thì chưa có gì để đóng
            self.c.close()


_rieng, _san, _khoa = threading.local(), {}, threading.Lock()
_canh, _khoa_canh, _lan = {}, threading.Lock(), [0]  # xem dau()


def muon(tep):
    """Kết nối của luồng đang chạy tới tệp này. Giữ tới lúc nha() hoặc luồng tắt."""
    kho = _rieng.__dict__.setdefault('kho', {})
    if tep not in kho:
        with _khoa:
            ds = _san.get(tep)
            g = ds.pop() if ds else None
        kho[tep] = g or Giu(tep)
    return kho[tep].c


def nha():
    """Luồng này xong việc: trả kết nối cho luồng khác dùng. KHÔNG dùng tiếp biến kết nối đã lấy trước đó, gọi db() lại."""
    for tep, g in _rieng.__dict__.pop('kho', {}).items():
        if g.c.in_transaction:  # việc bị ngắt giữa chừng: bỏ phần dở, không đưa kết nối đó cho ai
            g.c.rollback()
            g.c.close()
            continue
        with _khoa:
            ds = _san.setdefault(tep, [])
            if len(ds) < SAN:
                ds.append(g)
                continue
        g.c.close()


def nghi(giay):
    """Việc nền ngủ tới lượt sau, không giữ kết nối nào trong lúc ngủ."""
    nha()
    time.sleep(giay)


def dau(tep):
    """Giá trị đổi mỗi khi có ai lưu vào tệp này, kể cả chương trình khác. Để nơi nhớ tạm số tính từ tệp biết lúc phải tính lại.
    Hỏi bằng một kết nối riêng không bao giờ ghi, vì data_version không báo lượt lưu của chính kết nối đang hỏi."""
    with _khoa_canh:
        if tep not in _canh:
            _lan[0] += 1  # mở lại thì data_version đếm lại từ đầu, có thể trùng số cũ
            _canh[tep] = _lan[0], Giu(tep)
        lan, g = _canh[tep]
        return lan, g.c.execute('PRAGMA data_version').fetchone()[0]


def rut():
    """Đóng hết kết nối đang để sẵn. Trả số kết nối vừa đóng."""
    with _khoa:
        ds = [g for v in _san.values() for g in v]
        _san.clear()
    with _khoa_canh:
        ds += [g for _, g in _canh.values()]
        _canh.clear()
    for g in ds:
        g.c.close()
    return len(ds)
