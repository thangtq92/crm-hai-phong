"""Dọn nhẹ một chương trình đang chạy: gộp nhật ký ghi của SQLite, trả RAM thừa. Dự án và Trung tâm dùng chung nên tệp này không nạp gì của dự án."""
import ctypes
import gc
import logging
import os
import sqlite3


def rss():
    """RAM chương trình này đang giữ (MB). Máy Windows (chỉ để thử) thì không đo."""
    try:
        with open('/proc/self/status') as f:
            return next(int(d.split()[1]) // 1024 for d in f if d.startswith('VmRSS'))
    except (OSError, StopIteration):
        return None


def tra_ram():
    """Trả phần RAM không còn dùng cho máy."""
    gc.collect()
    if os.name != 'nt':
        try:
            ctypes.CDLL('libc.so.6').malloc_trim(0)
        except (OSError, AttributeError):
            pass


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
