"""Kiểm phần nhớ theo ngày của Sức khỏe hệ thống: số trả ra bằng cộng thẳng từng dòng. Chạy: python -X utf8 -B trung_tam/kiem/suc_khoe_nho_kiem.py"""
import json
import os
import random
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from trung_tam import suc_khoe as sk  # noqa: E402

hong = []


def kt(ten, dung, them=''):
    if not dung:
        hong.append(ten)
    print('  đạt ' if dung else '  HỎNG', ten, '' if dung else them)


def nho_ngay(c):
    """Ngày đã qua được nhớ sẵn phần cộng: mọi con số phải bằng cộng thẳng từng dòng, kể cả khi ngày cũ bị ghi thêm, sửa hay gộp lại."""
    rd = random.Random(7)
    c.execute('DELETE FROM duong')
    ngay = [sk.lui_ngay(i)[:10] for i in range(12, -1, -1)]
    c.executemany('INSERT INTO duong VALUES(?,?,?,?,?,?,?,?)', [(f'{n}T{g:02d}', ma, d, rd.randint(1, 9), round(rd.random() * 9e4, 1), round(rd.random() * 9e3, 1), rd.randint(0, 2), json.dumps([rd.randint(0, 5) for _ in range(len(sk.MOC) + 1)]))
                                                                for n in ngay for g in (0, 9, 23) for ma in ('mot', 'hai') for d in ('GET /api/x', 'GET /api/hoi_quy', 'GET /api/cham_lai_khach_hang', 'GET Tệp giao diện, ảnh')])

    def khop(tu, den='9'):
        that = {}
        for r in c.execute('SELECT * FROM duong WHERE gio>=? AND gio<?', (tu, den)):
            v = that.setdefault((r['ma'], r['duong'].replace('hoi_quy', 'cham_lai_khach_hang')), [0, 0.0, 0, 0, [0] * (len(sk.MOC) + 1)])
            v[:] = [v[0] + r['lan'], v[1] + r['tong'], max(v[2], r['lau']), v[3] + r['hong'], [p + q for p, q in zip(v[4], json.loads(r['o']))]]
        kq = sk._toc(c, tu, den, 10)
        co = {(r['ma'], r['duong']): (r['lan'], r['tong'], r['lau'], r['hong'], r['p50'], r['p95']) for r in kq['duong']}
        return co == {k: (v[0], round(v[1]), round(v[2]), v[3], sk.phan_vi(v[4], 50, v[2]), sk.phan_vi(v[4], 95, v[2])) for k, v in that.items()} and kq['lan'] == sum(v[0] for k, v in that.items() if 'Tệp' not in k[1])
    khoang = [(ngay[0], '9'), (ngay[5] + 'T09', '9'), (ngay[5] + 'T09', ngay[8] + 'T09'), (ngay[-1], '9'), (ngay[6], ngay[7]), ('9', '9')]
    kt('nhớ theo ngày: mọi khoảng bằng cộng thẳng từng dòng, lượt đầu và lượt nhớ', all(khop(*k) for k in khoang * 2) and len(sk._ngay_cu) == sk.NHO_NGAY, ([khop(*k) for k in khoang], len(sk._ngay_cu)))
    kq = []
    for lenh in ("UPDATE duong SET lan=lan+3 WHERE gio LIKE ?", "UPDATE duong SET hong=hong+1 WHERE gio LIKE ?", "UPDATE duong SET lau=99999 WHERE gio LIKE ?", "DELETE FROM duong WHERE gio LIKE ? AND ma='hai'", "DELETE FROM duong WHERE gio LIKE ?"):
        c.execute(lenh, (ngay[7] + '%',))
        kq.append(khop(ngay[0]))
    c.commit()
    kt('ngày cũ bị ghi thêm, sửa, xóa thì cộng lại', all(kq), kq)
    c.isolation_level = None
    sk.gop_ngay(c, 4)
    kt('gộp ngày cũ thành một dòng thì số không đổi cách tính', khop(ngay[0]) and khop(ngay[6]))


c = sqlite3.connect(':memory:')
c.row_factory = sqlite3.Row
c.executescript(sk.SCHEMA)
nho_ngay(c)
c.close()
print(f'suc_khoe_nho_kiem.py: {3 - len(hong)}/3 đạt')
sys.exit(1 if hong else 0)
