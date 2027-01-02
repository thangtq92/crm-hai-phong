"""Phân tích khớp các màn khác: đơn chờ xác nhận không thành đơn hoàn, một chiến dịch một dòng, tỉnh cũ gộp tỉnh mới, giá vốn 0 là chưa khai ở mọi màn có lãi."""
import json
import os

from crm import ban_do

from .pancake import G, KHOA, Gia, cho_luot, don_gia, du_an_thu, mo_may
from .pos_ban import ng

P = 'bao_cao/tuy_chinh'
QC = '\x01'
MOT = 220000  # mỗi đơn thử: 2 món 100.000, giảm 10.000, phí giao 30.000
LAI = ['von', 'lai', 'tl_lai', 'tran_qc']


def _mo(t, gia):
    """Như pancake.noi, thêm cho_rieng để đơn chờ xác nhận được đếm riêng như dự án thật."""
    moi = du_an_thu(t)
    tep = os.path.join(moi, 'du_an.json')
    with open(tep, encoding='utf-8') as f:
        kb = json.load(f)
    kb['ket_noi']['pancake']['cho_rieng'] = True
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump(kb, f)
    mo_may(t, gia.goc, moi)
    t.ql.post(G + '/khoa', khoa=KHOA)
    n = t.sql('SELECT COALESCE(MAX(id),0) FROM nguon_chay')[0][0]
    t.ok('bật kết nối', t.ql.post(G + '/bat', shop='77', ngay=30)[0] == 200)
    t.ok('lượt đầu xong', cho_luot(t, n)[5] == '')


def _cho_xac_nhan(t, xem, don, ky):
    ok, ql = t.ok, t.ql
    d = xem('nguon', ['tao', 'so_don', 'tien', 'hoan', 'tl_hoan', 'huy', 'cho', 'dang'])['tong']
    ok('đơn chờ xác nhận không thành đơn hoàn', (d['hoan'], d['tl_hoan']) == (1, 14.3), d)
    ok('đơn lên bằng đơn tính cộng hủy cộng hoàn', d['tao'] == d['so_don'] + d['huy'] + d['hoan'] == 7, d)
    b = ql.get('dashboard', **ky)[1]['nay']['tong']
    ok('số đơn, doanh số bằng Dashboard', (d['so_don'], d['tien']) == (b['so_don'], b['doanh_thu']) == (6, 6 * MOT), (d, b))
    r = xem('trang_thai', ['tao'])
    ok('không dòng nào của riêng đơn chờ xác nhận', {i['k'] for i in r['dong']} == {'Giao thành công', 'Hoàn hàng'}, r['dong'])
    ok('danh sách mở ra bằng số trên báo cáo', don({})['tong'] == 7, don({})['tong'])
    t.sql("UPDATE orders SET created=? WHERE id IN(SELECT order_id FROM don_pos WHERE tt_goc IN(0,17))", ng(-4) + 'T08:00:00')
    v = [i for i in ql.get(P + '/de_xuat', **ky)[1]['ds'] if i.get('treo') == 'cho']
    ok('đơn chờ xác nhận để lâu vẫn được nhắc, mở ra đủ đơn', len(v) == 1 and v[0]['tieu'].startswith('2 đơn') and ql.get(P + '/don', **ky, treo='cho', ch=json.dumps(dict(dong='ngay', so=['tao'])))[1]['tong'] == 2, v)


def _chien_dich(t, xem, don):
    ok = t.ok
    r = xem('camp', ['tien', 'so_don'])
    ten = [i['ten'] for i in r['dong']]
    d = next(i for i in r['dong'] if i['ten'] == 'Camp Đông')
    ok('một chiến dịch một dòng dù đơn ghi mã, tên hay ID quảng cáo', ten.count('Camp Đông') == 1 and (d['so']['so_don'], d['so']['tien']) == (4, 4 * MOT), r['dong'])
    ok('chiến dịch chưa biết thì giữ nguyên chữ', 'la-lam' in ten, ten)
    ok('gộp dòng mà tổng không đổi', sum(i['so']['tien'] for i in r['dong']) == r['tong']['tien'] == 6 * MOT, r['tong'])
    ok('mở một chiến dịch ra đủ đơn của dòng đó', don({'camp': [d['k']]})['tong'] == 4)
    ok('báo cáo đã lưu lọc theo ID, tên cũ vẫn ra chiến dịch đó', all(xem('ngay', ['so_don'], loc={'camp': [k]})['tong']['so_don'] == 4 for k in (QC + '90001', 'Camp Đông', '12001')))


