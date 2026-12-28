"""Đi đơn (gửi hãng vận chuyển) từ CRM qua POS Cake, thử với POS Cake giả. Kiểm theo hành vi, qua HTTP."""
import json
import threading
import time
import traceback

from .pancake import KHOA, don_gia, mo_may, mon
from .pos_gia_ghi import GiaGhi, cho, cho_phep, noi_day

BT = 'v-AO-Đỏ-M'
NUT = dict(mat_tra_loi=0, loi_500=0, loi_500_nhan=0, tu_choi='', khong_quyen_ghi=False, cham=0, cham_truoc=0, tre_tim=0, tre_ds=0, ma_vd_tre=0, hang_tu_choi='', hang_loi_ngay=False, giam_web_mat=False, tt_sau_sap=None)


class Ban:
    """Các thao tác dùng chung cho hai bài pos_di và dong_bo."""
    def __init__(self, t, gia):
        self.t, self.gia, self.so = t, gia, 0

    def khach(self, m=None):
        self.so += 1
        sdt = f'09123{self.so:05d}'
        return self.t.khach(m or self.t.s1, name=f'Khách Đẩy {self.so}', phone=sdt), sdt

    def len(self, sl=1, m=None, cho_sang=True, **k):
        """Lên một đơn ở CRM, chờ nó sang POS. -> số đơn CRM"""
        c, sdt = self.khach(m)
        st, d = self.t.don(c, m, **{**dict(phone=sdt, receiver=f'Nhận {self.so}', dong=[dict(ma='AO', so_luong=sl, mau_sac='Đỏ', size='M')]), **k})
        self.t.ok('lên đơn ở CRM', st == 200, d)
        oid = d.get('id')
        if cho_sang:
            self.t.ok('đơn đã sang POS', self.sang(oid), self.day(oid))
        return oid

    def day(self, oid):
        """(việc, tình trạng, lỗi) của việc đẩy đơn."""
        r = self.t.sql('SELECT viec,tt,loi FROM pos_day WHERE order_id=?', oid)
        return r[0] if r else ('', '', '')

    def sang(self, oid, giay=20):
        return cho(lambda: self.day(oid)[1] == 'xong' and self.pos(oid), giay)

    def crm(self, oid, cot='status'):
        r = self.t.sql(f'SELECT {cot} FROM orders WHERE id=?', oid)
        return (r[0][0] if len(r[0]) == 1 else r[0]) if r else None

    def pos(self, oid):
        """Đơn ở POS giả ứng với đơn CRM."""
        ma = self.crm(oid, 'ma_ngoai')
        return self.gia.tim(ma) if ma else None

    def theo_pos(self, o):
        """Số đơn CRM ứng với đơn POS."""
        r = self.t.sql("SELECT id FROM orders WHERE nguon='pancake' AND ma_ngoai=?", str(o['id']))
        return r[0][0] if r else None

    def sap(self, oid):
        """Các lệnh gửi hãng của một đơn."""
        o = self.pos(oid) or {}
        return [n for n in self.gia.lenh('sap') if n['duong'].rsplit('/', 1)[-1] in (str(o.get('id')), str(o.get('system_id')))]

    def nghi(self):
        """Trả mọi nút của POS giả về bình thường."""
        for k, v in NUT.items():
            setattr(self.gia, k, v)

    def chay(self, *phan):
        """Phần nào vỡ thì ghi lại rồi chạy tiếp phần sau."""
        for f in phan:
            self.nghi()
            try:
                f()
            except Exception:
                self.t.hong.append(f'{f.__name__} dừng giữa chừng: {traceback.format_exc()[-700:]}')
        self.nghi()


def cung_luc(*viec):
    """Chạy các việc cùng một lúc, trả kết quả theo thứ tự."""
    kq, cua = [None] * len(viec), threading.Barrier(len(viec))

    def lam(i, f):
        cua.wait()
        kq[i] = f()
    ds = [threading.Thread(target=lam, args=v) for v in enumerate(viec)]
    [x.start() for x in ds]
    [x.join() for x in ds]
    return kq


def _may(m):
    """Cùng người đó nhưng là một kết nối riêng, để gọi song song."""
    n = type(m)(m.port)
    n.ck = m.ck
    return n


