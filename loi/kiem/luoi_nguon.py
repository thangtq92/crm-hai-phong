"""Lưới an toàn màn Kết nối và Google Sheet: khóa, xem trước, khớp hàng, nối nhân viên, đơn cần xử lý, đơn nghi trùng, lịch tự lấy.

Bổ sung cho pancake.py, pos_gop.py, google_sheet.py, với POS Cake giả và Google giả trên máy này. Các đường che:
/api/nguon/pancake/khoa, /api/nguon/pancake/xoa_khoa, /api/nguon/pancake/kiem, /api/nguon/pancake/xem, /api/nguon/pancake/sp, /api/nguon/pancake/nv,
/api/nguon/pancake/can, /api/nguon/pancake/xu_ly, /api/nguon/pancake/trung, /api/nhap_sheet/lich, /api/nhap_sheet/ngat"""
import datetime as dt
import json
import os
import time

from .dong_bo import nghe
from .google_sheet import APPS, ID, LINK, Google
from .pancake import G, KHOA, Gia, cho_luot, don_gia, du_an_thu, mon, utc
from .pos_ban import ng

N = 60 * 24
KHOA_2 = 'khoa-bia-thu-hai-khong-co-that-9876-QQQQ'
CHAN = ('GET sp', 'GET can', 'GET trung', 'POST khoa', 'POST xoa_khoa', 'POST kiem', 'POST xem', 'POST sp', 'POST nv', 'POST xu_ly', 'POST trung')


def nguoi_moi(t, ten, quyen):
    """Tạo vai trò chỉ có các quyền này và một người mang vai trò đó. Trả (máy đã đăng nhập, id người)."""
    st, d = t.ql.post('vai_tro/luu', ten='VT ' + ten, quyen=quyen)
    t.ok('tạo vai trò ' + ten, st == 200, d)
    ma = t.sql('SELECT id FROM vai_tro WHERE ten=?', 'VT ' + ten)[0][0]
    t.ql.post('nhan_vien/luu', name=ten, username=ten, role=ma, active=True, password=t.mk)
    m = type(t.ql)(t.port)
    m.post('login', username=ten, password=t.mk)
    return m, m.get('me')[1]['user']['id']


def tu_choi(kq, ma=(400,)):
    """Mọi câu trả lời đều là từ chối có lời, đúng mã."""
    return all(st in ma and isinstance(d, dict) and isinstance(d.get('loi'), str) and d['loi'] for st, d in kq)


def mo_may(t, gia, g):
    """Dự án thử có khai giữ đơn cũ, để có đơn nghi trùng; nối cả POS Cake giả và Google giả."""
    thu = du_an_thu(t)
    tep = os.path.join(thu, 'du_an.json')
    with open(tep, encoding='utf-8') as f:
        kb = json.load(f)
    kb['ket_noi']['pancake']['giu_don_cu'] = True
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump(kb, f)
    t.mo_lai(CRM_DU_AN=thu, PANCAKE_GOC=gia.goc, HP_THU_SHEET=g.url)


