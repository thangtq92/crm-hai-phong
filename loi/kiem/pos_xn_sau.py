"""Đồng bộ Đã xác nhận với POS Cake, phần dễ mất tiền, dễ gửi nhầm: hai bên cùng sửa một lúc, khách hủy sau khi đã báo sang, đơn có từ trước lúc nối, tắt rồi bật lại, và nhãn trên màn."""
import json
import os
import re
import shutil
import subprocess

from .pancake import don_gia, mon, utc
from .pos_di import Ban, cung_luc
from .pos_gia_ghi import GiaGhi, cho, cho_phep, noi_day

XN, VUA = 'da_xac_nhan', 'Đơn vừa được sửa ở POS Cake. So hai bên rồi chọn bản đúng'
CANH = 'POS Cake vẫn ghi Đã xác nhận, kho có thể vẫn gửi. Hủy hoặc giữ đơn ở POS Cake'
WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web')
JS = """const fs = require('fs'), vm = require('vm'), [tep, ds] = process.argv.slice(2);
const html = (s, ...v) => String.raw({ raw: s }, ...v.map(x => x ?? '')), App = { meta: { don_ngoai: { ma: 'pancake', ten: 'POS Cake', day: true } }, dayBat: () => true };
vm.runInNewContext(fs.readFileSync(tep, 'utf8'), { App, html });
console.log(JSON.stringify(JSON.parse(ds).map(xn => { const d = { status: 'Chờ giao', xn }; return [App.nhanXn(d), App.nhanXnHep(d)]; })));"""


def man(ok):
    """Điện thoại chỉ báo khi hỏng hoặc cần người làm. Đơn bình thường, đơn đang tự chạy thì không thêm gì."""
    ok('danh sách trên điện thoại có gọi nhãn này', '${App.nhanXnHep?.(d) ?? \'\'}' in (chu := open(os.path.join(WEB, 'js', 'don.js'), encoding='utf-8').read()))
    ok('dự án không nối nơi bán không nạp di-don.js: màn Đơn hàng gọi nhãn phải chịu được lúc chưa có hàm', not re.search(r'App\.nhanXn(Hep)?\(', chu))
    if not shutil.which('node'):
        return print('  nhãn trên điện thoại: CHƯA thử, máy này không có Node')
    ds = [None, dict(tt='cho', loi=''), dict(tt='dang', loi=''), dict(tt='loi', loi='Đơn đang khóa'), dict(tt='canh', loi=CANH)]
    r = subprocess.run(['node', '-', os.path.join(WEB, 'js', 'di-don.js'), json.dumps(ds)], input=JS, capture_output=True, text=True, encoding='utf-8', timeout=60)
    kq = json.loads(r.stdout) if r.returncode == 0 else [[r.stderr[-400:]] * 2] * 5
    ok('điện thoại: đơn yên, đang gửi thì không có nhãn', [h for _, h in kq[:3]] == [''] * 3 and kq[0][0] == '' and 'Đang báo' in kq[1][0], kq[:3])
    ok('điện thoại: báo hỏng, kho có thể vẫn gửi thì hiện kèm lời', 'chưa đổi' in kq[3][1] and 'Đơn đang khóa' in kq[3][1] and CANH in kq[4][1] and CANH in kq[4][0], kq[3:])


