"""Cột Đẩy đơn: tình trạng từng đơn, đẩy tay đơn chỉ có trong CRM, đủ hai chiều với POS Cake giả, không sinh đơn trùng.
Giữ nguyên khai báo POS Cake của dự án đang kiểm, để biết bật lên ở đúng dự án đó thì chạy ra sao."""
import json
import os
import shutil
import subprocess

from .pancake import G, don_gia, mon
from .pos_di import Ban, cung_luc
from .pos_gia_ghi import GiaGhi, cho, cho_phep, noi_day

AO = [dict(ma='AO', so_luong=1, mau_sac='Đỏ', size='M')]
JS = """const fs = require('fs'), vm = require('vm'), [tep, ngoai, don] = process.argv.slice(2);
const App = { meta: { don_ngoai: JSON.parse(ngoai) }, dayBat: () => true };
vm.runInNewContext(fs.readFileSync(tep, 'utf8'), { App });
const d = JSON.parse(don); console.log(JSON.stringify([App.tinhDay(d), App.dayTay(d)]));"""


def o_day(ngoai, d):
    """[cột Đẩy đơn, có nút đẩy không] mà màn hình tính cho đơn d. None nếu máy không có Node."""
    node = shutil.which('node')
    if not node:
        return None
    tep = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js', 'di-don.js')
    r = subprocess.run([node, '-', tep, json.dumps(ngoai), json.dumps(d)], input=JS, capture_output=True, text=True, encoding='utf-8', timeout=60)
    return json.loads(r.stdout) if r.returncode == 0 else r.stderr[-400:]


