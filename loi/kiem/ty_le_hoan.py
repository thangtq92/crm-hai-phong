"""Tỷ lệ hoàn theo số điện thoại hiện ở Đơn hàng, Khách hàng, Hồ sơ khách; và khách để lại số mà chưa mua có đường vào chăm."""
import os
import re

from .pancake import Gia, don_gia, mon, noi, utc

NGAY = 1440
TRONG = dict(items=[], total_price=0, total_discount=0, shipping_fee=0, cod=0)


def cot(ok):
    """Bảng Đơn hàng có cột Tỷ lệ hoàn riêng giữa Nguồn và Thu COD, cột khách không nhắc lại."""
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js', 'don.js'), encoding='utf-8') as f:
        s = f.read()
    dau = re.search(r'<table><thead><tr>.*?</tr></thead>', s[s.index("ve($('.don-kq', el)"):], re.S)[0]
    dong = s[s.index('  const dong = d =>'):]
    dong = dong[:dong.index('</tr>`')]
    o = re.findall(r'<td class="([^"]*)"(?: data-nhan="([^"]*)")?', dong)
    ok('tiêu đề cột: Nguồn, Tỷ lệ hoàn, Thu COD đứng liền nhau', re.search(r'>Nguồn</th><th class="don-hoan-o">Tỷ lệ hoàn</th><th class="phai-chu">', dau) is not None, dau[:400])
    nhan = [n for _, n in o]
    ok('ô dữ liệu cùng thứ tự và cùng số cột với tiêu đề', nhan[2:5] == ['Nguồn', 'Tỷ lệ hoàn', 'Thu COD'] and len(re.findall(r'<th[ >]', dau)) == len(o) == 9 + 1, nhan)
    ok('cột khách không lặp nhãn tỷ lệ hoàn', 'tyLeHoan' not in dong)
    ok('khách chưa có số thì gạch ngang', '–</span>' in re.search(r'const oHoan = .*', s)[0] if 'const oHoan' in s else False)