def kiem(t):
    ok, ql, s1, s2, q = t.ok, t.ql, t.s1, t.s2, t.sql
    man(ok)
    if not cho_phep(t):
        return
    gia = GiaGhi()
    gia.them_bt('AO', 'Đỏ', 'M', ton=100)
    gia.them_bt('THEM'), gia.them_bt('QUA')
    lay, b = noi_day(t, gia, that=True), Ban(t, gia)
    q("UPDATE san_pham SET gia=100000, gia_duyet=1 WHERE ma='AO'")
    ok('bật đồng bộ', ql.post('dong-bo/xac_nhan', bat=True)[0] == 200)
    goi = lambda oid, tt=XN, m=ql: m.post('don/goi', id=oid, tt=tt, ghi='')
    kq = lambda oid: (q('SELECT goi_tt FROM don_xl WHERE order_id=?', oid) or [('chua',)])[0][0]
    xn = lambda oid: (q('SELECT tt,loi FROM pos_xn WHERE order_id=?', oid) or [('', '')])[0]
    lenh = lambda oid: [n for n in gia.lenh('sua') if n['duong'].endswith(f"/{b.pos(oid)['id']}")]
    nhan = lambda oid, m=ql: next(d for d in m.get('don')[1]['ds'] if d['id'] == oid).get('xn')
    thuc = b.len  # lên một đơn khác để đánh thức vòng đẩy
    mon_crm = lambda oid: q('SELECT ma,so_luong FROM don_dong WHERE order_id=? ORDER BY id', oid)

    def pos_ve(tt=0, tao=0, **k):
        o = don_gia(gia, f'09460{len(gia.don):05d}', tt, [mon('AO-Đỏ-M', gia=200000, is_bonus_product=False)], tao=tao, **k)
        lay()
        return o, b.theo_pos(o)

    def da_sang():
        """Một đơn đã xác nhận ở cả hai bên."""
        o = b.len()
        goi(o)
        ok('đơn đã xác nhận ở hai bên', cho(lambda: b.pos(o)['status'] == 1 and xn(o)[0] == 'xong'), xn(o))
        return o

    def them_mon_luc_gui():
        ca = {'thêm món': lambda p: gia.them_mon(p, 'v-THEM', gia=200000), 'thêm quà, mất giảm giá': lambda p: gia.them_mon(p, 'v-QUA', tang=True, total_discount=0)}  # POS Cake tự áp, gỡ combo: xem pos_lech_luc_gui
        for ten, sua in ca.items():
            p, c = pos_ve()
            tong, dong = b.crm(c, 'total'), mon_crm(c)
            gia.sau_sua = sua
            goi(c)
            cho(lambda: xn(c)[0] in ('loi', 'xong'))
            co = p['cod']
            ok(f'{ten} ở POS Cake đúng lúc CRM đang gửi: không sửa tiền, báo người so', xn(c) == ('loi', VUA) and len(lenh(c)) == 1 and co != tong and p['status'] == 1, (xn(c), len(lenh(c)), co, tong))
            lay()
            ok(f'{ten}: chưa chọn thì CRM giữ nguyên cả món lẫn tiền', (b.crm(c, 'total'), mon_crm(c)) == (tong, dong) and nhan(c) == dict(tt='loi', loi=VUA), (b.crm(c, 'total'), mon_crm(c), nhan(c)))
            st, d = ql.post('dong-bo/lay', ids=[c])
            thuc()
            ok(f'{ten}: chọn bản POS Cake thì đủ món, đúng tiền, hết báo', st == 200 and d['xong'] == [c] and b.crm(c, 'total') == p['cod'] == co and cho(lambda: nhan(c) is None), (st, d, b.crm(c, 'total'), p['cod'], nhan(c)))
        p, c = pos_ve()
        p['items'].append({**p['items'][0], 'quantity': 2, 'variation_info': {**p['items'][0]['variation_info'], 'retail_price': 150000}})
        gia.doi(p, total_price=500000, cod=520000)
        lay()
        gia.giam_web_mat, gia.sau_sua = True, lambda p: p['items'].reverse()
        goi(c)
        ok('chỉ đổi thứ tự món mà POS Cake tự bỏ giảm giá: vẫn trả lại đúng tiền', cho(lambda: xn(c)[0] in ('loi', 'xong')) and xn(c)[0] == 'xong' and p['cod'] == 520000 == b.crm(c, 'total'), (xn(c), p['cod']))

    def cho_sua_loi_day():
        o = b.len()
        gia.tu_choi = {'sua': 'Đơn đang khóa'}
        s1.post('don/sua', id=o, note='giao chiều')
        cho(lambda: b.day(o)[1] == 'loi')
        gia.tu_choi = ''
        r = goi(o)[1].get('xn')
        ok('đơn đang lỗi đẩy: nói rõ là chờ sửa lỗi đẩy đơn, không treo "đang báo"', r == nhan(o) and r['tt'] == 'loi' and 'lỗi đẩy đơn' in r['loi'] and 'Đơn đang khóa' in r['loi'] and not cho(lambda: b.pos(o)['status'], 1), r)
        s1.post('dong-bo/gui_lai', ids=[o])
        ok('sửa xong lỗi đẩy thì tự báo tiếp', cho(lambda: b.pos(o)['status'] == 1 and nhan(o) is None), (b.day(o), xn(o)))

    def don_truoc_luc_noi():
        ls = lambda phut: dict(status_history=[{'status': 1, 'updated_at': utc(phut)}])
        moi, cu, khong_ro = (pos_ve(tao=-600) for _ in range(3))
        ok('ba đơn này có từ trước lúc nối', all(b.crm(c, 'cu') == 1 for _, c in (moi, cu, khong_ro)))
        gia.doi(moi[0], status=1)
        cu[0].update(status=1, **ls(-60))
        khong_ro[0].update(status=1)
        gia.doi(cu[0]), gia.doi(khong_ro[0])
        lay()
        ok('đơn có trước lúc nối, POS Cake xác nhận sau khi bật: CRM nhận', kq(moi[1]) == XN, kq(moi[1]))
        ok('xác nhận từ trước khi bật, hoặc không rõ lúc nào: bỏ', (kq(cu[1]), kq(khong_ro[1])) == ('chua', 'chua'), (kq(cu[1]), kq(khong_ro[1])))
        p, c = pos_ve(tao=-600)
        goi(c)
        ok('chiều đi của đơn đó cũng sang', cho(lambda: p['status'] == 1), xn(c))

    def tu_het_khi_khop():
        p, c = pos_ve()
        gia.giam_web_mat, gia.mat_tra_loi = True, {'sua': 1}
        goi(c)
        cho(lambda: xn(c)[1])
        goi(c)
        ok('mất giảm giá: báo lệch tiền', cho(lambda: xn(c)[0] == 'loi') and 'Tổng tiền ở POS Cake đổi' in xn(c)[1], xn(c))
        gia.giam_web_mat = False
        gia.doi(p, note='chưa sửa tiền')
        lay()
        ok('hai bên còn lệch thì còn báo', nhan(c)['tt'] == 'loi', nhan(c))
        gia.doi(p, total_discount=10000), gia._tinh_tien(p)
        lay()
        ok('người sửa lại đúng tiền ở POS Cake: tự hết báo', nhan(c) is None and p['cod'] == b.crm(c, 'total') and not q('SELECT 1 FROM pos_giu WHERE order_id=? AND tong>=0', c), (nhan(c), xn(c)))
        p, c = pos_ve()
        gia.loi_500 = {'sua': 1}
        goi(c)
        cho(lambda: xn(c)[1])
        gia.doi(p, shipping_fee=35000), gia._tinh_tien(p)
        goi(c)
        ok('lệnh chưa tới nơi mà tiền đã khác: dừng', cho(lambda: xn(c)[0] == 'loi') and p['status'] == 0, xn(c))
        gia.doi(p, shipping_fee=30000), gia._tinh_tien(p)
        lay()
        ok('tiền khớp lại thì tự gửi tiếp, đúng một lần đổi bước', cho(lambda: p['status'] == 1 and nhan(c) is None), (xn(c), p['status']))

    def khach_huy_sau_khi_sang():
        for tt in ('khach_huy', 'khong_nghe', 'chua'):
            o = da_sang()
            n = len(lenh(o))
            r = goi(o, tt, s1)[1]
            ok(f'đã sang POS Cake rồi đổi thành {tt}: cảnh báo ngay ở câu trả lời, danh sách, chi tiết', r.get('xn') == nhan(o) == s1.get('don/xem', id=o)[1].get('xn') == dict(tt='canh', loi=CANH), (r.get('xn'), nhan(o)))
            ok('không tự kéo lùi, không hủy ở POS Cake', not cho(lambda: len(lenh(o)) > n, 1) and b.pos(o)['status'] == 1)
        ok('sale khác không đọc được cảnh báo của đơn này', s2.get('dong-bo/tt', ids=o)[1]['ds'] == [] and s2.get('don/xem', id=o)[0] in (403, 404) and goi(o, 'khach_huy', s2)[0] in (403, 404))
        gia.doi(b.pos(o), status=8)
        lay()
        ok('kho đang đóng hàng thì càng phải báo, nói đúng bước', nhan(o) == dict(tt='canh', loi=CANH.replace('Đã xác nhận', 'Đang đóng')), nhan(o))
        gia.doi(b.pos(o), status=2)
        lay()
        ok('đơn đã đi tiếp: hết cảnh báo', nhan(o) is None, nhan(o))
        o = da_sang()
        goi(o, 'khach_huy')
        goi(o)
        ok('CRM xác nhận lại: hết cảnh báo, không gửi thêm', nhan(o) is None and not cho(lambda: len(lenh(o)) > 1, 1), nhan(o))
        goi(o, 'khach_huy')
        gia.doi(b.pos(o), status=6)
        lay()
        ok('POS Cake hủy: hết cảnh báo', nhan(o) is None and b.crm(o) == 'Hủy đơn', nhan(o))
        o = da_sang()
        goi(o, 'khach_huy')
        gia.doi(b.pos(o), status=0)
        lay()
        ok('POS Cake kéo lùi về Mới: hết cảnh báo, CRM giữ nguyên kết quả', nhan(o) is None and kq(o) == 'khach_huy', (nhan(o), kq(o)))
        o = da_sang()
        gia.doi(b.pos(o), status=0)
        lay()
        ok('POS Cake kéo lùi đơn đang Đã xác nhận: CRM giữ nguyên', kq(o) == XN and nhan(o) is None, (kq(o), nhan(o)))
        p, c = pos_ve()
        goi(c, 'khach_huy')
        ok('khách hủy khi POS Cake chưa xác nhận: đơn bình thường, không cảnh báo', nhan(c) is None, nhan(c))

    def hai_nguoi_mot_luc():
        o = b.len()
        gia.cham_truoc = 1.5
        goi(o)
        cho(lambda: lenh(o))
        goi(o, 'khach_huy', s1)
        gia.cham_truoc = 0
        ok('người khác ghi khách hủy lúc lệnh đang bay: sang rồi thì cảnh báo', cho(lambda: (nhan(o) or {}).get('tt') == 'canh') and b.pos(o)['status'] == 1 and kq(o) == 'khach_huy', (nhan(o), kq(o)))
        for _ in range(4):
            o = b.len()
            cung_luc(lambda: goi(o), lambda: goi(o, 'khach_huy', s1))
            cho(lambda: xn(o)[0] in ('', 'xong'))
            n, dung = nhan(o), b.pos(o)['status'] == 1 and kq(o) == 'khach_huy'
            ok('hai người bấm cùng lúc: cảnh báo đúng khi hai bên trái nhau', (n == dict(tt='canh', loi=CANH)) if dung else n is None and (b.pos(o)['status'] == 1) == (kq(o) == XN), (n, kq(o), b.pos(o)['status']))

    def tat_thi_noi_so():
        o, o2 = b.len(), b.len()
        gia.tu_choi = {'sua': 'Đơn đang khóa'}
        goi(o), goi(o2), cho(lambda: xn(o)[0] == xn(o2)[0] == 'loi')
        gia.tu_choi = ''
        n = q("SELECT COUNT(*) FROM pos_xn WHERE tt<>'xong'")[0][0]
        ok('màn hỏi lại biết đúng số việc sẽ bị bỏ', ql.get('dong-bo')[1]['xn_cho'] == n >= 2, (ql.get('dong-bo')[1]['xn_cho'], n))
        st, d = ql.post('dong-bo/xac_nhan', bat=False)
        ok('tắt: trả số việc đã bỏ, nhật ký có ghi', st == 200 and d['bo'] == n and ql.get('dong-bo')[1]['xn_cho'] == 0 and q('SELECT COUNT(*) FROM nhat_ky WHERE chi_tiet LIKE ?', f'%bỏ {n} việc đang chờ%')[0][0] == 1, d)
        ql.post('dong-bo/xac_nhan', bat=True)
        with open(os.path.join(WEB, 'js', 'dong-bo.js'), encoding='utf-8') as f:
            js = f.read()
        ok('màn hỏi lại trước khi tắt', 'Thôi đồng bộ Đã xác nhận?' in js and 'xn_cho' in js)

    def tat_day_bat_lai():
        def tat_bat(cach):
            if cach == 'day':
                r = ql.post('dong-bo/bat', bat=False)
                return r, ql.post('dong-bo/bat', bat=True, kho='kho-a')
            r = ql.post('nguon/pancake/tat')
            return r, ql.post('nguon/pancake/bat', shop='77', ngay=30)
        for cach in ('day', 'noi'):
            chua_ro, bi_loi = b.len(), b.len()
            gia.tu_choi = {'sua': 'Đơn đang khóa'}
            goi(bi_loi), cho(lambda: xn(bi_loi)[0] == 'loi')
            gia.tu_choi, gia.loi_500 = '', {'sua': 1}
            goi(chua_ro), cho(lambda: xn(chua_ro)[1])
            q("UPDATE pos_xn SET hen=0, tt='cho' WHERE order_id IN(?,?)", chua_ro, bi_loi)
            r = tat_bat(cach)
            ok('tắt rồi bật lại', r[0][0] == r[1][0] == 200, r)
            thuc()
            ok(f'tắt rồi bật lại ({cach}): việc xác nhận cũ không tự gửi', not cho(lambda: b.pos(chua_ro)['status'] or b.pos(bi_loi)['status'], 2.5) and xn(chua_ro) == xn(bi_loi) == ('', ''), (xn(chua_ro), xn(bi_loi), b.pos(chua_ro)['status'], b.pos(bi_loi)['status']))
            ok('lựa chọn đồng bộ còn nguyên, xác nhận lại thì sang', ql.get('dong-bo')[1]['xn'] is True and goi(chua_ro)[0] == 200 and cho(lambda: b.pos(chua_ro)['status'] == 1), xn(chua_ro))

    def tat_khong_canh():
        ql.post('dong-bo/xac_nhan', bat=False)
        o = b.len()
        goi(o)
        gia.doi(b.pos(o), status=1)
        lay()
        goi(o, 'khach_huy')
        ok('đã từng bật thì cảnh báo vẫn còn sau khi tắt, vì kho vẫn có thể gửi', (nhan(o) or {}).get('tt') == 'canh', nhan(o))
        r = json.loads(q("SELECT value FROM settings WHERE key='nguon_pancake_day'")[0][0])
        q("UPDATE settings SET value=? WHERE key='nguon_pancake_day'", json.dumps({k: v for k, v in r.items() if k not in ('xn', 'xn_tu')}))
        ok('dự án chưa bật bao giờ: không thêm nhãn nào', nhan(o) is None, nhan(o))
    b.chay(them_mon_luc_gui, cho_sua_loi_day, don_truoc_luc_noi, tu_het_khi_khop, khach_huy_sau_khi_sang, hai_nguoi_mot_luc, tat_thi_noi_so, tat_day_bat_lai, tat_khong_canh)
    gia.sv.shutdown()
