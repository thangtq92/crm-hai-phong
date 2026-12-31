"""Lưới an toàn cho Đối chiếu POS, chiến dịch lấy từ POS Cake và màn Đồng bộ, thử với POS Cake giả trên máy này.

Bổ sung cho pos_doi_chieu.py, pos_dc_sau.py, pos_ban.py, dong_bo.py. Các đường che:
/api/pos/doi_chieu/hang, /api/pos/doi_chieu/don, /api/pos/doi_chieu/xuat, /api/pos/doi_chieu/viec, /api/pos/ban/qc, /api/dong-bo"""
import json
import re
import time

from crm.doc_xlsx import cac_bang_xlsx

from .dong_bo import nghe
from .luoi_nguon import nguoi_moi, tu_choi
from .pancake import G, KHOA, cho_luot, don_gia, mo_may, mon, utc
from .pos_ban import ng
from .pos_doi_chieu import GiaNgay, P
from .pos_gia_ghi import cho_phep, du_an_day

N = 60 * 24
KY = {'tu': ng(-6), 'den': ng(0)}


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    if not t.kb.get('ket_noi'):
        ok('dự án không nối POS Cake thì không có các đường này', [ql.get(p)[0] for p in (P + '/hang', 'pos/ban/qc', 'dong-bo')] == [404] * 3)
        return
    gia, day = GiaNgay(), cho_phep(t)
    gia.them_bt('AO', 'Đỏ', 'M')
    gia.them['/ad_accounts'] = [{'id': 'tk1', 'name': 'TK Một', 'account_status': 1, 'currency': 'VND'}, {'id': 'tk2', 'name': 'TK Hai', 'account_status': 2}]
    gia.them['/campaigns_v2'] = [{'id': 'c1', 'name': 'Camp Lụa', 'ad_account': {'id': 'tk1', 'name': 'TK Một', 'currency': 'VND'}, 'insights': {'spend': 50000, 'ad_ids': ['111']}},
                                 {'id': 'c2', 'name': 'Camp Đô', 'ad_account': {'id': 'tk2', 'name': 'TK Hai', 'currency': 'USD'}, 'insights': {'spend': '12.5', 'ad_ids': ['222']}}, {'id': 'c3', 'name': 'Không chi', 'insights': {'spend': 0, 'ad_ids': ['333']}}]
    mo_may(t, gia.goc, du_an_day(t, day))
    for ma in ('L1', 'L2', 'L3'):
        t.sql('INSERT INTO san_pham(ma,ten,gia) VALUES(?,?,100000)', ma, 'Hàng ' + ma)
    dc, dc_id = nguoi_moi(t, 'soatdon', ['khach', 'don', 'xem_het', 'ghi', 'bc_hieu_qua'])       # soát được, không xuất được
    xu, _ = nguoi_moi(t, 'chixuat', ['khach', 'don', 'xem_het', 'ghi', 'xuat_bc'])                # xuất được báo cáo khác, không xem đối chiếu
    rieng, _ = nguoi_moi(t, 'chicuaminh', ['khach', 'don', 'ghi', 'bc_hieu_qua', 'xuat_bc'])      # có đủ quyền báo cáo nhưng chỉ xem phần mình
    ra = nghe(ql, s1, dc, xu, rieng)

    # ---------- Chưa nối ----------
    kq = [ql.get(P + '/hang', **KY), ql.get(P + '/don', **KY, khoa='p1'), ql.get(P + '/xuat', **KY), ql.post(P + '/viec', khoa='p1', viec='dang')]
    ok('chưa nối: bốn đường đối chiếu báo rõ', tu_choi(kq) and all('nối' in d['loi'] for _, d in kq), kq)
    st, d = ql.get('dong-bo')
    ok('chưa nối: màn Đồng bộ mở được, mọi thứ đang tắt', st == 200 and (d['noi'], d['bat'], d['cho_phep'], d['thu'], d['ds_kho']) == (False, False, day, True, []), d)
    ql.post(G + '/khoa', khoa=KHOA)
    ds = [don_gia(gia, f'094100000{i}', 3 if i % 2 else 0, [mon('L1', 1), mon('L2', 2)], tao=-(i % 2 + 1) * N, ad_id='222' if i == 4 else '111', assigning_seller=None) for i in range(6)]  # 300.000 - 10.000 + 30.000
    for o in gia.don:
        o['updated_at'] = utc(-10)
    n = t.sql('SELECT COALESCE(MAX(id),0) FROM nguon_chay')[0][0]
    ql.post(G + '/bat', shop='77', ngay=30)
    r = cho_luot(t, n)
    ok('bật, lượt đầu xong', r[2:] == (6, 0, 0, ''), r)
    crm = [t.sql('SELECT order_id FROM nguon_don WHERE ma_ngoai=?', str(o['system_id']))[0][0] for o in ds]
    kh = [f"p{o['system_id']}" for o in ds]

    doi_chieu(t, gia, ds, crm, kh, dc, dc_id, xu, rieng)
    quang_cao(t, gia, ds, crm, dc)
    dong_bo(t, gia, crm, day, dc)
    chu = b'\n'.join(x for x in ra if x[:2] != b'PK').decode('utf-8', 'replace')
    ok('khóa không trả ra ở câu nào', len(ra) > 60 and KHOA not in chu and KHOA not in str(t.sql('SELECT chi_tiet FROM nhat_ky')))
    ok('không gửi lệnh ghi nào sang POS Cake', gia.lenh() == [], gia.lenh()[:2])
    gia.sv.shutdown()


