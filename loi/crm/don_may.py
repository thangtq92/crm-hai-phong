"""Giữ RAM gọn cho một chương trình đang chạy: cách xin RAM của máy, trần bộ đệm dữ liệu, gộp nhật ký ghi, trả RAM thừa.
Dự án và Trung tâm dùng chung nên tệp này không nạp gì của dự án."""
import ctypes
import gc
import logging
import os
import shutil
import sqlite3
import time
from collections import namedtuple
from functools import wraps

# Linux cho mỗi luồng một vùng RAM riêng (tới 8 vùng mỗi nhân), vùng nào từng phình thì giữ luôn. Phần mềm này có vài chục luồng thay nhau làm việc ngắn,
# nên hai vùng là đủ; mảng từ 128 KB xin thẳng từ máy và trả ngay khi dùng xong. Tên biến do thư viện C của Linux đặt, máy khác bỏ qua
VUNG, MANG_LON = 2, 131072
MOI_TRUONG = {'MALLOC_ARENA_MAX': str(VUNG), 'MALLOC_TRIM_THRESHOLD_': str(MANG_LON), 'MALLOC_MMAP_THRESHOLD_': str(MANG_LON)}


def _libc():
    return ctypes.CDLL('libc.so.6') if os.name != 'nt' else None


def dat_cap_phat():
    """Đặt cách xin RAM cho chính chương trình đang chạy, gọi trước khi mở luồng. Chương trình con thì đưa MOI_TRUONG vào lúc mở. Trả True nếu máy nhận."""
    try:
        c = _libc()
        return bool(c) and all([c.mallopt(k, v) for k, v in ((-8, VUNG), (-1, MANG_LON), (-3, MANG_LON))])  # M_ARENA_MAX, M_TRIM_THRESHOLD, M_MMAP_THRESHOLD
    except (OSError, AttributeError):
        return False


