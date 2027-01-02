"""Kho, lãi, đơn: Tồn kho và Gợi ý nhập cùng số ngày còn bán, Phân tích nhắc đơn thiếu phí hãng như Lãi thật, danh sách đơn không hỏi kho từng dòng."""
import contextlib
import json
import sqlite3

from kiem.pancake import Gia, noi
from kiem.pos_kho import bt

from .lai_that import KY, _don, ng


def kiem(t):
    _thieu_phi(t)
    _hoi_mot_lan(t)
    _nho(t)
    _ngay_con(t)


@contextlib.contextmanager
def _mo(t, doc=False):
    from crm import core
    db = sqlite3.connect(t.db_path, timeout=10, factory=core.KetNoiDoc if doc else sqlite3.Connection)
    db.row_factory = sqlite3.Row
    try:
        yield db
    finally:
        db.close()


def _dem_cau(db, viec):
    cau = []
    db.set_trace_callback(lambda s: cau.append(s))
    try:
        kq = viec()
    finally:
        db.set_trace_callback(None)
    return len(cau), kq


def _thieu_phi(t):
    """Đơn đã có kết quả mà chưa có phí hãng: Phân tích nói rõ bao nhiêu đơn, đúng bằng số ở Lãi thật, không đổi con số lãi."""
    kh = t.khach()
    t.sql("UPDATE san_pham SET gia_von=60000 WHERE ma='goi'")
    xem = lambda so=('lai',), **k: t.ql.get('bao_cao/tuy_chinh', **KY, ch=json.dumps(dict(dong='trang_thai', so=list(so), **k)))[1]
    _don(t, kh, 500000, 25000)
    d = xem()
    t.ok('đủ phí thì không nhắc', d['tong']['lai'] == 415000 and not [c for c in d['luu_y'] if 'phí' in c] and d.get('thieu_phi') == 0, (d['tong'], d['luu_y'], d.get('thieu_phi')))
    _don(t, kh, 320000, 0)
    _don(t, kh, 320000, None)
    _don(t, kh, 260000, 0, tt='Hoàn hàng')
    _don(t, kh, 50000, 0, loai='Đổi')
    _don(t, kh, 800000, 0, tt='Đang giao')   # chưa có kết quả thì chưa gọi là thiếu
    _don(t, kh, 700000, None, tt='Hủy đơn')
    d, k = xem(), t.ql.get('lai/don', **KY)[1]['thieu']['khoan']
    so = k['phi_giao'] + k['phi_hoan']
    t.ok('số đơn thiếu phí bằng Lãi thật', so == 4 == d.get('thieu_phi'), (k, d.get('thieu_phi')))
    nhac = [c for c in d['luu_y'] if 'phí trả hãng' in c]
    t.ok('có câu nhắc kèm số đơn', len(nhac) == 1 and nhac[0].startswith('4 đơn'), d['luu_y'])
    t.ok('lãi giữ nguyên cách tính', d['tong']['lai'] == 1990000 - 25000 - 5 * 60000, d['tong'])
    t.ok('không chọn cột lãi thì không nhắc', not [c for c in xem(('tien',))['luu_y'] if 'phí trả hãng' in c])
    t.ok('lọc riêng đơn hoàn thì đếm theo bộ lọc', xem(loc={'trang_thai': ['Hoàn hàng']}).get('thieu_phi') == 1)
    t.sql('DELETE FROM don_dong')
    t.sql('DELETE FROM don_pos')
    t.sql('DELETE FROM orders')