def doc_tep(tep):
    """{mã đơn POS: {tên cột: giá trị}} của tệp Excel vừa xuất."""
    b = [r for _, r in next(iter(cac_bang_xlsx(tep)))]  # (số dòng, {cột: chữ})
    dau = next(i for i, r in enumerate(b) if 'Mã đơn POS' in r.values())
    dong = [{ten: r.get(k, '') for k, ten in b[dau].items()} for r in b[dau + 1:]]
    return {str(r['Mã đơn POS']): r for r in dong}


def doi_chieu(t, gia, ds, crm, kh, dc, dc_id, xu, rieng):
    ok, ql = t.ok, t.ql

    def xem():
        st, d = ql.get(P, **KY, lai=1, moi_trang=100)
        het = time.monotonic() + 30
        while st == 200 and d.get('dang') and time.monotonic() < het:
            time.sleep(.05)
            st, d = ql.get(P, **KY, moi_trang=100)
        return d
    hang = lambda m=ql, **q: m.get(P + '/hang', **{**KY, **q})  # noqa: E731
    don = lambda i, m=ql, **q: m.get(P + '/don', **KY, khoa=kh[i], **q)  # noqa: E731
    viec = lambda i, v, m=ql, **b: m.post(P + '/viec', khoa=kh[i], viec=v, **b)  # noqa: E731
    so = lambda i: t.sql('SELECT tt,nguoi,ly_do FROM pos_lech WHERE khoa=?', kh[i])  # noqa: E731

    ok('chưa có kết quả so: theo mã hàng báo đang đọc, xuất thì báo đọc lại', hang() == (200, {'dang': True, 'ds': [], 'tong': 0, 'trang': 1}) and tu_choi([ql.get(P + '/xuat', **KY)], (409,)))
    t.sql('UPDATE orders SET subtotal=subtotal+20000, total=total+20000 WHERE id=?', crm[0])
    t.sql("UPDATE don_dong SET ma='L3' WHERE order_id=? AND ma='L2'", crm[1])
    t.sql("UPDATE orders SET status='Hủy đơn' WHERE id=?", crm[2])
    d = xem()
    ok('ba đơn lệch đúng như đã sửa', {r['khoa'] for r in d['ds']} == set(kh[:3]), d.get('ds'))

    # ---------- Theo mã hàng: 6 đơn, mỗi đơn L1 x1, L2 x2 ----------
    st, h = hang(tat=1)
    so_ma = {x['ma']: (x['pos'], x['crm'], x['lech'], x['don']) for x in h['ds']}
    ok('theo mã hàng: đúng số bán từng mã ở hai bên', st == 200 and not h['dang'] and so_ma == {'L1': (6, 5, -1, 1), 'L2': (12, 8, -4, 2), 'L3': (0, 2, 2, 1)}, so_ma)
    ok('theo mã hàng: đủ ô màn hình đọc, lệch nhiều lên trước', set(h['ds'][0]) >= {'khoa', 'ma', 'ten', 'loai', 'pos', 'crm', 'lech', 'don', 'kieu'} and h['ds'][0]['ma'] == 'L2' and h['ds'][0]['ten'] == 'Hàng L2', h['ds'][0])
    b = [hang(tat=1, moi_trang=2, trang=i)[1] for i in (1, 2, 50)]
    ok('theo mã hàng: phân trang', [(x['tong'], x['trang'], len(x['ds'])) for x in b] == [(3, 1, 2), (3, 2, 1), (3, 2, 1)] and b[0]['ds'] + b[1]['ds'] == h['ds'])
    xau = [hang(**q) for q in ({'trang': 'x'}, {'moi_trang': 101}, {'moi_trang': -1}, {'tu': 'hom qua'}, {'tu': ng(1)}, {'tu': ng(-40)})]
    ok('theo mã hàng: tham số sai thì từ chối', tu_choi(xau), xau)

    # ---------- Một đơn ----------
    st, r = don(0)
    o = {x['k']: (x['pos'], x['crm'], x['tt']) for x in r['o']}
    ok('một đơn: hai bên đúng số trong CSDL và ở POS Cake', st == 200 and (r['id'], r['ma_pos'], r['ngay']) == (crm[0], str(ds[0]['id']), ng(-1)) and (r['pos']['tong'], r['crm']['tong']) == (320000, 340000) and o['tien_hang'] == (300000, 320000, 'lech') and o['giam'][2] == 'khop', o)
    ok('một đơn: đủ phần màn hình đọc', {'o_dau', 'vi_sao', 'chac', 'buoc', 'bang_chung', 'mon', 'lich_su', 'xl', 'vua_doc', 'viec_tt', 'loai', 'muc'} <= set(r) and r['vua_doc'] is False and all({'chu', 'nut'} <= set(x) for x in r['buoc']), sorted(r))
    r = don(1)[1]
    ok('một đơn: từng món thấy số hai bên', r['loai'] == ['mon'] and {m['ma']: (m['pos'] and m['pos']['sl'], m['crm'] and m['crm']['sl'], m['khac']) for m in r['mon']} == {'L1': (1, 1, []), 'L2': (2, None, ['ma_hang']), 'L3': (None, 2, ['ma_hang'])}, r['mon'])
    ok('một đơn: không có tên, số điện thoại, địa chỉ khách', not re.search(r'09410|Khách thử|Phố', json.dumps(r, ensure_ascii=False)))
    st, r = ql.get(P + '/don', **KY, khoa='p99999999')
    ok('đơn không còn ở cả hai bên: báo không thấy', st == 404 and 'không còn' in r['loi'], (st, r))
    xau = [ql.get(P + '/don', khoa=kh[0], tu=a, den=b) for a, b in ((ng(0), ng(-1)), ('x', ng(0)), (ng(-60), ng(0)))]
    ok('một đơn: khoảng ngày sai thì từ chối', tu_choi(xau), xau)

    # ---------- Ai được xem, ai được làm ----------
    kq = [m(P + d, **KY, khoa=kh[0]) for m in (t.s1.get, xu.get, rieng.get) for d in ('/hang', '/don', '/xuat')]
    ok('thiếu quyền báo cáo, hoặc chỉ xem phần mình: chặn cả ba đường đọc', tu_choi(kq, (403,)), [x[0] for x in kq])
    truoc = t.sql('SELECT * FROM pos_lech ORDER BY khoa')
    kq = [viec(0, v, m, ly_do='Đã rõ', dau='x', doi=True) for m in (t.s1, xu, rieng) for v in ('dang', 'moi', 'nhan')]
    ok('ba người đó cũng không xử lý được đơn lệch', tu_choi(kq, (403,)) and t.sql('SELECT * FROM pos_lech ORDER BY khoa') == truoc, [x[0] for x in kq])
    ok('xem được đối chiếu mà không có quyền xuất thì không xuất được', hang(dc)[0] == 200 and tu_choi([dc.get(P + '/xuat', **KY)], (403,)))
    ok('chưa đăng nhập thì chặn', [t.la.get(P + d, **KY)[0] for d in ('/hang', '/don', '/xuat')] + [t.la.post(P + '/viec')[0]] == [401] * 4)

    # ---------- Nhận, trả lại, chấp nhận ----------
    qid = ql.get('me')[1]['user']['id']
    st, r = viec(0, 'dang', dc)
    ok('nhận xử lý: ghi đúng người, đọc lại ở chi tiết đơn', st == 200 and (r['xl']['tt'], r['xl']['nguoi']) == ('dang', dc_id) and (lambda x: (x['xl']['tt'], x['xl']['nguoi'], x['lich_su'][0]['viec'], x['lich_su'][0]['nguoi']))(don(0)[1]) == ('dang', dc_id, 'dang', dc_id), r)
    ok('người khác giành bằng cách gửi sai kiểu: vẫn chặn', tu_choi([viec(0, 'dang', doi=v) for v in (None, 'true', 1)], (409,)) and so(0)[0][1] == dc_id)
    ok('nhận thay khi đã chọn rõ', viec(0, 'dang', doi=True)[0] == 200 and so(0) == [('dang', qid, '')])
    ok('trả lại: về chưa xử lý, không còn tên ai', viec(0, 'moi')[0] == 200 and so(0) == [('moi', None, '')] and don(0)[1]['lich_su'][0]['viec'] == 'tra_lai')
    dau = don(0)[1]['xl']['dau']
    xau = [viec(0, 'nhan', ly_do='Đúng', dau=''), viec(0, 'nhan', ly_do='Đúng', dau=don(1)[1]['xl']['dau'])]
    ok('chấp nhận với dấu của đơn khác: chặn', tu_choi(xau, (409,)) and so(0)[0][0] == 'moi', xau)
    st, r = viec(0, 'nhan', ly_do='Bớt tay cho khách quen ' + 'x' * 500, dau=dau)
    ok('chấp nhận lệch: lý do dài thì cắt, đơn khác không đổi', st == 200 and so(0)[0][:2] == ('nhan', qid) and len(so(0)[0][2]) == 300 and so(1)[0][0] == so(2)[0][0] == 'moi', so(0))
    ok('nhật ký ghi đúng đơn, đúng người', t.sql("SELECT user_id FROM nhat_ky WHERE viec='Đối chiếu POS' AND chi_tiet LIKE ?", f"Đơn {ds[0]['id']}: Chấp nhận lệch%") == [(qid,)])
    ok('đơn đang khớp thì không nhận xử lý được', tu_choi([viec(5, 'dang')], (404,)) and not so(5))

    # ---------- Xuất Excel: đọc lại từng ô ----------
    st, tep = ql.get(P + '/xuat', **KY)
    bang = doc_tep(tep) if st == 200 else {}
    x = bang.get(str(ds[0]['id']), {})
    f = lambda k: int(float(x.get(k) or 0))  # noqa: E731
    ok('xuất: đúng ba đơn lệch, đúng tiền hai bên, đúng người, lý do', set(bang) == {str(o['id']) for o in ds[:3]} and (f('Đơn CRM'), f('Tiền POS Cake'), f('Tiền CRM'), f('Chênh lệch')) == (crm[0], 320000, 340000, 20000)
       and (x['Loại lệch'], x['Xử lý'], x['Người xử lý']) == ('Khác tiền', 'Chấp nhận lệch', 'Quản lý') and x['Lý do chấp nhận'].startswith('Bớt tay'), x)
    ok('xuất: dòng khác trạng thái ghi rõ hai bên', (lambda y: (y.get('Trạng thái POS Cake'), y.get('Trạng thái CRM')))(bang.get(str(ds[2]['id']), {})) == ('Chờ giao', 'Hủy đơn'), bang.get(str(ds[2]['id'])))
    st, tep = ql.get(P + '/xuat', **KY, loai='mon', xl='moi')
    ok('xuất theo bộ lọc đang chọn', st == 200 and set(doc_tep(tep)) == {str(ds[1]['id'])})
    ok('xuất với bộ lọc lạ: từ chối', tu_choi([ql.get(P + '/xuat', **KY, **{k: 'la'}) for k in ('loai', 'muc', 'cau', 'o', 'rieng', 'xl', 'ngay')]))