def kiem(t):
    ok, ql, s1, s2, q = t.ok, t.ql, t.s1, t.s2, t.sql
    if not cho_phep(t):
        ok('dự án không khai: không đẩy tay được', ql.post('dong-bo/dua_len', ids=[1])[0] in (400, 403, 404))
        return
    gia = GiaGhi()
    gia.them_bt('AO', 'Đỏ', 'M', ton=100)
    b = Ban(t, gia)

    def len_crm():
        c, sdt = b.khach()
        st, d = t.don(c, s1, phone=sdt, receiver=f'Nhận {b.so}', dong=AO)
        ok('lên đơn khi tạm tắt kết nối', st == 200, d)
        return d['id']
    ve = don_gia(gia, '0933000009', 0, [mon('x', is_bonus_product=False)])
    lay = noi_day(t, gia, day=False, that=True)
    q("UPDATE san_pham SET gia=100000, gia_duyet=1 WHERE ma='AO'")
    ql.post(G + '/tat')  # nối rồi thì không lên đơn ở CRM được, nên các đơn chỉ có trong CRM phải lên lúc tạm tắt
    don = {k: len_crm() for k in ('thuong', 'doi', 'tay', 'mat', 'huy', 'cu', 'lau', 'vd', 'loai', 'gop')}
    sdt, tong, ship = b.crm(don['gop'], 'phone,total,ship')  # đơn này cũng đã có ở POS Cake: lượt lấy về gắn vào đơn có sẵn
    da_co = don_gia(gia, sdt, 0, [mon('AO-Đỏ-M', gia=tong - ship, is_bonus_product=False)], tao=-1)
    da_co.update(total_discount=0, shipping_fee=ship, cod=tong)
    ok('nối lại', ql.post(G + '/bat', shop='77', ngay=30)[0] == 200)
    lay()
    dua = lambda *ids, m=s1: m.post('dong-bo/dua_len', ids=list(ids))
    tt = lambda oid, m=ql: next(iter(m.get('dong-bo/tt', ids=oid)[1].get('ds') or []), {})
    vi = lambda oid, **k: (dua(oid, **k)[1].get('bo_qua') or [{}])[0].get('vi', '')
    gui = lambda oid: [n for n in gia.lenh('tao') if n['than'].get('custom_id', '').startswith(f'CRM{oid}-')]

    def dang_tat():
        n = ql.get('meta')[1]['don_ngoai']
        ok('màn hình biết dự án có chiều đẩy và đang tắt', n.get('day') is False, n)
        st, d = dua(don['thuong'])
        ok('đang tắt thì không đẩy, nói ai bật', st == 400 and 'đang tắt' in d['loi'], d)
        o = b.theo_pos(ve)
        r = ql.post('dong-bo/so', ids=[o])[1]['ds'][0]
        ok('đang tắt vẫn so được hai bên', r['ma_pos'] == str(ve['id']) and r['o'], r)
        ok('tình trạng: đơn POS có mã, đơn CRM chưa có', tt(o)['ma_ngoai'] == str(ve['id']) and (tt(don['thuong'])['nguon'], 'day' in tt(don['thuong'])) == ('', False))
        ok('tắt: không lệnh ghi nào, không có việc đẩy', not gia.lenh() and not q('SELECT 1 FROM pos_day'))

    def bat():
        ok('bật', ql.post('dong-bo/bat', bat=True, kho='kho-a')[0] == 200)
        ok('bật rồi đơn cũ vẫn đứng yên', not cho(gia.lenh, 1.5) and not q('SELECT 1 FROM pos_day'))

    def da_gan():
        o, ngoai = don['gop'], ql.get('meta')[1]['don_ngoai']
        ds = {d['id']: d for d in ql.get('don')[1]['ds']}
        ok('đơn đã gắn với đơn POS Cake: máy chủ không đẩy nữa', vi(o) == 'Đơn đã có ở POS Cake' and b.crm(o, 'ma_ngoai') == str(da_co['id']), (vi(o), ds.get(o)))
        n, kia = o_day(ngoai, ds[o]), o_day(ngoai, ds[don['thuong']])
        ok('màn hình: đơn đã gắn thì hiện mã POS Cake, không mời đẩy', n is None or n[0][0] == 'xong' and str(da_co['id']) in n[0][3] and n[1] is False, n)
        ok('màn hình: đơn chưa sang thì có nút đẩy', kia is None or kia[0][0] == 'chua' and kia[1] is True, kia)

    def day_tay():
        o = don['thuong']
        ok('sale khác không đẩy, không xem được đơn này', 'xong' in dua(o, m=s2)[1] and not dua(o, m=s2)[1]['xong'] and not tt(o, s2) and not gia.lenh())
        kq = cung_luc(*[lambda: dua(o)] * 3)
        ok('ba người bấm cùng lúc: một lần được nhận', sorted(len(d['xong']) for _, d in kq) == [0, 0, 1], kq)
        ok('đơn đã sang, đúng một lệnh tạo', b.sang(o) and len(gui(o)) == 1, b.day(o))
        p = b.pos(o)
        ok('bảng đơn thấy mã và tình trạng', (tt(o)['nguon'], tt(o)['ma_ngoai'], tt(o)['day']['tt']) == ('pancake', str(p['id']), 'xong'), tt(o))
        ok('đẩy lại đơn đã sang thì từ chối', vi(o) == 'Đơn đã có ở POS Cake', vi(o))
        lay(True)
        ok('kéo về không sinh thêm đơn ở CRM', q('SELECT COUNT(*) FROM orders WHERE ma_ngoai=?', str(p['id']))[0][0] == 1)

    def hai_chieu():
        o = don['doi']
        ok('đẩy đơn', dua(o)[1]['xong'] == [o] and b.sang(o), b.day(o))
        st, d = s1.post('don/sua', id=o, address='8 Phố Sửa Ở CRM')
        ok('CRM sửa địa chỉ, POS Cake đổi theo', st == 200 and cho(lambda: '8 Phố Sửa Ở CRM' in str(b.pos(o)['shipping_address'])), d)
        b.sang(o)
        gia.doi(b.pos(o), note='Ghi ở POS')
        lay()
        ok('POS Cake sửa ghi chú, CRM đổi theo', b.crm(o, 'note') == 'Ghi ở POS', b.crm(o, 'note'))
        gia.doi(b.pos(o), status=2)
        lay()
        ok('POS Cake gửi hàng, CRM đổi trạng thái', b.crm(o) == 'Đang giao', b.crm(o))
        ok('vẫn một lệnh tạo', len(gui(o)) == 1)

    def da_len_tay():
        o = don['tay']
        sdt, tong, ship = b.crm(o, 'phone,total,ship')
        d1 = don_gia(gia, sdt, 0, [mon('AO-Đỏ-M', gia=tong - ship, is_bonus_product=False)], tao=-1)
        d1.update(total_discount=0, shipping_fee=ship, cod=tong, bill_phone_number=sdt)
        dua(o)
        v = cho(lambda: b.day(o)[1] == 'loi' and b.day(o))
        ok('nhân viên đã lên tay ở POS Cake: dừng, nói rõ đơn nào, không tạo', v and str(d1['id']) in v[2] and not gui(o) and tt(o)['day']['giong'], b.day(o))
        ok('đang lỗi thì đẩy tay không chen vào', 'Gửi lại' in vi(o), vi(o))
        ok('xác nhận là đơn khác thì mới gửi, một lần', s1.post('dong-bo/khong_phai', ids=[o])[1]['xong'] == [o] and b.sang(o) and len(gui(o)) == 1, b.day(o))

    def mat_mang():
        o = don['mat']
        gia.mat_tra_loi = 1
        dua(o)
        cho(lambda: gui(o))
        ok('POS Cake nhận mà mất trả lời: tự tìm lại, không gửi lần hai', cho(lambda: (s1.post('dong-bo/gui_lai', ids=[o]), b.day(o)[1] == 'xong')[1], 40) and len(gui(o)) == 1
           and sum(1 for p in gia.don if str(p.get('custom_id') or '').startswith(f'CRM{o}-')) == 1, (b.day(o), len(gui(o))))

    def tu_choi():
        q("UPDATE orders SET status='Hủy đơn' WHERE id=?", don['huy'])
        q('UPDATE orders SET cu=1 WHERE id=?', don['cu'])
        q("UPDATE orders SET created='2020-01-01T08:00:00' WHERE id=?", don['lau'])
        q("UPDATE orders SET ma_vd='VD1' WHERE id=?", don['vd'])
        q("UPDATE orders SET loai='Đổi' WHERE id=?", don['loai'])
        ly = {k: vi(don[k]) for k in ('huy', 'cu', 'lau', 'vd', 'loai')}
        ok('đơn hủy, đơn cũ, quá lâu, có mã vận đơn, đơn đổi: từ chối kèm lý do', all(ly.values()) and len(set(ly.values())) == 5 and not q('SELECT 1 FROM pos_day WHERE order_id IN(SELECT value FROM json_each(?))', str([don[k] for k in ly])), ly)
        ok('không có đơn, quá 20 đơn, thiếu danh sách', vi(99999) and dua(*range(1, 23))[0] == dua()[0] == s1.get('dong-bo/tt')[0] == 400)

    def bo_roi_day_lai():
        gia.tu_choi = {'tao': 'Kho đang khóa sổ'}
        o = b.len(cho_sang=False)
        ok('đơn lỗi có lý do trên bảng', cho(lambda: tt(o)['day']['tt'] == 'loi') and 'Kho đang khóa sổ' in tt(o)['day']['loi'], tt(o))
        gia.tu_choi = ''
        ok('bỏ việc đẩy thì thành đơn chỉ có trong CRM', ql.post('dong-bo/bo', ids=[o])[1]['xong'] == [o] and 'day' not in tt(o))
        n = len(gui(o))
        ok('đẩy tay lại được', dua(o)[1]['xong'] == [o] and b.sang(o) and len(gui(o)) == n + 1, b.day(o))
        ql.post('dong-bo/bat', bat=False)
        ok('tắt lại thì hết đẩy', dua(don['huy'])[0] == 400)
    b.chay(dang_tat, bat, da_gan, day_tay, hai_chieu, da_len_tay, mat_mang, tu_choi, bo_roi_day_lai)
    gia.sv.shutdown()
