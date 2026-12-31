"""Lệnh gửi lên nhưng chỉ đọc (ảnh trong Tin nhắn khách) không được xếp hàng sau người đang lưu, và vẫn kiểm đúng người xem."""
import contextlib
import sqlite3
import threading
import time

from .chat import _mo
from .chat_gia import KHOA_TK, ChatGia
from .pos_gia_ghi import GiaGhi, cho, noi_day

GIU = 3  # giây giả làm một lượt lưu lâu


@contextlib.contextmanager
def _dang_luu_lau(t):
    """Một lệnh lưu thật đang cầm khóa ghi của máy chủ, vì tệp dữ liệu bị chương trình khác giữ."""
    c = sqlite3.connect(t.db_path, timeout=10, isolation_level=None, check_same_thread=False)
    try:
        c.execute('BEGIN IMMEDIATE')
        kq = []
        lam = threading.Thread(target=lambda: kq.append(t.ql.post('tuy_chon', dong=20)))
        het = threading.Timer(GIU, lambda: c.execute('ROLLBACK'))
        lam.start()
        time.sleep(.4)  # lệnh lưu đã vào trong khóa
        het.start()
        yield kq
        lam.join(20)
        het.join(20)
    finally:
        c.close()


def kiem(t):
    ok, ql, s1, s2, pos, g = t.ok, t.ql, t.s1, t.s2, GiaGhi(), ChatGia()
    noi_day(t, pos)
    _mo(t, pos, g)
    ok('nối được Page', (r := ql.post('chat/cai/tai_khoan', khoa=KHOA_TK, chon=['p1']))[0] == 200, r)
    g.noi('h-anh', 'Khách Ảnh', (-5, 'k', 'Mẫu này giá sao'), giao='nv-1')
    ok('bật được', (r := ql.post('chat/cai/bat', bat=True, ngay=2))[0] == 200, r)
    ok('có hội thoại để thử', cho(lambda: t.sql("SELECT 1 FROM chat_hoi WHERE id='h-anh' AND can_tai=0"), 25), t.sql('SELECT id,can_tai FROM chat_hoi'))
    g.anh['k-h-anh'] = b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR\0\0\0\x28\0\0\0\x28' + b'0' * 50
    with _dang_luu_lau(t) as luu:
        luc = time.monotonic()
        r = s1.post('chat/anh', hoi='h-anh')
        mat = time.monotonic() - luc
        chua_xong = not luu
        khac, la, xau = (s2.post('chat/anh', hoi='h-anh')[0], t.la.post('chat/anh', hoi='h-anh')[0], [s1.post('chat/anh', hoi=h)[0] for h in (None, 'khong-co', ['h-anh'], 1)])
    ok('đang có người lưu lâu vẫn lấy được ảnh ngay', r[0] == 200 and r[1] == g.anh['k-h-anh'] and chua_xong and mat < GIU / 2, (r[0], round(mat, 2), luu))
    ok('sale khác, người chưa đăng nhập không lấy được', (khac, la) == (404, 401), (khac, la))
    ok('mã hội thoại sai kiểu, không có thì báo gọn', all(m in (400, 404) for m in xau), xau)
    ok('lượt lưu kia vẫn xong bình thường', luu and luu[0][0] == 200, luu)
