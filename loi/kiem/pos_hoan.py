"""Hàng hoàn từ POS Cake: phiếu đổi trả, hoàn trên sàn, màn Hàng hoàn, báo cáo."""
import datetime as dt
import json

from crm import ban_do

from kiem.pancake import KHOA, Gia, don_gia, mon, noi, utc

P, NGAY = 'pos/hoan', 1440


def _phieu(ma, goc, doi=None, tt=0, tao=0, **k):
    """goc, doi: đơn giả của don_gia."""
    tom = lambda o: {'id': o['id'], 'system_id': o['system_id']}
    return {'id': ma, 'display_id': ma + 7000, 'status': tt, 'inserted_at': utc(tao), 'updated_at': utc(), 'bill_full_name': 'Khách phiếu', 'bill_phone_number': '0911000009', 'returned_fee': 25000,
            'order': tom(doi or goc), 'order_to_returned': {**tom(goc), 'returned_reason': 3}, 'status_histories': [{'status': tt, 'inserted_at': utc(tao)}],
            'returned_items': [{'variation_id': 'v-ao', 'returned_quantity': 2, 'variation_info': {'name': 'Áo thử', 'retail_price': 150000, 'fields': [{'name': 'Màu', 'value': 'Đỏ'}, {'name': 'Size', 'value': 'M'}]}}], **k}


def _lich(*moc):
    return [{'status': s, 'updated_at': utc(p)} for s, p in moc]


def _tinh_nhu_ban_do(t, kho):
    """Một tỉnh ghi nhiều kiểu chữ vẫn là một dòng, và bằng số ở Bản đồ giao hàng. Trả lại dữ liệu cũ khi xong."""
    cu = t.sql('SELECT d.order_id, d.tinh, o.address, o.status FROM don_pos d JOIN orders o ON o.id=d.order_id WHERE o.status IN(?,?) ORDER BY o.id', 'Giao thành công', 'Hoàn hàng')
    hoan, xong = ([r[0] for r in cu if r[3] == s] for s in ('Hoàn hàng', 'Giao thành công'))
    for ds, tinh, dia_chi in ((hoan[:3], 'Hồ Chí Minh', '1 Phố Mẫu'), (xong[:3], '', '9 Phố Mẫu, Phường Một, HCM'), (xong[3:4], 'Hải Dương', '1 Phố Mẫu'), (xong[4:5], 'Hải Phòng', '1 Phố Mẫu'), (xong[5:6], '???', '')):
        for i in ds:
            t.sql('UPDATE don_pos SET tinh=? WHERE order_id=?', tinh, i)
            t.sql('UPDATE orders SET address=? WHERE id=?', dia_chi, i)
    t.sql("UPDATE customers SET area='' WHERE id IN(SELECT customer_id FROM orders WHERE id=?)", xong[5])
    d = t.ql.get(P + '/bao_cao', **kho)[1]
    bang = {e['ten']: (e['don'], e['hoan']) for e in d['tinh']}
    t.ok('một tỉnh viết nhiều kiểu chỉ có một dòng, tỉnh cũ gộp vào tỉnh mới, chữ hỏng vào Chưa rõ', (bang.get('TP. Hồ Chí Minh'), bang.get('Hải Phòng'), bang.get('Chưa rõ')) == ((6, 3), (2, 0), (1, 0)), bang)
    t.ok('cộng bảng Tỉnh bằng ô tổng', (sum(n for n, _ in bang.values()), sum(h for _, h in bang.values())) == (d['tong']['don'], d['tong']['hoan']), (bang, d['tong']))
    st, m = t.ql.get('ban_do', tu=d['tu'], den=d['den'])
    m, dem = m['ds'][0], {}
    for i, s in zip(m['cot']['t'], m['cot']['s']):
        if s < 2:
            g = dem.setdefault('Chưa rõ' if i == ban_do.CHUA_RO else ban_do.TEN_TINH[i], [0, 0])
            g[0] += 1
            g[1] += s
    t.ok('bảng Tỉnh bằng Bản đồ giao hàng', st == 200 and {k: tuple(v) for k, v in dem.items()} == bang, (dem, bang))
    for i, tinh, dia_chi, _ in cu:
        t.sql('UPDATE don_pos SET tinh=? WHERE order_id=?', tinh, i)
        t.sql('UPDATE orders SET address=? WHERE id=?', dia_chi, i)


