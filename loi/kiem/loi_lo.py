"""Sổ khiếu nại theo lô: gom sự cố cùng sản phẩm, cùng loại lỗi; từ 3 khách trong 7 ngày thì báo quản lý, không tự tắt bán."""
import datetime as dt
import sqlite3

from crm import bao_tin

NAY = dt.date.today()
ng = lambda n: (NAY + dt.timedelta(days=n)).isoformat()  # noqa: E731
HONG, KU = 'Hỏng, vỡ, rò rỉ', 'Kích ứng, dị ứng'


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    idql = ql.get('me')[1]['user']['id']
    ten = t.sql("SELECT ten FROM san_pham WHERE ma='goi'")[0][0]

    def bao(c, m=s1, loai=HONG, sp=ten, lo='', lui=0, **k):
        st, d = m.post('su_co/tao', **{**dict(customer_id=c, product=sp, lot=lo, occurred=ng(0), severity='Nhẹ', description='Mô tả thử', loai_loi=loai), **k})
        if st == 200 and lui:
            t.sql("UPDATE incidents SET created=?||substr(created,11) WHERE id=?", ng(-lui), d['id'])
        return st, d

    def tin():
        d = sqlite3.connect('file:' + t.db_path.replace('\\', '/') + '?mode=ro', uri=True, timeout=10)
        d.row_factory = sqlite3.Row
        try:
            kq = bao_tin.tat_ca(d, {})
        finally:
            d.close()
        ok('bao tin không hỏng phần nào', kq['hong'] == [], kq['hong'])
        return [x for x in kq['tin'] if x['khoa'] == 'loi_lo']
    so = lambda m=ql, **k: m.get('su_co/so', **k)[1]  # noqa: E731
    nhom = lambda loai=HONG, ma='goi': next((g for g in so()['ds'] if g['ma'] == ma and g['loai'] == loai), None)  # noqa: E731

    ok('trống', so()['ds'] == [] and tin() == [])
    ok('loại lỗi lạ bị chặn, bỏ trống vẫn ghi được', bao(t.khach(s1), loai='Lạ')[0] == 400 and bao(t.khach(s1), loai='')[0] == 200)
    ok('chưa ghi loại, loại Khác, Nhiều sản phẩm thì không gom', all(bao(t.khach(s1), **k)[0] == 200 for k in (dict(loai='Khác'), dict(sp='Nhiều sản phẩm'))) and so()['ds'] == [])

    c = [t.khach(m) for m in (s1, s1, s2, s1, s1, s1, s1)]
    bao(c[0], lo='LO 01', lui=6)
    bao(c[1], lo='lo 01')
    g = nhom()
    ok('hai khách: có trong sổ, chưa báo', g and g['khach'] == 2 and g['bao'] is None and tin() == [], g)
    ok('lô viết khác hoa thường là một', [(x['khach']) for x in g['lo']] == [2], g['lo'])
    ok('lỗi khác loại không cộng chung', bao(t.khach(s1), loai=KU)[0] == 200 and nhom()['bao'] is None)
    t.sql("UPDATE incidents SET status='Đã xong' WHERE customer_id=?", c[0])
    bao(c[0])
    ok('một khách báo hai lần vẫn là một', nhom()['khach'] == 2 and nhom()['so'] == 3 and nhom()['bao'] is None, nhom())
    bao(c[2], s2, lo='LO 02')
    g = nhom()
    ok('đủ 3 khách trong 7 ngày: báo, kể cả khách của hai người', g['bao'] and g['bao']['khach'] == 3 and [x['lo'].upper() for x in g['bao']['lo']][:2] == ['LO 01', 'LO 02'], g)
    x = tin()
    ok('chuông tới người xử lý được sự cố và xem cả đội, không lộ tên khách', len(x) == 1 and idql in x[0]['ai'] and t.id1 not in x[0]['ai'] and 'Khách ' not in str(x[0]), x)
    ok('không tự tắt bán', t.sql("SELECT dang_ban FROM san_pham WHERE ma='goi'") == [(1,)])
    d = so(bao=1)
    ok('lọc nhóm cần xử lý', d['tong'] == 1 and d['so_bao'] == 1 and d['so_nhom'] == 2, d)
    d = ql.get('su_co/so/khach', khoa=g['khoa'], moi_trang=2)[1]
    ok('từng khách, phân trang', d['tong'] == 4 and len(d['ds']) == 2 and d['ds'][0]['customer_id'] == c[2], d)
    ok('sale không xem sổ, không xử lý', s1.get('su_co/so')[0] == 403 and s1.post('su_co/so/xong', khoa=g['khoa'], ghi_chu='x')[0] == 403 and s1.get('su_co/so/khach', khoa=g['khoa'])[0] == 403)

    # ---------- Đã xử lý ----------
    ok('xử lý phải có ghi chú, đúng nhóm', ql.post('su_co/so/xong', khoa=g['khoa'])[0] == 400 and ql.post('su_co/so/xong', khoa='lạ', ghi_chu='x')[0] == 404)
    ok('xử lý xong thì hết báo, sổ vẫn đủ số', ql.post('su_co/so/xong', khoa=g['khoa'], ghi_chu='Đã rút lô 01')[0] == 200 and tin() == [] and nhom()['khach'] == 3 and nhom()['xu_ly']['ghi_chu'] == 'Đã rút lô 01')
    bao(c[3]), bao(c[4])
    ok('thêm hai khách sau đó: chưa báo lại', nhom()['bao'] is None and nhom()['xu_ly']['them'] == 2, nhom())
    bao(c[5])
    ok('thêm đủ ba khách mới: báo lại', nhom()['bao']['khach'] == 3 and len(tin()) == 1)

    # ---------- Ngoài 7 ngày ----------
    for i in (0, 4, 8):
        bao(t.khach(s1), loai='Khác mô tả', lui=i)
    ok('ba khách rải quá 7 ngày thì không báo', nhom('Khác mô tả')['khach'] == 3 and nhom('Khác mô tả')['bao'] is None, nhom('Khác mô tả'))
    t.sql("UPDATE san_pham SET ten='Tên đổi rồi' WHERE ma='goi'")
    ok('đổi tên sản phẩm vẫn gom đúng mã', nhom() and nhom()['ten'] == 'Tên đổi rồi' and nhom()['khach'] == 6, nhom())
    d = s1.get('su_co/lo', product='Tên đổi rồi')[1]
    ok('gợi ý lô đã ghi', 'LO 02' in [x['lo'] for x in d['ds']] and len(d['loai']) == 6, d)
