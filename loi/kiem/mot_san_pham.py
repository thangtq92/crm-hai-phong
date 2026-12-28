"""Trang một sản phẩm: mọi con số bằng đúng báo cáo gốc; giá vốn, lãi, tiền quảng cáo chỉ người có quyền thấy."""
import datetime as dt
import json

from crm import du_an, quyen

NAY = dt.date.today()
ng = lambda n: (NAY + dt.timedelta(days=n)).isoformat()  # noqa: E731


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    ky = dict(tu=ng(-29), den=ng(0))
    xem = lambda m=ql, ma='goi', **k: m.get('bao_cao/mot_ma', ma=ma, **{**ky, **k})  # noqa: E731
    t.sql("UPDATE san_pham SET gia_von=100000 WHERE ma='goi'")
    t.sql("UPDATE san_pham SET gia_von=NULL WHERE ma='xa'")

    # Đơn của hai người: giao xong, đang giao, hủy, hoàn, hoàn một phần
    don = [t.don(t.khach(m), m, goi=g, xa=x)[1]['id'] for m, g, x in ((s1, 2, 1), (s1, 1, 0), (s2, 3, 1), (s2, 1, 1), (s1, 1, 1), (s1, 4, 0))]
    for o, m in ((don[0], s1), (don[2], s2), (don[5], s1)):
        t.giao(o, m)
    t.giao(don[1], s1, st='Hủy đơn', reason='Khách đổi ý')
    pos = du_an.D['ket_noi'].get('pancake') is not None
    if pos:
        t.sql("INSERT OR IGNORE INTO don_pos(order_id,shop,ma,tt_goc) SELECT id,'1','T'||id,3 FROM orders")
        t.sql("UPDATE orders SET status='Hoàn hàng', closed_at=?, reason='Khách không nghe máy' WHERE id=?", ng(0) + 'T09:00:00', don[3])
        t.sql("UPDATE don_dong SET tra=1 WHERE order_id=? AND ma='goi'", don[5])
    sp = t.sql("SELECT ten FROM san_pham WHERE ma='goi'")[0][0]
    for m, k in ((s1, dict(severity='Nặng', loai_loi='Hỏng, vỡ, rò rỉ')), (s2, dict(severity='Nhẹ', loai_loi=''))):
        st, d = m.post('su_co/tao', **{**dict(customer_id=t.khach(m), product=sp, occurred=ng(0), description='Nắp bị rò'), **k})
        ok('ghi sự cố', st == 200, d)

    # ---------- Bằng báo cáo gốc ----------
    for ai, m in (('quản lý', ql), ('sale', s1)):
        for ma in ('goi', 'xa'):
            st, d = xem(m, ma)
            ok(f'mở trang {ma}, {ai}', st == 200, d)
            st, g = m.get('bao_cao/san_pham', **ky)
            if st == 200:
                r = next(b for b in g['bang'] if b['ma'] == ma)
                ok(f'bán bằng báo cáo Sản phẩm, {ma}, {ai}', [d['ban'][c] for c in ('mon', 'tien', 'don')] == [r[c] for c in ('mon', 'tien', 'don')] and d['ban']['truoc']['mon'] == r['truoc'], (d['ban'], r))
                ok(f'từng ngày cộng lại bằng tổng, {ma}, {ai}', sum(n[1] for n in d['ban']['ngay']) == r['mon'] and sum(n[2] for n in d['ban']['ngay']) == r['tien'])
                ok(f'sự cố bằng báo cáo Sản phẩm, {ma}, {ai}', {c: d['che'][c] for c in ('so', 'nang', 'dang_mo')} == r['su_co'] and sum(x['so'] for x in d['che']['loai']) == r['su_co']['so'], (d['che'], r))
            else:
                ok(f'không xem được báo cáo gốc thì không có phần bán, {ai}', d['ban'] is None and d['che'] is None and d['lai'] is None)
            if pos:
                st, g = m.get('pos/hoan/bao_cao', **ky)
                r = next((b for b in g['san_pham'] if b['ma'] == ma), dict(don=0, hoan=0, mon=0)) if st == 200 else None
                ok(f'hoàn bằng báo cáo Hàng hoàn, {ma}, {ai}', d['hoan'] is None if r is None else [d['hoan'][c] for c in ('don', 'hoan', 'mon')] == [r[c] for c in ('don', 'hoan', 'mon')], (d['hoan'], r))
                st, g = m.get('pos/kho/ton', ma=ma)
                ok(f'tồn bằng màn Tồn kho, {ma}, {ai}', d['ton'] == g if st == 200 else d['ton'] is None, d['ton'])
    d = xem()[1]
    ok('có số thật để so', d['ban']['mon'] >= 9 and d['che']['so'] == 2 and d['che']['nang'] == 1, d)
    ok('sale chỉ thấy số khách của mình', xem(s1)[1]['cua_toi'] == 1 and (xem(s1)[1]['ban'] is None or xem(s1)[1]['ban']['mon'] < d['ban']['mon']))
    if pos:
        ok('hoàn: cả đơn hoàn và đơn trả một phần, kèm lý do', d['hoan']['hoan'] == 2 and sum(r['so'] for r in d['hoan']['ly_do']) == 2, d['hoan'])
        for ma in ('goi', 'xa'):
            d = xem(ma=ma)[1]
            st, g = ql.get('bao_cao/tuy_chinh', ch=json.dumps(dict(dong='san_pham', cot='', so=['tien', 'von', 'lai', 'tl_lai'], o='tien', loc={}, moc='tao')), **ky)
            r = next(b for b in g['dong'] if b['k'] == ma) if st == 200 else {}
            ok(f'lãi bằng Báo cáo tùy chỉnh, {ma}', st == 200 and {c: d['lai'][c] for c in r['so']} == r['so'] and (d['lai']['thieu'] > 0) == bool(r['thieu']), (d['lai'], r or g))

    # ---------- Quảng cáo ----------
    if not quyen.CO_ADS_RIENG:
        ok('chưa có camp nào của mã', xem()[1]['ads'] == dict(man='mkt-quang-cao', co=False, tien=1), xem()[1]['ads'])
        for i, (ma, chi) in enumerate((('goi', 200000), ('goi', 300000), ('xa', 70000)), 1):
            t.sql("INSERT INTO mkt_camp(id,ma,ten,nen,o,utm,created,updated) VALUES(?,?,?,'facebook',?,?,?,?)", i, f'QCT{i}', f'Camp thử {i}', json.dumps({'san_pham': ma}), f'QCT{i}', ng(-3), ng(-3))
            t.sql('INSERT INTO mkt_chi(camp_id,ngay,chi) VALUES(?,?,?)', i, ng(-1), chi)
        goc = {c['id']: c for c in ql.get('mkt/hieu_qua', **ky)[1]['camp']}
        a = xem()[1]['ads']
        ok('quảng cáo bằng tổng các camp của mã ở màn Quảng cáo', a['chi'] == 500000 == goc[1]['chi'] + goc[2]['chi'] and a['don'] == goc[1]['don'] + goc[2]['don'] and a['dt'] == goc[1]['doanh_thu'] + goc[2]['doanh_thu'] and len(a['camp']) == 2, a)
        ok('xem riêng một người thì không ghép số quảng cáo cả đội', xem(owner=t.id1)[1]['ads'] is None)

    # ---------- Quyền ----------
    b = str(xem(s1)[1])
    ok('sale không thấy giá vốn, lãi, quảng cáo', 'gia_von' not in b and xem(s1)[1]['lai'] is None and xem(s1)[1]['ads'] is None and xem()[1]['sp']['gia_von'] == 100000)
    ok('mã lạ, mã viết thường hoa, chưa đăng nhập', xem(ma='khong-co')[0] == 404 and xem(ma='GOI')[1]['sp']['ma'] == 'goi' and xem(t.la)[0] == 401)
    ok('danh sách để chọn', 'goi' in [s['ma'] for s in s1.get('bao_cao/mot_ma/chon')[1]['ds']])