def kiem(t):
    if not t.kb.get('ket_noi'):
        t.ok('dự án không nối POS Cake thì không có các đường này', t.ql.post(G + '/khoa', khoa=KHOA)[0] == 404)
        return
    gia, g = Gia(), Google([['Họ tên', 'SĐT'], ['An', '0913000001']])
    mo_may(t, gia, g)
    la, _ = nguoi_moi(t, 'khongketnoi', ['khach', 'don', 'xem_het', 'ghi', 'bc_hieu_qua', 'don_tao', 'cd_nhan_vien'])
    ra = nghe(t.ql, t.s1, la)
    bi_mat = os.path.join(os.path.dirname(t.db_path), 'bi-mat.json')
    khoa_dang = lambda: json.load(open(bi_mat, encoding='utf-8')).get('pancake', '') if os.path.exists(bi_mat) else ''  # noqa: E731
    cu = [don_cu(t, i) for i in range(3)]
    khoa_va_xem(t, gia, khoa_dang)
    lay = bat(t, gia)
    nhan_vien(t, gia, lay)
    hang(t)
    can_xu_ly(t, gia, lay)
    nghi_trung(t, cu)
    truoc = anh(t)
    kq = [m.goi(*(d.split()[0], f'/api/{G}/{d.split()[1]}'), {'khoa': KHOA_2, 'shop': '77', 'ngay': 1}) for m in (t.s1, la) for d in CHAN]
    t.ok('người không có quyền dữ liệu bị chặn ở mọi đường, không đổi gì', tu_choi(kq, (403,)) and anh(t) == truoc and khoa_dang() == KHOA, [r[0] for r in kq])
    t.ok('chưa đăng nhập thì chặn', all(t.la.goi(d.split()[0], f'/api/{G}/{d.split()[1]}')[0] == 401 for d in CHAN))
    khoa_hong_va_xoa(t, gia, khoa_dang)
    sheet(t, g, ra)
    lo = b'\n'.join(ra).decode('utf-8', 'replace') + str(t.sql('SELECT viec,chi_tiet FROM nhat_ky')) + str(t.sql('SELECT key,value FROM settings'))
    t.ok('khóa không trả ra ở câu trả lời nào, không vào nhật ký, cài đặt', len(ra) > 60 and not any(k in lo for k in (KHOA, KHOA_2, KHOA[:20])), [k for k in (KHOA, KHOA_2) if k in lo])
    t.ok('chỉ đọc, không ghi gì sang POS Cake', not any(x[1] == 'POST' for x in gia.goi))
    gia.sv.shutdown()
    g.sv.shutdown()


def anh(t):
    """Ảnh chụp các bảng mà phần này được sửa."""
    return [t.sql(f'SELECT * FROM {b} ORDER BY 1,2,3') for b in ('sp_ngoai', 'nguon_don', 'nguon_cho', 'orders', 'don_dong')] + [t.sql('SELECT * FROM pos_nghi ORDER BY 1'), t.sql("SELECT value FROM settings WHERE key IN('nguon_pancake_nv')")]


def don_cu(t, i):
    """Đơn nạp từ trước: cùng khách, cùng món với đơn POS Cake sẽ về, tiền khác hẳn nên chỉ nghi."""
    sdt = f'098800000{i}'
    t.sql("INSERT INTO customers(name,phone,status,trong_kho,created,updated) VALUES('Khách cũ',?,'Đang CSKH',1,?,?)", sdt, ng(-90), ng(-90))
    cid = t.sql('SELECT id FROM customers WHERE phone=?', sdt)[0][0]
    t.sql("""INSERT INTO orders(customer_id,so_luong,hang,subtotal,total,receiver,phone,address,pay,eta,status,created,delivered,closed_at,cu)
          VALUES(?,2,'Món cũ',?,?,'Người cũ',?,'Phố cũ','COD',?,'Giao thành công',?,?,?,1)""", cid, 900000 + i, 900000 + i, sdt, ng(-20), ng(-20) + 'T00:00:00', ng(-20), ng(-20))
    oid = t.sql('SELECT MAX(id) FROM orders')[0][0]
    t.sql("INSERT INTO don_dong(order_id,ma,so_luong,gia) VALUES(?,'goi',2,450000)", oid)
    return oid