def _bang_dai(t, kho):
    """Bảng quá 300 dòng: vẫn cắt, nhưng báo có bao nhiêu dòng để màn nói ra."""
    oid = t.sql("SELECT o.id FROM don_pos d JOIN orders o ON o.id=d.order_id WHERE o.status='Giao thành công' ORDER BY o.id LIMIT 1")[0][0]
    co = t.ql.get(P + '/bao_cao', **kho)[1]['so_dong']['bien_the']
    t.sql("WITH RECURSIVE i(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM i WHERE n<305) INSERT INTO don_dong(order_id,ma,mau_sac,size) SELECT ?,'AO9','Thử '||n,'M' FROM i", oid)
    d = t.ql.get(P + '/bao_cao', **kho)[1]
    t.ok('bảng dài thì cắt còn 300 dòng và báo đủ số dòng thật', (len(d['bien_the']), d['so_dong']['bien_the']) == (300, co + 305), (len(d['bien_the']), d['so_dong']))
    t.sql("DELETE FROM don_dong WHERE mau_sac LIKE 'Thử %'")


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    gia = Gia()
    hoi = {'phieu': [], 'san': []}
    nv = lambda ten: {'id': 'u-' + ten, 'name': ten}
    gia.nguoi = [{'user': {'id': 'u-sale1', 'name': 'sale1'}}, {'user': {'id': 'u-sale2', 'name': 'sale2'}}]
    ao = lambda mau, size, sl=1, **k: mon('ao', sl, 150000, **k) | {'variation_info': {'name': 'Áo thử', 'display_id': 'AO9', 'product_display_id': 'AO9', 'retail_price': 150000, 'fields': [{'name': 'Màu', 'value': mau}, {'name': 'Size', 'value': size}]}}
    gia.bien_the = [{'id': 'v-ao', 'product_id': 'p-ao', 'retail_price': 150000, 'fields': [{'name': 'Màu', 'value': m}, {'name': 'Size', 'value': s}], 'product': {'name': 'Áo thử', 'display_id': 'AO9'}} for m, s in (('Đỏ', 'M'), ('Xanh', 'L'))]
    # Mười đơn cũ đã xong cách đây 3 ngày: 6 giao được, 4 hoàn
    for i in range(6):
        don_gia(gia, f'091200000{i}', 3, [ao('Đỏ', 'M')], -9 * NGAY, page_id='p1', status_history=_lich((2, -8 * NGAY), (3, -3 * NGAY)), partner={'partner_name': 'GHTK'})
    cu_hoan = [don_gia(gia, f'091300000{i}', 5, [ao('Xanh', 'L')], -9 * NGAY, page_id='p2', status_history=_lich((2, -8 * NGAY), (4, -5 * NGAY), (5, -3 * NGAY)), returned_reason_name='Khách đổi ý' if i else '',
                       partner={'partner_name': 'J&T'}, partner_fee=30000, shipping_address={'full_address': '9 Phố Mẫu, Phường Một, Tỉnh Lào Cai', 'full_name': 'A', 'phone_number': f'091300000{i}', 'province_name': 'Lào Cai'}) for i in range(4)]
    phan = don_gia(gia, '0914000001', 15, [ao('Đỏ', 'M', 3, returned_count=1), mon('goi', 1)], -9 * NGAY, status_history=_lich((3, -4 * NGAY), (15, -3 * NGAY)))
    ma = [_phieu(i, cu_hoan[0], tt=1, tao=-40 * NGAY if i == 1 else -60) for i in range(1, 36)]

    def phieu(q):
        """Như tài liệu: không có total_pages."""
        hoi['phieu'].append(q)
        n, s = int(q['page']), 30
        tu = dt.datetime.fromtimestamp(int(q['start_time']), dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
        ds = [p for p in ma if str(p.get('updated_at')) >= tu]
        return {'success': True, 'data': ds[(n - 1) * s:n * s], 'page_number': n, 'page_size': s, 'total_entries': len(ds)}
    gia.them['/orders_returned'] = phieu
    lay = noi(t, gia, 30)

    def xem(m=ql, **k):
        st, d = m.get(P, **k)
        ok('mở màn ' + str(k), st == 200, d)
        return d

    # ---------- Phiếu trả ----------
    ok('lần đầu đọc lùi đủ số ngày, đủ hai trang dù thiếu total_pages', t.sql('SELECT COUNT(*) FROM pos_phieu_tra')[0][0] == 35 and dt.datetime.now().timestamp() - int(hoi['phieu'][-1]['start_time']) >= 30 * 86400, len(hoi['phieu']))
    r = t.sql("SELECT so,tt,goc_ma,goc_so,doi_ma,ly_do,so_mon,tien,phi,hang,xong<>'' FROM pos_phieu_tra WHERE ma='2'")[0]
    g = cu_hoan[0]
    ok('phiếu: đơn gốc, lý do, món, tiền, phí', r[:9] == ('7002', 1, str(g['system_id']), str(g['id']), '', 'Hàng lỗi', 2, 300000, 25000) and r[10] == 1
       and (lambda h: (h['ten'], h['mau_sac'], h['size'], h['so_luong']))(json.loads(r[9])[0]) == ('Áo thử', 'Đỏ', 'M', 2), r)
    phan_cua = lambda: next(p for p in ql.get('nguon/pancake')[1]['phan'] if p['ten'] == 'Hàng hoàn')
    d = xem(tab='phieu', q=str(g['id']))
    ok('sàn chưa mở được: phiếu và đơn vẫn chạy, màn nói rõ', d['san_loi'] and not d['loi'] and phan_cua()['loi'] == '' and phan_cua()['luc'], (d['san_loi'], phan_cua()))
    ok('tìm phiếu theo mã đơn gốc ở mọi ngày, nối được khách', d['tong'] == 35 and d['ds'][0]['goc_id'] and d['ds'][0]['customer_id'] and len(d['ds']) == 20, d['tong'])

    # ---------- Lần sau: không nhân đôi, sửa đúng chỗ, phiếu thiếu trường ----------
    # Đơn tạo sau lúc bật thì khách được giao cho người bán; đơn cũ thì khách vào kho chung, nhân viên không thấy (như màn Đơn hàng)
    cu = don_gia(gia, '0915000001', 2, [ao('Đỏ', 'M')], 0, page_id='p1', assigning_seller=nv('sale1'), status_history=_lich((2, -3 * NGAY)), partner={'partner_name': 'GHTK', 'extend_code': 'VDCUU1', 'count_of_delivery': 1, 'first_undeliverable_at': utc(-2 * NGAY)})
    cu2 = don_gia(gia, '0915000002', 2, None, 0, page_id='p2', assigning_seller=nv('sale2'), status_history=_lich((2, -3 * NGAY)), partner={'partner_name': 'J&T', 'extend_code': 'VDCUU2', 'count_of_delivery': 3, 'first_undeliverable_at': utc(-1 * NGAY)})
    cu3 = don_gia(gia, '0915000003', 2, None, 0, assigning_seller=nv('sale1'), partner={'extend_code': 'VDCUU3', 'count_of_delivery': 1, 'first_undeliverable_at': utc(-3 * NGAY)})
    don_gia(gia, '0915000004', 2, None, -4 * NGAY, partner={'extend_code': 'VDDI', 'count_of_delivery': 1})
    ve1 = don_gia(gia, '0915000005', 4, None, 0, assigning_seller=nv('sale1'), status_history=_lich((2, -19 * NGAY), (4, -12 * NGAY)))
    don_gia(gia, '0915000006', 4, None, 0, assigning_seller=nv('sale2'), status_history=_lich((4, -2 * NGAY)))
    doi = don_gia(gia, '0915000001', 0, assigning_seller=nv('sale1'))
    ma[1].update(status=4, updated_at=utc())
    ma[2:] = [p | {'updated_at': utc(-3 * NGAY)} for p in ma[2:]]  # bản cũ hơn bản đã lưu
    ma += [_phieu(101, cu, doi), {'id': 102, 'updated_at': utc()}, {'khong_co_ma': 1, 'updated_at': utc()}, _phieu(103, {'id': 1, 'system_id': 1}, returned_items=None, status_histories=None, inserted_at='hôm qua')]
    san = [{'id': 9, 'amount': 120000, 'original_order': str(cu['system_id']), 'order_id': 'SHP-1', 'reason': 'Không đúng cỡ', 'status': 'REQUESTED', 'marketplace_id': '-3', 'marketplace_shop_name': 'Sàn Thử', 'inserted_at': utc(), 'updated_at': utc(),
            'items': [{'name': 'Áo thử', 'amount': 1, 'refund_amount': 120000}]}, {'id': 10, 'updated_at': None}]
    gia.them['/marketplace/reverse_order'] = lambda q: hoi['san'].append(q) or {'success': True, 'data': san, 'total_pages': 1}
    r = lay(quet=True)
    ok('lượt sau chạy xong', r[5] == '' and phan_cua()['loi'] == '', (r, phan_cua()))
    ok('đọc lại không nhân đôi, phiếu thiếu mã bị bỏ, phiếu thiếu trường vẫn vào', t.sql('SELECT COUNT(*),COUNT(DISTINCT ma) FROM pos_phieu_tra')[0] == (38, 38))
    ok('phiếu đổi trạng thái thì cập nhật, bản cũ hơn không đè', t.sql("SELECT tt FROM pos_phieu_tra WHERE ma='2'")[0][0] == 4 and t.sql("SELECT COUNT(*) FROM pos_phieu_tra WHERE cap_nhat<?", utc(-2 * NGAY))[0][0] == 0, t.sql("SELECT ma,cap_nhat FROM pos_phieu_tra WHERE cap_nhat<?", utc(-2 * NGAY)))
    ok('đơn đổi ghi riêng với đơn gốc', t.sql("SELECT goc_ma,doi_ma,doi_so FROM pos_phieu_tra WHERE ma='101'")[0] == (str(cu['system_id']), str(doi['system_id']), str(doi['id'])))
    d = xem(tab='san')
    ok('hoàn trên sàn: hai dòng, nối đúng đơn, hết báo lỗi', d['san_loi'] == '' and d['co_san'] == 1 and t.sql('SELECT COUNT(*) FROM pos_hoan_san')[0][0] == 2 and hoi['san'][0]['type_of_filter_time'] == 'updated_at'
       and [(e['don_san'], e['tien'], bool(e['goc_id']), e['ly_do']) for e in d['ds']] == [('SHP-1', 120000, True, 'Không đúng cỡ')], d)
    truoc = json.dumps([t.sql(f'SELECT * FROM {b} ORDER BY ma') for b in ('pos_phieu_tra', 'pos_hoan_san')])
    lay(quet=True)
    ok('đọc thêm lần nữa: không đổi gì', truoc == json.dumps([t.sql(f'SELECT * FROM {b} ORDER BY ma') for b in ('pos_phieu_tra', 'pos_hoan_san')]))

    # ---------- Màn ----------
    d = xem()
    ma_don = lambda d: [e['ma_ngoai'] for e in d['ds']]
    ok('cần cứu: đủ ba đơn hụt, đơn chưa hụt không vào', set(ma_don(d)) == {str(o['id']) for o in (cu, cu2, cu3)}, ma_don(d))
    thu = lambda d: [e['thu'] for e in d['ds']]
    ok('cứu đơn: chưa đủ mẫu thì tiền thu hộ lớn đứng trước, có tin soạn sẵn', thu(d) == sorted(thu(d), reverse=True) and all(e['tin'].startswith('Chào ') and e['goi'] is None for e in d['ds']), thu(d))
    dau, giua, cuoi = d['ds']
    ok('cứu đơn: ghi kết quả gọi', ql.post('don/goi', id=dau['id'], tt='da_xac_nhan', ghi='giao sau 18 giờ')[0] == 200 and ql.post('don/goi', id=giua['id'], tt='khong_nghe')[0] == 200)
    e = xem()['ds']
    ok('cứu đơn: chưa gọi lên đầu, chưa nghe máy kế, đã hẹn xuống cuối', [r['id'] for r in e] == [cuoi['id'], giua['id'], dau['id']] and e[2]['goi']['ghi'] == 'giao sau 18 giờ', [(r['id'], r['goi']) for r in e])
    t.sql('UPDATE don_goi SET luc=?', '2020-01-01 08:00:00')
    ok('cứu đơn: hụt thêm lần nữa sau lần gọi thì phải gọi lại', [r['id'] for r in xem()['ds']] == [dau['id'], giua['id'], cuoi['id']] and all(r['goi'] is None for r in xem()['ds']))
    cuu = xem(hinh=1)['hinh']['cuu']
    ok('cứu đơn: chưa đơn nào gọi rồi kết thúc thì số cứu bằng 0', len(cuu) == 8 and all(w['don'] == 0 for w in cuu), cuu)
    t.sql("UPDATE don_pos SET loi_giao=(SELECT closed_at FROM orders WHERE id=order_id) WHERE order_id IN(SELECT id FROM orders WHERE status IN('Giao thành công','Hoàn hàng'))")
    t.sql("INSERT INTO don_goi(order_id,tt,luc) SELECT id,'da_xac_nhan',closed_at FROM orders WHERE status IN('Giao thành công','Hoàn hàng')")
    cuu = xem(hinh=1)['hinh']['cuu']
    ok('cứu đơn: đếm đơn gọi rồi giao được, tiền thu về', (sum(w['cuu'] for w in cuu), sum(w['don'] for w in cuu)) == (7, 11) and sum(w['tien'] for w in cuu) > 0, cuu)
    t.sql("INSERT INTO don_goi(order_id,tt,luc) SELECT id,'khach_huy',closed_at FROM orders WHERE status='Giao thành công'")
    ok('cứu đơn: một đơn ghi gọi hai lần chỉ đếm một', xem(hinh=1)['hinh']['cuu'] == cuu)
    t.sql("INSERT INTO don_goi(order_id,tt,luc) SELECT id,'chua',closed_at FROM orders WHERE status='Giao thành công'")
    cuu = xem(hinh=1)['hinh']['cuu']
    ok('cứu đơn: bấm nhầm rồi bỏ thì không tính là đã gọi, không tính tiền', (sum(w['cuu'] for w in cuu), sum(w['don'] for w in cuu), sum(w['tien'] for w in cuu)) == (0, 4, 0), cuu)
    t.sql("UPDATE don_pos SET loi_giao='' WHERE order_id IN(SELECT id FROM orders WHERE status IN('Giao thành công','Hoàn hàng'))")
    t.sql('DELETE FROM don_goi')
    kh, tin = dau['customer_id'], lambda: next(e for e in xem()['ds'] if e['id'] == dau['id'])
    for ly, nhom in (('Khách từ chối nhận hàng', 'tu_choi'), ('Khách không nhận cuộc gọi', 'may'), ('Khách không nhận máy', 'may'), ('Khách hẹn lại. Bưu tá: Trần Huy - 0900000771', 'hen'), ('Bưu tá: Trần Huy, SĐT: 0900000771', '')):
        t.sql('UPDATE don_pos SET hut_ly_do=? WHERE order_id=?', ly, dau['id'])
        ok('cứu đơn: nhóm lý do của ' + ly, tin()['nhom'] == nhom, tin()['nhom'])
    for ten, dung in (('Khách 0001', 'Chào chị, em'), ('Chị Hoa', 'Chào chị Hoa, em'), ('Hoa', 'Chào chị Hoa, em')):
        t.sql("UPDATE customers SET name=?, xung_ho='Chị' WHERE id=?", ten, kh)
        ok('cứu đơn: lời chào khi tên là ' + ten, tin()['tin'].startswith(dung), tin()['tin'])
    s = d['so']
    ok('số ở từng bước', (s['cuu'], s['ve'], s['ve_lau'], s['cuu_tien']) == (3, 2, 1, sum(e['total'] for e in d['ds'])), s)
    d = xem(tab='ve')
    ok('đang hoàn về: chờ lâu nhất đứng đầu', len(d['ds']) == 2 and ma_don(d)[0] == str(ve1['id']) and d['doi_hang'] == 10, ma_don(d))
    nay = dt.date.today()
    kho = dict(tu=(nay - dt.timedelta(days=6)).isoformat(), den=nay.isoformat())
    d = xem(tab='da', **kho)
    s = d['so']
    ok('đã hoàn gồm đơn cũ và đơn hoàn một phần; tỷ lệ 4 trên 11', d['tong'] == 5 and (s['hoan'], s['phan'], s['xong'], s['don_cu'], s['phan_tien']) == (4, 1, 7, 11, 150000), s)
    ok('kỳ khác thì không có', xem(tab='da', tu=kho['den'], den=kho['den'])['tong'] == 0)
    ok('lý do: lấy của đơn, thiếu thì lấy của phiếu', {e['ma_ngoai']: e['ly_do'] for e in d['ds']} == {str(o['id']): 'Khách đổi ý' for o in cu_hoan[1:]} | {str(g['id']): 'Hàng lỗi', str(phan['id']): ''}, [e['ly_do'] for e in d['ds']])
    ok('lọc cửa hàng, nhân viên', ma_don(xem(cua_hang='Page Hai')) == [str(cu2['id'])] and len(xem(owner=t.id1)['ds']) == 2)
    ok('tìm theo mã đơn, mã vận đơn, số điện thoại', all(ma_don(xem(q=q)) == [str(cu['id'])] for q in (str(cu['id']), 'vdcuu1', '0915 000 001')))
    ok('phân trang ở máy chủ', len(xem(moi_trang=2)['ds']) == 2 and len(xem(moi_trang=2, trang=2)['ds']) == 1 and xem(moi_trang=2, trang=99)['trang'] == 2)
    ok('mục lạ, ngày lạ thì báo', ql.get(P, tab='x')[0] == 400 and ql.get(P, tu='2026-02-01', den='2026-01-01')[0] == 400)

    khop = lambda d: sum(d['hinh']['cho']) == d['so']['ve'] and d['hinh']['cho'][3] == d['so']['ve_lau'] and sum(r['so'] for r in d['hinh']['ly_do']) == d['so']['cuu']
    d = xem(hinh=1, **kho)
    ok('phần hình: ngày đã chờ, lý do hụt, tuần này khớp số ở các ô', 'hinh' not in xem() and khop(d) and len(d['hinh']['tuan']) == 8 and (d['hinh']['tuan'][-1]['hoan'], d['hinh']['tuan'][-1]['xong']) == (d['so']['hoan'], d['so']['xong']), (d.get('hinh'), d['so']))
    ok('phần hình của nhân viên chỉ tính khách của mình', all(khop(xem(m, hinh=1)) for m in (s1, s2)) and xem(s2, hinh=1)['so']['cuu'] == 1)
    ok('số phiếu đổi trả bằng danh sách phiếu', all(xem(m, **kho)['so']['phieu'] == xem(m, tab='phieu', **kho)['tong'] for m in (ql, s1, s2)))

    # ---------- Phân quyền ----------
    ok('chưa đăng nhập thì chặn', t.la.get(P)[0] == 401 and t.la.get(P + '/bao_cao')[0] == 401)
    a, b = xem(s1), xem(s2)
    ok('nhân viên chỉ thấy đơn của khách mình', set(ma_don(a)) == {str(cu['id']), str(cu3['id'])} and ma_don(b) == [str(cu2['id'])] and a['so']['cuu'] == 2 and b['so']['ve'] == 1 and a['so']['hoan'] == 0, (ma_don(a), ma_don(b)))
    ok('nhân viên không xem được của người khác qua bộ lọc', ma_don(xem(s2, owner=t.id1)) == [str(cu2['id'])] and xem(s2, q='0915000001')['tong'] == 0)
    ok('phiếu cũng theo khách của mình; phiếu chưa nối đơn chỉ quản lý thấy', [e['so'] for e in xem(s1, tab='phieu')['ds']] == ['7101'] and xem(s2, tab='phieu')['tong'] == 0 and xem(tab='phieu', q='7103')['tong'] == 1
       and xem(s1, tab='phieu', q='7103')['tong'] == 0 and xem(s1, tab='san')['tong'] == 1 and xem(s2, tab='san')['tong'] == 0)
    la = lambda: xem(tab='phieu', q='7103')['ds'][0]
    truoc = la()
    t.sql('INSERT INTO chan_so(phone,created) VALUES(?,?)', truoc['phone'], '2026-01-01')
    ok('phiếu chưa nối khách mà số đã từ chối liên hệ thì không cho gọi', truoc['phone'] and (truoc['dnc'], la()['dnc']) == (0, 1), truoc)
    t.sql('DELETE FROM chan_so WHERE phone=?', truoc['phone'])

    # ---------- Báo cáo ----------
    st, d = ql.get(P + '/bao_cao', **kho)
    ok('báo cáo: tổng', st == 200 and d['tong'] == dict(don=11, hoan=4, phan=1, tien=sum(o['cod'] for o in cu_hoan), phi=120000, cu=11), d.get('tong'))
    dong = lambda k: [(e['ten'], e['don'], e['hoan'], e['it']) for e in d[k]]
    ok('theo lý do', [(e['ten'], e['hoan']) for e in d['ly_do']] == [('Khách đổi ý', 3), ('Hàng lỗi', 1)], d['ly_do'])
    ok('đủ mẫu xếp trước, dưới 5 đơn là ít đơn', dong('cua_hang') == [('Page Một', 6, 0, False), ('Page Hai', 4, 4, True), ('Chưa rõ', 1, 0, True)], dong('cua_hang'))
    ok('đơn vị vận chuyển, tỉnh, nhân viên', dong('van_chuyen')[0][:3] == ('GHTK', 6, 0) and ('J&T', 4, 4, True) in dong('van_chuyen') and dong('tinh') == [('Huế', 7, 0, False), ('Lào Cai', 4, 4, True)] and dong('nhan_vien') == [('Chưa giao', 11, 4, False)], (dong('tinh'), dong('nhan_vien')))
    ok('sản phẩm: hoàn một phần chỉ tính món trả', ('Áo thử', 11, 5, False) in dong('san_pham') and next(e for e in d['san_pham'] if e['ma'] == 'goi')['hoan'] == 0, dong('san_pham'))
    ok('theo màu, size', [(e['mau_sac'], e['size'], e['don'], e['hoan'], e['mon'], e['it']) for e in d['bien_the'] if e['ma'] == 'AO9'] == [('Đỏ', 'M', 7, 1, 1, False), ('Xanh', 'L', 4, 4, 4, True)], d['bien_the'])
    ok('bảng chưa bị cắt thì số dòng bằng số dòng trả về', d['so_dong'] == {k: len(d[k]) for k in ('san_pham', 'bien_the', 'cua_hang', 'van_chuyen', 'tinh', 'nhan_vien')}, d.get('so_dong'))
    _tinh_nhu_ban_do(t, kho)
    _bang_dai(t, kho)
    ok('báo cáo của nhân viên chỉ có số của mình', s1.get(P + '/bao_cao', **kho)[1]['tong']['don'] == 0)
    t.sql("UPDATE vai_tro SET quyen=? WHERE id='sale'", json.dumps(['viec', 'ghi']))
    ok('bỏ quyền thì chặn cả hai', s1.get(P)[0] == 403 and s1.get(P + '/bao_cao')[0] == 403)

    # ---------- Khóa thiếu quyền phần này ----------
    goc_tra = gia.tra
    gia.tra = lambda p, q: (403, {'success': False, 'error_code': 105}, {}) if p.endswith(('/orders_returned', '/reverse_order')) else goc_tra(p, q)
    moi = don_gia(gia, '0916000001', 0)
    r = lay(quet=True)
    ok('thiếu quyền xem phiếu: đơn vẫn vào, màn nói rõ, phiếu cũ còn nguyên', r[5] == '' and t.sql('SELECT COUNT(*) FROM orders WHERE ma_ngoai=?', str(moi['id']))[0][0] == 1 and 'chưa được xem' in phan_cua()['loi']
       and xem(tab='phieu')['loi'] and t.sql('SELECT COUNT(*) FROM pos_phieu_tra')[0][0] == 38, (r, phan_cua()))
    ok('chỉ đọc, khóa không lộ ra màn', not any(e[1] == 'POST' for e in gia.goi) and KHOA not in json.dumps([xem(tab=k) for k in ('cuu', 'phieu', 'san')]))
    gia.sv.shutdown()
