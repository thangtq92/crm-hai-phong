"""Hiệu quả chăm lại phải đếm đơn như mọi báo cáo khác (doanh_so.DON): đơn POS Cake còn chờ xác nhận ở dự án khai cho_rieng thì chưa là đơn."""
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def _pos():
    with open(os.path.join(ROOT, 'du_an', os.environ.get('CRM_DU_AN') or os.environ.get('KIEM_DU_AN') or 'an-cung', 'du_an.json'), encoding='utf-8-sig') as f:
        return json.load(f).get('ket_noi', {}).get('pancake')


def kiem(t):
    ok, ql, pos = t.ok, t.ql, _pos()
    rieng = bool((pos or {}).get('cho_rieng'))
    ky = dict(tu=_ng(-3), den=_ng(0))

    def don(c, tien, tt_goc, lan=None):
        t.sql("""INSERT INTO orders(customer_id,user_id,so_luong,hang,subtotal,total,receiver,phone,address,pay,eta,status,created,nguon,ma_ngoai,cham_id)
            VALUES(?,?,1,'Món thử',?,?,'A','0900000001','x','COD',?,'Chờ giao',?,?,?,?)""", c, t.id1, tien, tien, _ng(3), _ng(0) + 'T00:00:01', 'pancake' if pos else '', f'm{tien}', lan)
        o = t.sql('SELECT MAX(id) FROM orders')[0][0]
        if pos:
            t.sql("INSERT INTO don_pos(order_id,shop,ma,tt_goc) VALUES(?,'1',?,?)", o, f'm{tien}', tt_goc)
        return o
    lay = lambda: ql.get('cham_lai', **ky)[1]  # noqa: E731
    bc = lambda: ql.get('bao_cao', **ky)[1]['tong']  # noqa: E731

    # Khách tự đặt: một đơn đã xác nhận, một đơn còn ở bước Mới
    c = t.khach()
    don(c, 1000000, 1)
    don(c, 500000, 0)
    dung = (1, 1000000) if rieng else (2, 1500000)
    d, b = lay()['tu_dat'], bc()
    ok('đơn khách tự đặt đếm như Tổng quan', (d['so'], d['tien']) == (b['so_don'], b['doanh_thu']) == dung, (d, b['so_don'], b['doanh_thu']))

    # Đơn nhờ lần chăm
    k = [t.khach(), t.khach()]
    for i, (c, goc) in enumerate(zip(k, (1, 17))):
        t.ghi(c, 'Đã nói chuyện')
        lan = t.sql("SELECT MAX(id) FROM activities WHERE customer_id=? AND type='lien_he'", c)[0][0]
        don(c, 300000 + i, goc, lan)
    d, b = lay(), bc()
    m = d['tong']['M']
    ok('đơn nhờ chăm bỏ đơn chờ xác nhận', (m['don'], m['don_con'], m['dang_giao'], m['chot']) == ((1,) * 4 if rieng else (2,) * 4), m)
    ok('đơn nhờ chăm cộng đơn tự đặt bằng Tổng quan', sum(n['don_con'] for n in d['tong'].values()) + d['tu_dat']['so'] == b['so_don'], (d['tong'], d['tu_dat'], b['so_don']))
    ok('khách có đơn chờ xác nhận không bị coi là chưa có đơn', m['chua_du'] == 0, m)