def khoa_va_xem(t, gia, khoa_dang):
    ok, ql = t.ok, t.ql
    p = lambda viec, **b: ql.post(f'{G}/{viec}', **b)  # noqa: E731
    ok('chưa có khóa: kiểm tra, xem trước báo rõ, không gọi đi đâu', tu_choi([p('kiem'), p('xem', shop='77', ngay=7)]) and not gia.goi)
    ok('lưu khóa, khoảng trắng hai đầu tự bỏ', p('khoa', khoa=f'  {KHOA}\n') == (200, {'ok': True}) and khoa_dang() == KHOA)
    xau = [p('khoa', **b) for b in ({}, {'khoa': ''}, {'khoa': None}, {'khoa': 123}, {'khoa': 'ngan-qua'}, {'khoa': 'khóa-có-dấu-tiếng-việt-dài'}, {'khoa': 'hai doan ' * 4}, {'khoa': 'x' * 1001})]
    ok('khóa sai dạng: từ chối, khóa đang dùng còn nguyên', tu_choi(xau) and khoa_dang() == KHOA, xau)
    st, d = p('kiem')
    ok('kiểm tra: đủ mã, tên, tiền tệ, Page của từng cửa hàng', st == 200 and d['ds'][0] == {'id': '77', 'ten': 'Shop Thử', 'tien_te': 'VND', 'page': {'p1': 'Page Một', 'p2': 'Page Hai'}} and (d['ds'][1]['id'], d['ds'][1]['tien_te']) == ('78', 'USD'), d)

    for i in range(3):  # khớp với ba đơn cũ
        don_gia(gia, f'098800000{i}', 3, tao=-20 * N)
    don_gia(gia, '0915000001', 0, [mon('goi', 2), mon('LA1', 5)], tao=-N, page_id='p1', assigning_seller={'id': 'u-1', 'name': 'Người bán A'})
    don_gia(gia, '0915***002', 2, [mon('LA2', 1)], tao=-N, page_id='p2', cod=999000)
    don_gia(gia, '', 6, tao=-N)
    gia.don.append({**gia.don[-1], 'id': 1999, 'system_id': 501999, 'status': 999})
    truoc = anh(t)
    st, x = p('xem', shop='77', ngay=30)
    ok('xem trước: đếm đúng tổng, trạng thái, đơn hỏng', st == 200 and (x['tong'], x['doc'], x['hong']) == (7, 7, 1) and dict(x['tt']) == {'Chờ giao': 1, 'Đang giao': 1, 'Giao thành công': 3, 'Hủy đơn': 1}, x)
    ok('xem trước: đơn che số, đơn lệch tiền, người bán chưa nối', (x['che'], x['lech'], x['lech_ma'], x['nv_chua']) == (1, 1, ['1005'], ['Người bán A']), x)
    ok('xem trước: hàng chưa khớp xếp theo số bán', (x['so_sp'], x['so_sp_chua'], x['sp_chua']) == (3, 2, [['Hàng LA1', 5], ['Hàng LA2', 1]]), x)
    ok('xem trước: chia theo Page, đơn mẫu đúng tiền', sorted(map(tuple, x['chia']['page'])) == [('Không ghi', 4), ('Page Hai', 1), ('Page Một', 1)] and set(x['chia']) == {'page', 'nguon', 'kho'} and {m['ma']: m['tong'] for m in x['mau']}.get('1004') == 720000, (x['chia'], x['mau']))
    xau = [p('xem', **b) for b in ({'ngay': 1}, {'shop': '77', 'ngay': 'ba'}, {'shop': '77', 'ngay': -1}, {'shop': '77', 'ngay': 366}, {'shop': '77', 'ngay': 1.5}, {'shop': ['77'], 'ngay': 1}, {'shop': '78', 'ngay': 1})]
    ok('xem trước với tham số sai: từ chối có lời', tu_choi(xau), xau)
    ok('xem trước không ghi gì', anh(t) == truoc)


def bat(t, gia):
    ql = t.ql
    cu = lambda: t.sql('SELECT COALESCE(MAX(id),0) FROM nguon_chay')[0][0]  # noqa: E731

    def lay(quet=False):
        n = cu()
        ql.post(G + '/ngay', doi_chieu=quet)
        return cho_luot(t, n)
    n = cu()
    t.ok('bật kết nối', ql.post(G + '/bat', shop='77', ngay=30)[0] == 200)
    r = cho_luot(t, n)
    t.ok('lượt đầu: bốn đơn vào, hai đơn vướng', r[2:] == (4, 0, 2, ''), r)
    return lay