def _hoi_mot_lan(t):
    """Trang danh sách dài bao nhiêu đơn thì cũng chừng đó câu hỏi kho, kết quả như hỏi từng đơn."""
    from crm import cuu_don, don_pos
    ds = []
    for i in range(6):
        kh = t.khach()
        o = _don(t, kh, 100000, 0, tt='Chờ giao')
        ds.append(dict(id=o, customer_id=kh, status='Chờ giao', note='', hang='x', total=100000, hut_ly_do='', hut_luc=ng(-1) + 'T10:00:00', loi_giao='', xung_ho='', name='Thử', cua_hang=''))
    sdt = [r[0] for r in t.sql(f"SELECT phone FROM customers WHERE id IN({','.join(str(d['customer_id']) for d in ds)}) ORDER BY id")]
    for p, nhan, hoan, canh in ((sdt[0], 1, 3, 0), (sdt[1], 9, 1, 0), (sdt[2], 0, 0, 1), (sdt[5], 0, 0, 0)):
        t.sql('INSERT INTO pos_sdt(sdt,nhan,hoan,canh_bao) VALUES(?,?,?,?)', p, nhan, hoan, canh)
    for i in (3, 3, 5):   # POS Cake chưa biết thì theo đơn trong CRM
        _don(t, ds[i]['customer_id'], 100000, 0, tt='Hoàn hàng')
    for i, tt, luc in ((0, 'khong_nghe', 'T09:00:00'), (1, 'khong_nghe', 'T11:00:00'), (1, 'hen_lai', 'T12:00:00'), (2, 'hen_lai', 'T11:00:00'), (2, 'chua', 'T12:00:00')):
        t.sql("INSERT INTO don_goi(order_id,user_id,tt,ghi,luc) VALUES(?,?,?,'',?)", ds[i]['id'], t.id1, tt, ng(-1) + luc)
    co, goc = don_pos.co, [dict(d) for d in ds]
    don_pos.co = lambda: True
    try:
        with _mo(t) as db:
            dung = {d['id']: r for d, p in zip(goc, sdt) if (r := don_pos.nhan_hoan(db, p, d['customer_id'])) and r['canh_bao']}
            mot = _dem_cau(db, lambda: don_pos.kem(db, [dict(goc[0])]))[0]
            sau = _dem_cau(db, lambda: don_pos.kem(db, ds))[0]
            t.ok('tỷ lệ hoàn: 6 đơn không hỏi kho nhiều hơn 1 đơn', sau == mot, (mot, sau))
            kq = {d['id']: d['so_hoan'] for d in ds if 'so_hoan' in d}
            t.ok('tỷ lệ hoàn: kết quả y như hỏi từng số', kq == dung and len(kq) == 4, (kq, dung))
            mot = _dem_cau(db, lambda: cuu_don.them(db, [dict(goc[0])]))[0]
            sau, kq = _dem_cau(db, lambda: cuu_don.them(db, [dict(d) for d in goc]))
            t.ok('cứu đơn: 6 đơn không hỏi kho nhiều hơn 1 đơn', sau == mot, (mot, sau))
            goi = [r['goi'] and (r['goi']['tt'], r['goi']['luc'][11:16], r['goi']['ai']) for r in kq]
            ten = t.sql('SELECT name FROM users WHERE id=?', t.id1)[0][0]
            t.ok('cứu đơn: lần gọi mới nhất sau lúc hụt', goi == [None, ('hen_lai', '12:00', ten), None, None, None, None], goi)
    finally:
        don_pos.co = co