def rss():
    """RAM chương trình này đang giữ (MB). Máy Windows (chỉ để thử) thì không đo."""
    try:
        with open('/proc/self/status') as f:
            return next(int(d.split()[1]) // 1024 for d in f if d.startswith('VmRSS'))
    except (OSError, StopIteration):
        return None


def tra_ram(gom=True):
    """Trả phần RAM không còn dùng cho máy. gom=False: khỏi dò rác Python, chỉ vài phần nghìn giây, chạy lúc nào cũng được."""
    if gom:
        gc.collect()
    try:
        c = _libc()
        if c:
            c.malloc_trim(0)
    except (OSError, AttributeError):
        pass


def tran_dem(tep, it=8, nhieu=32):
    """Trần bộ đệm dữ liệu (MB) cho cả chương trình, mọi kết nối cộng lại: một phần tư cỡ tệp dữ liệu, trong khoảng it..nhieu.
    Tệp nhỏ thì khỏi giữ chỗ thừa; tệp lớn thì phần còn lại đã có bộ đệm của hệ điều hành, máy cần RAM là tự nhường."""
    return max(it, min(nhieu, (os.path.getsize(tep) >> 22) if os.path.exists(tep) else 0))


def dat_tran_dem(c, mb):
    """soft_heap_limit là trần chung của cả chương trình: chạm trần thì SQLite dùng lại trang cũ thay vì xin thêm RAM, không câu lệnh nào bị lỗi vì nó."""
    return c.execute(f'PRAGMA soft_heap_limit={mb << 20}').fetchone()[0]


_Dem = namedtuple('_Dem', 'hits misses maxsize currsize')


def nho_gon(toi_da):
    """Như lru_cache, cho hàm nhận một câu chữ dài và trả một số nhỏ: chỉ giữ dấu 64 bit của câu, không giữ câu. Mười hai nghìn địa chỉ còn khoảng 1 MB."""
    def deco(fn):
        kho, dem = {}, [0, 0]

        @wraps(fn)
        def lam(s):
            k = hash(s)
            v = kho.get(k)
            dem[v is None] += 1
            if v is None:
                if len(kho) >= toi_da:
                    kho.clear()
                v = kho[k] = fn(s)
            return v
        lam.cache_info, lam.cache_clear, lam.gon = lambda: _Dem(*dem, toi_da, len(kho)), kho.clear, True
        return lam
    return deco


class Ranh:
    """Biết lúc chương trình rảnh để trả RAM: lam() mỗi khi có việc, den() đúng một lần sau `giay` giây không ai gọi."""
    def __init__(self, giay=180):
        self.giay, self.cuoi, self.da = giay, time.monotonic(), False

    def lam(self):
        self.cuoi, self.da = time.monotonic(), False

    def den(self):
        if self.da or time.monotonic() - self.cuoi < self.giay:
            return False
        self.da = True
        return True


RANH, DA_TRA = Ranh(), {'lan': 0, 'mb': 0}  # dùng chung cho cả chương trình; số lần và số MB đã tự trả từ lúc mở
DEU = 600  # giây: đang có người dùng thì cứ ngần này trả một lần nhẹ


def vong_gon(khi_ranh, khi_deu=lambda: None, nhip=20, viec=()):
    """Chạy nền suốt đời chương trình. Không ai dùng ba phút: bỏ bộ đệm (khi_ranh) rồi trả hết RAM thừa. Đang bận: mười phút trả nhẹ một lần, không ai phải chờ.
    Nhờ vậy RAM không leo dần theo giờ chạy: giờ cao điểm phình ra bao nhiêu thì vắng người lại xẹp về bấy nhiêu.
    viec: các việc nền nhẹ gọi mỗi nhịp (core.VIEC_NEN), một việc hỏng không dừng vòng."""
    deu = time.monotonic()
    while True:
        time.sleep(nhip)
        for v in viec:
            try:
                v()
            except Exception:
                logging.exception('Việc nền %s', getattr(v, '__module__', ''))
        ranh = RANH.den()
        if not ranh and time.monotonic() - deu < DEU:
            continue
        deu, truoc = time.monotonic(), rss()
        try:
            khi_ranh() if ranh else khi_deu()
        except Exception:
            logging.exception('Trả RAM')
        tra_ram(ranh)
        DA_TRA['lan'] += 1
        DA_TRA['mb'] += max(0, (truoc or 0) - (rss() or 0))


def thu_nho(tep, it=8 << 20, phan=.2):
    """Tệp dữ liệu có nhiều chỗ trống (dữ liệu đã xóa nhưng tệp chưa nhỏ lại) thì sắp lại cho gọn. Trả số byte bớt được.
    Chỉ gọi lúc vắng: người đang ghi phải chờ tới khi xong, chừng một giây cho mỗi 50 MB. Hỏng giữa chừng thì SQLite tự giữ nguyên tệp cũ."""
    c = sqlite3.connect(tep, timeout=1, isolation_level=None)
    try:
        co, trang, trong = (c.execute(f'PRAGMA {x}').fetchone()[0] for x in ('page_size', 'page_count', 'freelist_count'))
        if trong * co < it or trong < trang * phan or shutil.disk_usage(os.path.dirname(tep)).free < trang * co * 3:
            return 0
        c.execute('VACUUM')
        return (trang - c.execute('PRAGMA page_count').fetchone()[0]) * co
    except sqlite3.OperationalError:
        logging.info('Dữ liệu đang bận, để đêm sau thu nhỏ')
        return 0
    finally:
        c.close()


def gop_nhat_ky(tep):
    """Gộp nhật ký ghi (WAL) vào tệp dữ liệu chính. Trả (byte trước, byte sau). Đang có người đọc hay ghi thì gộp phần làm được, không bắt ai chờ lâu."""
    nang = lambda: os.path.getsize(tep + '-wal') if os.path.exists(tep + '-wal') else 0
    truoc = nang()
    c = sqlite3.connect(tep, timeout=1)
    try:
        c.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
    except sqlite3.OperationalError:
        logging.info('Nhật ký ghi đang có người dùng, để lượt sau gộp')
    finally:
        c.close()
    return truoc, nang()
