"""Báo cáo Xuất nhập tồn, thử với POS Cake giả có sổ kho riêng."""
import datetime as dt
import json
import os
import threading
import time

from kiem.pancake import Gia, noi
from kiem.pos_kho import H, S, bt

DUONG = '/inventory_analytics/inventory'
VN = dt.timezone(dt.timedelta(hours=7))
O = ('purchase_import', 'purchase_export', 'return_import', 'sell_export', 'transfer_import', 'transfer_export', 'stocktaking_import', 'stocktaking_export')
COT = ('dau', 'nhap', 'hoan', 'ban', 'vao', 'ra', 'kiem', 'khac', 'cuoi')


def ngay(n):
    return (dt.datetime.now(VN).date() + dt.timedelta(days=n)).isoformat()


def giay(n, gio=12, phut=0, s=0):
    """Giây unix của một giờ Việt Nam, n ngày so với hôm nay."""
    return int(dt.datetime.combine(dt.datetime.now(VN).date() + dt.timedelta(days=n), dt.time(gio, phut, s), VN).timestamp())


class So:
    """Sổ kho của POS Cake giả: mỗi dòng (mẫu, kho, lúc, ô, số có dấu, loại). loại '' = tính cho cả tồn thật lẫn tồn bán được."""
    def __init__(self, gia, mau):
        self.gia, self.mau, self.so, self.sua, self.loi, self.cham = gia, mau, [], None, None, 0
        gia.them[DUONG] = self.tra

    def ghi(self, m, kho, luc, o, n, loai=''):
        self.so.append((m, kho, luc, o, n, loai))

    def ton(self, m, kho, loai):
        return sum(n for a, w, _, _, n, k in self.so if (a, w) == (m, kho) and k in ('', loai))

    def lan(self):
        return [g[2] for g in self.gia.goi if g[1].endswith(DUONG)]

    def tra(self, q):
        time.sleep(self.cham)
        if self.loi:
            return self.loi
        tu, den, w, rs = int(q['start_date']), int(q['end_date']), q['warehouse_ids[]'], []
        for m in self.mau:
            ds = [d for d in self.so if d[:2] == (m, w) and d[5] in ('', q['type'])]
            r = {'id': m, 'begin_inventory': float(sum(d[4] for d in ds if d[2] < tu)), 'avg_price': 91234, 'end_inventory_value': 91234.0,
                 **{k: sum(d[4] for d in ds if tu <= d[2] <= den and d[3] == k) for k in O}}
            ky = [d[4] for d in ds if tu <= d[2] <= den]
            r.update(total_import=sum(n for n in ky if n > 0), total_export=sum(n for n in ky if n < 0), end_inventory=r['begin_inventory'] + sum(ky))
            rs.append(self.sua(r, w) if self.sua else r)
        trang, moi = int(q['page']), min(int(q['page_size']), 30)
        return {'success': True, 'page_number': trang, 'page_size': moi, 'data': rs[(trang - 1) * moi:trang * moi], 'total_pages': -(-len(rs) // moi), 'total_entries': len(rs)}


def dung(gia):
    """Danh mục, sổ kho mẫu cho POS Cake giả. Trả (sổ, danh sách mẫu hàng); tồn từng kho trong danh sách luôn khớp sổ."""
    ma = ['A1-DM', 'A1-DL', 'B1-T', *(f'N{i}-T' for i in range(40))]
    so = So(gia, ['v-' + m for m in ma] + ['v-xoa', 'v-xoa0'])
    for m in ma:
        so.ghi('v-' + m, H, giay(-60), 'purchase_import', 20)
    A = 'v-A1-DM'
    so.ghi(A, S, giay(-60), 'purchase_import', 5)
    so.ghi('v-xoa', H, giay(-50), 'purchase_import', 3)
    so.ghi(A, H, giay(-1, 23, 59, 59), 'sell_export', -1)  # giây cuối hôm qua
    for o, n in (('purchase_import', 10), ('purchase_export', -2), ('return_import', 1), ('sell_export', -4), ('transfer_export', -3), ('stocktaking_import', 2), ('stocktaking_export', -1), ('la', -1)):
        so.ghi(A, H, giay(0, 0), o, n)  # 'la': loại POS Cake chỉ tính trong tổng
    so.ghi(A, S, giay(0, 0), 'transfer_import', 3)
    so.ghi('v-B1-T', H, giay(0, 0), 'sell_export', -5)
    so.ghi(A, H, giay(0, 0), 'sell_export', -2, 'remain')  # đơn mới: hết bán được ngay, tồn thật chưa trừ
    dai = {'A1-DM': ('A1', 'đỏ', 'M'), 'A1-DL': ('A1', 'đỏ', 'L'), 'B1-T': ('B1', '', '')}
    ton = lambda m, w: {'remain_quantity': so.ton('v-' + m, w, 'remain'), 'actual_remain_quantity': so.ton('v-' + m, w, 'actual')}

    def hang():
        return [bt(*(dai.get(m) or (m[:-2], 'đen', 'S'))[:1], m, *(dai.get(m) or (m[:-2], 'đen', 'S'))[1:], {w: ton(m, w) for w in ((H, S) if m == 'A1-DM' else (H,))}) for m in ma]
    ds = hang()

    def trang(q):
        t, n = int(q.get('page_number') or 1), 30
        return {'success': True, 'data': ds[(t - 1) * n:t * n], 'total_pages': -(-len(ds) // n), 'total_entries': len(ds)}
    gia.them['/products/variations'] = trang
    gia.them['/warehouses'] = lambda q: {'success': True, 'data': [{'id': H, 'name': 'Kho Hà Nội'}, {'id': S, 'name': 'Kho Sài Gòn'}]}
    for d in ('/combo_products', '/promotion_advance', '/vouchers'):
        gia.them[d] = lambda q: {'success': True, 'data': [], 'total_pages': 0, 'total_entries': 0}
    so.cap_nhat = lambda: ds.__setitem__(slice(None), hang())
    return so, ds


def kiem(t):
    ok, ql, s1, gia = t.ok, t.ql, t.s1, Gia()
    so, _ = dung(gia)
    if not t.kb.get('ket_noi'):
        ok('dự án không nối nơi bán thì không có báo cáo này', ql.get('pos/kho/xnt')[0] == 404)
    noi(t, gia)
    lay = lambda m=ql, **q: m.get('pos/kho/xnt', **q)
    xem = lambda **q: lay(**q)[1]
    sp = lambda d, ma: next((s for s in d['ds'] if s['ma_pos'] == ma), {})
    so_cua = lambda s: tuple(s.get(k) for k in COT)
    cong = lambda s: s['dau'] + sum(s[k] for k in COT[1:-1]) == s['cuoi']

    # ---------- Cách tính ----------
    d = xem()
    a = sp(d, 'A1')
    ok('mặc định hôm nay, mọi kho, tồn thật, có biến động', (d['tu'], d['den'], d['chon'], d['loai'], d['tong']) == (ngay(0), ngay(0), '', 'that', 2) and d['luc'] and not d['loi'], d)
    ok('từng cột cộng đủ hai kho, hai size', so_cua(a) == (44, 10, 1, -4, 3, -3, 1, -3, 49), a)
    ok('từng màu, size', [(b['ten'], b['dau'], b['cuoi']) for b in a['bt']] == [('đỏ, M', 24, 29), ('đỏ, L', 20, 20)], a['bt'])
    dong = [d['so'], d['tong_cong'], *d['ds'], *(b for s in d['ds'] for b in s['bt'])]
    ok('mọi dòng: đầu kỳ + các cột = cuối kỳ', all(cong(s) for s in dong) and d['so_lech_cong'] == 0 and d['lech_cong'] == [], dong)
    ok('tổng cộng bằng tổng các dòng', all(d['tong_cong'][k] == sum(s[k] for s in d['ds']) for k in COT))
    ok('số cả kho gồm mẫu không biến động và mẫu đã xóa', d['so']['cuoi'] == 49 + 15 + 40 * 20 + 3, d['so'])
    e = xem(xem='het', moi_trang=100)
    ok('xem tất cả: đủ mẫu, mẫu đã xóa còn số nằm cuối, mẫu đã xóa hết số thì bỏ', e['tong'] == 43 and e['ds'][-1]['ten'] == 'Mẫu đã xóa ở POS Cake' and e['ds'][-1]['cuoi'] == 3 and len(e['ds'][-1]['bt']) == 1 and e['tong_cong'] == e['so'], e['ds'][-1])
    ok('mẫu không biến động: đầu bằng cuối', so_cua(sp(e, 'N7')) == (20, 0, 0, 0, 0, 0, 0, 0, 20))
    ok('không lộ giá vốn, giá trị kho', '91234' not in json.dumps(e) and '_value' not in json.dumps(e))
    q0 = so.lan()[0]
    ok('mốc ngày theo giờ Việt Nam', (int(q0['start_date']), int(q0['end_date'])) == (giay(0, 0), giay(0, 23, 59, 59)) and q0['type'] == 'actual', q0)

    # ---------- Loại, kho, ngày, tìm, phân trang ----------
    b = xem(loai='ban')
    ok('tính theo bán được: đơn mới trừ ngay', (sp(b, 'A1')['ban'], sp(b, 'A1')['cuoi']) == (-6, 47) and all(cong(s) for s in b['ds']), sp(b, 'A1'))
    k = xem(kho=S)
    ok('lọc theo kho', k['chon'] == S and [so_cua(s) for s in k['ds']] == [(5, 0, 0, 0, 3, 0, 0, 0, 8)], k['ds'])
    ok('kho lạ thì xem mọi kho', xem(kho='la')['chon'] == '')
    h = xem(tu=ngay(-1), den=ngay(-1))
    ok('hôm qua: chỉ lần bán lúc 23:59:59, không so với tồn hiện tại', [so_cua(s) for s in h['ds']] == [(45, 0, 0, -1, 0, 0, 0, 0, 44)] and 'so_sanh' not in h, h['ds'])
    ok('cuối hôm qua bằng đầu hôm nay', h['so']['cuoi'] == d['so']['dau'])
    ok('tìm không dấu theo tên, màu', xem(q='ao a1 do')['tong'] == 1 and xem(q='không có')['tong'] == 0 and xem(q='không có')['so'] == d['so'])
    p = xem(xem='het', trang=9, moi_trang=10)
    ok('phân trang ở máy chủ, tổng cộng của mọi trang', (p['trang'], len(p['ds'])) == (5, 3) and p['tong_cong'] == e['tong_cong'])
    ok('chặn ngày sai', [lay(**q)[0] for q in (dict(den=ngay(1)), dict(tu=ngay(0), den=ngay(-1)), dict(tu=ngay(-92)), dict(tu='x'), dict(loai='la'), dict(xem='la'))] == [400] * 6 and lay(tu=ngay(-91))[0] == 200)

    # ---------- Giữ số trong bộ nhớ ----------
    n = len(so.lan())
    xem(), xem(q='a1'), xem(kho=H), xem(tu=ngay(-1), den=ngay(-1))
    ok('xem lại trong một phút không hỏi POS Cake nữa', len(so.lan()) == n, len(so.lan()) - n)

    # ---------- So với tồn CRM ----------
    ok('mới lấy xong thì khớp cả hai cách tính', all(x['so_sanh']['so'] == 0 and x['so_sanh']['da_so'] == 86 and x['so_sanh']['luc'] for x in (d, b)), (d['so_sanh'], b['so_sanh']))
    t.sql("UPDATE pos_ton SET that=that+7 WHERE bt='v-B1-T' AND kho=?", H)
    c = xem()['so_sanh']
    ok('lệch: nêu mẫu, kho, hai con số', c['so'] == 1 and {k: c['ds'][0][k] for k in ('ma', 'kho', 'pos', 'crm')} == {'ma': 'B1-T', 'kho': 'Kho Hà Nội', 'pos': 15, 'crm': 22} and xem(loai='ban')['so_sanh']['so'] == 0, c)
    t.sql("UPDATE pos_ton SET an=1 WHERE bt='v-B1-T'")
    ok('mẫu khóa không được xem số thì không so', xem()['so_sanh']['so'] == 0)
    t.sql("UPDATE pos_ton SET an=0 WHERE bt='v-B1-T'")
    so.ghi('v-B1-T', H, giay(0, 0), 'sell_export', -1)
    so.cap_nhat()
    time.sleep(1.1)  # giờ lấy số ghi tới giây
    st, m = ql.post('pos/kho/xnt/lay_lai')
    for _ in range(100):
        r = ql.get('pos/kho/xnt/lay_lai', moc=m.get('moc', 0))[1]
        if r.get('xong'):
            break
        time.sleep(.1)
    c = xem()
    ok('lấy lại số: CRM đọc ngay không chờ 10 phút, báo cáo cũng hỏi lại', st == 200 and r['xong'] and not r['loi'] and c['so_sanh']['so'] == 0 and sp(c, 'B1')['cuoi'] == 14 and c['so_sanh']['luc'] > d['so_sanh']['luc'], (r, c['so_sanh']))

    # ---------- POS Cake cộng không khớp ----------
    so.sua = lambda r, w: {**r, 'end_inventory': r['end_inventory'] + 1} if r['id'] == 'v-N3-T' and w == H else r
    c = xem(tu=ngay(-2))
    ok('POS Cake tự cộng không khớp thì nêu ra', c['so_lech_cong'] == 1 and {k: c['lech_cong'][0][k] for k in ('ma', 'kho', 'tinh', 'cuoi')} == {'ma': 'N3-T', 'kho': 'Kho Hà Nội', 'tinh': 20, 'cuoi': 21}, c['lech_cong'])
    so.sua = lambda r, w: {k: v for k, v in r.items() if k != 'total_export'}
    c = xem(tu=ngay(-3))
    ok('thiếu ô thì báo lỗi, không coi là 0', 'không đọc được' in c['loi'] and c['ds'] == [] and c['co'], c)
    so.sua = None

    # ---------- Quyền, lỗi ----------
    ok('sale xem được, chưa đăng nhập thì không', lay(s1)[0] == 200 and lay(t.la)[0] == 401 and t.la.post('pos/kho/xnt/lay_lai')[0] == 401)
    vt = t.sql("SELECT quyen FROM vai_tro WHERE id='sale'")[0][0]
    t.sql("UPDATE vai_tro SET quyen='[\"khach\",\"ghi\"]' WHERE id='sale'")
    ok('không có quyền xem tồn kho thì bị chặn', [lay(s1)[0], s1.post('pos/kho/xnt/lay_lai')[0], s1.get('pos/kho/xnt/lay_lai', moc=1)[0]] == [403] * 3)
    t.sql("UPDATE vai_tro SET quyen=? WHERE id='sale'", vt)
    so.loi = {'success': False, 'error_code': 105}
    c, n = xem(tu=ngay(-4)), len(so.lan())
    ok('khóa thiếu quyền: nói rõ phải làm gì, hỏi lại không gọi dồn', 'cấp quyền' in c['loi'] and c['co'] and len(c['kho']) == 2 and xem(tu=ngay(-4))['loi'] == c['loi'] and len(so.lan()) == n, c)
    ok('màn Tồn kho và kết nối không bị ảnh hưởng', ql.get('pos/kho')[1]['co'] and not ql.get('nguon/pancake')[1]['dung'])
    so.loi = None

    # ---------- Gọi mạng không giữ chỗ người khác ----------
    so.cham, kq = 3, []  # bị giữ chỗ thì chờ ít nhất 2,6 giây; mốc 2 giây bên dưới tách được với máy chỉ đang bận
    ds = [threading.Thread(target=lambda i=i: kq.append(type(ql)(t.port)) or setattr(kq[-1], 'ck', ql.ck) or lay(kq[-1], tu=ngay(-5 - i % 2))) for i in range(20)]
    for x in ds:
        x.start()
    time.sleep(.4)
    dau = time.monotonic()
    st = [ql.get('pos/kho')[0], ql.post('khach/luu', name='Khách lúc chờ', phone='0912345678')[0]]
    lau = time.monotonic() - dau
    for x in ds:
        x.join()
    so.cham = 0
    ok('20 người chờ POS Cake thì người khác vẫn đọc, ghi ngay', st == [200, 200] and lau < 2, (st, lau))

    if os.environ.get('POS_XNT_GIU'):  # giữ máy chủ thử để xem giao diện: ghi cổng, cookie rồi chờ tới khi xóa tệp đó
        t.sql("UPDATE pos_ton SET that=that+7 WHERE bt='v-B1-T'")
        with open(os.environ['POS_XNT_GIU'], 'w', encoding='utf-8') as f:
            json.dump({'port': t.port, 'mk': t.mk}, f)
        while os.path.exists(os.environ['POS_XNT_GIU']):
            time.sleep(.5)

    ql.post('nguon/pancake/tat')
    c = xem()
    ok('tắt kết nối: báo rõ, không gọi POS Cake', not c['bat'] and not c['co'] and c['ds'] == [] and ql.post('pos/kho/xnt/lay_lai')[0] == 400, c)
    ok('không gửi lệnh ghi nào lên POS Cake', not any(g[1] == 'POST' for g in gia.goi))
    gia.sv.shutdown()