def hang(t):
    ok, ql = t.ok, t.ql
    ql.post(G + '/nv', id='u-1', uid=t.id1)  # để đơn chỉ còn chờ đúng một việc là khớp hàng
    xem = lambda **q: ql.get(G + '/sp', **q)[1]  # noqa: E731
    noi = lambda **b: ql.post(G + '/sp', **b)  # noqa: E731
    ma = lambda k: t.sql('SELECT ma FROM sp_ngoai WHERE ma_ngoai=?', k)[0][0]  # noqa: E731
    dong = lambda: t.sql("SELECT ma,so_luong FROM don_dong WHERE order_id=(SELECT order_id FROM nguon_don WHERE so='1004') ORDER BY id")  # noqa: E731
    x = xem()
    ok('khớp hàng: chưa khớp đứng đầu, kèm danh mục để chọn', [(r['ma_ngoai'], r['ma'], r['ten']) for r in x['ds']] == [('v-LA1', '', 'Hàng LA1'), ('v-goi', 'goi', 'Hàng goi')] and {'goi', 'xa'} <= {s['ma'] for s in x['sp']} and all(set(s) == {'ma', 'ten'} for s in x['sp']), x['ds'])
    b = [xem(moi_trang=1, trang=i) for i in (1, 2, 99)]
    ok('khớp hàng: phân trang, trang quá cuối thì lùi về trang cuối', [(y['tong'], y['trang'], y['ds'][0]['ma_ngoai']) for y in b] == [(2, 1, 'v-LA1'), (2, 2, 'v-goi'), (2, 2, 'v-goi')], b)
    xau = [ql.get(G + '/' + d, **q) for d in ('sp', 'can', 'trung') for q in ({'trang': 'x'}, {'trang': -1}, {'moi_trang': 'x'}, {'moi_trang': -5})]
    ok('số trang sai kiểu: từ chối ở cả ba danh sách', tu_choi(xau), xau)
    truoc = anh(t)
    xau = [noi(ma_ngoai='v-LA1', ma='khong-co'), noi(ma_ngoai='v-LA1', ma=['goi']), noi(ma_ngoai='v-LA1', ma='g' * 500)]
    ok('khớp với mã không có trong danh mục: từ chối', tu_choi(xau), xau)
    xau = [noi(ma_ngoai='khong-co', ma='goi'), noi(ma='goi'), noi(ma_ngoai={'a': 1}, ma='goi')]
    ok('hàng POS Cake không có: báo không thấy, không đổi gì', tu_choi(xau, (404,)) and anh(t) == truoc, xau)
    ok('khớp hàng: đơn đang chờ có thêm dòng, chưa khớp giảm', noi(ma_ngoai='v-LA1', ma='xa') == (200, {'so_don': 1, 'giu_cu': False}) and dong() == [('goi', 2), ('xa', 5)] and ma('v-LA1') == 'xa' and ql.get(G)[1]['so_sp'] == 0, dong())
    ok('đổi sang mã khác: báo đơn cũ giữ nguyên, đơn cũ đúng là không đổi', noi(ma_ngoai='v-LA1', ma='xit') == (200, {'so_don': 0, 'giu_cu': True}) and dong() == [('goi', 2), ('xa', 5)] and ma('v-LA1') == 'xit', dong())
    ok('hàng không theo dõi: nhận dấu riêng, không còn tính là chưa khớp', noi(ma_ngoai='v-LA1', ma='-')[0] == 200 and ma('v-LA1') == '-' and ql.get(G)[1]['so_sp'] == 0)
    ok('bỏ khớp: quay lại chưa khớp', noi(ma_ngoai='v-LA1', ma='')[0] == 200 and [r['ma'] for r in xem()['ds']] == ['', 'goi'] and ql.get(G)[1]['so_sp'] == 1)