def _nho(t):
    """Bốn báo cáo nặng và danh sách đơn dễ hoàn nhớ kết quả: mở lại không tính lại, dữ liệu đổi là tính lại ngay, người khác không thấy số của nhau."""
    from crm import core, don_chan
    import server  # noqa: F401  nạp mọi API
    can = ('/api/bao_cao/hoi_thoai', '/api/cham_lai', '/api/bao_cao/nhan_su', '/api/bao_cao/tuy_chinh/de_xuat')
    t.ok('các báo cáo nặng đều bật nhớ kết quả', all(p in core.NHO_CA for p in can), [p for p in can if p not in core.NHO_CA])
    k = t.khach()
    for d, lay in (('bao_cao/hoi_thoai', lambda r: sum(n['lan'] for n in r['theo_ngay'])), ('bao_cao/nhan_su', lambda r: sum(n['lien_he'] for n in r['ds']))):
        a = [t.ql.get(d, **KY)[1] for _ in range(2)]
        t.ghi(k, 'Đã nói chuyện')
        b = t.ql.get(d, **KY)[1]
        t.ok(f'{d}: mở lại y như trước, ghi thêm một cuộc thì đổi ngay', a[0] == a[1] and lay(b) == lay(a[0]) + 1, (lay(a[0]), lay(b)))
    t.ghi(t.khach(t.s2), 'Đã nói chuyện', t.s2)
    lan = lambda m: sum(n['lan'] for n in m.get('bao_cao/hoi_thoai', **KY)[1].get('theo_ngay', []))  # noqa: E731
    het, mot, hai = lan(t.ql), lan(t.s1), lan(t.s2)
    t.ok('quản lý vừa xem cả đội, sale mở sau vẫn chỉ thấy số của mình', (het, mot, hai) == (3, 2, 1), (het, mot, hai))
    t.ok('sale không mở được báo cáo nhân sự cả đội, chưa đăng nhập thì bị chặn', not t.s1.get('bao_cao/nhan_su', **KY)[1].get('ds') and [t.la.get(p[5:], **KY)[0] for p in can] == [401] * 4)

    dem, goc = [], don_chan.tinh
    don_chan.tinh = lambda *a: dem.append(1) or goc(*a)
    try:
        with _mo(t, True) as db:
            a, b = (don_chan.danh_sach(db, moi=2) for _ in range(2))
            t.ok('đơn dễ hoàn: mở lại không chấm điểm lại', a == b and len(dem) == 1, len(dem))
            c = don_chan.danh_sach(db, moi=2, trang=2)
            t.ok('sang trang cũng không chấm lại, đúng trang', len(dem) == 1 and c['tong'] == a['tong'], (len(dem), c['tong'], a['tong']))
            don_chan.danh_sach(db, owner=t.id2)
            t.ok('người khác thì tính riêng', len(dem) == 2, len(dem))
            t.sql("UPDATE orders SET address='' WHERE id=(SELECT MAX(id) FROM orders WHERE status='Chờ giao')")
            don_chan.danh_sach(db, moi=2)
            t.ok('đơn đổi thì chấm lại', len(dem) == 3, len(dem))
    finally:
        don_chan.tinh = goc


