"""Kiểm số thật mỗi ngày: đếm đúng đơn theo ngày, giờ, phút; chưa đo được thì để trống; đo rồi thì giữ; chỉ Chủ hệ thống xem. Chạy: python3 -X utf8 -B trung_tam/kiem/so_that_kiem.py"""
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import nen, so_that as ST, suc_khoe as sk  # noqa: E402

D = '/tt/api/suc-khoe/so-that'
with May(8817) as m:
    kt, ngay = m.kt, lambda n: nen.lui_ngay(n)[:10]
    nen.DU_LIEU, nen.DB_PATH = m.tam, os.path.join(m.tam, 'trung-tam', 'crm.db')

    def du_an(ma, dong=(), bang=True):
        os.makedirs(os.path.join(m.tam, ma), exist_ok=True)
        c = sqlite3.connect(os.path.join(m.tam, ma, 'crm.db'))
        if bang:
            c.execute('CREATE TABLE IF NOT EXISTS orders(created TEXT, cu INTEGER, phone TEXT)')
            c.executemany('INSERT INTO orders VALUES(?,?,?)', [(*i, '0912345678') for i in dong])
        c.commit()
        c.close()
    du_an('ban-le', [(f'{ngay(2)}T09:{i // 20:02}:{i % 60:02}', 0) for i in range(50)] + [(f'{ngay(2)}T15:00:0{i}', 0) for i in range(10)] + [(f'{ngay(1)}T08:00:00', 0)] * 3
          + [(f'{ngay(2)}T10:00:00', 1)] * 500 + [(f'{ngay(40)}T10:00:00', 0)] * 9 + [(f'{nen.hom_nay()}T00:00:01', 0)] * 7)
    du_an('chua-co-bang', bang=False)
    c = sk.mo()
    c.execute('DELETE FROM may')
    c.executemany('INSERT INTO may VALUES(?,1,1,1,1,?)', [(f'{ngay(2)}T0{i}:00', json.dumps({'rieng': {'ban-le': 90 + i, 'x': None}})) for i in range(5)])
    for g, d, n in ((f'{ngay(2)}T09', 'POST /api/don', 40), (f'{ngay(2)}T09', 'POST /api/khach', 5), (f'{ngay(2)}T10', 'POST /api/don', 30), (f'{ngay(2)}T09', 'GET /api/don', 999), (f'{ngay(12)}T00', 'POST /api/don', 800)):
        c.execute("INSERT INTO duong VALUES(?,'ban-le',?,?,1,1,0,'[]')", (g, d, n))
    ST.do(c)
    lay = lambda n, ma='ban-le': dict(c.execute('SELECT * FROM so_that WHERE ngay=? AND ma=?', (ngay(n), ma)).fetchone() or {})  # noqa: E731
    v = lay(2)
    kt('đếm đúng đơn, giờ đông nhất, phút đông nhất; bỏ đơn cũ nhập một lần', (v['don'], v['don_gio'], v['don_phut']) == (60, 50, 20), v)
    kt('lượt ghi cộng mọi chức năng trong một giờ, không tính lượt xem', v['ghi_gio'] == 45, v)
    kt('RAM lấy số cao nhất trong ngày', v['ram'] == 94, v)
    kt('ngày không có đơn là 0, cỡ dữ liệu của ngày chưa đo là trống', lay(5)['don'] == 0 and lay(5)['mb'] is None and lay(1)['mb'] is not None, (lay(5), lay(1)))
    kt('ngày cũ đã gộp: lượt ghi theo giờ là chưa biết, không lấy cả ngày thay', lay(12)['ghi_gio'] is None, lay(12))
    kt('hôm nay chưa hết ngày nên chưa ghi', not c.execute('SELECT 1 FROM so_that WHERE ngay>=?', (nen.hom_nay(),)).fetchone() and c.execute("SELECT COUNT(*) FROM so_that WHERE ma='ban-le'").fetchone()[0] == ST.NGAY)
    kt('dự án không đọc được số đơn thì không ghi khống', not lay(2, 'chua-co-bang'))
    du_an('ban-le', [(f'{ngay(2)}T09:00:00', 0)] * 100)
    n = ST.do(c)
    kt('đơn về trễ: ba ngày gần nhất đếm lại, số khác giữ nguyên, không thêm dòng', n == 2 * ST.LAI and lay(2)['don'] == 160 and lay(2)['ram'] == 94 and c.execute("SELECT COUNT(*) FROM so_that WHERE ma='ban-le'").fetchone()[0] == ST.NGAY, (n, lay(2)))
    du_an('ban-le', [(f'{ngay(6)}T09:00:00', 0)] * 9)
    ST.do(c)
    kt('ngày cũ hơn thì giữ số đã đo', lay(6)['don'] == 0)
    kt('có đo mà không ai lưu gì thì là 0', (c.execute("INSERT INTO duong VALUES(?,'ban-le','GET /x',5,1,1,0,'[]')", (f'{ngay(4)}T09',)), ST._ghi_gio(c, ngay(7), ngay(3)))[1] == {(ngay(4), 'ban-le'): 0})
    c.execute('UPDATE so_that SET mb=10 WHERE ngay=? AND ma=?', (ngay(3), 'ban-le'))
    c.execute('UPDATE so_that SET mb=16 WHERE ngay=? AND ma=?', (ngay(1), 'ban-le'))
    r = next(i for i in ST.tong(c, {'ban-le': 'Bán lẻ'})['ds'] if i['ma'] == 'ban-le')
    kt('tổng hợp: số cao nhất, giờ đông gấp mấy lần trung bình', (r['don'], r['don_gio'], r['gap'], r['ten']) == (160, 150, 22.5, 'Bán lẻ'), r)
    kt('dữ liệu tăng mỗi ngày chia theo số ngày thật, không theo số lần đo', r['tang'] == 3.0, r)
    chu = m.nguoi('chu')
    ma, kq = chu.get(D)
    kt('Chủ hệ thống xem được, đủ 14 ngày', ma == 200 and len(kq['ngay']) == 14 and any(i['ma'] == 'ban-le' and i['theo'][-2] == 160 for i in kq['ds']), kq)
    kt('không lộ số điện thoại', '0912' not in json.dumps(kq))
    kt('người khác không xem được', [m.nguoi(t).get(D)[0] for t in ('a', 'gd')] == [403, 403])
    c.close()