def ids_cua(ds):
    return [o['id'] if isinstance(o, dict) else o for o in ds or []]


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    if not cho_phep(t):  # phần từ chối của dự án không cho phép nằm ở bài dong_bo
        ok('dự án không đẩy đơn thì không có nhà vận chuyển', ql.get('di-don/hang')[0] in (400, 403, 404) or not ql.get('di-don/hang')[1].get('bat'))
        return
    gia = GiaGhi()
    gia.them_bt('AO', 'Đỏ', 'M', ton=100)
    gia.them_bt('IT', 'Đen', 'S', ton=1)
    ngoai = {'giao': don_gia(gia, '0933000001', 3, [mon('x', is_bonus_product=False)], tao=-600), 'huy': don_gia(gia, '0933000002', 6, [mon('x', is_bonus_product=False)], tao=-600)}
    lay = noi_day(t, gia)
    # Đơn từ POS về sau khi bật: thiếu địa chỉ, đã có mã
    ngoai['thieu'] = don_gia(gia, '0933000003', 0, [mon('x', is_bonus_product=False)], shipping_address={})
    ngoai['co_ma'] = don_gia(gia, '0933000004', 0, [mon('x', is_bonus_product=False)], partner={'partner_id': 15, 'extend_code': 'SAN01', 'partner_name': 'J&T Express'})
    ngoai['cho'] = don_gia(gia, '0933000005', 0, [mon('x', is_bonus_product=False)])
    lay()
    b = Ban(t, gia)
    hang = lambda m=ql: m.get('di-don/hang')[1]
    H = {}

    def gui(oid, m=None, h='Viettel Post', tk=0):
        ids = oid if isinstance(oid, list) else [oid]
        return (m or s1).post('di-don/gui', ids=ids, hang=H[h]['id'], tk=H[h]['tk'][tk]['id'] if H[h]['tk'] else '')

    def tt(oid, m=None):
        st, d = (m or ql).get('di-don/tt', ids=oid)
        return next((r for r in (d.get('ds') or [] if st == 200 else []) if r['id'] == oid), {})

    def toi(oid, *mong, giay=25):
        """Chờ việc đi đơn tới một trong các tình trạng."""
        cho(lambda: tt(oid).get('tt') in mong, giay)
        return tt(oid)

    def cho_ma_ve(oid, giay=40):
        """Chờ tới khi có kết quả; đang chờ mã thì bấm kiểm lại, vì với POS giả CRM không tự hỏi."""
        def xem():
            r = tt(oid).get('tt')
            if r == 'cho_ma':
                ql.post('di-don/kiem', ids=[oid])
            return r in ('xong', 'loi')
        cho(xem, giay)
        return tt(oid)

    def nha_van_chuyen():
        st, d = ql.post('di-don/dong_bo')
        ok('đồng bộ hãng', st == 200, d)
        d = cho(lambda: (lambda x: x if len(x.get('hang') or []) == 3 else None)(hang())) or hang()
        ok('đúng khuôn', {'hang', 'luc', 'loi', 'mac', 'bat'} <= set(d) and d['bat'] is True and not d['loi'] and d['luc'], d)
        H.update({h['ten']: h for h in d['hang']})
        ok('đủ hãng và tài khoản như ở POS', {n: [k['ten'] for k in h['tk']] for n, h in H.items()} == {'Viettel Post': ['VTP kho chính', 'VTP kho phụ'], 'J&T Express': ['J&T chính'], 'Giao hàng tiết kiệm': []}, d['hang'])
        ok('nhân viên xem được hãng, không đồng bộ được', s1.get('di-don/hang')[0] == 200 and s1.post('di-don/dong_bo')[0] == 403 and t.la.get('di-don/hang')[0] == 401)

    def hang_bi_bo():
        jt = gia.hang.pop()
        ql.post('di-don/dong_bo')
        ok('hãng bỏ ở POS thì mất khỏi danh sách', cho(lambda: 'Giao hàng tiết kiệm' not in [h['ten'] for h in hang()['hang']]), hang()['hang'])
        oid = b.len()
        st, d = gui(oid, h='Giao hàng tiết kiệm')
        ok('hãng đã bỏ thì không gửi được', (st == 400 or not d.get('xong')) and not b.sap(oid), (st, d))
        st, d = s1.post('di-don/gui', ids=[oid], hang=H['Viettel Post']['id'], tk='99999')
        ok('tài khoản hãng lạ thì không gửi', (st == 400 or not d.get('xong')) and not b.sap(oid), (st, d))
        ok('không chọn hãng, danh sách rỗng', s1.post('di-don/gui', ids=[oid], hang='', tk='')[0] == 400 and s1.post('di-don/gui', ids=[], hang=H['Viettel Post']['id'], tk='')[0] == 400)
        gia.hang.append(jt)
        ql.post('di-don/dong_bo')
        ok('hãng có lại thì hiện lại', cho(lambda: len(hang()['hang']) == 3))
        that = gia.tra
        gia.tra = lambda p, q: (403, {'success': False, 'message': KHOA}, {}) if p.endswith('/partners') else that(p, q)
        st, d = ql.post('di-don/dong_bo')
        ok('đọc hãng hỏng: giữ danh sách cũ, có lời báo, không lộ khóa', len(hang()['hang']) == 3 and (d.get('loi') or hang()['loi']) and KHOA not in json.dumps([d, hang()]), (st, d))
        gia.tra = that
        ql.post('di-don/dong_bo')
        ok('đọc lại được thì hết báo lỗi', cho(lambda: not hang()['loi']), hang()['loi'])

    def mot_don():
        oid, ton = b.len(2), gia.ton(BT)
        st, d = s1.post('di-don/xem', ids=[oid])
        o = (d.get('duoc') or [{}])[0]
        ok('xem trước: đủ thông tin, chưa gửi gì', st == 200 and {'id', 'ten', 'sdt', 'dia_chi', 'tong', 'thu_ho', 'hang', 'thieu_hang'} <= set(o) and (o['id'], o['tong'], o['thu_ho'], o['thieu_hang']) == (oid, 530000, 530000, [])
           and not b.sap(oid) and not tt(oid), d)
        st, d = gui(oid, tk=1)
        ok('gửi: nhận đơn', st == 200 and ids_cua(d['xong']) == [oid] and not d['bo_qua'], d)
        r = toi(oid, 'xong', 'loi')
        ok('có mã vận đơn, tên hãng', r.get('tt') == 'xong' and r['ma_vd'] == b.pos(oid)['partner']['order_number_vtp'] and r['hang_ten'] == 'Viettel Post' and not r['loi'], r)
        ok('đơn CRM có mã vận đơn, hãng', b.crm(oid, 'ma_vd,van_chuyen') == (r.get('ma_vd'), 'Viettel Post'), b.crm(oid, 'ma_vd,van_chuyen'))
        p = b.pos(oid)
        ok('chọn hãng xong phí giao, thu hộ ở POS còn nguyên', (p['shipping_fee'], p['cod']) == (30000, 530000), (p['shipping_fee'], p['cod']))
        ok('POS nhận đúng hãng, đúng tài khoản', (str(p['partner']['partner_id']), str(p.get('shop_partner_id'))) == ('3', '32'), (p['partner'], p.get('shop_partner_id')))
        ok('nhớ hãng, tài khoản vừa dùng', (str(hang(s1)['mac'].get('hang')), str(hang(s1)['mac'].get('tk'))) == ('3', '32'), hang(s1)['mac'])
        d = next((o for o in s1.get('don')[1]['ds'] if o['id'] == oid), {})
        ok('danh sách đơn mang nhãn đi đơn', d.get('di', {}).get('tt') == 'xong' and d['di'].get('ma_vd') == r.get('ma_vd'), d.get('di'))
        ok('đi đơn không trừ kho, đơn vẫn Chờ giao', gia.ton(BT) == ton and b.crm(oid) == 'Chờ giao' and p['status'] == 0, (gia.ton(BT), b.crm(oid), p['status']))
        n = len(gia.lenh())
        st, d = gui(oid)
        ok('đơn đã có mã: không gửi lại, có lý do', not d.get('xong') and d['bo_qua'][0]['vi'] and not cho(lambda: len(gia.lenh()) > n, 2) and gia.so_van_don(p['id']) == 1, d)
        x = s1.post('di-don/xem', ids=[oid])[1]
        ok('xem trước cũng bỏ qua đơn đã có mã', not x['duoc'] and x['bo_qua'][0]['vi'], x)

    def nhieu_don():
        ds = [b.len() for _ in range(6)]
        st, d = gui([*ds, ds[0]], h='J&T Express')
        ok('nhiều đơn một lượt, trùng số thì tính một', st == 200 and sorted(ids_cua(d['xong'])) == ds, d)
        kq = [toi(o, 'xong', 'loi', giay=40) for o in ds]
        ok('mỗi đơn một mã riêng', all(r.get('tt') == 'xong' for r in kq) and len({r['ma_vd'] for r in kq}) == 6, kq)
        ok('mỗi đơn đúng một lệnh gửi', [gia.so_van_don(b.pos(o)['id']) for o in ds] == [1] * 6)
        r = ql.get('di-don/tt', ids=','.join(map(str, ds)))[1]['ds']
        ok('hỏi tình trạng nhiều đơn một lần', sorted(x['id'] for x in r) == ds and all({'id', 'tt', 'hang', 'hang_ten', 'ma_vd', 'loi', 'luc'} <= set(x) for x in r), r[:1])

    def bam_hai_lan():
        a, c = b.len(), b.len()
        gia.cham = .4
        kq = cung_luc(*(lambda m=_may(s1): gui(a, m) for _ in range(4)))
        ok('bấm nhiều lần cùng lúc không hỏng', all(st in (200, 400, 409) for st, _ in kq), kq)
        kq = cung_luc(lambda: gui(c, s1), lambda: gui(c, ql, h='J&T Express'))
        ok('hai người cùng bấm không hỏng', all(st in (200, 400, 409) for st, _ in kq), kq)
        for ten, oid in (('bấm nhiều lần', a), ('hai người cùng bấm', c)):
            r = toi(oid, 'xong', 'loi')
            ok(f'{ten}: một lệnh gửi, một vận đơn', r.get('tt') == 'xong' and len(b.sap(oid)) == 1 and gia.so_van_don(b.pos(oid)['id']) == 1, (r, len(b.sap(oid))))
        r = tt(c)
        ok('hai người chọn hai hãng: CRM và POS cùng một hãng', b.pos(c)['partner']['partner_name'] == r.get('hang_ten') == b.crm(c, 'van_chuyen'), (r, b.pos(c)['partner']))

    def mat_phan_hoi():
        for ten, nut in (('mất phản hồi', dict(mat_tra_loi={'sap': 1})), ('POS báo 500 sau khi đã nhận', dict(loi_500_nhan={'sap': 1})), ('mất phản hồi, mã về trễ', dict(mat_tra_loi={'sap': 1}, ma_vd_tre=2)),
                         ('mất phản hồi lúc chọn hãng', dict(mat_tra_loi={'sua': 1}))):
            b.nghi()
            oid = b.len()
            for k, v in nut.items():
                setattr(gia, k, v)
            gui(oid)
            r = cho_ma_ve(oid)
            if r.get('tt') == 'loi':  # được phép dừng ở lỗi, miễn người dùng bấm lại không ra vận đơn thứ hai
                gui(oid)
                r = cho_ma_ve(oid)
            ok(f'{ten}: có mã, chỉ một vận đơn', r.get('tt') == 'xong' and r['ma_vd'] and gia.so_van_don(b.pos(oid)['id']) == 1, (r, gia.so_van_don(b.pos(oid)['id'])))
        b.nghi()
        oid = b.len()
        gia.loi_500 = {'sap': 1}
        gui(oid)
        r = cho_ma_ve(oid, 16)
        ok('POS hỏng, chưa nhận: không báo xong bừa', r.get('tt') != 'xong' or r['ma_vd'] == b.pos(oid)['partner'].get('order_number_vtp') != '', r)
        if r.get('tt') != 'xong':
            gui(oid)
            cho_ma_ve(oid, 3)
            ok('chưa rõ kết quả mà bấm lại ngay: không gửi lần hai', len(b.sap(oid)) == 1, (r, tt(oid), [n['kq'] for n in b.sap(oid)]))
            t.sql('UPDATE pos_di SET gui=gui-700 WHERE order_id=? AND gui>0', oid)  # như đã qua hơn 10 phút
            gui(oid)
            r = cho_ma_ve(oid)
        ok('POS sống lại: bấm lại thì đi được, một vận đơn', r.get('tt') == 'xong' and gia.so_van_don(b.pos(oid)['id']) == 1, (r, gia.so_van_don(b.pos(oid)['id'])))

    def ma_ve_tre():
        oid = b.len()
        gia.ma_vd_tre = 6
        gui(oid)
        r = toi(oid, 'cho_ma', 'xong', 'loi')
        ok('mã chưa về thì hiện chờ mã', r.get('tt') == 'cho_ma' and not r['ma_vd'] and not b.crm(oid, 'ma_vd'), r)
        st, d = gui(oid)
        ok('đang chờ mã thì không gửi lần nữa', not d.get('xong') and len(b.sap(oid)) == 1, d)
        hen = t.sql('SELECT hen FROM pos_di WHERE order_id=?', oid)[0][0] - int(time.time())
        ok('đã hẹn tự hỏi lại trong vòng một phút', 0 < hen + 5 <= 65, hen)  # với POS giả CRM không tự hỏi theo giờ, chỉ soi được lịch hẹn
        r = cho_ma_ve(oid)
        ok('bấm kiểm lại thì có mã, vẫn một vận đơn', r.get('tt') == 'xong' and b.crm(oid, 'ma_vd') == r['ma_vd'] and gia.so_van_don(b.pos(oid)['id']) == 1, r)
        # Mã về theo đường lấy đơn thường ngày
        oid = b.len()
        gia.ma_vd_tre = 10**6
        gui(oid)
        toi(oid, 'cho_ma')
        gia.doi(b.pos(oid), partner={**b.pos(oid)['partner'], 'extend_code': 'VETRE9'})
        lay()
        ok('mã về cùng lượt lấy đơn: đơn có mã, hết chờ', cho(lambda: tt(oid).get('tt') == 'xong', 20) and b.crm(oid, 'ma_vd') == tt(oid).get('ma_vd') == 'VETRE9', (tt(oid), b.crm(oid, 'ma_vd')))

    def hang_tu_choi():
        oid = b.len()
        gia.hang_tu_choi = 'Receiver ward is invalid'
        gui(oid)
        r = cho_ma_ve(oid)
        ok('hãng từ chối: báo lỗi kèm lý do của hãng', r.get('tt') == 'loi' and 'Receiver ward is invalid' in r['loi'] and not r['ma_vd'] and b.crm(oid) == 'Chờ giao', r)
        d = next((o for o in s1.get('don')[1]['ds'] if o['id'] == oid), {})
        ok('danh sách đơn hiện lỗi đi đơn', d.get('di', {}).get('tt') == 'loi' and d['di']['loi'], d.get('di'))
        gia.hang_tu_choi = ''
        st, d = gui(oid, h='J&T Express')
        r = cho_ma_ve(oid)
        ok('thử lại với hãng khác: có mã, hết lỗi', ids_cua(d.get('xong')) == [oid] and r.get('tt') == 'xong' and r['hang_ten'] == 'J&T Express' and not r['loi'], (d, r))
        oid = b.len()
        gia.tu_choi = {'sua': 'Partner is locked'}
        gui(oid)
        r = toi(oid, 'loi', 'xong')
        ok('POS không cho chọn hãng: báo lỗi, chưa gửi hãng', r.get('tt') == 'loi' and 'Partner is locked' in r['loi'] and not b.sap(oid), r)
        gia.tu_choi = {'sap': 'Shop chưa nối hãng 0912999888'}
        gui(oid)
        cho(lambda: b.sap(oid), 10)
        r = toi(oid, 'loi', 'xong')
        ok('POS từ chối lệnh gửi: có lý do, giấu số điện thoại', r.get('tt') == 'loi' and 'chưa nối hãng' in r['loi'] and '0912999888' not in r['loi'], r)
        gia.tu_choi = ''
        gui(oid)
        ok('hết từ chối thì gửi lại được', toi(oid, 'xong').get('tt') == 'xong' and gia.so_van_don(b.pos(oid)['id']) == 1, tt(oid))

    def co_ma_san():
        """POS đã có mã mà CRM chưa biết: nhận mã đó, không gửi nữa."""
        oid = b.len()
        gia.doi(b.pos(oid), partner={'partner_id': 15, 'partner_name': 'J&T Express', 'extend_code': 'TAY77'})
        gui(oid)
        r = toi(oid, 'xong', 'loi')
        ok('đơn đã đi ở POS: lấy mã đó, không gửi lần hai, không đổi hãng', r.get('tt') == 'xong' and r['ma_vd'] == 'TAY77' == b.crm(oid, 'ma_vd') and not b.sap(oid) and b.pos(oid)['partner']['partner_id'] == 15, (r, b.pos(oid)['partner']))
        c = b.theo_pos(ngoai['co_ma'])
        st, d = gui(c, ql)
        ok('đơn POS về đã có mã thì bỏ qua', c and not d.get('xong') and d['bo_qua'][0]['vi'] and not b.sap(c), d)

    def dang_day_do():
        gia.cham_truoc = 2
        oid = b.len(cho_sang=False)
        st, d = gui(oid)
        ok('đơn chưa kịp sang POS: nhận việc rồi chờ', st == 200 and ids_cua(d['xong']) == [oid] and not b.sap(oid), d)
        gia.cham_truoc = 0
        r = toi(oid, 'xong', 'loi', giay=40)
        loai = [n['loai'] for n in gia.lenh() if n['id'] == str((b.pos(oid) or {}).get('id'))]
        ok('đơn sang xong mới đi, đúng một đơn một vận đơn', r.get('tt') == 'xong' and loai[:1] == ['tao'] and loai.count('tao') == loai.count('sap') == 1, (r, loai))
        gia.tu_choi = {'tao': 'Kho đang khóa sổ'}
        oid = b.len(cho_sang=False)
        cho(lambda: b.day(oid)[1] == 'loi', 15)
        n = len(gia.lenh('sap'))
        st, d = gui(oid)
        r = toi(oid, 'xong', giay=3)
        ok('đơn không sang được POS thì không đi, không báo xong', r.get('tt') != 'xong' and len(gia.lenh('sap')) == n and (d.get('bo_qua') or r.get('tt')), (d, r))
        gia.tu_choi = ''
        ql.post('dong-bo/gui_lai', ids=[oid])
        ok('sửa xong thì đơn sang', b.sang(oid), b.day(oid))
        if tt(oid).get('tt') in (None, 'loi'):
            gui(oid)
        ok('rồi đi đơn được', toi(oid, 'xong', giay=40).get('tt') == 'xong' and len(b.sap(oid)) == 1, tt(oid))
        # Sửa địa chỉ rồi đi ngay: hãng phải nhận địa chỉ mới
        oid = b.len()
        gia.cham_truoc = 1
        ok('sửa địa chỉ khi còn Chờ giao', s1.post('don/sua', id=oid, address='99 Phố Mới')[0] == 200)
        gui(oid)
        toi(oid, 'xong', 'loi', giay=40)
        sua = [i for i, n in enumerate(gia.lenh()) if n['id'] == str(b.pos(oid)['id']) and n['loai'] == 'sua' and '99 Phố Mới' in json.dumps(n['than'], ensure_ascii=False)]
        sap = [i for i, n in enumerate(gia.lenh()) if n['id'] == str(b.pos(oid)['id']) and n['loai'] == 'sap']
        ok('sửa địa chỉ xong mới gửi hãng', sua and sap and sua[0] < sap[0] and tt(oid).get('tt') == 'xong', (sua, sap, tt(oid)))

    def bi_bo_qua():
        huy = b.len()
        ok('hủy đơn', s1.post('don/trang_thai', id=huy, status='Hủy đơn', reason='đổi ý')[0] == 200)
        ds = {'đã hủy ở CRM': huy, **{k: b.theo_pos(ngoai[v]) for k, v in (('đã giao', 'giao'), ('đã hủy', 'huy'), ('thiếu địa chỉ', 'thieu'))}}
        ok('các đơn mẫu đã về CRM', all(ds.values()), ds)
        n = len(gia.lenh('sap'))
        for duong in ('xem', 'gui'):
            st, d = ql.post('di-don/' + duong, ids=[*ds.values(), 99999], hang=H['Viettel Post']['id'], tk=H['Viettel Post']['tk'][0]['id'])
            bo = {o['id']: o['vi'] for o in d.get('bo_qua', [])}
            ok(f'{duong}: đơn hủy, đã giao, thiếu địa chỉ, không có đều bỏ qua kèm lý do', st == 200 and not d.get('xong') and not d.get('duoc') and set(bo) == {*ds.values(), 99999} and all(bo.values()), d)
            ok(f'{duong}: lý do nói đúng chuyện', 'địa chỉ' in bo.get(ds['thiếu địa chỉ'], '').lower() and bo.get(huy) != bo.get(ds['thiếu địa chỉ']), bo)
        ok('không có lệnh gửi nào', not cho(lambda: len(gia.lenh('sap')) > n, 2) and not tt(huy))
        ve = b.theo_pos(ngoai['cho'])
        gui(ve, ql)
        ok('đơn lên ở POS, còn chờ giao: đi được từ CRM', toi(ve, 'xong', 'loi').get('tt') == 'xong' and b.crm(ve, 'ma_vd'), tt(ve))

    def thieu_hang():
        oid = b.len(3, dong=[dict(ma='IT', so_luong=3, mau_sac='Đen', size='S')])
        d = s1.post('di-don/xem', ids=[oid])[1]
        ok('thiếu hàng: vẫn cho đi, có cảnh báo tên món', ids_cua(d.get('duoc')) == [oid] and d['duoc'][0]['thieu_hang'] and 'IT' in json.dumps(d['duoc'][0]['thieu_hang'], ensure_ascii=False), d)
        ok('khách chưa từng hoàn: hộp Đi đơn không nhắc', d['duoc'][0]['so_hoan'] is None, d)
        t.sql('INSERT OR REPLACE INTO pos_sdt(sdt,nhan,hoan,canh_bao,cap_nhat) SELECT c.phone,1,2,0,\'\' FROM orders o JOIN customers c ON c.id=o.customer_id WHERE o.id=?', oid)
        d = s1.post('di-don/xem', ids=[oid])[1]
        ok('số hay hoàn: chưa gọi xác nhận thì giữ lại', not d.get('duoc') and d['bo_qua'][0].get('chan') == 1, d)
        s1.post('don/goi', id=oid, tt='da_xac_nhan', ghi='')
        d = s1.post('di-don/xem', ids=[oid])[1]
        ok('số hay hoàn: gọi rồi thì cho đi, vẫn có cảnh báo', ids_cua(d.get('duoc')) == [oid] and (d['duoc'][0]['so_hoan'] or {}).get('canh_bao') == 2 and d['duoc'][0]['so_hoan']['hoan'] == 2, d)
        t.sql('DELETE FROM pos_sdt')

    def chot_thu_ho():
        """POS ghi thu hộ khác số CRM còn cần thu thì dừng: khách đã chuyển khoản không được bị thu thêm lần nữa."""
        def lech(ten, oid, cod, dung, can):
            gia.doi(b.pos(oid), cod=cod)
            n = len(gia.lenh())
            gui(oid)
            r = toi(oid, 'loi', 'xong')
            ok(f'{ten}: không ra lệnh gửi, chưa chọn hãng', r.get('tt') == 'loi' and not r['ma_vd'] and not b.sap(oid) and len(gia.lenh()) == n, (r, len(gia.lenh()) - n))
            ok(f'{ten}: lỗi nói rõ thu hộ, đủ số hai bên', 'thu hộ' in r.get('loi', '') and all(x in r['loi'] for x in can), r.get('loi'))
            gia.doi(b.pos(oid), cod=dung)
            gui(oid)
            r = toi(oid, 'loi', 'xong')
            ok(f'{ten}: sửa khớp rồi thì gửi được, hết lỗi, một vận đơn', r.get('tt') == 'xong' and r['ma_vd'] and not r['loi'] and gia.so_van_don(b.pos(oid)['id']) == 1 and b.pos(oid)['cod'] == dung, (r, b.pos(oid)['cod']))
        ck = b.len(2, pay='Chuyển khoản')
        ok('ghi nhận đã chuyển khoản', s1.post('don/thu_tien', id=ck)[0] == 200 and b.sang(ck) and cho(lambda: b.pos(ck)['transfer_money'] == 530000), b.pos(ck))
        lech('chuyển khoản đã thu, POS tính lại COD', ck, 530000, 0, ('530.000', ' 0'))
        cc = b.len(2, pay='Chuyển khoản')
        gui(cc)
        r = toi(cc, 'loi', 'xong')
        ok('chuyển khoản chưa thu: chưa gửi hãng, chỉ rõ phải làm gì', r.get('tt') == 'loi' and not b.sap(cc) and 'Đã thu tiền' in r['loi'], r)
        s1.post('don/thu_tien', id=cc)
        cho(lambda: b.pos(cc)['cod'] == 0 and b.day(cc)[1] == 'xong')
        gui(cc)
        r = toi(cc, 'xong')
        ok('ghi đã thu xong thì gửi được, hãng không thu tiền nữa', r.get('tt') == 'xong' and b.pos(cc)['cod'] == 0 and gia.so_van_don(b.pos(cc)['id']) == 1, r)
        lech('đơn COD, POS thu thiếu', b.len(2), 30000, 530000, ('30.000', '530.000'))
        lech('đơn COD, POS thu dư', b.len(2), 630000, 530000, ('630.000', '530.000'))
    def hang_tu_choi_ngay():
        oid = b.len()
        gia.hang_tu_choi, gia.hang_loi_ngay = 'Receiver ward is invalid', True
        gui(oid)
        r = toi(oid, 'loi', 'xong')
        ok('hãng từ chối ngay trong phản hồi: báo lý do', r.get('tt') == 'loi' and 'Receiver ward is invalid' in r['loi'] and not r['ma_vd'], r)

    def quyen():
        cua1, cua2 = b.len(), b.len(m=s2)
        for duong in ('xem', 'gui'):
            st, d = s2.post('di-don/' + duong, ids=[cua1], hang=H['Viettel Post']['id'], tk=H['Viettel Post']['tk'][0]['id'])
            ok(f'{duong}: đơn của khách người khác bị bỏ qua, không lộ tên, số', st == 200 and not d.get('xong') and not d.get('duoc') and d['bo_qua'][0]['id'] == cua1 and 'Nhận' not in json.dumps(d, ensure_ascii=False) and '09123' not in json.dumps(d), d)
        s2.post('di-don/kiem', ids=[cua1])
        ok('không có lệnh nào sang POS', not cho(lambda: b.sap(cua1), 1.5))
        gui([cua1, cua2], ql)
        ok('quản lý đi được đơn của cả hai', all(toi(o, 'xong', 'loi').get('tt') == 'xong' for o in (cua1, cua2)), (tt(cua1), tt(cua2)))
        ok('người khác không hỏi được tình trạng, mã vận đơn', [r['id'] for r in s2.get('di-don/tt', ids=f'{cua1},{cua2}')[1].get('ds', [])] == [cua2])
        ok('chưa đăng nhập thì chặn', t.la.post('di-don/gui', ids=[cua1])[0] == t.la.post('di-don/xem', ids=[cua1])[0] == t.la.get('di-don/tt', ids=cua1)[0] == 401)
        vt = t.sql("SELECT quyen FROM vai_tro WHERE id='sale'")[0][0]
        t.sql("UPDATE vai_tro SET quyen=? WHERE id='sale'", json.dumps([q for q in json.loads(vt) if q != 'don_tao']))
        ok('không có quyền lên đơn thì không đi đơn', [s1.post('di-don/' + p, ids=[cua1])[0] for p in ('xem', 'gui', 'kiem')] == [403] * 3)
        t.sql("UPDATE vai_tro SET quyen=? WHERE id='sale'", vt)

    def kho_tru_khi_gui():
        def ton_crm():
            c = json.loads(t.sql("SELECT value FROM settings WHERE key='nguon_pancake'")[0][0])  # coi như đã qua nhịp đọc kho
            c['phan']['kho']['thu'] = 0
            t.sql("UPDATE settings SET value=? WHERE key='nguon_pancake'", json.dumps(c, ensure_ascii=False))
            lay()
            return ql.get('pos/kho/ton', ma='AO')[1].get('ban')
        dau = ton_crm()
        oid = b.len(4)
        gui(oid)
        toi(oid, 'xong')
        ok('lên đơn, đi đơn: tồn không đổi ở cả hai nơi', gia.ton(BT) == dau == ton_crm() and dau, (dau, gia.ton(BT)))
        gia.doi(b.pos(oid), status=2)
        sau = ton_crm()
        ok('POS báo đã gửi hàng: tồn giảm đúng số món, đơn sang Đang giao', sau == dau - 4 and b.crm(oid) == 'Đang giao', (dau, sau, b.crm(oid)))
        ok('mã vận đơn còn nguyên', b.crm(oid, 'ma_vd') and tt(oid).get('tt') == 'xong', (b.crm(oid, 'ma_vd'), tt(oid)))

    def tat_giua_chung():
        """Máy tắt đột ngột ngay sau khi POS nhận lệnh gửi, CRM chưa kịp ghi gì."""
        oid = b.len()
        gia.cham = 4
        gui(oid)
        ok('lệnh gửi đã tới POS', cho(lambda: b.sap(oid)))
        t.sv.kill()
        t.sv.wait()
        gia.cham = 0
        cu = t.sql('SELECT tt,ma_vd FROM pos_di WHERE order_id=?', oid)
        mo_may(t, gia.goc, t.thu_da)
        r = cho_ma_ve(oid)
        ok('mở lại: tự đọc đơn ở POS, có mã, không gửi lần hai', cu and cu[0][0] != 'xong' and r.get('tt') == 'xong' and r['ma_vd'] and gia.so_van_don(b.pos(oid)['id']) == 1, (cu, r, gia.so_van_don(b.pos(oid)['id'])))
        oid = b.len()
        gia.cham = 4
        gui(oid)
        cho(lambda: any(n['loai'] == 'sua' and n['id'] == str(b.pos(oid)['id']) for n in gia.lenh()))
        t.sv.kill()
        t.sv.wait()
        gia.cham = 0
        mo_may(t, gia.goc, t.thu_da)
        r = cho_ma_ve(oid)
        ok('tắt lúc mới chọn hãng: mở lại thì đi tiếp hoặc báo lỗi, không kẹt', r.get('tt') in ('xong', 'loi') and gia.so_van_don(b.pos(oid)['id']) <= 1, r)

    def soi_lenh():
        ds = gia.lenh()
        ok('CRM không bao giờ tự đặt trạng thái đã gửi hàng', ds and not [n for n in ds if isinstance(n['than'], dict) and 'status' in n['than'] and n['than']['status'] not in ({'tao': (0,), 'sua': (6,)}.get(n['loai'], ()))], [n['than'].get('status') for n in ds if 'status' in (n['than'] or {})])
        ok('đi đơn không gửi lại món hàng', not [n for n in ds if n['loai'] == 'sua' and 'items' in (n['than'] or {})])
        ok('không có lệnh ghi lạ', not gia.lenh('khac'), gia.lenh('khac')[:2])
        ok('CRM không tự tạo khách, đơn trùng', t.sql("SELECT COUNT(*)-COUNT(DISTINCT ma_ngoai) FROM orders WHERE nguon='pancake'")[0][0] == 0)

    b.chay(nha_van_chuyen, hang_bi_bo, mot_don, nhieu_don, bam_hai_lan, mat_phan_hoi, ma_ve_tre, hang_tu_choi, co_ma_san, dang_day_do, bi_bo_qua, thieu_hang, chot_thu_ho, hang_tu_choi_ngay, quyen, kho_tru_khi_gui, tat_giua_chung, soi_lenh)
    gia.sv.shutdown()