def quang_cao(t, gia, ds, crm, dc):
    ok, ql = t.ok, t.ql
    qc = lambda m=ql: m.get('pos/ban/qc')  # noqa: E731
    ok('không có quyền xem tiền quảng cáo thì chặn', tu_choi([qc(t.s1), qc(dc)], (403,)) and qc(t.la)[0] == 401)
    if 'mkt_tien' not in ql.get('me')[1]['user']['quyen']:  # dự án có nhóm quảng cáo riêng: bỏ hẳn quyền này
        return ok('dự án không dùng quyền tiền quảng cáo: quản lý cũng không mở được', tu_choi([qc()], (403,)))
    st, d = qc()
    d = d['qc'] or {'ds': []}
    ds_qc = {c['ten']: c for c in d['ds']}
    ok('chiến dịch: đúng tiền chi, đúng đơn, bỏ đơn hủy và chiến dịch không chi', st == 200 and {k: (c['chi'], c['so_don'], c['tien'], c['tien_te'], c['tk']) for k, c in ds_qc.items()} == {'Camp Lụa': (50000, 4, 340000 + 320000 * 3, 'VND', 'TK Một'), 'Camp Đô': (12.5, 1, 320000, 'USD', 'TK Hai')}, d)
    ok('chiến dịch: kỳ bảy ngày, đếm tài khoản đang dừng', (d['tu'], d['luc'][:10], d['tk_dung']) == (ng(-6), ng(0), 1), d)
    m, _ = nguoi_moi(t, 'chayqc', ['dashboard', 'mkt-quang-cao', 'mkt_tien', 'ghi'])
    ok('có quyền tiền quảng cáo mà không xem cả đội: trả trống, không lộ số', qc(m) == (200, {'qc': None}), qc(m))
    t.sql("UPDATE orders SET status='Hủy đơn' WHERE id=?", crm[4])
    ok('đơn bị hủy thì chiến dịch hết đơn, vẫn còn tiền chi', [(c['chi'], c['so_don'], c['tien']) for c in qc()[1]['qc']['ds'] if c['ten'] == 'Camp Đô'] == [(12.5, 0, 0)], qc()[1]['qc'])


