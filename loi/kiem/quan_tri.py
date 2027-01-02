"""Phần Quản trị trên Dashboard: số khớp màn gốc (Dashboard, Đơn hàng, Phân tích Ads), đúng quyền, dự án không bật thì không có."""
import datetime as dt
import json


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    lay = lambda ai=ql, **q: ai.get('dashboard/quan_tri', **q)  # noqa: E731
    from crm import du_an
    if not du_an.luat().dashboard_quan_tri:
        ok('dự án không bật: không có phần Quản trị', ql.get('dashboard')[1]['quan_tri'] is False and lay()[1] == {'co': False}, lay())
        return
    q = dict(tu=ng(-6), den=ng(0))
    rong = lay(**q)[1]
    ok('chưa có gì vẫn mở được, chưa nạp quảng cáo thì không có số', rong['co'] and rong['ads'] is None and rong['no']['don'] == 0 and rong['sale']['tong']['doanh_thu'] == 0, rong)
    a, b, c, d = t.khach(), t.khach(), t.khach(s2), t.khach(s2)
    o = [t.don(a)[1]['id'], t.don(b, goi=2)[1]['id'], t.don(c, s2)[1]['id'], t.don(d, s2)[1]['id']]
    t.sql('UPDATE orders SET created=? WHERE id=?', ng(-8) + 'T10:00:00', o[3])
    for i, h in ((o[1], ''), (o[3], ng(-1))):
        ok('đánh dấu nợ hàng', ql.post('don/danh_dau', id=i, no_hang=1, no_hen=h)[0] == 200)
    x, h = lay(**q)[1], ql.get('dashboard', **q)[1]
    s, tong = x['sale'], h['nay']['tong']
    cong = sum(r['doanh_thu'] for r in (*s['ds'], s['quan_ly'] or {}, s['chua_ro'] or {}) if r)
    ok('sale: các dòng cộng lại bằng doanh thu Dashboard', h['quan_tri'] is True and cong == s['tong']['doanh_thu'] == tong['doanh_thu'] > 0 and s['tong']['so_don'] == tong['so_don'] == 3, (cong, s['tong'], tong))
    ok('sale: nợ theo người bán cộng lại bằng số đơn nợ', {r['id']: r['no'] for r in s['ds']} == {t.id1: 1, t.id2: 1}, s['ds'])
    n, goc = x['no'], ql.get('don/no_hang')[1]
    ok('đơn nợ bằng màn Đơn hàng bấm Nợ hàng, mọi ngày, không theo kỳ', n['don'] == ql.get('don', no=1)[1]['tong'] == 2 and {k: n[k] for k in goc} == goc == {k: lay(tu=ng(-40), den=ng(-40))[1]['no'][k] for k in goc}, (n, goc))
    ok('số ngày chờ: một đơn mới, một đơn từ 7 ngày', [r['don'] for r in n['cho']] == [1, 0, 1] and sum(r['tien'] for r in n['cho']) == n['doanh_so'], n['cho'])
    th = x['thang']
    ok('tháng này bằng Dashboard từ ngày 1, phần so sánh bỏ hôm nay đang dở', th['tien'] == ql.get('dashboard', tu=ng(0)[:8] + '01', den=ng(0))[1]['nay']['tong']['doanh_thu'] and th['tron']['ngay'] == dt.date.today().day - 1, th)

    # Quảng cáo: ba ngày đủ số, hôm nay còn dở
    t.sql("INSERT OR REPLACE INTO settings(key,value) VALUES('nguon_ads_that',?)", json.dumps(dict(luc=ng(0) + 'T08:00:00')))
    for k, ten, mess in (('k1', '125-MSmile-BD301-Hải-Mess', 1), ('k2', '126-MSmile-BD302-Ngọc-Mess', 1), ('k3', 'spt', 0)):
        t.sql('INSERT INTO fb_camp(id,ten,tk,ma,mess) VALUES(?,?,?,?,?)', k, ten, 'TK 1', ten[11:16] if mess else '', mess)
        t.sql('INSERT INTO fb_qc(id,camp_id) VALUES(?,?)', '10000000' + k[1], k)
        for i in range(-3, 1):
            t.sql('INSERT INTO fb_qc_ngay(ngay,qc_id,camp_id,chi,tin_nhan) VALUES(?,?,?,?,1)', ng(i), '10000000' + k[1], k, 90000)
    t.sql('INSERT OR IGNORE INTO don_pos(order_id,shop,ma,tt_goc) SELECT id,1,id,1 FROM orders')
    t.sql("UPDATE don_pos SET quang_cao='100000001' WHERE order_id=?", o[0])
    x, pt = lay(**q)[1], ql.get('ads/phan_tich', **q, cap='ma')
    y, g = x['ads'], pt[1].get('tong', {})
    ok('chi phí, doanh thu, hoa hồng bằng màn Phân tích Ads', pt[0] == 200 and y['nay']['chi'] == 720000 and y['nay']['dt'] > 0 and [y['nay'][k] for k in ('chi', 'dt', 'don', 'roas', 'hoa_hong')] == [g[k] for k in ('chi', 'dt', 'don', 'roas', 'hoa_hong')], (y['nay'], g, pt[0]))
    for ten, ds in (('từng ngày', y['ngay']), ('từng người', y['nguoi']), ('từng mã', y['ma'])):
        ok(f'quảng cáo {ten} cộng lại bằng tổng', [sum(r[k] for r in ds) for k in ('chi', 'dt', 'don')] == [y['nay'][k] for k in ('chi', 'dt', 'don')], ds)
    ok('hôm nay chưa đủ số: nói rõ, 7 ngày nhận định dừng ở hôm qua', y['du'] == y['tuan']['den'] == ng(-1) and y['tuan']['tong']['chi'] == 540000, (y['du'], y['tuan']))
    mot = lay(tu=ng(0), den=ng(0))[1]['ads']
    ok('xem một ngày: số của ngày đó, biểu đồ 7 ngày', mot['nay']['chi'] == 180000 and len(mot['ngay']) == 7 and sum(r['chi'] for r in mot['ngay']) == 720000, mot)

    ok('sale chỉ xem số của mình: không nhận phần này', 'quan_tri' not in s1.get('dashboard', **q)[1] and lay(s1, **q) == (200, {'co': False}), lay(s1, **q))
    ma = ql.post('vai_tro/luu', ten='Trưởng ca', quyen=['dashboard', 'xem_het'])[1]['id']
    t.sql('UPDATE users SET role=? WHERE id=?', ma, t.id2)
    z = lay(s2, **q)[1]
    ok('xem cả đội mà không có quyền Ads, Đơn hàng: hai phần đó để trống', z['co'] and z['ads'] is None and z['no'] is None and z['sale']['tong']['doanh_thu'] == tong['doanh_thu'], z)
    ok('ngày sai thì báo, không lỗi máy', lay(tu='x')[0] == 400)
