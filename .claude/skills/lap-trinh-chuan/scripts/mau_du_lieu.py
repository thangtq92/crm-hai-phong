"""Mẫu SQLite cho phần mềm nội bộ: ghi ngắn, chống ghi trùng, trừ kho không âm, sao lưu có thử đọc lại.
Chạy trực tiếp thì tự kiểm trên tệp tạm: python3 mau_du_lieu.py"""
import json
import os
import sqlite3
import tempfile
import threading
from contextlib import closing, contextmanager


def mo(tep):
    """Mỗi luồng một kết nối. Dùng xong phải đóng: with closing(mo(tep)) as c."""
    c = sqlite3.connect(tep, timeout=10, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA journal_mode=WAL')   # người đọc không chờ người ghi
    c.execute('PRAGMA foreign_keys=ON')
    return c


@contextmanager
def ghi(c):
    """Giao dịch ghi. IMMEDIATE giữ chỗ ghi ngay nên đọc rồi ghi không bị người khác chen giữa.
    Bên trong chỉ có câu lệnh dữ liệu: không gọi mạng, không đọc tệp lớn."""
    c.execute('BEGIN IMMEDIATE')
    try:
        yield c
    except BaseException:
        c.execute('ROLLBACK')
        raise
    c.execute('COMMIT')


def dung_bang(c):
    c.executescript('''
        CREATE TABLE IF NOT EXISTS hang(id INTEGER PRIMARY KEY, ten TEXT NOT NULL, con INTEGER NOT NULL CHECK(con>=0), gia INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS don(id INTEGER PRIMARY KEY, hang_id INTEGER NOT NULL REFERENCES hang(id), so INTEGER NOT NULL, gia INTEGER NOT NULL);
        CREATE INDEX IF NOT EXISTS don_hang ON don(hang_id);
        CREATE TABLE IF NOT EXISTS yeu_cau(ma TEXT PRIMARY KEY, tra TEXT NOT NULL);
    ''')


def tao_don(c, ma_yc, hang_id, so):
    """ma_yc do phía gửi sinh ra, giữ nguyên khi gửi lại. Gửi lại thì trả đúng kết quả cũ, không tạo đơn thứ hai."""
    if not isinstance(so, int) or isinstance(so, bool) or not 0 < so <= 1000:
        raise ValueError('Số lượng phải từ 1 tới 1.000')
    with ghi(c):
        if cu := c.execute('SELECT tra FROM yeu_cau WHERE ma=?', (ma_yc,)).fetchone():
            return json.loads(cu['tra'])
        if not c.execute('UPDATE hang SET con=con-? WHERE id=? AND con>=?', (so, hang_id, so)).rowcount:
            raise ValueError('Không đủ hàng')
        don = c.execute('INSERT INTO don(hang_id,so,gia) SELECT id,?,gia FROM hang WHERE id=?', (so, hang_id)).lastrowid  # chép giá lúc bán
        tra = {'don': don}
        c.execute('INSERT INTO yeu_cau VALUES(?,?)', (ma_yc, json.dumps(tra)))
        return tra


def lay_theo_ds(c, ids):
    """Lấy nhiều dòng một lượt, không truy vấn trong vòng lặp, không ghép chuỗi."""
    return c.execute('SELECT * FROM hang WHERE id IN (SELECT value FROM json_each(?)) ORDER BY id LIMIT 500', (json.dumps(list(ids)),)).fetchall()


def sao_luu(tep, dich):
    """Chép lúc đang chạy, thử đọc lại, đạt mới thay bản cũ."""
    tam = dich + '.tam'
    if os.path.exists(tam):
        os.remove(tam)
    with closing(mo(tep)) as a, closing(sqlite3.connect(tam)) as b:
        a.backup(b)
        if b.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise RuntimeError('Bản sao hỏng, giữ bản cũ')
    os.replace(tam, dich)


def tu_kiem():
    with tempfile.TemporaryDirectory() as d:
        tep = os.path.join(d, 'thu.db')
        with closing(mo(tep)) as c:
            dung_bang(c)
            c.execute("INSERT INTO hang VALUES(1,'Hàng thử',10,50000),(2,'Hàng hai',5,70000)")
            assert tao_don(c, 'a', 1, 2) == tao_don(c, 'a', 1, 2), 'gửi lại phải ra cùng kết quả'
            assert c.execute('SELECT con FROM hang WHERE id=1').fetchone()[0] == 8
            c.execute('UPDATE hang SET gia=99000 WHERE id=1')
            assert c.execute('SELECT gia FROM don').fetchone()[0] == 50000, 'đổi bảng giá không đổi đơn cũ'
            assert len(lay_theo_ds(c, [1, 2, 9])) == 2

        def mua(i):
            with closing(mo(tep)) as k:
                try:
                    tao_don(k, f'l{i}', 1, 1)
                except ValueError:
                    pass
        ds = [threading.Thread(target=mua, args=(i,)) for i in range(20)]
        [t.start() for t in ds]
        [t.join() for t in ds]
        with closing(mo(tep)) as c:
            assert c.execute('SELECT con FROM hang WHERE id=1').fetchone()[0] == 0, 'kho không âm'
            assert c.execute('SELECT COUNT(*) FROM don').fetchone()[0] == 9, '20 người mua 8 món còn lại chỉ ra 8 đơn'
        sao_luu(tep, os.path.join(d, 'sao.db'))
        with closing(sqlite3.connect(os.path.join(d, 'sao.db'))) as c:
            assert c.execute('SELECT COUNT(*) FROM don').fetchone()[0] == 9
    print('Đạt hết')


if __name__ == '__main__':
    tu_kiem()
