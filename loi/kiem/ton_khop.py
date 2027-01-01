"""Tồn kho, Xuất nhập tồn, Sản phẩm phải ra cùng số: một mã CRM một dòng, số món bán 14 ngày bằng Báo cáo Sản phẩm. Thử với POS Cake giả."""
import datetime as dt
import json
import os

from kiem.pancake import G, KHOA, Gia, cho_luot, don_gia, du_an_thu, mo_may, mon
from kiem.pos_kho import H, bt
from kiem.pos_xnt import COT, DUONG, O

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js')


def _doc(ten):
    with open(os.path.join(WEB, ten), encoding='utf-8') as f:
        return f.read()


def _noi(t, gia):
    """Mở máy bằng dự án có cho_rieng (đơn chờ xác nhận chưa tính doanh thu) rồi lấy một lượt."""
    da = du_an_thu(t)
    tep = os.path.join(da, 'du_an.json')
    with open(tep, encoding='utf-8') as f:
        kb = json.load(f)
    kb['ket_noi']['pancake']['cho_rieng'] = True
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump(kb, f)
    mo_may(t, gia.goc, da)
    t.ql.post(G + '/khoa', khoa=KHOA)
    n = t.sql('SELECT COALESCE(MAX(id),0) FROM nguon_chay')[0][0]
    t.ok('bật kết nối', t.ql.post(G + '/bat', shop='77', ngay=30)[0] == 200)
    t.ok('lượt đầu xong', cho_luot(t, n)[5] == '')


