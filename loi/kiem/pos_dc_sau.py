"""Đối chiếu POS, phần sâu: so từng món, cầu nối tiền, vì sao và nên làm gì, theo dõi xử lý, lượt mỗi đêm, chuông, xuất Excel."""
import io
import json
import os
import re
import sqlite3
import threading
import time
import zipfile

from .pancake import G, KHOA, cho_luot, don_gia, mo_may, utc
from .pos_ban import ng
from .pos_doi_chieu import GiaNgay, P
from .pos_gia_ghi import cho, cho_phep, du_an_day

N = 60 * 24


def mon(ma, sl=1, gia=100000, mau='', size='', **k):
    co = [{'name': n, 'value': v} for n, v in (('Màu', mau), ('Size', size)) if v]
    ma_v = '-'.join(x for x in (ma, mau, size) if x)
    return {'variation_id': 'v-' + ma_v, 'product_id': 'p-' + ma, 'quantity': sl, 'returned_count': 0, 'variation_info': {'name': 'Hàng ' + ma, 'display_id': ma, 'retail_price': gia, 'fields': co}, **k}


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    if not t.kb.get('ket_noi'):
        ok('dự án không nối POS Cake: không có đường API nào của phần này', [ql.get(P + d)[0] for d in ('/don', '/hang', '/xuat')] == [404] * 3 and ql.post(P + '/viec')[0] == 404)
        return
    gia, day = GiaNgay(), cho_phep(t)
    gia.nguoi = [{'user': {'id': 'u-1', 'name': 'Người bán POS'}}]
    mo_may(t, gia.goc, du_an_day(t, day))
    cu_id = lambda: t.sql('SELECT COALESCE(MAX(id),0) FROM nguon_chay')[0][0]
    for ma in ('DC1', 'DC2', 'DC3'):
        t.sql("INSERT INTO san_pham(ma,ten,gia) VALUES(?,?,100000)", ma, 'Hàng ' + ma)

    def lay(quet=False):
        n = cu_id()
        ql.post(G + '/ngay', doi_chieu=quet)
        return cho_luot(t, n)

    def xem(lai=1, m=ql, **q):
        q = {'moi_trang': 100, 'tu': ng(-6), 'den': ng(0), **q}
        st, d = m.get(P, **q, **({'lai': 1} if lai else {}))
        het = time.monotonic() + 40
        while st == 200 and d.get('dang') and time.monotonic() < het:
            time.sleep(.05)
            st, d = m.get(P, **q)
        return d if st == 200 else {'st': st, **d}

    def crm(o):
        return t.sql('SELECT order_id FROM nguon_don WHERE ma_ngoai=?', str(o['system_id']))[0][0]
    kh = lambda o: 'p' + str(o['system_id'])
    dong = lambda d, o: next((r for r in d['ds'] if r['khoa'] == kh(o)), None)
    don = lambda o, m=ql, **q: m.get(P + '/don', khoa=o if isinstance(o, str) else kh(o), tu=ng(-6), den=ng(0), **q)
    viec = lambda o, v, m=ql, **k: m.post(P + '/viec', khoa=kh(o), viec=v, **k)
    so = lambda o: (t.sql('SELECT tt,nguoi,ly_do,lan_dau,dau FROM pos_lech WHERE khoa=?', kh(o)) or [()])[0]
    dang_thuc = lambda d: sum(c['tien'] for c in d['cau']) == d['tong']['crm']['tien'] - d['tong']['pos']['tien']
    sua = lambda o, dat, *a: t.sql(f'UPDATE orders SET {dat} WHERE id=?', *a, crm(o))
    sua_mon = lambda o, dat, ma, *a: t.sql(f'UPDATE don_dong SET {dat} WHERE order_id=? AND ma=?', *a, crm(o), ma)

    # ---------- Dữ liệu: 10 đơn, mỗi đơn 3 món DC1 đỏ M x1, DC2 xanh L x2 = 300.000 - 10.000 + 30.000 ----------
    for size in ('M', 'L'):
        gia.them_bt('AO', 'Đỏ', size, ton=50)
    ql.post(G + '/khoa', khoa=KHOA)
    hai_mon = lambda: [mon('DC1', 1, 100000, 'Đỏ', 'M'), mon('DC2', 2, 100000, 'Xanh', 'L')]
    ds = [don_gia(gia, f'0935{i:06d}', 3 if i % 2 else 0, hai_mon(), tao=-(i % 3 + 1) * N, assigning_seller={'id': 'u-1', 'name': 'Người bán POS'}, ad_id='qc-1') for i in range(10)]
    la = don_gia(gia, '0935000100', 0, [mon('DC1', 1), mon('CHUA-GHEP', 2, 50000)], tao=-N)
    xoa = don_gia(gia, '0935000101', 7, tao=-N)
    for o in gia.don:
        o['updated_at'] = utc(-10)
    n = cu_id()
    ok('bật kết nối', ql.post(G + '/bat', shop='77', ngay=30)[0] == 200)
    ok('lượt đầu xong', cho_luot(t, n)[5] == '')
    ok('lượt lấy đơn thường không tự đối chiếu', t.sql('SELECT COUNT(*) FROM pos_lech_ngay')[0][0] == 0)
    ql.post(G + '/nv', id='u-1', uid=t.id1)
    t.sql('UPDATE orders SET user_id=? WHERE nguon=?', t.id1, 'pancake')

    # ---------- Khớp sâu ----------
    d = xem()
    muc = {m['ma']: m for m in d['muc']}
    ok('khớp: không đơn lệch, không cầu nối, không nêu khác thông tin phụ', d['so_lech'] == 0 and d['cau'] == [] and d['dem_them'] == {'phu': 0, 'luat': 0} and d['xl'] == {'moi': 0, 'dang': 0, 'nhan': 0}, (d['ds'], d['cau'], d['dem_them']))
    ok('nói rõ đã so những mục nào, chưa so mục nào', len(muc) >= 16 and all(m['lech'] == 0 and m['khop'] + m['khong'] + m['luat'] + m['cho'] == 11 for m in d['muc']) and muc['tong']['khop'] == 11 and 'địa chỉ người nhận' in d['chua_so'], d['muc'])
    ok('món chưa ghép mã: không báo lệch nhầm, đếm là chưa so được', muc['ma_hang']['khong'] == 1 and muc['nv']['khong'] == 1 and d['hang'] == {'so': 4, 'lech': 0, 'chua_ghep': 1}, (muc['ma_hang'], muc['nv'], d['hang']))
    ok('dải ngày: ba ngày có đơn đều khớp, sổ lệch trống', [x['tt'] for x in d['dai']][-7:] == ['trong', 'trong', 'trong', 'khop', 'khop', 'khop', 'trong'] and len(d['dai']) == 30 and d['dai'][0]['tt'] == 'chua' and not t.sql('SELECT 1 FROM pos_lech'), d['dai'][-7:])

    # ---------- Từng kiểu lệch theo món ----------
    a, b, c, e, f = ds[:5]
    sua_mon(a, "size='S'", 'DC2')
    sua_mon(b, "ma='DC3'", 'DC2')
    sua_mon(c, 'so_luong=2', 'DC1')
    sua_mon(c, 'so_luong=1', 'DC2')
    sua_mon(e, 'gia=90000', 'DC1')
    sua_mon(e, 'gia=105000', 'DC2')
    d = xem()
    ok('khác size mà cùng tổng món, cùng tiền: vẫn bắt được', dong(d, a)['loai'] == ['mon'] and dong(d, a)['muc'] == ['phan_loai'] and 'L' in dong(d, a)['o_dau'] and 'S' in dong(d, a)['o_dau'], dong(d, a))
    ok('khác mã hàng', dong(d, b)['muc'] == ['ma_hang'] and 'DC3' in dong(d, b)['o_dau'], dong(d, b))
    ok('khác số lượng từng món', dong(d, c)['muc'] == ['sl'], dong(d, c))
    ok('khác đơn giá', dong(d, e)['muc'] == ['gia'], dong(d, e))
    ok('chỉ đúng bốn đơn lệch, tiền không chênh nên không có cầu nối', d['so_lech'] == 4 and d['cau'] == [], d['cau'])
    ok('lọc theo mục so', [r['khoa'] for r in xem(0, muc='gia')['ds']] == [kh(e)] and {m['ma']: m['lech'] for m in d['muc'] if m['lech']} == {'phan_loai': 1, 'ma_hang': 1, 'sl': 1, 'gia': 1}, d['muc'])

    # ---------- Theo mã hàng ----------
    st, h = ql.get(P + '/hang', tu=ng(-6), den=ng(0))
    hang = {(x['ma'], x['loai']): (x['pos'], x['crm']) for x in h['ds']}
    ok('theo mã hàng: mã lệch lên trước, đúng số hai bên', st == 200 and hang[('DC3', 'Xanh, L')] == (0, 2) and hang[('DC2', 'Xanh, S')] == (0, 2) and hang[('DC2', 'Xanh, L')] == (20, 15) and hang[('DC1', 'Đỏ, M')] == (10, 11), h['ds'])
    k = next(x for x in h['ds'] if (x['ma'], x['loai']) == ('DC3', 'Xanh, L'))
    ok('bấm một mã ra đúng đơn làm mã đó lệch', [r['khoa'] for r in xem(0, hang=k['khoa'])['ds']] == [kh(b)] and k['don'] == 1)
    ok('mọi mã cộng lại bằng tổng số món hai bên', [sum(x[i] for x in ql.get(P + '/hang', tu=ng(-6), den=ng(0), tat=1, moi_trang=100)[1]['ds']) for i in ('pos', 'crm')] == [d['tong'][i]['so_mon'] for i in ('pos', 'crm')])

    # ---------- Tiền: mỗi nguyên nhân một dòng, cộng lại đúng bằng chênh lệch ----------
    for o in (a, b, c, e):
        sua_mon(o, "ma=CASE ma WHEN 'DC3' THEN 'DC2' ELSE ma END, size=CASE ma WHEN 'DC1' THEN 'M' ELSE 'L' END, gia=100000, so_luong=CASE ma WHEN 'DC1' THEN 1 ELSE 2 END", 'DC1')
        t.sql("UPDATE don_dong SET ma='DC2', size='L', gia=100000, so_luong=2 WHERE order_id=? AND ma<>'DC1'", crm(o))
    ok('sửa lại cho đúng thì hết lệch, sổ tự đóng', xem()['so_lech'] == 0 and {r[0] for r in t.sql('SELECT tt FROM pos_lech')} == {'khop'}, t.sql('SELECT * FROM pos_lech'))
    sua(a, 'discount=discount+7000, total=total-7000')
    sua(b, 'subtotal=subtotal+20000, total=total+20000')
    sua(c, 'ship=ship-5000, total=total-5000')
    sua(e, 'total=total+1000')
    sua(f, "status='Hủy đơn'")
    thieu = don_gia(gia, '0935000200', 1, hai_mon(), tao=-2 * N, updated_at=utc(-10))
    mat = gia.don.pop(gia.don.index(ds[5]))
    d = xem()
    cau = {x['ma']: (x['so_don'], x['tien']) for x in d['cau']}
    ok('cầu nối tiền: đúng từng nguyên nhân', cau == {'giam': (1, -7000), 'tien_hang': (1, 20000), 'ship': (1, -5000), 'khac': (1, 1000), 'tt': (1, -320000), 'thieu_crm': (1, -320000), 'thieu_pos': (1, 320000)}, cau)
    ok('cầu nối cộng lại đúng bằng chênh lệch tổng tiền', dang_thuc(d), (d['cau'], d['tong']))
    ok('bấm một nguyên nhân ra đúng đơn, đúng tiền', [(r['khoa'] for r in xem(0, cau='thieu_crm')['ds'])] and xem(0, cau='ship')['tong_loc'] == {'tien': -5000} and [r['khoa'] for r in xem(0, cau='ship')['ds']] == [kh(c)])
    for o in ('so_don', 'tien', 'ship', 'giao_tien', 'so_mon'):
        r = xem(0, o=o)
        ok(f'bấm dòng {o} của bảng tổng: các đơn hiện ra cộng đúng bằng số đó', r['tong_loc'] == {i: d['tong'][i][o] for i in ('pos', 'crm')} and r['tong_ds'] > 0, r['tong_loc'])
    ok('bấm một trạng thái', xem(0, o='tt:Hủy đơn')['tong_loc'] == {'pos': 0, 'crm': 1})
    r = xem(0, rieng='xoa')
    ok('đơn để riêng: xem được danh sách, có lý do', d['rieng']['xoa'] == r['tong_ds'] == 1 and r['ds'][0]['khoa'] == kh(xoa) and 'xóa' in r['ds'][0]['o_dau'], r['ds'])
    ok('lọc theo ngày', {r['ngay'] for r in xem(0, ngay=ng(-2))['ds']} == {ng(-2)})

    # ---------- Trả trước, thu hộ, người phụ trách, khác đúng luật ----------
    g, i, j = ds[6:9]
    t.sql('UPDATE don_pos SET da_tra=50000, cod=cod-50000 WHERE order_id=?', crm(g))
    sua(i, 'user_id=?', t.id2)
    t.sql("INSERT INTO pos_day(order_id,viec,tt,sinh) VALUES(?,'tao','xong',1)", crm(j))
    sua(j, 'subtotal=subtotal-20000, discount=discount-20000')
    d = xem(muc='tra_truoc')
    ok('khác tiền trả trước, thu hộ', dong(d, g) and set(dong(d, g)['muc']) == {'tra_truoc', 'thu_ho'} and dong(d, g)['loai'] == ['tien'], d['ds'])
    r = xem(0, loai='phu')
    ok('khác người phụ trách: nêu riêng, không tính là lệch', [x['khoa'] for x in r['ds']] == [kh(i)] and d['dem_them']['phu'] == 1 and d['so_lech'] == 8, (r['ds'], d['so_lech']))
    r = xem(0, loai='luat')
    ok('đơn CRM giữ cách chia giảm giá, tổng đã khớp: khác nhưng đúng luật', [x['khoa'] for x in r['ds']] == [kh(j)] and r['ds'][0]['loai'] == [] and r['ds'][0]['luat'] == ['tien_hang', 'giam'], r['ds'])

    # ---------- Chi tiết một đơn ----------
    st, r = don(b)
    o = {x['k']: x for x in r['o']}
    ok('hai cột đặt cạnh nhau, ô khác được đánh dấu', st == 200 and (o['tien_hang']['pos'], o['tien_hang']['crm'], o['tien_hang']['tt']) == (300000, 320000, 'lech') and o['giam']['tt'] == 'khop' and len(r['mon']) == 2 and not any(m['khac'] for m in r['mon']), r['o'])
    ok('nói thẳng lệch ở đâu, vì sao, nên làm gì', 'Tiền hàng' in r['o_dau'] and '20.000' in r['o_dau'] and not r['chac'] and r['buoc'] and r['bang_chung'], r)
    ok('dự án đẩy được thì mời lấy lại, so hai bên; không thì chỉ cách sửa ở POS Cake', ({'lay', 'so'} <= {x['nut'] for x in r['buoc']}) == day, r['buoc'])
    t.sql("INSERT INTO activities(customer_id,user_id,type,content,created) VALUES((SELECT customer_id FROM orders WHERE id=?),?,'don',?,?)", crm(b), t.id1, f'Đơn #{crm(b)}: sửa tiền', ng(1) + 'T00:00:00')
    r = don(b)[1]
    ok('có dấu vết sửa ở CRM: nói chắc, kèm lúc sửa', r['chac'] and 'sửa đơn này ở CRM' in r['vi_sao'], r['vi_sao'])
    b['updated_at'] = utc(-5)
    r = don(b, lai=1)[1]
    ok('POS Cake có bản mới hơn: nói đúng bản nào cũ', r['chac'] and 'CRM đang giữ bản' in r['vi_sao'], r['vi_sao'])
    ok('đơn thiếu ở CRM: chỉ cách lấy về', [x['nut'] for x in don(thieu)[1]['buoc']][0] == 'lay7' and don(thieu)[1]['mon'][0]['crm'] is None)
    ok('đơn thiếu ở POS: nói thẳng không có luật chọn thay', 'Không có luật' in str(don(mat)[1]['buoc']) and don(mat)[1]['pos'] is None)

    # ---------- Kiểm lại đúng một đơn ----------
    sua(b, 'subtotal=300000, total=320000')
    n = len(gia.goi)
    st, r = don(b, lai=1)
    ok('kiểm lại một đơn: chỉ đọc đúng đơn đó', st == 200 and r['loai'] == [] and 1 <= len(gia.goi) - n <= 2 and all('/orders/' in x[1] for x in gia.goi[n:]), [x[1] for x in gia.goi[n:]])
    n = len(gia.goi)
    d = xem(0)
    ok('danh sách đang mở đổi theo, không đọc lại cả khoảng', dong(d, b) is None and d['so_lech'] == 7 and dang_thuc(d) and len(gia.goi) == n, d['so_lech'])
    ok('đã khớp thì sổ tự đóng, có lịch sử', so(b)[0] == 'khop' and don(b)[1]['lich_su'][0]['viec'] == 'khop')
    st, r = don(ds[9])
    ok('đơn khớp vẫn xem được chi tiết hai bên', st == 200 and all(x['tt'] == 'khop' for x in r['o']) and len(r['mon']) == 2, {x['k']: (x['tt'], x['pos'], x['crm']) for x in r.get('o') or [] if x['tt'] != 'khop'})

    # ---------- Theo dõi xử lý ----------
    ok('lệch mới: chưa xử lý, có ngày bắt đầu lệch', so(a)[0] == 'moi' and so(a)[3][:10] == ng(0) and dong(d, a)['xl']['tt'] == 'moi')
    ok('nhận xử lý, bấm hai lần chỉ một dòng lịch sử', [viec(a, 'dang')[0] for _ in range(2)] == [200, 200] and t.sql("SELECT COUNT(*) FROM pos_lech_viec WHERE khoa=? AND viec='dang'", kh(a))[0][0] == 1 and so(a)[1] == ql.get('me')[1]['user']['id'])
    luong = [threading.Thread(target=viec, args=(e, 'dang')) for _ in range(4)]
    [x.start() for x in luong]
    [x.join() for x in luong]
    ok('bấm dồn dập không trùng', t.sql("SELECT COUNT(*) FROM pos_lech_viec WHERE khoa=? AND viec='dang'", kh(e))[0][0] == 1)
    t.sql('UPDATE pos_lech SET nguoi=? WHERE khoa=?', t.id2, kh(e))
    ok('người khác đang xử lý: báo, chỉ nhận thay khi chọn', viec(e, 'dang')[0] == 409 and viec(e, 'dang', doi=True)[0] == 200)
    ok('chấp nhận lệch: bắt buộc lý do', viec(a, 'nhan', dau=so(a)[4])[0] == 400 and viec(a, 'nhan', ly_do='  ', dau=so(a)[4])[0] == 400 and so(a)[0] == 'dang')
    ok('số đã đổi từ lúc xem: không cho chấp nhận nhầm', viec(a, 'nhan', ly_do='Đúng thỏa thuận', dau='cu')[0] == 409)
    st, r = viec(a, 'nhan', ly_do='Khách 0935000000 đã đồng ý', dau=so(a)[4])
    ok('chấp nhận lệch: ghi ai, lúc nào, lý do; che số điện thoại', st == 200 and so(a)[0] == 'nhan' and '0935' not in so(a)[2] and r['xl']['luc'], so(a))
    d = xem()
    ok('đọc lại số vẫn vậy: giữ nguyên chấp nhận, xếp cuối', so(a)[0] == 'nhan' and d['xl'] == {'moi': 5, 'dang': 1, 'nhan': 1} and d['ds'][-1]['khoa'] == kh(a) and kh(a) not in {r['khoa'] for r in xem(0, xl='mo')['ds']}, d['xl'])
    a['status'] = 1
    sua(a, "status='Chờ giao'")
    ok('chỉ số đang lệch mới tính: đơn đi tiếp trạng thái không mở lại', xem() and so(a)[0] == 'nhan', so(a))
    lan_dau = so(a)[3]
    sua(a, 'discount=discount+1000, total=total-1000')
    d = xem()
    ok('số đổi khác lần chấp nhận: mở lại, giữ ngày bắt đầu', so(a)[:2] == ('moi', None) and so(a)[3] == lan_dau and don(a)[1]['lich_su'][0]['ghi'] == 'Số đã đổi so với lần chấp nhận', don(a)[1]['lich_su'])
    sua(a, 'discount=discount-8000, total=total+8000')
    xem()
    ok('khớp rồi thì không nhận xử lý được nữa', so(a)[0] == 'khop' and viec(a, 'dang')[0] == 409)

    # ---------- Đang chờ đồng bộ: không ghi là lệch, không đóng ----------
    c['updated_at'] = utc()
    sua(ds[9], 'total=total+3000')
    ds[9]['updated_at'] = utc()
    d = xem()
    ok('đơn vừa đổi: không thêm vào sổ, không đóng việc đang mở', so(ds[9]) == () and so(c)[0] == 'moi' and d['dem']['cho'] == 2 and dang_thuc(d), d['dem'])
    c['updated_at'] = ds[9]['updated_at'] = utc(-10)
    sua(ds[9], 'total=total-3000')

    # ---------- Đơn lên ở CRM rồi đẩy sang ----------
    if day:
        ok('bật chiều đẩy', ql.post('dong-bo/bat', bat=True, kho='kho-a')[0] == 200)
        cid = t.khach()
        st, r = t.don(cid, phone=t.sql('SELECT phone FROM customers WHERE id=?', cid)[0][0], dong=[dict(ma='AO', mau_sac='Đỏ', size='M', so_luong=2), dict(ma='AO', mau_sac='Đỏ', size='L', so_luong=1)])
        oid = r.get('id')
        ok('đơn sang được POS Cake', st == 200 and cho(lambda: (t.sql('SELECT tt FROM pos_day WHERE order_id=?', oid) or [('',)])[0][0] == 'xong'), (st, r, t.sql('SELECT * FROM pos_day')))
        p = gia.tim(t.sql('SELECT ma_ngoai FROM orders WHERE id=?', oid)[0][0])
        p['updated_at'] = utc(-10)
        xem(ngay=ng(0))
        st, r = don(p)
        ok('đơn lên ở CRM rồi đẩy sang: từng món, từng khoản đều khớp', st == 200 and r['loai'] == [] and r['muc'] == [] and len(r['mon']) == 2 and not any(m['khac'] for m in r['mon']), (r.get('loai'), r.get('muc'), r.get('luat'), r.get('o_dau'), r.get('mon')))
        p['items'][0]['quantity'], p['items'][1]['quantity'] = 1, 2
        r = don(p, lai=1)[1]
        ok('ai đó đổi size ở POS Cake, tổng món không đổi: chỉ rõ từng món', r['muc'] == ['sl'] and [m['khac'] for m in r['mon']] == [['sl'], ['sl']], (r['muc'], r['mon']))
        p['items'][0]['quantity'], p['items'][1]['quantity'] = 2, 1
        ql.post('dong-bo/bat', bat=False)
        xem()

    # ---------- POS trả thiếu ----------
    truoc, goc = t.sql('SELECT khoa,tt FROM pos_lech ORDER BY khoa'), gia.tra
    gia.tra = lambda p, q: (lambda r: (r[0], {**r[1], 'data': r[1]['data'][:-1]}, r[2]) if p.endswith('/orders') else r)(goc(p, q))
    ok('POS trả thiếu: không so, sổ theo dõi giữ nguyên', xem().get('st') == 400 and t.sql('SELECT khoa,tt FROM pos_lech ORDER BY khoa') == truoc)
    gia.tra = goc
    xem()

    # ---------- Lượt mỗi đêm ----------
    t.sql('DELETE FROM pos_lech_ngay')
    cu = don_gia(gia, '0935000300', 3, hai_mon(), tao=-20 * N, updated_at=utc(-10), id=9100, system_id=509100)
    lay()
    ok('lượt thường: vẫn không tự đối chiếu', t.sql('SELECT COUNT(*) FROM pos_lech_ngay')[0][0] == 0)
    ql.get(P, tu=ng(-20), den=ng(-20), lai=1)
    sua(cu, 'total=total+9000')
    xem(tu=ng(-20), den=ng(-20))
    ok('đơn cũ lệch vào sổ', so(cu)[0] == 'moi', so(cu))
    sua(cu, 'total=total-9000')
    r = lay(quet=True)
    ok('đối chiếu 7 ngày chạy xong', r[5] == '', r)
    ngay = [r[0] for r in t.sql('SELECT ngay FROM pos_lech_ngay WHERE ngay>? ORDER BY ngay', ng(-10))]
    ok('ghi kết quả từng ngày từ hôm qua lùi 7 ngày', ngay == [ng(-n) for n in range(7, 0, -1)], ngay)
    ok('đơn lệch cũ hơn 7 ngày cũng được đọc lại, đã khớp thì đóng', so(cu)[0] == 'khop', so(cu))
    phan = {p['ten']: p for p in ql.get(G)[1]['phan']}
    ok('màn Kết nối thấy phần đối chiếu đã chạy', phan['Đối chiếu từng đơn']['luc'] and not phan['Đối chiếu từng đơn']['loi'], phan)
    x = next(x for x in xem(0)['dai'] if x['ngay'] == ng(-2))
    ok('dải ngày: ngày còn đơn chưa xử lý hiện là lệch', x['tt'] == 'lech' and x['mo'] >= 1 and x['so_pos'] > 0, x)

    # ---------- Chuông ----------
    from crm import bao_tin

    def chuong():
        d = sqlite3.connect('file:' + t.db_path.replace('\\', '/') + '?mode=ro', uri=True, timeout=10)
        d.row_factory = sqlite3.Row
        try:
            return [x for x in bao_tin.tat_ca(d, {})['tin'] if x['khoa'] == 'pos_lech']
        finally:
            d.close()
    ok('mới lệch hôm nay thì chưa báo', chuong() == [])
    mo = [r[0] for r in t.sql("SELECT khoa FROM pos_lech WHERE tt IN('moi','dang')")]
    t.sql("UPDATE pos_lech SET lan_dau=? WHERE tt IN('moi','dang')", ng(-3) + 'T08:00:00')
    x = chuong()
    ok('lệch quá lâu: gộp một tin, mỗi ngày nhiều nhất một lần, đúng người sửa được', len(x) == 1 and set(x[0]['ids']) == set(mo) and x[0]['ai'] == [ql.get('me')[1]['user']['id']] and x[0]['nghi'] >= 1200 and str(len(mo)) in x[0]['tieu'], x)
    ok('tin trên chuông không có gì của khách', not re.search(r'09[0-9]{8}|Khách thử|Phố', json.dumps(x, ensure_ascii=False)))

    # ---------- Quyền, dữ liệu gửi sai ----------
    khoa = {'tu': ng(-6), 'den': ng(0), 'khoa': kh(g)}
    ok('sale không xem, không xử lý, không xuất được', [s1.get(P + d, **khoa)[0] for d in ('', '/don', '/hang', '/xuat')] == [403] * 4 and viec(g, 'dang', m=s1)[0] == 403)
    ok('chưa đăng nhập thì không vào được', type(ql)(ql.port).get(P + '/don', **khoa)[0] == 401)
    sai = [ql.get(P + '/don', **{**khoa, 'khoa': k})[0] for k in ('', 'x', 'p', "p1' OR 1=1", 'c9999999999999', 'p' + 'a' * 200)] + [ql.get(P, tu=ng(0), den=ng(0), **{k: 'la'})[0] for k in ('muc', 'cau', 'o', 'rieng', 'xl', 'loai', 'ngay')]
    ok('đường dẫn sai kiểu: báo lỗi rõ, không hỏng máy', set(sai) == {400}, sai)
    than = [dict(khoa=None, viec='dang'), dict(khoa=[1], viec='dang'), dict(khoa=kh(g), viec=None), dict(khoa=kh(g), viec=['nhan']), dict(khoa=kh(g), viec='xoa'), dict(khoa=kh(g), viec='nhan', ly_do={'a': 1}, dau='x'), dict(khoa=kh(g), viec='nhan', ly_do='Lý do', dau={'a': 1})]
    sai = [ql.post(P + '/viec', **b)[0] for b in than]
    ok('thân gửi sai kiểu: không ra 500, không đổi gì', all(400 <= m < 500 for m in sai) and so(g)[0] == 'moi', sai)
    ok('đơn không có trong sổ thì báo không thấy', viec({'system_id': '999999'}, 'dang')[0] == 404)

    # ---------- Xuất Excel ----------
    ma, than = ql.get(P + '/xuat', tu=ng(-6), den=ng(0))
    z = zipfile.ZipFile(io.BytesIO(than))
    chu = ''.join(z.read(n).decode('utf-8') for n in z.namelist() if n.endswith('.xml'))
    ok('xuất Excel: đủ cột lệch ở đâu, vì sao, nên làm gì', ma == 200 and all(k in chu for k in ('Lệch ở đâu', 'Vì sao', 'Nên làm gì', 'Lý do chấp nhận')) and str(g['id']) in chu, (ma, chu[:300]))
    ok('tệp xuất không có tên, số điện thoại, địa chỉ khách', not re.search(r'0935[0-9]{6}|Khách thử|Phố|Tên Riêng', chu))
    ok('có ghi nhật ký xuất', t.sql("SELECT COUNT(*) FROM nhat_ky WHERE viec='Xuất báo cáo' AND chi_tiet LIKE 'Đối chiếu POS%'")[0][0] == 1)
    ok('lọc không ra đơn nào thì không xuất tệp rỗng', ql.get(P + '/xuat', tu=ng(-6), den=ng(0), rieng='bo_qua')[0] == 400)

    # ---------- Không lộ khách, không ghi gì sang POS Cake ----------
    tat = json.dumps([xem(0), don(g)[1], don(thieu)[1], h, t.sql('SELECT * FROM pos_lech'), t.sql('SELECT * FROM pos_lech_viec')], ensure_ascii=False, default=str)
    ok('không trả, không lưu tên, số điện thoại, địa chỉ khách', not re.search(r'0935[0-9]{6}|Khách thử|Phố|Tên Riêng', tat))
    ok('phần đối chiếu không gửi lệnh nào sang POS Cake, ngoài đơn vừa lên ở CRM', len(gia.lenh()) == (1 if day else 0), gia.lenh()[:3])