def _khach(nhan, hoan):
    return {'succeed_order_count': nhan, 'returned_order_count': hoan, 'phone_numbers': [], 'is_block': False}


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    cot(ok)
    a = t.khach()
    if not t.kb.get('ket_noi'):
        ok('dự án không nối POS Cake: không có tỷ lệ hoàn, không có lối lọc để lại số', ql.get('khach', dem=1)[1]['ds'][0]['ty_le_hoan'] is None and 'de_so' not in ql.get('khach', dem=1)[1] and t.xem(a)['ty_le_hoan'] is None)
    gia = Gia()
    bao = lambda sdt, nhan, hoan: {sdt: {'order_success': nhan, 'order_fail': hoan, 'warning': 0}}
    thap = don_gia(gia, '0921000001', 0, reports_by_phone=bao('+84921000001', 139, 12), customer=_khach(1, 1))
    cao = don_gia(gia, '0921000002', 0, customer=_khach(3, 2))
    vua = don_gia(gia, '0921000003', 0, customer=_khach(6, 2))
    don_gia(gia, '0921000004', 0)
    don_gia(gia, '0921000005', 0, customer=_khach(5, 0))
    chan = don_gia(gia, '0921000006', 0, customer={**_khach(0, 0), 'is_block': True})
    # Để lại số từ trước lúc nối: chờ, hủy; và một người để lại số rồi mua thật
    cu1 = don_gia(gia, '0922000001', 0, tao=-9 * NGAY, **TRONG)
    don_gia(gia, '0922000002', 6, tao=-8 * NGAY, **TRONG)
    don_gia(gia, '0922000003', 6, tao=-8 * NGAY, **TRONG)
    don_gia(gia, '0922000003', 3, tao=-7 * NGAY)
    lay = noi(t, gia)
    kh = lambda sdt: t.sql('SELECT id FROM customers WHERE phone=?', sdt)[0][0]
    crm = lambda o: t.sql("SELECT id FROM orders WHERE nguon='pancake' AND ma_ngoai=?", str(o['id']))[0][0]
    ma = lambda d: {o['id'] for o in d['ds']}

    # ---------- 1. Tỷ lệ hoàn ----------
    can = {'0921000001': (139, 12, 8, 0, 'sdt'), '0921000002': (3, 2, 40, 2, 'shop'), '0921000003': (6, 2, 25, 1, 'shop'), '0921000005': (5, 0, 0, 0, 'shop'), '0921000006': (0, 0, None, 2, 'shop'), '0922000003': None}
    gon = lambda r: r and (r['nhan'], r['hoan'], r['tl'], r['muc'], r['nguon'])
    hs = {s: gon(t.xem(kh(s))['ty_le_hoan']) for s in can}
    ok('hồ sơ: tỷ lệ, mức, nguồn số', hs == can, hs)
    ok('chưa có đơn nào nhận hay hoàn thì để trống, không báo 0%', t.xem(kh('0921000004'))['ty_le_hoan'] is None and t.xem(kh('0922000001'))['ty_le_hoan'] is None)
    ok('CRM có đơn mà POS Cake chưa đếm: để trống, không lấy số CRM', hs['0922000003'] is None and t.sql("SELECT COUNT(*) FROM orders WHERE customer_id=? AND status='Giao thành công'", kh('0922000003'))[0][0] == 1)
    ds = {k['phone']: gon(k['ty_le_hoan']) for s in can for k in ql.get('khach', q=s)[1]['ds']}
    ok('danh sách Khách hàng cùng số với hồ sơ', ds == can, ds)
    d = {o['phone']: gon(o['ty_le_hoan']) for o in ql.get('don', moi_trang=200)[1]['ds']}
    ok('danh sách Đơn hàng cùng số', all(d[s] == v for s, v in can.items()) and d['0921000004'] is None, d)
    ok('hộp chi tiết đơn cùng số', gon(ql.get('don/xem', id=crm(cao))[1]['ty_le_hoan']) == can['0921000002'])
    ok('POS Cake cảnh báo mà chưa có đơn: có cảnh báo, không có phần trăm', ql.get('don/xem', id=crm(chan))[1]['ty_le_hoan'] == dict(nhan=0, hoan=0, tl=None, pos_canh=1, nguon='shop', muc=2))
    t.sql('UPDATE pos_sdt SET nhan=7, hoan=1 WHERE sdt=?', '0921000003')
    k3 = lambda s: ql.get('khach/360', id=kh(s))[1]['so']['hoan']
    h = k3('0921000003')
    ok('12,5%: tab 360 làm tròn như danh sách', (h['tl'], h['theo_crm']) == (t.xem(kh('0921000003'))['ty_le_hoan']['tl'], False) == (13, False), h)
    h = k3('0922000003')
    ok('tab 360 lấy số CRM khi POS Cake chưa đếm thì nói rõ', (h['nhan'], h['tl'], h['theo_crm']) == (1, 0, True), h)
    h = k3('0921000006')
    ok('POS Cake chỉ cảnh báo, chưa có đơn: không ghi là số CRM', (h['tl'], h['theo_crm']) == (None, False), h)
    t.sql('UPDATE pos_sdt SET nhan=6, hoan=2 WHERE sdt=?', '0921000003')
    thap.pop('reports_by_phone')
    thap.update(updated_at=utc(), customer=_khach(2, 1))
    lay()
    ok('số của riêng cửa hàng không đè số đếm theo số điện thoại', gon(t.xem(kh('0921000001'))['ty_le_hoan']) == can['0921000001'])
    thap.update(updated_at=utc(), reports_by_phone=bao('0921000001', 140, 12))
    lay()
    ok('số theo số điện thoại mới hơn thì cập nhật', gon(t.xem(kh('0921000001'))['ty_le_hoan'])[:2] == (140, 12))
    t.sql('UPDATE customers SET owner_id=?, trong_kho=0 WHERE id=?', t.id2, kh('0921000003'))
    ok('sale không xem được tỷ lệ của khách người khác', s1.get('khach/xem', id=kh('0921000003'))[0] == 404 and s1.get('don/xem', id=crm(vua))[0] == 404 and s1.get('khach', q='0921000003')[1]['ds'] == [])

    # ---------- 2. Để lại số từ trước lúc nối ----------
    loc = lambda m=ql, **q: m.get('khach', loc='de_so', dem=1, **q)[1]
    sdt = lambda d: [k['phone'] for k in d['ds']]
    x = loc()
    ok('lọc ra khách để lại số chưa mua, kể cả khách cũ, mới để lại đứng trước', sdt(x) == ['0922000002', '0922000001'] and x['tong'] == x['de_so'] == 2 and x['ds'][0]['de_so_luc'] > x['ds'][1]['de_so_luc'], sdt(x))
    ok('số đếm có sẵn khi chưa lọc', ql.get('khach', dem=1)[1]['de_so'] == 2)
    ok('khách để lại số từ trước không tự sinh việc', t.sql('SELECT COUNT(*) FROM tasks WHERE customer_id IN(?,?)', kh('0922000001'), kh('0922000002'))[0][0] == 0)
    ok('sale chưa được giao thì không thấy', sdt(loc(s1)) == [] and loc(s1)['de_so'] == 0)
    ok('và không bị ghi là khách hủy đơn', {t.tt(kh(s)) for s in ('0922000001', '0922000002')} == {'Data mới'})
    ids = ql.get('khach', loc='de_so', chi_id=1)[1]['ids']
    ok('chọn hết rồi giao được', set(ids) == {kh('0922000001'), kh('0922000002')} and ql.post('khach/giao', ids=ids, owner_id=t.id1)[0] == 200)
    ok('giao xong thì sale thấy, mỗi khách một việc gọi', len(sdt(loc(s1))) == 2 and [v for v in t.sql('SELECT customer_id,kind,owner_id FROM tasks WHERE customer_id IN(?,?) ORDER BY customer_id', *ids)] == sorted((i, 'goi', t.id1) for i in ids))

    # ---------- 3. Để lại số sau lúc nối ----------
    n0 = t.sql('SELECT COUNT(*) FROM orders')[0][0]
    so = lambda: {k: ql.get('dashboard')[1]['nay']['tong'][k] for k in ('so_don', 'doanh_thu', 'hoan_huy', 'tien_hoan')}
    truoc = so()
    cho = don_gia(gia, '0923000001', 0, **TRONG)
    huy = don_gia(gia, '0923000002', 6, **TRONG)
    mai = don_gia(gia, '0923000003', 17, **TRONG)
    lay()
    ok('lượt để lại số không đổi số đơn, doanh số, đơn hủy', so() == truoc and t.sql('SELECT COUNT(*) FROM orders')[0][0] == n0 + 3, so())
    viec = lambda s, tt="'cho'": t.sql(f'SELECT kind,title,due=date(\'now\',\'+7 hours\') FROM tasks WHERE customer_id=? AND status IN({tt}) ORDER BY id', kh(s))
    goi = [('goi', 'Gọi khách vừa để lại số', 1)]
    ok('mỗi khách đúng một việc gọi hôm nay, không có việc giao hàng', all(viec(s) == goi for s in ('0923000001', '0923000002', '0923000003')), [viec('0923000001'), viec('0923000002')])
    ok('khách ở nhóm Mới, không phải Đã chốt đơn hay Hủy đơn', {t.tt(kh(s)) for s in ('0923000001', '0923000002', '0923000003')} == {'Data mới'})
    d = ql.get('don', loc='de_so', moi_trang=200)[1]
    ok('tab Để lại số gồm cả đang chờ và đã hủy', {crm(cho), crm(huy), crm(mai), crm(cu1)} <= ma(d) and d['tong'] == d['de_so'] == len(d['ds']) == 6 and all(o['pos']['de_so'] for o in d['ds']), d['tong'])
    x = ql.get('don', moi_trang=200)[1]
    ok('không lẫn vào đơn chờ giao, số việc cần làm khớp', not ma(d) & ma(x) and x['can_lam']['cho_giao'] == x['dem']['Chờ giao'] == sum(b['so'] for b in x['can_lam']['buoc']), x['can_lam'])
    don_gia(gia, '0923000001', 0, **TRONG)
    lay()
    ok('để lại số thêm lần nữa khi việc gọi còn đó thì không thêm việc', viec('0923000001') == goi)
    cho2 = gia.don[-1]
    for o in (cho, cho2):
        o.update(status=6, updated_at=utc())
    lay()
    ok('POS Cake hủy lượt để lại số: vẫn việc gọi đó, không thành hỏi lý do hủy', viec('0923000001') == goi and t.tt(kh('0923000001')) == 'Data mới')
    ql.post('khach/giao', ids=[kh('0923000002')], owner_id=t.id1)
    ok('sale gọi, ghi kết quả được, chốt ở CRM không bị vướng đơn trống', t.ghi(kh('0923000002'), 'Không nghe máy')[0] == 200 and [v[0] for v in viec('0923000002')] == ['goi'])

    # Lên món: từ đây mới là chốt đơn
    mai.update(items=[mon('goi', 1, 100000)], total_price=100000, cod=100000, status=0, updated_at=utc())
    lay()
    ok('lên món thì thành đơn thật: hết việc gọi, có việc theo dõi giao', [v[0] for v in viec('0923000003')] == ['giao'] and t.tt(kh('0923000003')) == 'Đã chốt đơn', viec('0923000003'))
    ok('và rời danh sách để lại số', '0923000003' not in sdt(loc()) and crm(mai) in ma(ql.get('don', moi_trang=200)[1]) and so()['so_don'] == truoc['so_don'] + 1)
    lay()
    mai.update(updated_at=utc())
    lay()
    ok('đọc lại không sinh thêm việc', [v[0] for v in viec('0923000003')] == ['giao'])

    # Bản cũ đã coi lượt để lại số là đơn cần giao: mở danh sách việc là tự thành việc gọi
    sau = don_gia(gia, '0923000004', 0, **TRONG)
    lay()
    c = kh('0923000004')
    t.sql("UPDATE tasks SET kind='giao', title='Cập nhật giao hàng', order_id=? WHERE customer_id=?", crm(sau), c)
    t.sql("UPDATE customers SET status='Đã chốt đơn' WHERE id=?", c)
    ql.get('viec')
    ql.get('viec')
    ok('việc giao hàng treo của lượt để lại số đổi thành một việc gọi', viec('0923000004') == goi and t.tt(c) == 'Data mới', viec('0923000004'))
    # Khách từ chối liên hệ thì không gọi lại
    ql.post('khach/giao', ids=[c], owner_id=t.id1)
    t.ghi(c, 'Từ chối liên hệ', lost_reason='Khác')
    don_gia(gia, '0923000004', 0, **TRONG)
    lay()
    ok('khách đã từ chối liên hệ: không có việc, không nằm trong danh sách để lại số', viec('0923000004') == [] and '0923000004' not in sdt(loc()))
    gia.sv.shutdown()
