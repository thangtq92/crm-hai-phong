"""Mở danh sách việc, Dashboard đúng lúc có mốc dồn cần gộp mà người khác đang lưu lâu: vẫn mở ngay, số quá hạn ở mọi màn bằng nhau và bằng lúc đã gộp, hết bận thì mốc được gộp.
Trước đây lượt đọc đó xếp hàng chờ khóa ghi tới 12 giây rồi báo Máy chủ đang bận (YC-152, 202, 222, 223)."""
import sqlite3
import time

from .khong_cho_khoa import GIU, _dang_luu_lau

DUONG = ('viec', 'dashboard', 'viec/hom_nay', 'viec/thang', 'bang')


def kiem(t):
    ok, ql = t.ok, t.ql
    k = t.khach(t.s1)
    chu = t.sql('SELECT owner_id FROM customers WHERE id=?', k)[0][0]
    cho = lambda: t.sql("SELECT COUNT(*) FROM tasks WHERE customer_id=? AND kind='cskh' AND status='cho'", k)[0][0]  # noqa: E731

    def don():
        """Hai mốc chăm cùng quá hạn: lượt mở màn kế tiếp phải gộp còn một."""
        t.sql("DELETE FROM tasks WHERE customer_id=? AND kind='cskh'", k)
        for due in ('2020-01-01', '2020-01-05'):
            t.sql("INSERT INTO tasks(customer_id,owner_id,kind,milestone,title,due,created) VALUES(?,?,'cskh',3,'Mốc thử',?,'2020-01-01 08:00')", k, chu, due)

    ql.get('viec')  # gộp hết mốc có sẵn
    for d in DUONG:
        don()
        with _dang_luu_lau(t) as luu:
            luc = time.monotonic()
            ma, kq = ql.get(d)
            mat, con = time.monotonic() - luc, not luu
        ok(f'{d}: người khác đang lưu lâu vẫn mở được ngay', ma == 200 and con and mat < GIU / 2, (ma, round(mat, 2), con, str(kq)[:150]))
        ma = ql.get(d)[0]
        ok(f'{d}: hết bận thì lượt mở sau gộp', (ma, cho()) == (200, 1), (ma, cho()))
    for d in DUONG:
        don()
        ma = ql.get(d)[0]
        ok(f'{d}: máy rảnh thì gộp mốc dồn ngay trong lượt mở', (ma, cho()) == (200, 1), (ma, cho()))
    don()
    so = len([v for v in ql.get('viec')[1]['ds'] if v['title'] == 'Mốc thử'])
    ok('danh sách trả về đã là số sau khi gộp', so == 1, so)
    _cung_so(t, k, chu)
    _tep_bi_giu(t, don, cho)


def _cung_so(t, k, chu):
    """Nhiều khách, mỗi khách hai mốc dồn: lúc máy bận mọi màn báo cùng số, và bằng số sau khi gộp."""
    ok, ql, N = t.ok, t.ql, 20
    ds = [k] + [t.khach(t.s1) for _ in range(N - 1)]

    def so():
        """{màn: số việc chăm quá hạn}. Mỗi màn mở khi khóa ghi còn bị giữ."""
        h, m, v = ql.get('viec/hom_nay')[1], ql.get('viec', muc='qua_han')[1], ql.get('viec', den='2020-12-31')[1]
        return {'dashboard': ql.get('dashboard')[1]['can']['qua_han'], 'viec/dem': ql.get('viec/dem')[1]['qua_han'], 'hom_nay': sum(h['so']['qua_han'].values()), 'hom_nay ds': len(h['qua_han']),
                'hom_nay người': sum(r['n'] for r in h['qua_nv']), 'viec muc': sum(m['so']['qua_han'].values()), 'viec muc tổng': m['tong'], 'viec': len(v['ds']), 'viec trang': ql.get('viec', den='2020-12-31', trang=1)[1]['tong'],
                'thang': ql.get('viec/thang')[1]['qua_han']['tong'], 'tuan': sum(map(len, ql.get('viec/tuan', tu='2020-01-01', moi=20)[1]['ngay'].values())), 'goi': ql.get('viec/hom_nay', goi=1)[1]['qua_han']}
    t.sql("DELETE FROM tasks WHERE due<'2021-01-01'")
    for c in ds:
        t.sql("DELETE FROM tasks WHERE customer_id=? AND kind='cskh'", c)
        for due in ('2020-01-01', '2020-01-05'):
            t.sql("INSERT INTO tasks(customer_id,owner_id,kind,milestone,title,due,created) VALUES(?,?,'cskh',3,'Mốc thử',?,'2020-01-01 08:00')", c, chu, due)
    ql.get('viec/dem')
    c = sqlite3.connect(t.db_path, timeout=10, isolation_level=None)  # giữ tới khi đọc xong mọi màn, không phụ thuộc máy nhanh hay chậm
    try:
        c.execute('BEGIN IMMEDIATE')
        ban = so()
        con = c.execute("SELECT COUNT(*) FROM tasks WHERE status='cho' AND title='Mốc thử'").fetchone()[0]
    finally:
        c.close()
    ok('lúc bận: chưa gộp được mốc nào mà mọi màn đã cùng một số', con == 2 * N and set(ban.values()) == {N}, (con, ban))
    sau = so()
    con = t.sql("SELECT COUNT(*) FROM tasks WHERE status='cho' AND title='Mốc thử'")[0][0]
    ok('hết bận: đã gộp, số các màn giữ nguyên', con == N and sau == ban, (con, sau))


def _tep_bi_giu(t, don, cho):
    """Chương trình khác (sao lưu, khôi phục) giữ tệp dữ liệu rồi nhả mà không đổi gì: mở ngay, lượt sau gộp.
    Lấy lượt nhanh nhất trong ba: chờ lâu thật thì lượt nào cũng lâu, máy khựng một nhịp thì không."""
    ok, ql, mat, ma = t.ok, t.ql, [], []
    for _ in range(3):
        don()
        ql.get('viec/dem')  # dòng thêm thẳng vào kho để lại sổ chờ tính: tính nốt trước, không thì lượt sau tưởng có thay đổi
        c = sqlite3.connect(t.db_path, timeout=10, isolation_level=None)
        try:
            c.execute('BEGIN IMMEDIATE')
            luc = time.monotonic()
            ma.append(ql.get('dashboard')[0])
            mat.append(round(time.monotonic() - luc, 2))
        finally:
            c.close()
    ok('tệp dữ liệu bị giữ: dashboard vẫn mở được, chỉ chờ chừng nửa giây', ma == [200] * 3 and min(mat) < 1, (ma, mat))
    ql.get('dashboard')
    ok('nhả ra, không bảng nào đổi: dashboard lượt sau vẫn gộp', cho() == 1, cho())