def _tinh(t, xem, don):
    ok = t.ok
    r = xem('tinh', ['so_don'])
    so = {i['ten']: i['so']['so_don'] for i in r['dong']}
    ok('tỉnh cũ gộp vào tỉnh mới, chữ không đọc được giữ nguyên', so == {'Đà Nẵng': 4, 'Huế': 1, 'Xứ lạ': 1}, so)
    ok('mở một tỉnh ra đủ đơn, lọc theo tên tỉnh cũ cũng vậy', don({'tinh': ['Đà Nẵng']})['tong'] == don({'tinh': ['Tỉnh Quảng Nam']})['tong'] == next(i['n'] for i in r['dong'] if i['ten'] == 'Đà Nẵng'))
    ok('nói rõ đã gộp tỉnh', any('34 tỉnh mới' in c for c in r['luu_y']), r['luu_y'])
    ok('tên 34 tỉnh đọc lại ra đúng nó', all(ban_do.TEN_TINH[ban_do.tinh_cua(c)] == c for c in ban_do.TEN_TINH if ban_do.tinh_cua(c) != ban_do.CHUA_RO) and all(ban_do.tinh_cua(c) != ban_do.CHUA_RO for c in ban_do.TEN_TINH))


def _gia_von(t, xem, ky):
    ok, ql = t.ok, t.ql
    lai_kv = lambda: ql.get('bao_cao/khach_vang', **ky)[1]['nay']['lai_khach']  # noqa: E731
    mot = lambda: ql.get('bao_cao/mot_ma', ma='goi', **ky)[1]['lai']  # noqa: E731
    for von in (0, None):
        t.sql("UPDATE san_pham SET gia_von=? WHERE ma='goi'", von)
        r = xem('ngay', LAI)
        ok(f'giá vốn {von}: Phân tích không ra lãi, nói thiếu', [r['tong'][k] for k in LAI] == [None] * 4 and r['thieu_von'] == 12 and any('12 món chưa có giá vốn' in c for c in r['luu_y']), r['tong'])
        ok(f'giá vốn {von}: dòng không có đơn nào thì vẫn là 0', all(i['so']['lai'] == 0 for i in r['dong'] if not i['n']) and all(i['so']['lai'] is None for i in r['dong'] if i['thieu']), r['dong'][:2])
        d = ql.get('lai/don', **ky)[1]
        ok(f'giá vốn {von}: Lãi thật cũng không ra lãi đơn đã giao', d['du']['so'] == d['du']['hoan'] and d['thieu']['khoan']['gia_von'] == 6, d['du'])
        ok(f'giá vốn {von}: Chăm khách, trang một sản phẩm không ra lãi', lai_kv() is None and (mot()['lai'], mot()['von'], mot()['thieu']) == (None, None, 12), (lai_kv(), mot()))
        st, q = ql.get('mkt/hieu_qua', **ky)
        if st == 200:  # dự án có phần quảng cáo riêng thì không có màn này
            g = [q[k] for k in ('tong', 'tong_chua', 'khac') if q[k]['don']]
            ok(f'giá vốn {von}: màn Quảng cáo không ra lợi nhuận, hòa vốn', g and all(i['loi_nhuan'] is None and i['hoa_von'] is None and i['thieu_gia_von'] for i in g), g)
    t.sql("UPDATE san_pham SET gia_von=60000 WHERE ma='goi'")
    r = xem('ngay', LAI)
    dung = 6 * MOT - 12 * 60000 - 7 * 20000  # sáu đơn bán, mỗi đơn 2 món; bảy đơn có phí, kể cả đơn hoàn
    ok('khai giá vốn rồi thì lãi đúng số tính tay, hết lời nhắc', (r['tong']['von'], r['tong']['lai'], r['thieu_von']) == (720000, dung, 0) and not any('giá vốn' in c for c in r['luu_y']), r['tong'])
    ok('lãi bằng màn Lãi thật, khớp Chăm khách', ql.get('lai/don', **ky)[1]['du']['lai'] == dung and lai_kv() == round(dung / 6), (dung, lai_kv()))
    ok('sale không thấy lãi, không thấy số món thiếu giá vốn', (lambda r: not {'von', 'lai'} & set(r['tong']) and r['thieu_von'] == 0)(t.s1.get(P, **ky, ch=json.dumps(dict(dong='ngay', so=['tien', 'von', 'lai'])))[1]))
    ok('chưa đăng nhập thì chặn', t.la.get(P, **ky)[0] == 401)