def _ngay_con(t):
    """Món từng hết hàng: bán 2 món mỗi ngày trong 7 ngày có hàng, 7 ngày hết, nay còn 14 món. Hai màn cùng nói còn 7 ngày."""
    H, gia = 'kho-hn', Gia()
    hang = [bt('A1', 'A1-T', '', '', {H: 14}), bt('B1', 'B1-T', '', '', {H: 30}), bt('C1', 'C1-T', '', '', {H: 8}), bt('D1', 'D1-T', '', '', {H: 5}), bt('E1', 'E1-DM', 'đỏ', 'M', {H: 20}), bt('E1', 'E1-DL', 'đỏ', 'L', {H: 10}),
            bt('F1', 'F1-DM', 'đỏ', 'M', {H: 14}), bt('F1', 'F1-DL', 'đỏ', 'L', {H: 100}), bt('G1', 'G1-DM', 'đỏ', 'M', {H: 14}), bt('G1', 'G1-DL', 'đỏ', 'L', {H: 0})]
    gia.them['/products/variations'] = lambda q: {'success': True, 'data': hang, 'total_pages': 1, 'total_entries': len(hang)}
    gia.them['/warehouses'] = lambda q: {'success': True, 'data': [{'id': H, 'name': 'Kho thử'}]}
    noi(t, gia)
    kh = t.khach()
    # mã: (màu, size, món mỗi ngày có hàng, các ngày có hàng tính lùi từ hôm qua)
    ban = {'A1-T': ('A1', '', '', 2, range(8, 15)), 'B1-T': ('B1', '', '', 3, range(1, 15)), 'C1-T': ('C1', '', '', 4, range(1, 3)), 'D1-T': ('D1', '', '', 0, range(1, 15)),
           'E1-DM': ('E1', 'Đỏ', 'M', 2, range(1, 8)), 'E1-DL': ('E1', 'Đỏ', 'L', 1, range(1, 15)),
           'F1-DM': ('F1', 'Đỏ', 'M', 1, range(1, 15)), 'F1-DL': ('F1', 'Đỏ', 'L', 10, range(1, 3)), 'G1-DM': ('G1', 'Đỏ', 'M', 1, range(1, 15)), 'G1-DL': ('G1', 'Đỏ', 'L', 10, range(13, 15))}
    t.sql('DELETE FROM pos_ton_ngay')
    t.sql('DELETE FROM pos_ton_luot')
    for i in range(1, 15):
        t.sql('INSERT INTO pos_ton_luot(ngay,so) VALUES(?,144)', ng(-i))
        for v, (ma, mau, size, sl, co) in ban.items():
            t.sql('INSERT INTO pos_ton_ngay(ngay,bt,co) VALUES(?,?,?)', ng(-i), 'v-' + v, int(i in co))
            if i in co and sl:
                t.sql("INSERT INTO orders(customer_id,subtotal,total,receiver,phone,address,pay,eta,created,status,hang) VALUES(?,1,1,'x','0900000001','x','COD','',?,'Giao thành công','x')", kh, ng(-i) + 'T09:00:00')
                t.sql('INSERT INTO don_dong(order_id,ma,mau_sac,size,so_luong) SELECT MAX(id),?,?,?,? FROM orders', ma, mau, size, sl)
    ton = {s['ma']: s for s in t.ql.get('pos/kho', moi_trang=100)[1]['ds']}
    goi_y = {m['ma']: m for m in t.ql.get('nhap_hang', moi_trang=100)[1]['ds']}
    t.ok('ví dụ trong phiếu: hai màn cùng ghi 7 ngày', (ton['A1']['ngay'], goi_y['A1']['ngay']) == (7, 7), (ton['A1']['ngay'], goi_y['A1']['ngay']))
    t.ok('hỏi riêng một mã cũng ra 7 ngày', t.ql.get('pos/kho/ton', ma='A1')[1]['ngay'] == 7)
    t.ok('món luôn còn hàng không đổi', (ton['B1']['ngay'], goi_y['B1']['ngay']) == (10, 10), (ton['B1']['ngay'], goi_y['B1']['ngay']))
    t.ok('mới có hàng hai ngày: cả hai màn chưa có số', (ton['C1']['ngay'], goi_y['C1']['ngay']) == (None, None), (ton['C1']['ngay'], goi_y['C1']['ngay']))
    t.ok('mã nhiều size: mức bán bằng tổng mức bán từng size ở Gợi ý nhập', goi_y['E1']['tb'] == 3 and ton['E1']['ngay'] == 10, (goi_y['E1']['tb'], ton['E1']['ngay']))
    t.ok('một size còn 100 món mà mới có hàng hai ngày: cả mã chưa có số ở hai màn, không ghi 114 ngày', (ton['F1']['ngay'], goi_y['F1']['ngay'], goi_y['F1']['tb']) == (None, None, None), (ton['F1']['ngay'], goi_y['F1']))
    t.ok('mở mã ra vẫn thấy size nào có số, size nào chưa', {b['size']: b['ngay'] for b in goi_y['F1']['bt']} == {'M': 14, 'L': None}, goi_y['F1']['bt'])
    t.ok('size chưa đủ ngày nhưng đã hết hàng thì không kéo dài số của mã', (ton['G1']['ngay'], goi_y['G1']['ngay']) == (14, 14), (ton['G1']['ngay'], goi_y['G1']))
    t.ok('hỏi riêng mã chưa đủ dữ liệu cũng chưa có số', t.ql.get('pos/kho/ton', ma='F1')[1]['ngay'] is None)
    khong = {s['ma'] for s in t.ql.get('pos/kho', con='khong', moi_trang=100)[1]['ds']}
    t.ok('không bán được là món có hàng mà không ai mua, không gồm món chưa đủ ngày', 'D1' in khong and 'C1' not in khong, khong)
    cham = {r['ma'] for r in t.ql.get('lai/cham', moi_trang=100)[1]['ds']}
    t.ok('Hàng chậm bán cùng cách tính', 'D1' in cham and not cham & {'A1', 'C1'}, cham)
