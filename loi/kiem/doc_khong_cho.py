"""Mở danh sách việc, Dashboard đúng lúc có mốc dồn cần gộp mà người khác đang lưu lâu: vẫn mở ngay, số quá hạn không đổi, hết bận thì mốc được gộp.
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
    # Chương trình khác (sao lưu, khôi phục) giữ tệp dữ liệu rồi nhả mà không đổi gì: mở ngay, lượt sau gộp
    don()
    ql.get('viec/dem')  # dòng thêm thẳng vào kho để lại sổ chờ tính: tính nốt trước, không thì lượt sau tưởng có thay đổi
    c = sqlite3.connect(t.db_path, timeout=10, isolation_level=None)
    try:
        c.execute('BEGIN IMMEDIATE')
        luc = time.monotonic()
        ma, mat = ql.get('dashboard')[0], time.monotonic() - luc
    finally:
        c.close()
    # Tệp vẫn đang bị giữ lúc nhận trả lời. Trước đây chờ đủ 15 giây rồi báo lỗi 500
    ok('tệp dữ liệu bị giữ: dashboard vẫn mở được, không chờ hết hạn của tệp', ma == 200 and mat < 5, (ma, round(mat, 2)))
    ql.get('dashboard')
    ok('nhả ra, không bảng nào đổi: dashboard lượt sau vẫn gộp', cho() == 1, cho())