def nhan_vien(t, gia, lay):
    ok, ql = t.ok, t.ql
    noi = lambda **b: ql.post(G + '/nv', **b)  # noqa: E731
    nv = lambda: [(v['id'], v['ten'], v['uid']) for v in ql.get(G)[1]['nv']]  # noqa: E731
    chu = lambda so: t.sql('SELECT user_id FROM orders WHERE id=(SELECT order_id FROM nguon_don WHERE so=?)', str(so))[0][0]  # noqa: E731
    ok('nhân viên bên POS Cake hiện ra, chưa nối', nv() == [('u-1', 'Người bán A', None)], nv())
    t.sql('UPDATE users SET active=0 WHERE id=?', t.id2)
    truoc = anh(t)
    xau = [noi(id='u-1', uid=u) for u in (t.id2, 999999, -1, 'abc', [1], 1.5)]
    t.sql('UPDATE users SET active=1 WHERE id=?', t.id2)
    ok('nối với người đã nghỉ, không có, sai kiểu: từ chối', tu_choi(xau) and tu_choi([noi(id='u-la', uid=t.id1), noi(uid=t.id1), noi(id=['u-1'], uid=t.id1)], (404,)) and anh(t) == truoc and nv()[0][2] is None, xau)
    ok('nối: đơn đang chờ đổi sang người đó', noi(id='u-1', uid=t.id1) == (200, {'so_don': 1}) and nv()[0][2] == t.id1 and chu(1004) == t.id1, (nv(), chu(1004)))
    ok('bỏ nối: đơn cũ giữ người, đơn mới không gán', noi(id='u-1', uid='') == (200, {'so_don': 0}) and nv()[0][2] is None and chu(1004) == t.id1)
    t.sql("UPDATE users SET name='Người bán A' WHERE id=?", t.id2)
    gia.nguoi = [{'user': {'id': 'u-1', 'name': 'Người bán A'}}, {'user': {'id': 'u-2', 'name': 'sale1'}}]
    o = don_gia(gia, '0915000009', 0, assigning_seller={'id': 'u-1', 'name': 'Người bán A'})
    r, x = lay(True), {v[0]: v[2] for v in nv()}
    ok('trùng tên thì tự nối, riêng người đã bỏ nối bằng tay thì không', r[2] == 1 and x == {'u-1': None, 'u-2': t.id1} and chu(o['id']) != t.id2, (r, x, chu(o['id'])))


def can_xu_ly(t, gia, lay):
    ok, ql = t.ok, t.ql
    xem = lambda **q: ql.get(G + '/can', **q)[1]  # noqa: E731
    lam = lambda **b: ql.post(G + '/xu_ly', **b)  # noqa: E731
    co = lambda so: t.sql('SELECT o.phone,o.total,o.status FROM nguon_don d JOIN orders o ON o.id=d.order_id WHERE d.so=?', str(so))  # noqa: E731
    che, hong = dict(shop='77', ma='501005'), dict(shop='77', ma='501999')
    x = {r['ma_ngoai']: r for r in xem()['ds']}
    ok('đơn cần xử lý: đủ thông tin để người xem quyết', set(x) == {'501005', '501999'} and {k: x['501005'][k] for k in ('shop', 'so', 'tong', 'tt', 'can_sdt', 'sdt_goc', 'ten')} == {'shop': '77', 'so': '1005', 'tong': 120000, 'tt': 'Đang giao', 'can_sdt': True, 'sdt_goc': '0915***002', 'ten': 'Khách thử 1005'}, x)
    ok('đơn CRM không đọc được: có lý do, không mời nhập số', '999' in x['501999']['loi'] and x['501999']['can_sdt'] is False and x['501999']['so'] == '1999', x['501999'])
    ok('đơn cần xử lý: phân trang', [xem(moi_trang=1, trang=i)['ds'][0]['ma_ngoai'] for i in (1, 2)] == [r['ma_ngoai'] for r in xem()['ds']] and xem(trang=9)['trang'] == 1)
    truoc = anh(t)
    xau = [lam(**che, phone=v) for v in (None, '', '12', 'abc', '0915***002', '09150000020915', ['0915000002', 1])] + [lam(**che, bo_qua='true'), lam(**che, bo_qua=1), lam(**hong, phone='0915000003')]
    ok('số sai, chọn bỏ qua sai kiểu, đơn không nhập số được: từ chối, đơn đứng yên', tu_choi(xau) and anh(t) == truoc, xau)
    xau = [lam(shop='78', ma='501005', phone='0915000002'), lam(shop='77', ma='la', phone='0915000002'), lam(bo_qua=True), lam(shop='77', ma='501004', bo_qua=True)]
    ok('sai cửa hàng, mã lạ, đơn đã vào CRM: báo đã xử lý, không đổi gì', tu_choi(xau, (409,)) and anh(t) == truoc, xau)
    st, d = lam(**che, phone='+84 915 000 002')
    ok('nhập số thật: đơn vào đúng khách, đúng tiền, hết nằm chờ', st == 200 and co(1005) == [('0915000002', 120000, 'Đang giao')] and t.sql("SELECT COUNT(*) FROM customers WHERE phone='0915000002'")[0][0] == 1 and [r['ma_ngoai'] for r in xem()['ds']] == ['501999'], (d, co(1005)))
    ok('nhập số lần nữa: báo đã xử lý, không sinh đơn hai', lam(**che, phone='0915000002')[0] == 409 and len(co(1005)) == 1)
    ok('bỏ qua: hết trong danh sách, không thành đơn', lam(**hong, bo_qua=True) == (200, {'ok': True}) and xem()['tong'] == 0 and ql.get(G)[1]['so_can'] == 0 and not co(1999))
    gia.don[6].update(status=1, bill_phone_number='0915000007', updated_at=utc())
    lay()
    ok('đơn đã bỏ qua mà POS Cake sửa lại: vẫn không vào', not co(1999) and xem()['tong'] == 0)