def kiem(t):
    ok, ql, gia = t.ok, t.ql, Gia()
    # TR1 là hai sản phẩm ở POS Cake cùng mã; TA1 là một sản phẩm, sau này tách làm hai mã CRM
    hang = [bt('TR1', 'TR1-A', 'đỏ', 'M', {H: 28}), bt('TR1', 'TR1-B', 'xanh', 'L', {H: 2}), bt('TA1', 'TA1-A', 'đỏ', 'M', {H: 7}), bt('TA1', 'TA1-B', 'xanh', 'L', {H: 5})]
    hang[1]['product_id'] = 'p-TR1-khac'
    hang[1]['product']['name'] = 'Áo tên khác'
    so = {'v-TR1-A': (30, -2), 'v-TR1-B': (5, -3), 'v-TA1-A': (7, 0), 'v-TA1-B': (5, 0)}
    tra = lambda ds: lambda q: {'success': True, 'page_number': 1, 'page_size': 30, 'data': ds, 'total_pages': 1, 'total_entries': len(ds)}
    gia.them['/products/variations'] = tra(hang)
    gia.them['/warehouses'] = tra([{'id': H, 'name': 'Kho Hà Nội'}])
    gia.them[DUONG] = tra([{'id': i, **dict.fromkeys(O, 0), 'begin_inventory': d, 'sell_export': b, 'total_import': 0, 'total_export': b, 'end_inventory': d + b} for i, (d, b) in so.items()])
    ban = lambda ma, sp, sl: [mon(ma, sl, variation_id='v-' + ma, product_id='p-' + sp)]
    don_gia(gia, '0901000002', 3, ban('TR1-A', 'TR1', 28), tao=-1440 * 3)
    don_gia(gia, '0901000003', 0, ban('TR1-A', 'TR1', 5), tao=-1440 * 3)   # Mới
    don_gia(gia, '0901000004', 17, ban('TR1-A', 'TR1', 4), tao=-1440 * 3)  # Chờ xác nhận
    don_gia(gia, '0901000005', 6, ban('TR1-A', 'TR1', 90), tao=-1440 * 3)  # Hủy
    _noi(t, gia)
    kho = lambda **q: ql.get('pos/kho', moi_trang=100, **q)[1]
    xnt = lambda **q: ql.get('pos/kho/xnt', moi_trang=100, **q)[1]
    cua = lambda d, ma: [s for s in d['ds'] if s['ma'] == ma]

    # ---------- Một mã một dòng ----------
    d, mot = kho(), ql.get('pos/kho/ton', ma='TR1')[1]
    r = cua(d, 'TR1')
    ok('hai sản phẩm POS Cake cùng mã là một dòng ở Tồn kho, tồn cộng lại', len(r) == 1 and r[0]['ban'] == 30 and len(r[0]['bt']) == 2 and d['tong'] == d['dem']['tat_ca'] == 2, d)
    sp = next(s for s in ql.get('san_pham', moi_trang=200)[1]['ds'] if s['ma'] == 'TR1')
    ok('Tồn kho, Sản phẩm, Một sản phẩm cùng số tồn, cùng số ngày', r[0]['ban'] == sp['ton']['ban'] == mot['ban'] and r[0]['ngay'] == mot['ngay'] and r[0]['tt'] == sp['ton']['tt'], (r, sp['ton'], mot))
    ok('Hết sớm nhất: mỗi mã hiện một lần', [g['ma'] for g in d['hinh']['gap']] == ['TR1'] and d['hinh']['gap'][0]['ban'] == 30, d['hinh'])
    ok('số cả kho không đổi khi gom dòng', d['so']['ban'] == 42 == sum(s['ban'] for s in d['ds']), d['so'])
    ok('tìm được theo tên của cả hai sản phẩm đã gom', [s['ma'] for s in kho(q='ten khac')['ds']] == [s['ma'] for s in xnt(q='ten khac')['ds']] == ['TR1'])
    x = xnt()
    ok('Xuất nhập tồn gom cùng kiểu', x['tong'] == 1 and [tuple(s[k] for k in COT) for s in cua(x, 'TR1')] == [(35, 0, 0, -5, 0, 0, 0, 0, 30)] and len(cua(x, 'TR1')[0]['bt']) == 2, x)
    ok('thẻ cả kho và dòng đang liệt kê là hai số khác nhau, xem tất cả thì bằng', (x['so']['cuoi'], x['tong_cong']['cuoi']) == (42, 30) and (lambda e: e['so'] == e['tong_cong'])(xnt(xem='het')))

    # ---------- Một sản phẩm POS Cake khớp hai mã CRM, hoặc mới khớp một phần ----------
    ql.post('san_pham/luu', moi=True, ma='TA2', ten='Áo tách')
    t.sql("UPDATE sp_ngoai SET ma='TA2' WHERE ma_ngoai='v-TA1-B'")
    d = kho()
    ok('tách hai mã thì hai dòng, mỗi dòng đúng tồn của mã', [cua(d, m)[0]['ban'] for m in ('TA1', 'TA2')] == [ql.get('pos/kho/ton', ma=m)[1]['ban'] for m in ('TA1', 'TA2')] == [7, 5] and d['so']['ban'] == 42, d['ds'])
    t.sql("UPDATE sp_ngoai SET ma='' WHERE ma_ngoai='v-TA1-B'")
    for ten, d in (('Tồn kho', kho()), ('Xuất nhập tồn', xnt(xem='het'))):
        r = cua(d, '')
        ok(f'{ten}: mẫu chưa khớp đứng dòng riêng theo sản phẩm POS Cake, không cộng vào mã khác', len(r) == 1 and r[0]['sp'] == 'p-TA1' and len(r[0]['bt']) == 1 and len(cua(d, 'TA1')[0]['bt']) == 1, d['ds'])

    # ---------- Số món bán 14 ngày ----------
    h = ql.get('san_pham', hinh=1, moi_trang=200)[1]['hinh']
    nay = dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date()
    bc = ql.get('bao_cao/san_pham', tu=(nay - dt.timedelta(13)).isoformat(), den=nay.isoformat())[1]
    ok('món bán 14 ngày ở Sản phẩm bằng Báo cáo Sản phẩm, không gồm đơn chờ xác nhận', h['tong'] == bc['tong']['nay']['mon'] == 28 and [(r['ma'], r['so']) for r in h['top']] == [('TR1', 28)], (h['tong'], h['top'], bc['tong']['nay']))
    ok('tốc độ bán để tính tồn vẫn gồm đơn chờ xác nhận', mot['ngay'] == int(30 / (37 / 14)), mot['ngay'])

    # ---------- Chữ trên màn nói rõ cách tính ----------
    pk, nh = _doc('pos-kho.js'), _doc('nhap-hang.js')
    ok('màn ghi rõ gồm đơn chờ xác nhận', 'gồm cả đơn chờ xác nhận' in pk and 'Mức bán gồm cả đơn chờ xác nhận' in nh)
    ok('Xuất nhập tồn: hai số cuối kỳ có tên khác nhau', "ten: 'Cuối kỳ cả kho'" in pk and 'Tổng các sản phẩm đang liệt kê' in pk and '<b>Tổng cộng</b>' not in pk)
    ok('hàng nằm lâu: ghi tính theo mã hay theo màu, size', '14 ngày không bán, tính theo mã' in pk and 'món, tính theo từng màu, size' in nh)
    k = next(p for p in ql.get('kiem_so')[1]['ds'] if p['ma'] == 'hang_nam_lau')
    ok('Kiểm tra dữ liệu nói rõ hàng nằm lâu tính theo cả mã', 'Tính theo cả mã' in k['vi_sao'], k)
    gia.sv.shutdown()