def _muc_chung(t, ky):
    """Đề xuất "cao hơn mức chung" cần mức chung thật: còn mã thiếu giá vốn thì không được đưa ra."""
    ok, kh = t.ok, t.khach()
    for i in range(80):
        ma, nguon, tien = ('goi', 'Nguồn Tốt', 400000) if i < 40 else ('xa', 'Nguồn Kém', 100000)
        t.sql("INSERT INTO orders(customer_id,user_id,loai,so_luong,hang,subtotal,total,receiver,phone,address,pay,eta,status,created) VALUES(?,?,'Bán',1,'x',?,?,'A','0900000000','x','COD',?,'Giao thành công',?)", kh, t.id1, tien, tien, ng(0), ng(-2) + 'T09:00:00')
        oid = t.sql('SELECT MAX(id) FROM orders')[0][0]
        t.sql('INSERT INTO don_dong(order_id,ma,so_luong,gia) VALUES(?,?,1,?)', oid, ma, tien)
        t.sql("INSERT INTO don_pos(order_id,shop,ma,tt_goc,nguon) VALUES(?,'77',?,3,?)", oid, f'mc-{i}', nguon)
    co = lambda: [i for i in t.ql.get(P + '/de_xuat', **ky)[1]['ds'] if 'cao hơn mức chung' in i['tieu']]  # noqa: E731
    for von in (0, None):
        t.sql("UPDATE san_pham SET gia_von=? WHERE ma='xa'", von)
        ok(f'giá vốn {von}: không so với mức chung tính thiếu', not co(), co())
    t.sql("UPDATE san_pham SET gia_von=50000 WHERE ma='xa'")
    ok('đủ giá vốn thì có so với mức chung', len(co()) == 1 and 'Nguồn Tốt' in co()[0]['tieu'], co())


def kiem(t):
    ok, ql = t.ok, t.ql
    gia = Gia()
    for i, tt in enumerate((3, 3, 3, 3, 3, 3, 5, 0, 17)):  # sáu đã nhận, một hoàn, hai chờ xác nhận
        don_gia(gia, f'091300000{i}', tt, tao=-3 * 1440)
    _mo(t, gia)
    ma = dict(t.sql("SELECT ma_ngoai,id FROM orders WHERE nguon='pancake'"))
    ids = [ma[str(o['id'])] for o in gia.don]
    shop = t.sql('SELECT shop FROM don_pos WHERE order_id=?', ids[0])[0][0]
    t.sql("INSERT OR REPLACE INTO pos_camp(shop,id,ten,qc) VALUES(?,'12001','Camp Đông',?)", shop, json.dumps(['90001', '90002']))
    for i, utm, qc, tinh in zip(ids, ('12001', 'Camp Đông', '', '', 'la-lam', '', '', 'cho-xn', 'cho-xn'), ('90001', '', '90001', '90002', '', '', '', '', ''),
                                ('Đà Nẵng', 'Tỉnh Quảng Nam', 'Thành phố Đà Nẵng', 'Quảng Nam', 'Huế', 'Xứ lạ', 'Đà Nẵng', 'Đà Nẵng', 'Đà Nẵng')):
        t.sql('UPDATE don_pos SET utm_camp=?, quang_cao=?, tinh=?, phi_vc=? WHERE order_id=?', utm, qc, tinh, 0 if utm == 'cho-xn' else 20000, i)
    ky = dict(tu=ng(-6), den=ng(0))

    def xem(dong, so, **k):
        ma, r = ql.get(P, **ky, ch=json.dumps(dict(dong=dong, so=so, **k)))
        ok(f'mở Phân tích theo {dong}', ma == 200, r)
        return r
    don = lambda loc: ql.get(P + '/don', **ky, ch=json.dumps(dict(dong='ngay', so=['tao'], loc=loc)))[1]  # noqa: E731
    _cho_xac_nhan(t, xem, don, ky)
    _chien_dich(t, xem, don)
    # Tỉnh: đơn hoàn cũng ở Đà Nẵng nên số đơn tính là 4, số đơn mở ra là 5
    _tinh(t, xem, don)
    _gia_von(t, xem, ky)
    ten = {c['k']: c['ten'] for c in ql.get(P + '/khai')[1]['chi_so']}
    ok('chỉ số lấy mọi doanh số chia chi không mang tên ROAS', ten.get('roas', 'Tổng doanh số trên chi') == 'Tổng doanh số trên chi', ten)
    r = xem('camp_crm', ['tien'])
    ok('nói rõ đang gán camp theo gì', any('UTM' in c and 'hồ sơ khách' in c for c in r['luu_y']), r['luu_y'])
    goc = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(goc, 'web', 'js', 'mkt-quang-cao.js'), encoding='utf-8') as f:
        js = f.read()
    ok('màn Quảng cáo nói rõ gán camp theo UTM rồi tới hồ sơ khách và chưa trừ phí hãng', 'theo UTM trên đơn POS Cake, đơn không có UTM thì theo nguồn và chiến dịch ghi ở hồ sơ khách' in js and 'chưa trừ phí trả hãng vận chuyển' in js and 'CRM chưa ghi phí' not in js)
    _muc_chung(t, ky)