def nghi_trung(t, cu):
    ok, ql = t.ok, t.ql
    xem = lambda **q: ql.get(G + '/trung', **q)[1]  # noqa: E731
    lam = lambda **b: ql.post(G + '/trung', **b)  # noqa: E731
    con = lambda i: t.sql('SELECT total,status FROM orders WHERE id=?', i)  # noqa: E731
    x = {r['cu_id']: r for r in xem()['ds']}
    r = x.get(cu[0], {})
    ok('nghi trùng: đủ ba cặp, hai bên đúng số', set(x) == set(cu) and (r['cu_total'], r['cu_hang'], r['cu_status'], r['total'], r['status'], r['phone'], r['ma_ngoai']) == (900000, 'Món cũ', 'Giao thành công', 220000, 'Giao thành công', '0988000000', '1001') and {'receiver', 'created', 'cu_created', 'hang', 'customer_id'} <= set(r), x)
    ok('nghi trùng: phân trang', {xem(moi_trang=1, trang=i)['ds'][0]['cu_id'] for i in (1, 2, 3)} == set(cu) and xem(moi_trang=2)['tong'] == 3 and xem(moi_trang=2, trang=8)['trang'] == 2)
    truoc, a, b, c = anh(t), x[cu[0]]['id'], x[cu[1]]['id'], x[cu[2]]['id']
    xau = [lam(id=a, cu_id=cu[0], gop=v) for v in (None, 'true', 1, 0)] + [lam(cu_id=cu[0], gop=True), lam(id=a, gop=False), lam(id='x', cu_id=cu[0], gop=True), lam(id=[a], cu_id=cu[0], gop=True), lam(id=-1, cu_id=cu[0], gop=True)]
    ok('chưa chọn rõ, thiếu mã, sai kiểu: từ chối', tu_choi(xau), xau)
    xau = [lam(id=a, cu_id=cu[1], gop=v) for v in (True, False)] + [lam(id=cu[0], cu_id=a, gop=True), lam(id=999999, cu_id=cu[0], gop=True)]
    ok('ghép sai cặp, đảo ngược, đơn không có: từ chối, không đơn nào đổi', tu_choi(xau, (409,)) and anh(t) == truoc, xau)
    n = t.sql('SELECT COUNT(*) FROM orders')[0][0]
    ok('gộp một cặp: mất đúng đơn mới, đơn cũ giữ tiền, cặp khác không đụng', lam(id=a, cu_id=cu[0], gop=True) == (200, {'ok': True}) and not con(a) and con(cu[0]) == [(900000, 'Giao thành công')] and t.sql('SELECT COUNT(*) FROM orders')[0][0] == n - 1 and {r['cu_id'] for r in xem()['ds']} == set(cu[1:]))
    ok('giữ cả hai: hai đơn còn nguyên, hết hỏi', lam(id=b, cu_id=cu[1], gop=False)[0] == 200 and con(b) and con(cu[1]) and [r['id'] for r in xem()['ds']] == [c] and ql.get(G)[1]['so_trung'] == 1)
    ok('bấm lại lần hai: báo đã xử lý', lam(id=b, cu_id=cu[1], gop=False)[0] == 409 and lam(id=b, cu_id=cu[1], gop=True)[0] == 409 and bool(con(b)))


