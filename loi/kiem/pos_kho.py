"""Tồn kho, combo, khuyến mại từ POS Cake, thử với POS Cake giả."""
import json
import os
import time

from kiem.pancake import Gia, KHOA, don_gia, mon, noi, utc

H, S = 'kho-hn', 'kho-sg'


def bt(sp, ma, mau, size, kho, **k):
    """Một mẫu hàng. kho = {mã kho: số bán được hoặc dict các trường}."""
    return {'id': f'v-{ma}', 'product_id': 'p-' + sp, 'display_id': ma, 'retail_price': 250000, 'average_imported_price': 91234, 'fields': [{'name': n, 'value': v} for n, v in (('Màu', mau), ('Size', size)) if v],
            'product': {'name': 'Áo ' + sp, 'display_id': sp},
            'variations_warehouses': [{'warehouse_id': w, 'avg_price': 91234, **(v if isinstance(v, dict) else {'remain_quantity': v, 'actual_remain_quantity': v + 2})} for w, v in kho.items()], **k}


def kiem(t):
    ok, ql, s1, gia = t.ok, t.ql, t.s1, Gia()
    quyen = {'khong': set()}  # đường dẫn khóa thiếu quyền

    def chan(duoi, ds):
        def tra(q):
            if duoi in quyen['khong']:
                return {'success': False, 'error_code': 105}
            trang, moi = int(q.get('page_number') or q.get('page') or 1), min(int(q.get('page_size') or 10**6), 30)
            rs = ds()
            if 'page_size' not in q:
                return {'success': True, 'data': rs}
            return {'success': True, 'data': rs[(trang - 1) * moi:trang * moi], 'total_pages': -(-len(rs) // moi), 'total_entries': len(rs)}
        gia.them[duoi] = tra
    hang = [
        bt('A1', 'A1-DM', 'đỏ', 'M', {H: {'remain_quantity': 6, 'actual_remain_quantity': 8, 'selling_avg': 1.5, 'returning_quantity': 3, 'shipping_quantity': 2, 'waitting_quantity': 1, 'pending_quantity': 4, 'defect_quantity': 1}, S: 4}),
        bt('A1', 'A1-DL', 'đỏ', 'L', {H: 0, S: -2}),
        bt('A1', 'A1-XXL', 'xanh', 'XL', {H: {'remain_quantity': 1, 'actual_remain_quantity': 1, 'nearly_out': True}}),
        bt('A1', 'A1-XM', 'xanh', 'M', {H: 9}, is_locked=True),
        bt('B1', 'B1-T', '', '', {H: 0, S: 0}),
        bt('C1', 'C1-T', 'be', '', {}, remain_quantity=5),
        {'id': 'v-trong'},  # thiếu gần hết trường
        bt('D1', 'D1-T', 'nâu', 'S', {S: 3}, is_removed=True),
        *(bt(f'N{i}', f'N{i}-T', 'đen', 'S', {H: 10}) for i in range(40))]
    kho = [{'id': H, 'name': 'Kho Hà Nội'}, {'id': S, 'name': 'Kho Sài Gòn'}]
    qua = int(time.time()) - 86400
    combo = [{'id': 1, 'name': 'Combo đôi', 'is_value_combo': True, 'value_combo': 400000, 'variations': [{'count': 2, 'variation_id': 'v-A1-DM'}, {'count': 1, 'product_id': 'p-B1'}], 'start_time': qua, 'end_time': qua + 2 * 86400},
             {'id': 2, 'name': 'Combo giảm', 'is_use_percent': True, 'discount_by_percent': 12.5, 'max_discount_by_percent': 50000, 'categories': [{'id': 'c1', 'quantity': 3}], 'is_free_shipping': True, 'bonus_products': [{'variation_id': 'v-la', 'name': 'Túi vải', 'quantity': 1}]},
             {'id': 3, 'name': 'Combo cũ', 'end_time': qua}, {'id': 4, 'name': 'Combo tới', 'start_time': (qua + 5 * 86400) * 1000}, {'id': 5}, {'id': 6, 'name': 'Hỏng', 'variations': 'x', 'categories': [1], 'start_time': 'abc', 'value_combo': None}]
    km = [{'id': 'k1', 'display_id': 'KM1', 'name': 'Giảm mùa đông', 'is_activated': True, 'start_time': utc(-60), 'end_time': utc(600), 'warehouse_ids': [H], 'customer_tags': [1],
           'items': [{'product_id': 'p-A1', 'level_info': [{'discount': 10, 'is_percent': True, 'from_quantity': 2}]}, {'variation_id': 'v-B1-T', 'fixed_prices': 99000}, None]},
          {'id': 'k2', 'name': 'Mã', 'is_activated': True, 'promo_code_info': {'discount': 20000, 'is_percent': False}}, {'id': 'k3', 'name': 'Đang tắt', 'is_activated': False}]
    chan('/products/variations', lambda: hang)
    chan('/warehouses', lambda: kho)
    chan('/combo_products', lambda: combo)
    chan('/promotion_advance', lambda: km)
    chan('/vouchers', lambda: [{'id': 'vc1', 'display_id': 88, 'name': 'Khách mới', 'is_activated': True, 'promo_code_info': {'discount': 15, 'is_percent': True}}])
    # Ảnh, nhóm hàng, thuộc tính, giá vốn của A1
    anh = {t: b'\xff\xd8\xff' + t.encode() * 9 for t in ('mot', 'hai')}
    for ten_anh, d_anh in anh.items():
        gia.them[f'/{ten_anh}.jpg'] = d_anh
    tra_goc = gia.tra
    gia.tra = lambda p, q: (200, anh[p[1:-4]], {}) if p[1:-4] in anh else tra_goc(p, q)
    hang[0]['product'].update(image=gia.goc + '/mot.jpg', categories=[{'id': 1, 'name': 'Áo lụa'}], product_attributes=[{'name': 'Chất liệu', 'values': ['Lụa', 'Tơ']}, {'name': 'Màu', 'values': ['đỏ']}])
    hang[0]['images'] = [gia.goc + '/mot.jpg', gia.goc + '/hai.jpg', 'https://la.example.com/x.jpg', 'http://127.0.0.1:1/x.jpg']
    don_gia(gia, '0901000001')
    don_gia(gia, '0901000002', 3, [mon('A1', 28)], tao=-1440 * 3)  # 28 cái trong 14 ngày: mỗi ngày 2
    don_gia(gia, '0901000003', 6, [mon('A1', 500)], tao=-1440 * 3)
    lay = noi(t, gia)

    def moi(giay=700, quet=False):
        """Lấy thêm một lượt, giả như đã qua nhịp 10 phút."""
        c = json.loads(t.sql("SELECT value FROM settings WHERE key='nguon_pancake'")[0][0])
        c['phan']['kho']['thu'] -= giay
        t.sql("UPDATE settings SET value=? WHERE key='nguon_pancake'", json.dumps(c, ensure_ascii=False))
        r = lay(quet)
        ok('đơn vẫn chạy', r[5] == '', r)
        return next(p for p in ql.get('nguon/pancake')[1]['phan'] if p['ten'] == 'Kho hàng')

    xem = lambda m=ql, **q: m.get('pos/kho', **q)[1]
    het = lambda: [t.sql(f'SELECT * FROM {b} ORDER BY 1,2') for b in ('pos_bt', 'pos_ton', 'pos_kho', 'pos_uu_dai')]

    # ---------- Đọc lần đầu ----------
    d = xem(moi_trang=100)
    ok('lấy về đủ, không lỗi', d['co'] and d['bat'] and not d['loi'] and not d['cu'] and d['luc'], {k: d[k] for k in ('co', 'loi', 'cu', 'luc')})
    ok('hai kho có tên, thêm chỗ chưa ghi kho', sorted(k['ten'] for k in d['kho']) == ['Chưa ghi kho', 'Kho Hà Nội', 'Kho Sài Gòn'], d['kho'])
    a = next(s for s in d['ds'] if s['ma_pos'] == 'A1')
    ok('cộng theo sản phẩm, không tính mẫu ngừng bán, kho âm không trừ kho khác', (a['ma'], a['ban'], a['no'], a['ve'], a['giao'], a['cho'], a['dat'], a['loi']) == ('A1', 11, 2, 3, 2, 1, 4, 1), a)
    ok('ngày còn bán được', a['ngay'] == 5 and ql.get('pos/kho/ton', ma='A1')[1]['ngay'] == 5 and next(s for s in d['ds'] if s['ma_pos'] == 'C1')['ngay'] is None and next(s for s in xem(kho=H)['ds'] if s['ma_pos'] == 'A1')['ngay'] is None, a['ngay'])
    ok('tình trạng từng màu, size', {b['ma']: b['tt'] for b in a['bt']} == {'A1-DM': 'con', 'A1-DL': 'het', 'A1-XXL': 'sap', 'A1-XM': 'ngung'} and a['tt'] == 'sap', a['bt'])
    ok('size xếp từ nhỏ tới lớn', a['size'] == ['M', 'L', 'XL'], a['size'])
    ok('từng kho của một mẫu', {k: v['ban'] for k, v in next(b for b in a['bt'] if b['ma'] == 'A1-DM')['kho'].items()} == {H: 6, S: 4})
    ok('số chung khi không có kho', next(s for s in d['ds'] if s['ma_pos'] == 'C1')['ban'] == 5)
    ok('mẫu đã xóa không vào, mẫu thiếu trường vẫn vào', not any(s['ma_pos'] == 'D1' for s in d['ds']) and any(s['tt'] == 'an' and s['ten'] == 'Không tên' for s in d['ds']))
    ok('ô số tổng', d['dem'] == {'tat_ca': 44, 'con': 42, 'sap': 1, 'thieu': 1, 'het': 1, 've': 1, 'ngung': 0} and (d['so']['ban'], d['so']['ve'], d['so']['bt_het'], d['so']['bt_sap'], d['so']['ngung_that']) == (416, 3, 2, 1, 11), (d['dem'], d['so']))
    h = d['hinh']
    ok('phần hình: mỗi nhóm ngày bằng đúng số mẫu khi bấm vào, A1 hết trong 1 tuần', h['dem']['d7'] == 1 and all(xem(con=k)['tong'] == n for k, n in h['dem'].items()) and [(r['ma'], r['ngay'], r['ban']) for r in h['gap']] == [('A1', 5, 11)] and len(h['lau']) == min(6, h['dem']['khong']) and [r['ban'] for r in h['lau']] == sorted((r['ban'] for r in h['lau']), reverse=True), h)
    ok('xem riêng một kho thì không tính số ngày; nhóm lạ báo lỗi', xem(kho=H)['hinh'] is None and ql.get('pos/kho', con='la')[0] == 400)
    ok('không lộ giá vốn', '91234' not in json.dumps([d, ql.get('pos/kho/ton', ma='A1')[1]]))

    if os.environ.get('POS_KHO_MAU'):  # ghi dữ liệu mẫu để dựng thử màn ngoài trình duyệt
        with open(os.environ['POS_KHO_MAU'], 'w', encoding='utf-8') as f:
            json.dump([d, *(ql.get('pos/kho/uu_dai', loai=k)[1] for k in ('combo', 'km'))], f)

    # ---------- Màn Sản phẩm cùng số với màn Tồn kho ----------
    sp = lambda m=ql, **q: m.get('san_pham', moi_trang=200, **q)[1]
    s = {e['ma']: e for e in sp()['ds']}
    ok('màn Sản phẩm hiện đúng số tồn của màn Tồn kho', all(s[e['ma']]['ton'] == {'ban': e['ban'], 'no': e['no'], 'tt': e['tt']} for e in d['ds'] if e['ma']) and s['goi']['ton'] is None, s['A1'].get('ton'))
    ok('đếm và lọc còn hàng, hết hàng như màn Tồn kho', sp()['dem']['het'] == 1 and [e['ma'] for e in sp(loc='het')['ds']] == ['B1'] and sp()['dem']['con'] == sp(loc='con')['tong'] == 42, sp()['dem'])
    a1 = s['A1']
    ok('nhóm hàng, thuộc tính, giá vốn theo POS Cake', a1['nhom'] == 'Áo lụa' and a1['thuoc_tinh'] == [['Chất liệu', 'Lụa, Tơ']] and a1['gia_von'] == 91234, a1)
    ok('sale không thấy giá vốn', 'gia_von' not in next(e for e in sp(s1)['ds'] if e['ma'] == 'A1'))
    ok('ảnh tải về kho của CRM, bỏ địa chỉ lạ', len(a1['anh']) == 2 and ql.goi('GET', '/api/anh?ma=' + a1['anh'][0])[1] == anh['mot'] and t.sql("SELECT COUNT(*) FROM pos_anh WHERE ma=''")[0][0] == 2, a1['anh'])
    ok('không gửi khóa khi tải ảnh', all(KHOA not in json.dumps(g[2]) for g in gia.goi if g[1].endswith('.jpg')) and any(g[1] == '/mot.jpg' for g in gia.goi))
    ql.post('san_pham/luu', ma='A1', nhom='Nhóm tự đặt', anh=a1['anh'][1:])

    # ---------- Lọc, phân trang, quyền ----------
    ok('phân trang ở máy chủ', (lambda p: (p['tong'], p['trang'], len(p['ds'])))(xem(trang=9, moi_trang=10)) == (44, 5, 4))
    ok('lọc hết hàng', [s['ma_pos'] for s in xem(tt='het')['ds']] == ['B1'])
    e = xem(kho=S)
    ok('lọc theo kho', sorted(s['ma_pos'] for s in e['ds']) == ['A1', 'B1'] and e['so']['ban'] == 4 and e['so']['ve'] == 0, e['so'])
    ok('tìm không dấu theo màu, mã', [s['ma_pos'] for s in xem(q='ao a1 do')['ds']] == ['A1'] and xem(q='b1-t')['tong'] == 1 and xem(q='không có')['tong'] == 0)
    ok('tham số lạ', ql.get('pos/kho', tt='la')[0] == 400 and ql.get('pos/kho/uu_dai', loai='la')[0] == 400 and xem(kho='la')['tong'] == 44)
    ok('sale xem được, chưa đăng nhập thì không', s1.get('pos/kho')[0] == s1.get('pos/kho/ton', ma='A1')[0] == s1.get('pos/kho/uu_dai', loai='km')[0] == 200 and t.la.get('pos/kho')[0] == t.la.get('pos/kho/ton', ma='A1')[0] == 401)
    vt = t.sql("SELECT quyen FROM vai_tro WHERE id='sale'")[0][0]
    t.sql("UPDATE vai_tro SET quyen='[\"khach\",\"ghi\"]' WHERE id='sale'")
    ok('vai trò không có màn Sản phẩm thì bị chặn', all(s1.get('pos/kho' + p)[0] == 403 for p in ('', '/ton?ma=A1', '/uu_dai?loai=km')))
    t.sql("UPDATE vai_tro SET quyen=? WHERE id='sale'", vt)

    # ---------- Tồn một mã ----------
    st, e = s1.get('pos/kho/ton', ma='a1')
    ok('tồn theo mã CRM, màu viết như màn Sản phẩm', st == 200 and e['co'] and (e['ma'], e['ban'], e['ve']) == ('A1', 11, 3) and [(o['mau'], o['size'], o['ban'], o['tt']) for o in e['o']] == [('Đỏ', 'M', 10, 'con'), ('Đỏ', 'L', 0, 'het'), ('Xanh', 'XL', 1, 'sap')], e)
    ok('kho nào còn bao nhiêu', e['o'][0]['kho'] == [{'ten': 'Kho Hà Nội', 'ban': 6}, {'ten': 'Kho Sài Gòn', 'ban': 4}] and e['o'][1]['kho'] == [], e['o'])
    ok('mã CRM chưa có tồn, mã không có', ql.get('pos/kho/ton', ma='goi')[1]['co'] is False and ql.get('pos/kho/ton', ma='khong-co')[0] == 404)

    # ---------- Combo, khuyến mại ----------
    c = ql.get('pos/kho/uu_dai', loai='combo')[1]
    ten = {e['ten']: e for e in c['ds']}
    ok('combo đang chạy, bỏ combo hết hạn', c['co'] and c['dem'] == {'chay': 4, 'sap': 1, 'het': 1, 'tat': 0} and set(ten) == {'Combo đôi', 'Combo giảm', 'Không tên', 'Hỏng'}, c)
    ok('combo gồm gì, giá', ten['Combo đôi']['gia'] == 400000 and [(m['ten'], m['sl']) for m in ten['Combo đôi']['mon']] == [('Áo A1 (đỏ, M)', 2), ('Áo B1', 1)] and ten['Combo đôi']['den'], ten['Combo đôi'])
    c1 = ten['Combo đôi']
    ok('giá mua lẻ và tiền tiết kiệm tính như màn Lên đơn', (c1['gia_ban'], c1['le'], c1['bot_tien']) == (400000, 750000, 350000), c1)
    ok('combo không tính chắc được thì để trống', all(ten[k][o] is None for k in ('Combo giảm', 'Không tên', 'Hỏng') for o in ('gia_ban', 'le', 'bot_tien')), ten['Combo giảm'])
    ok('món có ảnh đại diện của sản phẩm, chưa có ảnh thì trống', [m['anh'] for m in c1['mon']] == [a1['anh'][1], ''] and ten['Combo giảm']['tang'][0]['anh'] == '', c1['mon'])
    ud = lambda m=ql, **q: m.get('pos/kho/uu_dai', loai='combo', **q)
    ok('tìm combo theo tên món POS Cake không gửi kèm', [e['ten'] for e in ud(q='ao a1')[1]['ds']] == ['Combo đôi'])
    ok('xếp combo theo sản phẩm, giá, tiết kiệm', all(ud(xep=k)[1]['ds'][0]['ten'] == 'Combo đôi' and len(ud(xep=k)[1]['ds']) == 4 for k in ('mon', 'gia', 'bot')) and ud(xep='la')[0] == 400)
    ok('combo không lộ giá vốn', '91234' not in json.dumps([ud()[1], ud(s1)[1]]))
    ok('combo giảm phần trăm, quà', ten['Combo giảm']['muc'] == ['Giảm 12,5%, tối đa 50.000đ'] and ten['Combo giảm']['tang'][0]['ten'] == 'Túi vải' and ten['Combo giảm']['ship'], ten['Combo giảm'])
    ok('combo sắp chạy, giờ tính bằng mili giây', [e['ten'] for e in ql.get('pos/kho/uu_dai', loai='combo', tt='sap')[1]['ds']] == ['Combo tới'])
    k = ql.get('pos/kho/uu_dai', loai='km')[1]
    k1 = next((e for e in k['ds'] if e['ten'] == 'Giảm mùa đông'), {})
    ok('khuyến mại: mức giảm từng món, kho, điều kiện', k['dem'] == {'chay': 3, 'sap': 0, 'het': 0, 'tat': 1} and [(m['ten'], m['muc']) for m in k1['mon']] == [('Áo A1', 'Giảm 10%, mua từ 2 món'), ('Áo B1', 'Giá 99.000đ')] and k1['kho'] == ['Kho Hà Nội'] and k1['dk'] == ['Chỉ khách có thẻ riêng'], k1)
    ok('voucher nằm chung khuyến mại, tìm được', [(e['ma'], e['ma_giam'], e['muc']) for e in ql.get('pos/kho/uu_dai', loai='km', q='khach moi')[1]['ds']] == [('88', 1, ['Giảm 15%'])])
    ok('mã giảm giá', next(e for e in k['ds'] if e['ten'] == 'Mã')['muc'] == ['Giảm 20.000đ'])

    # ---------- Đọc lại ----------
    truoc, n = het(), len(gia.goi)
    lay()
    ok('chưa tới 10 phút thì không đọc lại kho', not any('warehouses' in g[1] for g in gia.goi[n:]))
    ok('đọc lần hai không nhân đôi', not moi()['loi'] and het() == truoc)
    hang[0]['variations_warehouses'][0]['remain_quantity'] = 1
    hang.pop(4)
    combo.pop(0)
    hang[0]['product'].update(categories=[{'id': 2, 'name': 'Áo mới'}], product_attributes=[{'name': 'Chất liệu', 'values': ['Tơ']}])
    hang[1]['retail_price'] = 270000
    hang[6 if hang[6]['id'].startswith('v-N') else 7].update(is_locked=True)
    khoa_ma = next(h['product']['display_id'] for h in hang if h.get('is_locked') and h['id'].startswith('v-N'))
    moi()
    s = {e['ma']: e for e in sp()['ds']}
    ok('POS Cake đổi giá, thuộc tính thì CRM đổi theo trong 10 phút; ô đã sửa tay thì giữ', (s['A1']['gia'], s['A1']['thuoc_tinh'], s['A1']['nhom'], len(s['A1']['anh'])) == (270000, [['Chất liệu', 'Tơ']], 'Nhóm tự đặt', 1), s['A1'])
    ok('mã khóa hoặc đã xóa ở POS Cake thì ngừng bán', not s[khoa_ma]['dang_ban'] and not s['B1']['dang_ban'] and s['A1']['dang_ban'], khoa_ma)
    d = xem(moi_trang=100)
    ok('tồn đổi, mẫu và combo đã xóa thì mất', (d['dem']['tat_ca'], d['dem']['ngung']) == (42, 1) and next(s for s in d['ds'] if s['ma'] == 'A1')['ban'] == 6 and ql.get('pos/kho/uu_dai', loai='combo')[1]['dem']['chay'] == 3 and not t.sql("SELECT 1 FROM pos_ton WHERE bt='v-B1-T'"), d['dem'])
    kho.pop()
    moi()
    ok('kho đã xóa thì mất, dù mẫu hàng còn nhắc tới', [k['id'] for k in xem()['kho'] if k['id']] == [H] and not t.sql('SELECT 1 FROM pos_ton WHERE kho=?', S))

    # ---------- Đọc thiếu, rỗng ----------
    giu, hang_du = het(), list(hang)
    hang.clear()
    p = moi()
    d = xem()
    ok('danh sách rỗng: giữ tồn cũ, có báo', 'rỗng' in p['loi'] and het() == giu and d['co'] and d['loi'] == p['loi'], p)
    hang += [{k: v for k, v in h.items() if k != 'variations_warehouses'} for h in hang_du]
    ok('mất hết số theo kho: giữ tồn cũ', 'rỗng' in moi()['loi'] and het() == giu)
    hang[:] = hang_du[:10]
    ok('hụt hơn nửa: chưa tin', 'ít mẫu hàng' in moi()['loi'] and 'ít mẫu hàng' in moi()['loi'] and het() == giu)
    ok('hụt y như vậy lần thứ ba: tin là thật', not moi()['loi'] and t.sql('SELECT COUNT(*) FROM pos_bt')[0][0] == 9)
    hang[:] = hang_du
    ok('có lại đủ', not moi()['loi'] and het() == giu)
    du = gia.them['/products/variations']
    gia.them['/products/variations'] = lambda q: {**du(q), 'total_entries': 60}
    ok('thiếu dòng so với tổng số: giữ tồn cũ', 'thiếu dòng' in moi()['loi'] and het() == giu)
    gia.them['/products/variations'] = lambda q: {'success': True}
    ok('thân trả về lạ: giữ tồn cũ', 'không đọc được' in moi()['loi'] and het() == giu)
    gia.them['/products/variations'] = du

    # ---------- Thiếu quyền ----------
    hang[0]['variations_warehouses'][0]['remain_quantity'] = 5
    quyen['khong'] = {'/combo_products', '/promotion_advance', '/warehouses'}
    p = moi()
    d = xem(moi_trang=100)
    ok('thiếu quyền combo, khuyến mại, kho: tồn vẫn cập nhật, tên kho còn', not p['loi'] and next(b for s in d['ds'] if s['ma'] == 'A1' for b in s['bt'] if b['ma'] == 'A1-DM')['kho'][H]['ban'] == 5 and sorted(k['ten'] for k in d['kho']) == ['Chưa ghi kho', 'Kho Hà Nội'] and d['loi_kho'], (p, d['kho']))
    c = ql.get('pos/kho/uu_dai', loai='combo')[1]
    ok('combo cũ còn, có báo thiếu quyền', 'chưa được xem' in c['loi'] and c['dem']['chay'] == 3, c)
    quyen['khong'] = {'/products/variations'}
    km[1]['name'] = 'Mã mới'
    a = don_gia(gia, '0901000002')
    p = moi()
    ok('thiếu quyền sản phẩm: tồn giữ nguyên, khuyến mại và đơn vẫn vào', 'chưa được xem' in p['loi'] and xem()['co'] and any(e['ten'] == 'Mã mới' for e in ql.get('pos/kho/uu_dai', loai='km')[1]['ds']) and t.sql('SELECT COUNT(*) FROM orders WHERE ma_ngoai=?', str(a['id']))[0][0] == 1, p)
    quyen['khong'] = set()
    hang[1]['variations_warehouses'] = [{'warehouse_id': H, 'remain_quantity': 0, 'not_permission_view_quantity': True}]
    moi()
    ok('kho không được xem số thì không báo là hết', next(b for s in xem(moi_trang=100)['ds'] if s['ma'] == 'A1' for b in s['bt'] if b['ma'] == 'A1-DL')['tt'] == 'an' and next(o for o in ql.get('pos/kho/ton', ma='A1')[1]['o'] if o['size'] == 'L')['ban'] is None)

    # ---------- Số rất lớn, mã có dấu ----------
    hang[0]['variations_warehouses'][0]['remain_quantity'] = 10**11
    ql.post('san_pham/luu', moi=True, ma='ÁO-ĐẸP', ten='Áo đẹp')
    hang.append(bt('áo-đẹp', 'áo-đẹp-M', 'đỏ', 'M', {H: 4}))
    moi()
    st, d = ql.get('pos/kho', moi_trang=100)
    ok('tồn khai rất lớn: màn vẫn mở, xếp vào nhóm còn lâu nhất', st == 200 and d['hinh']['dem']['dai'] == 1 and next(s for s in d['ds'] if s['ma'] == 'A1')['ngay'] > 10**9, (st, d.get('hinh')))
    ma = t.sql("SELECT ma FROM san_pham WHERE ma IN('ÁO-ĐẸP','áo-đẹp')")
    ok('mã có dấu khác hoa thường là một sản phẩm, tra tồn được', ma == [('ÁO-ĐẸP',)] and ql.get('pos/kho/ton', ma='áo-đẹp')[1].get('ban') == 4, ma)

    # ---------- Tắt kết nối, đổi cửa hàng ----------
    ql.post('nguon/pancake/tat')
    d = xem()
    ok('tắt kết nối: vẫn xem được, có báo số cũ', d['co'] and d['cu'] and not d['bat'])
    t.sql("UPDATE settings SET value=replace(value,'\"shop\": \"77\"','\"shop\": \"88\"') WHERE key='nguon_pancake'")
    d = xem()
    ok('đổi cửa hàng: không hiện số của cửa hàng cũ', not d['co'] and d['ds'] == [] and ql.get('pos/kho/ton', ma='A1')[1]['co'] is False and ql.get('pos/kho/uu_dai', loai='km')[1]['ds'] == [], d)
    trang = ql.goi('GET', '/')[1]
    ok('không gọi lệnh ghi nào lên POS Cake, trang mở được', not any(g[1] == 'POST' for g in gia.goi) and isinstance(trang, bytes) and KHOA.encode() not in trang)
    gia.sv.shutdown()
