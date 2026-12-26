"""Báo cáo Nguồn bán và phần đọc nguồn đơn, thống kê, quảng cáo từ POS Cake giả."""
import datetime as dt
import json

from .pancake import Gia, don_gia, mon, noi, utc

P = 'pos/ban'


def ng(n):
    return (dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date() + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    gia, hoi = Gia(), []
    N = 60 * 24
    qc = dict(page_id='p1', account_name='Facebook', ad_id='111', post_id='900_55', p_utm_campaign='', marketer={'name': 'Mai'})
    # Trước lúc nối: mỗi đơn mon goi x2 = 200.000 - 10.000 + 30.000 = 220.000, tiền hàng sau giảm 190.000
    don_gia(gia, '0911000001', 3, tao=-2 * N, **qc)
    don_gia(gia, '0911000002', 6, tao=-2 * N, **qc)
    don_gia(gia, '0911000003', 5, tao=-2 * N, page_id='p2', account_name='Zalo', p_utm_campaign='Tet')
    don_gia(gia, '0911000004', 0, tao=-2 * N, page_id='p9', account_name='')
    don_gia(gia, '0911000005', 1, tao=-3 * N, tags=[{'name': 'VIP'}], p_utm_campaign='c1')

    def so_ngay(q):
        hoi.append(q)
        dong = lambda n, so, **k: {'Time.day': ng(n), 'returned': None, 'success': {'order_count': so, 'price': so * 200000, 'discount': so * 10000, 'shipping_fee': so * 30000, 'cod': 0}, **k}
        return {'success': True, 'data': [dong(-2, 2, returned={'order_count': 1, 'price': 200000, 'discount': 10000}), dong(-3, 3)]}
    gia.them['/analytics/sale'] = so_ngay
    gia.them['/order_source'] = [{'id': 'p9', 'name': 'Page Chín'}, {'id': -1, 'name': 'Facebook', 'parent_id': None}, {'name': 'thiếu mã'}]
    gia.them['/orders/tags'] = [{'id': 5, 'name': 'VIP', 'color': '#f00'}]
    gia.them['/ad_accounts'] = [{'id': 'tk1', 'name': 'TK Một', 'account_status': 1, 'currency': 'VND'}, {'id': 'tk2', 'name': 'TK Hai', 'account_status': 2}]
    camp = {'id': 'c1', 'name': 'Camp Lụa', 'status': 'ACTIVE', 'ad_account': {'id': 'tk1', 'name': 'TK Một', 'currency': 'VND'}, 'insights': {'spend': 50000, 'ad_ids': ['111', 222]}}
    gia.them['/campaigns_v2'] = [camp, {'id': 'c2', 'name': None, 'insights': None}, {'id': 'c3', 'insights': {'spend': '7000.5'}}]

    lay = noi(t, gia)
    ky = dict(tu=ng(-6), den=ng(0))
    xem = lambda m=ql, **k: m.get(P, **{**ky, **k})[1]
    bang = lambda chieu, m=ql, **k: m.get(P + '/bang', **{**ky, 'chieu': chieu, **k})[1]
    theo = lambda chieu, **k: {r['ten']: (r['so_don'], r['tien'], r['huy'], r['hoan']) for r in bang(chieu, **k)['ds']}

    # ---------- Đọc về ----------
    dem = lambda: [t.sql(f'SELECT COUNT(*) FROM {b}')[0][0] for b in ('pos_nguon', 'pos_the', 'pos_ban_ngay', 'pos_tk_qc', 'pos_camp')]
    ok('đọc đủ năm phần, dòng thiếu mã thì bỏ', dem() == [2, 1, 7, 2, 2], dem())
    q = hoi[0]
    ok('hỏi thống kê theo ngày, từ nửa đêm Việt Nam', q['split_by[]'] == 'Time.day' and q['since'] == ng(-7) + 'T17:00:00Z' and q['until'] == ng(0) + 'T16:59:59Z', q)
    cu = dem()
    ok('ghi được', lay(True)[5] == '' and dem() == [*cu[:2], 31, *cu[3:]], dem())
    ok('đọc lại đêm: 31 ngày', hoi[-1]['since'] == ng(-31) + 'T17:00:00Z', hoi[-1])
    lay(True)
    ok('đọc lần nữa không nhân đôi', dem() == [2, 1, 31, 2, 2] and t.sql('SELECT COUNT(*) FROM don_pos')[0][0] == 5)
    n = len(hoi)
    lay()
    ok('chưa tới giờ thì không hỏi lại', len(hoi) == n)

    # ---------- Đơn trước lúc nối ----------
    x = xem()
    ok('POS Cake là gốc: đơn trước lúc nối tính luôn, không cần công tắc', x['don_cu'] == 0 and not x['ca_cu'] and x['noi'] and x['tong'] == xem(ca_cu=1)['tong'], x['tong'])
    g = x['tong']
    ok('tính đủ', (g['so_don'], g['tien'], g['giao_so'], g['giao_tien'], g['huy'], g['hoan']) == (3, 660000, 1, 220000, 1, 1), g)
    ok('theo cửa hàng, theo ngày cộng lại bằng tổng', sum(sum(c[1]) for c in x['duong']) == 660000 and len(x['moc']) == 7)

    # ---------- Đơn mới, đơn ngoài POS Cake ----------
    moi = don_gia(gia, '0911000006', 1, [mon('xa', 1, 500000)], **{**qc, 'ad_id': '222'})
    don_gia(gia, '0911000007', 1, page_id='p1', account_name='Facebook')
    lay()
    c = t.khach(phone='0911000099')
    t.sql("INSERT INTO orders(customer_id,user_id,subtotal,total,receiver,phone,address,pay,eta,status,created) VALUES(?,?,100000,100000,'A','0911000099','x','COD',?,'Chờ giao',?)", c, t.id1, ng(3), ng(0) + 'T00:00:01')
    x, d = xem(), ql.get('bao_cao/doanh_so', **ky)[1]['tong']['nay']
    ok('tổng khớp báo cáo Doanh số', (x['tong']['so_don'], x['tong']['tien'], x['tong']['giao_tien']) == (d['so_don'], d['doanh_thu'], d['da_giao']) == (6, 1500000, 220000), (x['tong'], d))
    for chieu in ('cua_hang', 'page', 'nguon', 'camp', 'quang_cao', 'bai_viet', 'marketer'):
        for k in ({}, {'ca_cu': 1}):
            b, g = bang(chieu, **k)['ds'], xem(**k)['tong']
            ok(f'cộng các dòng theo {chieu} bằng tổng', all(sum(r[c] for r in b) == g[c] for c in g), b)
    ok('theo Page: tên từ cửa hàng, từ danh sách nguồn', theo('page', ca_cu=1) == {'Page Một': (3, 960000, 1, 0), 'Page Chín': (1, 220000, 0, 0), 'Page Hai': (0, 0, 0, 1), 'Không qua Page': (1, 220000, 0, 0), 'Đơn không qua POS Cake': (1, 100000, 0, 0)}, theo('page', ca_cu=1))
    ok('theo nguồn', theo('nguon', ca_cu=1)['Facebook'] == (3, 960000, 1, 0) and theo('nguon', ca_cu=1)['Zalo'] == (0, 0, 0, 1))
    k = theo('camp', ca_cu=1)
    ok('chiến dịch: mã, quảng cáo về cùng một tên; không khai thì giữ chữ', k['Camp Lụa'] == (3, 960000, 1, 0) and k['Tet'] == (0, 0, 0, 1), k)
    b = bang('bai_viet')['ds'][0]
    ok('bài viết có đường mở và tên Page', (b['ten'], b['phu'], b['link']) == ('Bài 55', 'Page Một', 'https://www.facebook.com/900_55'), b)
    ok('quảng cáo kèm tên chiến dịch, nhóm chưa rõ xếp cuối', (bang('quang_cao')['ds'][0]['ten'], bang('quang_cao')['ds'][0]['phu']) == ('Quảng cáo 222', 'Camp Lụa') and [r['trong'] for r in bang('quang_cao')['ds']] == [0, 0, 1, 1])
    ok('marketer', theo('marketer')['Mai'][:2] == (2, 740000), theo('marketer'))
    b = bang('page', ca_cu=1, moi_trang=2, trang=2)
    ok('phân trang ở máy chủ', b['tong'] == 5 and b['trang'] == 2 and len(b['ds']) == 2 and bang('page', trang=99)['trang'] == 1)
    ok('xếp theo hủy hoàn', bang('page', ca_cu=1, xep='bo')['ds'][0]['ten'] == 'Page Một' and bang('cua_hang', xep='so_don')['tong'] >= 1)
    ok('cách xem lạ thì chặn', ql.get(P + '/bang', chieu='x; DROP')[0] == 400 and ql.get(P + '/bang', xep='la')[0] == 400)
    ok('một ngày thì theo giờ', len(xem(tu=ng(0))['moc']) == 24)
    if not ng(3).endswith('-01'):
        b = ql.get(P, tu=ng(0), den=ng(0))[1]['tong']
        ok('so kỳ trước', ql.get(P, tu=ng(-1), den=ng(-1), ca_cu=1)[1]['tong']['truoc_tien'] == 440000 and b['truoc_tien'] == 0, b)

    # ---------- Đối chiếu ----------
    doi = {r['ngay']: r for r in xem()['doi']['ds']}
    r = doi[ng(-2)]
    ok('đối chiếu khớp: đơn hủy, hoàn, chưa xác nhận không tính', (r['so_pos'], r['so_crm'], r['tien_pos'], r['tien_crm'], r['chua'], r['lech']) == (1, 1, 190000, 190000, 1, False), r)
    r = doi[ng(-3)]
    ok('đối chiếu lệch', (r['so_pos'], r['so_crm'], r['lech']) == (3, 1, True), r)
    ok('hôm nay còn đang bán', doi[ng(0)]['dang'] and doi[ng(0)]['so_crm'] == 2, doi[ng(0)])

    # ---------- Quảng cáo ----------
    lay(True)  # chỉ tính đơn lên tới lúc đọc tiền chi, nên đọc lại sau khi có đơn mới
    x = xem()['qc']
    if x:  # dự án có nhóm quảng cáo riêng thì không có quyền xem tiền quảng cáo ở đây
        ok('chi quảng cáo: ghép đơn theo mã quảng cáo và chiến dịch', [(c['ten'], c['chi'], c['so_don'], c['tien']) for c in x['ds']] == [('Camp Lụa', 50000, 3, 960000), ('Chiến dịch c3', 7000.5, 0, 0)] and x['tk_dung'] == 1, x)

    # ---------- Quyền ----------
    ok('không có quyền thì chặn', s1.get(P)[0] == 403 and s1.get(P + '/bang')[0] == 403 and t.la.get(P)[0] == 401)
    vt = next(v for v in ql.get('vai_tro')[1]['ds'] if v['id'] == 'sale')
    ql.post('vai_tro/luu', id='sale', ten=vt['ten'], mo_ta=vt['mo_ta'], quyen=[*vt['quyen'], 'bc_hieu_qua'])
    x = xem(s1, owner=t.id2)
    ok('chỉ thấy đơn của mình, không thấy số cả cửa hàng', x['tong']['tien'] == 100000 and x['doi'] is None and x['qc'] is None and bang('page', s1)['tong'] == 1, x['tong'])
    ok('quản lý lọc theo người', xem(owner=t.id1)['tong']['tien'] == 100000 and xem(owner=t.id1)['doi'] is None and xem(owner=t.id2)['tong']['tien'] == 0)

    # ---------- Hỏng từng phần ----------
    cam = lambda q: {'success': False, 'error_code': 105}
    kn = lambda: next(p for p in ql.get('nguon/pancake')[1]['phan'] if p['ten'] == 'Nguồn bán')
    gia.them.update({'/ad_accounts': cam, '/campaigns_v2': cam, '/orders/tags': lambda q: {'success': True, 'data': 'lạ'}, '/order_source': [{'id': 'p9', 'name': 'Page Chín mới'}]})
    moi.update(status=2, updated_at=utc())
    r = lay(True)
    ok('thiếu quyền quảng cáo, thẻ trả về lạ: phần khác vẫn ghi, số cũ còn', r[5] == '' and r[3] == 1 and kn()['loi'] == '' and t.sql('SELECT ten FROM pos_nguon') == [('Page Chín mới',)] and dem()[1:] == [1, 31, 2, 2], (r, dem()))
    gia.them['/analytics/sale'] = lambda q: {'success': True, 'data': [{'day': 1, 'success': {'order_count': 9}}, None]}
    lay(True)
    x = xem()['doi']
    ok('thống kê dạng lạ: giữ số cũ, có lời báo', x['loi'] and {r['ngay']: r for r in x['ds']}[ng(-3)]['so_pos'] == 3, x['loi'])
    gia.them['/analytics/sale'] = lambda q: {'success': True, 'data': [{'Time.day': ng(-3) + 'T17:00:00Z', 'success': {'order_count': 4}}, {'Time.day': ng(-1), 'success': None}]}
    lay(True)
    x = xem()['doi']
    ok('ngày viết theo giờ UTC, thiếu trường: vẫn đọc', not x['loi'] and {r['ngay']: r['so_pos'] for r in x['ds'] if r['so_pos']} == {ng(-2): 4}, x)
    gia.them.update({'/analytics/sale': cam, '/order_source': cam, '/orders/tags': cam})
    moi.update(status=3, updated_at=utc())
    r = lay(True)
    ok('khóa không được xem phần này: đơn vẫn chạy', r[5] == '' and r[3] == 1 and 'chưa được xem' in kn()['loi'] and xem()['doi']['loi'], (r, kn()))
    ok('không ghi ngược lên POS Cake', all(p != 'POST' for _, p, _ in gia.goi))
    ok('chỉ có số, không có tên hay số điện thoại khách', 'Khách thử' not in json.dumps(xem(), ensure_ascii=False) and '09110000' not in json.dumps([bang(c) for c in ('page', 'camp')]))