def khoa_hong_va_xoa(t, gia, khoa_dang):
    ok, ql, giu = t.ok, t.ql, gia.tra
    gia.tra = lambda p, q: (401, {'success': False, 'message': f'api_key={KHOA}'}, {})
    n = t.sql('SELECT MAX(id) FROM nguon_chay')[0][0]
    ql.post(G + '/ngay')
    cho_luot(t, n)
    dung = ql.get(G)[1]['dung']
    kq = [ql.post(G + '/kiem'), ql.post(G + '/xem', shop='77', ngay=1)]
    ok('POS Cake từ chối khóa: màn báo dừng, kiểm tra và xem trước đều có lời', dung and tu_choi(kq), (dung, kq))
    gia.tra = giu
    khoa_cu = khoa_dang()
    xau = [ql.post(G + '/khoa', khoa=k) for k in (12345678901234567890, ['a' * 20], {'khoa_moi': 'a' * 20}, True, None)]
    ok('khóa sai kiểu: từ chối, không đè khóa đang chạy', khoa_cu and tu_choi(xau) and khoa_dang() == khoa_cu, [r[0] for r in xau])
    ok('khóa đúng kiểu mà POS Cake không nhận: báo rõ, khóa đang chạy còn nguyên', ql.post(G + '/khoa', khoa=KHOA_2)[0] == 400 and khoa_dang() == khoa_cu)
    gia.tra = lambda p, q: giu(p, {**q, 'api_key': KHOA} if q.get('api_key') == KHOA_2 else q)  # từ đây POS Cake nhận cả khóa thứ hai: khóa mới được hỏi thử trước khi lưu
    ok('lưu khóa khác: hết báo dừng, vẫn đang bật, màn chỉ thấy 4 ký tự cuối', ql.post(G + '/khoa', khoa=KHOA_2)[0] == 200 and khoa_dang() == KHOA_2 and (lambda d: (d['dung'], d['bat'], d['khoa']))(ql.get(G)[1]) == ('', True, 'QQQQ'), ql.get(G)[1]['dung'])
    so = anh(t)
    ok('xóa khóa: tắt kết nối, đơn và phần đã khớp còn nguyên', ql.post(G + '/xoa_khoa') == (200, {'ok': True}) and khoa_dang() == '' and (lambda d: (d['bat'], d['khoa'], d['shop']))(ql.get(G)[1]) == (False, '', '77') and anh(t) == so)
    n = len(gia.goi)
    kq = [ql.post(G + '/' + p, shop='77', ngay=1) for p in ('kiem', 'xem', 'bat', 'ngay')]
    ok('xóa rồi thì không việc nào còn gọi POS Cake', tu_choi(kq) and len(gia.goi) == n, kq)
    ok('xóa lần nữa không hỏng gì', ql.post(G + '/xoa_khoa')[0] == 200)
    ok('nhật ký ghi lúc lưu, lúc xóa', {('Kết nối POS Cake', 'Lưu khóa API'), ('Kết nối POS Cake', 'Xóa khóa API, tắt kết nối')} <= set(t.sql('SELECT viec,chi_tiet FROM nhat_ky')))


