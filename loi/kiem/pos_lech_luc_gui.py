"""Nhân viên đổi tiền ở POS Cake đúng lúc CRM đang gửi một lệnh không đụng tới tiền: phải dừng, giữ số vừa đổi, không ra vận đơn. POS Cake tự tính lại combo thì vẫn trả đúng tiền.
Kèm: số việc bị bỏ khi tắt, và mốc tính Đã xác nhận khi tắt rồi bật lại kết nối."""
import json
import time

from .pos_di import Ban
from .pos_gia_ghi import GiaGhi, cho, cho_phep, noi_day

VUA = 'Đơn vừa được sửa ở POS Cake. So hai bên rồi chọn bản đúng'
COMBO = [{'combo_product_id': 9, 'quantity_combo_activated': 1}]


class G(GiaGhi):
    luc_doc = None  # (đuôi đường dẫn, lần thứ mấy, hàm): có người sửa ngay sau lần đọc đó, trước khi CRM kịp gửi

    def tra(self, p, q):
        r = super().tra(p, q)
        if self.luc_doc and p.endswith(self.luc_doc[0]):
            duoi, n, f = self.luc_doc
            self.luc_doc = (duoi, n - 1, f) if n > 1 else None
            if n == 1:
                f()
        return r


def kiem(t):
    ok, ql, s1, q = t.ok, t.ql, t.s1, t.sql
    if not cho_phep(t):
        return
    gia = G()
    gia.them_bt('AO', 'Đỏ', 'M', ton=1000)
    lay, b = noi_day(t, gia, that=True), Ban(t, gia)
    ok('bật đồng bộ', ql.post('dong-bo/xac_nhan', bat=True)[0] == 200)
    cau_hinh = lambda: json.loads(q("SELECT value FROM settings WHERE key='nguon_pancake_day'")[0][0])
    goi = lambda o, tt='da_xac_nhan': ql.post('don/goi', id=o, tt=tt, ghi='')
    xn = lambda o: (q('SELECT tt,loi FROM pos_xn WHERE order_id=?', o) or [('', '')])[0]
    di = lambda o: (q('SELECT tt,loi FROM pos_di WHERE order_id=?', o) or [('', '')])[0]
    lenh = lambda p: [n for n in gia.lenh('sua') if n['duong'].endswith(f"/{p['id']}")]
    # đường gửi: (bấm gì, đọc kết quả ở đâu)
    DUONG = {'sửa ghi chú': (lambda o: s1.post('don/sua', id=o, note='giao chiều'), lambda o: b.day(o)[1:3]),
             'báo Đã xác nhận': (goi, xn),
             'đi đơn': (lambda o: ql.post('di-don/gui', ids=[o], hang='15', tk='11'), di)}

    def doi(p, **k):
        gia.doi(p, **k)
        gia._tinh_tien(p)

    def giam_mon(p):
        p['items'][0]['discount_each_product'] = 40000
        doi(p)
    TIEN = {'phí giao': lambda p: doi(p, shipping_fee=60000), 'phụ thu': lambda p: doi(p, surcharge=20000), 'miễn phí giao': lambda p: doi(p, is_free_shipping=True),
            'giảm giá theo món': giam_mon, 'giảm giá cả đơn': lambda p: doi(p, total_discount=70000)}

    def moi(**k):
        o = b.len()
        p = b.pos(o)
        if k:
            doi(p, **k)
            lay()
        return o, p, b.crm(o, 'total')

    def lam(duong, o):
        bam, doc = DUONG[duong]
        bam(o)
        cho(lambda: doc(o)[0] in ('loi', 'xong'), 15)
        return tuple(doc(o))

    def doi_tien_luc_gui():
        for duong in DUONG:
            for ten, sua in TIEN.items():
                for giam in (0, 50000) if ten in ('phí giao', 'giảm giá cả đơn') else (0,):
                    o, p, tong = moi(**({'total_discount': giam} if giam else {}))
                    sau, n = [], len(lenh(p))
                    gia.sau_sua = lambda p: (sua(p), sau.append(p['cod']))
                    kq = lam(duong, o)
                    ok(f'{duong}, POS Cake vừa đổi {ten} (đang giảm {giam}): giữ số vừa đổi, báo người so', kq == ('loi', VUA) and sau == [p['cod']] and sau[0] != tong and len(lenh(p)) == n + 1, (kq, sau, p['cod'], tong, len(lenh(p)) - n))
                    ok(f'{duong}, {ten}: chưa ra vận đơn', gia.so_van_don(p['id']) == 0)
            lay()
            st, d = ql.post('dong-bo/lay', ids=[o])
            ok(f'{duong}: chọn bản POS Cake thì CRM theo đúng số mới', st == 200 and d['xong'] == [o] and b.crm(o, 'total') == p['cod'], (st, d, b.crm(o, 'total'), p['cod']))

    def so_dang_chu():
        o, p, tong = moi(total_discount=50000)
        gia.giam_web_mat, gia.sau_sua = True, lambda p: p.update(shipping_fee=str(p['shipping_fee']), total_discount=str(p['total_discount']))
        kq = lam('sửa ghi chú', o)
        ok('POS Cake tự bỏ giảm giá, trả số dạng chữ: không coi là có người sửa, trả lại đúng tiền', kq[0] == 'xong' and p['cod'] == tong, (kq, p['cod'], tong))

    def combo_tu_doi():
        ap, go = (lambda p: doi(p, activated_combo_products=COMBO, total_discount=60000)), lambda p: doi(p, activated_combo_products=[], total_discount=0)
        for duong in DUONG:
            for ten, truoc, sua in (('tự áp combo', {}, ap), ('tự gỡ combo', dict(activated_combo_products=COMBO, total_discount=60000), go),
                                    ('tính lại combo', dict(activated_combo_products=COMBO, total_discount=60000), lambda p: doi(p, activated_combo_products=[{**COMBO[0], 'combo_product_id': 8}], total_discount=45000))):
                o, p, tong = moi(**truoc)
                gia.sau_sua = sua
                kq = lam(duong, o)
                ok(f'{duong}, POS Cake {ten}: tự trả đúng tiền, không báo oan', kq == ('xong', '') and p['cod'] == tong == b.crm(o, 'total'), (kq, p['cod'], tong))
                if duong == 'đi đơn':
                    ok(f'{ten}: ra đúng một vận đơn', gia.so_van_don(p['id']) == 1)
            o, p, tong = moi()
            gia.sau_sua = lambda p: (ap(p), TIEN['phí giao'](p))
            kq = lam(duong, o)
            ok(f'{duong}, combo đổi mà phí giao cũng đổi: vẫn dừng', kq == ('loi', VUA) and p['shipping_fee'] == 60000 and gia.so_van_don(p['id']) == 0, (kq, p['shipping_fee']))

    def doi_giua_doc_va_gui():
        for lan, cho_nao in ((1, 'trước khi chọn hãng'), (2, 'sau khi chọn hãng')):
            for ten in ('phí giao', 'phụ thu', 'giảm giá theo món'):
                o, p, tong = moi()
                gia.luc_doc = ('carrier_push_log', lan, lambda: TIEN[ten](p))
                kq = lam('đi đơn', o)
                ok(f'đi đơn, {ten} đổi {cho_nao}: không ghi đè, chưa ra vận đơn', kq[0] == 'loi' and p['cod'] != tong and gia.so_van_don(p['id']) == 0, (kq, p['cod'], tong, gia.so_van_don(p['id'])))
        for duong in ('sửa ghi chú', 'báo Đã xác nhận'):
            for ten in ('giảm giá theo món', 'giảm giá cả đơn'):
                o, p, tong = moi()
                gia.luc_doc = (f"/orders/{p['id']}", 1, lambda: TIEN[ten](p))
                kq = lam(duong, o)
                ok(f'{duong}, {ten} đổi giữa lúc CRM đọc và gửi: giữ số vừa đổi, báo người so', kq == ('loi', VUA) and p['cod'] != tong, (kq, p['cod'], tong))
        o, p, _ = moi()
        gia.luc_doc = ('carrier_push_log', 1, lambda: gia.doi(p, partner={'partner_id': 15, 'partner_name': 'J&T Express', 'extend_code': None, 'system_created': True}, shop_partner_id=11))
        n = len(lenh(p))
        ql.post('di-don/gui', ids=[o], hang='15', tk='11')
        cho(lambda: di(o)[0] == 'cho_ma', 10)
        ok('có người vừa đẩy hãng ở POS Cake trong lúc CRM đọc: chỉ chờ mã, không gửi thêm lệnh nào', di(o)[0] == 'cho_ma' and gia.so_van_don(p['id']) == 0 and len(lenh(p)) == n, (di(o), gia.so_van_don(p['id']), len(lenh(p)) - n))
        q('DELETE FROM pos_di WHERE order_id=?', o)

    def so_viec_bi_bo():
        q('DELETE FROM pos_xn')
        chua_ro, bi_loi, chua_gui = b.len(), b.len(), b.len()
        gia.loi_500 = {'sua': 1}
        goi(chua_ro)
        cho(lambda: xn(chua_ro)[1])
        gia.tu_choi = {'sua': 'Đơn đang khóa'}
        goi(bi_loi), goi(chua_gui), cho(lambda: xn(bi_loi)[0] == xn(chua_gui)[0] == 'loi')
        for tt in ('loi', 'cho'):  # lệnh đã rời máy mà chưa rõ kết quả: giữ dòng để đọc lại, không phải việc bị bỏ
            q('UPDATE pos_xn SET tt=?, hen=? WHERE order_id=?', tt, int(time.time()) + 900, chua_ro)
            ok(f'lệnh đã gửi mà chưa rõ ({tt}): không đếm là việc sẽ bỏ', ql.get('dong-bo')[1]['xn_cho'] == 2, ql.get('dong-bo')[1]['xn_cho'])
        st, d = ql.post('dong-bo/xac_nhan', bat=False)
        con = q('SELECT order_id FROM pos_xn')
        ok('tắt: số việc báo đã bỏ đúng bằng số dòng mất đi, đơn chưa rõ còn lại để đọc', st == 200 and d['bo'] == 2 and con in ([(chua_ro,)], []) and q('SELECT COUNT(*) FROM nhat_ky WHERE chi_tiet LIKE ?', '%bỏ 2 việc đang chờ%')[0][0] == 1, (d, con))
        gia.tu_choi = ''
        ql.post('dong-bo/xac_nhan', bat=True)

    def bat_lai_ket_noi():
        moc = cau_hinh()['xn_tu']
        time.sleep(1.1)
        ok('kết nối đang chạy mà bấm Bật lần nữa: mốc giữ nguyên', ql.post('nguon/pancake/bat', shop='77', ngay=30)[0] == 200 and cau_hinh()['xn_tu'] == moc, (moc, cau_hinh()['xn_tu']))
        goi_tt = lambda o: (q('SELECT goi_tt FROM don_xl WHERE order_id=?', o) or [('chua',)])[0][0]
        trong, sau = b.len(), b.len()
        ql.post('nguon/pancake/tat')
        time.sleep(1.1)
        gia.doi(b.pos(trong), status=1)
        time.sleep(1.1)
        ok('bật lại kết nối', ql.post('nguon/pancake/bat', shop='77', ngay=30)[0] == 200 and cau_hinh()['xn_tu'] > moc and cau_hinh()['xn'] is True, cau_hinh())
        lay()
        ok('POS Cake xác nhận trong lúc tắt kết nối: CRM không tự ghi Đã xác nhận', goi_tt(trong) == 'chua', goi_tt(trong))
        time.sleep(1.1)
        gia.doi(b.pos(sau), status=1)
        lay()
        ok('xác nhận sau khi bật lại: CRM nhận', goi_tt(sau) == 'da_xac_nhan', goi_tt(sau))
    b.chay(doi_tien_luc_gui, so_dang_chu, combo_tu_doi, doi_giua_doc_va_gui, so_viec_bi_bo, bat_lai_ket_noi)
    gia.sv.shutdown()
