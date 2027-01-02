"""Hành trình hãng, bước trước khi gửi, số hay hoàn: đọc từ POS Cake giả, và đọc lại đơn cũ mà không sinh việc, không đổi đơn."""
import json
import os

from .pancake import Gia, KHOA, cho_luot, don_gia, mo_may, noi, utc

NGAY = 1440
COT = ('hang_tt', 'hang_chu', 'hang_noi', 'hang_luc', 'hanh_trinh', 'buu_ta', 'buu_ta_sdt', 'hut_luc', 'hut_ly_do', 'giao_lai', 'buoc_luc', 'da_tra', 'cod')


def dong(tt, phut, note='', khoa='update_at', **k):
    return {'status': tt, 'note': note, khoa: utc(phut), **k}


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    if not t.kb.get('ket_noi'):
        ok('dự án không nối POS Cake: không có bước, không có đường hỏi số hay hoàn', 'buoc' not in ql.get('don')[1]['can_lam'] and ql.get('don', loc='buoc_0')[0] == 400 and ql.get('pos/nhan_hoan', sdt='0900000001')[0] == 404)

    # ---------- Hàm đọc ----------
    from crm.nguon import pancake as pc, pk_hanh_trinh as ht
    doc = lambda vc, **o: ht.doc({'status': 2, 'bill_phone_number': '0907000001', **o}, vc)
    ds = [dong('on_the_way', -300, 'Tới kho', location='Kho Một'), dong('undeliverable', -200, 'Khách hẹn lại. Bưu tá: Nguyễn Văn Thử - 0988 000 111'), dong('out_for_delivery', -60, 'Đi giao', 'updated_at')]
    a, b = (doc({'partner_status': 'OUT_FOR_DELIVERY', 'extend_update': x}) for x in (ds, ds[::-1]))
    ok('cũ trước hay mới trước đều ra một kết quả, mới nhất đứng đầu', a == b and [e[1] for e in json.loads(a['hanh_trinh'])][0] == 'Đi giao' == a['hang_chu'] and a['hang_luc'] == pc.gio_vn(ds[2]['updated_at']), a)
    ok('lý do hụt, đang giao lại, bưu tá trong ghi chú', a['hut_ly_do'].startswith('Khách hẹn lại') and a['giao_lai'] == 1 and (a['buu_ta'], a['buu_ta_sdt']) == ('Nguyễn Văn Thử', '0988000111'), a)
    ok('hụt thêm lần nữa thì lại cần gọi', doc({'partner_status': 'undeliverable', 'extend_update': [*ds, dong('undeliverable', -5, 'Không nghe máy')]})['giao_lai'] == 0)
    ok('không có dòng hành trình thì tin trạng thái hãng', [doc({'partner_status': s, 'first_undeliverable_at': utc(-9)})['giao_lai'] for s in ('out_for_delivery', 'undeliverable', 'on_the_way')] == [1, 0, 0]
       and doc({'partner_status': 'out_for_delivery'})['giao_lai'] == 0)
    x = doc({'delivery_name': 'Trần Mẫu', 'delivery_tel': '+84 977.000.222', 'extend_update': ds})
    ok('hãng ghi riêng bưu tá thì ưu tiên', (x['buu_ta'], x['buu_ta_sdt']) == ('Trần Mẫu', '0977000222'), x)
    ok('không nhận nhầm số của khách, số bị che', doc({'delivery_tel': '097***222', 'extend_update': [dong('undeliverable', -1, 'Bưu tá: gọi 0907000001 không nghe')]})['buu_ta_sdt'] == ''
       and ht.buu_ta('Nhân viên giao hàng gọi khách 0901234567') == ('', '') and ht.buu_ta('Bưu tá: A, SĐT: 0901234567') == ('A', '0901234567') and ht.buu_ta('Bưu tá: A - 09012345678901') == ('', ''))
    vc = lambda *d: {'extend_update': [dong(*x) for x in d]}  # noqa: E731
    ok('ngày đi đơn: dòng đầu tiên hàng ở trong tay hãng, hãng mới nhận yêu cầu thì chưa tính', ht.lay_hang(vc(('delivered', -1, 'Đã giao'), ('picked_up', -9, 'Đã lấy'), ('request_received', -20, 'Nhận yêu cầu'))) == pc.gio_vn(dong('picked_up', -9, 'x')['update_at'])
       and ht.lay_hang(vc(('request_received', -20, 'Nhận yêu cầu'))) == ht.lay_hang({}) == '', vc(('picked_up', -9, 'x')))
    ok('tối đa 15 dòng, dòng lặp bỏ', len(json.loads(doc({'extend_update': [dong('on_the_way', -i, f'Trạm {i}') for i in range(40)]})['hanh_trinh'])) == 15 and len(json.loads(doc({'extend_update': [ds[0], dict(ds[0])]})['hanh_trinh'])) == 1)
    ok('dữ liệu lạ không làm hỏng', all(isinstance(doc(vc), dict) for vc in ({}, {'extend_update': 'x'}, {'extend_update': [None, 3, {}, {'status': None, 'note': 5, 'update_at': 'hôm qua'}], 'first_undeliverable_at': 'x', 'partner_status': 7})))
    ok('số hay hoàn: khóa +84, khóa hỏng, thiếu', ht.theo_so({'reports_by_phone': {'+84905000001': {'order_success': 3, 'order_fail': 2, 'warning': None}, 'abc': {'order_fail': 9}, '0905000002': None}}) == {'0905000001': [3, 2, 0]}
       and ht.theo_so({}) == {} and ht.theo_so({'reports_by_phone': []}) == {})
    khach = lambda nhan, hoan, *so, **k: {'succeed_order_count': nhan, 'returned_order_count': hoan, 'is_block': False, 'phone_numbers': list(so), **k}
    ok('số đếm theo khách của đơn: mọi số của khách, bỏ số bị che, reports_by_phone được ưu tiên', ht.theo_so({'bill_phone_number': '0905000003', 'customer': khach(1, 2, '+84905000004', '+84905****05', is_block=True)}) == {'0905000003': [1, 2, 1], '0905000004': [1, 2, 1]}
       and ht.theo_so({'bill_phone_number': '0905000001', 'reports_by_phone': {'0905000001': {'order_success': 9, 'order_fail': 1}}, 'customer': khach(1, 2)}) == {'0905000001': [9, 1, 0]}
       and all(ht.theo_so({'bill_phone_number': '0905000003', 'customer': c}) == {} for c in (None, [], {}, 'x')) and ht.theo_so({'customer': khach(None, 'x', None, '0905000003')}) == {'0905000003': [0, 0, 0]})

    vtp = [dong(a, p, b, 'updated_at') for a, p, b in (('Giao cho Bưu tá đi nhận', -900, 'Phân công bưu tá: Người Lấy - 0988000999'), ('Nhận từ bưu tá - Bưu cục gốc', -800, 'Nhập doanh thu - Bưu tá: Người Kho - 0988000998'),
        ('Giao bưu tá đi phát', -500, None), ('Tồn - Khách hàng nghỉ, không có nhà', -400, 'Người nhận hẹn mai - Bưu tá: Người Giao - 0988000111'))]
    x = doc({'partner_status': 'undeliverable', 'extend_update': vtp})
    ok('Viettel Post thật: đọc trạng thái bằng lời, số bưu tá là người đi giao', x['hut_ly_do'].startswith('Tồn - Khách hàng nghỉ, không có nhà. Người nhận hẹn mai') and (x['buu_ta'], x['buu_ta_sdt'], x['giao_lai']) == ('Người Giao', '0988000111', 0), x)
    ok('Viettel Post thật: đã xin phát tiếp thì là đang giao lại', doc({'partner_status': 'undeliverable', 'extend_update': [*vtp, dong('Phát tiếp', -9, 'KH YÊU CẦU PHÁT TIẾP', 'updated_at')]})['giao_lai'] == 1)
    ok('chỉ có dòng lấy hàng thì chưa có bưu tá giao', doc({'extend_update': vtp[:2]})['buu_ta_sdt'] == '' and ht._ma('Tồn - Thông báo chuyển hoàn bưu cục gốc') == 'returning' and ht._ma('Thành công - Chuyển trả người gửi') == 'returned')
    jt = [{'status': c, 'description': c, 'updated_at': utc(p), 'update_time_millis': 1} for p, c in ((-300, 'Your package has left the sorting center in Xã Thử.'), (-200, 'An attempt to deliver your package failed for the following reason: Customer has rescheduled delivery. Our carrier will try to deliver it again.'), (-20, 'Your package is out for delivery.'))]
    x = doc({'extend_update': jt})
    ok('J&T thật: lời tiếng Anh ra tiếng Việt, có lý do hụt, đang giao lại', [e[1] for e in json.loads(x['hanh_trinh'])] == ['Đang đi giao', 'Giao chưa được: khách hẹn giao lại. Hãng sẽ giao lại.', 'Hàng rời kho phân loại Xã Thử.'] and (x['hang_tt'], x['giao_lai']) == ('out_for_delivery', 1), x)

    # ---------- Kéo về ----------
    gia = Gia()
    gia.nguoi = [{'user': {'id': 'u-' + n, 'name': n}} for n in ('sale1', 'sale2')]
    nv = lambda n: {'id': 'u-' + n, 'name': n}
    cu = don_gia(gia, '0905000009', 3, tao=-9 * NGAY, status_history=[{'status': 3, 'updated_at': utc(-5 * NGAY)}])
    lay = noi(t, gia)
    hut = don_gia(gia, '0905000001', 2, assigning_seller=nv('sale1'), reports_by_phone={'+84905000001': {'order_success': 3, 'order_fail': 2, 'warning': 1}},
                  partner={'partner_status': 'undeliverable', 'extend_code': 'VD1', 'count_of_delivery': 1, 'first_undeliverable_at': utc(-200), 'extend_update': ds[:2]})
    lai = don_gia(gia, '0905000002', 2, assigning_seller=nv('sale1'), partner={'partner_status': 'out_for_delivery', 'extend_code': 'VD2', 'count_of_delivery': 2, 'first_undeliverable_at': utc(-200), 'extend_update': ds})
    cho = [don_gia(gia, f'090600000{i}', ma, assigning_seller=nv(n), last_update_status_at=utc(-p)) for i, (ma, n, p) in enumerate([(0, 'sale1', 5), (11, 'sale1', 3 * NGAY), (11, 'sale2', 5), (9, 'sale2', 2 * NGAY), (8, 'sale1', NGAY)])]
    r = lay()
    ok('kéo về không lỗi', r[4:] == (0, ''), r)
    crm = lambda o: t.sql("SELECT id FROM orders WHERE nguon='pancake' AND ma_ngoai=?", str(o['id']))[0][0]
    ma = lambda d: {o['id'] for o in d['ds']}

    # ---------- A. Hộp đơn, Cần cứu ----------
    x = ql.get('don/xem', id=crm(hut))[1]
    ok('hộp đơn có hành trình, bưu tá, trạng thái hãng', [e['chu'] for e in x['pos']['hanh_trinh']][1] == 'Tới kho' and x['pos']['hanh_trinh'][1]['noi'] == 'Kho Một' and x['pos']['buu_ta_sdt'] == '0988000111' and x['pos']['hang_tt'] == 'Giao chưa được', x['pos'])
    c, l = (ql.get('pos/hoan', tab=k)[1] for k in ('cuu', 'lai'))
    ok('đơn đang giao lại tách khỏi nhóm cần gọi ngay', [o['id'] for o in c['ds']] == [crm(hut)] and [o['id'] for o in l['ds']] == [crm(lai)] and (c['so']['cuu'], c['so']['lai']) == (1, 1), c['so'])
    ok('Cần cứu có lý do hụt, số bưu tá', c['ds'][0]['hut_ly_do'].startswith('Khách hẹn lại') and c['ds'][0]['buu_ta_sdt'] == '0988000111', c['ds'])
    d = ql.get('don', loc='giao_vuong')[1]
    ok('ô Giao vướng ở màn Đơn hàng cùng cách hiểu', ma(d) == {crm(hut)} and d['can_lam']['giao_vuong'] == 1 and 'hanh_trinh' not in d['ds'][0]['pos'], d['can_lam'])

    # ---------- B. Bước trước khi gửi ----------
    def buoc(m):
        d = m.get('don')[1]
        co = {o['id'] for o in m.get('don', status='Chờ giao', moi_trang=200)[1]['ds']} & {i for i, in t.sql('SELECT order_id FROM don_pos')}
        ok('tổng các bước bằng số Chờ giao có ở POS Cake', sum(b['so'] for b in d['can_lam']['buoc']) == len(co), d['can_lam']['buoc'])
        for b in d['can_lam']['buoc']:
            e = m.get('don', loc=f"buoc_{b['ma']}")[1]
            ok(f"lọc bước {b['ten']} ra đúng số đơn", e['tong'] == b['so'] == len(e['ds']) == e['dem']['Chờ giao'] and all(o['pos']['buoc'] == b['ten'] for o in e['ds'] if b['ma'] != 'khac'), e['tong'])
        return {b['ma']: (b['so'], b['lau']) for b in d['can_lam']['buoc']}
    ok('quản lý: chỉ bước có đơn, đếm đơn đứng từ 2 ngày', buoc(ql) == {0: (1, 0), 11: (2, 1), 8: (1, 0), 9: (1, 1)}, ql.get('don')[1]['can_lam']['buoc'])
    ok('sale chỉ thấy của mình', buoc(s1) == {0: (1, 0), 11: (1, 1), 8: (1, 0)} and buoc(s2) == {11: (1, 0), 9: (1, 1)})
    ok('giờ vào bước là giờ Việt Nam', t.sql('SELECT buoc_luc FROM don_pos WHERE order_id=?', crm(cho[1]))[0][0] == pc.gio_vn(cho[1]['last_update_status_at']))
    t.sql('UPDATE don_pos SET tt_goc=999 WHERE order_id=?', crm(cho[0]))
    ok('bước lạ gom riêng, tổng vẫn khớp', buoc(ql).get('khac') == (1, 0))
    t.sql('UPDATE don_pos SET tt_goc=0 WHERE order_id=?', crm(cho[0]))
    ok('bước không có trong danh sách thì báo', ql.get('don', loc='buoc_5')[0] == 400)

    # ---------- C. Số hay hoàn ----------
    kh = t.sql('SELECT customer_id FROM orders WHERE id=?', crm(hut))[0][0]
    hoi = lambda m, **q: m.get('pos/nhan_hoan', **q)
    can = {'nhan': 3, 'hoan': 2, 'nguon': 'POS Cake', 'pos_canh': 1, 'canh_bao': 2}
    ok('hộp đơn, hộp lên đơn: số nhận, hoàn kèm nguồn và cảnh báo', x['nhan_hoan'] == can and hoi(s1, customer_id=kh)[1]['kq'] == can and hoi(s1, sdt='+84 905 000 001')[1]['kq'] == can, (x['nhan_hoan'], hoi(s1, customer_id=kh)))
    ok('sale khác không hỏi được theo khách của người khác', hoi(s2, customer_id=kh)[0] == 404 and t.la.get('pos/nhan_hoan', sdt='0905000001')[0] == 401)
    t.sql("UPDATE pos_sdt SET canh_bao=0 WHERE sdt='0905000001'")
    ok('số lạ thì không nói gì', hoi(s1, sdt='0911111111')[1]['kq'] is None and hoi(s1)[1]['kq'] is None)
    muc = lambda nhan, hoan: (t.sql("UPDATE pos_sdt SET nhan=?, hoan=? WHERE sdt='0905000001'", nhan, hoan), hoi(ql, sdt='0905000001')[1]['kq']['canh_bao'])[1]
    ok('từ 40%: hoàn 1 đơn là từng hoàn, từ 2 đơn là hay hoàn', [muc(*v) for v in ((0, 1), (2, 1), (3, 2), (4, 2), (0, 2), (30, 5))] == [1, 0, 2, 0, 2, 0])
    kcu = t.sql('SELECT customer_id FROM orders WHERE id=?', crm(cu))[0][0]
    ok('POS Cake không gửi số thì dùng số đếm của CRM', hoi(ql, customer_id=kcu)[1]['kq'] == {'nhan': 1, 'hoan': 0, 'nguon': 'CRM', 'pos_canh': 0, 'canh_bao': 0})

    # ---------- D. Đơn mới về của số từng hoàn ----------
    ve = [don_gia(gia, f'090800000{i}', tt, assigning_seller=nv(n), customer=c) for i, (tt, n, c) in enumerate([(0, 'sale1', khach(0, 1)), (0, 'sale1', khach(5, 1)), (1, 'sale2', khach(1, 3)), (0, 'sale2', khach(0, 0, is_block=True)), (2, 'sale1', khach(0, 4))])]
    don_gia(gia, '0908000009', 5, tao=-NGAY, assigning_seller=nv('sale1'))  # đơn hoàn chỉ CRM biết
    lay()
    ve.append(don_gia(gia, '0908000009', 0, assigning_seller=nv('sale1')))
    lay()
    can_co = {crm(ve[i]): m for i, m in ((0, 1), (2, 2), (3, 2), (5, 1))}
    d = ql.get('don', loc='so_hoan')[1]
    ok('đơn chưa gửi của số từng hoàn: lọc, đếm và nhãn cùng ra một kết quả', {o['id']: o['so_hoan']['canh_bao'] for o in d['ds']} == can_co and d['can_lam']['so_hoan'] == d['tong'] == 4, [(o['id'], o.get('so_hoan')) for o in d['ds']])
    het = ql.get('don', moi_trang=200)[1]['ds']
    ok('danh sách chung chỉ gắn nhãn đúng các đơn đó', {o['id'] for o in het if 'so_hoan' in o} == set(can_co))
    ok('Dashboard đếm bằng màn Đơn hàng', ql.get('dashboard')[1]['can']['don_so_hoan'] == 4)
    ok('sale chỉ thấy đơn của khách mình', ma(s1.get('don', loc='so_hoan')[1]) == {crm(ve[0]), crm(ve[5])} and ma(s2.get('don', loc='so_hoan')[1]) == {crm(ve[2]), crm(ve[3])})
    ok('POS Cake chặn khách thì cảnh báo dù chưa có đơn nào', next(o for o in het if o['id'] == crm(ve[3]))['so_hoan'] == {'nhan': 0, 'hoan': 0, 'nguon': 'POS Cake', 'pos_canh': 1, 'canh_bao': 2})
    ve[0].update(status=6, updated_at=utc())
    lay()
    ok('đơn hủy rồi thì thôi nhắc', ql.get('don', loc='so_hoan')[1]['tong'] == 3)

    # ---------- E. Hỏi thẳng POS Cake lúc lên đơn ----------
    ok('POS Cake không trả được thì vẫn dùng số đã lưu', hoi(s1, sdt='0908000004')[1]['kq']['hoan'] == 4)
    t.sv.terminate()
    t.sv.wait()
    tim = []
    gia.them['/customers'] = lambda q: (tim.append(q['search']), {'success': True, 'data': [khach(0, 3, '+84909000001'), khach(8, 0, '0909000001999'), khach(1, 9, '0919000001')]})[1]
    mo_may(t, gia.goc, os.path.join(t.tmp.name, 'du_an', t.kb['ma']))
    kq = hoi(s1, sdt='0909000001')
    ok('số chưa từng có trong CRM: lấy số của đúng khách ở POS Cake', kq[1]['kq'] == {'nhan': 0, 'hoan': 3, 'nguon': 'POS Cake', 'pos_canh': 0, 'canh_bao': 2} and tim == ['909000001'], (kq, tim))
    hoi(s2, sdt='0909 000 001')
    ok('hỏi lại trong ít phút thì không gọi thêm', len(tim) == 1 and hoi(s1, sdt='0909000002')[1]['kq'] is None and len(tim) == 2, tim)
    ok('số thiếu, không có quyền thì không gọi POS Cake', hoi(s1, sdt='12')[1]['kq'] is None and t.la.get('pos/nhan_hoan', sdt='0909000003')[0] == 401 and len(tim) == 2, tim)
    gia.them.pop('/customers')

    # ---------- Đơn cũ: cột mới tự thêm, đọc lại một lần, không sinh việc ----------
    bo = {'don_pos', 'pos_sdt', 'settings', 'nguon_don', 'nguon_chay', 'sessions', 'sqlite_sequence'}

    def chup():
        bang = [b for b, in t.sql("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_stat%' AND name NOT IN('nhip_bang','so_dau','so_cho','don_so','don_nhom','don_tim','khach_so','khach_mon','mon_so') ORDER BY name") if b not in bo]
        return {b: sorted(t.sql(f'SELECT * FROM {b}'), key=repr) for b in bang}
    thu = os.path.join(t.tmp.name, 'du_an', t.kb['ma'])
    dem = lambda: t.sql('SELECT COALESCE(MAX(id),0) FROM nguon_chay')[0][0]
    for ten, khai in (('chỉ đọc', {}), ('giữ đơn cũ', {'giu_don_cu': True}), ('có chiều đẩy', {'day': True})):
        moi_pos, truoc = t.sql('SELECT * FROM don_pos ORDER BY order_id'), chup()
        t.sv.terminate()
        t.sv.wait()
        for c in COT:
            t.sql(f'ALTER TABLE don_pos DROP COLUMN {c}')
        t.sql('DROP TABLE pos_sdt')
        t.sql("UPDATE settings SET value=json_set(value,'$.ban_doc',2) WHERE key='nguon_pancake'")
        with open(os.path.join(thu, 'du_an.json'), encoding='utf-8') as f:
            d = json.load(f)
        d['ket_noi']['pancake'] = {'shop': '77', **khai}
        with open(os.path.join(thu, 'du_an.json'), 'w', encoding='utf-8') as f:
            json.dump(d, f)
        n = dem()
        mo_may(t, gia.goc, thu)
        ok(ten + ': dữ liệu cũ tự có cột mới', {r[1] for r in t.sql('PRAGMA table_info(don_pos)')} >= set(COT))
        ql.post('nguon/pancake/ngay')
        r = cho_luot(t, n)
        sau = chup()
        ok(ten + ': đọc lại xong, đủ hành trình như đơn mới', r[5] == '' and t.sql('SELECT * FROM don_pos ORDER BY order_id') == moi_pos and t.sql("SELECT nhan,hoan FROM pos_sdt WHERE sdt='0905000001'") == [(3, 2)]
           and t.sql("SELECT json_extract(value,'$.ban_doc') FROM settings WHERE key='nguon_pancake'")[0][0] == pc.BAN_DOC, r)
        ok(ten + ': đọc lại không sinh việc, không đổi đơn, khách, nhật ký', truoc == sau, [b for b in truoc if truoc[b] != sau.get(b)])
    n = len(gia.goi)
    lay()
    ok('chỉ đọc lại một lần', len([g for g in gia.goi[n:] if g[1].endswith('/orders') and g[2].get('startDateTime') == '0']) == 0)
    ok('không ghi gì sang POS Cake, khóa không lộ', not any(g[1] == 'POST' for g in gia.goi) and KHOA not in json.dumps([x, c, l]))
    gia.sv.shutdown()