def sheet(t, g, ra):
    ok, ql = t.ok, t.ql
    tep = os.path.join(os.path.dirname(t.db_path), 'ket-noi-sheet.json')
    kn = lambda: json.load(open(tep, encoding='utf-8')).get('khach') or {} if os.path.exists(tep) else {}  # noqa: E731
    p = lambda viec, m=ql, loai='khach', **b: m.post('nhap_sheet/' + viec, loai=loai, **b)  # noqa: E731
    tt = lambda: ql.get('nhap_sheet', loai='khach')[1]  # noqa: E731
    ok('chưa nối Sheet: không đặt lịch được, không tạo kết nối rỗng', tu_choi([p('lich', bat='gio')]) and not kn() and tt()['da_noi'] is False)
    ma = p('ma')[1]['ma']
    g.khoa = ma.split("KHOA = '")[1].split("'")[0]
    ra.pop()  # câu trả lời của đoạn mã thì phải có khóa, mọi câu khác thì không được
    ok('nối Sheet', p('nap', link=APPS, tuy=dict(chia_deu=[t.id1], moi_ngay=0, source='Zalo'), bat='gio')[0] == 200 and kn()['khoa'] == g.khoa)
    qid, (tn, tn_id) = ql.get('me')[1]['user']['id'], nguoi_moi(t, 'chiakhach', ['khach', 'xem_het', 'ghi', 'khach_nhap', 'khach_giao'])
    ra.extend(nghe(tn))
    st, d = p('lich', bat='ngay')
    ok('đổi lịch: trả trạng thái mới, đọc lại đúng, giữ nguyên link và khóa', st == 200 and d['bat'] == tt()['bat'] == kn()['bat'] == 'ngay' and d['da_noi'] and d['ten'] == 'Sheet kín' and (kn()['link'], kn()['khoa'], kn()['nguoi']) == (APPS, g.khoa, qid), d)
    ok('đủ các mục mà màn hình đọc', set(d) == {'da_noi', 'kieu', 'ten', 'bat', 'kiem_luc', 'doi_luc', 'loi', 'muc'} and d['kieu'] == 'rieng', d)
    truoc = kn()
    xau = [p('lich', bat=b) for b in ('phut', 'Gio', 5, ['gio'], {'a': 1})] + [p('lich', loai=k, bat='gio') for k in ('', 'la', None, ['khach'])] + [p('ngat', loai=k) for k in ('', 'la', None, 'khach; DROP')]
    ok('lịch lạ, nơi nạp lạ: từ chối, kết nối giữ nguyên', tu_choi(xau) and kn() == truoc, xau)
    kq = [p('lich', t.s1, bat=''), p('ngat', t.s1), p('lich', t.s1, bat='phut')]
    ok('sale nhập được khách nhưng không đổi lịch, không ngắt được', tu_choi(kq, (403,)) and kn() == truoc and p('ngat', t.la)[0] == 401, kq)
    ok('gửi thiếu lịch: từ chối, không tự tắt lịch đang chạy', tu_choi([p('lich'), p('lich', bat=None)]) and kn() == truoc)
    ok('người khác có quyền đổi lịch thì lượt tự lấy đứng tên người đó', p('lich', tn, bat='gio')[0] == 200 and kn()['nguoi'] == tn_id and tt()['bat'] == 'gio')
    # Tắt lịch thì vòng nền phải thôi, dù đã quá giờ
    p('lich', bat='')
    k = json.load(open(tep, encoding='utf-8'))
    k['khach']['kiem_luc'] = (dt.datetime.now() - dt.timedelta(days=3)).isoformat(timespec='seconds')
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump(k, f, ensure_ascii=False)
    n = len(g.nhan)
    time.sleep(4.5)  # vòng nền của máy thử xem lại mỗi 2 giây
    ok('tắt lịch: không tự lấy nữa, kết nối vẫn còn', len(g.nhan) == n and tt()['bat'] == '' and tt()['da_noi'])
    p('lich', bat='gio')
    het = time.monotonic() + 12
    while len(g.nhan) == n and time.monotonic() < het:
        time.sleep(.1)
    ok('mở lịch lại: tự lấy ngay vì đã quá giờ', len(g.nhan) > n)
    khoa, so = g.khoa, t.sql('SELECT COUNT(*) FROM customers')[0][0]
    st, d = p('ngat')
    ok('ngắt: trả trạng thái trống, tệp kết nối không còn link, khóa', st == 200 and d == tt() == {'da_noi': False, 'kieu': '', 'ten': '', 'bat': '', 'kiem_luc': '', 'doi_luc': '', 'loi': '', 'muc': []} and kn() == {}, d)
    ok('ngắt không xóa khách đã nạp; nạp lại phải dán link', t.sql('SELECT COUNT(*) FROM customers')[0][0] == so > 0 and tu_choi([p('nap'), p('lich', bat='gio')]))
    ok('ngắt lần nữa không hỏng gì', p('ngat')[0] == 200)
    nk = t.sql("SELECT viec,chi_tiet,user_id FROM nhat_ky WHERE viec LIKE '%Google Sheet%'")
    ok('nhật ký ghi ai đổi lịch, ai ngắt', ('Đổi lịch tự lấy Google Sheet', 'Mỗi giờ', tn_id) in nk and any(r[0] == 'Ngắt Google Sheet' and r[2] == qid for r in nk), nk)
    lo = b'\n'.join(ra).decode('utf-8', 'replace') + str(nk)
    ok('link và khóa Sheet không trả ra, không vào nhật ký', not any(k in lo for k in (khoa, ID, 'b' * 40, LINK)))