def dong_bo(t, gia, crm, day, dc):
    ok, ql = t.ok, t.ql
    xem = lambda m=ql: m.get('dong-bo')  # noqa: E731
    ok('Đồng bộ: thiếu quyền dữ liệu thì chặn', tu_choi([xem(t.s1), xem(dc)], (403,)) and xem(t.la)[0] == 401)
    d = xem()[1]
    ok('Đồng bộ: đủ phần màn hình đọc', set(d) == {'cho_phep', 'noi', 'bat', 'kho', 'ds_kho', 'dung', 'doi', 'xn', 'xn_cho', 'thu', 'keo', 'day', 'phan'} and set(d['keo']) == {'dang', 'da_doc', 'tong', 'luc', 'loi', 'moi', 'sua'} and set(d['day']) == {'cho', 'dang', 'loi', 'xong_nay', 'luc'} and all(set(p) == {'ten', 'luc', 'loi'} for p in d['phan']), d)
    ok('Đồng bộ: đã nối, chưa bật đẩy, kho lấy từ POS Cake', (d['noi'], d['bat'], d['doi'], d['kho'], d['dung']) == (True, False, False, '', '') and [(k['id'], k['ten']) for k in d['ds_kho']] == [('kho-a', 'Kho Chính'), ('kho-b', 'Kho Phụ')], d)
    gia.don[5].update(note='x', updated_at=utc())
    don_gia(gia, '0941000099', 0, [mon('L1', 1)])
    n = t.sql('SELECT MAX(id) FROM nguon_chay')[0][0]
    ql.post(G + '/ngay')
    r = cho_luot(t, n)
    k = xem()[1]['keo']
    ok('Đồng bộ: số lấy về đúng lượt gần nhất', (k['moi'], k['sua'], k['luc'], k['loi'], k['dang']) == (1, 1, r[1], '', False), (k, r))
    for oid, tt, xong in ((crm[0], 'loi', ''), (crm[1], 'loi', ''), (crm[2], 'cho', ''), (crm[3], 'xong', ng(0) + 'T00:00:01'), (crm[4], 'xong', ng(-1) + 'T23:59:59')):
        t.sql("INSERT INTO pos_day(order_id,viec,tt,sinh,hen,xong) VALUES(?,'sua',?,1,9999999999,?)", oid, tt, xong)
    y = xem()[1]['day']
    ok('Đồng bộ: đếm từng tình trạng, chỉ đếm đơn sang xong trong hôm nay', y == {'cho': 1, 'dang': 0, 'loi': 2, 'xong_nay': 1, 'luc': ng(0) + 'T00:00:01'}, y)
    t.sql('DELETE FROM pos_day')
    kq = [ql.post('dong-bo/bat', bat=True, kho='kho-la'), ql.post('dong-bo/bat', kho='kho-a')]
    ok('Đồng bộ: kho lạ, không chọn rõ bật hay tắt thì từ chối, vẫn tắt', tu_choi(kq) and xem()[1]['bat'] is False, kq)
    if day:
        ok('Đồng bộ: bật rồi đọc lại thấy đúng kho; tắt thì thôi', ql.post('dong-bo/bat', bat=True, kho='kho-b')[0] == 200 and (lambda e: (e['bat'], e['kho']))(xem()[1]) == (True, 'kho-b') and ql.post('dong-bo/bat', bat=False)[0] == 200 and xem()[1]['bat'] is False)
    goc = gia.tra
    gia.tra = lambda p, q: (401, {'success': False, 'message': KHOA}, {})
    n = t.sql('SELECT MAX(id) FROM nguon_chay')[0][0]
    ql.post(G + '/ngay')
    cho_luot(t, n)
    k = xem()[1]['keo']
    gia.tra = goc
    ok('Đồng bộ: khóa bị từ chối thì báo lời dễ hiểu ở phần lấy về', 'khóa' in k['loi'].lower() and KHOA not in k['loi'], k)
